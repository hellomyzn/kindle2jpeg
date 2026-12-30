#!/usr/bin/env python3
"""01_pdf/<book>/ (章PDF化完了・NotebookLM投入待ちのステージ)へのファイルシステムアクセス。

`img2pdf`/`pypdf`はコンテナ内にのみインストールされており、ホストのPython(3.9系、
status_cli/select_book_cliが使う)には入っていない。これらのメソッドを使わない
host実行パスまで壊さないよう、importはモジュール先頭ではなくメソッド内で遅延させる。
"""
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

    def chapter_pdf_path(self, book: str, chapter_name: str) -> Path:
        return self.book_dir(book) / f"{book}_{chapter_name}.pdf"

    def write_chapter_pdf(self, book: str, chapter_name: str, image_paths: list[Path]) -> Path:
        import img2pdf

        out_path = self.chapter_pdf_path(book, chapter_name)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(img2pdf.convert([str(p) for p in image_paths]))
        return out_path

    def count_pdf_pages(self, pdf_path: Path) -> int:
        from pypdf import PdfReader

        return len(PdfReader(str(pdf_path)).pages)
