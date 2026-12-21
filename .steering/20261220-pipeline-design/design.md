# 設計: フェーズ分割とフォルダ構成

## 全体フロー

PDFを作ってからレビューするのではなく、**画像を章フォルダに振り分けた状態でレビューする**(画像のほうがFinderで一覧しやすく、誤りがあってもPDFを作り直さず画像を1枚移動するだけで直せるため)。

さらに、本ごとの作業状態を**グローバルな3つのステージフォルダ**(`00_screenshot` / `01_pdf` / `02_done`)で管理する。本の作業が1つのステージを終えるごとに、本のフォルダごと次のステージへ移動する。

```mermaid
graph TD
    A[make screenshot でスクショ撮影] --> B["00_screenshot/本名/ に本名_Page N .jpg が溜まる"]
    B --> C["make pdf (1回目): distribute_chapters.py"]
    C --> C2[整合性検証: 振り分け対象画像との枚数一致・欠落/重複なしを自動チェック]
    C2 --> D["00_screenshot/本名/00_pending/章名/ に画像がコピーされる"]
    D --> E{人間が画像を確認}
    E -->|OK| F["00_screenshot/本名/01_approved/章名/ へ人間が手動で移動"]
    E -->|NG| G[画像を正しい章フォルダへ手動移動、または chapters.json を修正して make pdf 再実行]
    F --> H["make pdf (2回目以降): build_chapter_pdfs.py"]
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
│   ├── chapters.json          # 章ごとのスクショ番号範囲の定義(人間が目次を確認して作成)
│   ├── 00_pending/<章名>/     # distribute_chapters.py が振り分けた画像。人間が確認するまでここ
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

### 1. `chapters.json` の作成(Claude Codeをヘッドレス起動して自動化)

目次ページ・章扉ページ(スクショ)を確認し、各章の開始・終了スクショ番号を特定する必要がある(ビジョンでの読み取りが要るためスクリプト化できない)。これを`make chapters book="<本名>"`で自動化した。

```bash
claude -p "src/kindle-screenshots/00_screenshot/<本名>/ にある目次・章扉ページのスクリーンショットを確認し、...chapters.json を作成してください。" \
  --allowedTools "Read,Write,Glob" \
  --verbose
