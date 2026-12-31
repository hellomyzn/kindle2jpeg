"""repositories/notebooklm_cli_repository.pyのユニットテスト。

notebooklm CLIの出力文言からQuotaExceeded/NotebookNotFoundを正しく判別して送出することを
固定化する(いずれも生のCalledProcessErrorとしてクラッシュさせてはいけない準正常ケース)。
"""
from __future__ import annotations

import subprocess
from unittest.mock import MagicMock, patch

import pytest

from models.exceptions import NotebookNotFound, QuotaExceeded
from repositories.notebooklm_cli_repository import NotebooklmCliRepository


def _completed(stdout: str = "", stderr: str = "", returncode: int = 1) -> MagicMock:
    result = MagicMock()
    result.returncode = returncode
    result.stdout = stdout
    result.stderr = stderr
    return result


def test_run_raises_notebook_not_found_for_missing_notebook() -> None:
    repo = NotebooklmCliRepository(logger=MagicMock())
    stderr = (
        "Error: Notebook not found: c6ef8fc6-60c2-487c-93a0-3110bcd071c5 — "
        "The server rejected this request (not found)."
    )
    with patch("subprocess.run", return_value=_completed(stderr=stderr)):
        with pytest.raises(NotebookNotFound):
            repo.use_notebook("c6ef8fc6-60c2-487c-93a0-3110bcd071c5")


def test_run_raises_quota_exceeded_before_notebook_not_found_check() -> None:
    # 両方の文言が混在することは実際には無いはずだが、QuotaExceededの判定が優先されることを
    # 念のため固定化する(既存の挙動を変えていないことの確認)。
    repo = NotebooklmCliRepository(logger=MagicMock())
    with patch("subprocess.run", return_value=_completed(stderr="RateLimitError: quota exceeded")):
        with pytest.raises(QuotaExceeded):
            repo.use_notebook("some-id")


def test_run_raises_plain_called_process_error_for_other_failures() -> None:
    repo = NotebooklmCliRepository(logger=MagicMock())
    with patch("subprocess.run", return_value=_completed(stderr="some unrelated failure")):
        with pytest.raises(subprocess.CalledProcessError):
            repo.use_notebook("some-id")
