"""services/pdf_build_service.pyのサービス層テスト(リポジトリはモック)。

正常系: 全章成功で削除まで行われるケース、00_pending/に未承認が残り削除を見送るケースを固定化する。
異常系: 画像枚数とPDFページ数が不一致(mismatch)の場合に削除を一切行わないことを固定化する。
境界値: 00_screenshot/自体が無い(not_found)・既に01_pdf/や02_done/に処理済み(already_processed)
のケースを固定化する。
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from services.pdf_build_service import PdfBuildService


def make_service(screenshot_repo=None, pdf_repo=None, done_repo=None):
    return PdfBuildService(
        screenshot_repo=screenshot_repo or MagicMock(),
        pdf_repo=pdf_repo or MagicMock(),
        done_repo=done_repo or MagicMock(),
    )


def test_build_returns_not_found_when_screenshot_dir_missing() -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = False
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = False
    done_repo = MagicMock()
    done_repo.book_dir.return_value.is_dir.return_value = False

    service = make_service(screenshot_repo=screenshot_repo, pdf_repo=pdf_repo, done_repo=done_repo)
    result = service.build("本")

    assert result.status == "not_found"


def test_build_returns_already_processed_when_done_dir_exists() -> None:
    # 境界値: 00_screenshot/には無いが、02_done/に既に移動済み。
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = False
    pdf_repo = MagicMock()
    pdf_repo.book_dir.return_value.is_dir.return_value = False
    done_repo = MagicMock()
    done_repo.book_dir.return_value.is_dir.return_value = True

    service = make_service(screenshot_repo=screenshot_repo, pdf_repo=pdf_repo, done_repo=done_repo)
    result = service.build("本")

    assert result.status == "already_processed"


def test_build_returns_template_not_created_when_no_pending_dir() -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = False

    service = make_service(screenshot_repo=screenshot_repo)
    result = service.build("本")

    assert result.status == "template_not_created"


def test_build_returns_no_approved_images_when_approved_dir_empty(tmp_path) -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = True
    approved_root = tmp_path / "01_approved"
    approved_root.mkdir()
    screenshot_repo.approved_dir.return_value = approved_root

    service = make_service(screenshot_repo=screenshot_repo)
    result = service.build("本")

    assert result.status == "no_approved_images"


def test_build_success_produces_pdfs_and_deletes_originals(tmp_path) -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = True
    approved_root = tmp_path / "01_approved"
    ch01 = approved_root / "ch01"
    ch01.mkdir(parents=True)
    (ch01 / "本_Page1.jpg").touch()
    screenshot_repo.approved_dir.return_value = approved_root
    screenshot_repo.approved_chapter_dirs.return_value = [ch01]
    screenshot_repo.chapter_images.return_value = [ch01 / "本_Page1.jpg"]
    screenshot_repo.remaining_pending_dirs.return_value = []
    screenshot_repo.delete_originals_and_approved.return_value = 1

    pdf_repo = MagicMock()
    out_dir = tmp_path / "01_pdf" / "本"
    pdf_repo.book_dir.return_value = out_dir
    out_path = tmp_path / "本_ch01.pdf"
    pdf_repo.write_chapter_pdf.return_value = out_path
    pdf_repo.count_pdf_pages.return_value = 1  # 画像1枚・PDF1ページで一致

    service = make_service(screenshot_repo=screenshot_repo, pdf_repo=pdf_repo)
    result = service.build("本")

    assert result.status == "success"
    assert result.produced_count == 1
    assert result.deleted_originals_count == 1
    screenshot_repo.delete_originals_and_approved.assert_called_once_with("本")


def test_build_mismatch_does_not_delete_originals() -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = True
    approved_root = MagicMock()
    approved_root.is_dir.return_value = True
    approved_root.glob.return_value = [Path("/fake/ch01/本_Page1.jpg")]
    screenshot_repo.approved_dir.return_value = approved_root
    ch01 = MagicMock()
    ch01.name = "ch01"
    screenshot_repo.approved_chapter_dirs.return_value = [ch01]
    screenshot_repo.chapter_images.return_value = [Path("/fake/ch01/本_Page1.jpg")]

    pdf_repo = MagicMock()
    pdf_repo.write_chapter_pdf.return_value = Path("/fake/本_ch01.pdf")
    pdf_repo.count_pdf_pages.return_value = 2  # 画像1枚なのにPDFは2ページ(不一致)

    service = make_service(screenshot_repo=screenshot_repo, pdf_repo=pdf_repo)
    result = service.build("本")

    assert result.status == "mismatch"
    screenshot_repo.delete_originals_and_approved.assert_not_called()


def test_build_pending_remaining_skips_deletion() -> None:
    # 正常系: PDF化自体は成功するが、00_pending/に未承認の章が残っているため削除は見送る。
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = True
    approved_root = MagicMock()
    approved_root.is_dir.return_value = True
    approved_root.glob.return_value = [Path("/fake/ch01/本_Page1.jpg")]
    screenshot_repo.approved_dir.return_value = approved_root
    ch01 = MagicMock()
    ch01.name = "ch01"
    screenshot_repo.approved_chapter_dirs.return_value = [ch01]
    screenshot_repo.chapter_images.return_value = [Path("/fake/ch01/本_Page1.jpg")]
    remaining = MagicMock()
    remaining.name = "ch02"
    screenshot_repo.remaining_pending_dirs.return_value = [remaining]

    pdf_repo = MagicMock()
    pdf_repo.write_chapter_pdf.return_value = Path("/fake/本_ch01.pdf")
    pdf_repo.count_pdf_pages.return_value = 1

    service = make_service(screenshot_repo=screenshot_repo, pdf_repo=pdf_repo)
    result = service.build("本")

    assert result.status == "pending_remaining"
    assert result.remaining_pending_names == ["ch02"]
    screenshot_repo.delete_originals_and_approved.assert_not_called()


def test_build_no_results_when_all_chapters_skipped() -> None:
    # 境界値: 承認済みフォルダはあるが、どの章フォルダにも画像が無い(0枚)。
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = True
    approved_root = MagicMock()
    approved_root.is_dir.return_value = True
    approved_root.glob.return_value = [Path("/fake/ch01/本_Page1.jpg")]
    screenshot_repo.approved_dir.return_value = approved_root
    ch01 = MagicMock()
    ch01.name = "ch01"
    screenshot_repo.approved_chapter_dirs.return_value = [ch01]
    screenshot_repo.chapter_images.return_value = []  # 0枚

    service = make_service(screenshot_repo=screenshot_repo)
    result = service.build("本")

    assert result.status == "no_results"
    assert result.chapters[0].skipped is True
