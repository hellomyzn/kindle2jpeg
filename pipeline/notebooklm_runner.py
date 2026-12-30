#!/usr/bin/env python3
"""01_pdf/<book>/ の章PDFをNotebookLMに投入し、要約・Audio Overviewを生成する。

コンテナ内(notebooklm-pyがインストール済みのDockerイメージ)で実行する前提。
NotebookLMアカウントにはトークン/クォータ制限があり、バルク処理では最後まで
完走できないため、**1回の実行で1冊だけ**処理する(--book必須。選定はMakefile側の
pipeline/select_book.pyでユーザーに対話的に選ばせる)。

要約・Audio Overview・ノートブック作成はいずれも消費が発生するため、章ごとに
「要約は既にあるか」「Audioは既にあるか」を個別にチェックし、**無いものだけ**を
生成する(単一の完了マーカーに頼らない)。これにより、クォータ制限で처리が
途中で打ち切られても、次回実行時に完了済みの分を再生成せずに再開できる。

Audio Overview生成などでクォータ/レート制限に達したと判断した場合は、
他の章・他の処理を試さずに**直ちに処理を打ち切る**(終了コード2)。
再度 make notebook を実行すれば、既に完了した分はスキップされ、
未処理分から再開される。

通常はコンテナ内のPython 3.12で動くが、ホストで直接デバッグ実行される場合に
備えて`from __future__ import annotations`でPEP 604の`X | None`型注釈を
遅延評価させる(select_book.py・footprints_organize.pyで踏んだのと同じ不具合)。
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PDF_ROOT = REPO_ROOT / "src" / "kindle-screenshots" / "01_pdf"
PROMPTS_ROOT = REPO_ROOT / "pipeline" / "prompts"
EXCLUDED_CHAPTERS = {"ch00", "ch99"}

# footprintsの020.reference/books/を書き込みマウントする想定のパス(Makefile参照)。
FOOTPRINTS_BOOKS_DIR = Path("/footprints-books")

AUDIO_TIMEOUT_SECONDS = 1200
SOURCE_ADD_TIMEOUT_SECONDS = 180

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_QUOTA_EXCEEDED = 2

# notebooklm-py(非公式ライブラリ)のクォータ/レート制限エラーに特徴的な文言。
# 実際のエラー文言は未確定要素が大きいため、広めのキーワードで判定し、
# 実機で新しいパターンが見つかり次第ここに追記する。
QUOTA_ERROR_PATTERNS = re.compile(
    r"quota|rate.?limit|429|resource.?exhausted|too many requests|limit exceeded",
    re.IGNORECASE,
)


logger = logging.getLogger("notebooklm_runner")


def print_status(text: str) -> None:
    """ターミナルの1行を上書きして進捗を表示する(ログファイルには書かない)。

    要約・Audio生成は現状は順次実行なので1行で足りるが、将来並列化した場合は
    「要約用の行」「Audio用の行」など複数行をそれぞれ上書きする仕組みに拡張が必要になる
    (Issue #5参照)。標準出力への直接書き込みのため、loggingのコンソールハンドラとは
    別経路(ログファイルには残らない、使い捨ての行)。
    """
    sys.stdout.write(f"\r{text}\x1b[K")
    sys.stdout.flush()


def clear_status() -> None:
    sys.stdout.write("\r\x1b[K")
    sys.stdout.flush()


def setup_logging(log_file: Path | None) -> None:
    """コンソールには進捗(INFO)のみ、ログファイルにはコマンド詳細(DEBUG)まで出す。

    ログ設計のルールはdocs/development-guidelines.mdを参照。
    """
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)-5s [notebooklm_runner] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        ))
        logger.addHandler(file_handler)


def chapter_name(pdf_path: Path, book: str) -> str:
    # "<book>_<chapter>.pdf" -> "<chapter>"
    stem = pdf_path.stem
    prefix = f"{book}_"
    return stem[len(prefix):] if stem.startswith(prefix) else stem


def is_excluded(name: str) -> bool:
    base = name.split("-")[0]  # "ch02-0" -> "ch02"
    return base in EXCLUDED_CHAPTERS


def target_chapters(book_dir: Path) -> list[tuple[str, Path]]:
    book = book_dir.name
    pairs = [(chapter_name(p, book), p) for p in sorted(book_dir.glob("*.pdf"))]
    return [(c, p) for c, p in pairs if not is_excluded(c)]


def resolve_prompt_file(book: str, chapter: str, kind: str) -> Path:
    book_dir = PDF_ROOT / book
    candidates = [
        book_dir / f"{book}_{chapter}_{kind}_prompt.txt",
        book_dir / f"{kind}_prompt.txt",
        PROMPTS_ROOT / (
            "summary_prompt.txt" if kind == "summary" else "audio_overview_prompt.txt"
        ),
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError(f"{kind}用プロンプトが見つかりません: {book}/{chapter}")


class QuotaExceeded(Exception):
    pass


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    logger.debug("$ %s", " ".join(cmd))
    start = time.monotonic()
    result = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
    duration = time.monotonic() - start
    logger.debug(
        "  exit=%d (%.1fs) stdout=%s stderr=%s",
        result.returncode, duration, result.stdout.strip()[:2000], result.stderr.strip()[:2000],
    )
    if result.returncode != 0:
        combined = f"{result.stdout}\n{result.stderr}"
        if QUOTA_ERROR_PATTERNS.search(combined):
            raise QuotaExceeded(combined.strip()[:500])
        raise subprocess.CalledProcessError(result.returncode, cmd, result.stdout, result.stderr)
    return result


# title/chapterはPDF内容次第で表記が揺れるためNotebookLMに判断させず、
# ここで確定済みの値(フォルダ名・ファイル名)をそのままfrontmatterに書く。
#
# インデント文字の指定: 既存の要約ノート(footprints/020.reference/books/配下、
# このパイプライン以前に手動で作成されたもの)はリストの字下げにタブ文字を
# 使っているが、自動化後の出力は半角スペース2個になっており字下げが狭く見える
# という指摘があった。ユーザー提供のプロンプト本文(pipeline/prompts/)はそのまま
# 保ちつつ、ここで付加するヘッダーにタブ指定を追加して既存ノートの見た目に揃える。
def build_summary_prompt(book: str, chapter: str, prompt_text: str) -> str:
    header = (
        f"この章は書籍「{book}」の{chapter}です。以下の指示に従って要約を出力してください。\n"
        "リスト項目をインデントする際は、半角スペースではなく**タブ文字**を使ってください"
        "(既存の要約ノートの字下げ幅に合わせるため)。\n\n"
    )
    return header + prompt_text


def raw_summary_path(book: str, chapter: str) -> Path:
    return FOOTPRINTS_BOOKS_DIR / f"{book}_{chapter}_raw.md"


def author_cache_path(book: str) -> Path:
    return PDF_ROOT / book / ".author"


def notebook_id_cache_path(book: str) -> Path:
    return PDF_ROOT / book / ".notebook_id"


def source_id_cache_path(book: str, chapter: str) -> Path:
    return PDF_ROOT / book / ".sources" / f"{chapter}.id"


def ch00_path(book: str) -> Path | None:
    path = PDF_ROOT / book / f"{book}_ch00.pdf"
    return path if path.is_file() else None


def ensure_book_notebook(book: str) -> str:
    """本につき1つのノートブック(NotebookLM上の1プロジェクト)を作成・再利用する。

    当初は章ごとに別のノートブックを作っていたが、NotebookLM上に本1冊につき
    「要約用」「著者特定用」などの別プロジェクトが乱立して分かりにくいという
    指摘を受け、**本単位で1つのノートブックを使い回す**設計に変更した。各章のPDFは
    同じノートブックへ追加のソースとして登録し、要約・Audio Overview生成は
    `notebooklm ask`/`generate audio`の`-s <source_id>`でその章のソースだけに
    限定することで、他の章やch00の内容が混ざらないようにする。
    ノートブックIDは`01_pdf/<book>/.notebook_id`にキャッシュし、`make notebook`
    を本につき複数回(章の続きから)実行しても同じノートブックが再利用される。
    """
    cache = notebook_id_cache_path(book)
    if cache.is_file():
        notebook_id = cache.read_text(encoding="utf-8").strip()
        run(["notebooklm", "use", notebook_id])
        return notebook_id

    result = run(["notebooklm", "create", book, "--use", "--json"])
    notebook_id = json.loads(result.stdout)["notebook"]["id"]
    cache.write_text(notebook_id + "\n", encoding="utf-8")
    return notebook_id


def ensure_source(book: str, chapter: str, pdf_path: Path) -> str:
    """章のPDFをソースとして追加する(キャッシュ済みのソースIDがあれば再追加しない)。

    本単位のノートブックを複数回の実行にまたがって使い回すため、既に追加済みの
    章PDFを誤って重複登録しないよう、ソースIDを`01_pdf/<book>/.sources/<chapter>.id`
    にキャッシュする。
    """
    cache = source_id_cache_path(book, chapter)
    if cache.is_file():
        return cache.read_text(encoding="utf-8").strip()

    add_result = run([
        "notebooklm", "source", "add", str(pdf_path),
        "--timeout", str(SOURCE_ADD_TIMEOUT_SECONDS), "--json",
    ])
    source_id = json.loads(add_result.stdout)["source"]["id"]
    # source addは登録を開始するだけで、索引付けが終わるまで非同期。
    # 索引完了前にaskすると「ソースが1件も無い」という空の回答が返ってくる
    # (実機で確認済みの不具合。詳細: .steering/20261230-notebooklm-ingest-pipeline/blockers.md)。
    run(["notebooklm", "source", "wait", source_id, "--timeout", str(SOURCE_ADD_TIMEOUT_SECONDS)])

    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(source_id + "\n", encoding="utf-8")
    return source_id


def get_or_detect_author(book: str) -> str:
    """表紙・奥付(ch00)から著者名を特定し、本単位でキャッシュする。

    各章のPDF単体には著者名が載っていないことが多い(実機で確認済み)。
    本のノートブック(現在使用中)にch00を追加ソースとして加えて尋ね、
    本につき1回だけで済むよう`01_pdf/<book>/.author`にキャッシュして使い回す。
    """
    cache = author_cache_path(book)
    if cache.is_file():
        return cache.read_text(encoding="utf-8").strip()

    ch00 = ch00_path(book)
    if ch00 is None:
        author = "不明"
    else:
        ch00_source_id = ensure_source(book, "ch00", ch00)
        ask_result = run([
            "notebooklm", "ask", "-s", ch00_source_id,
            "この書籍の著者名を1行だけ出力してください。説明や前置きは一切不要です。"
            "特定できない場合は「不明」とだけ出力してください。",
            "--json",
        ])
        author = json.loads(ask_result.stdout)["answer"].strip()

    cache.write_text(author + "\n", encoding="utf-8")
    return author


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


def summary_exists(book: str, chapter: str) -> bool:
    """未整理の生MD、またはorganize-book済みの最終ファイルのいずれかが既にあるか。"""
    if raw_summary_path(book, chapter).exists():
        return True
    if not FOOTPRINTS_BOOKS_DIR.is_dir():
        return False
    for path in FOOTPRINTS_BOOKS_DIR.rglob("*.md"):
        title, ch = read_frontmatter_title_chapter(path)
        if title == book and ch == chapter:
            return True
    return False


def audio_output_path(book: str, chapter: str) -> Path:
    return PDF_ROOT / book / "audio" / f"{book}_{chapter}_audio.m4a"


def write_summary_markdown(book: str, chapter: str, author: str, body: str) -> Path:
    FOOTPRINTS_BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = raw_summary_path(book, chapter)
    frontmatter = (
        "---\n"
        f"title: {book}\n"
        f"author: {author}\n"
        f"chapter: {chapter}\n"
        f"created_at: {date.today().isoformat()}\n"
        "tags:\n"
        "---\n"
    )
    content = f"# {book}（{chapter}）\n\n{body}\n"
    out_path.write_text(frontmatter + "\n" + content, encoding="utf-8")
    return out_path


# generate audio --waitはCLI内部でブロックし、完了まで何も出力しない
# (実機で確認済み。最大20分近く画面が止まって見える不具合)。--no-wait + artifact poll
# で自前にポーリングし、経過時間を定期的にログへ出すことで「今何をしているか」を見えるようにする。
AUDIO_POLL_INTERVAL_SECONDS = 15


def generate_audio_with_progress(chapter: str, audio_prompt: Path, main_source_id: str) -> None:
    start_result = run([
        "notebooklm", "generate", "audio",
        "--prompt-file", str(audio_prompt),
        "--language", "ja",
        "-s", main_source_id,
        "--no-wait", "--json",
    ])
    task_id = json.loads(start_result.stdout)["task_id"]
    logger.info(f"  {chapter}: Audio Overview生成を開始しました(最大{AUDIO_TIMEOUT_SECONDS // 60}分程度かかる場合があります)")

    start = time.monotonic()
    try:
        while True:
            elapsed = time.monotonic() - start
            if elapsed > AUDIO_TIMEOUT_SECONDS:
                raise subprocess.CalledProcessError(
                    1, ["notebooklm", "artifact", "poll", task_id], "", "timeout waiting for audio generation",
                )

            poll_result = run(["notebooklm", "artifact", "poll", task_id, "--json"])
            status = json.loads(poll_result.stdout)["status"]
            if status == "completed":
                logger.info(f"  {chapter}: Audio Overview生成が完了しました(所要約{int(elapsed // 60)}分)")
                return
            if status in ("failed", "rate_limited"):
                if status == "rate_limited":
                    raise QuotaExceeded(poll_result.stdout.strip()[:500])
                raise subprocess.CalledProcessError(
                    1, ["notebooklm", "artifact", "poll", task_id], poll_result.stdout, poll_result.stderr,
                )

            mins, secs = divmod(int(elapsed), 60)
            print_status(f"  {chapter}: Audio生成中... 経過 {mins}分{secs:02d}秒")
            time.sleep(AUDIO_POLL_INTERVAL_SECONDS)
    finally:
        # 正常終了・例外どちらの場合も、上書き中の行をきれいに消してから次のログへ進む。
        clear_status()


def process_chapter(book: str, chapter: str, pdf_path: Path, index: int, total: int) -> bool:
    """章を1つ処理する。完了(既存含む)ならTrue、非クォータ要因の失敗ならFalseを返す。
    クォータ超過を検知した場合はQuotaExceededを送出する(呼び出し元で処理全体を打ち切る)。
    """
    need_summary = not summary_exists(book, chapter)
    need_audio = not audio_output_path(book, chapter).exists()
    progress = f"({index}/{total}章目)"

    if not need_summary and not need_audio:
        logger.info(f"  {chapter} {progress}: 要約・Audioともに既に存在するためスキップ")
        return True

    logger.info(f"  {chapter} {progress}: 処理開始(要約{'生成' if need_summary else '既存'} / Audio{'生成' if need_audio else '既存'})")
    try:
        # ノートブックは呼び出し元(main)で本につき1回だけ作成・--use済み。
        # ここでは章のPDFをその本のノートブックへ追加ソースとして登録するのみ。
        main_source_id = ensure_source(book, chapter, pdf_path)

        if need_summary:
            logger.info(f"  {chapter} {progress}: 要約生成中...")
            # get_or_detect_authorは、著者未特定時にこの(現在使用中の)ノートブックへ
            # ch00を追加のソースとして加える。要約askを-sで章PDFのソースIDに限定する
            # ことで、ch00の内容が要約本文に混ざらないようにする。
            author = get_or_detect_author(book)

            summary_prompt_path = resolve_prompt_file(book, chapter, "summary")
            prompt_text = build_summary_prompt(book, chapter, summary_prompt_path.read_text(encoding="utf-8"))
            with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tmp:
                tmp.write(prompt_text)
                tmp_prompt_path = Path(tmp.name)
            try:
                # --jsonを使わないと、回答の前後に「Continuing conversation...」
                # 「Resumed conversation: ...」といった会話継続の案内文が混ざる
                # (実機で確認済みの不具合。詳細: blockers.md)。
                summary_result = run([
                    "notebooklm", "ask", "--prompt-file", str(tmp_prompt_path),
                    "-s", main_source_id, "--json",
                ])
            finally:
                tmp_prompt_path.unlink(missing_ok=True)
            answer_text = json.loads(summary_result.stdout)["answer"]
            write_summary_markdown(book, chapter, author, answer_text.strip())
            logger.info(f"  {chapter} {progress}: 要約生成が完了しました")

        if need_audio:
            audio_prompt = resolve_prompt_file(book, chapter, "audio")
            generate_audio_with_progress(f"{chapter} {progress}", audio_prompt, main_source_id)
            audio_out = audio_output_path(book, chapter)
            audio_out.parent.mkdir(parents=True, exist_ok=True)
            run(["notebooklm", "download", "audio", str(audio_out), "--force"])
    except subprocess.CalledProcessError as e:
        logger.warning(f"  {chapter} {progress}: FAILED - {e.cmd} (stderr: {e.stderr.strip()[:500]})")
        return False
    except FileNotFoundError as e:
        logger.warning(f"  {chapter} {progress}: FAILED - {e}")
        return False

    logger.info(f"  {chapter} {progress}: 完了")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="01_pdf/<book>/の章PDFをNotebookLMで要約・Audio Overview生成する")
    parser.add_argument("command", choices=["ingest"], help="実行するコマンド")
    parser.add_argument("--book", required=True, help="処理する本の名前(01_pdf/配下のフォルダ名)")
    parser.add_argument("--log-file", type=Path, default=None, help="詳細ログの出力先(省略時はコンソールのみ)")
    args = parser.parse_args()

    setup_logging(args.log_file)

    book_dir = PDF_ROOT / args.book
    if not book_dir.is_dir():
        logger.info(f"ERROR: {book_dir} が見つかりません。")
        return EXIT_ERROR

    chapters = target_chapters(book_dir)
    if not chapters:
        logger.info("NOTE: 対象章なし(ch00/ch99のみ、またはPDFなし)")
        return EXIT_OK

    logger.info(f"=== {args.book} ===")
    pending = any(
        not summary_exists(args.book, c) or not audio_output_path(args.book, c).exists()
        for c, _ in chapters
    )
    if pending:
        # 本につき1つのノートブック(プロジェクト)を作成・再利用する。章ごとには作らない
        # (以前は章ごとに別ノートブックを作っており、プロジェクトが乱立して分かりにくい
        # という指摘を受けて変更した。詳細: blockers.md)。
        ensure_book_notebook(args.book)

    total = len(chapters)
    all_ok = True
    for index, (chapter, pdf_path) in enumerate(chapters, 1):
        try:
            ok = process_chapter(args.book, chapter, pdf_path, index, total)
        except QuotaExceeded as e:
            logger.info(f"  {chapter} ({index}/{total}章目): クォータ/レート制限を検知したため処理を打ち切ります: {e}")
            logger.info("NOTE: しばらく待ってから再度 make notebook を実行すると、完了済みの分はスキップして再開します。")
            return EXIT_QUOTA_EXCEEDED
        all_ok = all_ok and ok

    return EXIT_OK if all_ok else EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
