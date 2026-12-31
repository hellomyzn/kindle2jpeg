"""controllers/build_pdfs_controller.pyのユニットテスト(serviceはモック)。

正常系: successとno_approved_imagesで終了コード0、標準出力に章ごとの結果が出ることを固定化する。
異常系: not_found・mismatchで終了コード1・stderrにエラーメッセージが出ることを固定化する。
境界値: pending_remainingで未承認の章名一覧が出力に含まれ、終了コード0になることを固定化する。
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from common.config import REPO_ROOT
from controllers.build_pdfs_controller import BuildPdfsController
from services.pdf_build_service import ChapterPdfOutcome, PdfBuildResult


def make_controller(result: PdfBuildResult) -> BuildPdfsController:
    service = MagicMock()
    service.build.return_value = result
    return BuildPdfsController(service=service)


def test_handle_returns_1_and_prints_error_when_not_found(capsys) -> None:
    result = PdfBuildResult(book="本", status="not_found", screenshot_dir=Path("/fake/00_screenshot/本"))
    controller = make_controller(result)

    exit_code = controller.handle("本")

    assert exit_code == 1
    assert "見つかりません" in capsys.readouterr().err


def test_handle_returns_1_when_mismatch(capsys) -> None:
    result = PdfBuildResult(
        book="本",
        status="mismatch",
        chapters=[ChapterPdfOutcome(name="ch01", image_count=2, page_count=1, ok=False)],
    )
    controller = make_controller(result)

    exit_code = controller.handle("本")
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "MISMATCH" in captured.out
    assert "一致しない" in captured.err


def test_handle_returns_0_on_success(capsys) -> None:
    result = PdfBuildResult(
        book="本",
        status="success",
        chapters=[ChapterPdfOutcome(name="ch01", image_count=3, page_count=3, ok=True)],
        produced_count=1,
        deleted_originals_count=3,
        out_dir=REPO_ROOT / "fake" / "01_pdf" / "本",
    )
    controller = make_controller(result)

    exit_code = controller.handle("本")
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "OK" in captured.out
    assert "fake/01_pdf/本" in captured.out


def test_handle_returns_0_when_no_approved_images(capsys) -> None:
    # 境界値: まだ画像が1枚も承認されていない。
    result = PdfBuildResult(book="本", status="no_approved_images", approved_dir=Path("/fake/01_approved"))
    controller = make_controller(result)

    exit_code = controller.handle("本")

    assert exit_code == 0
    assert "NOTE" in capsys.readouterr().out


def test_handle_pending_remaining_lists_names_and_returns_0(capsys) -> None:
    result = PdfBuildResult(
        book="本",
        status="pending_remaining",
        chapters=[ChapterPdfOutcome(name="ch01", image_count=1, page_count=1, ok=True)],
        remaining_pending_names=["ch02", "ch03"],
    )
    controller = make_controller(result)

    exit_code = controller.handle("本")
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "ch02, ch03" in captured.out
