#!/usr/bin/env python3
"""パイプライン全体で使う例外。"""
from __future__ import annotations


class QuotaExceeded(Exception):
    """notebooklm CLIがクォータ/レート制限に達したと判断した場合に送出する。"""
