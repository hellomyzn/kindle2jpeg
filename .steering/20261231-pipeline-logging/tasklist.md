# タスクリスト

- [x] requirements.md / design.mdの作成
- [x] `.gitignore`に`src/logs/`を追加
- [x] `pipeline/notebooklm_runner.py`に`--log-file`引数とlogging設定を追加し、`log()`/`run()`をロガー経由に置き換える
- [x] `pipeline/footprints_organize.py`に同様の`--log-file`引数とlogging設定を追加する
- [x] `Makefile`の`notebook`ターゲットでログファイルパスを生成し、両スクリプトへ渡す
- [x] `docs/development-guidelines.md`にログ設計ルールの節を追加
- [ ] 実機で`make notebook`を実行し、ログファイル生成・コンソール表示の簡潔さを確認

## 完了条件

- `make notebook`実行後、`src/logs/<本名>/<タイムスタンプ>.log`が生成され、コマンド詳細・stdout/stderrが記録されている。
- コンソール表示が進捗行のみになっている。
- `docs/development-guidelines.md`にログルールが明文化されている。
