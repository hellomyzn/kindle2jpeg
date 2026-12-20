#!/usr/bin/env python3
"""chapters.json内の章が上限ページ数を超えている場合、均等なページ数に分割する。

分割数は ceil(章のページ数 / 上限) で決め、章のページ数をその分割数で
できるだけ均等に(差が最大1ページになるように)割り振る。
例: 70ページ・上限30 -> 3分割 -> 24, 23, 23
分割後の章名は "<元の章名>-1", "<元の章名>-2", ... とする。
"""
import argparse
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MAX_PAGES = 30


def split_chapter(chapter: dict, max_pages: int) -> list[dict]:
    start, end = chapter["screenshot_range"]
    total = end - start + 1
    if total <= max_pages:
        return [chapter]

    num_parts = math.ceil(total / max_pages)
    base, remainder = divmod(total, num_parts)

    parts = []
    cursor = start
    for i in range(num_parts):
        size = base + (1 if i < remainder else 0)
        part_start = cursor
        part_end = cursor + size - 1
        parts.append(
            {
                "name": f'{chapter["name"]}-{i}',
                "title": f'{chapter.get("title", "")} ({i + 1}/{num_parts})',
                "screenshot_range": [part_start, part_end],
            }
        )
        cursor = part_end + 1
    return parts


def main() -> int:
    parser = argparse.ArgumentParser(description="長い章を均等なページ数に分割する")
    parser.add_argument("-b", "--book", required=True, help="本の名前(フォルダ名)")
    parser.add_argument(
        "--max-pages", type=int, default=DEFAULT_MAX_PAGES,
        help=f"1章あたりの上限ページ数(デフォルト: {DEFAULT_MAX_PAGES})"
    )
    args = parser.parse_args()

    chapters_file = (
        REPO_ROOT / "src" / "kindle-screenshots" / "00_screenshot" / args.book / "chapters.json"
    )
    if not chapters_file.is_file():
        print(f"ERROR: chapters.json が見つかりません: {chapters_file}", file=sys.stderr)
        return 1

    data = json.loads(chapters_file.read_text(encoding="utf-8"))
    original_chapters = data["chapters"]

    new_chapters = []
    print(f"=== 章の分割チェック(上限 {args.max_pages} ページ) ===")
    for chapter in original_chapters:
        start, end = chapter["screenshot_range"]
        total = end - start + 1
        parts = split_chapter(chapter, args.max_pages)
        if len(parts) == 1:
            print(f"  {chapter['name']:10s} {total:4d}ページ  -> 分割なし")
        else:
            sizes = [p["screenshot_range"][1] - p["screenshot_range"][0] + 1 for p in parts]
            names = ", ".join(p["name"] for p in parts)
            print(f"  {chapter['name']:10s} {total:4d}ページ  -> {len(parts)}分割({names}): {sizes}")
        new_chapters.extend(parts)

    data["chapters"] = new_chapters
    chapters_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nchapters.json を更新しました: {chapters_file.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
