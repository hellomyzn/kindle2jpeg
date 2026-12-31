# プロダクト要求定義書

## プロダクトビジョン

Kindleで読んだ本を、スクリーンショット撮影 → 章ごとのPDF化 → NotebookLMへの取り込み → 要約・Audio Overview生成 → 任意フォルダへの保存、という一連の作業を手動で行っている現状を自動化し、読書の振り返り・ナレッジ化にかかる手間を最小化する。

## 対象ユーザー

- 開発者本人のみ(個人利用)

## 課題・ニーズ

- 現状、スクショ撮影以降の「章ごとPDF化」「NotebookLMプロジェクト作成」「要約生成」「Audio Overview生成」「保存」をすべて手動のWeb UI操作で行っており、1冊あたりの作業コストが高い。
- NotebookLMには公式の一般ユーザー向けAPIが(2026年12月時点では)要約・Audio Overview生成に対応しておらず、自動化には非公式ライブラリ`notebooklm-py`の利用を検討している。

## 主要機能一覧

1. Kindleアプリのスクリーンショット自動取得(`kindle2jpeg.scpt`、実装済み)
2. スクリーンショット群を章単位でグルーピングし、章ごとにPDFを生成
3. NotebookLMにノートブックを作成し、章PDFをソースとして追加
4. 任意のカスタムプロンプトで章ごとの要約を生成
5. 任意のカスタムプロンプト(指示)でAudio Overviewを生成
6. 生成された要約・Audio Overviewを任意のローカルフォルダに保存

## 成功の定義

- 上記1〜6が、認証の都度手動対応(ログイン切れ時の再ログインなど)を除き、スクリプト実行だけで完了する。
- 1冊分の処理(複数章)をループでバッチ処理できる。

## 非機能要件

- **無料で完結すること**(Google Workspace Enterprise契約などの有料APIは使わない)。
- 個人利用の範囲に収まること(README.mdのライセンス方針に準拠)。
- `notebooklm-py`が非公式ライブラリであることに起因する破損リスクを許容する(代替手段がないため)。

## 制約・既知の前提

- NotebookLM公式の個人アカウント向けAPI(Public Preview, 2026年11月〜)は、ノートブック作成・ソース追加までしか対応しておらず、要約・Audio Overview生成は非対応(2026年12月時点)。
- Enterprise API($9/ライセンス/月、最低15ライセンス)は組織契約が必要で、個人のGoogle AI Plus/Pro/Ultraサブスクリプションではアクセスできない。
- したがって要約・Audio Overview生成の自動化は、非公式の`notebooklm-py`が唯一の無料な実現手段となる。

## 関連ドキュメント

- 技術詳細: [architecture.md](./dev/architecture.md)
- 現在の実現可能性検証: [.steering/20261220-notebooklm-feasibility-check/](../.steering/20261220-notebooklm-feasibility-check/requirements.md)
