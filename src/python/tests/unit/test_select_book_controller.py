"""controllers/select_book_controller.pyのユニットテスト(serviceはモック)。

正常系: 本の一覧がそのままBookListResultに渡ることを固定化する。
境界値: 1冊も無い場合にerrorメッセージ付きの空リストを返すことを固定化する。
"""

from __future__ import annotations

from unittest.mock import MagicMock

from controllers.select_book_controller import SelectBookController


def test_get_books_returns_books_from_service() -> None:
    service = MagicMock()
    service.list_books.return_value = ["本1", "本2"]
    controller = SelectBookController(service=service)

    result = controller.get_books()

    assert result.books == ["本1", "本2"]
    assert result.error is None


def test_get_books_returns_error_when_no_books() -> None:
    # 境界値: 01_pdf/配下に処理対象の本が1冊も無い。
    service = MagicMock()
    service.list_books.return_value = []
    controller = SelectBookController(service=service)

    result = controller.get_books()

    assert result.books == []
    assert result.error is not None
