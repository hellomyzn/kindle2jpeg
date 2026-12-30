#!/usr/bin/env python3
"""footprintsヴォルトの020.reference/books/への書き込み・既存要約の走査(was read_frontmatter_title_chapter()等)。

読み取り専用のダッシュボード集計(status.py向け)は repositories/footprints_status_repository.py
に分離している。こちらは要約の生MD書き込みを行う、書き込み側の境界。
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from common.config import FOOTPRINTS_BOOKS_MOUNT


class FootprintsRepository:
    def __init__(self, books_dir: Path | None = None):
        self._books_dir = books_dir or FOOTPRINTS_BOOKS_MOUNT

    def raw_summary_path(self, book: str, chapter: str) -> Path:
        return self._books_dir / f"{book}_{chapter}_raw.md"

    def read_frontmatter_title_chapter(self, path: Path) -> tuple[str | None, str | None]:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return None, None
        if not text.startswith("---"):
            return None, None
        parts = text.split("---", 2)
        if len(parts) < 3:
            return None, None
        title = chapter = None
        for line in parts[1].splitlines():
            if line.startswith("title:"):
                title = line.split(":", 1)[1].strip() or None
            elif line.startswith("chapter:"):
                chapter = line.split(":", 1)[1].strip() or None
        return title, chapter

    def summary_exists(self, book: str, chapter: str) -> bool:
        """未整理の生MD、またはorganize-book済みの最終ファイルのいずれかが既にあるか。"""
        if self.raw_summary_path(book, chapter).exists():
            return True
        if not self._books_dir.is_dir():
            return False
        for path in self._books_dir.rglob("*.md"):
            title, ch = self.read_frontmatter_title_chapter(path)
            if title == book and ch == chapter:
                return True
        return False

    def write_summary_markdown(self, book: str, chapter: str, author: str, body: str) -> Path:
        self._books_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.raw_summary_path(book, chapter)
        frontmatter = (
            "---\n"
            f"title: {book}\n"
            f"author: {author}\n"
            f"chapter: {chapter}\n"
            f"created_at: {date.today().isoformat()}\n"
            "tags:\n"
            "---\n"
        )
        content = f"# {book}（{chapter}）\n\n{body}\n"
        out_path.write_text(frontmatter + "\n" + content, encoding="utf-8")
        return out_path
