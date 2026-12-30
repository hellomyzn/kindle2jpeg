#!/usr/bin/env python3
"""cli/footprints_organize_cli.pyから渡された引数を受け、serviceを呼び、終了コードを決める。"""
from __future__ import annotations

from pathlib import Path

from common.logging_setup import setup_logging
from models.organize_result import OrganizeResult
from services.footprints_organize_service import FootprintsOrganizeService


class FootprintsOrganizeController:
    def __init__(self, service: FootprintsOrganizeService | None = None):
        self._service = service

    def handle(self, book: str, budget: float, log_file: Path | None, ensure_task: bool) -> int:
        logger = setup_logging("footprints_organize", log_file)
        service = self._service or FootprintsOrganizeService(logger=logger)
        if ensure_task:
            result = service.ensure_task(book, budget)
        else:
            result = service.organize(book, budget)
        return self._render(result, logger)

    def _render(self, result: OrganizeResult, logger) -> int:
        if result.status == "not_found":
            logger.warning(f"ERROR: {result.book_dir} が見つかりません。")
        elif result.status == "no_target_chapters":
            logger.info("NOTE: 対象章なし(ch00/ch99のみ、またはPDFなし)")
        elif result.status == "task_already_exists":
            logger.info(f"NOTE: 「{result.book}」を読むタスクは既に存在します(作成をスキップ)")
        elif result.status == "no_done_chapters":
            logger.info("NOTE: 要約・Audioがそろっている章がまだありません。make notebookを実行してください。")
        elif result.status == "pending_remaining":
            logger.info(f"NOTE: まだ要約・Audioがそろっていない章があります({result.remaining_chapters})。")
            logger.info("再度 make notebook を実行して続行してください(02_done/への移動は全章完了後)。")
        return result.exit_code
