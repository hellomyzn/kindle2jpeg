# 運用ワークフロー

初めてこのプロジェクトを操作する人向けに、Kindleのスクリーンショットから要約・Audio Overview生成までの一連の流れを「いつ・誰が・何をするか」が分かる形でまとめる。

技術的な構成図・技術選定は[architecture.md](./dev/architecture.md)、詳細な設計・経緯は[.steering/20261220-pipeline-design/design.md](../.steering/20261220-pipeline-design/design.md)を参照。

人間が行う操作(🧑・黄色)と自動処理(🤖・緑色)を色分けしている。未実装の部分は赤色の破線で示す。

## フェーズ1: スクショ → 章PDF化(実装済み)

章ごとの画像振り分けは、かつてClaude Codeに自動検出させていたが、境界判定の精度が低く品質に問題があったため廃止し、**常に人間が目視で手動仕分けする方式**に統一した(経緯: [design.md](../.steering/20261220-pipeline-design/design.md)・[blockers.md](../.steering/20261220-pipeline-design/blockers.md))。

```mermaid
flowchart TD
    classDef human fill:#fff3cd,stroke:#856404,color:#000
    classDef auto fill:#d4edda,stroke:#155724,color:#000

    A["🧑 make screenshot b=本名 p=ページ数"]:::human --> B["🤖 Kindleアプリをキャプチャし\n00_screenshot/本名/ に保存"]:::auto
    B --> C["🧑 make template book=本名"]:::human
    C --> D["🤖 cli.template_cliが\n00_pending/にch00〜ch10・ch99のひな形を作成"]:::auto
    D --> F["🧑 本の原本を見ながら\n00_pending/chNN/へ手動で仕分け\n30枚超はchNN-0,chNN-1..."]:::human
    F --> G["🧑 問題ない章フォルダを\n01_approved/へ手動で移動"]:::human
    G --> H["🧑 make pdf book=本名"]:::human
    H --> I["🤖 01_approved/をPDF化し\nページ数を自動検証"]:::auto
    I --> J{"全章OK かつ\n00_pendingが空?"}
    J -->|"いいえ"| F
    J -->|"はい"| K["🤖 原本画像・00_pending・01_approved削除\n01_pdf/本名/ にPDF一式が完成"]:::auto
```

- `make template`/`make pdf`はどちらも`book=`を省略すると`00_screenshot/`配下の本を全件バルク処理する。
- `make template`は既に`00_pending/`がある本に対しては何もしない(安全に再実行できる)。
- `make pdf`は`00_pending/`が無い(=`make template`未実行)本に対してはエラーで案内する。

## フェーズ2: 章PDF → NotebookLM要約・Audio Overview(実装済み)

NotebookLMアカウントにはトークン/クォータ制限があり、バルク処理では最後まで完走できないため、**1回の実行で1冊だけ**処理する。本の選定はコマンド実行時に対話的に行う。

```mermaid
flowchart TD
    classDef human fill:#fff3cd,stroke:#856404,color:#000
    classDef auto fill:#d4edda,stroke:#155724,color:#000

    O["01_pdf/ に本が複数ある状態"] --> P["🧑 make notebook"]:::human
    P --> P2["🧑 cli.select_book_cliの一覧から処理する本を1冊選ぶ"]:::human
    P2 --> Q["🤖 章ごとに要約・Audioが既にあるか確認し\n無いものだけノートブック作成・ソース追加\nch00・ch99は対象外"]:::auto
    Q --> R["🤖 カスタムプロンプトで章ごとの要約を生成"]:::auto
    Q --> S["🤖 カスタム指示でAudio Overviewを生成"]:::auto
    R --> T["🤖 footprints 020.reference/booksへ要約を保存し\norganize-bookワークフローで整理"]:::auto
    S --> U["🤖 01_pdf/本名/audio/ に保存\nObsidianとは紐付けない"]:::auto
    T --> V{"🤖 「本を読む」タスクは既にある?"}:::auto
    U --> V
    V -->|"いいえ"| V2["🤖 inbox/tasksに作成し\norganize-taskワークフローで整理"]:::auto
    V -->|"はい"| W
    V2 --> W{"全章完了?"}
    W -->|"はい"| X["処理済みの本を02_done/へ移動"]:::auto
    W -->|"いいえ(クォータ制限等で中断)"| Y["🧑 再度 make notebook book=本名 を実行して再開"]:::human
```

- クォータ/レート制限を検知した場合は処理を打ち切り(終了コード2)、エラー扱いにせず案内メッセージを出す。完了済みの章(要約・Audioそれぞれ個別に判定)は再実行時にスキップされる。
- 詳細な実装・実機検証での発見(CLIオプションの不具合、会話継続案内文の混入対策等)は[.steering/20261230-notebooklm-ingest-pipeline/](../.steering/20261230-notebooklm-ingest-pipeline/blockers.md)を参照。
