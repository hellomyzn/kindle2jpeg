#!/usr/bin/env python3
"""章分けの初回テンプレートを作成する(人間が手動で章ごとに仕分けるための準備)。

00_pending/・01_approved/ と、章分けのひな形(ch00/ch01/ch99)フォルダを作成し、
chapters.json に status="manual" を記録する(この本は既にテンプレート作成済みであり、
次回の make pdf 実行時に再度テンプレートを作り直さないようにするため)。

章の境界特定はかつてClaude Codeに自動検出させていたが、精度が低く品質に問題があったため、
常に人間が目視で仕分ける方式に切り替えた(経緯: .steering/20261220-pipeline-design/decisions.md)。
"""
import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

TEMPLATE_CHAPTER_NAMES = ("ch00", "ch01", "ch99")


def main() -> int:
    parser = argparse.ArgumentParser(description="手動章分け用のテンプレートを作成する")
    parser.add_argument("-b", "--book", required=True, help="本の名前(フォルダ名)")
    args = parser.parse_args()

    book_dir = REPO_ROOT / "src" / "kindle-screenshots" / "00_screenshot" / args.book
    pending_root = book_dir / "00_pending"
    approved_root = book_dir / "01_approved"
    chapters_file = book_dir / "chapters.json"

    pending_root.mkdir(parents=True, exist_ok=True)
    approved_root.mkdir(parents=True, exist_ok=True)
    for name in TEMPLATE_CHAPTER_NAMES:
        (pending_root / name).mkdir(parents=True, exist_ok=True)

    chapters_file.write_text(
        json.dumps({"status": "manual", "chapters": []}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    pending_rel = pending_root.relative_to(REPO_ROOT)
    approved_rel = approved_root.relative_to(REPO_ROOT)
    print("=" * 60)
    print("章分けテンプレートを作成しました。")
    print()
    print(f"[手動での章分けをお願いします] {pending_rel}/")
    print(f"  {args.book}_Page<N>.jpg を、章ごとに ch00(前付け)/ch01/ch02/.../ch99(索引・奥付)")
    print(f"  という名前のフォルダに仕分けてください(ch00/ch01/ch99 はひな形として作成済み)。")
    print("  1つの章が30枚を超える場合は chNN-0, chNN-1, ... のようにさらに分割してください。")
    print(f"  仕分けが終わったフォルダは {approved_rel}/ に移動(確定)してから、")
    print("  再度 make pdf を実行してください。")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
