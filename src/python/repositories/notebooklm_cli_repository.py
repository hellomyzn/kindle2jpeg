#!/usr/bin/env python3
"""`notebooklm`(notebooklm-py、非公式ライブラリ)CLIのsubprocessラッパー(was run()と各呼び出し箇所)。

QUOTA_ERROR_PATTERNSはこのCLIの出力解釈に特化した関心事のため、common/config.pyではなく
ここに置く(実機で新しいエラー文言が見つかり次第ここに追記する)。
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
import time
from pathlib import Path
from typing import Protocol

from models.exceptions import NotebookNotFound, QuotaExceeded

QUOTA_ERROR_PATTERNS = re.compile(
    r"quota|rate.?limit|429|resource.?exhausted|too many requests|limit exceeded",
    re.IGNORECASE,
)

# キャッシュ済みの.notebook_idが指すノートブックが、NotebookLM側で既に存在しない場合の文言
# (実機で確認: 削除/消失など外部要因で起きうる準正常ケース。Googleアカウント複数ログイン時の
# ルーティングミスマッチを示唆する注意書きが付くこともあるが、本リポジトリ側では原因の切り分けは
# 行わず、「見つからなかった」事実のみを扱う)。
NOTEBOOK_NOT_FOUND_PATTERN = re.compile(r"notebook not found", re.IGNORECASE)


class NotebooklmCliPort(Protocol):
    """`notebooklm`(notebooklm-py、非公式ライブラリ)CLIへの境界。

    非公式ライブラリゆえ仕様変更で壊れうる外部依存であることを明示し、
    差し替え・モック化しやすくするためのPort(docs/development-guidelines.md参照)。
    """

    def create_notebook(self, name: str) -> str: ...
    def use_notebook(self, notebook_id: str) -> None: ...
    def add_source(self, pdf_path: Path, timeout: int) -> str: ...
    def wait_source(self, source_id: str, timeout: int) -> None: ...
    def ask(self, prompt_file: Path, source_id: str) -> str: ...
    def ask_text(self, text: str, source_id: str) -> str: ...
    def start_generate_audio(self, prompt_file: Path, source_id: str) -> str: ...
    def poll_artifact(self, task_id: str) -> dict: ...
    def download_audio(self, out_path: Path, artifact_id: str) -> None: ...


class NotebooklmCliRepository:
    def __init__(self, logger: logging.Logger | None = None):
        self._logger = logger or logging.getLogger("notebook_ingest")

    def _run(self, cmd: list[str]) -> subprocess.CompletedProcess:
        self._logger.debug("$ %s", " ".join(cmd))
        start = time.monotonic()
        result = subprocess.run(cmd, capture_output=True, text=True)
        duration = time.monotonic() - start
        self._logger.debug(
            "  exit=%d (%.1fs) stdout=%s stderr=%s",
            result.returncode,
            duration,
            result.stdout.strip()[:2000],
            result.stderr.strip()[:2000],
        )
        if result.returncode != 0:
            combined = f"{result.stdout}\n{result.stderr}"
            if QUOTA_ERROR_PATTERNS.search(combined):
                raise QuotaExceeded(combined.strip()[:500])
            if NOTEBOOK_NOT_FOUND_PATTERN.search(combined):
                raise NotebookNotFound(combined.strip()[:500])
            raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)
        return result

    def create_notebook(self, name: str) -> str:
        result = self._run(["notebooklm", "create", name, "--use", "--json"])
        return json.loads(result.stdout)["notebook"]["id"]

    def use_notebook(self, notebook_id: str) -> None:
        self._run(["notebooklm", "use", notebook_id])

    def add_source(self, pdf_path: Path, timeout: int) -> str:
        result = self._run(
            [
                "notebooklm",
                "source",
                "add",
                str(pdf_path),
                "--timeout",
                str(timeout),
                "--json",
            ]
        )
        return json.loads(result.stdout)["source"]["id"]

    def wait_source(self, source_id: str, timeout: int) -> None:
        # source addは登録を開始するだけで、索引付けが終わるまで非同期。索引完了前にaskすると
        # 「ソースが1件も無い」という空の回答が返ってくる(実機で確認済みの不具合)。
        self._run(["notebooklm", "source", "wait", source_id, "--timeout", str(timeout)])

    def ask(self, prompt_file: Path, source_id: str) -> str:
        # --jsonを使わないと、回答の前後に「Continuing conversation...」
        # 「Resumed conversation: ...」といった会話継続の案内文が混ざる(実機で確認済みの不具合)。
        result = self._run(
            [
                "notebooklm",
                "ask",
                "--prompt-file",
                str(prompt_file),
                "-s",
                source_id,
                "--json",
            ]
        )
        return json.loads(result.stdout)["answer"]

    def ask_text(self, text: str, source_id: str) -> str:
        result = self._run(["notebooklm", "ask", "-s", source_id, text, "--json"])
        return json.loads(result.stdout)["answer"]

    def start_generate_audio(self, prompt_file: Path, source_id: str) -> str:
        result = self._run(
            [
                "notebooklm",
                "generate",
                "audio",
                "--prompt-file",
                str(prompt_file),
                "--language",
                "ja",
                "-s",
                source_id,
                "--no-wait",
                "--json",
            ]
        )
        return json.loads(result.stdout)["task_id"]

    def poll_artifact(self, task_id: str) -> dict:
        result = self._run(["notebooklm", "artifact", "poll", task_id, "--json"])
        return json.loads(result.stdout)

    def download_audio(self, out_path: Path, artifact_id: str) -> None:
        # task_id(generate audioの戻り値)はartifact_idとしてそのまま使える(CLIのpoll/wait
        # コマンドのヘルプに明記されている仕様)。--artifactで明示的に指定することで、
        # Audio生成を複数章並行させた場合でも「最新のAudio」ではなく確実にその章のものを取得する
        # (Issue #5: 章とAudioの対応付けを誤らないようにするための要件)。
        self._run(
            [
                "notebooklm",
                "download",
                "audio",
                str(out_path),
                "--artifact",
                artifact_id,
                "--force",
            ]
        )
