# notebook_ingest — NotebookLM要約・Audio Overview生成

[← CLI一覧](./README.md)

## 概要

- **Makefileコマンド**: 単独のコマンドは無い。`make notebook`の内部から`docker compose run --rm app python3 -m cli.notebook_ingest_cli ingest --book "<本名>" --log-file "<ログパス>"`として呼ばれる。
- **実行環境**: コンテナ(`notebooklm-py`経由で`notebooklm` CLIを呼ぶため)
- **目的**: `01_pdf/<book>/`の章PDFをNotebookLMに投入し、章ごとに「要約は既にあるか」「Audioは既にあるか」を個別確認したうえで、無いものだけノートブック作成・要約生成・Audio Overview生成・ダウンロードを行う。クォータ/レート制限を検知した場合は終了コード2で打ち切り、次回実行時に未処理分から再開できる。

## 引数・オプション

| 引数 | 必須/任意 | デフォルト | 説明 |
|---|---|---|---|
| `command` (位置引数) | 必須 | なし | `ingest`のみ受け付ける |
| `--book` | 必須 | なし | 処理する本の名前(`01_pdf/`配下のフォルダ名) |
| `--log-file` | 任意 | `None`(コンソールのみ) | 詳細ログ(実行した`notebooklm`コマンド・stdout/stderr全文)の出力先 |

## 依存関係

- `cli/notebook_ingest_cli.py` → `controllers/notebook_ingest_controller.py`(`NotebookIngestController.handle`、`setup_logging`でロガー生成) → `services/notebook_ingest_service.py`(`NotebookIngestService.ingest`)
- サービス層が呼ぶrepository: `repositories/pdf_repository.py`(章一覧・Audio有無)、`repositories/cache_repository.py`(`.notebook_id`/`.author`/`.sources/*.id`キャッシュ)、`repositories/footprints_repository.py`(要約の生MD書き込み。デフォルトはコンテナ内書き込みマウントパス`FOOTPRINTS_BOOKS_MOUNT`)、`repositories/notebooklm_cli_repository.py`(`NotebooklmCliPort`経由、`notebooklm` CLIのsubprocessラッパー)、`repositories/prompt_repository.py`(要約・Audio用プロンプト解決)
- 外部プロセス: `notebooklm` CLI(非公式ライブラリ`notebooklm-py`)
- 関連する`.env`変数: `AUDIO_TIMEOUT_SECONDS`(デフォルト1200秒)・`SOURCE_ADD_TIMEOUT_SECONDS`(180秒)・`AUDIO_POLL_INTERVAL_SECONDS`(15秒)・`FOOTPRINTS_ROOT`(コンテナ内では書き込みマウント経由で間接的に参照)
- **並行処理**: 要約生成(メインスレッド、章ごとに逐次)とAudio Overview生成(専用ワーカースレッド、`queue.Queue`経由で1件ずつ)を分離している(1ノートブックにつき同時に1件までしかAudio生成できない制約への対応。[development-guidelines.md](../dev/development-guidelines.md)「並列化の方針」参照)。

## データフロー

本プロジェクトの設計書共通の観点([README.mdの対応表](./README.md#各設計書のデータフロー節について)参照)。章ごとに繰り返される部分を1サイクル分として示す。

| ステップ | ファイルパス:関数名 | 内容 |
|---|---|---|
| 1. ルーティング | `cli/notebook_ingest_cli.py` | `ingest --book <本名> --log-file <パス>`を受け取り`NotebookIngestController().handle(book, log_file)`へ渡す |
| 2. バリデーション | `services/notebook_ingest_service.py:NotebookIngestService.ingest()`冒頭 | `PdfRepository.target_chapters(book)`で対象章の有無を確認(無ければ早期return) |
| 3. ビジネスロジック | `services/notebook_ingest_service.py:NotebookIngestService.ingest()` | ノートブック確保・章ごとの要約生成(メインスレッド)・Audio Overview生成(ワーカースレッド、`queue.Queue`経由)のパイプライン制御。クォータ/レート制限検知時は`threading.Event`で打ち切る |
| 4. データ書き込み | `repositories/footprints_repository.py`(要約生MD書き込み)、`repositories/cache_repository.py`(`.notebook_id`/`.author`/`.sources/*.id`キャッシュ書き込み、メインスレッドのみ)、`repositories/notebooklm_cli_repository.py`(NotebookLMへのソース投入・要約/Audio生成要求) | ファイルシステム書き込みに加え、NotebookLM(外部クラウドサービス)への送信を伴う(DBなし) |
| 5. レスポンス組み立て | `controllers/notebook_ingest_controller.py:NotebookIngestController._render()` | `GenerationResult`(completed/failed/quota_exceeded)から終了コード(0/1/2)とログ出力内容を決定 |

## シーケンス図

[sequence/notebook_ingest.md](../sequence/notebook_ingest.md)(単体の章処理フローに加え、`make notebook`全体の合成呼び出し図も末尾に掲載)
