# requirements.md

## 背景

2026-12-31、「現役CTOが教えるAI仕様駆動開発AIエージェント開発の新常識」で`make notebook`を実行した際のログ(`src/python/data/logs/現役CTOが教えるAI仕様駆動開発AIエージェント開発の新常識/20261231_061221.log`)の調査から、関連する3つの不具合が見つかった。GitHub Issue #9・#10・#11として起票済み。

## 対応する3つの問題

### 1. (Issue #9) ch00がUnicode正規化(NFC/NFD)のズレで除外対象から漏れる

`models/chapter.py`の`parse_chapter_name()`が`book`引数とPDFファイル名(stem)のプレフィックス比較を素の`str.startswith()`で行っており、正規化形式が異なると章名からbook名プレフィックスが剥がれない。結果、`ch00`が`is_excluded_chapter()`を素通りして要約・Audio化の対象になってしまう。

濁点付き文字を含むタイトルで、macOSホスト(APFS、NFD)とDockerコンテナ内で書き込まれたファイル名(NFC)の正規化形式が食い違うことが根本原因。

### 2. (Issue #10) Audioのクォータ制限が要約生成まで一緒に止めてしまう

`services/notebook_ingest_service.py`の`ingest()`が単一の`stop_event`を要約スレッド・Audioワーカースレッドの両方で共有しているため、Audio生成(`artifacts.generate`)だけがレート制限に達した場合でも、要約生成(`ask`)の残り章がすべて打ち切られる。実ログ上、Audioのレート制限後も要約(`ask`)自体は問題なく成功しており、クォータが独立している可能性が高い。

### 3. (Issue #11) Audio未完了だと要約完了済みの章もfootprints整理・TODO反映されない

`services/footprints_organize_service.py`の`organize()`が「要約+Audioの両方完了」を`done_chapters`の条件にしており、1件もなければ即座に何もせず終了する。Issue #10を直すと「要約は完了・Audioはまだ」の章がさらに増える見込みのため、この問題はより頻繁に顕在化する。

## 成功の定義

- Issue #9: 濁点等でNFC/NFDが食い違うbook名でも、`ch00`/`ch99`が正しく除外されることをユニットテストで固定化する。
- Issue #10: Audio側のクォータ制限が、メインスレッドの残り章の要約生成をブロックしないことをユニットテストで固定化する。既存の「要約/Audioスレッド分離」「Audioワーカーのクォータ検知後の読み捨て」の挙動は維持する。
- Issue #11: 要約だけ完了している章があれば、Audioの完了を待たずにorganize-bookワークフロー実行・「要約を読む」チェックリストへの反映が行われることをユニットテストで固定化する。ただし「Audio未完了の章が1つでもあれば`02_done/`へ移動しない」という既存の制約(`test_summary_only_done_chapter_blocks_move_to_done`)は壊さない。
- 既存のテストスイート(`pytest`)が全てパスする。
- Makefile・パイプラインスクリプトの恒久的な挙動変更を伴うため、実機(Docker+実NotebookLMアカウント)での動作確認が理想だが、クォータ/課金を伴うため本セッションでは実施しない。ユーザー自身による実機確認を別途依頼する。
