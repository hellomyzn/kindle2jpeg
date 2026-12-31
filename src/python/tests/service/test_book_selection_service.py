"""services/book_selection_service.pyのサービス層テスト(リポジトリはモック)。

薄いpass-throughのため、正常系(一覧あり)と境界値(一覧が空)のみ固定化する。
"""

from __future__ import annotations

from unittest.mock import MagicMock

from services.book_selection_service import BookSelectionService


def test_list_books_returns_pdf_repo_result() -> None:
    pdf_repo = MagicMock()
    pdf_repo.list_books.return_value = ["本1", "本2"]

    service = BookSelectionService(pdf_repo=pdf_repo)

    assert service.list_books() == ["本1", "本2"]


def test_list_books_returns_empty_list_when_no_books() -> None:
    # 境界値: 01_pdf/配下に本が1冊も無い。
    pdf_repo = MagicMock()
    pdf_repo.list_books.return_value = []

    service = BookSelectionService(pdf_repo=pdf_repo)

    assert service.list_books() == []
