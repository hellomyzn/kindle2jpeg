# リポジトリ構造定義書

## 現状の構成(2026-12-31時点)

```
kindle2jpeg/
├── CLAUDE.md                  # プロジェクトメモリ(本ルール)
├── README.md                  # kindle2jpeg.scptの使い方・ライセンス
├── Makefile                   # 各コマンドの実行用(screenshot, template, pdf, status, notebook, notebooklm, test等)
├── kindle2jpeg.scpt           # Kindleスクショ自動取得(AppleScript)
├── .env                       # kindle2jpeg.scpt用の設定値の実体(Git管理対象外、src/.envとは別物)
├── .env.example               # 上記のデフォルト値付きテンプレート(コミット対象)
├── Dockerfile                 # notebooklm-py実行用コンテナ(ENV PYTHONPATH=/workspace/src)
├── pyproject.toml             # pytest設定([tool.pytest.ini_options]、testpaths=src/tests)
├── .gitignore
├── docs/                      # 永続的ドキュメント
│   ├── product-requirements.md
│   ├── architecture.md
│   ├── workflow.md
│   ├── repository-structure.md
│   ├── development-guidelines.md
│   └── glossary.md
├── .steering/                 # 作業単位のドキュメント(過去の作業ディレクトリを参照用に保持)
│   └── [YYYYMMDD]-[作業タイトル]/
│       ├── requirements.md
│       ├── design.md
│       ├── tasklist.md
│       ├── blockers.md        # (オプション)問題・障害の記録
│       └── decisions.md       # (オプション)重要な決定事項の記録
└── src/                       # パイプライン実行コード(クリーンアーキテクチャ構成)
    ├── .env                    # 設定値の実体(Git管理対象外、個人の値)
    ├── .env.example            # デフォルト値付きテンプレート(コミット対象)
    ├── common/                 # 設定読み込み・ロギングなど横断的な共通モジュール
    │   ├── config.py           # .envを読み込み、REPO_ROOT/DATA_ROOT等の定数を公開
    │   └── logging_setup.py    # setup_logging(name, log_file), StatusLine(進捗の1行上書き表示)
    ├── cli/                    # 最薄のエントリポイント(argparse定義+終了コードのreturn/exitのみ)
    │   ├── template_cli.py             # was pipeline/chapters_template.py
    │   ├── build_pdfs_cli.py           # was pipeline/build_chapter_pdfs.py
    │   ├── status_cli.py               # was pipeline/status.py
    │   ├── select_book_cli.py          # was pipeline/select_book.py
    │   ├── notebook_ingest_cli.py      # was pipeline/notebooklm_runner.py
    │   └── footprints_organize_cli.py  # was pipeline/footprints_organize.py
    ├── controllers/            # cliから渡された引数を受け、serviceを呼び、表示内容・終了コードを決める(cli/と1:1対応)
    │   ├── template_controller.py
    │   ├── build_pdfs_controller.py
    │   ├── status_controller.py
    │   ├── select_book_controller.py
    │   ├── notebook_ingest_controller.py
    │   └── footprints_organize_controller.py
    ├── services/               # ビジネスロジック・オーケストレーション
    │   ├── chapter_template_service.py
    │   ├── pdf_build_service.py
    │   ├── status_service.py
    │   ├── book_selection_service.py
    │   ├── notebook_ingest_service.py
    │   └── footprints_organize_service.py
    ├── repositories/           # データアクセス・外部システム境界
    │   ├── screenshot_repository.py          # 00_screenshot/ アクセス
    │   ├── pdf_repository.py                 # 01_pdf/ アクセス(章一覧化・PDF書き込み・ページ数検証)
    │   ├── done_repository.py                # 02_done/ アクセス(移動・pdf/サブフォルダ整理・キャッシュ掃除)
    │   ├── cache_repository.py               # .notebook_id/.author/.sources/*.id
    │   ├── notebooklm_cli_repository.py      # `notebooklm` CLIのsubprocessラッパー
    │   ├── claude_cli_repository.py          # `claude -p`(ヘッドレス実行)のsubprocessラッパー
    │   ├── footprints_repository.py          # footprintsヴォルトの読み書き(要約・「本を読む」タスク)
    │   ├── footprints_status_repository.py   # footprintsの読み取り専用ダッシュボード集計(status.py向け)
    │   └── prompt_repository.py              # プロンプト解決順序(本別/章別/デフォルト)
    ├── models/                 # DTO
    │   ├── chapter.py           # Chapter, parse_chapter_name(), is_excluded_chapter()
    │   ├── generation_result.py # ChapterStatus, ChapterOutcome, GenerationResult
    │   ├── organize_result.py   # OrganizeResult
    │   ├── task_document.py     # TaskDocument(「本を読む」タスクの純粋なテキスト操作), build_task_draft_text()
    │   └── exceptions.py        # QuotaExceeded
    ├── data/                   # ランタイムデータ・資材(すべてGit管理対象外、.gitignore参照)
    │   ├── prompts/             # デフォルトの要約・Audio Overview用プロンプト
    │   │   ├── summary_prompt.txt
    │   │   └── audio_overview_prompt.txt
    │   ├── kindle-screenshots/  # Kindleスクショ・章PDF・音声(詳細は下記)
    │   └── logs/<本名>/<YYYYMMDD_HHMMSS>.log  # make notebook 1回の実行につき1ファイル
    └── tests/
        ├── unit/                # 純粋関数(モック不要)のユニットテスト
        └── service/             # リポジトリをモックしたサービス層テスト
```

