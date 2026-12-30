# リポジトリ構造定義書

## 現状の構成(2026-12-20時点)

```
kindle2jpeg/
├── CLAUDE.md                  # プロジェクトメモリ(本ルール)
├── README.md                  # kindle2jpeg.scptの使い方・ライセンス
├── Makefile                   # 各コマンドの実行用(screenshot, pdf, notebooklm, notebook等)
├── kindle2jpeg.scpt           # Kindleスクショ自動取得(AppleScript)
├── Dockerfile                 # notebooklm-py実行用コンテナ
├── .gitignore
├── docs/                      # 永続的ドキュメント
│   ├── product-requirements.md
│   ├── architecture.md
│   ├── workflow.md
│   ├── repository-structure.md
│   ├── development-guidelines.md
│   └── glossary.md
├── .steering/                 # 作業単位のドキュメント
│   ├── 20261220-notebooklm-feasibility-check/
│   │   ├── requirements.md
│   │   ├── design.md
│   │   ├── tasklist.md
│   │   └── decisions.md
│   └── 20261220-pipeline-design/
│       ├── requirements.md
│       ├── design.md          # パイプライン全体フローの詳細設計(README.mdから参照)
│       ├── tasklist.md
│       ├── blockers.md        # 問題・障害の記録(章分け自動検出の廃止など)
│       └── decisions.md       # 重要な決定事項の記録
├── pipeline/                   # パイプライン実行スクリプト
│   ├── chapters_template.py    # フェーズ1-1: 章分けの手動仕分け用テンプレート(ch00/ch01/ch99ひな形)を作成(実装済み)
│   ├── build_chapter_pdfs.py   # フェーズ1-2: 承認済み画像からPDF化・検証・削除(実装済み)
│   ├── status.py               # make status: 本の処理状況を表示(実装済み)
│   ├── notebooklm_runner.py    # フェーズ2(コンテナ内): notebooklm-pyを呼び出し要約・Audio生成(実装済み、`make notebook`から起動)
│   ├── footprints_organize.py  # フェーズ2(ホスト側): footprints整理・TODO作成・02_done移動(実装済み)
│   ├── select_book.py          # make notebookでbook=省略時に1冊選ばせる対話スクリプト(実装済み)
│   └── prompts/                 # デフォルトの要約・Audio Overview用プロンプト(実装済み)
│       ├── summary_prompt.txt
│       └── audio_overview_prompt.txt
└── src/
    └── kindle-screenshots/      # Kindleスクショ・章PDF・音声(Git管理対象外、.gitignoreで除外)
        ├── 00_screenshot/<本名>/     # ステージ1: 撮影済み・章振り分け中
        │   ├── <本名>_Page<N>.jpg    # kindle2jpeg.scpt の出力(原本)
        │   ├── 00_pending/<章名>/    # 人間が原本を見ながら手動で仕分けた画像を置く場所(ch00/ch01/ch99はひな形として自動作成)
        │   └── 01_approved/<章名>/   # 人間が確認後、手動でここに移動(全章PDF化成功後、原本と合わせて削除される)
        ├── 01_pdf/<本名>/            # ステージ2: 章PDF化完了・NotebookLM投入待ち(make notebookで1冊ずつ処理)
        │   ├── <本名>_<章名>.pdf     # build_chapter_pdfs.pyが生成した最終的な章PDF
        │   ├── audio/<本名>_<章名>_audio.m4a  # notebooklm_runner.pyが生成したAudio Overview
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

パイプライン全体のフロー図・各フェーズの詳細は[.steering/20261220-pipeline-design/design.md](../.steering/20261220-pipeline-design/design.md)を参照。

## ファイル配置ルール

- 永続的ドキュメントは`docs/`直下にフラットに配置する(サブフォルダは作らない)。
- 作業単位のドキュメントは`.steering/[YYYYMMDD]-[作業タイトル]/`配下に配置する。
- プロンプトファイル(要約・Audio Overview用)はコードから分離し、`pipeline/prompts/`(デフォルト)または`src/kindle-screenshots/01_pdf/<本名>/`配下(本別・章別の上書き)に置く。解決順序は[.steering/20261220-pipeline-design/design.md](../.steering/20261220-pipeline-design/design.md)参照。
- Kindleのスクリーンショット本体・生成PDF・音声ファイルなどの実体データは`src/kindle-screenshots/`配下に置き、Git管理対象外とする(`.gitignore`で除外)。
