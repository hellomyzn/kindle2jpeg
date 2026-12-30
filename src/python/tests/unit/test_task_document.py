"""models/task_document.pyのユニットテスト。

footprintsヴォルト(ユーザーの実データ)を書き換える前に、テキスト操作ロジック
そのものを固めるためのテスト。ファイルI/Oは一切行わない(TaskDocumentは純粋な
文字列操作のみを持つ)。
"""
from __future__ import annotations

from common.config import FOOTPRINTS_ROOT
from models.task_document import TaskDocument, _chapter_present, build_task_draft_text

SUMMARY_DIR = FOOTPRINTS_ROOT / "obsidian" / "020.reference" / "books" / "2026" / "12"


def make_task_text(listen_lines: str, read_lines: str, acceptance_extra: str = "") -> str:
    return (
        "---\n"
        "created_at: 2026-12-20\n"
        "---\n"
        "# 「テスト本」を読む\n"
        "---\n\n"
        "## Description\n\n"
        "「テスト本」を読む\n\n\n"
        "## Acceptance Criteria\n\n"
        "- [x] PDF化\n"
        "- [ ] Audio化\n"
        "- [ ] 要約する\n"
        f"{acceptance_extra}"
        "- [ ] 聞く\n"
        f"{listen_lines}"
        "- [ ] 要約を読む\n"
        f"{read_lines}"
        "- [ ] 本を読む\n\n"
        "## Review\n\n"
        "- Estimation variance\n\t- N/A\n"
    )


def test_update_chapters_appends_missing_chapters_to_listen_block() -> None:
    text = make_task_text(listen_lines="\t- [ ] ch01\n", read_lines="\t- [ ] ch01\n")
    doc = TaskDocument.from_text(text)

    changed = doc.update_chapters(
        done_chapters=[], all_chapters=["ch01", "ch02"], summary_paths={},
    )

    assert changed is True
    assert "\t- [ ] ch02" in doc.to_text()


def test_update_chapters_is_idempotent_when_already_up_to_date() -> None:
    text = make_task_text(listen_lines="\t- [ ] ch01\n\t- [ ] ch02\n", read_lines="\t- [ ] ch01\n\t- [ ] ch02\n")
    doc = TaskDocument.from_text(text)

    changed = doc.update_chapters(
        done_chapters=[], all_chapters=["ch01", "ch02"], summary_paths={},
    )

    assert changed is False


def test_update_chapters_rewrites_placeholder_to_link_when_summary_organized() -> None:
    text = make_task_text(listen_lines="\t- [ ] ch01\n", read_lines="\t- [ ] ch01\n")
    doc = TaskDocument.from_text(text)
    summary_path = SUMMARY_DIR / "20261231_test-book-ch01.md"
    summary_paths = {"ch01": summary_path}

    changed = doc.update_chapters(
        done_chapters=["ch01"], all_chapters=["ch01"], summary_paths=summary_paths,
    )

    assert changed is True
    expected_link = f"[20261231_test-book-ch01]({summary_path.relative_to(FOOTPRINTS_ROOT).as_posix()})"
    text_out = doc.to_text()
    assert expected_link in text_out
    # 「要約を読む」ブロックのプレースホルダはリンクに置き換わる(「聞く」ブロックの
    # 素のch01プレースホルダは別の項目のため残ったままでよい)。
    read_block = text_out.split("- [ ] 要約を読む", 1)[1]
    assert "\t- [ ] ch01" not in read_block


def test_update_chapters_preserves_checked_state_when_rewriting_to_link() -> None:
    text = make_task_text(listen_lines="\t- [ ] ch01\n", read_lines="\t- [x] ch01\n")
    doc = TaskDocument.from_text(text)
    summary_path = SUMMARY_DIR / "20261231_test-book-ch01.md"

    doc.update_chapters(done_chapters=["ch01"], all_chapters=["ch01"], summary_paths={"ch01": summary_path})

    assert "- [x] [20261231_test-book-ch01]" in doc.to_text()


def test_update_chapters_checks_summarize_and_audio_when_all_chapters_done() -> None:
    text = make_task_text(listen_lines="\t- [ ] ch01\n", read_lines="\t- [ ] ch01\n")
    doc = TaskDocument.from_text(text)

    doc.update_chapters(done_chapters=["ch01"], all_chapters=["ch01"], summary_paths={})

    text_out = doc.to_text()
    assert "- [x] 要約する" in text_out
    assert "- [x] Audio化" in text_out


def test_update_chapters_does_not_check_when_chapters_remain() -> None:
    text = make_task_text(listen_lines="\t- [ ] ch01\n\t- [ ] ch02\n", read_lines="\t- [ ] ch01\n\t- [ ] ch02\n")
    doc = TaskDocument.from_text(text)

    doc.update_chapters(done_chapters=["ch01"], all_chapters=["ch01", "ch02"], summary_paths={})

    text_out = doc.to_text()
    assert "- [ ] 要約する" in text_out
    assert "- [ ] Audio化" in text_out


def test_chapter_present_does_not_false_positive_on_prefix_match() -> None:
    # "ch1"は"ch10"の一部分として誤検出してはいけない(境界判定の正しさを担保する)。
    assert _chapter_present("ch1", "\t- [ ] ch10") is False
    assert _chapter_present("ch1", "\t- [ ] ch1") is True


def test_chapter_present_matches_linked_placeholder() -> None:
    # 整理済みノートのリンク化後は "...-chNN](path)" または "..._chNN](path)" の形になる。
    assert _chapter_present("ch02", "\t- [ ] [20261230_some-book-ch02](020.reference/books/x.md)") is True


def test_build_task_draft_text_uses_plain_placeholders_when_no_summary_yet() -> None:
    template = "---\ncreated_at:\n---\n# dummy\n"
    text = build_task_draft_text("テスト本", ["ch01", "ch02"], {}, template)

    assert "「テスト本」を読む" in text
    assert "\t- [ ] ch01" in text
    assert "\t- [ ] ch02" in text
    assert "- [x] PDF化" in text
    assert "- [ ] Audio化" in text


def test_build_task_draft_text_uses_links_for_already_organized_chapters() -> None:
    template = "---\ncreated_at:\n---\n# dummy\n"
    summary_path = SUMMARY_DIR / "20261231_test-book-ch01.md"

    text = build_task_draft_text("テスト本", ["ch01", "ch02"], {"ch01": summary_path}, template)

    expected_link = f"[20261231_test-book-ch01]({summary_path.relative_to(FOOTPRINTS_ROOT).as_posix()})"
    assert expected_link in text
    assert "\t- [ ] ch02" in text
