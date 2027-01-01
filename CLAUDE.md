# CLAUDE.md (プロジェクトメモリ)

## 概要

本プロジェクトは、Kindle本のスクリーンショット取得から、章ごとのPDF化、NotebookLM(Gemini Notebook)への取り込み、要約・Audio Overview生成、任意フォルダへの保存までを自動化する**個人用パイプラインツール**です。
開発を進めるうえで遵守すべき標準ルールをここに定義します。

- **技術スタック**: AppleScript(スクリーンショット取得・`src/scpt/`) + Python 3.9/3.12(クリーンアーキテクチャ構成・`src/python/`) + Docker(NotebookLM/Claude CLI実行環境)。DBは使わずファイルシステム(`00_screenshot/`〜`02_done/`・footprintsヴォルト)が永続化先。詳細は[architecture.md](./docs/dev/architecture.md)参照。

### よく使う開発コマンド

| コマンド | 内容 |
|---|---|
| `make template book="<本名>"` | 章分けテンプレート作成 |
| `make pdf book="<本名>"` | 承認済み画像から章PDFを作成 |
| `make notebook book="<本名>"` | NotebookLMへの投入〜要約・Audio生成〜footprints整理までの一連処理 |
| `make status` | 各ステージ・footprints連携の進捗表示 |
| `make test` | pytest実行(カバレッジ80%未満で失敗) |
| `make lint` / `make format` / `make format-check` | ruffによるlint/整形/整形チェック |
| `make check` | lint+format-check+testをまとめて実行 |

CLIごとの引数・依存関係は[docs/design/](./docs/design/README.md)、テスト方針・Git規約等は[development-guidelines.md](./docs/dev/development-guidelines.md)を参照。

## プロジェクト構造

### ドキュメントの分類

#### 1. 永続的ドキュメント（`docs/`）

パイプライン全体の「**何を作るか**」「**どう作るか**」を定義する恒久的なドキュメント。
基本方針が変わらない限り更新しません。「何を作るか・どう使うか」(プロダクト・利用者向け)とCLIごとの設計書・シーケンス図は`docs/`直下、アーキテクチャ・リポジトリ構成・規約等の開発者向け文書は`docs/dev/`配下に分ける(2026-12-31、2027-01-01にdesign/sequenceをdocs/dev/配下からdocs/直下へ移動)。

**`docs/`直下(プロダクト・利用者向け + CLI設計書)**

- **product-requirements.md** - プロダクト要求定義書
  - 目的・動機、やりたいこと一覧、成功の定義、制約(無料・個人利用)
- **workflow.md** - 運用ワークフロー
  - 初めて触る人向けに「いつ・誰が・何をするか」をMermaidの図でまとめた操作フロー(`dev/architecture.md`の技術構成図とは別物。こちらは利用者目線の手順書)
- **glossary.md** - 用語集
  - NotebookLM / Audio Overview / notebooklm-py など、本プロジェクト特有の用語定義
