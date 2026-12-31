"""common/logging_setup.pyのユニットテスト。

正常系: log_file無しではコンソール(INFO)のみ、log_file有りではコンソール(INFO)+
ファイル(DEBUG、全文)の2ハンドラ構成になることを固定化する(docs/development-guidelines.md
のログ設計ルール: INFO以上はコンソール+ファイル両方、DEBUGはファイルのみ)。
境界値: 同じnameで2回呼んでもハンドラが重複しない(既存ハンドラをclearしてから追加する)ことを
固定化する。
"""

from __future__ import annotations

import logging

from common.logging_setup import setup_logging


def test_setup_logging_without_log_file_has_only_console_handler() -> None:
    logger = setup_logging("test_logging_setup_console_only", None)

    assert len(logger.handlers) == 1
    assert isinstance(logger.handlers[0], logging.StreamHandler)
    assert logger.handlers[0].level == logging.INFO
    assert logger.level == logging.DEBUG
    assert logger.propagate is False


def test_setup_logging_with_log_file_adds_file_handler_and_writes_debug(tmp_path) -> None:
    log_file = tmp_path / "logs" / "run.log"

    logger = setup_logging("test_logging_setup_with_file", log_file)
    logger.debug("デバッグ詳細メッセージ")

    assert len(logger.handlers) == 2
    file_handlers = [h for h in logger.handlers if isinstance(h, logging.FileHandler)]
    assert len(file_handlers) == 1
    assert file_handlers[0].level == logging.DEBUG
    assert log_file.is_file()  # 親ディレクトリも自動作成される
    assert "デバッグ詳細メッセージ" in log_file.read_text(encoding="utf-8")


def test_setup_logging_called_twice_does_not_duplicate_handlers() -> None:
    # 境界値: 同じnameのロガーを2回セットアップしても、ハンドラが2重に積み上がらない。
    first = setup_logging("test_logging_setup_idempotent", None)
    second = setup_logging("test_logging_setup_idempotent", None)

    assert first is second
    assert len(second.handlers) == 1
