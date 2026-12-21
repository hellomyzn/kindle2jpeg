# 設計: フェーズ分割とフォルダ構成

## 全体フロー

PDFを作ってからレビューするのではなく、**画像を章フォルダに振り分けた状態でレビューする**(画像のほうがFinderで一覧しやすく、誤りがあってもPDFを作り直さず画像を1枚移動するだけで直せるため)。

章の振り分けはかつてClaude Codeに自動検出させていたが、境界判定の精度が低く品質に問題があったため廃止し、**常に人間が目視で手動仕分けする方式**に切り替えた(経緯: [blockers.md](./blockers.md)・[decisions.md](./decisions.md))。

さらに、本ごとの作業状態を**グローバルな3つのステージフォルダ**(`00_screenshot` / `01_pdf` / `02_done`)で管理する。本の作業が1つのステージを終えるごとに、本のフォルダごと次のステージへ移動する。

```mermaid
graph TD
    A[make screenshot でスクショ撮影] --> B["00_screenshot/本名/ に本名_Page N .jpg が溜まる"]
    B --> C["make pdf (1回目): chapters_template.py"]
    C --> D["00_screenshot/本名/00_pending/ に ch00・ch01・ch99 のひな形フォルダを作成\n01_approved/ も作成"]
    D --> E["人間が本名_Page N .jpg の原本を見ながら\n00_pending/章名/ へ手動で仕分け(30枚超はchNN-0,chNN-1...)"]
    E --> F{人間が仕分け結果を確認}
    F -->|OK| G["00_screenshot/本名/01_approved/章名/ へ人間が手動で移動"]
    F -->|NG| E
    G --> H["make pdf (2回目以降): build_chapter_pdfs.py"]
    H --> I{全章検証OK かつ 00_pending が空か}
    I -->|Yes| J["元画像・00_pending/・01_approved/ を削除し、01_pdf/本名/ にPDFを生成。chapters.jsonも01_pdf/本名/へ移動"]
    I -->|No| K[何も削除しない。エラー/未承認箇所を報告]
    J --> L[本のフォルダ丸ごと 01_pdf/ に揃っている状態。人間が任意のタイミングでNotebookLM投入をトリガー]
    L --> M["make notebook-ingest: 01_pdf/配下の本をバルク処理(ch00・ch99は要約/Audio Overview対象外)"]
    M --> N[ノートブック作成/ソース追加]
    N --> O[カスタムプロンプトで要約生成]
    N --> P[カスタム指示でAudio Overview生成]
    O --> Q["footprints の 020.reference/books/ へドロップ → organize-bookスキルで整理"]
    P --> R["本名/audio/ へ保存(Obsidianとは紐付けない)"]
    Q --> S["footprints inbox/tasks へ「本を読む」タスクを作成(organize-taskスキルで整理)"]
    R --> T[処理済みの本を 02_done/ へ移動]
    S --> T
```

## フォルダ構成(最終形)

```
src/kindle-screenshots/
├── 00_screenshot/<本名>/
│   ├── <本名>_Page<N>.jpg     # kindle2jpeg.scpt の出力(原本)
│   ├── chapters.json          # chapters_template.py が作成する記録ファイル(status="manual")
│   ├── 00_pending/<章名>/     # 人間が原本を見ながら手動で仕分けた画像を置く場所(ch00/ch01/ch99はひな形として自動作成)
│   └── 01_approved/<章名>/    # 人間が確認後、手動でここに移動
│       (↑ 全章PDF化成功後、原本jpg・00_pending/・01_approved/ は削除される)
├── 01_pdf/<本名>/
│   ├── chapters.json          # build_chapter_pdfs.py が移動した記録
│   └── <本名>_<章名>.pdf      # 最終的な章PDF。NotebookLM投入のバルク処理対象
└── 02_done/<本名>/
    ├── <本名>_<章名>.pdf      # NotebookLM投入が完了した章PDF
    └── audio/
        └── <本名>_<章名>_audio.m4a  # Audio Overview。Obsidianとは紐付けない
```

本ごとにサブフォルダを保持する(複数の本のPDFがフラットに混在することはない)。

## 章の命名規則

- `ch00`: 表紙・はじめに・目次などの前付け
- `ch01`〜`chNN`: 本編の章(目次の章番号に対応)
- `ch99`: 索引・奥付などの後付け
- **`ch00`・`ch99`はPDF化までは行うが、NotebookLMへの要約・Audio Overview生成の対象には含めない**(内容が本編ではないため)

## フェーズ1: 章ごとの画像振り分け・PDF化(実装済み)

### 1. 章の振り分けは人間が手動で行う(Claude Codeによる自動検出は廃止)

