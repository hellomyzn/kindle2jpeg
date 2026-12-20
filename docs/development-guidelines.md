# 開発ガイドライン

## コーディング規約

### AppleScript (`kindle2jpeg.scpt`)

- 既存コードのスタイルを踏襲する: 変数は`camelCase`、エラーは`try`/`on error`で捕捉し`display dialog`でユーザーに通知する。
- 既存の引数パース方式(`-b/--book`, `-p/--pages`, `-h/--help`)を変更する場合は、READMEのオプション表も必ず同時に更新する。

### Python (パイプラインスクリプト, 今後追加)

- 標準ライブラリ + 最小限の依存(`img2pdf`, `notebooklm-py`等)に留める。過度な抽象化(フレームワーク導入など)は避ける。
- CLIスクリプトは`argparse`で引数を定義し、`kindle2jpeg.scpt`と同様に `-h/--help` を提供する。
- Google認証情報・トークンの類は**絶対にリポジトリにコミットしない**(`.gitignore`で除外、認証情報は`~/.notebooklm`等のホームディレクトリ配下に保存)。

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