- **design/** - CLI設計書(CLIごとのAPI仕様書)
  - CLIごとの概要・引数一覧・依存関係(`design/README.md`に全CLI一覧)。architecture.md/workflow.mdとは別物で、実装レベルの詳細(Issue #13)
- **sequence/** - シーケンス図
  - CLIごとの処理フロー(cli→controller→service→repository→外部プロセス)をMermaidで記載(Issue #13)

**`docs/dev/`配下(開発者向け技術ドキュメント)**

- **architecture.md** - 技術仕様書
  - パイプライン構成図、各ステージの技術選定、技術的制約・リスク
- **repository-structure.md** - リポジトリ構造定義書
  - フォルダ・ファイル構成、ファイル配置ルール
- **development-guidelines.md** - 開発ガイドライン
  - コーディング規約(AppleScript/Python混在)、命名規則、Git規約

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
4. `main`から`feature/[YYYYMMDD]-[作業タイトル]`ブランチを作成する(steeringディレクトリ名とブランチ名を一致させ、追跡しやすくする。ブランチ運用の詳細は[development-guidelines.md](./docs/dev/development-guidelines.md)「Git規約」参照。`develop`は廃止し`main`/`feature`の2ブランチ運用とする、2026-12-31)
5. `tasklist.md` に基づいて実装・検証を進める(コミットは小さく区切り、1コミット=1変更の粒度を保つ)
6. 実装完了後、`feature/[YYYYMMDD]-[作業タイトル]` → `main`へのPull Requestを作成する
7. 実装したエージェントとは別のエージェント(fork不可。独立した視点を保つため新規セッションで起動する)で`.claude/skills/pr-review/SKILL.md`(`/pr-review`)を実行し、PRをレビューする
8. レビューの指摘に対応し、問題が無くなった時点で`main`にマージする。`main`へのマージはユーザー自身が判断・実行する(都度確認する。AIが自動でマージしない)

上記4・6のブランチ作成・PR作成は、このワークフロー自体が事前承認された標準プロセスであるため、都度確認を挟まずに進めてよい。ただし`main`ブランチへのマージ・push、および`force push`等の破壊的操作は、本ルールでは事前承認されない(都度確認する)。

**軽量な例外(ブランチ・PR不要なケース)**: コード・永続ドキュメント(`docs/`)の変更を一切伴わない、`.steering/`配下の記録更新のみ(例: マージ済みPRの`tasklist.md`に事後チェックを付ける等)は、上記1〜8のフル手順(ブランチ作成・PR作成・レビュー)を省略してよい。ただし`main`への直接コミットになるため、都度ユーザーに確認してから行う(上記の「`main`への直接コミット・pushは都度確認する」という原則自体は変えない。省略できるのはブランチ・PRの手順のみ)。コード変更や`docs/`の恒久的な方針変更を伴う場合はこの例外を適用せず、通常のフル手順に従う。

### 作業中に失敗・問題が発生したとき

対象の作業ディレクトリ(`.steering/[YYYYMMDD]-[作業タイトル]/`)に以下を記録する。
過去の失敗・判断の経緯を後から追えるようにするためのログであり、省略しない。

1. `blockers.md` に、発生した問題・症状・調査で分かった根本原因を記録する(ファイルが無ければ新規作成)
2. その問題への対応として下した決断を `decisions.md` に記録する(決定日・背景・検討した選択肢・採用理由を含める。既存の形式は他の`.steering/*/decisions.md`を参照)
3. `blockers.md`と`decisions.md`は相互に`[[ファイル名なしの短い参照]]`等で関連付けて、後から経緯を追えるようにする
4. 対応が`Makefile`やパイプラインスクリプトの恒久的な挙動変更を伴う場合は、変更後に実機で簡単な動作確認を行ってから記録を完了とする

### 指示範囲外への波及リスクとAI出力のレビュー原則

AIは指示された範囲内では正確に処理を実行する一方、指示されていない別モジュールへの波及までは自動でカバーしきれない(対象モジュール単体のテストが通過していても、呼び出し元のシグネチャ変更で統合時に壊れうる)。AIが変更したコード(自分自身の変更・subagentへの委譲結果の両方を含む)は鵜呑みにせず、必ず差分を確認し、影響範囲や変更の妥当性をレビューする。

PRのレビュー観点・手順(10項目チェックリスト、「AIを一次フィルタとして使う分業体制」の考え方等)は`.claude/skills/pr-review/SKILL.md`に集約した(重複管理を避けるため、ここには転記しない)。レビューで見つかった不整合への対応として下したルール変更は、本ファイル・`docs/`・`pr-review` Skillのうち適切な場所に反映し、再発防止を定着させる。

## 注意事項

- `notebooklm-py` は非公式ライブラリであり、Googleの内部APIの仕様変更により予告なく動作しなくなる可能性がある。この依存は`docs/dev/architecture.md`の既知リスクとして明記し続けること。
- 本ツールは個人利用(非営利・非商用)限定。README.md記載のライセンス方針を変更しないこと。
- **外部API・サービスの料金/レート制限の把握**: 新しい外部API・CLI・ライブラリ(課金が発生しうるもの、クォータ/レート制限があるもの)を導入・変更する際は、事前にそのレート制限・クォータ・料金ルールを調べ、**無料枠の範囲内で完結できることを確認してから**採用する(`docs/product-requirements.md`の「無料で完結すること」という制約を満たすため)。調べた制限値・料金体系は`docs/dev/architecture.md`の「技術的制約・既知のリスク」に記録し、実装側(タイムアウト・リトライ上限・`--max-budget-usd`のような予算上限フラグ等)にも反映する。
- `.steering/`のディレクトリ名は日付と作業タイトルで明確に識別できるようにする。
- 永続的ドキュメント(`docs/`)と作業単位のドキュメント(`.steering/`)を混同しない。
- 既存CLIの引数・標準出力フォーマット・終了コードを変更する場合は、`Makefile`・他のCLI(`select_book_cli`の出力を`$$()`で受け取る等)・READMEのオプション表など呼び出し元への影響を確認してから変更する(`docs/design/`配下の該当する設計書も合わせて更新する)。
