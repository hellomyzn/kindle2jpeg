#!/usr/bin/env python3
"""「本を読む」タスクMarkdownのテキスト操作(was update_task_chapters()/build_task_draft())。

ファイルI/Oを一切持たない純粋なテキスト操作として切り出してある(実際のfootprintsヴォルト
(ユーザーの実データ)を検証なしに直接書き換えていたのが従来の最もリスクの高い箇所だったため、
ここを先にユニットテストで固める方針)。読み書きはrepositories/footprints_repository.pyが担う。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from common.config import FOOTPRINTS_ROOT


def _block_end(lines: list[str], start_idx: int) -> int:
    i = start_idx + 1
    while i < len(lines) and lines[i].startswith("\t"):
        i += 1
    return i


def _chapter_present(chapter: str, block_text: str) -> bool:
    """「聞く」「要約を読む」ブロック内に、素のまま(プレースホルダ)またはリンク化済みで
    その章が既に存在するか。"""
    if re.search(rf"(?<![\w-]){re.escape(chapter)}(?![\w-])", block_text):
        return True
    return f"-{chapter}]" in block_text or f"_{chapter}]" in block_text


@dataclass
class TaskDocument:
    lines: list[str] = field(default_factory=list)

    @classmethod
    def from_text(cls, text: str) -> TaskDocument:
        return cls(lines=text.split("\n"))

    def to_text(self) -> str:
        return "\n".join(self.lines)

    def update_chapters(
        self, done_chapters: list[str], all_chapters: list[str], summary_paths: dict[str, Path],
    ) -> bool:
        """既存のタスクを、その時点までに分かっている情報で更新する。self.linesを直接書き換える。

        - 「聞く」: all_chaptersのうちまだ載っていない章を素のまま追記する
          (`make notebook`開始時に全章分のプレースホルダを作成済みのため、通常は追記不要)。
        - 「要約を読む」: 要約が整理済み(summary_pathsにある)章について、素のプレースホルダ
          (`- [ ] chNN`)を実際のリンクへ書き換える。まだ無い章があれば素のまま追記する。
        - 全章(all_chapters)の要約・Audioが完了済み(done_chapters)の場合、
          「要約する」「Audio化」をチェック済みにする。

        章を1つずつ(ch01→ch02→...)処理していく運用のため、全章完了前でも都度呼び出される。
        """
        lines = self.lines
        changed = False

        for i, line in enumerate(lines):
            if line.strip() == "- [ ] 聞く":
                end = _block_end(lines, i)
                block_text = "\n".join(lines[i + 1:end])
                missing = [c for c in all_chapters if not _chapter_present(c, block_text)]
                if missing:
                    lines[end:end] = [f"\t- [ ] {c}" for c in missing]
                    changed = True
                break

        for i, line in enumerate(lines):
            if line.strip() == "- [ ] 要約を読む":
                end = _block_end(lines, i)
                for j in range(i + 1, end):
                    m = re.match(r"^\t- \[([ x])\] (\S+)$", lines[j])
                    if m and m.group(2) in summary_paths:
                        path = summary_paths[m.group(2)]
                        lines[j] = f"\t- [{m.group(1)}] [{path.stem}]({path.relative_to(FOOTPRINTS_ROOT).as_posix()})"
                        changed = True
                block_text = "\n".join(lines[i + 1:end])
                missing_lines = []
                for c in all_chapters:
                    if _chapter_present(c, block_text):
                        continue
                    if c in summary_paths:
                        path = summary_paths[c]
                        missing_lines.append(f"\t- [ ] [{path.stem}]({path.relative_to(FOOTPRINTS_ROOT).as_posix()})")
                    else:
                        missing_lines.append(f"\t- [ ] {c}")
                if missing_lines:
                    lines[end:end] = missing_lines
                    changed = True
                break

        if set(done_chapters) >= set(all_chapters):
            for i, line in enumerate(lines):
                if line.strip() in ("- [ ] 要約する", "- [ ] Audio化"):
                    lines[i] = line.replace("- [ ]", "- [x]")
                    changed = True

        return changed


def build_task_draft_text(
    book: str, all_chapters: list[str], summary_paths: dict[str, Path], template_text: str,
) -> str:
    """「本を読む」タスクの下書きを作る。

    `make notebook`開始時点(どの章もまだ処理していない状態)でも呼べるよう、
    `summary_paths`に無い章は素のプレースホルダ(`- [ ] chNN`)のまま出す
    (後でTaskDocument.update_chapters()がリンクへ書き換える)。PDF化はこの時点で
    既に完了している(01_pdf/に章PDFが揃っているからこそ処理対象になる)ため
    チェック済みにするが、要約する/Audio化はこれから行うのでチェックしない。
    """
    frontmatter = template_text.split("# ", 1)[0]  # テンプレートのfrontmatter部分のみ流用
    frontmatter = frontmatter.replace("created_at:\n", f"created_at: {date.today().isoformat()}\n", 1)
    listen_items = "\n".join(f"\t- [ ] {c}" for c in all_chapters)
    read_items = "\n".join(
        f"\t- [ ] [{summary_paths[c].stem}]({summary_paths[c].relative_to(FOOTPRINTS_ROOT).as_posix()})"
        if c in summary_paths else f"\t- [ ] {c}"
        for c in all_chapters
    )
    return (
        frontmatter
        + f"# 「{book}」を読む\n"
        + "---\n\n"
        + "## Description\n\n"
        + f"「{book}」を読む\n\n\n"
        + "## Acceptance Criteria\n\n"
        + "- [x] PDF化\n"
        + "- [ ] Audio化\n"
        + "- [ ] 要約する\n"
        + "- [ ] 聞く\n"
        + listen_items + "\n"
        + "- [ ] 要約を読む\n"
        + read_items + "\n"
        + "- [ ] 本を読む\n\n"
        + "## Review\n\n"
        + "- Estimation variance\n\t- N/A\n"
        + "- Root cause\n\t- N/A\n"
        + "- Lessons learned\n\t- N/A\n\n\n"
        + "## Note\nN/A\n"
    )
