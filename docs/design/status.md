# status — パイプライン進捗表示

[← CLI一覧](./README.md)

## 概要

- **Makefileコマンド**: `make status`
- **実行環境**: コンテナ(`docker compose run --rm app python3 -m cli.status_cli`。footprintsのYAML frontmatterを確実に読むため`PyYAML`入りのコンテナ内で実行する)
- **目的**: `00_screenshot/`・`01_pdf/`・`02_done/`各ステージの本の一覧、およびfootprints連携の状況(「本を読む」タスクのTODO件数、要約済みの本、Audio Overview化済みの本)をまとめて表示する。読み取り専用(footprintsヴォルトは書き込みマウントしない)。

## 引数・オプション

引数なし。

## 依存関係

- `cli/status_cli.py` → `controllers/status_controller.py`(`StatusController.handle`) → `services/status_service.py`(`StatusService.render`) → `repositories/screenshot_repository.py`・`repositories/pdf_repository.py`・`repositories/done_repository.py`(各ステージの一覧・Audio有無)、`repositories/footprints_status_repository.py`(`FootprintsStatusRepository`: footprintsの読み取り専用集計)
- 外部プロセス呼び出しなし。`FOOTPRINTS_ROOT`(`.env`)を読み取り専用マウントのパスとして参照する。

## データフロー

本プロジェクトの設計書共通の観点([README.mdの対応表](./README.md#各設計書のデータフロー節について)参照)。読み取り専用のCLIのため「4. データ書き込み」は該当なし。

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `cli/status_cli.py:main()` | 引数なし。`StatusController().handle()`をそのまま呼ぶ |
| 2. バリデーション | (該当なし) | 引数が無いため入力チェックは発生しない |
| 3. ビジネスロジック | `services/status_service.py:StatusService.render()` | 各ステージ(`00_screenshot`/`01_pdf`/`02_done`)・footprints連携の状況を集計 |
| 4. データ書き込み | (該当なし) | 読み取り専用(footprintsヴォルトは書き込みマウントしない) |
| 5. レスポンス組み立て | `controllers/status_controller.py:StatusController._render()`/`_render_stage()` | `StatusReport`の内容から表示行を組み立てて標準出力へ書く |

## シーケンス図

[sequence/status.md](../sequence/status.md)
