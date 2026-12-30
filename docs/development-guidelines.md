# 開発ガイドライン

## コーディング規約

### AppleScript (`kindle2jpeg.scpt`)

- 既存コードのスタイルを踏襲する: 変数は`camelCase`、エラーは`try`/`on error`で捕捉し`display dialog`でユーザーに通知する。
- 既存の引数パース方式(`-b/--book`, `-p/--pages`, `-h/--help`)を変更する場合は、READMEのオプション表も必ず同時に更新する。

### Python (パイプラインスクリプト, 今後追加)

- 標準ライブラリ + 最小限の依存(`img2pdf`, `notebooklm-py`等)に留める。過度な抽象化(フレームワーク導入など)は避ける。
- CLIスクリプトは`argparse`で引数を定義し、`kindle2jpeg.scpt`と同様に `-h/--help` を提供する。
- Google認証情報・トークンの類は**絶対にリポジトリにコミットしない**(`.gitignore`で除外、認証情報は`~/.notebooklm`等のホームディレクトリ配下に保存)。

## ログ設計ルール

パイプラインスクリプト(`pipeline/*.py`)は、バグ発生時にAI(Claude Code)が後から原因調査できるよう、標準ライブラリの`logging`でコンソール表示とログファイルを使い分ける。

- **保存場所**: `src/logs/<本名>/<YYYYMMDD_HHMMSS>.log`(`src/kindle-screenshots/`と同様にGit管理対象外。`.gitignore`参照)。`make notebook`の1回の実行につき1ファイルを生成し、`notebooklm_runner.py`(コンテナ内)・`footprints_organize.py`(ホスト側)の両方が同じファイルに追記する(1回の実行を1つの時系列ログとして追えるようにするため)。
- **レベルの使い分け**:
  - `INFO`: 章ごとの進捗(開始・スキップ・完了・失敗)、全体のサマリ。**コンソール + ログファイル**の両方に出す。
  - `DEBUG`: 実行した`notebooklm`/`claude -p`コマンドの内容、終了コード、実行時間、stdout/stderr全文。**ログファイルのみ**(コンソールには出さず、要点だけを見やすくする)。
  - `WARNING`/`ERROR`: クォータ超過・想定外の失敗。コンソール + ログファイルの両方に出す。
- **フォーマット**(ログファイル): `YYYY-MM-DD HH:MM:SS LEVEL  [スクリプト名] メッセージ`
- **ローテーション**: 自動削除・自動ローテーションは行わない(個人利用の小規模ツールのため、溜まってきたら手動で削除する運用)。
- 新しいパイプラインスクリプトを追加する際は、`print()`で直接標準出力に書くのではなく、上記の`logging`設定(`setup_logging(log_file)`のような初期化関数)を踏襲すること。

## 命名規則

- 章ごとのPDFファイル名: `<BookName>_Chapter<N>.pdf`
- Audio Overview出力ファイル名: `<BookName>_Chapter<N>_audio.m4a`
- 要約出力ファイル名: `<BookName>_Chapter<N>_summary.md`

## Git規約

- コミットメッセージは変更の「なぜ」が分かるよう簡潔に書く。
- `docs/`配下の恒久的ドキュメントを変更するコミットと、通常の実装コミットは分けることを推奨(レビューしやすくするため)。
- スクリーンショット・PDF・音声ファイルなどの生成物はコミットしない。

## ドキュメント更新ルール

- 恒久的ドキュメント(`docs/`)は基本方針が変わった時のみ更新する。
- 個々の作業の詳細・検証結果は`.steering/[YYYYMMDD]-[作業タイトル]/`に記録し、`docs/`を肥大化させない。
