#!/usr/bin/env python3
"""パイプラインの現在の状態を表示する。

- kindle2jpeg側: 00_screenshot / 01_pdf / 02_done の本の件数・タイトル
- footprints側: inbox/book タグが付いたTODOタスク、要約済みの本・章数、
  Audio Overview化済みの本(kindle2jpeg の 02_done/<本>/audio/ を参照)

footprintsのMarkdownファイルはYAML frontmatterを含むため、確実な読み取りのため
PyYAMLを使う(自前の正規表現パースはフォーマット変化で静かに誤判定するリスクがあるため採用しない)。
"""
import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
KINDLE_ROOT = REPO_ROOT / "src" / "kindle-screenshots"

# コンテナ内では ~/projects/footprints を /footprints に読み取り専用マウントする想定。
# ホストで直接実行する場合はこちらにフォールバックする。
FOOTPRINTS_ROOT = Path("/footprints") if Path("/footprints").is_dir() else Path.home() / "projects" / "footprints"

FILENAME_RE = re.compile(r"^\d{8}_(.+?)(?:-ch\d+)?\.md$")


def read_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not text.startswith("---"):
        return {}
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        data = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def print_kindle_stage(stage_name: str, label: str):
    stage_dir = KINDLE_ROOT / stage_name
    books = sorted(d.name for d in stage_dir.iterdir() if d.is_dir()) if stage_dir.is_dir() else []
    print(f"=== {stage_name} ({label}) : {len(books)}冊 ===")
    for name in books:
        print(f"  - {name}")
    print()
    return books


def print_inbox_book_todo():
    tasks_dir = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks"
    matched = []
    if tasks_dir.is_dir():
        for md_path in tasks_dir.rglob("*.md"):
            fm = read_frontmatter(md_path)
            tags = as_list(fm.get("tags"))
            status = [str(s) for s in as_list(fm.get("status"))]
            if "inbox/book" in tags and "1.TODO" in status:
                matched.append(md_path)

    print(f"=== footprints: inbox/book タグのTODOタスク : {len(matched)}件 ===")
    for p in sorted(matched):
        print(f"  - {p.relative_to(FOOTPRINTS_ROOT)}")
    print()


def print_summarized_books():
    books_dir = FOOTPRINTS_ROOT / "obsidian" / "020.reference" / "books"
    by_slug: dict[str, list[Path]] = {}
    if books_dir.is_dir():
        for md_path in books_dir.rglob("*.md"):
            m = FILENAME_RE.match(md_path.name)
            slug = m.group(1) if m else md_path.stem
            by_slug.setdefault(slug, []).append(md_path)

    print(f"=== footprints: 要約済みの本 : {len(by_slug)}タイトル ===")
    for slug in sorted(by_slug):
        print(f"  - {slug}: {len(by_slug[slug])}件")
    print()


def print_audio_books():
    done_dir = KINDLE_ROOT / "02_done"
    books_with_audio = []
    if done_dir.is_dir():
        for book_dir in sorted(done_dir.iterdir()):
            audio_dir = book_dir / "audio"
            if audio_dir.is_dir() and any(audio_dir.glob("*.m4a")):
                books_with_audio.append(book_dir.name)

    print(f"=== Audio Overview化済みの本 : {len(books_with_audio)}冊 ===")
    for name in books_with_audio:
        print(f"  - {name}")
    print()


def main() -> int:
    print_kindle_stage("00_screenshot", "スクショ・章振り分け中")
    print_kindle_stage("01_pdf", "PDF化完了・NotebookLM投入待ち")
    print_kindle_stage("02_done", "NotebookLM投入完了")
    print_inbox_book_todo()
    print_summarized_books()
    print_audio_books()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
