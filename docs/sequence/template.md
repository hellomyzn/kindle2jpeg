# template のシーケンス図

[← CLI一覧](../design/README.md) | [設計書](../design/template.md)

> このファイルの位置づけ: [architecture.md](../dev/architecture.md)のパイプライン全体のステージ構成図、[workflow.md](../workflow.md)の利用者目線の操作フローとは別物で、`cli`→`controller`→`service`→`repository`の実装レベルの呼び出し順を示す技術ドキュメント。

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli/template_cli.py
    participant Controller as TemplateController
    participant Service as ChapterTemplateService
    participant Repo as ScreenshotRepository

    User->>CLI: make template book="<本名>"
    CLI->>Controller: handle(book)
    Controller->>Service: create_template(book)
    Service->>Repo: book_exists(book)
    alt 本が存在しない
        Repo-->>Service: False
        Service-->>Controller: TemplateResult(error=...)
        Controller-->>User: ERROR: ... が見つかりません
    else 本が存在する
        Repo-->>Service: True
        Service->>Repo: has_pending(book)
        alt 既に00_pending/がある
            Repo-->>Service: True
            Service-->>Controller: TemplateResult(already_existed=True)
            Controller-->>User: NOTE: 既にテンプレート作成済みです
        else まだ無い
            Repo-->>Service: False
            Service->>Repo: ensure_template_dirs(book, ch00〜ch10・ch99)
            Repo-->>Service: (00_pending/・01_approved/ 作成完了)
            Service-->>Controller: TemplateResult(pending_dir, approved_dir)
            Controller-->>User: 手動で章分けしてくださいという案内
        end
    end
```
