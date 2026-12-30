#!/usr/bin/env python3
"""footprints_organize_service.ensure_task()/organize()の結果を表すDTO(was main()内のreturn値)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from common.config import EXIT_ERROR, EXIT_OK

_ERROR_STATUSES = (
    "not_found",
    "task_creation_failed",
    "organize_book_failed",
    "organized_path_missing",
)


@dataclass
class OrganizeResult:
    book: str
    status: str
    # ensure_task(): "not_found" | "no_target_chapters" |
    #                "task_already_exists" | "task_created" | "task_creation_failed"
    # organize():    "not_found" | "no_target_chapters" | "no_done_chapters" |
    #                "organize_book_failed" | "organized_path_missing" | "task_creation_failed" |
    #                "pending_remaining" | "moved_to_done"
    remaining_chapters: list[str] = field(default_factory=list)
    task_path: Path | None = None
    book_dir: Path | None = None

    @property
    def exit_code(self) -> int:
        if self.status in _ERROR_STATUSES:
            return EXIT_ERROR
        return EXIT_OK
