"""services/status_service.pyのサービス層テスト(リポジトリはモック)。

正常系: 4つのリポジトリの結果を1つのStatusReportに集約すること、02_done/の本のうち
audio/に.m4aがある本だけをaudio_booksとして抽出することを固定化する。
境界値: 全リポジトリが空(どのステージにも本が無い)場合に空のStatusReportを返すことを固定化する。
"""

from __future__ import annotations

from unittest.mock import MagicMock

from services.status_service import StatusService


def test_render_aggregates_all_repositories_into_report() -> None:
    screenshot_repo = MagicMock()
    screenshot_repo.list_books.return_value = ["screenshot本"]
    pdf_repo = MagicMock()
    pdf_repo.list_books.return_value = ["pdf本"]
    done_repo = MagicMock()
    done_repo.list_books.return_value = ["done本1", "done本2"]
    done_repo.has_audio.side_effect = lambda b: b == "done本1"
    footprints_status_repo = MagicMock()
    footprints_status_repo.inbox_book_todo_tasks.return_value = ["task.md"]
    footprints_status_repo.summarized_books.return_value = {"本": ["a.md"]}

    service = StatusService(
        screenshot_repo=screenshot_repo,
        pdf_repo=pdf_repo,
        done_repo=done_repo,
        footprints_status_repo=footprints_status_repo,
    )
    report = service.render()

    assert report.screenshot_books == ["screenshot本"]
    assert report.pdf_books == ["pdf本"]
    assert report.done_books == ["done本1", "done本2"]
    assert report.audio_books == ["done本1"]  # has_audio()がTrueの本だけ
    assert report.inbox_book_todo_tasks == ["task.md"]
    assert report.summarized_books == {"本": ["a.md"]}


def test_render_audio_books_empty_when_no_done_book_has_audio() -> None:
    # 正常系(対比ケース): 02_done/に本はあるが、どれもまだAudioが無い。
    done_repo = MagicMock()
    done_repo.list_books.return_value = ["done本"]
    done_repo.has_audio.return_value = False

    service = StatusService(done_repo=done_repo)
    report = service.render()

    assert report.done_books == ["done本"]
    assert report.audio_books == []


def test_render_returns_empty_report_when_all_repositories_empty() -> None:
    # 境界値: どのステージにも本が無い初期状態。
    screenshot_repo = MagicMock()
    screenshot_repo.list_books.return_value = []
    pdf_repo = MagicMock()
    pdf_repo.list_books.return_value = []
    done_repo = MagicMock()
    done_repo.list_books.return_value = []
    footprints_status_repo = MagicMock()
    footprints_status_repo.inbox_book_todo_tasks.return_value = []
    footprints_status_repo.summarized_books.return_value = {}

    service = StatusService(
        screenshot_repo=screenshot_repo,
        pdf_repo=pdf_repo,
        done_repo=done_repo,
        footprints_status_repo=footprints_status_repo,
    )
    report = service.render()

    assert report.screenshot_books == []
    assert report.done_books == []
    assert report.audio_books == []
