# footprints_organize のシーケンス図

[← CLI一覧](../design/README.md) | [設計書](../design/footprints_organize.md)

> このファイルの位置づけ: [architecture.md](../dev/architecture.md)・[workflow.md](../workflow.md)とは別物で、実装レベルの呼び出し順を示す技術ドキュメント。このCLIは`make notebook`から**2回**(`--ensure-task`付き/無し)呼ばれるため、2つのフローを分けて示す。合成フロー全体は[notebook_ingest.md](./notebook_ingest.md)を参照。

## 1. `--ensure-task`付き(make notebook開始時、notebook_ingest実行前)

```mermaid
sequenceDiagram
    actor Makefile
    participant CLI as cli/footprints_organize_cli.py
    participant Controller as FootprintsOrganizeController
    participant Service as FootprintsOrganizeService
    participant PdfRepo as PdfRepository
    participant FpRepo as FootprintsRepository
    participant ClaudeRepo as ClaudeCliRepository

    Makefile->>CLI: footprints_organize_cli --book <本名> --budget <予算> --ensure-task
    CLI->>Controller: handle(book, budget, log_file, ensure_task=True)
    Controller->>Service: ensure_task(book, budget)
    Service->>PdfRepo: book_dir(book).is_dir() / target_chapters(book)
    Service->>FpRepo: find_task_path(book)
    alt 既にタスクがある
        FpRepo-->>Service: 既存パス
        Service-->>Controller: status="task_already_exists"
    else まだ無い
        Service->>FpRepo: read_inbox_book_template() / write_task_draft(book, draft)
        Service->>ClaudeRepo: run_workflow(organize-tasksワークフロー, budget)
        ClaudeRepo->>ClaudeRepo: claude -p ...(ヘッドレス実行、--max-budget-usd)
        ClaudeRepo-->>Service: 成功/失敗
        Service-->>Controller: status="task_created" または "task_creation_failed"
    end
    Controller-->>Makefile: 終了コード
```

## 2. `--ensure-task`無し(notebook_ingest実行後、最終整理)

```mermaid
sequenceDiagram
    actor Makefile
    participant CLI as cli/footprints_organize_cli.py
    participant Controller as FootprintsOrganizeController
    participant Service as FootprintsOrganizeService
    participant PdfRepo as PdfRepository
    participant FpRepo as FootprintsRepository
    participant ClaudeRepo as ClaudeCliRepository
    participant DoneRepo as DoneRepository

    Makefile->>CLI: footprints_organize_cli --book <本名> --budget <予算>
    CLI->>Controller: handle(book, budget, log_file, ensure_task=False)
    Controller->>Service: organize(book, budget)
    Service->>PdfRepo: target_chapters(book)
    Service->>FpRepo: summary_exists(book, c) を章ごとに確認
    alt 要約が完了した章が1つもない
        Service-->>Controller: status="no_done_chapters"
    else 1つ以上ある
        Service->>FpRepo: raw_summary_path(book, c).exists() で未整理の生MDを確認
        opt 未整理の生MDがある
            Service->>ClaudeRepo: run_organize_books_workflow(organize-booksワークフロー, budget)
            ClaudeRepo->>ClaudeRepo: claude -p ...(タグ付け・リネーム・YYYY/MM/へ移動)
            ClaudeRepo-->>Service: 成功/失敗 + 移動後パス一覧
        end
        Service->>FpRepo: find_organized_path(book, c) で各章の最終パスを特定
        Service->>PdfRepo: has_audio(book, c) を章ごとに確認(fully_doneの判定)
        Service->>FpRepo: find_task_path(book)
        alt タスクが既にある(通常はensure_task済み)
            Service->>FpRepo: read_task_document / update_chapters / write_task_document
        else 無い(--ensure-task未実行のフォールバック)
            Service->>FpRepo: write_task_draft(book, draft)
            Service->>ClaudeRepo: run_workflow(organize-tasksワークフロー, budget)
        end
        alt 全章が要約+Audioともに完了(fully_done)
            Service->>DoneRepo: move_to_done(book_dir)
            Service-->>Controller: status="moved_to_done"
        else まだ一部未完了
            Service-->>Controller: status="pending_remaining"
        end
    end
    Controller-->>Makefile: 終了コード
```