`common`/`cli`/`controllers`/`services`/`repositories`/`models`/`tests`はいずれも`src/`直下の独立したトップレベルパッケージ(`pipeline`のような束ねパッケージは作らない)。ホスト実行は`python3 -m cli.<name>_cli`、コンテナ内も同様(`Dockerfile`の`ENV PYTHONPATH=/workspace/src`で解決)。レイヤーの役割分担・テスト方針は[development-guidelines.md](./development-guidelines.md)を参照。

### `src/data/kindle-screenshots/` の内部構成

```
src/data/kindle-screenshots/
├── 00_screenshot/<本名>/     # ステージ1: 撮影済み・章振り分け中
│   ├── <本名>_Page<N>.jpg    # kindle2jpeg.scpt の出力(原本)
│   ├── 00_pending/<章名>/    # 人間が原本を見ながら手動で仕分けた画像を置く場所(ch00/ch01/ch99はひな形として自動作成)
│   └── 01_approved/<章名>/   # 人間が確認後、手動でここに移動(全章PDF化成功後、原本と合わせて削除される)
├── 01_pdf/<本名>/            # ステージ2: 章PDF化完了・NotebookLM投入待ち(make notebookで1冊ずつ処理)
│   ├── <本名>_<章名>.pdf     # build_pdfs_cliが生成した最終的な章PDF
│   ├── audio/<本名>_<章名>_audio.m4a  # notebook_ingest_cliが生成したAudio Overview
│   ├── .notebook_id          # (キャッシュ)本単位で使い回すNotebookLMノートブックID
│   ├── .author               # (キャッシュ)ch00から特定した著者名
│   ├── .sources/<章名>.id    # (キャッシュ)章ごとのNotebookLMソースID
│   ├── summary_prompt.txt    # (任意)本別の要約プロンプト上書き
│   └── audio_prompt.txt      # (任意)本別のAudio Overviewプロンプト上書き
└── 02_done/<本名>/           # ステージ3: 全章のNotebookLM投入完了(pdf/・audio/に整理される)
    ├── pdf/<本名>_<章名>.pdf
    └── audio/
        └── <本名>_<章名>_audio.m4a   # Audio Overview。Obsidianとは紐付けない
```

本の作業状態は、本のフォルダごと`00_screenshot` → `01_pdf` → `02_done`と移動することで表現する(各ステージ内は本ごとのサブフォルダを保持し、複数の本のファイルがフラットに混在することはない)。

パイプライン全体のフロー図・各フェーズの仕様は[.steering/20261220-pipeline-design/design.md](../.steering/20261220-pipeline-design/design.md)、クリーンアーキテクチャ移行の経緯・設計判断は[.steering/20261231-pipeline-layered-refactor/design.md](../.steering/20261231-pipeline-layered-refactor/design.md)を参照。

## ファイル配置ルール

- 永続的ドキュメントは`docs/`直下にフラットに配置する(サブフォルダは作らない)。
- 作業単位のドキュメントは`.steering/[YYYYMMDD]-[作業タイトル]/`配下に配置する。
- プロンプトファイル(要約・Audio Overview用)はコードから分離し、`src/data/prompts/`(デフォルト)または`src/data/kindle-screenshots/01_pdf/<本名>/`配下(本別・章別の上書き)に置く。解決順序(`repositories/prompt_repository.py`)は[.steering/20261220-pipeline-design/design.md](../.steering/20261220-pipeline-design/design.md)参照。
- Kindleのスクリーンショット本体・生成PDF・音声ファイル・ログなどの実体データは`src/data/`配下に置き、Git管理対象外とする(`.gitignore`で除外)。
- 設定値は`src/.env`(Git管理対象外)に置く。コミット対象のテンプレートは`src/.env.example`。
