"""repositories/claude_cli_repository.pyのユニットテスト。

run_organize_books_workflow()が、organize-books.mdの最終メッセージに含まれる結果JSONを
正しく抜き出せること、また抜き出せない場合に空リストへフォールバックすることを固定化する
(呼び出し元はこれを「構造化結果が得られなかった」とみなし、従来のfind_organized_path()
検索にフォールバックする設計のため)。
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from repositories.claude_cli_repository import ClaudeCliRepository


def _completed(stdout: str = "", returncode: int = 0) -> MagicMock:
    result = MagicMock()
    result.returncode = returncode
    result.stdout = stdout
    result.stderr = ""
    return result


def test_run_organize_books_workflow_extracts_trailing_json() -> None:
    repo = ClaudeCliRepository(logger=MagicMock())
    stdout = (
        "整理が完了しました。\n\n"
        '{"results": [{"status": "success", "original_path": "a_ch01_raw.md", '
        '"new_path": "obsidian/020.reference/books/2026/01/x.md", "title": "本", "chapter": "ch01"}]}'
    )
    with patch("subprocess.run", return_value=_completed(stdout=stdout)):
        ok, results = repo.run_organize_books_workflow("intro", Path(__file__), 2.0)

    assert ok is True
    assert results == [{
        "status": "success", "original_path": "a_ch01_raw.md",
        "new_path": "obsidian/020.reference/books/2026/01/x.md", "title": "本", "chapter": "ch01",
    }]


def test_run_organize_books_workflow_returns_empty_list_when_json_missing() -> None:
    repo = ClaudeCliRepository(logger=MagicMock())
    with patch("subprocess.run", return_value=_completed(stdout="自然文の報告のみ、JSONなし。")):
        ok, results = repo.run_organize_books_workflow("intro", Path(__file__), 2.0)

    assert ok is True
    assert results == []


def test_run_organize_books_workflow_returns_false_on_claude_failure() -> None:
    repo = ClaudeCliRepository(logger=MagicMock())
    with patch("subprocess.run", return_value=_completed(returncode=1)):
        ok, results = repo.run_organize_books_workflow("intro", Path(__file__), 2.0)

    assert ok is False
    assert results == []
