#!/usr/bin/env python3
"""cli/notebook_ingest_cli.pyから渡された引数を受け、serviceを呼び、終了コードを決める。

章ごとの進捗ログはservice自身がリアルタイムに出力する(ここでは最終状態(本が見つからない/
対象章なし)のみ描画する)。
"""
from __future__ import annotations

from pathlib import Path

from common.logging_setup import setup_logging
from models.generation_result import GenerationResult
from services.notebook_ingest_service import NotebookIngestService


class NotebookIngestController:
    def __init__(self, service: NotebookIngestService | None = None):
        self._service = service

    def handle(self, book: str, log_file: Path | None) -> int:
        logger = setup_logging("notebook_ingest", log_file)
        service = self._service or NotebookIngestService(logger=logger)
        result = service.ingest(book)
        return self._render(result, logger)

    def _render(self, result: GenerationResult, logger) -> int:
        if result.status == "not_found":
            logger.info(f"ERROR: {result.book_dir} が見つかりません。")
        elif result.status == "no_target_chapters":
            logger.info("NOTE: 対象章なし(ch00/ch99のみ、またはPDFなし)")
        return result.exit_code
