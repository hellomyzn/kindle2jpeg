#!/usr/bin/env python3
"""notebook_ingest_service.ingest()の結果を表すDTO(was main()内の手動集計・bool戻り値)。"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from common.config import EXIT_ERROR, EXIT_OK, EXIT_QUOTA_EXCEEDED


class ChapterStatus(Enum):
    SKIPPED_EXISTING = "skipped_existing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ChapterOutcome:
    chapter: str
    status: ChapterStatus
    detail: str = ""


@dataclass
class GenerationResult:
    book: str
    status: str  # "not_found" | "no_target_chapters" | "quota_exceeded" | "completed" | "failed"
    chapters: list[ChapterOutcome] = field(default_factory=list)
    quota_message: str = ""
    book_dir: Path | None = None

    @property
    def exit_code(self) -> int:
        if self.status in ("not_found", "failed"):
            return EXIT_ERROR
        if self.status == "quota_exceeded":
            return EXIT_QUOTA_EXCEEDED
        return EXIT_OK
