# CLAUDE.md (プロジェクトメモリ)

## 概要

本プロジェクトは、Kindle本のスクリーンショット取得から、章ごとのPDF化、NotebookLM(Gemini Notebook)への取り込み、要約・Audio Overview生成、任意フォルダへの保存までを自動化する**個人用パイプラインツール**です。
開発を進めるうえで遵守すべき標準ルールをここに定義します。

## プロジェクト構造

### ドキュメントの分類

#### 1. 永続的ドキュメント（`docs/`）

パイプライン全体の「**何を作るか**」「**どう作るか**」を定義する恒久的なドキュメント。
基本方針が変わらない限り更新しません。

- **product-requirements.md** - プロダクト要求定義書
  - 目的・動機、やりたいこと一覧、成功の定義、制約(無料・個人利用)
- **architecture.md** - 技術仕様書
  - パイプライン構成図、各ステージの技術選定、技術的制約・リスク
- **repository-structure.md** - リポジトリ構造定義書
  - フォルダ・ファイル構成、ファイル配置ルール
- **development-guidelines.md** - 開発ガイドライン
  - コーディング規約(AppleScript/Python混在)、命名規則、Git規約
- **glossary.md** - 用語集
  - NotebookLM / Audio Overview / notebooklm-py など、本プロジェクト特有の用語定義

本プロジェクトはUIを持たないCLI/スクリプトの集合のため、参照元(`~/projects/claude`)の`functional-design.md`(画面遷移図・ワイヤーフレーム用)は作成せず、パイプライン構成図は`architecture.md`に統合しています。

#### 2. 作業単位のドキュメント（`.steering/[YYYYMMDD]-[作業タイトル]/`）

特定の作業における「**今回何をするか**」を定義する一時的なステアリングファイル。
作業完了後も参照用として保持し、新しい作業では新しいディレクトリを作成します。

- **requirements.md** - 今回の作業の要求内容
- **design.md** - 実装・検証アプローチ
- **tasklist.md** - タスクリストと進捗状況
- **blockers.md** - (オプション) 問題・障害の記録
- **decisions.md** - (オプション) 重要な決定事項の記録

### ステアリングディレクトリの命名規則

```
.steering/[YYYYMMDD]-[作業タイトル]/
```

例：
- `.steering/20261220-notebooklm-feasibility-check/`
- `.steering/20270110-chapter-pdf-builder/`

## 開発プロセス

### 新しい作業に着手するとき

1. `.steering/[YYYYMMDD]-[作業タイトル]/` を作成
2. `requirements.md` → `design.md` → `tasklist.md` の順に作成(大きな方針転換を伴う場合は都度確認を挟む)
3. 変更が`docs/`の恒久的な方針に影響する場合は該当ファイルを更新
4. `tasklist.md` に基づいて実装・検証を進める

## 注意事項

- `notebooklm-py` は非公式ライブラリであり、Googleの内部APIの仕様変更により予告なく動作しなくなる可能性がある。この依存は`docs/architecture.md`の既知リスクとして明記し続けること。
- 本ツールは個人利用(非営利・非商用)限定。README.md記載のライセンス方針を変更しないこと。
- `.steering/`のディレクトリ名は日付と作業タイトルで明確に識別できるようにする。
- 永続的ドキュメント(`docs/`)と作業単位のドキュメント(`.steering/`)を混同しない。
