# select_book — 対話的な本の選択

[← CLI一覧](./README.md)

## 概要

- **Makefileコマンド**: 単独のコマンドは無い。`make notebook`実行時、`book=`が省略された場合にのみ`Makefile`内部から`book=$$(python3 -m cli.select_book_cli)`として呼ばれる。
- **実行環境**: ホスト(curses UIを使うため。コンテナ内では対話端末が無く動作しない想定)
- **目的**: `01_pdf/`配下の本を矢印キー(↑/↓)+Enterで対話選択させ、選ばれた本の名前**だけ**を標準出力に書く(`Makefile`が`$$()`でそのまま受け取れるようにするため)。NotebookLMのトークン/クォータ制限により、1回の実行で1冊だけ処理する運用の入口にあたる。

## 引数・オプション

引数なし(`argparse`を使わない。curses UIのみ)。

## 依存関係

- `cli/select_book_cli.py` → `controllers/select_book_controller.py`(`SelectBookController.get_books`) → `services/book_selection_service.py`(`BookSelectionService.list_books`) → `repositories/pdf_repository.py`(`PdfRepository.list_books`)
- 外部プロセス呼び出しなし。`.env`変数の直接参照もなし。
- curses描画中は標準出力(fd 1)を`/dev/tty`に一時的に差し替え、選択確定後に元のパイプへ戻してから本の名前だけを書く(curses UIループ・fd差し替えはOS/ターミナル固有の関心事のため、あえてcontroller/serviceへ分離せず`cli/`層に残している。[development-guidelines.md](../development-guidelines.md)参照)。

## シーケンス図

[sequence/select_book.md](../sequence/select_book.md)
