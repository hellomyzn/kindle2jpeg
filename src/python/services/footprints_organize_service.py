#!/usr/bin/env python3
"""notebooklm_runner(1冊分)完了後にfootprintsヴォルトへ反映するサービス(was pipeline/footprints_organize.py)。

1. 本の各章について、要約が完了しているか確認する(1件も無ければ何もせず終了し、
   再度 make notebook での続行を促す)。要約の整理・TODO反映はAudio Overviewの完了を
   待たずに行う(要約が先に終わりAudioが後から追いつく運用の方が通常であり、Audio未完了
   を理由に整理そのものを止める必要はないため。Issue #11)。
2. footprintsの020.reference/books/直下に残っている、この本の未整理な生MDを対象に、
   claude -p でorganize-bookワークフローをヘッドレス実行し、タグ付け・リネーム・
   YYYY/MM/への移動を行わせる。
3. 「本を読む」タスクが**まだ無ければ**、inbox-book.mdテンプレートで下書きを作成し、
   claude -p でorganize-taskワークフローをヘッドレス実行して整理させる
   (既にタスクがあれば、重複作成を避けるためこのステップをスキップする)。
4. 本のフォルダを 01_pdf/<book>/ から 02_done/<book>/ へ移動するのは、全章の要約・
   Audio Overviewが両方そろって初めて行う(要約だけ終わった章が1つでもあれば移動しない。
   この制約はfootprints_organize_service自身がファイルシステムを実地検査して担保する)。

organize-task は対象ディレクトリ直下の未整理ファイルを全件処理する仕様のため、
本サービスの呼び出しとは無関係な未整理タスクが他にあれば、それも一緒に整理される
(仕様通りの正常動作。詳細: .steering/20261230-notebooklm-ingest-pipeline/decisions.md)。
"""

from __future__ import annotations

import logging
import unicodedata
from pathlib import Path

from common.config import BOOKS_DIR, FOOTPRINTS_ROOT, ORGANIZE_BOOKS_WORKFLOW, ORGANIZE_TASKS_WORKFLOW, TASKS_DIR
from models.organize_result import OrganizeResult
from models.task_document import build_task_draft_text
from repositories.claude_cli_repository import ClaudeCliPort, ClaudeCliRepository
from repositories.done_repository import DoneRepository
from repositories.footprints_repository import FootprintsRepository
from repositories.pdf_repository import PdfRepository


