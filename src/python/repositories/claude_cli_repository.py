#!/usr/bin/env python3
"""`claude -p`(ヘッドレス実行)のsubprocessラッパー(was run_claude_workflow())。

`.agents/skills/`配下のSKILL.mdはスラッシュコマンドではなく、またYAML frontmatter
(先頭の`---`)をそのまま`-p`に渡すとCLIがオプションと誤認してエラーになるため、
SKILL.mdが参照しているワークフロー本体ファイルの本文のみを渡す
(詳細: .steering/20261230-notebooklm-ingest-pipeline/blockers.md・decisions.md)。
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
import time
from pathlib import Path
from typing import Protocol

from common.config import CLAUDE_ALLOWED_TOOLS, CLAUDE_DISALLOWED_TOOLS, FOOTPRINTS_ROOT

# organize-books.mdの最終メッセージ末尾に出力される、各ファイルの処理結果のJSONオブジェクトを
# 抜き出すための正規表現。説明文やコードフェンスが前後に付いても、最後の"{"から末尾の"}"までを
# 貪欲マッチで取り出せば(入れ子のJSONを含め)正しい範囲になる想定(organize-books.md側にも
# 「このJSON以外の装飾を付けない」よう指示済みだが、念のため多少のゆらぎを許容する)。
_RESULTS_JSON_PATTERN = re.compile(r"\{.*\}", re.DOTALL)


class ClaudeCliPort(Protocol):
    """`claude -p`(ヘッドレス実行)への境界。

    CLIの出力形式変更に影響されうる外部依存であることを明示し、
    差し替え・モック化しやすくするためのPort(docs/development-guidelines.md参照)。
    """

    def run_workflow(self, intro: str, workflow_path: Path, budget: float) -> bool: ...
    def run_organize_books_workflow(
        self, intro: str, workflow_path: Path, budget: float
    ) -> tuple[bool, list[dict]]: ...


class ClaudeCliRepository:
    def __init__(self, logger: logging.Logger | None = None, cwd: Path | None = None):
        self._logger = logger or logging.getLogger("footprints_organize")
        self._cwd = cwd or FOOTPRINTS_ROOT

    def _run_claude(self, intro: str, workflow_path: Path, budget: float) -> tuple[bool, str]:
        prompt = f"{intro}\n\n{workflow_path.read_text(encoding='utf-8')}"
        cmd = [
            "claude",
            "-p",
            prompt,
            "--allowedTools",
            CLAUDE_ALLOWED_TOOLS,
            "--disallowedTools",
            CLAUDE_DISALLOWED_TOOLS,
            "--max-budget-usd",
            str(budget),
            "--verbose",
        ]
        self._logger.debug('$ claude -p "<%s>" --max-budget-usd %s', workflow_path.name, budget)
        start = time.monotonic()
        result = subprocess.run(cmd, cwd=self._cwd, capture_output=True, text=True)
        duration = time.monotonic() - start
        self._logger.debug(
            "  exit=%d (%.1fs) stdout=%s stderr=%s",
            result.returncode,
            duration,
            result.stdout.strip(),
            result.stderr.strip(),
        )
        if result.returncode != 0:
            self._logger.warning("  FAILED: %s", result.stderr.strip()[:1000])
            return False, result.stdout
        return True, result.stdout

    def run_workflow(self, intro: str, workflow_path: Path, budget: float) -> bool:
        ok, _ = self._run_claude(intro, workflow_path, budget)
        return ok

    def run_organize_books_workflow(self, intro: str, workflow_path: Path, budget: float) -> tuple[bool, list[dict]]:
        """organize-books.mdを実行し、最終メッセージ末尾のJSON(各ファイルの処理結果)を
        パースして返す。titleの自由記述をLLMが打ち直すことで表記揺れが起きる問題(実機で確認)
        を避けるため、organize_book.pyが出したJSONをLLMにそのまま転記させている。

        パースに失敗した場合(将来organize-books.md側の出力形式が変わった等)は空リストを返す。
        呼び出し元はこれを「構造化結果が得られなかった」とみなし、従来通りfind_organized_path()
        によるfrontmatter検索にフォールバックする。
        """
        ok, stdout = self._run_claude(intro, workflow_path, budget)
        if not ok:
            return False, []
        return True, self._parse_organize_results(stdout)

    def _parse_organize_results(self, stdout: str) -> list[dict]:
        match = _RESULTS_JSON_PATTERN.search(stdout)
        if match is None:
            self._logger.warning("  organize-booksの出力から結果JSONを抽出できませんでした。")
            return []
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            self._logger.warning("  organize-booksの出力の結果JSONがパースできませんでした。")
            return []
        results = data.get("results")
        return results if isinstance(results, list) else []
