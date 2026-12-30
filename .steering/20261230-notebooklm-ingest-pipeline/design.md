# 設計: `make notebook`(フェーズ2本体)

## 前提プロンプト

ユーザー提供の文面をそのまま採用し、デフォルトプロンプトとして保存済み。

- `pipeline/prompts/summary_prompt.txt`(要約用。出力フォーマット・Mermaid図解・強調ルールまで厳格に指定)
- `pipeline/prompts/audio_overview_prompt.txt`(Audio Overview用instructions。雑談を減らし情報密度を上げる指示)

## 全体像: なぜ1コマンドの中で「コンテナ処理」と「ホスト処理」が混在するか

`organize-book`/`organize-task`はfootprintsリポジトリの**Claude Codeスキル**(`claude` CLIでの呼び出しが前提)であり、NotebookLM用Dockerイメージ(`python:3.12-slim` + `notebooklm-py`)には`claude`コマンドが無い。また、`organize-book`が生成する最終ファイル名(`YYYYMMDD_<short-title>.md`)はLLMが決める`short-title`・タグ次第で非決定的なため、「本を読む」タスクの下書き(各章へのリンク)は**organize-book実行後でなければ正しく作れない**(実例: `footprints/obsidian/070.inbox/075.tasks/Untitled6.md`のリンクは全て整理後の最終パスを指している)。

このため`make notebook`は、ユーザーからは1コマンドに見えるが、内部で以下の順に実行する(確認済み: 1コマンド全自動方式を採用)。

```mermaid
flowchart TD
    Start["make notebook"] --> Container["① コンテナ内: notebooklm_runner.py\n01_pdf/配下の全ての本×章(ch00/ch99除く)をループ\nノートブック作成→ソース追加→要約生成→Audio生成\nAudioは01_pdf/本名/audio/へ、要約の生MDはfootprints/020.reference/books/へ"]
    Container --> Snapshot["② ホスト: 整理前のfootprints/020.reference/books/配下のファイル一覧をスナップショット"]
    Snapshot --> OrganizeBook["③ ホスト: footprintsリポジトリでclaude -p \"/organize-book\" を実行\n(タグ生成・リネーム・YYYY/MM/への移動)"]
    OrganizeBook --> Diff["④ ホスト: スナップショットとの差分で、本ごとの最終ファイルパスを特定"]
    Diff --> DraftTask["⑤ ホスト: inbox-book.mdテンプレートを元に\n「<本名>を読む」タスク下書きをfootprints/070.inbox/075.tasks/へ作成\n(PDF化・Audio化・要約するはチェック済み、聞く/要約を読むは章ごとのネストリスト)"]
    DraftTask --> OrganizeTask["⑥ ホスト: claude -p \"/organize-task\" を実行\n(リネーム・YYYY/MM/への移動)"]
    OrganizeTask --> MoveDone["⑦ 本のフォルダを01_pdf/本名/→02_done/本名/へ移動"]
```

## ①コンテナ内処理: `pipeline/notebooklm_runner.py`

- 起動: `python3 pipeline/notebooklm_runner.py ingest`(`book=`引数なし、`01_pdf/`配下を全件バルク処理)
- 入力: `01_pdf/<本名>/<本名>_<章名>.pdf`を全件スキャン。`ch00`・`ch99`はスキップ(PDF自体はそのまま`01_pdf/`に残し、要約・Audio Overview生成のみ対象外)。
- 章ごとのループ(検証済みの`notebooklm-py`コマンド群を使用。[.steering/20261220-notebooklm-feasibility-check](../20261220-notebooklm-feasibility-check/requirements.md)参照):
  1. `notebooklm create "<本名>_<章名>" --use`
  2. `notebooklm source add <pdfパス> --timeout 180`
  3. プロンプト解決(優先順: 章別`01_pdf/<本名>/<本名>_<章名>_summary_prompt.txt`→本別`01_pdf/<本名>/summary_prompt.txt`→デフォルト`pipeline/prompts/summary_prompt.txt`。audioも同様の命名で解決)
  4. `notebooklm ask --prompt-file <summary_prompt> > 要約テキスト`
  5. `notebooklm generate audio --prompt-file <audio_prompt> --language ja --wait`
  6. `notebooklm download audio -> 01_pdf/<本名>/audio/<本名>_<章名>_audio.m4a`
