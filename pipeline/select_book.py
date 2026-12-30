#!/usr/bin/env python3
"""01_pdf/配下の本を一覧表示し、ユーザーに対話的に1冊選ばせる。

選ばれた本の名前だけを標準出力に書く(Makefileが$$()で受け取れるように)。
一覧・案内メッセージは標準エラー出力に書く(標準出力に混ざらないようにするため)。
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PDF_ROOT = REPO_ROOT / "src" / "kindle-screenshots" / "01_pdf"


def main() -> int:
    books = sorted(d.name for d in PDF_ROOT.iterdir() if d.is_dir()) if PDF_ROOT.is_dir() else []
    if not books:
        print("ERROR: 01_pdf/に処理対象の本がありません。", file=sys.stderr)
        return 1

    print("=== 01_pdf/ の本を選んでください(トークン/クォータ制限のため1冊ずつ処理します) ===", file=sys.stderr)
    for i, name in enumerate(books, 1):
        print(f"  {i}) {name}", file=sys.stderr)

    while True:
        try:
            # input()のプロンプト引数は標準出力に書かれてしまい、Makefile側の
            # $$()が拾う結果(本の名前)に混ざる(実機で確認済みの不具合)。
            # プロンプト文字列は自前でstderrに出し、input()には引数を渡さない。
            print("番号を入力してください: ", end="", file=sys.stderr, flush=True)
            choice = input()
        except EOFError:
            print("ERROR: 入力が得られませんでした。", file=sys.stderr)
            return 1
        if choice.isdigit() and 1 <= int(choice) <= len(books):
            print(books[int(choice) - 1])
            return 0
        print(f"ERROR: 1〜{len(books)}の番号を入力してください。", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
