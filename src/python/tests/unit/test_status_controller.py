"""controllers/status_controller.pyのユニットテスト(serviceはモック)。

正常系: 各ステージ・集計件数が見出しと件数付きで出力されることを固定化する。
境界値: 全ステージが空でも例外にならず「0冊/0件」の見出しのみが出力されることを固定化する。
"""

from __future__ import annotations

from unittest.mock import MagicMock

from common.config import FOOTPRINTS_ROOT
from controllers.status_controller import StatusController
from services.status_service import StatusReport


def make_controller(report: StatusReport) -> StatusController:
    service = MagicMock()
    service.render.return_value = report
    return StatusController(service=service)


def test_handle_prints_counts_for_each_stage_and_returns_0(capsys) -> None:
    report = StatusReport(
        screenshot_books=["本A"],
        pdf_books=["本B"],
        done_books=["本C"],
        inbox_book_todo_tasks=[FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks" / "task.md"],
        summarized_books={"本A": [FOOTPRINTS_ROOT / "obsidian" / "020.reference" / "books" / "a.md"]},
        audio_books=["本C"],
    )
    controller = make_controller(report)

    exit_code = controller.handle()
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "00_screenshot" in out and "1冊" in out
    assert "本A" in out and "本B" in out and "本C" in out
    assert "Audio Overview化済みの本 : 1冊" in out


def test_handle_returns_0_when_everything_empty(capsys) -> None:
    # 境界値: どのステージにも本が無い初回状態。
    report = StatusReport()
    controller = make_controller(report)

    exit_code = controller.handle()
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "00_screenshot (スクショ・章振り分け中) : 0冊" in out
    assert "Audio Overview化済みの本 : 0冊" in out
