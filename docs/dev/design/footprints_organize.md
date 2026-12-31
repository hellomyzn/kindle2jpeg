# footprints_organize — footprints連携・02_doneへの移動

[← CLI一覧](./README.md)

## 概要

- **Makefileコマンド**: 単独のコマンドは無い。`make notebook`の内部から**2回**呼ばれる: (1) `notebook_ingest_cli`実行**前**に`--ensure-task`付きで(「本を読む」タスクの先行作成)、(2) `notebook_ingest_cli`実行**後**に`--ensure-task`無しで(要約の整理・最終的な`02_done/`への移動判定)。
- **実行環境**: ホスト(footprintsヴォルトへ実パスで直接アクセスするため。コンテナ内`notebook_ingest`が使う書き込みマウント経由ではない)
- **目的**: footprintsヴォルトの`020.reference/books/`に残っている未整理な要約生MDを`claude -p`(ヘッドレス実行)でタグ付け・リネーム・月別フォルダへ移動させ(organize-book)、「本を読む」タスクを作成・更新する(organize-task)。全章の要約・Audio Overviewが揃って初めて、本のフォルダを`01_pdf/<book>/`から`02_done/<book>/`へ移動する。

## 引数・オプション

| 引数 | 必須/任意 | デフォルト | 説明 |
|---|---|---|---|
| `--book` | 必須 | なし | 対象の本の名前(`01_pdf/`配下のフォルダ名) |
| `--budget` | 任意 | `CLAUDE_DEFAULT_BUDGET`(`.env`、デフォルト2.0) | `claude -p`1回あたりの`--max-budget-usd`(予算上限) |
| `--log-file` | 任意 | `None`(コンソールのみ) | 詳細ログの出力先 |
| `--ensure-task` | 任意(フラグ) | 指定無し | 指定時は「本を読む」タスクの先行作成のみ行う(`ensure_task()`)。未指定時は要約整理・`02_done/`移動判定を行う(`organize()`) |

## 依存関係

- `cli/footprints_organize_cli.py` → `controllers/footprints_organize_controller.py`(`FootprintsOrganizeController.handle`、`--ensure-task`の有無で`ensure_task()`/`organize()`を呼び分け) → `services/footprints_organize_service.py`(`FootprintsOrganizeService`)
- サービス層が呼ぶrepository: `repositories/pdf_repository.py`(対象章一覧)、`repositories/footprints_repository.py`(要約生MDの検出・タスク下書き作成・タスク文書更新。ホスト用に`books_dir=BOOKS_DIR`・`tasks_dir=TASKS_DIR`を明示的に渡す)、`repositories/done_repository.py`(`02_done/`への移動)、`repositories/claude_cli_repository.py`(`ClaudeCliPort`経由、`claude -p`のsubprocessラッパー)
- 外部プロセス: `claude`(Claude Code CLI、ヘッドレス実行)。呼び出し時は`--allowedTools`/`--disallowedTools`(`CLAUDE_ALLOWED_TOOLS`/`CLAUDE_DISALLOWED_TOOLS`、`.env`)でTask/Agent(サブエージェント起動)を禁止し、`--max-budget-usd`で支出上限を設ける。
- 関連する`.env`変数: `FOOTPRINTS_ROOT`・`CLAUDE_DEFAULT_BUDGET`・`CLAUDE_ALLOWED_TOOLS`・`CLAUDE_DISALLOWED_TOOLS`

## データフロー

本プロジェクトの設計書共通の観点([README.mdの対応表](./README.md#各設計書のデータフロー節について)参照)。`--ensure-task`の有無で呼び分かれる2系統を併記する。

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `cli/footprints_organize_cli.py` | `--book`/`--budget`/`--log-file`/`--ensure-task`を受け取り`FootprintsOrganizeController().handle(...)`へ渡す |
| 2. バリデーション | `controllers/footprints_organize_controller.py:FootprintsOrganizeController.handle()` | `--ensure-task`の有無で`service.ensure_task()`/`service.organize()`のどちらを呼ぶか分岐する以外は、argparseの形式チェックのみ |
| 3. ビジネスロジック | `services/footprints_organize_service.py:FootprintsOrganizeService.ensure_task()`(先行作成)/`organize()`(要約整理・`02_done/`移動判定) | `claude -p`呼び出しによるタグ付け・リネーム・タスク文書更新を含む |
| 4. データ書き込み | `repositories/footprints_repository.py`(要約生MDの検出・タスク下書き作成・タスク文書更新)、`repositories/done_repository.py`(`02_done/`への移動) | footprintsヴォルト・リポジトリ本体へのファイルシステム書き込み(DBなし) |
| 5. レスポンス組み立て | `controllers/footprints_organize_controller.py:FootprintsOrganizeController._render()` | `OrganizeResult`の内容からログ出力・終了コードを決定 |

## シーケンス図

[sequence/footprints_organize.md](../sequence/footprints_organize.md)
