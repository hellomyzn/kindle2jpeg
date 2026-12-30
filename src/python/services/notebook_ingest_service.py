#!/usr/bin/env python3
"""01_pdf/<book>/の章PDFをNotebookLMに投入し、要約・Audio Overviewを生成するサービス(was pipeline/notebooklm_runner.py)。

要約・Audio Overview・ノートブック作成はいずれも消費が発生するため、章ごとに
「要約は既にあるか」「Audioは既にあるか」を個別にチェックし、**無いものだけ**を生成する
(単一の完了マーカーに頼らない)。これにより、クォータ制限で処理が途中で打ち切られても、
次回実行時に完了済みの分を再生成せずに再開できる。

Audio Overview生成などでクォータ/レート制限に達したと判断した場合は、他の章・他の処理を
試さずに直ちに処理を打ち切る(QuotaExceededをそのまま呼び出し元まで伝播させる)。

章の開始・スキップ・完了・失敗といった進捗は、処理の最中にリアルタイムで見える必要があるため
(特にAudio生成は長時間ブロックする)、このサービス自身がロガー経由でコンソール/ログファイルへ
出力する(controller側で事後にまとめて表示するのではない)。
"""
from __future__ import annotations

import logging
import subprocess
import tempfile
import time
from pathlib import Path

from common.config import AUDIO_POLL_INTERVAL_SECONDS, AUDIO_TIMEOUT_SECONDS, SOURCE_ADD_TIMEOUT_SECONDS
from common.logging_setup import StatusLine
from models.chapter import Chapter, is_excluded_chapter
from models.exceptions import QuotaExceeded
from models.generation_result import ChapterOutcome, ChapterStatus, GenerationResult
from repositories.cache_repository import CacheRepository
from repositories.footprints_repository import FootprintsRepository
from repositories.notebooklm_cli_repository import NotebooklmCliRepository
from repositories.pdf_repository import PdfRepository
from repositories.prompt_repository import PromptRepository


