# CLI設計書 一覧

本ディレクトリは、`src/python/cli/`配下の各CLI(エンドポイント)のAPI仕様書(引数・依存関係)を記載する。利用者目線の操作手順は[../workflow.md](../workflow.md)、パイプライン全体のステージ構成は[../dev/architecture.md](../dev/architecture.md)を参照。各CLIの詳細な呼び出し順(シーケンス図)は[../sequence/](../sequence/)配下。

| Makefileコマンド | CLI | 設計書 | シーケンス図 | 概要 |
|---|---|---|---|---|
| `make template book=<本名>` | `cli/template_cli.py` | [template.md](./template.md) | [sequence/template.md](../sequence/template.md) | 章分け用のひな形フォルダ(`00_pending/`・`01_approved/`)を作成する |
| `make pdf book=<本名>` | `cli/build_pdfs_cli.py` | [build_pdfs.md](./build_pdfs.md) | [sequence/build_pdfs.md](../sequence/build_pdfs.md) | 承認済み画像から章PDFを作成し、ページ数検証後に元画像を削除する |
| `make status` | `cli/status_cli.py` | [status.md](./status.md) | [sequence/status.md](../sequence/status.md) | 各ステージ(00_screenshot/01_pdf/02_done)・footprints連携の進捗状況を表示する |
| (単独コマンドなし。`make notebook`からbook未指定時に呼ばれる) | `cli/select_book_cli.py` | [select_book.md](./select_book.md) | [sequence/select_book.md](../sequence/select_book.md) | `01_pdf/`配下の本をcursesで対話選択し、本の名前を標準出力に書く |
| `make notebook`(内部で呼ばれる、コンテナ内) | `cli/notebook_ingest_cli.py` | [notebook_ingest.md](./notebook_ingest.md) | [sequence/notebook_ingest.md](../sequence/notebook_ingest.md) | 章PDFをNotebookLMに投入し、要約・Audio Overviewを生成する |
| `make notebook`(内部で呼ばれる、ホスト側。1回の実行で2回呼ばれる) | `cli/footprints_organize_cli.py` | [footprints_organize.md](./footprints_organize.md) | [sequence/footprints_organize.md](../sequence/footprints_organize.md) | footprintsヴォルトへの要約整理・「本を読む」タスク作成・`02_done/`への移動を行う |

## 各設計書の「データフロー」節について

各設計書の「依存関係」節は呼び出し関係を一列で示すだけなので、リクエストに相当する入力を受け取ってから出力を返すまで、処理のどの段階で何が起きているかを追いやすいように「データフロー」節を設けている。本プロジェクトはHTTP API・DBを持たないCLI/ファイルシステムベースのツールのため、一般的なWebアプリのAPI仕様書にあるようなトレース観点(ルーティング/バリデーション/ビジネスロジック/DB書き込み/レスポンス組み立ての5段階)を、下表のように読み替えて適用している。

| 観点 | 本プロジェクトでの対応 |
|---|---|
| 1. ルーティング | `cli/<name>_cli.py`の`main()`。argparseで引数を受け取り、対応する`controllers/`の1メソッドへそのまま渡す。 |
| 2. バリデーション(入力チェック) | argparseの`required`/`type`等による形式チェックが基本。本プロジェクトは独立したバリデーション層を持たないため、ドメイン固有の入力チェック(本の存在確認・前段コマンド未実行の検出等)は`services/`側の最初の分岐で行っていることが多い。 |
| 3. ビジネスロジック | `services/<name>_service.py`の主要メソッド本体。 |
| 4. データベースへの書き込み | DBは無いため、ファイルシステムへの書き込み(PDF生成、footprintsヴォルトへのMarkdown書き込み)・NotebookLM/Claude CLI経由の外部送信と読み替える(`repositories/`配下)。読み取り専用のCLI(`status`等)は該当ステップが無い。 |
| 5. レスポンスの組み立て | `controllers/<name>_controller.py`の`handle()`/`_render()`相当のメソッド。結果DTOの内容から標準出力/stderrへの表示内容と終了コードを決定する。 |

新しい設計書を書く際は[_template.md](./_template.md)を雛形として使う(`template.md`は`template_cli`自体の設計書であり、別物)。

## `make notebook`の合成呼び出しについて

`make notebook`は単一のCLI呼び出しではなく、上記のうち`select_book`(book未指定時のみ)・`footprints_organize`(`--ensure-task`付きで先行実行)・`notebook_ingest`・`footprints_organize`(再度、最終整理)を`Makefile`の`notebook`ターゲットが順に呼び出す合成フローになっている。全体の流れは[notebook_ingest.md](./notebook_ingest.md)の末尾、利用者目線の操作手順は[../workflow.md](../workflow.md)「フェーズ2」を参照。
