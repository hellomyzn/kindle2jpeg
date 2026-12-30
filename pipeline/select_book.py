#!/usr/bin/env python3
"""01_pdf/配下の本を一覧表示し、ユーザーに上下矢印キー+Enterで1冊選ばせる。

選ばれた本の名前だけを標準出力に書く(Makefileが$$()で受け取れるように)。

curses描画中は標準出力(fd 1)を一時的に/dev/ttyへ差し替える。Makefileの
`book=$$(python3 pipeline/select_book.py)`は標準出力をパイプとして捕捉しており、
cursesがそこへエスケープシーケンスを書こうとすると初期化に失敗する
(ターミナルデバイスではないため)。選択確定後にfd 1を元のパイプへ戻し、
本の名前だけをそこへ書く(途中経過を標準出力へ一切漏らさないことで、
input()のプロンプト引数が標準出力に混ざっていた過去の不具合を再発させない)。

ホスト側で実行するため、ホストのPython(3.9系)でも動くよう`from __future__
import annotations`でPEP 604の`X | None`型注釈を遅延評価させる
(notebooklm_runner.py・footprints_organize.pyで踏んだのと同じ不具合)。
"""
from __future__ import annotations

import curses
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PDF_ROOT = REPO_ROOT / "src" / "kindle-screenshots" / "01_pdf"


def curses_select(stdscr, books: list[str]) -> int | None:
    curses.curs_set(0)
    stdscr.keypad(True)
    idx = 0
    while True:
        stdscr.clear()
        stdscr.addstr(0, 0, "矢印キー(↑/↓)で選び、Enterで決定してください(qでキャンセル)")
        stdscr.addstr(1, 0, "(トークン/クォータ制限のため1冊ずつ処理します)")
        for i, name in enumerate(books):
            attr = curses.A_REVERSE if i == idx else curses.A_NORMAL
            marker = "> " if i == idx else "  "
            stdscr.addstr(i + 3, 0, f"{marker}{name}", attr)
        stdscr.refresh()

        key = stdscr.getch()
        if key in (curses.KEY_UP, ord("k")):
            idx = (idx - 1) % len(books)
        elif key in (curses.KEY_DOWN, ord("j")):
            idx = (idx + 1) % len(books)
        elif key in (10, 13, curses.KEY_ENTER):
            return idx
        elif key in (27, ord("q")):
            return None


def main() -> int:
    books = sorted(d.name for d in PDF_ROOT.iterdir() if d.is_dir()) if PDF_ROOT.is_dir() else []
    if not books:
        print("ERROR: 01_pdf/に処理対象の本がありません。", file=sys.stderr)
        return 1

    # Pythonの高水準open()の"r+"モードはBufferedRandom(seek可能前提)を使うため、
    # seekできないキャラクタデバイス(/dev/tty)では"File or stream is not
    # seekable"で失敗する(実機で確認済みの不具合)。os.open()で生のfdを取得する。
    tty_fd = os.open("/dev/tty", os.O_RDWR)
    saved_stdout_fd = os.dup(1)
    os.dup2(tty_fd, 1)
    try:
        idx = curses.wrapper(curses_select, books)
    finally:
        os.dup2(saved_stdout_fd, 1)
        os.close(saved_stdout_fd)
        os.close(tty_fd)

    if idx is None:
        print("ERROR: キャンセルされました。", file=sys.stderr)
        return 1

    print(books[idx])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
