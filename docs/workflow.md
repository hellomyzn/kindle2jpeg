# 運用ワークフロー

初めてこのプロジェクトを操作する人向けに、Kindleのスクリーンショットから要約・Audio Overview生成までの一連の流れを「いつ・誰が・何をするか」が分かる形でまとめる。

技術的な構成図・技術選定は[architecture.md](./architecture.md)、詳細な設計・経緯は[.steering/20261220-pipeline-design/design.md](../.steering/20261220-pipeline-design/design.md)を参照。

人間が行う操作(🧑・黄色)と自動処理(🤖・緑色)を色分けしている。未実装の部分は赤色の破線で示す。

## フェーズ1: スクショ → 章PDF化(実装済み)

```mermaid
flowchart TD
    classDef human fill:#fff3cd,stroke:#856404,color:#000
    classDef auto fill:#d4edda,stroke:#155724,color:#000

    A["🧑 make screenshot b=本名 p=ページ数"]:::human --> B["🤖 Kindleアプリをキャプチャし\n00_screenshot/本名/ に保存"]:::auto
    B --> C["🧑 make pdf book=本名"]:::human
    C --> D{"chapters.json が\nすでにある?"}
    D -->|"いいえ"| E["🤖 Claude Codeが目次・章扉を読み\n章境界を自動検出(予算上限あり)"]:::auto
    D -->|"はい"| H
    E --> F{"予算内に\n検出できた?"}
    F -->|"はい"| G["🤖 長い章(30P超)を均等分割し\n章ごとに00_pending/へ自動振り分け"]:::auto
    F -->|"いいえ"| F2["🤖 00_pending/にch00・ch01・ch99の\nひな形だけ作成(自動振り分けは行わない)"]:::auto
    G --> H
    F2 --> H["🧑 00_pending/の中身を確認"]:::human
    H --> I{"内容は正しい?"}
    I -->|"いいえ(F2経由)"| J["🧑 本の原本を見ながら\n00_pending/chNN/へ手動で仕分け\n30枚超はchNN-0,chNN-1..."]:::human
    I -->|"はい"| K["🧑 問題ない章フォルダを\n01_approved/へ手動で移動"]:::human
    J --> K
    K --> L["🧑 make pdf book=本名 (再実行)"]:::human
    L --> M["🤖 01_approved/をPDF化し\nページ数を自動検証"]:::auto
    M --> N{"全章OK かつ\n00_pendingが空?"}
    N -->|"いいえ"| H
    N -->|"はい"| O["🤖 原本画像・00_pending・01_approved削除\n01_pdf/本名/ にPDF一式が完成"]:::auto
```

- **予算超過時のフォールバック**(F→F2の分岐)の詳細は[design.md](../.steering/20261220-pipeline-design/design.md)・[blockers.md](../.steering/20261220-pipeline-design/blockers.md)を参照。
- `make pdf`は`book=`を省略すると`00_screenshot/`配下の本を全件バルク処理する。
- `make pdf`は同じコマンドを繰り返し実行する運用を前提にしている(1回目で振り分け、人間のレビューを挟み、2回目でPDF化)。

## フェーズ2: 章PDF → NotebookLM要約・Audio Overview(未実装)

```mermaid
flowchart TD
    classDef todo fill:#f8d7da,stroke:#721c24,color:#000,stroke-dasharray: 4 3

    O["01_pdf/本名/ にPDF一式がある状態"] --> P["🧑 make notebook-ingest(未実装)"]:::todo
    P --> Q["🤖 NotebookLMノートブック作成・ソース追加\nch00・ch99は対象外"]:::todo
    Q --> R["🤖 カスタムプロンプトで章ごとの要約を生成"]:::todo
    Q --> S["🤖 カスタム指示でAudio Overviewを生成"]:::todo
    R --> T["🤖 footprints 020.reference/booksへ要約を保存し\norganize-bookスキルで整理"]:::todo
    S --> U["🤖 02_done/本名/audio/ に保存\nObsidianとは紐付けない"]:::todo
    T --> V["🤖 「本を読む」タスクをinbox/tasksに作成し\norganize-taskスキルで整理"]:::todo
    U --> W["処理済みの本を02_done/へ移動"]:::todo
    V --> W
```

フェーズ2は起動方法(`make notebook-ingest`)とNotebookLM連携コマンド群の実現可能性のみ検証済みで、`pipeline/notebooklm_runner.py`本体・footprints連携スクリプトは未実装。プロンプト内容(要約用・Audio Overview用)の確定を待っている状態。
