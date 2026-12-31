"""repositories/prompt_repository.pyのユニットテスト。

正常系: 本別/章別プロンプトが存在すればそれを優先し、無ければ章共通プロンプト、
さらに無ければ全体デフォルト(PROMPTS_ROOT配下)にフォールバックすることを固定化する。
異常系: どの候補も存在しない場合にFileNotFoundErrorを送出することを固定化する。
境界値: kindが"summary"以外(audio)ではデフォルトファイル名が切り替わることを固定化する。
"""

from __future__ import annotations

import pytest
import repositories.prompt_repository as prompt_repository_module
from repositories.prompt_repository import PromptRepository


def _setup(tmp_path, monkeypatch):
    pdf_root = tmp_path / "01_pdf"
    prompts_root = tmp_path / "prompts"
    pdf_root.mkdir()
    prompts_root.mkdir()
    monkeypatch.setattr(prompt_repository_module, "PDF_ROOT", pdf_root)
    monkeypatch.setattr(prompt_repository_module, "PROMPTS_ROOT", prompts_root)
    return pdf_root, prompts_root


def test_resolve_prefers_book_and_chapter_specific_prompt(tmp_path, monkeypatch) -> None:
    pdf_root, prompts_root = _setup(tmp_path, monkeypatch)
    book_dir = pdf_root / "本"
    book_dir.mkdir()
    specific = book_dir / "本_ch01_summary_prompt.txt"
    specific.write_text("章別プロンプト", encoding="utf-8")
    (book_dir / "summary_prompt.txt").write_text("本別プロンプト", encoding="utf-8")
    (prompts_root / "summary_prompt.txt").write_text("デフォルト", encoding="utf-8")

    repo = PromptRepository()
    assert repo.resolve("本", "ch01", "summary") == specific


def test_resolve_falls_back_to_book_level_prompt_when_chapter_specific_missing(tmp_path, monkeypatch) -> None:
    pdf_root, prompts_root = _setup(tmp_path, monkeypatch)
    book_dir = pdf_root / "本"
    book_dir.mkdir()
    book_level = book_dir / "summary_prompt.txt"
    book_level.write_text("本別プロンプト", encoding="utf-8")
    (prompts_root / "summary_prompt.txt").write_text("デフォルト", encoding="utf-8")

    repo = PromptRepository()
    assert repo.resolve("本", "ch01", "summary") == book_level


def test_resolve_falls_back_to_global_default_when_nothing_book_specific(tmp_path, monkeypatch) -> None:
    pdf_root, prompts_root = _setup(tmp_path, monkeypatch)
    default = prompts_root / "summary_prompt.txt"
    default.write_text("デフォルト", encoding="utf-8")

    repo = PromptRepository()
    assert repo.resolve("本", "ch01", "summary") == default


def test_resolve_uses_audio_overview_default_for_non_summary_kind(tmp_path, monkeypatch) -> None:
    # 境界値: kindが"summary"以外(audio)だとデフォルトファイル名が切り替わる。
    pdf_root, prompts_root = _setup(tmp_path, monkeypatch)
    default = prompts_root / "audio_overview_prompt.txt"
    default.write_text("デフォルト(Audio)", encoding="utf-8")

    repo = PromptRepository()
    assert repo.resolve("本", "ch01", "audio") == default


def test_resolve_raises_file_not_found_when_no_candidate_exists(tmp_path, monkeypatch) -> None:
    _setup(tmp_path, monkeypatch)
    repo = PromptRepository()

    with pytest.raises(FileNotFoundError):
        repo.resolve("本", "ch01", "summary")
