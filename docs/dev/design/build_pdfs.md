# build_pdfs — 章PDF作成

[← CLI一覧](./README.md)

## 概要

- **Makefileコマンド**: `make pdf book="<本名>"`(`book=`省略時は`00_screenshot/`配下の本を全件バルク処理)
- **実行環境**: コンテナ(`docker compose run --rm app python3 -m cli.build_pdfs_cli`。PDF生成に`img2pdf`、ページ数検証に`pypdf`を使うため)
- **目的**: `01_approved/`配下の承認済み画像を章ごとにPDF化し、画像枚数とPDFページ数が一致することを検証したうえで、元のスクリーンショット・`00_pending/`・`01_approved/`を削除する。`00_pending/`に未承認の章が残っている場合、または検証に失敗した章がある場合は削除処理を一切行わない(安全側に倒す)。

## 引数・オプション

| 引数 | 必須/任意 | デフォルト | 説明 |
|---|---|---|---|
| `-b`, `--book` | 必須 | なし | 本の名前(フォルダ名) |

## 依存関係

- `cli/build_pdfs_cli.py` → `controllers/build_pdfs_controller.py`(`BuildPdfsController.handle`) → `services/pdf_build_service.py`(`PdfBuildService.build`) → `repositories/screenshot_repository.py`(`ScreenshotRepository`)・`repositories/pdf_repository.py`(`PdfRepository`: `write_chapter_pdf`が`img2pdf`、`count_pdf_pages`が`pypdf`を使用)・`repositories/done_repository.py`(`DoneRepository`、「`01_pdf`/`02_done`に既存か」の判定のみ)
- 外部プロセス呼び出しなし(`img2pdf`/`pypdf`はPythonライブラリとして直接呼ぶ)。`.env`変数の直接参照もなし。
- `make template`が未実行(`00_pending/`が無い)状態で実行するとエラーになり、先に`make template`を実行するよう案内される。

## データフロー

本プロジェクトの設計書共通の観点([README.mdの対応表](./README.md#各設計書のデータフロー節について)参照)。

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `cli/build_pdfs_cli.py:main()` | `-b/--book`を受け取り`BuildPdfsController().handle(book=args.book)`へそのまま渡す |
| 2. バリデーション | `services/pdf_build_service.py:PdfBuildService.build()`冒頭 | 本の存在(`screenshot_repo.book_exists()`)・テンプレート未作成(`has_pending()`)・承認済み画像の有無をガード節で順に確認し、不足があれば即座に該当statusで返す |
| 3. ビジネスロジック | `services/pdf_build_service.py:PdfBuildService.build()` | 章ごとにPDF化し、画像枚数とPDFページ数が一致するか検証(`page_count == len(images)`) |
| 4. データ書き込み | `repositories/pdf_repository.py:PdfRepository.write_chapter_pdf()`(`img2pdf`)、`repositories/screenshot_repository.py:ScreenshotRepository.delete_originals_and_approved()` | 章PDFをファイルシステムに書き込み、検証成功後に元画像を削除(DBなし) |
| 5. レスポンス組み立て | `controllers/build_pdfs_controller.py:BuildPdfsController._render()` | `PdfBuildResult.status`ごとに標準出力/stderrの表示内容と終了コードを決定 |

## シーケンス図

[sequence/build_pdfs.md](../sequence/build_pdfs.md)
