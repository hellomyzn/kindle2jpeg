#!/usr/bin/env python3
"""02_done/<book>/ (NotebookLM投入完了のステージ)へのファイルシステムアクセス。"""
from __future__ import annotations

from pathlib import Path

from common.config import DONE_ROOT


class DoneRepository:
    def book_dir(self, book: str) -> Path:
        return DONE_ROOT / book

    def list_books(self) -> list[str]:
        if not DONE_ROOT.is_dir():
            return []
        return sorted(d.name for d in DONE_ROOT.iterdir() if d.is_dir())

    def has_audio(self, book: str) -> bool:
        audio_dir = self.book_dir(book) / "audio"
        return audio_dir.is_dir() and any(audio_dir.glob("*.m4a"))
