# リポジトリ構造定義書

## 現状の構成(2027-01-01時点)

```
kindle2jpeg/
├── CLAUDE.md                  # プロジェクトメモリ(本ルール、リポジトリ共有)
├── CLAUDE.local.md            # 個人の作業スタイル設定(Git管理対象外。docs/dev/development-guidelines.md「AIエージェント運用」参照)
├── CLAUDE.local.md.example    # 上記のテンプレート(コミット対象。.env/.env.exampleと同じ構成)
├── .claude/
│   ├── settings.json          # Claude Codeのhooks設定(品質ゲート。docs/dev/development-guidelines.md「品質ゲート」参照)
│   ├── hooks/
│   │   ├── post-edit-format.sh    # PostToolUse: 編集・作成された.pyをruff formatで自動整形
│   │   └── pre-commit-gate.sh     # PreToolUse: git commit実行前に.githooks/pre-commitと同じゲートを通す
│   └── skills/                # プロジェクト固有のSkills(カスタムスラッシュコマンド)
│       ├── write-tests/SKILL.md       # 本プロジェクトのテスト方針に沿ったテスト生成Skill
│       ├── pr-review/SKILL.md         # PRレビュー(独立エージェント実行前提、10項目チェックリスト)
│       ├── tech-debt-review/SKILL.md  # 設計レビュー・リファクタリング候補・テスト戦略・技術的負債の棚卸し
│       ├── dependency-audit/SKILL.md  # 依存ライブラリのバージョン・CVE点検
│       ├── docs-consistency-check/SKILL.md  # docs/全体の内部整合性チェック(Issue #13)
│       └── design-impl-check/SKILL.md       # docs/design・sequenceと実装の整合性チェック(Issue #13)
├── .githooks/
│   └── pre-commit             # Gitネイティブのpre-commitフック(誰がコミットしても効く層。core.hooksPathの設定は手動)
├── README.md                  # kindle2jpeg.scptの使い方・ライセンス
├── Makefile                   # 各コマンドの実行用(screenshot, template, pdf, status, notebook, notebooklm, test, lint, format等)
├── .env                       # 設定値の実体(Git管理対象外)。Pythonパイプラインとkindle2jpeg.scptが共用する単一ファイル
├── .env.example               # 上記のデフォルト値付きテンプレート(コミット対象)
├── docker-compose.yml         # notebooklm-py実行用コンテナのビルド・起動定義(infra/Dockerfileを参照)
├── pyproject.toml             # pytest設定([tool.pytest.ini_options])・カバレッジ設定([tool.coverage.*]、fail_under=80)・lint/format設定([tool.ruff])
├── .gitignore
├── docs/                      # 永続的ドキュメント
│   ├── product-requirements.md    # プロダクト要求(何を作るか)
│   ├── workflow.md                # 利用者目線の運用ワークフロー
│   ├── glossary.md                # 用語集
│   ├── design/                    # CLIごとのAPI仕様書(Issue #13。2027-01-01にdocs/dev/配下からdocs/直下へ移動)
│   │   ├── README.md               # 全CLI(エンドポイント)一覧
│   │   ├── template.md
│   │   ├── build_pdfs.md
│   │   ├── status.md
│   │   ├── select_book.md
│   │   ├── notebook_ingest.md
│   │   └── footprints_organize.md
│   ├── sequence/                  # CLIごとのMermaidシーケンス図(Issue #13。2027-01-01にdocs/dev/配下からdocs/直下へ移動)
│   │   ├── template.md
│   │   ├── build_pdfs.md
│   │   ├── status.md
│   │   ├── select_book.md
│   │   ├── notebook_ingest.md     # 単体フロー + make notebook全体の合成フロー
│   │   └── footprints_organize.md # --ensure-task有無で2パターン
│   └── dev/                       # 開発者向け技術ドキュメント(どう作るか、2026-12-31にdocs/直下から分離)
│       ├── architecture.md
│       ├── repository-structure.md
│       └── development-guidelines.md
├── .steering/                 # 作業単位のドキュメント(過去の作業ディレクトリを参照用に保持)
│   └── [YYYYMMDD]-[作業タイトル]/
│       ├── requirements.md
│       ├── design.md
│       ├── tasklist.md
│       ├── blockers.md        # (オプション)問題・障害の記録
│       └── decisions.md       # (オプション)重要な決定事項の記録
├── infra/                     # インフラ定義(コンテナ実行環境)
│   └── Dockerfile             # notebooklm-py実行用コンテナのイメージ定義(ENV PYTHONPATH=/workspace/src/python)
└── src/
    ├── scpt/                  # AppleScript(Kindleスクリーンショット自動取得)
    │   └── kindle2jpeg.scpt   # リポジトリ直下の.envを読み込んで設定値を上書きできる
    └── python/                 # パイプライン実行コード(クリーンアーキテクチャ構成)
        ├── common/                 # 設定読み込み・ロギングなど横断的な共通モジュール
        │   ├── config.py           # リポジトリ直下の.envを読み込み、REPO_ROOT/DATA_ROOT等の定数を公開
        │   └── logging_setup.py    # setup_logging(name, log_file)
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
        │   ├── audio_job.py         # AudioJob(Audioワーカースレッドへキュー経由で渡すジョブ)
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

`common`/`cli`/`controllers`/`services`/`repositories`/`models`/`tests`はいずれも`src/python/`直下の独立したトップレベルパッケージ(`pipeline`のような束ねパッケージは作らない)。ホスト実行は`python3 -m cli.<name>_cli`、コンテナ内も同様(`infra/Dockerfile`の`ENV PYTHONPATH=/workspace/src/python`で解決)。レイヤーの役割分担・テスト方針は[development-guidelines.md](./development-guidelines.md)を参照。

`src/scpt/`(AppleScript)と`src/python/`(パイプライン)は実行環境・言語が異なる独立したツールであり、唯一の共有点はリポジトリ直下の`.env`(設定値)のみ。`src/python/`配下に`src/scpt/`を取り込んだり、逆方向にimportし合うことはない。

### `src/python/data/kindle-screenshots/` の内部構成

```
src/python/data/kindle-screenshots/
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

