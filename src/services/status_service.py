#!/usr/bin/env python3
"""パイプラインの現在の状態を集計するサービス(was pipeline/status.py)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from repositories.done_repository import DoneRepository
from repositories.footprints_status_repository import FootprintsStatusRepository
from repositories.pdf_repository import PdfRepository
from repositories.screenshot_repository import ScreenshotRepository


@dataclass
class StatusReport:
    screenshot_books: list[str] = field(default_factory=list)
    pdf_books: list[str] = field(default_factory=list)
    done_books: list[str] = field(default_factory=list)
    inbox_book_todo_tasks: list[Path] = field(default_factory=list)
    summarized_books: dict[str, list[Path]] = field(default_factory=dict)
    audio_books: list[str] = field(default_factory=list)


class StatusService:
    def __init__(
        self,
        screenshot_repo: ScreenshotRepository | None = None,
        pdf_repo: PdfRepository | None = None,
        done_repo: DoneRepository | None = None,
        footprints_status_repo: FootprintsStatusRepository | None = None,
    ):
        self._screenshot_repo = screenshot_repo or ScreenshotRepository()
        self._pdf_repo = pdf_repo or PdfRepository()
        self._done_repo = done_repo or DoneRepository()
        self._footprints_status_repo = footprints_status_repo or FootprintsStatusRepository()

    def render(self) -> StatusReport:
        done_repo = self._done_repo
        done_books = done_repo.list_books()
        return StatusReport(
            screenshot_books=self._screenshot_repo.list_books(),
            pdf_books=self._pdf_repo.list_books(),
            done_books=done_books,
            inbox_book_todo_tasks=self._footprints_status_repo.inbox_book_todo_tasks(),
            summarized_books=self._footprints_status_repo.summarized_books(),
            audio_books=[b for b in done_books if done_repo.has_audio(b)],
        )
