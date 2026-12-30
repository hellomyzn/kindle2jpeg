#!/usr/bin/env python3
"""`claude -p`(ヘッドレス実行)のsubprocessラッパー(was run_claude_workflow())。

`.agents/skills/`配下のSKILL.mdはスラッシュコマンドではなく、またYAML frontmatter
(先頭の`---`)をそのまま`-p`に渡すとCLIがオプションと誤認してエラーになるため、
SKILL.mdが参照しているワークフロー本体ファイルの本文のみを渡す
(詳細: .steering/20261230-notebooklm-ingest-pipeline/blockers.md・decisions.md)。
"""
from __future__ import annotations

import logging
import subprocess
import time
from pathlib import Path

from common.config import CLAUDE_ALLOWED_TOOLS, CLAUDE_DISALLOWED_TOOLS, FOOTPRINTS_ROOT


class ClaudeCliRepository:
    def __init__(self, logger: logging.Logger | None = None, cwd: Path | None = None):
        self._logger = logger or logging.getLogger("footprints_organize")
        self._cwd = cwd or FOOTPRINTS_ROOT

    def run_workflow(self, intro: str, workflow_path: Path, budget: float) -> bool:
        prompt = f"{intro}\n\n{workflow_path.read_text(encoding='utf-8')}"
        cmd = [
            "claude", "-p", prompt,
            "--allowedTools", CLAUDE_ALLOWED_TOOLS,
            "--disallowedTools", CLAUDE_DISALLOWED_TOOLS,
            "--max-budget-usd", str(budget),
            "--verbose",
        ]
        self._logger.debug("$ claude -p \"<%s>\" --max-budget-usd %s", workflow_path.name, budget)
        start = time.monotonic()
        result = subprocess.run(cmd, cwd=self._cwd, capture_output=True, text=True)
        duration = time.monotonic() - start
        self._logger.debug(
            "  exit=%d (%.1fs) stdout=%s stderr=%s",
            result.returncode, duration, result.stdout.strip(), result.stderr.strip(),
        )
        if result.returncode != 0:
            self._logger.warning("  FAILED: %s", result.stderr.strip()[:1000])
            return False
        return True
