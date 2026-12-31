# blockers.md

## 2026-12-31: ch00が要約・Audio化の対象外にならない(Issue #9)

**症状**: 「現役CTOが教えるAI仕様駆動開発AIエージェント開発の新常識」で`make notebook`を実行したところ、本来`ch00`/`ch99`を除いた16章のはずが17章として扱われ、ログ上`ch00`が`(1/17章目)`として要約生成・Audio生成キュー投入の対象になった。

**調査で分かった根本原因**: `models/chapter.py`の`parse_chapter_name()`が`book`引数とPDFファイル名(stem)のプレフィックス比較を素の`str.startswith()`で行っていた。このタイトルは濁点付き文字を多く含み、

- `01_pdf/<book>/`ディレクトリ名(macOSホスト上でAPFSにより作成) = NFD
- 章PDFファイル名中のbook名部分(Dockerコンテナ内`build_pdfs_cli`が`--book`引数をそのまま使って書き込み) = NFC

という正規化形式の不一致があり、`stem.startswith(f"{book}_")`が常に`False`になっていた。結果、章名が`"<book名>_ch00"`のまま返り、`is_excluded_chapter()`の判定を素通りした。Issue #8で入れた`write_summary_markdown()`側のアサーションも、判定対象の章名自体が壊れているため検知できなかった。

**対応**: [[decisions]]参照。`parse_chapter_name()`内でNFC正規化してから比較するよう修正。

## 2026-12-31: Audioのクォータ制限で要約生成まで止まる(Issue #10)

**症状**: Audio Overview生成(`artifacts.generate`)がレート制限に達した直後も要約生成(`ask`)自体は成功していたにもかかわらず、`ingest()`の残り章の処理が全て打ち切られていた。

**調査で分かった根本原因**: `services/notebook_ingest_service.py`の`ingest()`が、要約スレッド・Audioワーカースレッドのクォータ検知を単一の`stop_event`で共有していたため。

**対応**: [[decisions]]参照。`summary_stop_event`/`audio_stop_event`に分離。

## 2026-12-31: Audio未完了だと要約完了済みの章もfootprints整理されない(Issue #11)

**症状**: ch00・ch01の要約は生成済みだったが、どちらもAudioが未完了だったため、`footprints_organize_cli`が「要約・Audioがそろっている章がまだありません」と出力して何もせず終了した。

**調査で分かった根本原因**: `services/footprints_organize_service.py`の`organize()`が「要約+Audio両方完了」を唯一の基準にしており、1件もなければ即座に終了していた。

**対応**: [[decisions]]参照。`summary_ready`(要約のみ)/`fully_done`(要約+Audio)の2段階に分離。

## 2026-12-31: キャッシュ済みのノートブックがNotebookLM側で見つからずクラッシュする

**症状**: Issue #9〜#11修正後に実機で`make notebook`を再実行したところ、`notebooklm use <id>`が`subprocess.CalledProcessError`を送出し、トレースバックが表示されて`make`がエラー終了した。

```
Error: Notebook not found: c6ef8fc6-60c2-487c-93a0-3110bcd071c5 — The server rejected this request (not found). ...
```

**調査で分かった根本原因**: `.notebook_id`キャッシュが指すノートブックIDが、NotebookLM側に実際には存在しなかった。`notebooklm auth check`でGoogleアカウントは`em711th@gmail.com`の1つのみと確認、`notebooklm list --json`でも28件中に該当ノートブックが無いことを確認した。エラー文言にある「複数アカウントのルーティングミスマッチ」はnotebooklm-py側の汎用的な注意書きであり、今回のケースでは単一アカウントなので当てはまらない。何らかの外部要因(削除等)でノートブックが消失したと判断した。このIssue #9〜#11とは別の問題だが、同じ実機確認の中で発見したためここに記録する。

**対応**: [[decisions]]参照。`NotebookNotFound`例外を新設し、`_ensure_book_notebook()`でこれを捕捉して準正常ケースとして扱う(ログに明示した上でキャッシュを破棄し、新規ノートブックを作り直す)。

## 2026-12-31: organize-book実行後、要約が完了している章のTODO反映が「ERROR: organize-book後もch01の最終パスが特定できません」で止まる

