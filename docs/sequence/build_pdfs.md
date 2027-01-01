# build_pdfs のシーケンス図

[← CLI一覧](../design/README.md) | [設計書](../design/build_pdfs.md)

> このファイルの位置づけ: [architecture.md](../dev/architecture.md)・[workflow.md](../workflow.md)とは別物で、実装レベルの呼び出し順を示す技術ドキュメント。

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli/build_pdfs_cli.py
    participant Controller as BuildPdfsController
    participant Service as PdfBuildService
    participant ScreenshotRepo as ScreenshotRepository
    participant PdfRepo as PdfRepository
    participant DoneRepo as DoneRepository

    User->>CLI: make pdf book="<本名>" (コンテナ内で実行)
    CLI->>Controller: handle(book)
    Controller->>Service: build(book)
    Service->>ScreenshotRepo: book_exists(book)
    alt 00_screenshot/に無い
        Service->>PdfRepo: book_dir(book).is_dir()
        Service->>DoneRepo: book_dir(book).is_dir()
        Service-->>Controller: status="not_found" または "already_processed"
    else 00_screenshot/にある
        Service->>ScreenshotRepo: has_pending(book)
        alt 00_pending/が無い(テンプレート未作成)
            Service-->>Controller: status="template_not_created"
        else ある
            Service->>ScreenshotRepo: approved_dir(book)配下に承認済み画像があるか
            alt 承認済み画像が無い
                Service-->>Controller: status="no_approved_images"
            else 画像がある
                loop 承認済みの章ごと
                    Service->>ScreenshotRepo: chapter_images(chapter_dir)
                    Service->>PdfRepo: write_chapter_pdf(book, name, images) ※img2pdf使用
                    Service->>PdfRepo: count_pdf_pages(out_path) ※pypdf使用
                    Note over Service: 画像枚数とPDFページ数を比較(ok/mismatch)
                end
                alt いずれかの章でページ数不一致
                    Service-->>Controller: status="mismatch"(元画像は削除しない)
                else 00_pending/に未承認の章が残っている
                    Service->>ScreenshotRepo: remaining_pending_dirs(book)
                    Service-->>Controller: status="pending_remaining"(削除しない)
                else 全章OK・未承認なし
                    Service->>ScreenshotRepo: delete_originals_and_approved(book)
                    Service-->>Controller: status="success"
                end
            end
        end
    end
    Controller-->>User: 結果の表示(終了コード)
```
