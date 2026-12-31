"""repositories/cache_repository.pyのユニットテスト。

clear_notebook_and_sources()が.notebook_id・.sources/*.idだけを破棄し、.author(ノートブック
に依存しない、本自体に関する既知の事実)は残すことを固定化する。
"""
from __future__ import annotations

import repositories.cache_repository as cache_repository_module
from repositories.cache_repository import CacheRepository


def test_clear_notebook_and_sources_removes_notebook_and_source_ids_but_keeps_author(
    tmp_path, monkeypatch,
) -> None:
    monkeypatch.setattr(cache_repository_module, "PDF_ROOT", tmp_path)
    book = "本"
    (tmp_path / book).mkdir()
    repo = CacheRepository()
    repo.write_notebook_id(book, "nb-1")
    repo.write_author(book, "著者")
    repo.write_source_id(book, "ch00", "src-ch00")
    repo.write_source_id(book, "ch01", "src-ch01")

    repo.clear_notebook_and_sources(book)

    assert repo.read_notebook_id(book) is None
    assert repo.read_source_id(book, "ch00") is None
    assert repo.read_source_id(book, "ch01") is None
    assert repo.read_author(book) == "著者"