- 要約の保存(Issue #3対応): `footprints/obsidian/000.config/templates/ref-book.md`のfrontmatter骨格(`title`/`author`/`created_at`/`tags`)を使い、`title`に本のタイトル、本文冒頭に著者・章情報を明示してから要約本文を続ける。ファイル名は仮名(例: `<本名>_<章名>_raw.md`)でよい(organize-bookが後でリネームする)。保存先: `footprints/obsidian/020.reference/books/`直下。
- 失敗時の方針: 1章の失敗で全体を止めない。失敗した章をログに記録し、次の章・次の本へ進む(フェーズ1の`make chapters`暴走の反省を踏まえ、`--wait`にタイムアウトを必ず設定し、無限待機を防ぐ)。

### コンテナ起動時のマウント変更

既存の`notebooklm`/`pdf`ターゲットは`-v $(PWD):/workspace`のみ。`notebook-ingest`では追加で`footprints/obsidian/020.reference/books`への書き込みが必要なため、`-v $(FOOTPRINTS_DIR)/obsidian/020.reference/books:/footprints-books`を読み書きマウントする(footprints全体ではなく該当フォルダのみに書き込み範囲を限定する)。

## ②〜④ ホスト側: footprints整理の自動実行

Makefileの`notebook-ingest`ターゲットに、コンテナ実行後の後続処理として追加する(docker runの外、同じMakeターゲット内でホストコマンドとして実行)。

- スナップショット・差分検出は`pipeline/notebooklm_runner.py`とは別の軽量スクリプト(`pipeline/footprints_organize.py`、ホストのPython3で実行。コンテナ不要)で行う。
  - 整理前に`footprints/obsidian/020.reference/books/`直下(サブディレクトリ除く)のファイル一覧を取得
  - `cd footprints && claude -p "/organize-book" --allowedTools "Read,Write,Edit,Bash,Glob" --verbose`を実行(`make chapters`で確立済みのヘッドレス起動パターンを踏襲)
  - 整理後、`020.reference/books/YYYY/MM/`配下で整理前に存在しなかった新規ファイルを本・章ごとに対応付ける(ファイル名に埋め込んだ本名・章名のslugで突合)

## ⑤ 「本を読む」タスク下書きの作成

`inbox-book.md`テンプレート(`footprints/obsidian/000.config/templates/inbox-book.md`)を元に、実例(`Untitled6.md`)の構造に合わせて下書きを生成する。

- タイトル: `# 「<本名>」を読む`
- Acceptance Criteria: 「PDF化」「Audio化」「要約する」はチェック済み。「聞く」「要約を読む」は章ごとのネストしたチェックリスト(未チェック)。「要約を読む」の各項目は④で特定した最終パスへのMarkdownリンク。
- 保存先: `footprints/obsidian/070.inbox/075.tasks/`直下(仮ファイル名)

## ⑥ ホスト側: `organize-task`呼び出し

`cd footprints && claude -p "/organize-task" --allowedTools "Read,Write,Edit,Bash,Glob" --verbose`を実行し、⑤で作成した下書きをリネーム・移動させる。

## ⑦ 本フォルダの移動

全章の処理(③⑥含む)が成功した本についてのみ、`01_pdf/<本名>/`(PDF一式・`audio/`含む)を丸ごと`02_done/<本名>/`へ`mv`する。一部の章が失敗した本は`01_pdf/`に残し、次回`make notebook`再実行時に未処理分のみ再試行できるようにする(冪等性: 既にNotebookLM処理済みの章PDFは何らかの印(例: `01_pdf/<本名>/.notebooklm_done/<章名>`)を残し、スキップする)。

## Makefile: `make notebook`

```makefile
notebook-ingest: build
	docker run --rm \
		-v $(PWD):/workspace \
		-v $(FOOTPRINTS_DIR)/obsidian/020.reference/books:/footprints-books \
		-v $(NOTEBOOKLM_HOST_HOME):/root/.notebooklm \
		-w /workspace \
		$(IMAGE_NAME) \
		python3 pipeline/notebooklm_runner.py ingest
	python3 pipeline/footprints_organize.py
```

(`footprints_organize.py`がホスト側で④⑤⑥⑦を一括して行う。`claude` CLIはホストにインストール済みのものを使う。)

## 検証済み: `organize-book`/`organize-task`のヘッドレス起動方式

実機でダミーファイルを使い検証した結果、以下が判明した(詳細: [decisions.md](./decisions.md))。

- `claude -p "/organize-book"`のようなスラッシュコマンド形式は**動作しない**(`Unknown command`)。`.agents/skills/`はClaude Code本体のスキル機構(`.claude/skills/`)ではなく、独自の参照用ディレクトリであるため。
- 正しい方式は、`make chapters`の前例と同様に**ワークフローの実体(`organize-books.md`/`organize-tasks.md`)の本文をそのままプロンプトとして渡す**こと。ただし`SKILL.md`側(先頭が`---`のYAML frontmatter)を含めると、CLIの引数パーサがハイフンをオプションと誤認してエラーになるため、**`SKILL.md`は使わず、参照先のワークフロー本文ファイルのみを渡す**。
- `organize-task`は対象ディレクトリ直下の**未整理ファイル全件**を一括処理する仕様(フィルタなし)。`footprints_organize.py`が③で下書きタスクを1件だけ作成しても、実行タイミングによっては他の未整理タスクも巻き込んで同時に整理される(仕様通りの正常動作だが、`notebook-ingest`実行時にinbox/tasksに他の未整理ファイルがあれば一緒に処理される点は認識しておく)。

## 残作業: NFC/NFD正規化の罠

本名・章名をファイル名slugに埋め込む際、NFC/NFD正規化の罠([.steering/20261220-pipeline-design/design.md](../20261220-pipeline-design/design.md)末尾)に注意する。
