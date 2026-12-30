#!/usr/bin/env python3
"""最薄のエントリポイント。argparseのみ、業務ロジックは書かない(was pipeline/notebooklm_runner.py)。"""
from __future__ import annotations

import argparse
from pathlib import Path

from controllers.notebook_ingest_controller import NotebookIngestController


def main() -> int:
    parser = argparse.ArgumentParser(
        description="01_pdf/<book>/の章PDFをNotebookLMで要約・Audio Overview生成する"
    )
    parser.add_argument("command", choices=["ingest"], help="実行するコマンド")
    parser.add_argument("--book", required=True, help="処理する本の名前(01_pdf/配下のフォルダ名)")
    parser.add_argument("--log-file", type=Path, default=None, help="詳細ログの出力先(省略時はコンソールのみ)")
    args = parser.parse_args()
    return NotebookIngestController().handle(book=args.book, log_file=args.log_file)


if __name__ == "__main__":
    raise SystemExit(main())