パイプライン全体のフロー図・各フェーズの仕様は[.steering/20261220-pipeline-design/design.md](../../.steering/20261220-pipeline-design/design.md)、クリーンアーキテクチャ移行の経緯・設計判断は[.steering/20261231-pipeline-layered-refactor/design.md](../../.steering/20261231-pipeline-layered-refactor/design.md)を参照。

## ファイル配置ルール

- プロダクト・利用者向けドキュメント(`product-requirements.md`・`workflow.md`・`glossary.md`)とCLIごとの設計書・シーケンス図(`design/`・`sequence/`)は`docs/`直下に配置する。開発者向けの技術ドキュメント(`architecture.md`・`repository-structure.md`・`development-guidelines.md`)は`docs/dev/`配下にまとめる(2026-12-31、「何を作るか」と「どう作るか」を分離するため。2027-01-01に`design/`・`sequence/`を`docs/dev/`配下から`docs/`直下へ移動)。むやみにサブフォルダを増やさず、この2分類を維持する。
- 作業単位のドキュメントは`.steering/[YYYYMMDD]-[作業タイトル]/`配下に配置する。
- プロンプトファイル(要約・Audio Overview用)はコードから分離し、`src/python/data/prompts/`(デフォルト)または`src/python/data/kindle-screenshots/01_pdf/<本名>/`配下(本別・章別の上書き)に置く。解決順序(`repositories/prompt_repository.py`)は[.steering/20261220-pipeline-design/design.md](../../.steering/20261220-pipeline-design/design.md)参照。
- Kindleのスクリーンショット本体・生成PDF・音声ファイル・ログなどの実体データは`src/python/data/`配下に置き、Git管理対象外とする(`.gitignore`で除外)。
- 設定値はリポジトリ直下の`.env`(Git管理対象外)に置く。コミット対象のテンプレートは`.env.example`。Pythonパイプライン・AppleScriptで別々の`.env`は持たない(単一ファイルを共用する)。
- コンテナ実行環境の定義(`Dockerfile`等)は`infra/`配下に置く。`docker-compose.yml`はリポジトリ直下に置く(Docker Composeの慣例に合わせる)。
