#!/usr/bin/env python3
"""01_pdf/<book>/の章PDFをNotebookLMに投入し、要約・Audio Overviewを生成するサービス(was pipeline/notebooklm_runner.py)。

要約・Audio Overview・ノートブック作成はいずれも消費が発生するため、章ごとに
「要約は既にあるか」「Audioは既にあるか」を個別にチェックし、**無いものだけ**を生成する
(単一の完了マーカーに頼らない)。これにより、クォータ制限で処理が途中で打ち切られても、
次回実行時に完了済みの分を再生成せずに再開できる。

Audio Overview生成は1ノートブックにつき同時に1件までしか実行できないことを実機で確認済み
(2件同時に`generate audio`すると2件目はRateLimitErrorになり、リトライしても解消しない)。
そのため「真の並列」ではなく、**要約生成(メインスレッド、章ごとに逐次)とAudio生成
(専用ワーカースレッド、キュー経由で1件ずつ)を分離する**パイプライン構成にしている
(Issue #5)。これにより、ある章のAudio生成を待っている間に次の章の要約生成を進められ、
Audio生成の待ち時間によって全体の処理がブロックされなくなる。

スレッド間の責務分担:
- `.notebook_id`/`.author`/`.sources/*.id`キャッシュファイルへの書き込みは**メインスレッドのみ**
  が行う(`_ensure_source()`/`_ensure_book_notebook()`はメインスレッドからしか呼ばない)。
  Audioワーカーには解決済みのsource_idだけをAudioJobとして渡すことで、2スレッドが同じ
  キャッシュファイルへ同時書き込みする競合を避けている。
- 章ごとの最終結果(`results`辞書)は、Audio生成が不要だった章は**メインスレッドのみ**が、
  Audio生成が必要だった章は**ワーカースレッドのみ**が書き込む(1章につき書き込み主体は
  常に1つ)。`results_lock`はこの辞書への読み書きを保護する。
- クォータ/レート制限はどちらのスレッドでも検知しうる。検知した側が`stop_event`を立てる。
  メインスレッドはそれ以降の章の処理を打ち切り、ワーカーはキューに残っている未処理分を
  (生成を試みずに)読み捨てて終了する。

進捗ログについて: Audio生成の経過時間を`\r`で上書きするステータスバー表示(StatusLine)は、
メインスレッドの通常のログ出力と同じ端末行を取り合うと表示が壊れるため、2スレッド化に伴い
廃止した(開始・完了のログのみに簡略化)。より洗練された「要約用1行+Audio用1行」の同時表示は
必要になれば別途対応する。
"""

from __future__ import annotations

import logging
import queue
import subprocess
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

from common.config import AUDIO_POLL_INTERVAL_SECONDS, AUDIO_TIMEOUT_SECONDS, SOURCE_ADD_TIMEOUT_SECONDS
from models.audio_job import AudioJob
from models.chapter import Chapter, is_excluded_chapter
from models.exceptions import NotebookNotFound, QuotaExceeded
from models.generation_result import ChapterOutcome, ChapterStatus, GenerationResult
from repositories.cache_repository import CacheRepository
from repositories.footprints_repository import FootprintsRepository
from repositories.notebooklm_cli_repository import NotebooklmCliPort, NotebooklmCliRepository
from repositories.pdf_repository import PdfRepository
from repositories.prompt_repository import PromptRepository


