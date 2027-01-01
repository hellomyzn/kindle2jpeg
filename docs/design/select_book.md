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
- curses描画中は標準出力(fd 1)を`/dev/tty`に一時的に差し替え、選択確定後に元のパイプへ戻してから本の名前だけを書く(curses UIループ・fd差し替えはOS/ターミナル固有の関心事のため、あえてcontroller/serviceへ分離せず`cli/`層に残している。[development-guidelines.md](../dev/development-guidelines.md)参照)。

## データフロー

本プロジェクトの設計書共通の観点([README.mdの対応表](./README.md#各設計書のデータフロー節について)参照)。永続化を行わないCLIのため「4. データ書き込み」は該当なし。

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `cli/select_book_cli.py:main()` | 引数なし(argparse不使用)。`SelectBookController().get_books()`を呼ぶ |
| 2. バリデーション | `cli/select_book_cli.py:main()` | `result.error`(本が1冊も無い等)を確認し、あれば標準エラー出力して終了コード1を返す |
| 3. ビジネスロジック | `services/book_selection_service.py:BookSelectionService.list_books()`、`cli/select_book_cli.py:curses_select()` | 一覧取得(service)と、矢印キー/Enterでの対話選択(curses UIループ。OS/ターミナル固有の関心事のためcontroller/serviceへ分離せずこの層に残している) |
| 4. データ書き込み | (該当なし) | 選択結果はファイルやDBに保存せず、呼び出し元プロセスへ一度きり受け渡すのみ |
| 5. レスポンス組み立て | `cli/select_book_cli.py:main()` | curses描画用に退避していた標準出力(fd 1)を`/dev/tty`から元のパイプへ戻し、選ばれた本の名前だけを書く(`Makefile`の`$$()`展開用) |

## シーケンス図

[sequence/select_book.md](../sequence/select_book.md)
