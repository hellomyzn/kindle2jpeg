"""services/footprints_organize_service.pyのサービス層テスト(リポジトリはモック)。

要約だけ完了してAudioがまだの章が1つでもあれば、02_done/への移動は絶対に行われない
ことを固定化する。これはnotebook_ingest_service.py側の実装(スレッド分離等)から
完全に独立した、footprints_organize_service.py自身によるファイルシステムの
実地検査("summary_exists()"と"has_audio()"を都度チェック)で担保されている。
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from common.config import FOOTPRINTS_ROOT
from models.chapter import Chapter
from services.footprints_organize_service import FootprintsOrganizeService

FAKE_ORGANIZED_PATH = FOOTPRINTS_ROOT / "obsidian" / "020.reference" / "books" / "2026" / "12" / "x.md"


def chapters(names):
    return [Chapter(name=n, pdf_path=Path(f"/fake/{n}.pdf")) for n in names]


def make_service(pdf_repo, footprints_repo, done_repo=None, claude_repo=None):
    import logging

    logger = logging.getLogger("test_footprints_organize_service")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    logger.setLevel(logging.INFO)
    return FootprintsOrganizeService(
        pdf_repo=pdf_repo,
        done_repo=done_repo or MagicMock(),
        footprints_repo=footprints_repo,
        claude_repo=claude_repo or MagicMock(),
        logger=logger,
    )


def test_organize_normalizes_book_to_nfc_before_use() -> None:
    """ingest()と同様、organize()の入口でもbook名をNFCに統一する(Issue #9のフォローアップ)。"""
    import unicodedata

    book_nfd = unicodedata.normalize("NFD", "ほんが")
    assert book_nfd != unicodedata.normalize("NFC", book_nfd)

    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = []

    service = make_service(pdf_repo, MagicMock())
    service.organize(book_nfd, 2.0)

    called_with = pdf_repo.book_dir.call_args[0][0]
    assert called_with == unicodedata.normalize("NFC", book_nfd)


def test_summary_only_done_chapter_blocks_move_to_done() -> None:
    """ch01は要約・Audioともに完了、ch02は要約のみ完了(Audioはまだ)というケース。

    要約が早く終わりAudioが後から追いつく(スレッド分離後は特に起きやすい)運用を
    想定した、今回最も確認したかったシナリオ。
    """
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    # ch01だけAudioが存在し、ch02はまだ存在しない。
    pdf_repo.has_audio.side_effect = lambda book, c: c == "ch01"

    footprints_repo = MagicMock()
    # 両章とも要約は完了済み(整理済みファイルとして存在)。
    footprints_repo.summary_exists.return_value = True
    footprints_repo.raw_summary_path.return_value.exists.return_value = False
    footprints_repo.find_organized_path.return_value = FAKE_ORGANIZED_PATH
    footprints_repo.find_task_path.return_value = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks" / "t.md"
    footprints_repo.read_task_document.return_value = MagicMock(update_chapters=MagicMock(return_value=False))

    done_repo = MagicMock()
    service = make_service(pdf_repo, footprints_repo, done_repo=done_repo)

    result = service.organize("本", 2.0)

    assert result.status == "pending_remaining"
    assert result.remaining_chapters == ["ch02"]
    assert result.exit_code == 0
    # これが本題: Audioが揃っていない章が1つでもあれば、02_done/への移動は絶対に呼ばれない。
    done_repo.move_to_done.assert_not_called()


def test_all_chapters_fully_done_moves_to_done() -> None:
    """対比用: 全章が要約・Audioともに完了していれば、初めて02_done/へ移動する。"""
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    pdf_repo.has_audio.return_value = True

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = True
    footprints_repo.raw_summary_path.return_value.exists.return_value = False
    footprints_repo.find_organized_path.return_value = FAKE_ORGANIZED_PATH
    footprints_repo.find_task_path.return_value = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks" / "t.md"
    footprints_repo.read_task_document.return_value = MagicMock(update_chapters=MagicMock(return_value=False))

    done_repo = MagicMock()
    done_repo.move_to_done.return_value = Path("/fake/done/本")
    service = make_service(pdf_repo, footprints_repo, done_repo=done_repo)

    result = service.organize("本", 2.0)

    assert result.status == "moved_to_done"
    done_repo.move_to_done.assert_called_once()


def test_summary_only_chapter_is_organized_and_linked_without_waiting_for_audio() -> None:
    """Issue #11: ch01は要約・Audioともに完了、ch02は要約のみ完了(Audioはまだ)という
    ケースで、ch02の要約もorganize-bookの実行対象になり、「要約を読む」チェックリストへの
    リンク反映(update_chaptersへのsummary_paths)にch02も含まれることを固定化する。
    (02_done/への移動がブロックされることは既存のtest_summary_only_done_chapter_blocks_
    move_to_doneが別途保証する。)
    """
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    pdf_repo.has_audio.side_effect = lambda book, c: c == "ch01"

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = True
    # ch02の生MDはまだ未整理(organize-bookの対象になるはず)。
    footprints_repo.raw_summary_path.side_effect = lambda book, c: MagicMock(
        exists=MagicMock(return_value=(c == "ch02"))
    )
    footprints_repo.find_organized_path.return_value = FAKE_ORGANIZED_PATH
    footprints_repo.find_task_path.return_value = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks" / "t.md"
    update_chapters_mock = MagicMock(return_value=False)
    footprints_repo.read_task_document.return_value = MagicMock(update_chapters=update_chapters_mock)

    claude_repo = MagicMock()
    claude_repo.run_organize_books_workflow.return_value = (True, [])

    done_repo = MagicMock()
    service = make_service(pdf_repo, footprints_repo, done_repo=done_repo, claude_repo=claude_repo)

    result = service.organize("本", 2.0)

    # ch02の生MDが未整理として検知され、organize-bookワークフローが実行される
    # (Audio未完了を理由にスキップされない)。
    claude_repo.run_organize_books_workflow.assert_called_once()
    # 「要約を読む」チェックリストへのリンク反映は、ch01・ch02の両方を対象に行われる
    # (Audio完了を待たない)。
    done_chapters_arg, all_chapters_arg, summary_paths_arg = update_chapters_mock.call_args[0]
    assert set(summary_paths_arg.keys()) == {"ch01", "ch02"}
    # 一方、一括チェック判定に使われるdone_chapters(=fully_done)はch01のみ。
    assert done_chapters_arg == ["ch01"]

    assert result.status == "pending_remaining"
    assert result.remaining_chapters == ["ch02"]
    done_repo.move_to_done.assert_not_called()


def test_organize_book_json_result_is_used_instead_of_title_search() -> None:
    """organize_book.pyの構造化JSON結果が得られれば、titleの表記揺れでfind_organized_path()が
    失敗するようなケースでも最終パスを特定できることを固定化する(Issue #11フォローアップ:
    organize-booksワークフロー自身がtitleを打ち直して表記を変えてしまうことがあるため、
    検索に頼らず構造化結果を直接使う)。
    """
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01"])
    pdf_repo.has_audio.return_value = True

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = True
    footprints_repo.raw_summary_path.return_value.exists.return_value = True
    footprints_repo.raw_summary_path.return_value.name = "本_ch01_raw.md"
    # titleの表記揺れによりfind_organized_pathは失敗する想定(Noneを返す)。
    footprints_repo.find_organized_path.return_value = None
    footprints_repo.find_task_path.return_value = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks" / "t.md"
    footprints_repo.read_task_document.return_value = MagicMock(update_chapters=MagicMock(return_value=False))

    claude_repo = MagicMock()
    claude_repo.run_organize_books_workflow.return_value = (
        True,
        [
            {
                "status": "success",
                "original_path": "本_ch01_raw.md",
                "new_path": "obsidian/020.reference/books/2026/12/x.md",
                "title": "本 (表記が少し違う)",
                "chapter": "ch01",
            },
        ],
    )

    done_repo = MagicMock()
    done_repo.move_to_done.return_value = Path("/fake/done/本")
    service = make_service(pdf_repo, footprints_repo, done_repo=done_repo, claude_repo=claude_repo)

    result = service.organize("本", 2.0)

    assert result.status == "moved_to_done"
    footprints_repo.find_organized_path.assert_not_called()


def test_ensure_task_returns_not_found_when_book_dir_missing() -> None:
    # 異常系: 01_pdf/<book>/自体が無い。
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = False

    service = make_service(pdf_repo, MagicMock())
    result = service.ensure_task("本", 2.0)

    assert result.status == "not_found"
    assert result.exit_code == 1


def test_ensure_task_returns_no_target_chapters_when_only_excluded_chapters() -> None:
    # 境界値: ch00/ch99のみ、またはPDFが1枚も無い。
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = []

    service = make_service(pdf_repo, MagicMock())
    result = service.ensure_task("本", 2.0)

    assert result.status == "no_target_chapters"
    assert result.exit_code == 0


def test_ensure_task_skips_when_task_already_exists() -> None:
    # 正常系: 既にタスクがあれば、下書き作成・claude呼び出しを一切行わない(冪等)。
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01"])

    footprints_repo = MagicMock()
    existing_task_path = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks" / "t.md"
    footprints_repo.find_task_path.return_value = existing_task_path

    claude_repo = MagicMock()
    service = make_service(pdf_repo, footprints_repo, claude_repo=claude_repo)

    result = service.ensure_task("本", 2.0)

    assert result.status == "task_already_exists"
    assert result.task_path == existing_task_path
    footprints_repo.write_task_draft.assert_not_called()
    claude_repo.run_workflow.assert_not_called()


def test_ensure_task_creates_draft_and_runs_organize_task_workflow() -> None:
    # 正常系: タスクが無ければ下書きを作成し、organize-taskワークフローを実行する。
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01"])

    footprints_repo = MagicMock()
    footprints_repo.find_task_path.return_value = None
    footprints_repo.read_inbox_book_template.return_value = "テンプレート本文"

    claude_repo = MagicMock()
    claude_repo.run_workflow.return_value = True
    service = make_service(pdf_repo, footprints_repo, claude_repo=claude_repo)

    result = service.ensure_task("本", 2.0)

    assert result.status == "task_created"
    footprints_repo.write_task_draft.assert_called_once()
    claude_repo.run_workflow.assert_called_once()


def test_ensure_task_returns_failed_when_claude_workflow_fails() -> None:
    # 異常系: claude -pでのorganize-task実行自体が失敗した場合。
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01"])

    footprints_repo = MagicMock()
    footprints_repo.find_task_path.return_value = None
    footprints_repo.read_inbox_book_template.return_value = "テンプレート本文"

    claude_repo = MagicMock()
    claude_repo.run_workflow.return_value = False
    service = make_service(pdf_repo, footprints_repo, claude_repo=claude_repo)

    result = service.ensure_task("本", 2.0)

    assert result.status == "task_creation_failed"
    assert result.exit_code == 1


def test_organize_returns_no_done_chapters_when_no_summary_exists() -> None:
    # 境界値: 対象章はあるが、どの章もまだ要約が完了していない(make notebook未実行)。
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01"])

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = False

    service = make_service(pdf_repo, footprints_repo)
    result = service.organize("本", 2.0)

    assert result.status == "no_done_chapters"
    assert result.exit_code == 0


def test_organize_returns_organize_book_failed_when_claude_workflow_fails() -> None:
    # 異常系: organize-booksワークフローの実行自体が失敗した場合、処理を中断する。
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01"])

    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = True
    footprints_repo.raw_summary_path.return_value.exists.return_value = True  # 未整理あり

    claude_repo = MagicMock()
    claude_repo.run_organize_books_workflow.return_value = (False, [])

    service = make_service(pdf_repo, footprints_repo, claude_repo=claude_repo)
    result = service.organize("本", 2.0)

    assert result.status == "organize_book_failed"
    assert result.exit_code == 1


def test_summary_missing_for_a_chapter_also_blocks_move_to_done() -> None:
    """要約・Audioどちらが欠けていても同様にブロックされることの確認(対称性)。"""
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = True
    pdf_repo.target_chapters.return_value = chapters(["ch01", "ch02"])
    pdf_repo.has_audio.return_value = True  # Audioは両方とも完了

    footprints_repo = MagicMock()
    # ch02だけ要約が未完了。
    footprints_repo.summary_exists.side_effect = lambda book, c: c == "ch01"
    footprints_repo.raw_summary_path.return_value.exists.return_value = False
    footprints_repo.find_organized_path.return_value = FAKE_ORGANIZED_PATH
    footprints_repo.find_task_path.return_value = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks" / "t.md"
    footprints_repo.read_task_document.return_value = MagicMock(update_chapters=MagicMock(return_value=False))

    done_repo = MagicMock()
    service = make_service(pdf_repo, footprints_repo, done_repo=done_repo)

    result = service.organize("本", 2.0)

    assert result.status == "pending_remaining"
    assert result.remaining_chapters == ["ch02"]
    done_repo.move_to_done.assert_not_called()