```

- `--allowedTools`でRead/Write/Globのみ許可し、`--dangerously-skip-permissions`のような全権限バイパスは使わない。
- `--verbose`でClaudeの作業ログがターミナルにそのまま表示される。
- 「図解入門TCPIP」(印刷ページ番号あり)・「スモールビジネスの教科書」(Kindle Location番号のみ、目次がマインドマップ形式)の2冊で動作確認済み。章扉ページを目視確認し、境界の正確性も検証済み。

#### 長い章の分割(`pipeline/split_long_chapters.py`)

章が長すぎるとNotebookLMの要約・Audio Overviewが薄まる問題が判明した(参考: [NotebookLM Audio Overviewは20ページが理想、40ページ超で散漫になるという情報](https://ilmilog.com/notebooklm-audio-overview-guide)。日本語の情報密度を考慮し、デフォルトの上限を**30ページ**に設定)。`make chapters`の最後に自動実行される。

- アルゴリズム: 章のページ数が上限を超えたら `ceil(ページ数 / 上限)` で分割数を決め、ページ数をその分割数で**できるだけ均等**(差が最大1ページ)に分割する。例: 72ページ・上限30 → 3分割 → 24, 24, 24。44ページ・上限30 → 2分割 → 22, 22。
- 命名規則: `<元の章名>-0`, `<元の章名>-1`, ...(**0始まり**)。例: `ch02` → `ch02-0`, `ch02-1`, `ch02-2`。
- 上限は`make pdf max_pages=<N>`または`make chapters max_pages=<N>`で変更可能(デフォルト30)。
- 章の実際の区切り特定(Claudeの仕事)と、長い章の機械的な分割(Pythonの仕事)を分離した。分割の算数をClaudeに任せると間違えるリスクがあるため。

### 2. `make pdf book="<本名>"`

1回のコマンドで以下を順に実行する(`pipeline/distribute_chapters.py` → `pipeline/build_chapter_pdfs.py`)。何度でも安全に再実行できる(冪等)。

- **distribute_chapters.py**: `00_screenshot/<本名>/<本名>_Page<N>.jpg` を読み、`chapters.json`の範囲で**コピーのみ**(削除・移動なし)で `00_pending/<章名>/` に振り分ける。既に`01_approved/<章名>/`に画像がある章は再振り分けをスキップする。振り分け後、対象画像との合計枚数一致・欠落・重複なしを自動検証する。
- **build_chapter_pdfs.py**: `01_approved/<章名>/`ごとにPDFを作成し、画像枚数とPDFページ数が一致するか検証する。**全ての章の検証に成功し、かつ`00_pending/`に未承認の章が残っていない場合のみ**、元画像・`00_pending/`・`01_approved/`を削除し、`01_pdf/<本名>/`にPDFと`chapters.json`を生成・移動する。それ以外の場合は何も削除・移動しない。

#### 予算超過時のフォールバック(`--max-budget-usd` / `pipeline/chapters_manual_fallback.py`)

[blockers.md](./blockers.md)・[decisions.md](./decisions.md)に記録の通り、`make chapters`はClaude Codeに`--max-budget-usd $(budget)`(Makefile変数`budget?=1`)で支出上限を設けている。目次がマインドマップ形式などで複雑な本では、デフォルトの$1では章境界の特定が完了しないことがある(`budget=3`など個別に引き上げれば完走する場合もあるが、都度トークンを消費するため、恒常的に引き上げたくないケースもある)。

`chapters.json`が作成されないまま予算超過でClaudeが停止した場合、`pipeline/chapters_manual_fallback.py`が以下を行い、**同じ本に対して自動検出(Claude呼び出し)を再度走らせないようにする**:

- `00_pending/`・`01_approved/`を作成
- `00_pending/`配下に`ch00`・`ch01`・`ch99`のひな形フォルダを作成
- `chapters.json`に`{"status": "out_of_budget", "chapters": []}`を書き込む(予算超過で未完了だった旨の記録)
- 人間向けに、章ごとのフォルダ仕分け手順(30枚超はchNN-0/chNN-1に分割)を案内するメッセージを出力する

`make pdf`は`chapters.json`の`status`フィールドを見て、`"out_of_budget"`の場合は`distribute_chapters.py`(自動振り分け。章の範囲が分からないため実行できない)をスキップし、`build_chapter_pdfs.py`のみを実行する(人間が`01_approved/`に仕分け済みの画像があればPDF化、まだなら「承認済みの画像がまだありません」と表示して何もしない)。

```mermaid
flowchart TD
    Start["make pdf book=本名"] --> HasJson{"chapters.json が存在する?"}
    HasJson -->|"いいえ"| RunClaude["make chapters: Claude Codeで章境界を自動検出\n(--max-budget-usd budget, デフォルト$1)"]
    HasJson -->|"はい"| CheckStatus

    RunClaude --> ClaudeDone{"予算内に chapters.json を\n書き終えた?"}
    ClaudeDone -->|"はい"| Split["split_long_chapters.py\n30ページ超の章を均等分割"]
    ClaudeDone -->|"いいえ(予算超過)"| Fallback["chapters_manual_fallback.py\n00_pending・01_approved 作成\n00_pending配下にch00,ch01,ch99のひな形作成\nchapters.jsonにstatus=out_of_budgetを記録\n人間向けの仕分け手順を出力"]

    Split --> CheckStatus{"chapters.json の status は\nout_of_budget か?"}
    Fallback --> CheckStatus

    CheckStatus -->|"いいえ(通常の自動検出結果)"| Distribute["distribute_chapters.py\n範囲に基づき自動で00_pending/へコピー"]
    CheckStatus -->|"はい(予算超過フォールバック)"| SkipDistribute["distribute_chapters.pyはスキップ\n章範囲が不明なため自動振り分け不可"]

    Distribute --> Review
    SkipDistribute --> ManualSort["人間が00_screenshot/本名/の原本画像を見ながら\n00_pending/chNN/へ手動で仕分け\n30枚超ならchNN-0,chNN-1...に分割"]
    ManualSort --> Review["人間が00_pending/の内容を確認し\n01_approved/chNN/へ手動で移動"]

    Review --> Build["build_chapter_pdfs.py\n01_approved配下をPDF化・ページ数検証"]
    Build --> AllOk{"全章OK かつ\n00_pendingに未承認が残っていない?"}
    AllOk -->|"はい"| Cleanup["原本画像・00_pending・01_approved を削除し\n01_pdf/本名/にPDF+chapters.jsonを生成"]
    AllOk -->|"いいえ"| KeepAsIs["何も削除せず終了\n再度make pdfで再開可能"]
```

**ポイント**:
- `chapters.json`が(通常生成であれ、`out_of_budget`マーカーであれ)一度でも存在すれば、`make pdf`の再実行時に`make chapters`(Claude呼び出し)は二度と走らない。同じ本で無駄にトークンを消費し続けることを防ぐ設計。
- `out_of_budget`の場合、章の仕分け自体は完全に人間の作業になる。`distribute_chapters.py`による自動コピーは行われないため、原本画像は`00_screenshot/本名/`直下に残したまま、人間が直接`00_pending/chNN/`へ振り分ける。
- `budget`を個別に引き上げて(`make pdf book="..." budget=3`)再実行したい場合は、先に`chapters.json`を削除(または退避)してから実行する必要がある(存在する限り自動検出はスキップされるため)。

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

対策として、`distribute_chapters.py` / `build_chapter_pdfs.py`では、本固有のフォルダ(`book_dir`)配下を検索する際に本の名前をパターンに含めず、`*_Page*.jpg`のような本名非依存のパターンを使うようにした(ディレクトリの特定自体はOSのパス解決に任せるため問題にならない)。新しい章別・本別プロンプトファイルなど、今後も本の名前を含むファイル名でマッチングする処理を書く際は同じ罠に注意すること。
