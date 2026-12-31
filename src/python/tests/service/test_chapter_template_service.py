"""services/chapter_template_service.pyのサービス層テスト(リポジトリはモック)。

正常系: 初回作成時にensure_template_dirsが呼ばれ、既存時は呼ばれない(冪等)ことを固定化する。
異常系: 00_screenshot/<book>/自体が無い場合にエラーを返しensure_template_dirsを呼ばないことを固定化する。
境界値: TEMPLATE_CHAPTER_NAMESがch00〜ch10・ch99の12個であることを固定化する。
"""

from __future__ import annotations

from unittest.mock import MagicMock

from common.config import REPO_ROOT
from services.chapter_template_service import TEMPLATE_CHAPTER_NAMES, ChapterTemplateService


def test_create_template_creates_dirs_when_not_existing() -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = False
    screenshot_repo.pending_dir.return_value = REPO_ROOT / "fake" / "00_pending"
    screenshot_repo.approved_dir.return_value = REPO_ROOT / "fake" / "01_approved"

    service = ChapterTemplateService(screenshot_repo=screenshot_repo)
    result = service.create_template("本")

    assert result.error is None
    assert result.already_existed is False
    screenshot_repo.ensure_template_dirs.assert_called_once_with("本", TEMPLATE_CHAPTER_NAMES)
    assert result.pending_dir == "fake/00_pending"


def test_create_template_skips_when_already_existing() -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = True
    screenshot_repo.has_pending.return_value = True
    screenshot_repo.pending_dir.return_value = REPO_ROOT / "fake" / "00_pending"
    screenshot_repo.approved_dir.return_value = REPO_ROOT / "fake" / "01_approved"

    service = ChapterTemplateService(screenshot_repo=screenshot_repo)
    result = service.create_template("本")

    assert result.already_existed is True
    screenshot_repo.ensure_template_dirs.assert_not_called()


def test_create_template_returns_error_when_book_dir_missing() -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.book_exists.return_value = False
    screenshot_repo.book_dir.return_value = REPO_ROOT / "fake" / "00_screenshot" / "本"

    service = ChapterTemplateService(screenshot_repo=screenshot_repo)
    result = service.create_template("本")

    assert result.error is not None
    assert "本" in result.error
    screenshot_repo.ensure_template_dirs.assert_not_called()
    screenshot_repo.has_pending.assert_not_called()


def test_template_chapter_names_covers_ch00_to_ch10_and_ch99() -> None:
    # 境界値: 前付け(ch00)・索引奥付(ch99)を含む計12個の章ひな形。
    assert TEMPLATE_CHAPTER_NAMES == (
        "ch00",
        "ch01",
        "ch02",
        "ch03",
        "ch04",
        "ch05",
        "ch06",
        "ch07",
        "ch08",
        "ch09",
        "ch10",
        "ch99",
    )
