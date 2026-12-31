"""repositories/done_repository.pyのユニットテスト(ファイルシステム直操作、モック不要)。

正常系: move_to_done()が01_pdf/<book>/を02_done/<book>/へ移動し、PDFをpdf/サブフォルダへ
まとめ、処理中キャッシュファイル(.notebook_id/.author/.sources/)を片付けることを固定化する。
境界値: audio/にm4aが無い場合・.sources/自体が無い場合でもhas_audio()・move_to_done()が
例外にならないことを固定化する。
"""

from __future__ import annotations

import repositories.done_repository as done_repository_module
from repositories.done_repository import DoneRepository


def test_list_books_returns_empty_list_when_root_missing(tmp_path, monkeypatch) -> None:
    # 境界値: 02_done/自体が未作成(初回実行前)。
    monkeypatch.setattr(done_repository_module, "DONE_ROOT", tmp_path / "does-not-exist")
    repo = DoneRepository()

    assert repo.list_books() == []


def test_has_audio_true_when_m4a_file_exists(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(done_repository_module, "DONE_ROOT", tmp_path)
    repo = DoneRepository()
    audio_dir = repo.book_dir("本") / "audio"
    audio_dir.mkdir(parents=True)
    (audio_dir / "本_ch01_audio.m4a").touch()

    assert repo.has_audio("本") is True


def test_has_audio_false_when_audio_dir_missing(tmp_path, monkeypatch) -> None:
    # 境界値: audio/フォルダ自体がまだ無い。
    monkeypatch.setattr(done_repository_module, "DONE_ROOT", tmp_path)
    repo = DoneRepository()

    assert repo.has_audio("本") is False


def test_move_to_done_organizes_pdfs_and_cleans_up_cache_files(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(done_repository_module, "DONE_ROOT", tmp_path / "02_done")
    pdf_book_dir = tmp_path / "01_pdf" / "本"
    pdf_book_dir.mkdir(parents=True)
    (pdf_book_dir / "本_ch01.pdf").touch()
    (pdf_book_dir / "本_ch02.pdf").touch()
    (pdf_book_dir / ".notebook_id").write_text("nb-1", encoding="utf-8")
    (pdf_book_dir / ".author").write_text("著者", encoding="utf-8")
    sources_dir = pdf_book_dir / ".sources"
    sources_dir.mkdir()
    (sources_dir / "ch01.id").write_text("src-1", encoding="utf-8")

    repo = DoneRepository()
    dest = repo.move_to_done(pdf_book_dir)

    assert dest == tmp_path / "02_done" / "本"
    assert sorted(p.name for p in (dest / "pdf").glob("*.pdf")) == ["本_ch01.pdf", "本_ch02.pdf"]
    assert not (dest / ".notebook_id").exists()
    assert not (dest / ".author").exists()
    assert not sources_dir.exists()
    assert not (dest / ".sources").exists()


def test_move_to_done_succeeds_without_cache_files(tmp_path, monkeypatch) -> None:
    # 境界値: .notebook_id/.author/.sources/が無い状態(キャッシュ未使用のまま完了した場合)。
    monkeypatch.setattr(done_repository_module, "DONE_ROOT", tmp_path / "02_done")
    pdf_book_dir = tmp_path / "01_pdf" / "本"
    pdf_book_dir.mkdir(parents=True)
    (pdf_book_dir / "本_ch01.pdf").touch()

    repo = DoneRepository()
    dest = repo.move_to_done(pdf_book_dir)

    assert (dest / "pdf" / "本_ch01.pdf").exists()
