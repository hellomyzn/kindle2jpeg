# 設計

## TODOの先行作成

`pipeline/footprints_organize.py`に`--ensure-task`フラグを追加した。`make notebook`は`notebooklm_runner.py`を起動する**前**にこのフラグ付きで1回呼び出す。

- `find_task_path(book)`でタスクが既に存在するか確認し、あれば何もしない(冪等)。
- 無ければ`build_task_draft(book, chapters, {})`で全章分のプレースホルダ(素の章名、リンクなし)付きの下書きを作り、`organize-task`ワークフローをヘッドレス実行して整理させる。
- この時点では「要約する」「Audio化」はチェックしない(「PDF化」のみ、01_pdf/に既にPDFがあるためチェック済み)。

## 段階的なタスク更新

`update_task_chapters(task_path, done_chapters, all_chapters, summary_paths)`を拡張した。

- 「聞く」ブロック: `all_chapters`のうち無いものを素のまま追記する(先行作成済みなら通常は不要)。
- 「要約を読む」ブロック: 各行が`\t- [ ] <素の章名>`のプレースホルダで、その章の`summary_paths`が分かっていれば、行を`\t- [ ] [<ファイル名>](<相対パス>)`へ書き換える。まだ無い章があれば素のまま追記する。
- `done_chapters`が`all_chapters`と一致した場合(全章完了)、「要約する」「Audio化」のチェックボックスを`[x]`にする。
- 素のプレースホルダかリンク化済みかを問わず「その章が既にブロック内にあるか」を判定する`_chapter_present()`を新設した(素の単語一致、またはリンクのスラッグ末尾`-chNN]`/`_chNN]`一致のいずれか)。

## 章ごとの進捗表示

`pipeline/notebooklm_runner.py`の`main()`で`enumerate(chapters, 1)`により`index`/`total`を`process_chapter()`へ渡し、「(X/Y章目)」をログメッセージに含めた。

## Audio Overview生成中の経過表示

`generate audio --wait`はCLI内部でブロックし、完了まで何も出力しないため(実機で確認済み)、`--no-wait --json`で`task_id`を受け取り、`notebooklm artifact poll <task_id> --json`を自前のループで定期的(15秒間隔)に呼ぶ方式(`generate_audio_with_progress()`)に変更した。

- 1分ごとに「Audio生成中...(経過約N分)」をINFOでログへ出す(15秒おきに出すと画面が埋まるため間引く)。
- `status`が`"completed"`なら完了、`"failed"`/`"rate_limited"`ならそれぞれ失敗/クォータ超過として扱う(`rate_limited`は既存の`QuotaExceeded`機構に乗せる)。
- `AUDIO_TIMEOUT_SECONDS`(既存の20分)を超えたら自前でタイムアウト扱いにする。
- `artifact poll`・`generate audio --no-wait`のJSONスキーマは、クォータを消費しないようnotebooklm-pyのソースコード(`cli/artifact_cmd.py`・`cli/generate_cmd.py`)を直接確認して特定した(実際にAPIを呼ばずに済ませた)。

## ステータスバー風の表示(追加)

Audio生成中の経過表示は、当初「1分ごとにログ行を1行ずつ追加」だったが、画面が流れて見づらいという指摘を受け、`\r` + ANSIの行クリア(`\x1b[K`)でターミナルの1行を上書きし続ける方式(`print_status()`/`clear_status()`)に変更した。この出力はログファイルには残さない(使い捨ての表示用で、`logging`とは別経路)。

- 正常完了・タイムアウト・クォータ超過のいずれでも`finally`で`clear_status()`を呼び、上書き中の行を確実に消してから次のログ行(完了・失敗メッセージ)がきれいな新しい行に出るようにした。
- 将来、要約生成とAudio Overview生成を並列化した場合は、「要約用の行」「Audio用の行」のように複数行をそれぞれ独立して上書きする仕組みへ拡張する必要がある(現状は1行のみ)。この拡張はIssue #5の範囲として残す。

## 未対応(スコープ外、Issue #5に残す)

- 要約生成とAudio Overview生成の**並列化**は未実装(引き続き順次実行)。
- 並列化時の複数行ステータス表示。
