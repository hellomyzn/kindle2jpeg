#!/usr/bin/env python3
"""footprintsヴォルトの020.reference/books/・070.inbox/075.tasks/への読み書き。

読み取り専用のダッシュボード集計(status.py向け)は repositories/footprints_status_repository.py
に分離している。こちらは要約の生MD・「本を読む」タスクの書き込みを行う、書き込み側の境界。
books_dir/tasks_dirはコンテナ内(notebook_ingest、書き込みマウント経由)とホスト上
(footprints_organize、ヴォルトへ直接アクセス)の両方から使われるため、呼び出し側が
用途に応じて渡す(デフォルトはコンテナ内マウントパス)。
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path

from common.config import FOOTPRINTS_BOOKS_MOUNT, INBOX_BOOK_TEMPLATE, TASKS_DIR
from models.chapter import is_excluded_chapter
from models.task_document import TaskDocument


def _normalize_for_match(text: str | None) -> str | None:
    # 比較前にtitle/見出しの表記ゆれを吸収する。2種類の原因に対応する:
    # (1) macOS(APFS、NFD)とDockerコンテナ内(NFC)で、book名の正規化形式が食い違う
    #     呼び出し元があり、titleにその食い違いがそのまま反映されることがある(実機で確認:
    #     select_book_cli.pyがNFDを返す一方、過去の実行でNFC表記のまま書き込まれたtitleが
    #     残っている等)。
    # (2) organize-book/organize-taskワークフロー(claude -p、`000.config/prompts/...`、
    #     このリポジトリ外のfootprintsヴォルト側の定義)が、タグ付け・リネーム・整形時に
    #     titleへ空白を挿入してしまうことがある(実機で確認)。
    if text is None:
        return None
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", text))


class FootprintsRepository:
    def __init__(self, books_dir: Path | None = None, tasks_dir: Path | None = None):
        self._books_dir = books_dir or FOOTPRINTS_BOOKS_MOUNT
        self._tasks_dir = tasks_dir or TASKS_DIR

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

    def find_organized_path(self, book: str, chapter: str) -> Path | None:
        """organize-book済みの最終ファイル(YYYY/MM配下)を探す。"""
        if not self._books_dir.is_dir():
            return None
        for path in self._books_dir.rglob("*.md"):
            if path.parent == self._books_dir:
                continue  # 直下はまだ未整理の生MD
            title, ch = self.read_frontmatter_title_chapter(path)
            if _normalize_for_match(title) == _normalize_for_match(book) and ch == chapter:
                return path
        return None

    def summary_exists(self, book: str, chapter: str) -> bool:
        """未整理の生MD、またはorganize-book済みの最終ファイルのいずれかが既にあるか。"""
        return self.raw_summary_path(book, chapter).exists() or self.find_organized_path(book, chapter) is not None

    def write_summary_markdown(self, book: str, chapter: str, author: str, body: str) -> Path:
        # ch00/ch99(前付け・索引奥付)は要約化の対象外。誤って書き込まれることがないよう、
        # 呼び出し元の判定ミスに関わらずここでも明示的に検査する(Issue #8)。
        if is_excluded_chapter(chapter):
            raise AssertionError(f"ch00/ch99(除外対象の章)の要約を書き込もうとしました: book={book}, chapter={chapter}")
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

    def find_task_path(self, book: str) -> Path | None:
        if not self._tasks_dir.is_dir():
            return None
        target_heading = _normalize_for_match(f"# 「{book}」を読む")
        for path in self._tasks_dir.rglob("*.md"):
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if target_heading in _normalize_for_match(text):
                return path
        return None

    def task_draft_path(self, book: str) -> Path:
        return self._tasks_dir / f"{book}_task_raw.md"

    def write_task_draft(self, book: str, content: str) -> Path:
        path = self.task_draft_path(book)
        path.write_text(content, encoding="utf-8")
        return path

    def read_task_document(self, path: Path) -> TaskDocument:
        return TaskDocument.from_text(path.read_text(encoding="utf-8"))

    def write_task_document(self, path: Path, document: TaskDocument) -> None:
        path.write_text(document.to_text(), encoding="utf-8")

    def read_inbox_book_template(self) -> str:
        return INBOX_BOOK_TEMPLATE.read_text(encoding="utf-8")
