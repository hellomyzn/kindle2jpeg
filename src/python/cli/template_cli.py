#!/usr/bin/env python3
"""最薄のエントリポイント。argparseのみ、業務ロジックは書かない(was pipeline/chapters_template.py)。"""
from __future__ import annotations

import argparse

from controllers.template_controller import TemplateController


def main() -> int:
    parser = argparse.ArgumentParser(description="手動章分け用のテンプレートを作成する")
    parser.add_argument("-b", "--book", required=True, help="本の名前(フォルダ名)")
    args = parser.parse_args()
    return TemplateController().handle(book=args.book)


if __name__ == "__main__":
    raise SystemExit(main())
