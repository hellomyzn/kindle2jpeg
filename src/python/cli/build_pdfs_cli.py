#!/usr/bin/env python3
"""最薄のエントリポイント。argparseのみ、業務ロジックは書かない(was pipeline/build_chapter_pdfs.py)。"""
from __future__ import annotations

import argparse

from controllers.build_pdfs_controller import BuildPdfsController


def main() -> int:
    parser = argparse.ArgumentParser(description="承認済み画像フォルダから章PDFを作成する")
    parser.add_argument("-b", "--book", required=True, help="本の名前(フォルダ名)")
    args = parser.parse_args()
    return BuildPdfsController().handle(book=args.book)


if __name__ == "__main__":
    raise SystemExit(main())
