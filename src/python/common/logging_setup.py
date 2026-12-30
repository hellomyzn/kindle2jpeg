#!/usr/bin/env python3
"""コンソールには進捗(INFO)のみ、ログファイルにはコマンド詳細(DEBUG)まで出す共通設定。

旧`pipeline/notebooklm_runner.py`・`pipeline/footprints_organize.py`にほぼ同一実装で
重複していた`setup_logging()`/`print_status()`/`clear_status()`を統合したもの。
ログ設計のルールは`docs/development-guidelines.md`を参照。
"""
from __future__ import annotations

import logging
from pathlib import Path


def setup_logging(name: str, log_file: Path | None) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    logger.handlers.clear()

    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(
            f"%(asctime)s %(levelname)-5s [{name}] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        ))
        logger.addHandler(file_handler)

    return logger
