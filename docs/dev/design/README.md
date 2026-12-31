# CLI設計書 一覧

本ディレクトリは、`src/python/cli/`配下の各CLI(エンドポイント)のAPI仕様書(引数・依存関係)を記載する。利用者目線の操作手順は[../workflow.md](../../workflow.md)、パイプライン全体のステージ構成は[../architecture.md](../architecture.md)を参照。各CLIの詳細な呼び出し順(シーケンス図)は[../sequence/](../sequence/)配下。

| Makefileコマンド | CLI | 設計書 | シーケンス図 | 概要 |
|---|---|---|---|---|
| `make template book=<本名>` | `cli/template_cli.py` | [template.md](./template.md) | [sequence/template.md](../sequence/template.md) | 章分け用のひな形フォルダ(`00_pending/`・`01_approved/`)を作成する |
| `make pdf book=<本名>` | `cli/build_pdfs_cli.py` | [build_pdfs.md](./build_pdfs.md) | [sequence/build_pdfs.md](../sequence/build_pdfs.md) | 承認済み画像から章PDFを作成し、ページ数検証後に元画像を削除する |
| `make status` | `cli/status_cli.py` | [status.md](./status.md) | [sequence/status.md](../sequence/status.md) | 各ステージ(00_screenshot/01_pdf/02_done)・footprints連携の進捗状況を表示する |
| (単独コマンドなし。`make notebook`からbook未指定時に呼ばれる) | `cli/select_book_cli.py` | [select_book.md](./select_book.md) | [sequence/select_book.md](../sequence/select_book.md) | `01_pdf/`配下の本をcursesで対話選択し、本の名前を標準出力に書く |
| `make notebook`(内部で呼ばれる、コンテナ内) | `cli/notebook_ingest_cli.py` | [notebook_ingest.md](./notebook_ingest.md) | [sequence/notebook_ingest.md](../sequence/notebook_ingest.md) | 章PDFをNotebookLMに投入し、要約・Audio Overviewを生成する |
| `make notebook`(内部で呼ばれる、ホスト側。1回の実行で2回呼ばれる) | `cli/footprints_organize_cli.py` | [footprints_organize.md](./footprints_organize.md) | [sequence/footprints_organize.md](../sequence/footprints_organize.md) | footprintsヴォルトへの要約整理・「本を読む」タスク作成・`02_done/`への移動を行う |

## `make notebook`の合成呼び出しについて

`make notebook`は単一のCLI呼び出しではなく、上記のうち`select_book`(book未指定時のみ)・`footprints_organize`(`--ensure-task`付きで先行実行)・`notebook_ingest`・`footprints_organize`(再度、最終整理)を`Makefile`の`notebook`ターゲットが順に呼び出す合成フローになっている。全体の流れは[notebook_ingest.md](./notebook_ingest.md)の末尾、利用者目線の操作手順は[../workflow.md](../../workflow.md)「フェーズ2」を参照。
