#!/usr/bin/env python3
"""パイプライン全体で使う設定値。

計算済みパス・プロトコル上の定数(REPO_ROOT, EXIT_*等)はここにPythonの定数として置く。
環境ごとに変わりうる・チューニングしうる値(FOOTPRINTS_ROOT, タイムアウト等)は
リポジトリ直下の`.env`から読み込む(優先順位: 実際のシェル環境変数 > .envの値 >
ここでのフォールバック)。この`.env`はkindle2jpeg.scpt(AppleScript)の設定とも共用する
単一ファイル(Python用に別ファイルを持たない)。

外部ライブラリ(python-dotenv等)は使わず、標準ライブラリのみで素朴な.envパーサーを実装する
(`KEY=VALUE`形式、`#`コメント・空行は無視する単純な仕様で足りるため)。
"""
from __future__ import annotations

import os
from pathlib import Path

# src/python/common/config.py -> common/ -> python/ -> src/ -> リポジトリルート
REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SRC_ROOT = REPO_ROOT / "src"
PYTHON_ROOT = SRC_ROOT / "python"
DATA_ROOT = PYTHON_ROOT / "data"

PDF_ROOT = DATA_ROOT / "kindle-screenshots" / "01_pdf"
DONE_ROOT = DATA_ROOT / "kindle-screenshots" / "02_done"
SCREENSHOT_ROOT = DATA_ROOT / "kindle-screenshots" / "00_screenshot"
LOGS_ROOT = DATA_ROOT / "logs"
PROMPTS_ROOT = DATA_ROOT / "prompts"

EXCLUDED_CHAPTERS = {"ch00", "ch99"}

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_QUOTA_EXCEEDED = 2


def _parse_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip()
    return values


_DOTENV_VALUES = _parse_dotenv(REPO_ROOT / ".env")


def _get(key: str, default: str) -> str:
    if key in os.environ:
        return os.environ[key]
    return _DOTENV_VALUES.get(key, default)


FOOTPRINTS_ROOT = Path(_get("FOOTPRINTS_ROOT", str(Path.home() / "projects" / "footprints")))
AUDIO_TIMEOUT_SECONDS = int(_get("AUDIO_TIMEOUT_SECONDS", "1200"))
SOURCE_ADD_TIMEOUT_SECONDS = int(_get("SOURCE_ADD_TIMEOUT_SECONDS", "180"))
AUDIO_POLL_INTERVAL_SECONDS = int(_get("AUDIO_POLL_INTERVAL_SECONDS", "15"))
CLAUDE_DEFAULT_BUDGET = float(_get("CLAUDE_DEFAULT_BUDGET", "2.0"))
CLAUDE_ALLOWED_TOOLS = _get("CLAUDE_ALLOWED_TOOLS", "Read,Write,Edit,Bash,Glob")
CLAUDE_DISALLOWED_TOOLS = _get("CLAUDE_DISALLOWED_TOOLS", "Task,Agent")

BOOKS_DIR = FOOTPRINTS_ROOT / "obsidian" / "020.reference" / "books"
TASKS_DIR = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks"
ORGANIZE_BOOKS_WORKFLOW = FOOTPRINTS_ROOT / "obsidian" / "000.config" / "prompts" / "reference" / "book" / "organize-books.md"
ORGANIZE_TASKS_WORKFLOW = FOOTPRINTS_ROOT / "obsidian" / "000.config" / "prompts" / "inbox" / "tasks" / "organize-tasks.md"
INBOX_BOOK_TEMPLATE = FOOTPRINTS_ROOT / "obsidian" / "000.config" / "templates" / "inbox-book.md"

# コンテナ内でfootprintsの020.reference/books/を書き込みマウントする想定のパス(Makefile参照)。
FOOTPRINTS_BOOKS_MOUNT = Path("/footprints-books")
