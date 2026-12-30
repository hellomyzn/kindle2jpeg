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
