"""services/notebook_ingest_service.pyのサービス層テスト(リポジトリはモック)。

Issue #5: 要約生成(メインスレッド)とAudio生成(ワーカースレッド、キュー経由で1件ずつ)の
分離が正しく機能することを検証する。あわせてIssue #8: ch00/ch99が渡された場合に
即座に例外を送出し、NotebookLM CLIを一切呼び出さないことも固定化する。
"""

from __future__ import annotations

import threading
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from models.chapter import Chapter
from models.exceptions import NotebookNotFound, QuotaExceeded
from models.generation_result import ChapterStatus
from repositories.notebooklm_cli_repository import NotebooklmCliRepository
from services.notebook_ingest_service import NotebookIngestService


def chapters(names):
    return [Chapter(name=n, pdf_path=Path(f"/fake/{n}.pdf")) for n in names]


def make_service(pdf_repo=None, cache_repo=None, notebooklm_repo=None, prompt_repo=None, footprints_repo=None):
    import logging

    logger = logging.getLogger("test_notebook_ingest_service")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    logger.setLevel(logging.INFO)
    return NotebookIngestService(
        pdf_repo=pdf_repo or MagicMock(),
        cache_repo=cache_repo or MagicMock(),
        notebooklm_repo=notebooklm_repo or MagicMock(),
        prompt_repo=prompt_repo or MagicMock(),
        footprints_repo=footprints_repo or MagicMock(),
        logger=logger,
    )


def test_process_chapter_summary_rejects_ch00_without_touching_cli() -> None:
    notebooklm_repo = MagicMock()
    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = False
    pdf_repo = MagicMock()
    pdf_repo.has_audio.return_value = False

    service = make_service(pdf_repo=pdf_repo, notebooklm_repo=notebooklm_repo, footprints_repo=footprints_repo)
    chapter = Chapter(name="ch00", pdf_path=Path("/fake/book_ch00.pdf"))

    import queue

    with pytest.raises(AssertionError):
        service._process_chapter_summary("book", chapter, 1, 1, {}, threading.Lock(), queue.Queue())

    notebooklm_repo.add_source.assert_not_called()
    notebooklm_repo.start_generate_audio.assert_not_called()
    footprints_repo.write_summary_markdown.assert_not_called()


def test_ingest_normalizes_book_to_nfc_before_use() -> None:
    """select_book_cli.py(macOS/APFS)はbook名をNFDで返すことがある。ingest()の入口で
    NFCに統一しておくことで、以降の章名抽出・footprints側のパス構築が全て同じ正規化形式で
    行われるようにする(実機で確認: NFD book名で要約の重複生成が起きた。Issue #9のフォローアップ)。
    """
    import unicodedata

    book_nfd = unicodedata.normalize("NFD", "ほんが")  # 濁点を含み、NFC/NFDで実際にバイト列が変わる文字列
    assert book_nfd != unicodedata.normalize("NFC", book_nfd)

    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = []

    service = make_service(pdf_repo=pdf_repo)
    service.ingest(book_nfd)

    called_with = pdf_repo.book_dir.call_args[0][0]
    assert called_with == unicodedata.normalize("NFC", book_nfd)


def test_ingest_all_chapters_already_done_spawns_no_cli_calls() -> None:
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    pdf_repo.has_audio.return_value = True
    notebooklm_repo = MagicMock()
    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = True

    service = make_service(pdf_repo=pdf_repo, notebooklm_repo=notebooklm_repo, footprints_repo=footprints_repo)
    result = service.ingest("book")

    assert result.status == "completed"
    assert all(o.status == ChapterStatus.SKIPPED_EXISTING for o in result.chapters)
    notebooklm_repo.create_notebook.assert_not_called()
    notebooklm_repo.start_generate_audio.assert_not_called()