当初は目次ページ・章扉ページのスクショをClaude Codeに読ませ、`make chapters book="<本名>"`で章境界(`chapters.json`)を自動検出させていた。しかし境界判定の精度が低く、品質に問題があったため廃止した(経緯: [blockers.md](./blockers.md)・[decisions.md](./decisions.md))。また自動検出には目次形式が複雑な本でトークン・時間を大量消費する問題もあった。

現在は**常に人間が目視で章ごとに画像を仕分ける**方式に統一している。

#### `pipeline/chapters_template.py`

`make pdf`実行時、`chapters.json`が無ければ自動で以下を行う(Claude Codeは一切呼び出さない)。

- `00_screenshot/<本名>/00_pending/`・`01_approved/`を作成
- `00_pending/`配下に`ch00`・`ch01`・`ch99`のひな形フォルダを作成(目次・索引奥付は大抵どの本にもあるため)
- `chapters.json`に`{"status": "manual", "chapters": []}`を記録(同じ本に対して`make pdf`を再実行してもテンプレートを作り直さないようにするため)
- 人間向けに、章ごとのフォルダ仕分け手順を案内するメッセージを出力する

#### 人間が行う仕分け作業

`00_screenshot/<本名>/<本名>_Page<N>.jpg`(原本)を見ながら、`00_pending/`配下に章ごとのフォルダ(`ch02`, `ch03`, ... を必要に応じて作成)を作り、該当する画像を**コピーまたは移動**で仕分ける。

- 1つの章が30枚を超える場合は `chNN-0`, `chNN-1`, ... のように人間自身が分割する(目安: NotebookLMの要約・Audio Overviewが薄まらないよう、1章あたり30ページ程度を上限にする)。
- 仕分けが終わったら、章フォルダを`01_approved/<章名>/`へ移動して確定する。

### 2. `make pdf book="<本名>"`

1回のコマンドで以下を行う。何度でも安全に再実行できる(冪等)。

- `chapters.json`が無ければ`chapters_template.py`でテンプレートを作成(Claude Codeは呼び出さない)。
- **build_chapter_pdfs.py**: `01_approved/<章名>/`ごとにPDFを作成し、画像枚数とPDFページ数が一致するか検証する。**全ての章の検証に成功し、かつ`00_pending/`に未承認の章が残っていない場合のみ**、元画像・`00_pending/`・`01_approved/`を削除し、`01_pdf/<本名>/`にPDFと`chapters.json`を生成・移動する。それ以外の場合(`01_approved/`がまだ空、または一部しか仕分けが終わっていない)は何も削除・移動しない。

```mermaid
flowchart TD
    Start["make pdf book=本名"] --> HasJson{"chapters.json が存在する?"}
    HasJson -->|"いいえ"| Template["chapters_template.py\n00_pending・01_approved 作成\n00_pending配下にch00,ch01,ch99のひな形作成\nchapters.jsonにstatus=manualを記録\n人間向けの仕分け手順を出力"]
    HasJson -->|"はい"| ManualSort
    Template --> ManualSort["人間が00_screenshot/本名/の原本画像を見ながら\n00_pending/chNN/へ手動で仕分け\n30枚超ならchNN-0,chNN-1...に分割"]
    ManualSort --> Review["人間が00_pending/の内容を確認し\n01_approved/chNN/へ手動で移動"]
    Review --> Build["build_chapter_pdfs.py\n01_approved配下をPDF化・ページ数検証"]
    Build --> AllOk{"全章OK かつ\n00_pendingに未承認が残っていない?"}
    AllOk -->|"はい"| Cleanup["原本画像・00_pending・01_approved を削除し\n01_pdf/本名/にPDF+chapters.jsonを生成"]
    AllOk -->|"いいえ"| KeepAsIs["何も削除せず終了\n再度make pdfで再開可能"]
```

### 3. 人間によるレビュー・承認(2回のmake pdfの間に行う)

`00_screenshot/<本名>/00_pending/<章名>/` の画像をFinderなどで確認し、問題なければ `01_approved/<章名>/` へ**人間が手動で**移動する。この移動はAIが代行しない(誤った章分割のまま次の工程に進むことを防ぐための、人間専用の確認ポイント)。

## スクショ撮影(既存、変更なし)

```bash
make screenshot b="図解入門TCPIP" p=478
```

保存先は`00_screenshot/<本名>/`直下(`saveToLocation`を変更済み)。

## カスタムプロンプトの解決順序

要約用・Audio Overview用のプロンプトは、それぞれ以下の優先順位で解決する(上にあるものが優先)。

