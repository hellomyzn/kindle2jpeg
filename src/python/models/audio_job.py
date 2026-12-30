#!/usr/bin/env python3
"""Audioワーカースレッドへキュー経由で渡す、章ごとのAudio生成ジョブ(Issue #5)。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AudioJob:
    chapter: str
    index: int
    total: int
    source_id: str
    prompt_path: Path
