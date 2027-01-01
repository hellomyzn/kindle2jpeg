# select_book のシーケンス図

[← CLI一覧](../design/README.md) | [設計書](../design/select_book.md)

> このファイルの位置づけ: [architecture.md](../dev/architecture.md)・[workflow.md](../workflow.md)とは別物で、実装レベルの呼び出し順を示す技術ドキュメント。`make notebook`全体の合成フローは[notebook_ingest.md](./notebook_ingest.md)を参照。

```mermaid
sequenceDiagram
    actor User
    participant Makefile
    participant CLI as cli/select_book_cli.py
    participant Controller as SelectBookController
    participant Service as BookSelectionService
    participant Repo as PdfRepository

    Makefile->>CLI: book=$$(python3 -m cli.select_book_cli) ※book未指定時のみ
    CLI->>Controller: get_books()
    Controller->>Service: list_books()
    Service->>Repo: list_books()
    Repo-->>Service: 01_pdf/配下の本の一覧
    Service-->>Controller: books
    Controller-->>CLI: BookListResult(books)
    alt 本が1件もない
        CLI-->>Makefile: stderr「対象の本がありません」/ exit 1
    else 1件以上ある
        Note over CLI: 標準出力(fd 1)を一時的に/dev/ttyへ差し替え
        CLI->>User: curses UIで矢印キー(↑/↓)+Enterの対話選択
        User-->>CLI: 選択確定 または q/Escでキャンセル
        Note over CLI: fd 1を元のパイプへ戻す
        alt キャンセル
            CLI-->>Makefile: stderr「キャンセルされました」/ exit 1
        else 選択確定
            CLI-->>Makefile: 選ばれた本の名前のみを標準出力に書く / exit 0
        end
    end
```