class FootprintsOrganizeService:
    def __init__(
        self,
        pdf_repo: PdfRepository | None = None,
        done_repo: DoneRepository | None = None,
        footprints_repo: FootprintsRepository | None = None,
        claude_repo: ClaudeCliPort | None = None,
        logger: logging.Logger | None = None,
    ):
        self._pdf_repo = pdf_repo or PdfRepository()
        self._done_repo = done_repo or DoneRepository()
        self._logger = logger or logging.getLogger("footprints_organize")
        # このサービスはホスト上で実行される前提のため、footprintsヴォルトへは
        # (コンテナ内notebook_ingestが使う書き込みマウントパスではなく)実パスで直接アクセスする。
        self._footprints_repo = footprints_repo or FootprintsRepository(books_dir=BOOKS_DIR, tasks_dir=TASKS_DIR)
        self._claude_repo = claude_repo or ClaudeCliRepository(self._logger)

    def _target_chapter_names(self, book: str) -> list[str]:
        return [c.name for c in self._pdf_repo.target_chapters(book)]

    def ensure_task(self, book: str, budget: float) -> OrganizeResult:
        """`make notebook`開始時点(処理前)に「本を読む」タスクを先に作る。

        まだどの章も処理していない状態でも、全章分のプレースホルダ(素の章名)付きで
        タスクを先に作ることで、ユーザーが処理開始時点からTODOリストで進捗を追えるようにする。
        既にタスクがあれば何もしない(冪等)。
        """
        book = unicodedata.normalize(
            "NFC", book
        )  # 詳細: notebook_ingest_service.ingest()と同様(Issue #9のフォローアップ)
        book_dir = self._pdf_repo.book_dir(book)
        if not book_dir.is_dir():
            return OrganizeResult(book=book, status="not_found", book_dir=book_dir)

        chapters = self._target_chapter_names(book)
        if not chapters:
            return OrganizeResult(book=book, status="no_target_chapters")

        existing = self._footprints_repo.find_task_path(book)
        if existing is not None:
            return OrganizeResult(book=book, status="task_already_exists", task_path=existing)

        draft_text = build_task_draft_text(
            book,
            chapters,
            {},
            self._footprints_repo.read_inbox_book_template(),
        )
        self._footprints_repo.write_task_draft(book, draft_text)

        self._logger.info("=== organize-task(タスクの先行作成) ===")
        ok = self._claude_repo.run_workflow(
            "以下のワークフローに従って、070.inbox/075.tasksディレクトリの未整理ファイルを整理してください。",
            ORGANIZE_TASKS_WORKFLOW,
            budget,
        )
        if not ok:
            self._logger.warning("ERROR: organize-taskの実行に失敗しました。")
            return OrganizeResult(book=book, status="task_creation_failed")
        return OrganizeResult(book=book, status="task_created")

    def organize(self, book: str, budget: float) -> OrganizeResult:
        book = unicodedata.normalize(
            "NFC", book
        )  # 詳細: notebook_ingest_service.ingest()と同様(Issue #9のフォローアップ)
        book_dir = self._pdf_repo.book_dir(book)
        if not book_dir.is_dir():
            return OrganizeResult(book=book, status="not_found", book_dir=book_dir)

        chapters = self._target_chapter_names(book)
        if not chapters:
            return OrganizeResult(book=book, status="no_target_chapters")

        # 要約の整理・TODO反映はAudioの完了を待たない(Audioは02_done/移動のゲートとしてのみ
        # 使う。下のfully_done参照)。
        summary_ready = [c for c in chapters if self._footprints_repo.summary_exists(book, c)]
        if not summary_ready:
            return OrganizeResult(book=book, status="no_done_chapters")

        has_unorganized = any(self._footprints_repo.raw_summary_path(book, c).exists() for c in summary_ready)
        # organize_book.pyが返す構造化JSON(original_pathのファイル名→new_path)。
        # LLMがtitleを打ち直すことで表記が揺れても(実機で確認: 半角スペース挿入)
        # 影響を受けないよう、可能な場合はこちらを優先してsummary_pathsを組み立てる。
        organized_by_original_name: dict[str, Path] = {}
        if has_unorganized:
            self._logger.info("=== organize-book ===")
            ok, organize_results = self._claude_repo.run_organize_books_workflow(
                "以下のワークフローに従って、020.reference/booksディレクトリの未整理ファイルを整理してください。",
                ORGANIZE_BOOKS_WORKFLOW,
                budget,
            )
            if not ok:
                self._logger.warning("ERROR: organize-bookの実行に失敗しました。処理を中断します。")
                return OrganizeResult(book=book, status="organize_book_failed")
            for r in organize_results:
                if r.get("status") == "success" and r.get("original_path") and r.get("new_path"):
                    organized_by_original_name[Path(r["original_path"]).name] = FOOTPRINTS_ROOT / r["new_path"]
        else:
            self._logger.info("=== organize-book === 整理対象の生MDがありません(スキップ)")

        # 要約が完了している章(summary_ready)だけを対象にする(未完了の章はまだ
        # organize-book後の最終パスを特定できないため)。本1冊をクォータ制限をまたいで
        # 複数回に分けて処理する運用のため、タスクは全章完了を待たず、要約が完了した章だけで
        # 都度作成・更新する。
        summary_paths: dict[str, Path] = {}
        for c in summary_ready:
            original_name = self._footprints_repo.raw_summary_path(book, c).name
            path = organized_by_original_name.get(original_name) or self._footprints_repo.find_organized_path(book, c)
            if path is None:
                self._logger.warning(f"ERROR: organize-book後も{c}の最終パスが特定できません。処理を中断します。")
                return OrganizeResult(book=book, status="organized_path_missing")
            summary_paths[c] = path

        # 「要約する」「Audio化」の一括チェック・02_done/への移動は、要約+Audioの両方が
        # そろった章(fully_done)だけを基準にする(Audio未完了の章が1つでもあれば
        # 02_done/へは移動しない。test_summary_only_done_chapter_blocks_move_to_doneで固定化)。
        fully_done = [c for c in summary_ready if self._pdf_repo.has_audio(book, c)]

        existing_task_path = self._footprints_repo.find_task_path(book)
        if existing_task_path is not None:
            # 通常は`--ensure-task`で先に作成済み。プレースホルダのリンク化・
            # 「要約する」「Audio化」のチェックなど、不足分だけを更新する。
            document = self._footprints_repo.read_task_document(existing_task_path)
            changed = document.update_chapters(fully_done, chapters, summary_paths)
            if changed:
                self._footprints_repo.write_task_document(existing_task_path, document)
                self._logger.info(
                    f"NOTE: 「{book}」を読むタスクを更新しました({existing_task_path.relative_to(FOOTPRINTS_ROOT)})"
                )
            else:
                self._logger.info(f"NOTE: 「{book}」を読むタスクは既に最新です(更新なし)")
        else:
            # `--ensure-task`が実行されていない場合のフォールバック。
            draft_text = build_task_draft_text(
                book,
                chapters,
                summary_paths,
                self._footprints_repo.read_inbox_book_template(),
            )
            self._footprints_repo.write_task_draft(book, draft_text)

            self._logger.info("=== organize-task ===")
            ok = self._claude_repo.run_workflow(
                "以下のワークフローに従って、070.inbox/075.tasksディレクトリの未整理ファイルを整理してください。",
                ORGANIZE_TASKS_WORKFLOW,
                budget,
            )
            if not ok:
                self._logger.warning("ERROR: organize-taskの実行に失敗しました。本のフォルダ移動はスキップします。")
                return OrganizeResult(book=book, status="task_creation_failed")

        if len(fully_done) < len(chapters):
            remaining = [c for c in chapters if c not in fully_done]
            return OrganizeResult(book=book, status="pending_remaining", remaining_chapters=remaining)

        self._logger.info("=== 02_done/への移動 ===")
        dest = self._done_repo.move_to_done(book_dir)
        self._logger.info(f"  {book}: 02_done/{book}/(pdf/・audio/に整理) へ移動しました")
        return OrganizeResult(book=book, status="moved_to_done", book_dir=dest)
