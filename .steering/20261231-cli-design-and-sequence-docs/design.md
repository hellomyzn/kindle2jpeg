# 設計

## ファイル命名・配置

- `docs/design/<basename>.md`・`docs/sequence/<basename>.md`の`<basename>`は、`cli/`配下のファイル名から`_cli`を除いたもの(Makefileのコマンド名に近く、可読性が高いため): `template`・`build_pdfs`・`status`・`select_book`・`notebook_ingest`・`footprints_organize`。
- `docs/design/README.md`に全CLIの一覧(Makefileコマンド名・対応する`docs/design/*.md`へのリンク・一行説明)を置く。

## docs/design/<cli名>.md の構成(各ファイル共通)

1. **概要**: 対応するMakefileコマンド(例: `make pdf`)、実行環境(ホスト/コンテナ)、目的。
2. **引数・オプション**: `argparse`定義に基づく一覧(名前・必須/任意・デフォルト値・説明)。
3. **依存関係**: 呼び出すcontroller→service→repositoryの連鎖、外部プロセス(`notebooklm`/`claude` CLI)、関連する`.env`変数。
4. **シーケンス図**: `docs/sequence/<cli名>.md`へのMarkdownリンク(`[シーケンス図](../sequence/<cli名>.md)`)。

## docs/sequence/<cli名>.md の構成

- 冒頭に「このファイルの位置づけ」(architecture.md・workflow.mdとの違い: 実装の呼び出し順を示す技術ドキュメントであること)を一言書く。
- Mermaidの`sequenceDiagram`。participant は実態に即して選ぶ(例: `Makefile`、`CLI`、`Controller`、`Service`、`Repository`、外部プロセスがあれば`notebooklm CLI`/`claude CLI`)。
- **`make notebook`の複合性に注意**: `make notebook`は単体のCLI呼び出しではなく、(1) book未指定時は`select_book_cli`で対話選択、(2) `footprints_organize_cli --ensure-task`(先行タスク作成、ホスト側)、(3) `notebook_ingest_cli ingest`(コンテナ内)、(4) `footprints_organize_cli`(最終整理、ホスト側、クォータ中断時以外は毎回実行)の順で**複数のCLIを合成呼び出し**する(`Makefile`の`notebook`ターゲット参照)。`notebook_ingest.md`・`footprints_organize.md`・`select_book.md`は、この合成フローの中での自分の役割(複数回呼ばれうること、呼び出され方の違い)を明記する。独立したシーケンス図を3つ作るか、`notebook_ingest.md`に合成フロー全体図を1つ追加するかは実装時に既存ドキュメント(`docs/workflow.md`のMermaid図)との重複を避けつつ判断する。

## 対象読み取りファイル(正確性のため、推測せず実コードを読む)

- `src/python/cli/*.py`(引数定義)
- `src/python/controllers/*.py`(呼び出し順・表示内容)
- `src/python/services/*.py`(ビジネスロジック、外部プロセス呼び出し箇所)
- `Makefile`(各コマンドの実行環境・組み合わせ方)

## Skill 1: ドキュメント不整合チェック(`.claude/skills/docs-consistency-check/`)

- `docs/`全体を対象に、以下を確認する:
  - 本文中で言及されているファイルパス・コマンド名が実際に存在するか
  - `docs/glossary.md`の用語と各ドキュメントの表記揺れが無いか
  - Markdownの内部リンク(相対パス)が実際に解決するか
  - `docs/design/README.md`の一覧と実際の`cli/*.py`・`docs/design/*.md`の対応が崩れていないか(新しいCLIが追加/削除されたのに一覧が更新されていない等)
- レビューのみ(実装はしない)。指摘はファイル:該当箇所・問題点・修正案をセットで報告する。

## Skill 2: 設計書/実装整合性チェック(`.claude/skills/design-impl-check/`)

- `docs/design/*.md`・`docs/sequence/*.md`の内容を、対応する`cli/`・`controllers/`・`services/`の実装と突き合わせる:
  - 設計書に書かれた引数名・デフォルト値が`argparse`定義と一致しているか
  - シーケンス図の呼び出し順が実際のコードの呼び出し順と一致しているか
  - 新しいCLI/引数が実装に追加されたのに、対応する設計書・シーケンス図が更新されていないか
- `docs-consistency-check`との違い: こちらは「設計書/シーケンス図 vs 実装」のペアに特化し、`docs-consistency-check`は「`docs/`全体の内部一貫性」を見る(スコープを分け、重複させない)。

## 作業順序

1. `cli/*.py`・対応する`controllers/*.py`・`services/*.py`・`Makefile`を読み、6CLI分の呼び出しフローを正確に把握する。
2. `docs/design/<cli名>.md` ×6、`docs/sequence/<cli名>.md` ×6、`docs/design/README.md`を作成する。
3. `CLAUDE.md`の永続的ドキュメント分類・`docs/repository-structure.md`のツリーに新設ディレクトリを反映する。
4. `docs-consistency-check`・`design-impl-check`の2 Skillを作成する。
5. `make test`で既存の挙動に影響が無いことを確認する(ドキュメントのみの変更)。
