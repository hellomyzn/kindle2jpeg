#!/usr/bin/env python3
"""01_pdf/配下の本の一覧取得(was pipeline/select_book.pyの一覧取得部分)。"""
from __future__ import annotations

from repositories.pdf_repository import PdfRepository


class BookSelectionService:
    def __init__(self, pdf_repo: PdfRepository | None = None):
        self._pdf_repo = pdf_repo or PdfRepository()

    def list_books(self) -> list[str]:
        return self._pdf_repo.list_books()
