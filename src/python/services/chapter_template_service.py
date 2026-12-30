#!/usr/bin/env python3
"""章分けの初回テンプレートを作成するサービス(was pipeline/chapters_template.py)。

章の境界特定はかつてClaude Codeに自動検出させていたが、精度が低く品質に問題があったため、
常に人間が目視で仕分ける方式に切り替えた(経緯: .steering/20261220-pipeline-design/decisions.md)。
"""
from __future__ import annotations

from dataclasses import dataclass

from common.config import REPO_ROOT
from repositories.screenshot_repository import ScreenshotRepository

TEMPLATE_CHAPTER_NAMES = tuple(f"ch{i:02d}" for i in range(11)) + ("ch99",)


@dataclass
class TemplateResult:
    book: str
    error: str | None = None
    already_existed: bool = False
    pending_dir: str = ""
    approved_dir: str = ""


class ChapterTemplateService:
    def __init__(self, screenshot_repo: ScreenshotRepository | None = None):
        self._screenshot_repo = screenshot_repo or ScreenshotRepository()

    def create_template(self, book: str) -> TemplateResult:
        repo = self._screenshot_repo
        if not repo.book_exists(book):
            return TemplateResult(book=book, error=f"{repo.book_dir(book)} が見つかりません。")

        already_existed = repo.has_pending(book)
        if not already_existed:
            repo.ensure_template_dirs(book, TEMPLATE_CHAPTER_NAMES)

        return TemplateResult(
            book=book,
            already_existed=already_existed,
            pending_dir=str(repo.pending_dir(book).relative_to(REPO_ROOT)),
            approved_dir=str(repo.approved_dir(book).relative_to(REPO_ROOT)),
        )
