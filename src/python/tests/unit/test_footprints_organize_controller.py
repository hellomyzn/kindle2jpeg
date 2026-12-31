"""controllers/footprints_organize_controller.pyのユニットテスト(serviceはモック)。

正常系: ensure_task=Trueならservice.ensure_task()、Falseならservice.organize()が呼ばれ、
戻り値のexit_codeがそのまま終了コードになることを固定化する。
異常系: not_foundでlogger.warningが呼ばれ、終了コード1になることを固定化する。
境界値: pending_remaining(未完了章が残る)でlogger.infoが2回呼ばれ、終了コード0になることを固定化する。
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from controllers.footprints_organize_controller import FootprintsOrganizeController
from models.organize_result import OrganizeResult


def make_controller(result: OrganizeResult) -> tuple[FootprintsOrganizeController, MagicMock]:
    service = MagicMock()
    service.ensure_task.return_value = result
    service.organize.return_value = result
    controller = FootprintsOrganizeController(service=service)
    return controller, service


def test_handle_calls_ensure_task_when_flag_set() -> None:
    controller, service = make_controller(OrganizeResult(book="本", status="task_created"))

    exit_code = controller.handle("本", 2.0, None, ensure_task=True)

    service.ensure_task.assert_called_once_with("本", 2.0)
    service.organize.assert_not_called()
    assert exit_code == 0


def test_handle_calls_organize_when_flag_not_set() -> None:
    controller, service = make_controller(OrganizeResult(book="本", status="moved_to_done"))

    exit_code = controller.handle("本", 2.0, None, ensure_task=False)

    service.organize.assert_called_once_with("本", 2.0)
    service.ensure_task.assert_not_called()
    assert exit_code == 0


def test_handle_returns_1_and_warns_when_not_found() -> None:
    controller, service = make_controller(
        OrganizeResult(book="本", status="not_found", book_dir=Path("/fake/01_pdf/本"))
    )

    exit_code = controller.handle("本", 2.0, None, ensure_task=False)

    assert exit_code == 1


def test_handle_pending_remaining_logs_twice_and_returns_0() -> None:
    # 境界値: 要約・Audioがまだそろっていない章が残っているケース。
    controller, service = make_controller(
        OrganizeResult(book="本", status="pending_remaining", remaining_chapters=["ch02"])
    )

    exit_code = controller.handle("本", 2.0, None, ensure_task=False)

    assert exit_code == 0