def test_ingest_processes_summary_sequentially_and_audio_via_worker(tmp_path) -> None:
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    pdf_repo.has_audio.return_value = False
    pdf_repo.ch00_path.return_value = None
    pdf_repo.audio_path.side_effect = lambda book, c: tmp_path / f"{c}_audio.m4a"

    cache_repo = MagicMock()
    cache_repo.read_notebook_id.return_value = "nb-1"
    cache_repo.read_source_id.side_effect = lambda book, c: None
    cache_repo.read_author.return_value = "著者"

    notebooklm_repo = MagicMock()
    notebooklm_repo.add_source.side_effect = lambda path, timeout: f"src-{path.stem}"
    notebooklm_repo.ask.return_value = "要約本文"
    notebooklm_repo.start_generate_audio.return_value = "task-id"
    notebooklm_repo.poll_artifact.return_value = {"status": "completed"}

    prompt_repo = MagicMock()
    prompt_repo.resolve.return_value = Path(__file__)  # 実在する読み取り可能なファイルで代用

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = False

    service = make_service(
        pdf_repo=pdf_repo,
        cache_repo=cache_repo,
        notebooklm_repo=notebooklm_repo,
        prompt_repo=prompt_repo,
        footprints_repo=footprints_repo,
    )
    result = service.ingest("book")

    assert result.status == "completed"
    assert {o.chapter for o in result.chapters} == {"ch01", "ch02"}
    assert all(o.status == ChapterStatus.COMPLETED for o in result.chapters)
    # 要約はch01→ch02の順でメインスレッドから逐次呼ばれる。
    assert notebooklm_repo.ask.call_count == 2
    # Audio生成はワーカーがキューから1件ずつ処理するため2回呼ばれる。
    assert notebooklm_repo.start_generate_audio.call_count == 2
    # ダウンロードはartifact_id(=task_id)を明示的に指定して行われる(章の取り違え防止、Issue #5)。
    for call in notebooklm_repo.download_audio.call_args_list:
        assert call.kwargs.get("artifact_id") == "task-id" or call.args[-1] == "task-id"


def test_ingest_quota_exceeded_during_summary_stops_before_remaining_chapters() -> None:
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    pdf_repo.has_audio.return_value = False
    pdf_repo.ch00_path.return_value = None

    cache_repo = MagicMock()
    cache_repo.read_notebook_id.return_value = "nb-1"
    cache_repo.read_source_id.return_value = None
    cache_repo.read_author.return_value = "著者"

    notebooklm_repo = MagicMock()
    notebooklm_repo.add_source.return_value = "src-1"
    notebooklm_repo.ask.side_effect = QuotaExceeded("quota exceeded (simulated)")

    prompt_repo = MagicMock()
    prompt_repo.resolve.return_value = Path(__file__)

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = False

    service = make_service(
        pdf_repo=pdf_repo,
        cache_repo=cache_repo,
        notebooklm_repo=notebooklm_repo,
        prompt_repo=prompt_repo,
        footprints_repo=footprints_repo,
    )
    result = service.ingest("book")

    assert result.status == "quota_exceeded"
    assert result.chapters == []  # ch01の時点で打ち切られたため確定した章は無い
    # ch02のソース登録は一切試みられない(即座に打ち切られたことの確認)。
    assert notebooklm_repo.add_source.call_count == 1
    notebooklm_repo.start_generate_audio.assert_not_called()


def test_ingest_quota_exceeded_during_audio_worker_stops_remaining_audio_jobs() -> None:
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    pdf_repo.has_audio.return_value = False
    pdf_repo.ch00_path.return_value = None
    pdf_repo.audio_path.side_effect = lambda book, c: Path(f"/fake/{c}_audio.m4a")

    cache_repo = MagicMock()
    cache_repo.read_notebook_id.return_value = "nb-1"
    cache_repo.read_source_id.side_effect = lambda book, c: None
    cache_repo.read_author.return_value = "著者"

    notebooklm_repo = MagicMock()
    notebooklm_repo.add_source.side_effect = lambda path, timeout: f"src-{path.stem}"
    notebooklm_repo.ask.return_value = "要約本文"
    notebooklm_repo.start_generate_audio.return_value = "task-id"
    # 最初のpollでrate_limitedを返し、Audio生成側でQuotaExceededを検知させる。
    notebooklm_repo.poll_artifact.return_value = {"status": "rate_limited"}

    prompt_repo = MagicMock()
    prompt_repo.resolve.return_value = Path(__file__)

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = False

    service = make_service(
        pdf_repo=pdf_repo,
        cache_repo=cache_repo,
        notebooklm_repo=notebooklm_repo,
        prompt_repo=prompt_repo,
        footprints_repo=footprints_repo,
    )
    result = service.ingest("book")

    assert result.status == "quota_exceeded"
    # ch02のAudioジョブはキューに残ったまま、生成を試みられずに読み捨てられる。
    notebooklm_repo.download_audio.assert_not_called()


