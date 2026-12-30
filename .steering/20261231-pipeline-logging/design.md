# 設計: ログのファイル永続化・コンソール表示改善

## ログファイルの構成

- 保存場所: `src/logs/<本名>/<YYYYMMDD_HHMMSS>.log`(`make notebook`の1回の実行につき1ファイル)
- `notebooklm_runner.py`(コンテナ内)と`footprints_organize.py`(ホスト側)は**同じ1ファイルに追記**する(1回の`make notebook`実行を1つの時系列ログとして追えるようにするため)。
- ログパスはMakefileが実行開始時に`date`コマンドで生成し、両スクリプトへ`--log-file`引数で渡す。
- `src/logs/`は`src/kindle-screenshots/`と同様にGit管理対象外とする(`.gitignore`に追加)。自動ローテーション・自動削除は行わない(個人利用の小規模ツールのため、溜まってきたら手動で削除する運用)。

## ログレベルの使い分け(標準ライブラリ`logging`を使用)

| レベル | 内容 | 出力先 |
|---|---|---|
| INFO | 章ごとの進捗(開始・スキップ・完了・失敗)、全体のサマリ | コンソール + ログファイル |
| DEBUG | 実行した`notebooklm`/`claude -p`コマンドの内容、終了コード、stdout/stderr全文 | ログファイルのみ |
| WARNING/ERROR | クォータ超過・想定外の失敗 | コンソール + ログファイル |

コンソール用ハンドラは`INFO`以上のみを表示し、メッセージのみのシンプルなフォーマットにする(現状の`print()`ベースの表示とほぼ同じ見た目を維持する)。ファイル用ハンドラは`DEBUG`以上を全て記録し、`時刻 レベル [スクリプト名] メッセージ`の形式にする。

## フォーマット例

```
2026-12-31 00:12:34 INFO  [notebooklm_runner] === ハーネスループで自走するAI駆動開発 ===
2026-12-31 00:12:34 INFO  [notebooklm_runner] ch01: 処理開始(要約生成 / Audio生成)
2026-12-31 00:12:35 DEBUG [notebooklm_runner] $ notebooklm source add .../ch01.pdf --timeout 180 --json
2026-12-31 00:12:36 DEBUG [notebooklm_runner]   exit=0 (1.2s) stdout={"source": {"id": "..."}}
2026-12-31 00:14:02 INFO  [notebooklm_runner] ch01: 完了
2026-12-31 00:14:05 INFO  [footprints_organize] === organize-book ===
2026-12-31 00:14:05 DEBUG [footprints_organize] $ claude -p "<organize-books.md>" --max-budget-usd 2.0
2026-12-31 00:14:42 DEBUG [footprints_organize]   stdout(全文)...
2026-12-31 00:14:42 INFO  [footprints_organize] organize-book: 完了
```

## 実装方針

- `notebooklm_runner.py`・`footprints_organize.py`の両方に`setup_logging(log_file: Path) -> logging.Logger`的な共通初期化を実装する(完全な共通モジュール化はせず、既存の`EXCLUDED_CHAPTERS`等の重複と同様に各ファイルに同じ初期化コードを持たせる。[Issue #8](https://github.com/hellomyzn/kindle2jpeg/issues/8)で重複解消を検討中のため、そこで一緒に見直す)。
- 既存の`log()`ヘルパー(`print(msg, flush=True)`)を`logger.info(msg)`に置き換える。
- `run()`ヘルパー内の「`$ コマンド`」表示を`logger.debug()`に変更し、コンソールには出さない。コマンド実行後の結果(exit code・stdout/stderr)も`logger.debug()`で記録する。
- `footprints_organize.py`の`run_claude_workflow()`も同様に、コマンド行・stdout/stderr全文を`logger.debug()`、開始・結果を`logger.info()`にする。
- Makefileの`notebook`ターゲットで`log_file`を生成し、`mkdir -p`してから両スクリプトに`--log-file`を渡す。

## ドキュメント化

`docs/development-guidelines.md`に「ログ設計ルール」の節を追加し、保存場所・フォーマット・レベルの使い分けを明文化する。
