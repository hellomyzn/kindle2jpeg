#!/usr/bin/env python3
"""スクショを章ごとのフォルダ(00_pending/<name>/)にコピーで振り分ける。

元画像(<book>_Page<N>.jpg)は一切削除・移動しない(コピーのみ)。
既に 01_approved/<name>/ に振り分け済みの章は再振り分けしない(スキップする)。
振り分け後、対象となった原本画像との枚数一致・欠落・重複がないことを自動検証する。
"""
import argparse
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGE_RE = re.compile(r"_Page(\d+)\.jpg$")


def page_num(path: Path) -> int:
    m = PAGE_RE.search(path.name)
    if not m:
        raise ValueError(f"ページ番号を抽出できないファイル: {path.name}")
    return int(m.group(1))


def main() -> int:
    parser = argparse.ArgumentParser(description="スクショを章ごとのフォルダに振り分ける")
    parser.add_argument("-b", "--book", required=True, help="本の名前(フォルダ名)")
    args = parser.parse_args()

    book_dir = REPO_ROOT / "src" / "kindle-screenshots" / "00_screenshot" / args.book
    chapters_file = book_dir / "chapters.json"
    pending_root = book_dir / "00_pending"
    approved_root = book_dir / "01_approved"

    if not book_dir.is_dir():
        print(f"ERROR: 本のフォルダが見つかりません: {book_dir}", file=sys.stderr)
        return 1
    if not chapters_file.is_file():
        print(f"ERROR: chapters.json が見つかりません: {chapters_file}", file=sys.stderr)
        return 1

    chapters = json.loads(chapters_file.read_text(encoding="utf-8"))["chapters"]

    # 章定義の整合性チェック(連続していて、重複・隙間がないか)
    ranges = sorted((c["screenshot_range"][0], c["screenshot_range"][1], c["name"]) for c in chapters)
    expected_start = 1
    for start, end, name in ranges:
        if start != expected_start:
            print(
                f"ERROR: chapters.json に隙間/重複があります(章 '{name}' は {start} から始まるが、"
                f"期待値は {expected_start})",
                file=sys.stderr,
            )
            return 1
        expected_start = end + 1

    # 既に承認済み(01_approved/<name>/に画像あり)の章は再振り分けの対象から除外する
    def already_approved(name: str) -> bool:
        d = approved_root / name
        return d.is_dir() and any(d.glob("*.jpg"))

    target_chapters = [c for c in chapters if not already_approved(c["name"])]
    skipped_chapters = [c["name"] for c in chapters if already_approved(c["name"])]

    # 元画像一覧(book_dir直下のみ。00_pending/01_approved配下は対象外)
    # 注意: パターンに本の名前(args.book)を埋め込まない。
    # macOSはファイル名をNFD(分解形)で保持するが、シェル/Makefile経由の引数はNFC(合成形)で
    # 渡ってくることがあり、文字列として不一致になりglobがマッチしなくなるため。
    originals = sorted(book_dir.glob("*_Page*.jpg"), key=page_num)
    if not originals:
        if skipped_chapters:
            print("元画像は既に存在しません(全章が承認・PDF化済みの可能性があります)。")
            print(f"承認済みのためスキップ: {', '.join(skipped_chapters)}")
            return 0
        print(f"ERROR: 元画像が見つかりません: {book_dir}", file=sys.stderr)
        return 1

    original_names = {f.name for f in originals}
    pending_root.mkdir(parents=True, exist_ok=True)
    # 01_approved/ も先に作っておく。人間が00_pending/の内容を確認して移動する先が
    # 最初から存在しないと分かりにくいため。
    approved_root.mkdir(parents=True, exist_ok=True)

    distributed_names: list[str] = []
    summary = []
    for chapter in target_chapters:
        name = chapter["name"]
        start, end = chapter["screenshot_range"]
        dest_dir = pending_root / name
        dest_dir.mkdir(parents=True, exist_ok=True)

        matched = [f for f in originals if start <= page_num(f) <= end]
        for f in matched:
            shutil.copy2(f, dest_dir / f.name)
            distributed_names.append(f.name)

        summary.append((name, chapter.get("title", ""), len(matched), dest_dir))

    # --- 整合性検証(承認済みでスキップした章の画像は対象外として扱う) ---
    expected_names = {
        f.name
        for f in originals
        for c in target_chapters
        if c["screenshot_range"][0] <= page_num(f) <= c["screenshot_range"][1]
    }
    name_counts = Counter(distributed_names)
    duplicates = {n for n, c in name_counts.items() if c > 1}
    distributed_set = set(distributed_names)
    missing = expected_names - distributed_set
    extra = distributed_set - original_names

    print("=== 振り分け結果 ===")
    if skipped_chapters:
        print(f"  (承認済みのためスキップ: {', '.join(skipped_chapters)})")
    for name, title, count, dest_dir in summary:
        print(f"  {name:12s} {title:20s} {count:4d}枚  -> {dest_dir.relative_to(REPO_ROOT)}")
    print()
    print(f"振り分け対象の画像枚数: {len(expected_names)}")
    print(f"振り分け後の合計枚数:   {len(distributed_names)}")

    ok = True
    if missing:
        ok = False
        print(f"ERROR: 振り分けから漏れた画像があります({len(missing)}枚): {sorted(missing)}")
    if duplicates:
        ok = False
        print(f"ERROR: 複数の章に重複して振り分けられた画像があります: {sorted(duplicates)}")
    if extra:
        ok = False
        print(f"ERROR: 元画像に存在しないファイルが振り分け先にあります: {sorted(extra)}")

    if ok:
        print("OK: 欠落・重複なし。振り分け対象の画像と完全に一致しています。")
        return 0
    else:
        print("FAILED: 整合性チェックに失敗しました。上記のエラーを確認してください。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
