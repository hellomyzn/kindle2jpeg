"""repositories/footprints_status_repository.pyのユニットテスト(読み取り専用集計)。

正常系: frontmatterのtags/statusからinbox/book TODOタスクを拾う・ファイル名からslugを
抽出して本ごとにグルーピングすることを固定化する。
異常系: frontmatterが壊れている(YAML構文エラー・閉じの`---`が無い)場合に例外を送出せず
空のdictへフォールバックすることを固定化する。
境界値: 対象ディレクトリ自体が存在しない場合は空の結果を返すことを固定化する。
"""

from __future__ import annotations

import repositories.footprints_status_repository as footprints_status_repository_module
from repositories.footprints_status_repository import FootprintsStatusRepository


def _write_md(path, frontmatter_body: str, body: str = "本文") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{frontmatter_body}\n---\n\n{body}\n", encoding="utf-8")


def test_read_frontmatter_parses_tags_and_status(tmp_path) -> None:
    repo = FootprintsStatusRepository()
    md_path = tmp_path / "task.md"
    _write_md(md_path, "tags:\n  - inbox/book\nstatus:\n  - 1.TODO")

    fm = repo.read_frontmatter(md_path)

    assert fm["tags"] == ["inbox/book"]
    assert fm["status"] == ["1.TODO"]


def test_read_frontmatter_returns_empty_dict_when_no_frontmatter(tmp_path) -> None:
    md_path = tmp_path / "plain.md"
    md_path.write_text("フロントマターなしの本文のみ\n", encoding="utf-8")
    repo = FootprintsStatusRepository()

    assert repo.read_frontmatter(md_path) == {}


def test_read_frontmatter_returns_empty_dict_on_invalid_yaml(tmp_path) -> None:
    # 異常系: YAMLとして壊れている(コロンの後に開き括弧が閉じられない等)場合、例外にせず{}にする。
    md_path = tmp_path / "broken.md"
    md_path.write_text("---\ntags: [inbox/book\n---\n\n本文\n", encoding="utf-8")
    repo = FootprintsStatusRepository()

    assert repo.read_frontmatter(md_path) == {}


def test_read_frontmatter_returns_empty_dict_when_closing_marker_missing(tmp_path) -> None:
    # 異常系: 閉じの---が無い(partsが3未満になる)場合も{}にフォールバックする。
    md_path = tmp_path / "unterminated.md"
    md_path.write_text("---\ntags: [inbox/book]\n\n本文(閉じマーカーなし)\n", encoding="utf-8")
    repo = FootprintsStatusRepository()

    assert repo.read_frontmatter(md_path) == {}


def test_inbox_book_todo_tasks_filters_by_tag_and_status(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(footprints_status_repository_module, "FOOTPRINTS_ROOT", tmp_path)
    tasks_dir = tmp_path / "obsidian" / "070.inbox" / "075.tasks"
    matched = tasks_dir / "match.md"
    _write_md(matched, "tags:\n  - inbox/book\nstatus:\n  - 1.TODO")
    # タグはあるがstatusが違う(除外対象)。
    _write_md(tasks_dir / "done.md", "tags:\n  - inbox/book\nstatus:\n  - 9.DONE")
    # inbox/bookタグが無い(除外対象)。
    _write_md(tasks_dir / "other.md", "tags:\n  - inbox/other\nstatus:\n  - 1.TODO")

    repo = FootprintsStatusRepository()
    result = repo.inbox_book_todo_tasks()

    assert result == [matched]


def test_inbox_book_todo_tasks_accepts_scalar_tags_and_status(tmp_path, monkeypatch) -> None:
    # 境界値: tags/statusがリストでなく単一のスカラー値で書かれているケース(_as_list経由)。
    monkeypatch.setattr(footprints_status_repository_module, "FOOTPRINTS_ROOT", tmp_path)
    tasks_dir = tmp_path / "obsidian" / "070.inbox" / "075.tasks"
    matched = tasks_dir / "scalar.md"
    _write_md(matched, "tags: inbox/book\nstatus: 1.TODO")

    repo = FootprintsStatusRepository()

    assert repo.inbox_book_todo_tasks() == [matched]


def test_inbox_book_todo_tasks_returns_empty_list_when_dir_missing(tmp_path, monkeypatch) -> None:
    # 境界値: 070.inbox/075.tasks自体が無い(初回実行時)。
    monkeypatch.setattr(footprints_status_repository_module, "FOOTPRINTS_ROOT", tmp_path)

    repo = FootprintsStatusRepository()

    assert repo.inbox_book_todo_tasks() == []


def test_summarized_books_groups_by_slug_extracted_from_filename(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(footprints_status_repository_module, "FOOTPRINTS_ROOT", tmp_path)
    books_dir = tmp_path / "obsidian" / "020.reference" / "books" / "2026" / "12"
    books_dir.mkdir(parents=True)
    (books_dir / "20261230_本-ch01.md").touch()
    (books_dir / "20261231_本-ch02.md").touch()

    repo = FootprintsStatusRepository()
    result = repo.summarized_books()

    assert result["本"] == [books_dir / "20261230_本-ch01.md", books_dir / "20261231_本-ch02.md"]


def test_summarized_books_falls_back_to_stem_when_filename_unrecognized(tmp_path, monkeypatch) -> None:
    # 境界値: 日付プレフィックスの命名規則に合わないファイル名(regexに一致しない)。
    monkeypatch.setattr(footprints_status_repository_module, "FOOTPRINTS_ROOT", tmp_path)
    books_dir = tmp_path / "obsidian" / "020.reference" / "books"
    books_dir.mkdir(parents=True)
    unrecognized = books_dir / "命名規則に合わないファイル.md"
    unrecognized.touch()

    repo = FootprintsStatusRepository()
    result = repo.summarized_books()

    assert result["命名規則に合わないファイル"] == [unrecognized]