def test_ingest_quota_exceeded_during_audio_worker_does_not_stop_remaining_summaries() -> None:
    """Issue #10: Audio側だけがクォータ制限に達しても、要約生成(メインスレッド)は
    残りの章を最後まで試みることを固定化する(実機ログでAudioのrate_limited後もaskは
    成功していたことから、両者のクォータは独立していると判断)。
    """
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02", "ch03"])
    pdf_repo.has_audio.return_value = False
    pdf_repo.ch00_path.return_value = None
    pdf_repo.audio_path.side_effect = lambda book, c: Path(f"/fake/{c}_audio.m4a")

    cache_repo = MagicMock()
    cache_repo.read_notebook_id.return_value = "nb-1"
    cache_repo.read_source_id.side_effect = lambda book, c: None
    cache_repo.read_author.return_value = "著者"

    notebooklm_repo = MagicMock()
    notebooklm_repo.add_source.side_effect = lambda path, timeout: f"src-{path.stem}"
    notebooklm_repo.ask.return_value = "要約本文"
    notebooklm_repo.start_generate_audio.return_value = "task-id"
    # ch01のAudio生成だけがrate_limitedになる(以降のジョブはaudio_stop_event検知で
    # そもそもpoll_artifactまで到達せず読み捨てられるため、1回しか呼ばれない)。
    notebooklm_repo.poll_artifact.return_value = {"status": "rate_limited"}

    prompt_repo = MagicMock()
    prompt_repo.resolve.return_value = Path(__file__)

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = False

    service = make_service(
        pdf_repo=pdf_repo,
        cache_repo=cache_repo,
        notebooklm_repo=notebooklm_repo,
        prompt_repo=prompt_repo,
        footprints_repo=footprints_repo,
    )
    result = service.ingest("book")

    assert result.status == "quota_exceeded"
    # Audioがch01でrate_limitedになっても、ch02・ch03の要約生成(ask)は試みられる。
    assert notebooklm_repo.ask.call_count == 3
    notebooklm_repo.download_audio.assert_not_called()


def test_ensure_book_notebook_recreates_when_cached_notebook_not_found() -> None:
    """キャッシュ済みのノートブックが外部要因(削除等)で消失している準正常ケース。
    クラッシュさせず、キャッシュを破棄して新規ノートブックを作り直すことを固定化する。
    """
    cache_repo = MagicMock()
    cache_repo.read_notebook_id.return_value = "stale-nb"

    notebooklm_repo = MagicMock()
    notebooklm_repo.use_notebook.side_effect = NotebookNotFound("Notebook not found: stale-nb")
    notebooklm_repo.create_notebook.return_value = "new-nb"

    service = make_service(cache_repo=cache_repo, notebooklm_repo=notebooklm_repo)

    notebook_id = service._ensure_book_notebook("book")

    assert notebook_id == "new-nb"
    cache_repo.clear_notebook_and_sources.assert_called_once_with("book")
    notebooklm_repo.create_notebook.assert_called_once_with("book")
    cache_repo.write_notebook_id.assert_called_once_with("book", "new-nb")


def test_notebooklm_cli_repository_download_audio_uses_artifact_flag() -> None:
    repo = NotebooklmCliRepository(logger=MagicMock())
    repo._run = MagicMock(return_value=MagicMock(stdout="{}"))

    repo.download_audio(Path("/fake/out.m4a"), artifact_id="task-123")

    cmd = repo._run.call_args[0][0]
    assert "--artifact" in cmd
    assert "task-123" in cmd
