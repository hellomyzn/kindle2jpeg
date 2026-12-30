# タスクリスト

- [x] プロンプト文面の受領・`pipeline/prompts/summary_prompt.txt`・`audio_overview_prompt.txt`の作成
- [x] `design.md`の作成(コンテナ処理とホスト処理の分離方針の確定)
- [x] `pipeline/notebooklm_runner.py`の実装(①コンテナ内処理)
- [x] `claude -p`ヘッドレス起動の動作検証(organize-book/organize-taskともにダミーファイルで確認、SKILL.mdではなくワークフロー本文を渡す方式に修正)
- [x] `pipeline/footprints_organize.py`の実装(②〜⑦ホスト側処理)
- [x] `Makefile`に`make notebook`を追加(Dockerマウント変更含む)
- [x] Issue #3対応: 要約frontmatterへのタイトル・著者・章情報の明示(実機で確認済み、表記揺れなし)
- [x] バルク処理を廃止し、1冊ずつ対話選択(`pipeline/select_book.py`)・リソース別冪等性チェック・クォータ検知レジュームに再設計
- [x] 実機で1冊(「実践で覚えるテスト駆動開発入門」ch01)を通し実行し、要約・Audio・footprints整理・タスク作成・`02_done/`移動まで確認(発見した不具合4件は修正済み、詳細は`blockers.md`)
- [ ] `docs/architecture.md`・`docs/workflow.md`をフェーズ2実装済みに更新
- [ ] 検証結果を`decisions.md`に追記(本タスクリスト更新と合わせて反映済み)

## 既知の残課題(今後の運用で様子見)

- クォータ/レート制限の検知パターン(`QUOTA_ERROR_PATTERNS`)は実際のエラー文言を一度も観測していない状態で広めのキーワードを設定しただけ。実際にクォータ制限に遭遇したら文言を確認し、パターンを調整する。
- 章が多い本(10章超)を1冊通しで処理すると、クォータ制限に複数回ぶつかる可能性がある。`make notebook`を同じ本名で複数回再実行する運用が前提(README/workflow.mdに明記する)。

## 完了条件

- `make notebook`で1冊選んで実行すると、要約・Audio Overview生成・footprints整理・タスク作成・`02_done/`への移動まで一気通貫で処理される。(✅達成)
- クォータ制限に達しても異常終了せず、次回実行時に未処理分から再開できる。(✅設計・実装済み、実際のクォータ制限遭遇時の挙動は未検証)
- Issue #3・#4がクローズできる状態になっている。(ドキュメント更新後にクローズ)
