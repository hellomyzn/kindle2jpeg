#!/usr/bin/env python3
"""01_pdf/<book>/ (章PDF化完了・NotebookLM投入待ちのステージ)へのファイルシステムアクセス。"""
from __future__ import annotations

from pathlib import Path

from common.config import PDF_ROOT


class PdfRepository:
    def book_dir(self, book: str) -> Path:
        return PDF_ROOT / book

    def list_books(self) -> list[str]:
        if not PDF_ROOT.is_dir():
            return []
        return sorted(d.name for d in PDF_ROOT.iterdir() if d.is_dir())
