#!/usr/bin/env python3
"""notebooklm_runner.py(コンテナ内、1冊分)が完了した後、ホスト側で以下を行う。

1. 本の全章について、要約・Audio Overviewが両方そろっているか確認する
   (そろっていなければ何もせず終了し、再度 make notebook での続行を促す)。
2. footprintsの020.reference/books/直下に残っている、この本の未整理な生MDを対象に、
   claude -p でorganize-bookワークフローをヘッドレス実行し、タグ付け・リネーム・
   YYYY/MM/への移動を行わせる。
3. 「本を読む」タスクが**まだ無ければ**、inbox-book.mdテンプレートで下書きを作成し、
   claude -p でorganize-taskワークフローをヘッドレス実行して整理させる
   (既にタスクがあれば、重複作成を避けるためこのステップをスキップする)。
4. 全章完了・タスク作成(または既存)確認後、本のフォルダを 01_pdf/<book>/ から
   02_done/<book>/ へ移動する。

`.agents/skills/`配下のSKILL.mdはスラッシュコマンドではなく、またYAML frontmatter
(先頭の`---`)をそのまま`-p`に渡すとCLIがオプションと誤認してエラーになるため、
SKILL.mdが参照しているワークフロー本体ファイルの本文のみを渡す
(詳細: .steering/20261230-notebooklm-ingest-pipeline/blockers.md・decisions.md)。

organize-task は対象ディレクトリ直下の未整理ファイルを全件処理する仕様のため、
本スクリプトの呼び出しとは無関係な未整理タスクが他にあれば、それも一緒に整理される
(仕様通りの正常動作。詳細は同上decisions.md参照)。

ホスト側で実行するため、ホストのPython(3.9系)でも動くよう`from __future__ import
annotations`でPEP 604の`X | None`型注釈を遅延評価させる(notebooklm_runner.py側は
コンテナ内のPython 3.12で動くため本来は不要だが、同じ書き方に揃えてある)。
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PDF_ROOT = REPO_ROOT / "src" / "kindle-screenshots" / "01_pdf"
DONE_ROOT = REPO_ROOT / "src" / "kindle-screenshots" / "02_done"
EXCLUDED_CHAPTERS = {"ch00", "ch99"}

FOOTPRINTS_ROOT = Path.home() / "projects" / "footprints"
BOOKS_DIR = FOOTPRINTS_ROOT / "obsidian" / "020.reference" / "books"
TASKS_DIR = FOOTPRINTS_ROOT / "obsidian" / "070.inbox" / "075.tasks"
ORGANIZE_BOOKS_WORKFLOW = FOOTPRINTS_ROOT / "obsidian" / "000.config" / "prompts" / "reference" / "book" / "organize-books.md"
ORGANIZE_TASKS_WORKFLOW = FOOTPRINTS_ROOT / "obsidian" / "000.config" / "prompts" / "inbox" / "tasks" / "organize-tasks.md"
INBOX_BOOK_TEMPLATE = FOOTPRINTS_ROOT / "obsidian" / "000.config" / "templates" / "inbox-book.md"

CLAUDE_ALLOWED_TOOLS = "Read,Write,Edit,Bash,Glob"
CLAUDE_DISALLOWED_TOOLS = "Task,Agent"


def log(msg: str) -> None:
    print(msg, flush=True)


def chapter_name(pdf_path: Path, book: str) -> str:
    stem = pdf_path.stem
    prefix = f"{book}_"
    return stem[len(prefix):] if stem.startswith(prefix) else stem


def is_excluded(name: str) -> bool:
    return name.split("-")[0] in EXCLUDED_CHAPTERS


def target_chapters(book_dir: Path) -> list[str]:
    book = book_dir.name
    names = [chapter_name(p, book) for p in sorted(book_dir.glob("*.pdf"))]
    return [n for n in names if not is_excluded(n)]


def raw_summary_path(book: str, chapter: str) -> Path:
    return BOOKS_DIR / f"{book}_{chapter}_raw.md"


def audio_output_path(book: str, chapter: str) -> Path:
    return PDF_ROOT / book / "audio" / f"{book}_{chapter}_audio.m4a"


def read_frontmatter_title_chapter(path: Path) -> tuple[str | None, str | None]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None, None
    if not text.startswith("---"):
        return None, None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None, None
    title = chapter = None
    for line in parts[1].splitlines():
        if line.startswith("title:"):
            title = line.split(":", 1)[1].strip() or None
        elif line.startswith("chapter:"):
            chapter = line.split(":", 1)[1].strip() or None
    return title, chapter


def find_organized_path(book: str, chapter: str) -> Path | None:
    """organize-book済みの最終ファイル(YYYY/MM配下)を探す。"""
    if not BOOKS_DIR.is_dir():
        return None
    for path in BOOKS_DIR.rglob("*.md"):
        if path.parent == BOOKS_DIR:
            continue  # 直下はまだ未整理の生MD
        title, ch = read_frontmatter_title_chapter(path)
        if title == book and ch == chapter:
            return path
    return None


def summary_exists(book: str, chapter: str) -> bool:
    return raw_summary_path(book, chapter).exists() or find_organized_path(book, chapter) is not None


def find_task_path(book: str) -> Path | None:
    if not TASKS_DIR.is_dir():
        return None
    target_heading = f"# 「{book}」を読む"
    for path in TASKS_DIR.rglob("*.md"):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if target_heading in text:
            return path
    return None


def _block_end(lines: list[str], start_idx: int) -> int:
    i = start_idx + 1
    while i < len(lines) and lines[i].startswith("\t"):
        i += 1
    return i


def update_task_chapters(task_path: Path, chapters: list[str], summary_paths: dict[str, Path]) -> bool:
    """既存のタスクファイルに、まだ載っていない章を「聞く」「要約を読む」へ追記する。

    章を1つずつ(ch01→ch02→...)処理していく運用のため、タスク作成時点ではまだ
    存在しなかった章が後から完了することがある。`find_task_path`で既存タスクが
    見つかった場合は再作成せず、不足分の章だけをチェックリストに追記する。
    """
    text = task_path.read_text(encoding="utf-8")
    lines = text.split("\n")
    changed = False

    for i, line in enumerate(lines):
        if line.strip() == "- [ ] 聞く":
            end = _block_end(lines, i)
            block_text = "\n".join(lines[i + 1:end])
            missing = [
                c for c in chapters
                if not re.search(rf"(?<![\w-]){re.escape(c)}(?![\w-])", block_text)
            ]
            if missing:
                lines[end:end] = [f"\t- [ ] {c}" for c in missing]
                changed = True
            break

    for i, line in enumerate(lines):
        if line.strip() == "- [ ] 要約を読む":
            end = _block_end(lines, i)
            block_text = "\n".join(lines[i + 1:end])
            new_lines = [
                f"\t- [ ] [{summary_paths[c].stem}]({summary_paths[c].relative_to(FOOTPRINTS_ROOT).as_posix()})"
                for c in chapters
                if c in summary_paths and f"-{c}]" not in block_text and f"_{c}]" not in block_text
            ]
            if new_lines:
                lines[end:end] = new_lines
                changed = True
            break

    if changed:
        task_path.write_text("\n".join(lines), encoding="utf-8")
    return changed


def run_claude_workflow(intro: str, workflow_path: Path, budget: float) -> bool:
    prompt = f"{intro}\n\n{workflow_path.read_text(encoding='utf-8')}"
    cmd = [
        "claude", "-p", prompt,
        "--allowedTools", CLAUDE_ALLOWED_TOOLS,
        "--disallowedTools", CLAUDE_DISALLOWED_TOOLS,
        "--max-budget-usd", str(budget),
        "--verbose",
    ]
    log(f"  $ claude -p \"<{workflow_path.name}>\" --max-budget-usd {budget}")
    result = subprocess.run(cmd, cwd=FOOTPRINTS_ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"  FAILED: {result.stderr.strip()[:1000]}")
        return False
    return True


def build_task_draft(book: str, chapters: list[str], summary_paths: dict[str, Path]) -> str:
    template_fm = INBOX_BOOK_TEMPLATE.read_text(encoding="utf-8")
    frontmatter = template_fm.split("# ", 1)[0]  # テンプレートのfrontmatter部分のみ流用
    frontmatter = frontmatter.replace("created_at:\n", f"created_at: {date.today().isoformat()}\n", 1)
    listen_items = "\n".join(f"\t- [ ] {c}" for c in chapters)
    read_items = "\n".join(
        f"\t- [ ] [{summary_paths[c].stem}]({summary_paths[c].relative_to(FOOTPRINTS_ROOT).as_posix()})"
        for c in chapters
    )
    return (
        frontmatter
        + f"# 「{book}」を読む\n"
        + "---\n\n"
        + "## Description\n\n"
        + f"「{book}」を読む\n\n\n"
        + "## Acceptance Criteria\n\n"
        + "- [x] PDF化\n"
        + "- [x] Audio化\n"
        + "- [x] 要約する\n"
        + "- [ ] 聞く\n"
        + listen_items + "\n"
        + "- [ ] 要約を読む\n"
        + read_items + "\n"
        + "- [ ] 本を読む\n\n"
        + "## Review\n\n"
        + "- Estimation variance\n\t- N/A\n"
        + "- Root cause\n\t- N/A\n"
        + "- Lessons learned\n\t- N/A\n\n\n"
        + "## Note\nN/A\n"
    )


def move_to_done(book_dir: Path) -> None:
    """01_pdf/<book>/ を 02_done/<book>/ へ移動し、pdf/・audio/のサブフォルダに整理する。

    01_pdf/<book>/ 直下はPDFがフラットに置かれている(フェーズ1の既存構成)が、
    そのまま02_done/へ移すとPDFとaudio/フォルダが同じ階層に混在し分かりにくいという
    指摘を受けた。02_done/へ移動するタイミングでのみ pdf/ サブフォルダを作り、
    PDFをそこへまとめる(01_pdf/側の構成はフェーズ1の他スクリプトとの互換のため変更しない)。
    """
    DONE_ROOT.mkdir(parents=True, exist_ok=True)
    dest = DONE_ROOT / book_dir.name
    book_dir.rename(dest)

    pdf_dir = dest / "pdf"
    pdf_dir.mkdir(exist_ok=True)
    for pdf in dest.glob("*.pdf"):
        pdf.rename(pdf_dir / pdf.name)

    # 処理中のみ使うキャッシュファイル(ノートブックID・ソースID・著者)は
    # 完了後は不要なので片付ける。
    (dest / ".notebook_id").unlink(missing_ok=True)
    (dest / ".author").unlink(missing_ok=True)
    sources_dir = dest / ".sources"
    if sources_dir.is_dir():
        for f in sources_dir.iterdir():
            f.unlink()
        sources_dir.rmdir()

    log(f"  {book_dir.name}: 02_done/{book_dir.name}/(pdf/・audio/に整理) へ移動しました")


def main() -> int:
    parser = argparse.ArgumentParser(description="footprints連携(organize-book/organize-task呼び出し・02_done移動)")
    parser.add_argument("--book", required=True, help="対象の本の名前(01_pdf/配下のフォルダ名)")
    parser.add_argument("--budget", type=float, default=2.0, help="claude -p 1回あたりの--max-budget-usd")
    args = parser.parse_args()
    book = args.book

    book_dir = PDF_ROOT / book
    if not book_dir.is_dir():
        log(f"ERROR: {book_dir} が見つかりません。")
        return 1

    chapters = target_chapters(book_dir)
    if not chapters:
        log("NOTE: 対象章なし(ch00/ch99のみ、またはPDFなし)")
        return 0

    done_chapters = [c for c in chapters if summary_exists(book, c) and audio_output_path(book, c).exists()]
    if not done_chapters:
        log("NOTE: 要約・Audioがそろっている章がまだありません。make notebookを実行してください。")
        return 0

    has_unorganized = any(raw_summary_path(book, c).exists() for c in done_chapters)
    if has_unorganized:
        log("=== organize-book ===")
        ok = run_claude_workflow(
            "以下のワークフローに従って、020.reference/booksディレクトリの未整理ファイルを整理してください。",
            ORGANIZE_BOOKS_WORKFLOW,
            args.budget,
        )
        if not ok:
            log("ERROR: organize-bookの実行に失敗しました。処理を中断します。")
            return 1
    else:
        log("=== organize-book === 整理対象の生MDがありません(スキップ)")

    # 完了済みの章だけを対象にする(未完了の章はまだorganize-book後の最終パスを
    # 特定できないため)。本1冊をクォータ制限をまたいで複数回に分けて処理する運用の
    # ため、タスクは全章完了を待たず、完了済みの章だけで都度作成・更新する。
    summary_paths: dict[str, Path] = {}
    for c in done_chapters:
        path = find_organized_path(book, c)
        if path is None:
            log(f"ERROR: organize-book後も{c}の最終パスが特定できません。処理を中断します。")
            return 1
        summary_paths[c] = path

    existing_task_path = find_task_path(book)
    if existing_task_path is not None:
        # タスク作成後に完了した章が「聞く」「要約を読む」に反映されていないことが
        # あるため、再作成はせず不足分だけ追記する。
        if update_task_chapters(existing_task_path, done_chapters, summary_paths):
            log(f"NOTE: 「{book}」を読むタスクに新しい章を追記しました({existing_task_path.relative_to(FOOTPRINTS_ROOT)})")
        else:
            log(f"NOTE: 「{book}」を読むタスクは既に最新です(更新なし)")
    else:
        draft_path = TASKS_DIR / f"{book}_task_raw.md"
        draft_path.write_text(build_task_draft(book, done_chapters, summary_paths), encoding="utf-8")

        log("=== organize-task ===")
        ok = run_claude_workflow(
            "以下のワークフローに従って、070.inbox/075.tasksディレクトリの未整理ファイルを整理してください。",
            ORGANIZE_TASKS_WORKFLOW,
            args.budget,
        )
        if not ok:
            log("ERROR: organize-taskの実行に失敗しました。本のフォルダ移動はスキップします。")
            return 1

    if len(done_chapters) < len(chapters):
        remaining = [c for c in chapters if c not in done_chapters]
        log(f"NOTE: まだ要約・Audioがそろっていない章があります({remaining})。")
        log("再度 make notebook を実行して続行してください(02_done/への移動は全章完了後)。")
        return 0

    log("=== 02_done/への移動 ===")
    move_to_done(book_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