class NotebookIngestService:
    def __init__(
        self,
        pdf_repo: PdfRepository | None = None,
        cache_repo: CacheRepository | None = None,
        notebooklm_repo: NotebooklmCliPort | None = None,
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
        # select_book_cli.py(ホストmacOS/APFS)はbook名をNFDで返す一方、過去の実行で
        # NFCのまま書き込まれたfootprints側のtitle/ファイル名が残っていることがある。
        # book引数をここでNFCに統一しておくことで、以降の章名抽出・footprints側の
        # パス構築・既存ファイルとの突き合わせが全て同じ正規化形式で行われるようにする
        # (実機で確認: NFD book名で要約の重複生成が起きた。Issue #9のフォローアップ)。
        book = unicodedata.normalize("NFC", book)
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
            # 本につき1つのノートブック(プロジェクト)を作成・再利用する。章ごとには作らない。
            self._ensure_book_notebook(book)

        total = len(chapters)
        results: dict[str, ChapterOutcome] = {}
        results_lock = threading.Lock()
        # 要約(メインスレッド)とAudio(ワーカースレッド)のクォータ/レート制限は独立している
        # ことを実機ログで確認済み(Audio生成がrate_limitedになった直後でも要約のaskは
        # 問題なく成功する)。単一のイベントで共有すると、Audio側だけが制限に達した場合でも
        # 要約生成の残り章まで無関係に打ち切られてしまうため、イベントを分離する(Issue #10)。
        summary_stop_event = threading.Event()
        audio_stop_event = threading.Event()
        quota_holder: list[str] = []
        audio_queue: queue.Queue[AudioJob | None] = queue.Queue()

        worker = threading.Thread(
            target=self._audio_worker,
            args=(book, audio_queue, results, results_lock, audio_stop_event, quota_holder),
        )
        worker.start()

        try:
            for index, chapter in enumerate(chapters, 1):
                if summary_stop_event.is_set():
                    break
                try:
                    self._process_chapter_summary(book, chapter, index, total, results, results_lock, audio_queue)
                except QuotaExceeded as e:
                    summary_stop_event.set()
                    with results_lock:
                        if not quota_holder:
                            quota_holder.append(str(e))
                    self._logger.info(
                        f"  {chapter.name} ({index}/{total}章目): "
                        f"クォータ/レート制限を検知したため処理を打ち切ります: {e}"
                    )
                    break
        finally:
            audio_queue.put(None)
            worker.join()

        if summary_stop_event.is_set() or audio_stop_event.is_set():
            self._logger.info(
                "NOTE: しばらく待ってから再度 make notebook を実行すると、完了済みの分はスキップして再開します。"
            )
            with results_lock:
                outcomes = [results[c.name] for c in chapters if c.name in results]
                quota_message = quota_holder[0] if quota_holder else ""
            return GenerationResult(book=book, status="quota_exceeded", chapters=outcomes, quota_message=quota_message)

        with results_lock:
            outcomes = [results[c.name] for c in chapters]
        all_ok = all(o.status != ChapterStatus.FAILED for o in outcomes)
        return GenerationResult(book=book, status="completed" if all_ok else "failed", chapters=outcomes)

    def _ensure_book_notebook(self, book: str) -> str:
        notebook_id = self._cache_repo.read_notebook_id(book)
        if notebook_id is not None:
            try:
                self._notebooklm_repo.use_notebook(notebook_id)
                return notebook_id
            except NotebookNotFound as e:
                # キャッシュ済みのノートブックが外部要因(削除等)で消失した準正常ケース。
                # クラッシュさせず、キャッシュを破棄して新規ノートブックを作り直す
                # (紐づくソースキャッシュも無効になっているため合わせて破棄する)。
                self._logger.info(
                    f"NOTE: キャッシュ済みのノートブック({notebook_id})がNotebookLM側に"
                    f"見つかりませんでした(削除された可能性があります): {e}"
                )
                self._logger.info("NOTE: ノートブック・ソースのキャッシュを破棄して新規作成します。")
                self._cache_repo.clear_notebook_and_sources(book)

        notebook_id = self._notebooklm_repo.create_notebook(book)
        self._cache_repo.write_notebook_id(book, notebook_id)
        return notebook_id

    def _ensure_source(self, book: str, chapter: str, pdf_path: Path) -> str:
        # メインスレッドからのみ呼び出す(キャッシュファイルへの書き込みを1スレッドに限定するため)。
        source_id = self._cache_repo.read_source_id(book, chapter)
        if source_id is not None:
            return source_id

        source_id = self._notebooklm_repo.add_source(pdf_path, SOURCE_ADD_TIMEOUT_SECONDS)
        self._notebooklm_repo.wait_source(source_id, SOURCE_ADD_TIMEOUT_SECONDS)
        self._cache_repo.write_source_id(book, chapter, source_id)
        return source_id

    def _get_or_detect_author(self, book: str) -> str:
        # メインスレッドからのみ呼び出す(_ensure_sourceを内部で使うため)。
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

    def _process_chapter_summary(
        self,
        book: str,
        chapter: Chapter,
        index: int,
        total: int,
        results: dict[str, ChapterOutcome],
        results_lock: threading.Lock,
        audio_queue: queue.Queue[AudioJob | None],
    ) -> None:
        """要約生成(メインスレッド側)を行い、Audio生成が必要ならジョブをキューへ渡す。

        Audio生成が不要な章(既存、またはそもそも不要)の最終結果はここで直接resultsへ書く。
        Audio生成が必要な章の最終結果は、ここでは書かず`_audio_worker`に委ねる(1章の結果を
        書き込む主体を常に1スレッドに限定するため)。
        """
        name = chapter.name
        # ch00/ch99は要約・Audio化の対象外(前付け・索引奥付)。呼び出し元のingest()は
        # target_chapters()で既に除外済みのはずだが、将来の変更で誤ってこのメソッドへ
        # 直接渡されることがないよう、ここでも明示的に検査する(Issue #8)。
        if is_excluded_chapter(name):
            raise AssertionError(
                f"ch00/ch99(除外対象の章)が_process_chapter_summaryに渡されました: book={book}, chapter={name}"
            )
        need_summary = not self._footprints_repo.summary_exists(book, name)
        need_audio = not self._pdf_repo.has_audio(book, name)
        progress = f"({index}/{total}章目)"

        if not need_summary and not need_audio:
            self._logger.info(f"  {name} {progress}: 要約・Audioともに既に存在するためスキップ")
            with results_lock:
                results[name] = ChapterOutcome(chapter=name, status=ChapterStatus.SKIPPED_EXISTING)
            return

        self._logger.info(
            f"  {name} {progress}: 処理開始(要約{'生成' if need_summary else '既存'} / "
            f"Audio{'生成キュー投入' if need_audio else '既存'})"
        )
        try:
            main_source_id = self._ensure_source(book, name, chapter.pdf_path)

            if need_summary:
                self._logger.info(f"  {name} {progress}: 要約生成中...")
                # get_or_detect_authorは、著者未特定時にこの(現在使用中の)ノートブックへ
                # ch00を追加のソースとして加える。要約askを-sで章PDFのソースIDに限定する
                # ことで、ch00の内容が要約本文に混ざらないようにする。
                author = self._get_or_detect_author(book)

                summary_prompt_path = self._prompt_repo.resolve(book, name, "summary")
                prompt_text = self._build_summary_prompt(book, name, summary_prompt_path.read_text(encoding="utf-8"))
                with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tmp:
                    tmp.write(prompt_text)
                    tmp_prompt_path = Path(tmp.name)
                try:
                    answer_text = self._notebooklm_repo.ask(tmp_prompt_path, main_source_id)
                finally:
                    tmp_prompt_path.unlink(missing_ok=True)
                self._footprints_repo.write_summary_markdown(book, name, author, answer_text.strip())
                self._logger.info(f"  {name} {progress}: 要約生成が完了しました")

            audio_prompt_path = self._prompt_repo.resolve(book, name, "audio") if need_audio else None
        except QuotaExceeded:
            raise
        except subprocess.CalledProcessError as e:
            self._logger.warning(f"  {name} {progress}: FAILED - {e.cmd} (stderr: {e.stderr.strip()[:500]})")
            with results_lock:
                results[name] = ChapterOutcome(chapter=name, status=ChapterStatus.FAILED, detail=str(e))
            return
        except FileNotFoundError as e:
            self._logger.warning(f"  {name} {progress}: FAILED - {e}")
            with results_lock:
                results[name] = ChapterOutcome(chapter=name, status=ChapterStatus.FAILED, detail=str(e))
            return

        if need_audio:
            audio_queue.put(
                AudioJob(
                    chapter=name,
                    index=index,
                    total=total,
                    source_id=main_source_id,
                    prompt_path=audio_prompt_path,
                )
            )
        else:
            self._logger.info(f"  {name} {progress}: 完了")
            with results_lock:
                results[name] = ChapterOutcome(chapter=name, status=ChapterStatus.COMPLETED)

    def _audio_worker(
        self,
        book: str,
        audio_queue: queue.Queue[AudioJob | None],
        results: dict[str, ChapterOutcome],
        results_lock: threading.Lock,
        audio_stop_event: threading.Event,
        quota_holder: list[str],
    ) -> None:
        """キューからAudio生成ジョブを1件ずつ取り出して処理する(1ノートブックにつき同時に
        1件までしかAudio生成できないため、ここでの逐次処理が実機検証済みの制約に合致する)。
        """
        while True:
            job = audio_queue.get()
            if job is None:
                return
            if audio_stop_event.is_set():
                # クォータ超過が既に検知されている場合、残りのジョブは生成を試みずに読み捨てる
                # (次回実行時にhas_audio()がFalseのまま残るので、再開時に自動的に対象になる)。
                continue

            name = job.chapter
            progress = f"({job.index}/{job.total}章目)"
            try:
                self._generate_and_download_audio(book, name, progress, job.source_id, job.prompt_path)
            except QuotaExceeded as e:
                audio_stop_event.set()
                with results_lock:
                    if not quota_holder:
                        quota_holder.append(str(e))
                self._logger.info(f"  {name} {progress}: クォータ/レート制限を検知したため処理を打ち切ります: {e}")
                continue
            except subprocess.CalledProcessError as e:
                self._logger.warning(
                    f"  {name} {progress}: Audio生成FAILED - {e.cmd} (stderr: {e.stderr.strip()[:500]})"
                )
                with results_lock:
                    results[name] = ChapterOutcome(chapter=name, status=ChapterStatus.FAILED, detail=str(e))
                continue
            except Exception as e:
                # 想定外の例外でもこのスレッドを黙って落とさない。ここで拾わないと、この章の
                # resultsエントリが永久に欠落し、ingest()の最後でKeyErrorになってしまう。
                self._logger.warning(f"  {name} {progress}: Audio生成FAILED(予期しないエラー) - {e}")
                with results_lock:
                    results[name] = ChapterOutcome(chapter=name, status=ChapterStatus.FAILED, detail=str(e))
                continue

            self._logger.info(f"  {name} {progress}: 完了")
            with results_lock:
                results[name] = ChapterOutcome(chapter=name, status=ChapterStatus.COMPLETED)

    def _generate_and_download_audio(
        self,
        book: str,
        chapter: str,
        progress: str,
        source_id: str,
        prompt_path: Path,
    ) -> None:
        label = f"{chapter} {progress}"
        task_id = self._notebooklm_repo.start_generate_audio(prompt_path, source_id)
        self._logger.info(
            f"  {label}: Audio Overview生成を開始しました(最大{AUDIO_TIMEOUT_SECONDS // 60}分程度かかる場合があります)"
        )

        start = time.monotonic()
        while True:
            elapsed = time.monotonic() - start
            if elapsed > AUDIO_TIMEOUT_SECONDS:
                raise subprocess.CalledProcessError(
                    1,
                    ["notebooklm", "artifact", "poll", task_id],
                    "",
                    "timeout waiting for audio generation",
                )

            poll = self._notebooklm_repo.poll_artifact(task_id)
            status = poll["status"]
            if status == "completed":
                self._logger.info(f"  {label}: Audio Overview生成が完了しました(所要約{int(elapsed // 60)}分)")
                break
            if status in ("failed", "rate_limited"):
                if status == "rate_limited":
                    raise QuotaExceeded(str(poll)[:500])
                raise subprocess.CalledProcessError(
                    1,
                    ["notebooklm", "artifact", "poll", task_id],
                    str(poll),
                    "",
                )
            time.sleep(AUDIO_POLL_INTERVAL_SECONDS)

        # task_idはartifact_idとしてそのまま使える。--artifactで明示的に指定することで、
        # 「最新のAudio」ではなく確実にこの章のものをダウンロードする(Issue #5)。
        audio_out = self._pdf_repo.audio_path(book, chapter)
        audio_out.parent.mkdir(parents=True, exist_ok=True)
        self._notebooklm_repo.download_audio(audio_out, artifact_id=task_id)
