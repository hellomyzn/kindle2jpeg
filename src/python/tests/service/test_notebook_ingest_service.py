"""services/notebook_ingest_service.pyのサービス層テスト(リポジトリはモック)。

_process_chapter()がch00/ch99(除外対象の章)を渡された場合に即座に例外を送出し、
NotebookLM CLIを一切呼び出さないことを固定化する(Issue #8)。通常のingest()の
ループはtarget_chapters()で既に除外済みのchapterしか渡さないため、この経路は
将来の変更で誤って呼び出された場合の安全装置として機能する。
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from models.chapter import Chapter
from services.notebook_ingest_service import NotebookIngestService


def test_process_chapter_rejects_ch00_without_touching_cli() -> None:
    notebooklm_repo = MagicMock()
    footprints_repo = MagicMock()
    footprints_repo.summary_exists.return_value = False
    pdf_repo = MagicMock()
    pdf_repo.has_audio.return_value = False

    service = NotebookIngestService(
        pdf_repo=pdf_repo, notebooklm_repo=notebooklm_repo, footprints_repo=footprints_repo,
    )
    chapter = Chapter(name="ch00", pdf_path=Path("/fake/book_ch00.pdf"))

    with pytest.raises(AssertionError):
        service._process_chapter("book", chapter, 1, 1)

    notebooklm_repo.add_source.assert_not_called()
    notebooklm_repo.start_generate_audio.assert_not_called()
    footprints_repo.write_summary_markdown.assert_not_called()
