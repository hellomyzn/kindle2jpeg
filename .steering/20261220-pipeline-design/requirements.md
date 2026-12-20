# 要求内容: パイプライン実装方針の設計

## 背景

[.steering/20261220-notebooklm-feasibility-check](../20261220-notebooklm-feasibility-check/requirements.md)で、スクショ→章PDF化→NotebookLM取り込み→要約・Audio Overview生成→保存、という各工程が個別に実現可能なことを確認した。次は、これらを実際にどう繋いで実装するかをフェーズごとに壁打ちしながら設計する。

## 目的

Kindleスクショ撮影から最後まで無人・同期で一気に処理するのではなく、**章の境界が正しいかを人間が確認する工程を挟み**、誤った章分割のままNotebookLMに投入してAudio Overview等を生成してしまう事故を防ぐ。

## 要求事項(現時点で合意済み)

1. スクショ→章ごとPDF化は、NotebookLMへの投入とは**別の独立したフェーズ**として実行する(同期で繋げない)。
2. 画像が正しい章に振り分けられているか人間が確認するまで、PDF化・NotebookLMへのアップロードは行わない(PDFを作ってからレビューするのではなく、画像を章フォルダに振り分けた状態でレビューする)。
3. 人間の承認は「フォルダ移動」で表現する(`00_pending/` → `01_approved/`)。この移動は常に人間が手動で行い、AIが代行しない。
4. NotebookLM投入フェーズは、別コマンドの実行をトリガーとして起動し、その時点で`01_pdf/`配下にある本・章PDF全てをバルク処理対象にする。
5. 処理済みの本は`02_done/`に本のフォルダごと移動し、再実行時の二重処理(Audio Overviewの重複生成など)を防ぐ。
6. 画像の振り分け・PDF化のいずれの工程でも、元画像(Kindleスクショ)を**無断で削除しない**。削除は「全章がPDF化・検証に成功した後」にのみ、自動で行われる。
7. 本ごとの作業状態は、`00_screenshot` → `01_pdf` → `02_done` というグローバルな3段階のステージフォルダを本のフォルダごと移動することで表現する。

## 決定事項

- `src/kindle-screenshots/`配下を`00_screenshot/`(撮影済みスクショ・章振り分け中)、`01_pdf/`(章PDF化完了・NotebookLM投入待ち)、`02_done/`(NotebookLM投入完了)という3つのグローバルなステージフォルダに再編した。各ステージの中は本ごとのサブフォルダを保持する。既存2冊(図解入門TCPIP→`01_pdf/`、ソロプレナーの教科書→`02_done/`。後者はfootprints側に要約・タスクが既に存在し処理完了済みと判断したため)を移行済み。
- `kindle2jpeg.scpt`の保存先を`00_screenshot/<本名>/`に変更した。
- フェーズ1(画像振り分け・PDF化)は `make pdf book="<本名>"` という**1つのコマンド**に統合した。内部で`distribute_chapters.py`(未振り分けの画像を`00_pending/`へ)→`build_chapter_pdfs.py`(`01_approved/`をPDF化し`01_pdf/`へ)を順に実行し、同じコマンドを「撮影後の振り分け」「承認後のPDF化」の両方で繰り返し使う。何度実行しても安全(冪等)。
- `distribute_chapters.py`は、既に`01_approved/`に振り分け済みの章を再度`00_pending/`に戻してしまわないよう、承認済みの章をスキップする。
- フェーズ2(NotebookLM投入)は `make notebook-ingest` で起動する(本単位の引数は不要。`01_pdf/`にある本を全てバルク処理する)。詳細は[design.md](./design.md)参照。
- カスタムプロンプト(要約用・Audio Overview用)は「章別 > 本別 > デフォルト」の3段階の優先順位で解決する。参照場所は`01_pdf/<本名>/`配下に変更。詳細は[design.md](./design.md)参照。
- スクショ撮影は既存の`kindle2jpeg.scpt`をそのまま使う。ページ数は人間が目視で確認して`-p`で指定する(現状維持)。
- `make run` を `make screenshot` に改名した。
- レビュー用フォルダ名は処理順がわかるよう`00_pending` / `01_approved`という連番プレフィックス付きにした。
- 章の命名規則: `ch00`=前付け、`ch01`〜`chNN`=本編の章、`ch99`=索引・奥付などの後付け。**`ch00`・`ch99`はPDF化はするが、NotebookLMへの要約・Audio Overview生成の対象には含めない**。
- Audio Overviewの音声ファイルは`02_done/<本名>/audio/`に保存し、Obsidian側とは一切紐付けない(本人の希望により)。
- 要約は`~/projects/footprints/obsidian/020.reference/books/`直下に`ref-book.md`の frontmatter骨格+NotebookLMの出力本文としてドロップし、footprints既存の`.agents/skills/organize-book`スキルでタグ付け・リネーム・移動させる。この2冊(図解入門TCPIP、ソロプレナーの教科書)は既にこの形式でfootprints側に整理済みのノートが存在することを確認した。
- 本1冊分の要約・Audio Overview生成が完了したら、footprintsの`obsidian/070.inbox/075.tasks/`に`inbox-book.md`テンプレートを使って「本を読む」タスクを作成する。実例として`070.inbox/075.tasks/Untitled6.md`(「ソロプレナーのM&A成功戦略」)を確認済み。Acceptance Criteriaの「PDF化」「Audio化」「要約する」はチェック済みにし、「聞く」「要約を読む」は章ごとのネストしたチェックリスト(「要約を読む」は実際の要約ノートへのリンク)にする。その後`organize-task`スキルで整理させる。
- Clipyのスニペットはプログラムからの自動取得が困難(Realm形式のバイナリDBで、正式な読み出しにはRealm SDKが必要)なため、ユーザーがチャットに直接貼り付ける運用とする。
- 「章の境界特定(目次確認)を今後も人力で行うか」は**Claude Codeのヘッドレス起動で自動化する**ことで決着した。`make chapters book="<本名>"`が`claude -p ... --allowedTools "Read,Write,Glob" --verbose`でchapters.jsonを自動生成する。`make pdf`はchapters.jsonが無ければ自動的に`make chapters`を呼ぶ。
- 章が長すぎるとNotebookLMの要約・Audio Overviewが薄まる問題が判明したため、`pipeline/split_long_chapters.py`で上限ページ数(デフォルト30、`max_pages=`で変更可)を超える章を均等に分割する機能を追加した。命名は`<章名>-0`, `<章名>-1`...(0始まり)。詳細は[design.md](./design.md)参照。
- `make status`(`pipeline/status.py`)を実装し、各ステージの本の件数等を表示できるようにした。実装前にIssue [#2](https://github.com/hellomyzn/kindle2jpeg/issues/2)として要望を記録した。
- macOSのNFC/NFD文字正規化の不一致により、本の名前を含む日本語ファイル名のglobマッチングが失敗するバグを発見・修正した。詳細は[design.md](./design.md)の「既知の技術的な落とし穴」参照。

## 未決事項(今後の壁打ちで詰める)

- `pipeline/notebooklm_runner.py`(フェーズ2本体)の実装
- footprintsへの要約ドロップ・`organize-book`呼び出しを行う具体的なスクリプト/手順
- 「本を読む」タスク作成・`organize-task`呼び出しを行う具体的なスクリプト/手順
- 要約・Audio Overviewの実際のプロンプト内容(ユーザーが後日提供)
