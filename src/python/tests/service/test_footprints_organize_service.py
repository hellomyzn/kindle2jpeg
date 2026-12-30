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
        pdf_repo=pdf_repo, done_repo=done_repo or MagicMock(), footprints_repo=footprints_repo,
        claude_repo=claude_repo or MagicMock(), logger=logger,
    )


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
