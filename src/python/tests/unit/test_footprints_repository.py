"""repositories/footprints_repository.pyのユニットテスト。

write_summary_markdown()がch00/ch99(除外対象の章)を拒否することを固定化する
(Issue #8: 将来の呼び出し元の判定ミスに関わらず、書き込み直前でも検査する)。
"""
from __future__ import annotations

import pytest

from repositories.footprints_repository import FootprintsRepository


def test_write_summary_markdown_rejects_ch00(tmp_path) -> None:
    repo = FootprintsRepository(books_dir=tmp_path)

    with pytest.raises(AssertionError):
        repo.write_summary_markdown("本", "ch00", "著者", "本文")

    # 例外発生時、ファイルは一切書き込まれない。
    assert list(tmp_path.glob("*.md")) == []


def test_write_summary_markdown_rejects_ch99(tmp_path) -> None:
    repo = FootprintsRepository(books_dir=tmp_path)

    with pytest.raises(AssertionError):
        repo.write_summary_markdown("本", "ch99", "著者", "本文")


def test_write_summary_markdown_accepts_normal_chapter(tmp_path) -> None:
    repo = FootprintsRepository(books_dir=tmp_path)

    out_path = repo.write_summary_markdown("本", "ch01", "著者", "本文")

    assert out_path.exists()


def test_find_organized_path_tolerates_whitespace_difference_in_title(tmp_path) -> None:
    """organize-bookワークフロー(このリポジトリ外のfootprintsヴォルト側の定義)が、整理時に
    titleへ空白を挿入してしまうことがある(実機で確認)。この程度の揺れでは一致判定が
    壊れないことを固定化する。
    """
    repo = FootprintsRepository(books_dir=tmp_path)
    organized_dir = tmp_path / "2026" / "12"
    organized_dir.mkdir(parents=True)
    organized_file = organized_dir / "20261230_some-slug-ch01.md"
    organized_file.write_text(
        "---\n"
        "title: 現役CTOが教えるAI仕様駆動開発 AIエージェント開発の新常識\n"
        "chapter: ch01\n"
        "---\n\n本文\n",
        encoding="utf-8",
    )

    path = repo.find_organized_path("現役CTOが教えるAI仕様駆動開発AIエージェント開発の新常識", "ch01")

    assert path == organized_file


def test_find_organized_path_tolerates_nfc_nfd_difference_in_title(tmp_path) -> None:
    """book名の正規化形式(NFC/NFD)が食い違っていても一致判定が壊れないことを固定化する
    (実機で確認: select_book_cli.py(macOS/APFS)はNFDを返す一方、過去の実行でNFCのまま
    書き込まれたtitleが残っていると、素の文字列比較では一致しない。Issue #9のフォローアップ)。
    """
    import unicodedata

    book_nfc = "現役CTOが教える本"
    book_nfd = unicodedata.normalize("NFD", book_nfc)
    assert book_nfc != book_nfd

    repo = FootprintsRepository(books_dir=tmp_path)
    organized_dir = tmp_path / "2026" / "12"
    organized_dir.mkdir(parents=True)
    organized_file = organized_dir / "20261230_some-slug-ch01.md"
    organized_file.write_text(
        f"---\ntitle: {book_nfc}\nchapter: ch01\n---\n\n本文\n", encoding="utf-8",
    )

    path = repo.find_organized_path(book_nfd, "ch01")

    assert path == organized_file


def test_find_task_path_tolerates_whitespace_difference_in_heading(tmp_path) -> None:
    """organize-taskワークフロー(同じくこのリポジトリ外のfootprintsヴォルト側の定義)が
    見出しの空白の入れ方を変えてしまっても、既存タスクを見つけられることを固定化する
    (見つけられないと、既存タスクがあるのに無いと誤判定してorganize-taskを再実行し、
    不要なclaude -p呼び出しが発生してしまう)。
    """
    tasks_dir = tmp_path / "2026" / "12"
    tasks_dir.mkdir(parents=True)
    task_file = tasks_dir / "task.md"
    task_file.write_text("# 「現役CTOが教えるAI仕様駆動開発 AIエージェント開発の新常識」を読む\n", encoding="utf-8")

    repo = FootprintsRepository(tasks_dir=tmp_path)
    path = repo.find_task_path("現役CTOが教えるAI仕様駆動開発AIエージェント開発の新常識")

    assert path == task_file
