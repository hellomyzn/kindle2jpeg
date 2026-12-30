"""repositories/pdf_repository.pyのユニットテスト。

target_chapters()がch00/ch99を確実に除外することを固定化する(Issue #8)。
notebook_ingest_service.py・footprints_organize_service.pyの両方がこの1つの
実装を共用しているため、ここを固めれば両サービスの除外仕様が同時に担保される。
"""
from __future__ import annotations

import repositories.pdf_repository as pdf_repository_module
from repositories.pdf_repository import PdfRepository


def test_target_chapters_excludes_ch00_and_ch99(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(pdf_repository_module, "PDF_ROOT", tmp_path)
    book = "本"
    book_dir = tmp_path / book
    book_dir.mkdir()
    for chapter in ["ch00", "ch01", "ch02-0", "ch02-1", "ch99"]:
        (book_dir / f"{book}_{chapter}.pdf").touch()

    names = [c.name for c in PdfRepository().target_chapters(book)]

    assert names == ["ch01", "ch02-0", "ch02-1"]
    assert "ch00" not in names
    assert "ch99" not in names


def test_list_chapters_includes_ch00_and_ch99(tmp_path, monkeypatch) -> None:
    # list_chapters()自体は全件(ch00/ch99含む)を返す(著者特定用にch00を参照する等、
    # target_chapters()とは別の用途で使われるため)。除外はtarget_chapters()側の責務。
    monkeypatch.setattr(pdf_repository_module, "PDF_ROOT", tmp_path)
    book = "本"
    book_dir = tmp_path / book
    book_dir.mkdir()
    for chapter in ["ch00", "ch01", "ch99"]:
        (book_dir / f"{book}_{chapter}.pdf").touch()

    names = [c.name for c in PdfRepository().list_chapters(book)]

    assert names == ["ch00", "ch01", "ch99"]
