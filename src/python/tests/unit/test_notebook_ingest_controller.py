"""controllers/notebook_ingest_controller.pyのユニットテスト(serviceはモック)。

正常系: completedの場合、service.ingest()の戻り値のexit_codeがそのまま終了コードになることを固定化する。
異常系: not_foundの場合に終了コード1になることを固定化する。
境界値: no_target_chapters(ch00/ch99のみ、またはPDFなし)の場合に終了コード0になることを固定化する。
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from controllers.notebook_ingest_controller import NotebookIngestController
from models.generation_result import GenerationResult


def make_controller(result: GenerationResult) -> NotebookIngestController:
    service = MagicMock()
    service.ingest.return_value = result
    return NotebookIngestController(service=service)


def test_handle_returns_0_on_completed() -> None:
    controller = make_controller(GenerationResult(book="本", status="completed"))

    assert controller.handle("本", None) == 0


def test_handle_returns_1_on_not_found() -> None:
    controller = make_controller(GenerationResult(book="本", status="not_found", book_dir=Path("/fake/01_pdf/本")))

    assert controller.handle("本", None) == 1


def test_handle_returns_2_on_quota_exceeded() -> None:
    controller = make_controller(GenerationResult(book="本", status="quota_exceeded"))

    assert controller.handle("本", None) == 2


def test_handle_returns_0_when_no_target_chapters() -> None:
    # 境界値: ch00/ch99のみ、またはPDFが1枚も無い。
    controller = make_controller(GenerationResult(book="本", status="no_target_chapters"))

    assert controller.handle("本", None) == 0
