# タスクリスト

- [x] requirements.md / design.mdの作成
- [x] `footprints_organize.py`に`--ensure-task`・`ensure_task_created()`を追加
- [x] `build_task_draft()`をプレースホルダ対応に変更(summary_pathsが空でも呼べるようにする)
- [x] `update_task_chapters()`を拡張(プレースホルダ→リンクの書き換え、要約する/Audio化のチェック)
- [x] `Makefile`の`notebook`ターゲットで`--ensure-task`を処理開始前に呼ぶ
- [x] `notebooklm_runner.py`に章ごとの「(X/Y章目)」進捗表示を追加
- [x] `generate_audio_with_progress()`でAudio生成中の経過時間を定期表示するよう変更
- [x] ユニットテスト相当の手動検証(`update_task_chapters`のプレースホルダ→リンク書き換え・冪等性)
- [ ] 実機で`make notebook`を実行し、TODO先行作成・進捗表示・Audio生成中の経過表示を確認

## 完了条件

- 実機で、処理開始直後にプレースホルダ付きTODOが作られ、章の完了ごとにリンクへ更新されることを確認する。
- コンソールに進捗・Audio生成の経過時間が表示されることを確認する。
