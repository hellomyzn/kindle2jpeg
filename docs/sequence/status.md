# status のシーケンス図

[← CLI一覧](../design/README.md) | [設計書](../design/status.md)

> このファイルの位置づけ: [architecture.md](../dev/architecture.md)・[workflow.md](../workflow.md)とは別物で、実装レベルの呼び出し順を示す技術ドキュメント。

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli/status_cli.py
    participant Controller as StatusController
    participant Service as StatusService
    participant ScreenshotRepo as ScreenshotRepository
    participant PdfRepo as PdfRepository
    participant DoneRepo as DoneRepository
    participant FpStatusRepo as FootprintsStatusRepository

    User->>CLI: make status (コンテナ内で実行)
    CLI->>Controller: handle()
    Controller->>Service: render()
    Service->>ScreenshotRepo: list_books()
    Service->>PdfRepo: list_books()
    Service->>DoneRepo: list_books()
    loop 02_done/の本ごと
        Service->>DoneRepo: has_audio(book)
    end
    Service->>FpStatusRepo: inbox_book_todo_tasks()
    Service->>FpStatusRepo: summarized_books()
    Service-->>Controller: StatusReport(各ステージ・footprints集計)
    Controller-->>User: 整形済みテキストを標準出力に表示
```
