#!/usr/bin/env python3
"""承認済み画像からPDFを作成するサービス(was pipeline/build_chapter_pdfs.py)。

PDF作成後、ページ数(画像枚数)が一致することを検証してから、
元のスクショ・00_pending/・01_approved/ を削除する。安全のため、
00_pending/ に未承認の章が残っている場合は削除処理を一切行わない。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from repositories.done_repository import DoneRepository
from repositories.pdf_repository import PdfRepository
from repositories.screenshot_repository import ScreenshotRepository


@dataclass
class ChapterPdfOutcome:
    name: str
    skipped: bool = False
    image_count: int = 0
    page_count: int = 0
    ok: bool = True


@dataclass
class PdfBuildResult:
    book: str
    status: str  # "not_found" | "already_processed" | "template_not_created" |
    # "no_approved_images" | "no_results" | "mismatch" | "pending_remaining" | "success"
    chapters: list[ChapterPdfOutcome] = field(default_factory=list)
    remaining_pending_names: list[str] = field(default_factory=list)
    produced_count: int = 0
    deleted_originals_count: int = 0
    out_dir: Path | None = None
    approved_dir: Path | None = None
    screenshot_dir: Path | None = None


class PdfBuildService:
    def __init__(
        self,
        screenshot_repo: ScreenshotRepository | None = None,
        pdf_repo: PdfRepository | None = None,
        done_repo: DoneRepository | None = None,
    ):
        self._screenshot_repo = screenshot_repo or ScreenshotRepository()
        self._pdf_repo = pdf_repo or PdfRepository()
        self._done_repo = done_repo or DoneRepository()

    def build(self, book: str) -> PdfBuildResult:
        screenshot_repo = self._screenshot_repo
        pdf_repo = self._pdf_repo
        done_repo = self._done_repo

        if not screenshot_repo.book_exists(book):
            if pdf_repo.book_dir(book).is_dir() or done_repo.book_dir(book).is_dir():
                return PdfBuildResult(book=book, status="already_processed")
            return PdfBuildResult(
                book=book, status="not_found", screenshot_dir=screenshot_repo.book_dir(book)
            )

        if not screenshot_repo.has_pending(book):
            return PdfBuildResult(book=book, status="template_not_created")

        approved_root = screenshot_repo.approved_dir(book)
        if not approved_root.is_dir() or not any(approved_root.glob("*/*.jpg")):
            return PdfBuildResult(book=book, status="no_approved_images", approved_dir=approved_root)

        chapter_dirs = screenshot_repo.approved_chapter_dirs(book)

        # 01_pdf/<book>/ はresultsが空でも(全章スキップでも)作成する(元実装と同じ挙動)。
        out_dir = pdf_repo.book_dir(book)
        out_dir.mkdir(parents=True, exist_ok=True)

        chapters: list[ChapterPdfOutcome] = []
        produced: list[ChapterPdfOutcome] = []
        all_ok = True
        for chapter_dir in chapter_dirs:
            name = chapter_dir.name
            images = screenshot_repo.chapter_images(chapter_dir)
            if not images:
                chapters.append(ChapterPdfOutcome(name=name, skipped=True))
                continue

            out_path = pdf_repo.write_chapter_pdf(book, name, images)
            page_count = pdf_repo.count_pdf_pages(out_path)
            ok = page_count == len(images)
            all_ok = all_ok and ok
            outcome = ChapterPdfOutcome(name=name, image_count=len(images), page_count=page_count, ok=ok)
            chapters.append(outcome)
            produced.append(outcome)

        if not produced:
            return PdfBuildResult(book=book, status="no_results", chapters=chapters)

        if not all_ok:
            return PdfBuildResult(book=book, status="mismatch", chapters=chapters)

        remaining_pending = screenshot_repo.remaining_pending_dirs(book)
        if remaining_pending:
            return PdfBuildResult(
                book=book,
                status="pending_remaining",
                chapters=chapters,
                remaining_pending_names=[d.name for d in remaining_pending],
            )

        deleted_count = screenshot_repo.delete_originals_and_approved(book)
        return PdfBuildResult(
            book=book,
            status="success",
            chapters=chapters,
            produced_count=len(produced),
            deleted_originals_count=deleted_count,
            out_dir=out_dir,
        )
