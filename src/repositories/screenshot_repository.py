#!/usr/bin/env python3
"""00_screenshot/<book>/ (スクショ・章振り分け中のステージ)へのファイルシステムアクセス。"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from common.config import SCREENSHOT_ROOT

PAGE_RE = re.compile(r"_Page(\d+)\.jpg$")


class ScreenshotRepository:
    def book_dir(self, book: str) -> Path:
        return SCREENSHOT_ROOT / book

    def list_books(self) -> list[str]:
        if not SCREENSHOT_ROOT.is_dir():
            return []
        return sorted(d.name for d in SCREENSHOT_ROOT.iterdir() if d.is_dir())

    def pending_dir(self, book: str) -> Path:
        return self.book_dir(book) / "00_pending"

    def approved_dir(self, book: str) -> Path:
        return self.book_dir(book) / "01_approved"

    def book_exists(self, book: str) -> bool:
        return self.book_dir(book).is_dir()

    def has_pending(self, book: str) -> bool:
        return self.pending_dir(book).is_dir()

    def ensure_template_dirs(self, book: str, chapter_names: tuple[str, ...]) -> None:
        pending_root = self.pending_dir(book)
        approved_root = self.approved_dir(book)
        pending_root.mkdir(parents=True, exist_ok=True)
        approved_root.mkdir(parents=True, exist_ok=True)
        for name in chapter_names:
            (pending_root / name).mkdir(parents=True, exist_ok=True)

    def approved_chapter_dirs(self, book: str) -> list[Path]:
        approved_root = self.approved_dir(book)
        if not approved_root.is_dir():
            return []
        return sorted(d for d in approved_root.iterdir() if d.is_dir())

    def remaining_pending_dirs(self, book: str) -> list[Path]:
        pending_root = self.pending_dir(book)
        if not pending_root.is_dir():
            return []
        return [d for d in pending_root.iterdir() if d.is_dir()]

    def page_num(self, path: Path) -> int:
        m = PAGE_RE.search(path.name)
        if not m:
            raise ValueError(f"ページ番号を抽出できないファイル: {path.name}")
        return int(m.group(1))

    def chapter_images(self, chapter_dir: Path) -> list[Path]:
        return sorted(chapter_dir.glob("*.jpg"), key=self.page_num)

    def original_screenshot_files(self, book: str) -> list[Path]:
        # 本の名前をglobパターンに埋め込まない(NFC/NFD正規化の不一致で一致しないことがある)。
        return list(self.book_dir(book).glob("*_Page*.jpg"))

    def delete_originals_and_approved(self, book: str) -> int:
        originals = self.original_screenshot_files(book)
        for f in originals:
            f.unlink()
        pending_root = self.pending_dir(book)
        if pending_root.is_dir():
            shutil.rmtree(pending_root)
        approved_root = self.approved_dir(book)
        if approved_root.is_dir():
            shutil.rmtree(approved_root)
        return len(originals)
