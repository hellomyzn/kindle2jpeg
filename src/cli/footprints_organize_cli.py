#!/usr/bin/env python3
"""最薄のエントリポイント。argparseのみ、業務ロジックは書かない(was pipeline/footprints_organize.py)。"""
from __future__ import annotations

import argparse
from pathlib import Path

from common.config import CLAUDE_DEFAULT_BUDGET
from controllers.footprints_organize_controller import FootprintsOrganizeController


def main() -> int:
    parser = argparse.ArgumentParser(description="footprints連携(organize-book/organize-task呼び出し・02_done移動)")
    parser.add_argument("--book", required=True, help="対象の本の名前(01_pdf/配下のフォルダ名)")
    parser.add_argument("--budget", type=float, default=CLAUDE_DEFAULT_BUDGET, help="claude -p 1回あたりの--max-budget-usd")
    parser.add_argument("--log-file", type=Path, default=None, help="詳細ログの出力先(省略時はコンソールのみ)")
    parser.add_argument(
        "--ensure-task", action="store_true",
        help="処理を始める前に「本を読む」タスクだけを先に作る(無ければ作成、あれば何もしない)",
    )
    args = parser.parse_args()
    return FootprintsOrganizeController().handle(
        book=args.book, budget=args.budget, log_file=args.log_file, ensure_task=args.ensure_task,
    )


if __name__ == "__main__":
    raise SystemExit(main())
