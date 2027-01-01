# template — 章分けテンプレート作成

[← CLI一覧](./README.md)

## 概要

- **Makefileコマンド**: `make template book="<本名>"`(`book=`省略時は`00_screenshot/`配下の本を全件バルク処理)
- **実行環境**: ホスト(`python3 -m cli.template_cli`、コンテナ不要)
- **目的**: `00_screenshot/<book>/`配下に、手動で章分けするためのひな形フォルダ(`00_pending/ch00〜ch10・ch99`、`01_approved/`)を作成する。既に作成済みの本には何もしない(冪等)。

## 引数・オプション

| 引数 | 必須/任意 | デフォルト | 説明 |
|---|---|---|---|
| `-b`, `--book` | 必須 | なし | 本の名前(`00_screenshot/`配下のフォルダ名) |

## 依存関係

- `cli/template_cli.py` → `controllers/template_controller.py`(`TemplateController.handle`) → `services/chapter_template_service.py`(`ChapterTemplateService.create_template`) → `repositories/screenshot_repository.py`(`ScreenshotRepository`: `book_exists`・`has_pending`・`ensure_template_dirs`・`pending_dir`・`approved_dir`)
- 外部プロセス呼び出しなし。`.env`変数の直接参照もなし。
- 章の境界検出はAI/自動検出を行わない(精度の問題で廃止済み。[development-guidelines.md](../dev/development-guidelines.md)参照)。常に人間が`00_pending/`配下へ手動で画像を仕分ける前提。

## データフロー

本プロジェクトの設計書共通の観点([README.mdの対応表](./README.md#各設計書のデータフロー節について)参照)。

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `cli/template_cli.py:main()` | `-b/--book`を受け取り`TemplateController().handle(book=...)`へそのまま渡す |
| 2. バリデーション | `cli/template_cli.py`(argparseの`required=True`) | 形式チェックのみ。本の存在チェックは次段で行う |
| 3. ビジネスロジック | `services/chapter_template_service.py:ChapterTemplateService.create_template()` | 本の存在確認、既存ひな形の冪等性チェック |
| 4. データ書き込み | `repositories/screenshot_repository.py:ScreenshotRepository.ensure_template_dirs()` | `00_pending/ch00〜ch10・ch99`・`01_approved/`をファイルシステムに作成(DBなし) |
| 5. レスポンス組み立て | `controllers/template_controller.py:TemplateController._render()` | `TemplateResult`の内容から標準出力メッセージ・終了コードを決定 |

## シーケンス図

[sequence/template.md](../sequence/template.md)
