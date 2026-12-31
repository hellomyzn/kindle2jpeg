#!/usr/bin/env python3
"""章PDFを表すDTOと、章名の解析・除外判定(was 複数スクリプトに重複していたchapter_name()/is_excluded())。"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from pathlib import Path

from common.config import EXCLUDED_CHAPTERS


@dataclass(frozen=True)
class Chapter:
    name: str
    pdf_path: Path


def parse_chapter_name(pdf_path: Path, book: str) -> str:
    # "<book>_<chapter>.pdf" -> "<chapter>"
    # macOS(APFS)はファイル名をNFDで正規化して保存するが、Dockerコンテナ内で書き込まれた
    # ファイル名はNFCのままになりうる。bookの濁点・半濁点付き文字でこの正規化形式が食い違うと
    # 素のstartswith()ではプレフィックスが剥がれず、章名がbook名ごと残ってしまう
    # (is_excluded_chapter()の除外判定を素通りする不具合の原因だった。Issue #9)。
    stem = unicodedata.normalize("NFC", pdf_path.stem)
    prefix = unicodedata.normalize("NFC", f"{book}_")
    return stem[len(prefix):] if stem.startswith(prefix) else stem


def is_excluded_chapter(name: str) -> bool:
    base = name.split("-")[0]  # "ch02-0" -> "ch02"
    return base in EXCLUDED_CHAPTERS
