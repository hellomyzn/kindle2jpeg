#!/usr/bin/env python3
"""footprintsヴォルトの読み取り専用ダッシュボード集計(status.py専用)。

フルYAML frontmatter解析(タグ・ステータス等の任意フィールド)が必要なため、
`repositories/footprints_repository.py`(要約・タスクファイルのtitle/chapterの
軽量パース、notebook_ingest/footprints_organizeの書き込みフローが使う)とは
意図的に分離している。書き込み能力を持つリポジトリに、読み取り専用の
ダッシュボード表示が依存しないようにするため。
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from common.config import FOOTPRINTS_ROOT

FILENAME_RE = re.compile(r"^\d{8}_(.+?)(?:-ch\d+)?\.md$")


class FootprintsStatusRepository:
    def read_frontmatter(self, path: Path) -> dict:
        text = path.read_text(encoding="utf-8", errors="ignore")
        if not text.startswith("---"):
            return {}
        parts = text.split("---", 2)
        if len(parts) < 3:
            return {}
        try:
            data = yaml.safe_load(parts[1])
        except yaml.YAMLError:
            return {}
        return data if isinstance(data, dict) else {}

    def _as_list(self, value) -> list:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]

    def inbox_book_todo_tasks(self) -> list[Path]:
        tasks_dir = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks"
        matched = []
        if tasks_dir.is_dir():
            for md_path in tasks_dir.rglob("*.md"):
                fm = self.read_frontmatter(md_path)
                tags = self._as_list(fm.get("tags"))
                status = [str(s) for s in self._as_list(fm.get("status"))]
                if "inbox/book" in tags and "1.TODO" in status:
                    matched.append(md_path)
        return sorted(matched)

    def summarized_books(self) -> dict[str, list[Path]]:
        books_dir = FOOTPRINTS_ROOT / "obsidian" / "020.reference" / "books"
        by_slug: dict[str, list[Path]] = {}
        if books_dir.is_dir():
            for md_path in books_dir.rglob("*.md"):
                m = FILENAME_RE.match(md_path.name)
                slug = m.group(1) if m else md_path.stem
                by_slug.setdefault(slug, []).append(md_path)
        return by_slug
