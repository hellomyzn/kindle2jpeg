"""controllers/template_controller.pyのユニットテスト(serviceはモック)。

正常系: 新規作成時に手順の案内文が出力され終了コード0になることを固定化する。
異常系: errorがあれば"ERROR:"を含む出力になり終了コード1になることを固定化する。
境界値: 既に作成済み(already_existed)の場合は案内文ではなくNOTEが出力され終了コード0になることを固定化する。
"""

from __future__ import annotations

from unittest.mock import MagicMock

from controllers.template_controller import TemplateController
from services.chapter_template_service import TemplateResult


def make_controller(result: TemplateResult) -> TemplateController:
    service = MagicMock()
    service.create_template.return_value = result
    return TemplateController(service=service)


def test_handle_returns_0_and_prints_instructions_on_success(capsys) -> None:
    result = TemplateResult(book="本", pending_dir="00_pending/本", approved_dir="01_approved/本")
    controller = make_controller(result)

    exit_code = controller.handle("本")
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "章分けテンプレートを作成しました" in out
    assert "00_pending/本" in out


def test_handle_returns_1_and_prints_error_message(capsys) -> None:
    result = TemplateResult(book="本", error="本 が見つかりません。")
    controller = make_controller(result)

    exit_code = controller.handle("本")
    out = capsys.readouterr().out

    assert exit_code == 1
    assert out.startswith("ERROR:")


def test_handle_returns_0_when_already_existed(capsys) -> None:
    # 境界値: 既にテンプレート作成済みで再実行した場合。
    result = TemplateResult(book="本", already_existed=True, pending_dir="00_pending/本")
    controller = make_controller(result)

    exit_code = controller.handle("本")
    out = capsys.readouterr().out

    assert exit_code == 0
    assert "NOTE" in out
    assert "作成済み" in out
