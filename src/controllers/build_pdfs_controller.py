#!/usr/bin/env python3
"""cli/build_pdfs_cli.pyから渡された引数を受け、serviceを呼び、表示内容・終了コードを決める。"""
from __future__ import annotations

import sys

from common.config import REPO_ROOT
from services.pdf_build_service import PdfBuildResult, PdfBuildService


class BuildPdfsController:
    def __init__(self, service: PdfBuildService | None = None):
        self._service = service or PdfBuildService()

    def handle(self, book: str) -> int:
        result = self._service.build(book)
        return self._render(result)

    def _render(self, result: PdfBuildResult) -> int:
        if result.status == "not_found":
            print(
                f"ERROR: {result.screenshot_dir} が見つかりません。本の名前(book=)を確認してください。",
                file=sys.stderr,
            )
            return 1

        if result.status == "already_processed":
            print(
                f"ERROR: '{result.book}' は既に 01_pdf/ または 02_done/ に処理済みです。"
                "00_screenshot/ には存在しません。",
                file=sys.stderr,
            )
            return 1

        if result.status == "template_not_created":
            print(
                f"ERROR: '{result.book}' はまだテンプレートが作成されていません。"
                f"先に 'make template book=\"{result.book}\"' を実行してください。",
                file=sys.stderr,
            )
            return 1

        if result.status == "no_approved_images":
            print(f"NOTE: 承認済みの画像がまだありません: {result.approved_dir}")
            return 0

        print("=== PDF作成 ===")
        for c in result.chapters:
            if c.skipped:
                print(f"  {c.name}: 画像が0枚のためスキップ")
            else:
                status = "OK" if c.ok else "MISMATCH"
                print(f"  {c.name:12s} 画像{c.image_count:4d}枚 -> PDF{c.page_count:4d}ページ  [{status}]")

        if result.status == "no_results":
            print("NOTE: PDF化対象の章がありませんでした。")
            return 0

        if result.status == "mismatch":
            print(
                "FAILED: 画像枚数とPDFページ数が一致しない章があります。"
                "元画像・00_pending/・01_approved/ は削除していません。",
                file=sys.stderr,
            )
            return 1

        if result.status == "pending_remaining":
            names = ", ".join(result.remaining_pending_names)
            print()
            print(
                f"NOTE: 00_pending/ に未承認の章が残っています({names})。"
                "元画像・00_pending/・01_approved/ は削除せずに残します。"
            )
            return 0

        # success
        print()
        print(f"OK: 全{result.produced_count}章のPDF作成・検証に成功しました。")
        print(f"削除: 元画像{result.deleted_originals_count}枚、00_pending/、01_approved/")
        print(f"最終的な章PDFは {result.out_dir.relative_to(REPO_ROOT)} にあります。")
        return 0
