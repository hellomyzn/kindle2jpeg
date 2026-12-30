#!/usr/bin/env python3
"""章PDFを表すDTOと、章名の解析・除外判定(was 複数スクリプトに重複していたchapter_name()/is_excluded())。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from common.config import EXCLUDED_CHAPTERS


@dataclass(frozen=True)
class Chapter:
    name: str
    pdf_path: Path


def parse_chapter_name(pdf_path: Path, book: str) -> str:
    # "<book>_<chapter>.pdf" -> "<chapter>"
    stem = pdf_path.stem
    prefix = f"{book}_"
    return stem[len(prefix):] if stem.startswith(prefix) else stem


def is_excluded_chapter(name: str) -> bool:
    base = name.split("-")[0]  # "ch02-0" -> "ch02"
    return base in EXCLUDED_CHAPTERS