**症状**: Issue #9〜#11・NotebookNotFound対応後、実機で`make notebook`を再実行したところ、15章全ての要約生成・organize-book(タグ付け・リネーム・`2026/12/`への移動)自体は成功した("15件すべて成功、エラーなし"とログに出力)にもかかわらず、直後の`find_organized_path(book, "ch01")`が`None`を返し、「ERROR: organize-book後もch01の最終パスが特定できません。処理を中断します。」で`organize()`全体が中断した。結果、TODOのチェックリスト反映(`update_chapters`呼び出し)まで到達せず、ユーザーからは「TODOが更新されない」という形で見えた。

**調査で分かった根本原因**: organize-bookワークフロー(`claude -p`、`~/projects/footprints/obsidian/000.config/prompts/reference/book/organize-books.md`。このリポジトリ外のfootprintsヴォルト側の定義で、本リポジトリから直接は制御できない)が、整理後のfrontmatterの`title:`フィールドに半角スペースを1つ挿入していた。

```
整理前(raw MD、本リポジトリのwrite_summary_markdown()が書いたもの):
title: 現役CTOが教えるAI仕様駆動開発AIエージェント開発の新常識

整理後(organize-book後、2026/12/20261230_ai-spec-driven-dev-ch01.md):
title: 現役CTOが教えるAI仕様駆動開発 AIエージェント開発の新常識   ← "開発"と"AI"の間にスペース
```

`repositories/footprints_repository.py`の`find_organized_path()`が`title == book`の完全一致でファイルを探していたため、この1文字の空白差で全章分のマッチングが失敗していた(`chapter`フィールド自体は`ch01`のまま正しく、Issue #9の修正は影響していない)。Issue #3(title表記揺れ解消)は生成元(本リポジトリ側)の表記統一を扱ったものだったが、今回は整理先(footprintsヴォルト側のorganize-bookプロンプト)が独自に表記を変えるケースで、Issue #3の対応範囲外だった。

**対応**: [[decisions]]参照。`find_organized_path()`の比較をタイトルの空白差に寛容にする(比較前に空白を除去)。

## 2026-12-31: footprints側のbook引数のNFC/NFD不一致で、整理済みの章の要約が再生成される

**症状**: 構造化JSON対応・空白正規化対応後、実機で`make notebook`を再実行したところ、既に`2026/12/`に整理済みだったはずの`ch01`が再び「要約生成中...」として処理された(要約の二重生成)。ユーザーからは「タイトルが原因なら、要約生成時にタイトルを変えないようプロンプト側を直したい」という申し出があった。

**調査で分かった根本原因**: 今回はorganize-booksワークフロー(LLM)のtitle打ち直しが原因ではなかった。コンテナ内で`notebooklm_ingest_cli`を実行した際の`book`引数がNFD正規化だったのに対し、既に整理済みのファイルの`title`はNFC正規化で書かれていた(過去の実行時の`book`引数がNFCだったため)。`find_organized_path()`の比較(前回の対応で空白は吸収するようにしたが、NFC/NFDの正規化形式の違いまでは吸収していなかった)が一致せず、`summary_exists()`が「要約が無い」と誤判定し、`write_summary_markdown()`がNFD名のファイル名で新しい生MDを書き込んでしまった(Issue #9で特定した`parse_chapter_name()`の問題と同じ「NFC/NFD不一致」というバグの系統だが、発生箇所は別(`footprints_repository.py`の比較・`raw_summary_path()`のファイル名構築))。

`select_book_cli.py`はmacOS(APFS、ホスト)上で動作し`os.listdir()`経由でbook名を返すためNFDになる一方、過去の実行で`book`引数が(ユーザーの手入力や別経路で)NFCだったことがあり、実行のたびに正規化形式が食い違いうる状態だった。

**対応**: [[decisions]]参照。原因箇所ごとに個別対応するのではなく、`ingest()`/`ensure_task()`/`organize()`の入口で`book`をNFCに正規化する一点集中の対応に加え、`footprints_repository.py`の比較ヘルパーにもNFC正規化を追加した(既存データとの比較にも耐えるための多重防御)。