1. **章別**: `01_pdf/<本名>/<本名>_<章名>_summary_prompt.txt` / `..._audio_prompt.txt`
2. **本別**: `01_pdf/<本名>/summary_prompt.txt` / `audio_prompt.txt`
3. **デフォルト**: `pipeline/prompts/summary_prompt.txt` / `audio_overview_prompt.txt`

(具体的なプロンプト内容はユーザーが後日提供する。Clipyに登録されたスニペットはプログラムから安全に自動取得する方法がないため、提供時にチャットへ直接貼り付けてもらう。)

## フェーズ2: NotebookLM投入(起動方法のみ決定済み、未実装)

### 起動方法

```bash
make notebook-ingest
```

`01_pdf/`配下にある**全ての本**を対象にバルク処理する(`book=`引数は不要。`01_pdf/`にあるものを一括処理するのが「バルク処理したい」という要望に合う)。内部的にはコンテナ内で以下を実行する想定。

```bash
python3 pipeline/notebooklm_runner.py ingest
```

- 入力: `01_pdf/<本名>/<本名>_<章名>.pdf` を全件スキャンし処理する。ただし`ch00`・`ch99`は要約・Audio Overview生成の対象外とする(PDF自体は既に作成済みだが、NotebookLMには投入しない)。
- 処理: 各章PDFについて、ノートブック作成・ソース追加・カスタムプロンプトでの要約生成・カスタム指示でのAudio Overview生成(いずれも[.steering/20261220-notebooklm-feasibility-check](../20261220-notebooklm-feasibility-check/requirements.md)で検証済みの`notebooklm-py`コマンド群を使用)。
- 出力の保存先:
  - Audio Overview: 処理完了後に本を`02_done/<本名>/`へ移動する際、`02_done/<本名>/audio/<本名>_<章名>_audio.m4a`に保存。Obsidian側とは紐付けない。
  - 要約: `~/projects/footprints/obsidian/020.reference/books/` 直下に、`ref-book.md`(title/author/created_at/tagsのfrontmatter骨格)+ NotebookLMが生成した本文、という形でファイルをドロップする(ファイル名は仮でよい)。その後footprintsの`.agents/skills/organize-book`スキルを呼び、タグ生成・リネーム・`YYYY/MM/`への移動を行わせる。
  - **「本を読む」タスクの作成**: 本1冊分(全章)の要約・Audio Overview生成が完了したら、footprintsの`obsidian/070.inbox/075.tasks/`に`inbox-book.md`テンプレートを使ってタスクを作成する。実例: [Untitled6.md](file:///Users/myzn/projects/footprints/obsidian/070.inbox/075.tasks/Untitled6.md)(「ソロプレナーのM&A成功戦略」の例)。
    - Acceptance Criteriaの「PDF化」「Audio化」「要約する」はチェック済みにする。
    - 「聞く」「要約を読む」はチェックなしで、章ごとのネストしたチェックリストにする。「要約を読む」の各項目は、organize-bookが生成した実際のノートへのMarkdownリンクにする。
    - その後footprintsの`.agents/skills/organize-task`スキルでリネーム・整理させる。
- 全本処理完了後: 処理した本のフォルダ(PDF一式)を `02_done/<本名>/` へ移動する。

## 現在の状態確認: `make status`(実装済み)

`pipeline/status.py`が`00_screenshot` / `01_pdf` / `02_done`それぞれの本の件数・chapters.jsonの有無・章数・`00_pending`/`01_approved`の件数・PDF数・audio数を表示する。Issue [#2](https://github.com/hellomyzn/kindle2jpeg/issues/2)として要望を先に記録した上で実装した。ホスト上でPython標準ライブラリのみで動作するため、コンテナ不要。

## 既知の技術的な落とし穴: macOSのNFC/NFD文字正規化

日本語などの合成可能な文字(濁点付きカナ等)を含むファイル名を扱う際、macOSのファイルシステムは**NFD(分解形)**でファイル名を保持するが、シェルやMakefile経由で渡した文字列・Pythonソースコード中の文字列リテラルは**NFC(合成形)**であることが多い。見た目は同じでも内部のバイト列が異なるため、`Path.glob(f"{name}...")`のように**本の名前を文字列パターンに埋め込んで比較すると一致しないことがある**。

対策として、`build_chapter_pdfs.py`では、本固有のフォルダ(`book_dir`)配下を検索する際に本の名前をパターンに含めず、`*_Page*.jpg`のような本名非依存のパターンを使うようにした(ディレクトリの特定自体はOSのパス解決に任せるため問題にならない)。新しい章別・本別プロンプトファイルなど、今後も本の名前を含むファイル名でマッチングする処理を書く際は同じ罠に注意すること。
