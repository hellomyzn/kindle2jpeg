"""repositories/screenshot_repository.pyのユニットテスト(ファイルシステム直操作、モック不要)。

正常系: 章分けテンプレート作成後の一覧取得・画像のページ番号順ソート・削除処理を固定化する。
異常系: ページ番号を抽出できないファイル名でValueErrorを送出することを固定化する。
境界値: 00_pending/・01_approved/が未作成の状態での一覧取得は空リストを返すことを固定化する。
"""

from __future__ import annotations

import repositories.screenshot_repository as screenshot_repository_module
from repositories.screenshot_repository import ScreenshotRepository


def test_ensure_template_dirs_creates_pending_and_approved_chapter_dirs(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(screenshot_repository_module, "SCREENSHOT_ROOT", tmp_path)
    repo = ScreenshotRepository()

    repo.ensure_template_dirs("本", ("ch00", "ch01"))

    assert repo.pending_dir("本").is_dir()
    assert repo.approved_dir("本").is_dir()
    assert (repo.pending_dir("本") / "ch00").is_dir()
    assert (repo.pending_dir("本") / "ch01").is_dir()


def test_chapter_images_sorted_by_page_number(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(screenshot_repository_module, "SCREENSHOT_ROOT", tmp_path)
    repo = ScreenshotRepository()
    chapter_dir = tmp_path / "本" / "01_approved" / "ch01"
    chapter_dir.mkdir(parents=True)
    for page in [3, 1, 2]:
        (chapter_dir / f"本_Page{page}.jpg").touch()

    images = repo.chapter_images(chapter_dir)

    assert [p.name for p in images] == ["本_Page1.jpg", "本_Page2.jpg", "本_Page3.jpg"]


def test_page_num_raises_value_error_for_unrecognized_filename(tmp_path) -> None:
    repo = ScreenshotRepository()

    try:
        repo.page_num(tmp_path / "無関係なファイル.jpg")
        assert False, "ValueErrorが送出されるはず"
    except ValueError:
        pass


def test_delete_originals_and_approved_removes_files_and_returns_count(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(screenshot_repository_module, "SCREENSHOT_ROOT", tmp_path)
    repo = ScreenshotRepository()
    book_dir = repo.book_dir("本")
    book_dir.mkdir(parents=True)
    for page in [1, 2]:
        (book_dir / f"本_Page{page}.jpg").touch()
    repo.pending_dir("本").mkdir(parents=True)
    repo.approved_dir("本").mkdir(parents=True)

    deleted_count = repo.delete_originals_and_approved("本")

    assert deleted_count == 2
    assert repo.original_screenshot_files("本") == []
    assert not repo.pending_dir("本").is_dir()
    assert not repo.approved_dir("本").is_dir()


def test_list_books_returns_empty_list_when_root_missing(tmp_path, monkeypatch) -> None:
    # 境界値: 00_screenshot/自体が未作成(初回実行前)。
    monkeypatch.setattr(screenshot_repository_module, "SCREENSHOT_ROOT", tmp_path / "does-not-exist")
    repo = ScreenshotRepository()

    assert repo.list_books() == []


def test_remaining_pending_dirs_empty_when_pending_dir_missing(tmp_path, monkeypatch) -> None:
    # 境界値: テンプレート未作成の本を指定した場合。
    monkeypatch.setattr(screenshot_repository_module, "SCREENSHOT_ROOT", tmp_path)
    repo = ScreenshotRepository()

    assert repo.remaining_pending_dirs("本") == []
    assert repo.approved_chapter_dirs("本") == []


def test_has_pending_and_book_exists_reflect_directory_presence(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(screenshot_repository_module, "SCREENSHOT_ROOT", tmp_path)
    repo = ScreenshotRepository()

    assert repo.book_exists("本") is False
    assert repo.has_pending("本") is False

    repo.pending_dir("本").mkdir(parents=True)

    assert repo.book_exists("本") is True
    assert repo.has_pending("本") is True
