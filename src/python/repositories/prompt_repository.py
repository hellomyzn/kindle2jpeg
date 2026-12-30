#!/usr/bin/env python3
"""要約・Audio Overview生成に使うプロンプトファイルの解決順序(本別/章別/デフォルト)。"""
from __future__ import annotations

from pathlib import Path

from common.config import PDF_ROOT, PROMPTS_ROOT


class PromptRepository:
    def resolve(self, book: str, chapter: str, kind: str) -> Path:
        book_dir = PDF_ROOT / book
        candidates = [
            book_dir / f"{book}_{chapter}_{kind}_prompt.txt",
            book_dir / f"{kind}_prompt.txt",
            PROMPTS_ROOT / (
                "summary_prompt.txt" if kind == "summary" else "audio_overview_prompt.txt"
            ),
        ]
        for c in candidates:
            if c.is_file():
                return c
        raise FileNotFoundError(f"{kind}用プロンプトが見つかりません: {book}/{chapter}")
