#!/usr/bin/env python3
"""01_pdf/<book>/配下の冪等性キャッシュ(.notebook_id / .author / .sources/*.id)へのアクセス。

本単位で1つのノートブックを複数回の実行にまたがって使い回すための仕組み。
キャッシュがあれば再作成・再登録をスキップすることで、クォータ消費と
NotebookLM上のプロジェクト乱立を防ぐ(経緯: .steering/20261230-notebooklm-ingest-pipeline/)。
"""
from __future__ import annotations

from pathlib import Path

from common.config import PDF_ROOT


class CacheRepository:
    def notebook_id_path(self, book: str) -> Path:
        return PDF_ROOT / book / ".notebook_id"

    def author_path(self, book: str) -> Path:
        return PDF_ROOT / book / ".author"

    def source_id_path(self, book: str, chapter: str) -> Path:
        return PDF_ROOT / book / ".sources" / f"{chapter}.id"

    def read_notebook_id(self, book: str) -> str | None:
        path = self.notebook_id_path(book)
        return path.read_text(encoding="utf-8").strip() if path.is_file() else None

    def write_notebook_id(self, book: str, notebook_id: str) -> None:
        self.notebook_id_path(book).write_text(notebook_id + "\n", encoding="utf-8")

    def read_author(self, book: str) -> str | None:
        path = self.author_path(book)
        return path.read_text(encoding="utf-8").strip() if path.is_file() else None

    def write_author(self, book: str, author: str) -> None:
        self.author_path(book).write_text(author + "\n", encoding="utf-8")

    def read_source_id(self, book: str, chapter: str) -> str | None:
        path = self.source_id_path(book, chapter)
        return path.read_text(encoding="utf-8").strip() if path.is_file() else None

    def write_source_id(self, book: str, chapter: str, source_id: str) -> None:
        path = self.source_id_path(book, chapter)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source_id + "\n", encoding="utf-8")
