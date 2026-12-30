#!/usr/bin/env python3
"""cli/template_cli.pyから渡された引数を受け、serviceを呼び、表示内容・終了コードを決める。"""
from __future__ import annotations

from services.chapter_template_service import ChapterTemplateService, TemplateResult


class TemplateController:
    def __init__(self, service: ChapterTemplateService | None = None):
        self._service = service or ChapterTemplateService()

    def handle(self, book: str) -> int:
        result = self._service.create_template(book)
        print(self._render(result))
        return 1 if result.error else 0

    def _render(self, result: TemplateResult) -> str:
        if result.error:
            return f"ERROR: {result.error}"

        if result.already_existed:
            return f"NOTE: '{result.book}' は既にテンプレート作成済みです({result.pending_dir}/ が存在します)。"

        lines = [
            "=" * 60,
            "章分けテンプレートを作成しました。",
            "",
            f"[手動での章分けをお願いします] {result.pending_dir}/",
            f"  {result.book}_Page<N>.jpg を、章ごとに ch00(前付け)/ch01/ch02/.../ch99(索引・奥付)",
            "  という名前のフォルダに仕分けてください(ch00〜ch10・ch99 はひな形として作成済み)。",
            "  1つの章が30枚を超える場合は chNN-0, chNN-1, ... のようにさらに分割してください。",
            f"  仕分けが終わったフォルダは {result.approved_dir}/ に移動(確定)してから、",
            "  再度 make pdf を実行してください。",
            "=" * 60,
        ]
        return "\n".join(lines)
