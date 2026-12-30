#!/usr/bin/env python3
"""cli/select_book_cli.pyから呼ばれ、選択肢となる本の一覧を取得・検証する。

curses UIループ自体・標準出力fdの/dev/tty差し替えはcli/select_book_cli.py側に残す
(OS/ターミナル固有の関心事であり、業務ロジックではないため)。
"""
from __future__ import annotations

from dataclasses import dataclass

from services.book_selection_service import BookSelectionService


@dataclass
class BookListResult:
    books: list[str]
    error: str | None = None


class SelectBookController:
    def __init__(self, service: BookSelectionService | None = None):
        self._service = service or BookSelectionService()

    def get_books(self) -> BookListResult:
        books = self._service.list_books()
        if not books:
            return BookListResult(books=[], error="01_pdf/に処理対象の本がありません。")
        return BookListResult(books=books)