class NotebookIngestService:
    def __init__(
        self,
        pdf_repo: PdfRepository | None = None,
        cache_repo: CacheRepository | None = None,
        notebooklm_repo: NotebooklmCliRepository | None = None,
        prompt_repo: PromptRepository | None = None,
        footprints_repo: FootprintsRepository | None = None,
        logger: logging.Logger | None = None,
    ):
        self._pdf_repo = pdf_repo or PdfRepository()
        self._cache_repo = cache_repo or CacheRepository()
        self._prompt_repo = prompt_repo or PromptRepository()
        self._footprints_repo = footprints_repo or FootprintsRepository()
        self._logger = logger or logging.getLogger("notebook_ingest")
        self._notebooklm_repo = notebooklm_repo or NotebooklmCliRepository(self._logger)

    def ingest(self, book: str) -> GenerationResult:
        book_dir = self._pdf_repo.book_dir(book)
        if not book_dir.is_dir():
            return GenerationResult(book=book, status="not_found", book_dir=book_dir)

        chapters = self._pdf_repo.target_chapters(book)
        if not chapters:
            return GenerationResult(book=book, status="no_target_chapters")

        self._logger.info(f"=== {book} ===")

        pending = any(
            not self._footprints_repo.summary_exists(book, c.name) or not self._pdf_repo.has_audio(book, c.name)
            for c in chapters
        )
        if pending:
            # 本につき1つのノートブック(プロジェクト)を作成・再利用する。章ごとには作らない
            # (以前は章ごとに別ノートブックを作っており、プロジェクトが乱立して分かりにくい
            # という指摘を受けて変更した)。
            self._ensure_book_notebook(book)

        total = len(chapters)
        outcomes: list[ChapterOutcome] = []
        for index, chapter in enumerate(chapters, 1):
            try:
                outcome = self._process_chapter(book, chapter, index, total)
            except QuotaExceeded as e:
                self._logger.info(
                    f"  {chapter.name} ({index}/{total}章目): "
                    f"クォータ/レート制限を検知したため処理を打ち切ります: {e}"
                )
                self._logger.info(
                    "NOTE: しばらく待ってから再度 make notebook を実行すると、"
                    "完了済みの分はスキップして再開します。"
                )
                return GenerationResult(
                    book=book, status="quota_exceeded", chapters=outcomes, quota_message=str(e)
                )
            outcomes.append(outcome)

        all_ok = all(o.status != ChapterStatus.FAILED for o in outcomes)
        return GenerationResult(book=book, status="completed" if all_ok else "failed", chapters=outcomes)

    def _ensure_book_notebook(self, book: str) -> str:
        notebook_id = self._cache_repo.read_notebook_id(book)
        if notebook_id is not None:
            self._notebooklm_repo.use_notebook(notebook_id)
            return notebook_id

        notebook_id = self._notebooklm_repo.create_notebook(book)
        self._cache_repo.write_notebook_id(book, notebook_id)
        return notebook_id

    def _ensure_source(self, book: str, chapter: str, pdf_path: Path) -> str:
        source_id = self._cache_repo.read_source_id(book, chapter)
        if source_id is not None:
            return source_id

        source_id = self._notebooklm_repo.add_source(pdf_path, SOURCE_ADD_TIMEOUT_SECONDS)
        self._notebooklm_repo.wait_source(source_id, SOURCE_ADD_TIMEOUT_SECONDS)
        self._cache_repo.write_source_id(book, chapter, source_id)
        return source_id

    def _get_or_detect_author(self, book: str) -> str:
        author = self._cache_repo.read_author(book)
        if author is not None:
            return author

        ch00 = self._pdf_repo.ch00_path(book)
        if ch00 is None:
            author = "不明"
        else:
            ch00_source_id = self._ensure_source(book, "ch00", ch00)
            author = self._notebooklm_repo.ask_text(
                "この書籍の著者名を1行だけ出力してください。説明や前置きは一切不要です。"
                "特定できない場合は「不明」とだけ出力してください。",
                ch00_source_id,
            ).strip()

        self._cache_repo.write_author(book, author)
        return author

    def _build_summary_prompt(self, book: str, chapter: str, prompt_text: str) -> str:
        header = (
            f"この章は書籍「{book}」の{chapter}です。以下の指示に従って要約を出力してください。\n"
            "リスト項目をインデントする際は、半角スペースではなく**タブ文字**を使ってください"
            "(既存の要約ノートの字下げ幅に合わせるため)。\n\n"
        )
        return header + prompt_text

    def _generate_audio_with_progress(self, label: str, audio_prompt: Path, main_source_id: str) -> None:
        task_id = self._notebooklm_repo.start_generate_audio(audio_prompt, main_source_id)
        self._logger.info(
            f"  {label}: Audio Overview生成を開始しました"
            f"(最大{AUDIO_TIMEOUT_SECONDS // 60}分程度かかる場合があります)"
        )

        start = time.monotonic()
        try:
            while True:
                elapsed = time.monotonic() - start
                if elapsed > AUDIO_TIMEOUT_SECONDS:
                    raise subprocess.CalledProcessError(
                        1, ["notebooklm", "artifact", "poll", task_id],
                        "", "timeout waiting for audio generation",
                    )

                poll = self._notebooklm_repo.poll_artifact(task_id)
                status = poll["status"]
                if status == "completed":
                    self._logger.info(
                        f"  {label}: Audio Overview生成が完了しました(所要約{int(elapsed // 60)}分)"
                    )
                    return
                if status in ("failed", "rate_limited"):
                    if status == "rate_limited":
                        raise QuotaExceeded(str(poll)[:500])
                    raise subprocess.CalledProcessError(
                        1, ["notebooklm", "artifact", "poll", task_id], str(poll), "",
                    )

                mins, secs = divmod(int(elapsed), 60)
                StatusLine.update(f"  {label}: Audio生成中... 経過 {mins}分{secs:02d}秒")
                time.sleep(AUDIO_POLL_INTERVAL_SECONDS)
        finally:
            # 正常終了・例外どちらの場合も、上書き中の行をきれいに消してから次のログへ進む。
            StatusLine.clear()

    def _process_chapter(self, book: str, chapter: Chapter, index: int, total: int) -> ChapterOutcome:
        name = chapter.name
        # ch00/ch99は要約・Audio化の対象外(前付け・索引奥付)。呼び出し元のingest()は
        # target_chapters()で既に除外済みのはずだが、将来の変更で誤ってこのメソッドへ
        # 直接渡されることがないよう、ここでも明示的に検査する(Issue #8)。
        if is_excluded_chapter(name):
            raise AssertionError(
                f"ch00/ch99(除外対象の章)が_process_chapterに渡されました: book={book}, chapter={name}"
            )
        need_summary = not self._footprints_repo.summary_exists(book, name)
        need_audio = not self._pdf_repo.has_audio(book, name)
        progress = f"({index}/{total}章目)"

        if not need_summary and not need_audio:
            self._logger.info(f"  {name} {progress}: 要約・Audioともに既に存在するためスキップ")
            return ChapterOutcome(chapter=name, status=ChapterStatus.SKIPPED_EXISTING)

        self._logger.info(
            f"  {name} {progress}: 処理開始(要約{'生成' if need_summary else '既存'} / "
            f"Audio{'生成' if need_audio else '既存'})"
        )
        try:
            # ノートブックは呼び出し元(ingest)で本につき1回だけ作成・use済み。
            # ここでは章のPDFをその本のノートブックへ追加ソースとして登録するのみ。
            main_source_id = self._ensure_source(book, name, chapter.pdf_path)

            if need_summary:
                self._logger.info(f"  {name} {progress}: 要約生成中...")
                # get_or_detect_authorは、著者未特定時にこの(現在使用中の)ノートブックへ
                # ch00を追加のソースとして加える。要約askを-sで章PDFのソースIDに限定する
                # ことで、ch00の内容が要約本文に混ざらないようにする。
                author = self._get_or_detect_author(book)

                summary_prompt_path = self._prompt_repo.resolve(book, name, "summary")
                prompt_text = self._build_summary_prompt(
                    book, name, summary_prompt_path.read_text(encoding="utf-8")
                )
                with tempfile.NamedTemporaryFile(
                    "w", suffix=".txt", delete=False, encoding="utf-8"
                ) as tmp:
                    tmp.write(prompt_text)
                    tmp_prompt_path = Path(tmp.name)
                try:
                    answer_text = self._notebooklm_repo.ask(tmp_prompt_path, main_source_id)
                finally:
                    tmp_prompt_path.unlink(missing_ok=True)
                self._footprints_repo.write_summary_markdown(book, name, author, answer_text.strip())
                self._logger.info(f"  {name} {progress}: 要約生成が完了しました")

            if need_audio:
                audio_prompt = self._prompt_repo.resolve(book, name, "audio")
                self._generate_audio_with_progress(f"{name} {progress}", audio_prompt, main_source_id)
                audio_out = self._pdf_repo.audio_path(book, name)
                audio_out.parent.mkdir(parents=True, exist_ok=True)
                self._notebooklm_repo.download_audio(audio_out)
        except subprocess.CalledProcessError as e:
            self._logger.warning(f"  {name} {progress}: FAILED - {e.cmd} (stderr: {e.stderr.strip()[:500]})")
            return ChapterOutcome(chapter=name, status=ChapterStatus.FAILED, detail=str(e))
        except FileNotFoundError as e:
            self._logger.warning(f"  {name} {progress}: FAILED - {e}")
            return ChapterOutcome(chapter=name, status=ChapterStatus.FAILED, detail=str(e))

        self._logger.info(f"  {name} {progress}: 完了")
        return ChapterOutcome(chapter=name, status=ChapterStatus.COMPLETED)
