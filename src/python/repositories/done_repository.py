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

    def move_to_done(self, pdf_book_dir: Path) -> Path:
        """01_pdf/<book>/ を 02_done/<book>/ へ移動し、pdf/・audio/のサブフォルダに整理する。

        01_pdf/<book>/ 直下はPDFがフラットに置かれている(フェーズ1の既存構成)が、
        そのまま02_done/へ移すとPDFとaudio/フォルダが同じ階層に混在し分かりにくいため、
        02_done/へ移動するタイミングでのみ pdf/ サブフォルダを作りPDFをそこへまとめる
        (01_pdf/側の構成はフェーズ1の他スクリプトとの互換のため変更しない)。
        """
        DONE_ROOT.mkdir(parents=True, exist_ok=True)
        dest = self.book_dir(pdf_book_dir.name)
        pdf_book_dir.rename(dest)

        pdf_dir = dest / "pdf"
        pdf_dir.mkdir(exist_ok=True)
        for pdf in dest.glob("*.pdf"):
            pdf.rename(pdf_dir / pdf.name)

        # 処理中のみ使うキャッシュファイル(ノートブックID・ソースID・著者)は
        # 完了後は不要なので片付ける。
        (dest / ".notebook_id").unlink(missing_ok=True)
        (dest / ".author").unlink(missing_ok=True)
        sources_dir = dest / ".sources"
        if sources_dir.is_dir():
            for f in sources_dir.iterdir():
                f.unlink()
            sources_dir.rmdir()

        return dest
