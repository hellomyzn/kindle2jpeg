#!/usr/bin/env python3
"""パイプライン全体で使う例外。"""
from __future__ import annotations


class QuotaExceeded(Exception):
    """notebooklm CLIがクォータ/レート制限に達したと判断した場合に送出する。"""


class NotebookNotFound(Exception):
    """notebooklm CLIが、キャッシュ済みのnotebook_idに対応するノートブックをNotebookLM側で
    見つけられなかった場合に送出する(ノートブックが外部要因で削除・消失した準正常ケース)。
    """
