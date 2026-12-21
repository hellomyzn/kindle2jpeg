#!/usr/bin/env python3
"""承認済みの章フォルダ(00_screenshot/<book>/01_approved/<name>/)からPDFを作成する。

PDF作成後、ページ数(画像枚数)が一致することを検証してから、
元のスクショ・00_pending/・01_approved/ を削除する。
最終的なPDFは 01_pdf/<book>/ に生成する(00_screenshot/<book>/ とは別の
グローバルなステージフォルダ。ここに置かれたPDFがNotebookLM投入のバルク処理対象になる)。

安全のため、00_pending/ に未承認の章が残っている場合は削除処理を一切行わない
(今後の再振り分けに元画像が必要になる可能性があるため)。
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

import img2pdf
from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGE_RE = re.compile(r"_Page(\d+)\.jpg$")


def page_num(path: Path) -> int:
    m = PAGE_RE.search(path.name)
    if not m:
        raise ValueError(f"ページ番号を抽出できないファイル: {path.name}")
    return int(m.group(1))


def main() -> int:
    parser = argparse.ArgumentParser(description="承認済み画像フォルダから章PDFを作成する")
    parser.add_argument("-b", "--book", required=True, help="本の名前(フォルダ名)")
    args = parser.parse_args()

    book_dir = REPO_ROOT / "src" / "kindle-screenshots" / "00_screenshot" / args.book
    approved_root = book_dir / "01_approved"
    pending_root = book_dir / "00_pending"
    chapters_file = book_dir / "chapters.json"
    out_dir = REPO_ROOT / "src" / "kindle-screenshots" / "01_pdf" / args.book

    if not approved_root.is_dir() or not any(approved_root.glob("*/*.jpg")):
        print(f"NOTE: 承認済みの画像がまだありません: {approved_root}")
        return 0

    chapter_dirs = sorted(d for d in approved_root.iterdir() if d.is_dir())
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=== PDF作成 ===")
    results = []
    all_ok = True
    for chapter_dir in chapter_dirs:
        name = chapter_dir.name
        images = sorted(chapter_dir.glob("*.jpg"), key=page_num)
        if not images:
            print(f"  {name}: 画像が0枚のためスキップ")
            continue

        out_path = out_dir / f"{args.book}_{name}.pdf"
        with open(out_path, "wb") as f:
            f.write(img2pdf.convert([str(p) for p in images]))

        page_count = len(PdfReader(str(out_path)).pages)
        ok = page_count == len(images)
        all_ok = all_ok and ok
        status = "OK" if ok else "MISMATCH"
        print(f"  {name:12s} 画像{len(images):4d}枚 -> PDF{page_count:4d}ページ  [{status}]")
        results.append((name, len(images), page_count, ok))

    if not results:
        print("NOTE: PDF化対象の章がありませんでした。")
        return 0

    if not all_ok:
        print(
            "FAILED: 画像枚数とPDFページ数が一致しない章があります。"
            "元画像・00_pending/・01_approved/ は削除していません。",
            file=sys.stderr,
        )
        return 1

    remaining_pending = [d for d in pending_root.iterdir() if d.is_dir()] if pending_root.is_dir() else []
    if remaining_pending:
        names = ", ".join(d.name for d in remaining_pending)
        print()
        print(
            f"NOTE: 00_pending/ に未承認の章が残っています({names})。"
            "元画像・00_pending/・01_approved/ は削除せずに残します。"
        )
        return 0

    # 全章が承認・PDF化済み -> 元画像と00_pending/01_approvedを削除する
    # 注意: パターンに本の名前(args.book)を埋め込まない(NFC/NFD不一致でglobが失敗するため)。
    originals = list(book_dir.glob("*_Page*.jpg"))
    for f in originals:
        f.unlink()
    if pending_root.is_dir():
        shutil.rmtree(pending_root)
    shutil.rmtree(approved_root)

    # chapters.json は記録として 01_pdf/<book>/ に残す
    if chapters_file.is_file():
        shutil.move(str(chapters_file), str(out_dir / "chapters.json"))

    # 注意: book_dir(00_screenshot/<本名>/)自体は空になっても削除しない。
    # 削除すると、誤って make pdf を再実行した際に「chapters.jsonが無い」と
    # 判定されて存在しないフォルダに対しClaudeが目次解析を試みてしまうため。

    print()
    print(f"OK: 全{len(results)}章のPDF作成・検証に成功しました。")
    print(f"削除: 元画像{len(originals)}枚、00_pending/、01_approved/")
    print(f"最終的な章PDFは {out_dir.relative_to(REPO_ROOT)} にあります。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
