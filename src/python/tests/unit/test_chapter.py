"""models/chapter.pyのユニットテスト。

ch00/ch99(前付け・索引奥付)を要約・Audio化の対象から除外する仕様を固定化する
(Issue #8: 除外ロジックの重複解消はクリーンアーキテクチャ移行で既に完了済み。
ここではis_excluded_chapter()の判定そのものをテストで固める)。
"""
from __future__ import annotations

import unicodedata
from pathlib import Path

from models.chapter import is_excluded_chapter, parse_chapter_name


def test_is_excluded_chapter_excludes_ch00_and_ch99() -> None:
    assert is_excluded_chapter("ch00") is True
    assert is_excluded_chapter("ch99") is True


def test_is_excluded_chapter_excludes_split_variants() -> None:
    # 30枚超の章を分割した場合の命名(chNN-0, chNN-1, ...)も、ch00/ch99由来なら除外対象。
    assert is_excluded_chapter("ch00-0") is True
    assert is_excluded_chapter("ch99-1") is True


def test_is_excluded_chapter_does_not_exclude_normal_chapters() -> None:
    assert is_excluded_chapter("ch01") is False
    assert is_excluded_chapter("ch10") is False
    assert is_excluded_chapter("ch02-0") is False


def test_parse_chapter_name_strips_book_prefix() -> None:
    assert parse_chapter_name(Path("book_ch01.pdf"), "book") == "ch01"


def test_parse_chapter_name_falls_back_to_stem_when_prefix_missing() -> None:
    # bookプレフィックスと一致しない場合はstemをそのまま返す(想定外の命名への保険)。
    assert parse_chapter_name(Path("ch01.pdf"), "book") == "ch01"


def test_parse_chapter_name_strips_prefix_despite_nfc_nfd_mismatch() -> None:
    # macOS(APFS)はファイル名をNFDで保存するが、Dockerコンテナ内で書き込まれたファイル名は
    # NFCのままになりうる(Issue #9)。book引数がNFD、ファイル名(stem)がNFCのように正規化
    # 形式が食い違っていても、プレフィックスが正しく剥がれてch00として除外対象になることを
    # 固定化する。
    book_nfc = "現役CTOが教える本"
    book_nfd = unicodedata.normalize("NFD", book_nfc)
    assert book_nfc != book_nfd  # 濁点付き文字が含まれ、正規化形式が実際に異なること自体を確認

    pdf_path = Path(f"{book_nfc}_ch00.pdf")  # コンテナ内で書き込まれた実ファイル名(NFC)を模す

    name = parse_chapter_name(pdf_path, book_nfd)  # bookは別経路由来のNFD表記
    assert name == "ch00"
    assert is_excluded_chapter(name) is True
