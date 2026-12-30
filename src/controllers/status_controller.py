#!/usr/bin/env python3
"""statusの表示(旧pipeline/status.pyと同じテキスト形式を維持する)。"""
from __future__ import annotations

from common.config import FOOTPRINTS_ROOT
from services.status_service import StatusReport, StatusService


class StatusController:
    def __init__(self, service: StatusService | None = None):
        self._service = service or StatusService()

    def handle(self) -> int:
        report = self._service.render()
        print(self._render(report), end="")
        return 0

    def _render(self, report: StatusReport) -> str:
        lines: list[str] = []
        lines += self._render_stage("00_screenshot", "スクショ・章振り分け中", report.screenshot_books)
        lines += self._render_stage("01_pdf", "PDF化完了・NotebookLM投入待ち", report.pdf_books)
        lines += self._render_stage("02_done", "NotebookLM投入完了", report.done_books)

        lines.append(f"=== footprints: inbox/book タグのTODOタスク : {len(report.inbox_book_todo_tasks)}件 ===")
        for p in sorted(report.inbox_book_todo_tasks):
            lines.append(f"  - {p.relative_to(FOOTPRINTS_ROOT)}")
        lines.append("")

        lines.append(f"=== footprints: 要約済みの本 : {len(report.summarized_books)}タイトル ===")
        for slug in sorted(report.summarized_books):
            lines.append(f"  - {slug}: {len(report.summarized_books[slug])}件")
        lines.append("")

        lines.append(f"=== Audio Overview化済みの本 : {len(report.audio_books)}冊 ===")
        for name in report.audio_books:
            lines.append(f"  - {name}")
        lines.append("")

        return "\n".join(lines) + "\n"

    def _render_stage(self, stage_name: str, label: str, books: list[str]) -> list[str]:
        lines = [f"=== {stage_name} ({label}) : {len(books)}冊 ==="]
        for name in books:
            lines.append(f"  - {name}")
        lines.append("")
        return lines
