# 要求内容

[GitHub Issue #13](https://github.com/hellomyzn/kindle2jpeg/issues/13)の対応。

## 背景

コード品質改善(PR #12等)の作業中に、以下の要望が出た。範囲が独立した別作業のためIssue化していたものを、今回着手する。

## やりたいこと

### 1. CLIごとのAPI仕様書(`docs/design/`)

- 対象は`src/python/cli/`配下の6つのCLI: `template_cli.py`・`build_pdfs_cli.py`・`status_cli.py`・`select_book_cli.py`・`notebook_ingest_cli.py`・`footprints_organize_cli.py`。
- 各CLIごとに`docs/design/<cli名>.md`(例: `docs/design/build_pdfs.md`)を作成し、以下を記載する:
  - モジュール/コマンドの概要(Makefileのどのコマンドに対応するか含む)
  - 提供する機能一覧(引数・オプション、概要)
  - 設定方法(関連する`.env`変数等があれば)
  - 依存関係(呼び出すcontroller/service/repository、外部プロセス)
  - 対応する`docs/sequence/<cli名>.md`へのMarkdownリンク(クリックでジャンプできるように)
- `docs/design/README.md`に、全CLI(エンドポイント)の一覧と簡易説明をまとめる。

### 2. CLIごとのシーケンス図(`docs/sequence/`)

- `docs/sequence/<cli名>.md`に、CLIごとの処理フロー(`cli/` → `controllers/` → `services/` → `repositories/` → 外部プロセス`notebooklm`/`claude`の呼び出し順)をMermaidの`sequenceDiagram`で記載する。
- 既存の`docs/architecture.md`(パイプライン全体のステージ構成図)・`docs/workflow.md`(利用者目線の操作フロー)とは別物で、実装の詳細な呼び出し順を示すドキュメントとして位置づける。重複させず、各ファイル冒頭で役割の違いを明記する。
- 内容は実際のコード(`cli/`・`controllers/`・`services/`・`repositories/`)を読んで正確に起こす。推測で書かない。

### 3. ドキュメント不整合チェックSkill

- `docs/`配下全体の内部整合性(パスが実在するか、コマンド名が実装と一致しているか、`glossary.md`の用語と表記が揺れていないか、リンク切れが無いか等)をチェックするSkillを`.claude/skills/`に追加する。

### 4. 設計書/シーケンス図と実装の整合性チェックSkill

- 上記1・2で作成する`docs/design/*.md`・`docs/sequence/*.md`の内容が、実際の`cli/`・`controllers/`・`services/`の実装(引数名、呼び出し順等)と一致しているかを確認するSkillを追加する。

## 成功の定義

- 6CLI分の`docs/design/<cli名>.md`・`docs/sequence/<cli名>.md`が揃っており、相互にリンクしている。
- `docs/design/README.md`に全CLI一覧がある。
- ドキュメント不整合チェックSkill・設計書/実装整合性チェックSkillがそれぞれ追加され、動作確認済み。
- `CLAUDE.md`の永続的ドキュメント分類・`docs/repository-structure.md`のツリーに新設ディレクトリを反映している。
- `make test`が引き続き成功する(ドキュメントのみの変更のため挙動影響は無いはずだが、念のため確認する)。
