# 要求内容

## 背景

コードレビュー観点の雑談の中で、ユーザーから以下3点の要望が出た。

1. コード品質向上のため、外部依存の境界に「インターフェース」を追加したい。
2. AIエージェント(Claude Code)の運用方法として、`CLAUDE.md`をサブディレクトリにも必要に応じて積極的に追加し、個人設定用の`CLAUDE.local.md`やSkills(カスタムスラッシュコマンド)も積極的に活用したい。この運用方針自体をドキュメント化してほしい。
3. テストに正常系・異常系・境界値テストを揃え、カバレッジ80%以上を満たしたい。これも今後の開発で使えるようにドキュメント化してほしい。

## やりたいこと

### 1. インターフェース導入

- 対象は全repositoryではなく、外部依存(非公式ライブラリ`notebooklm-py`経由の`notebooklm` CLI、`claude -p`)をラップする境界のみに絞る: `repositories/notebooklm_cli_repository.py`・`repositories/claude_cli_repository.py`。
  - 理由: この2つは「将来壊れる可能性が高い外部依存」であり(`docs/architecture.md`記載の既知リスク)、`typing.Protocol`で境界を明示すると差し替え・モック化の意図が伝わりやすい。他のrepositoryは実装が1つしかなく、テストも既存のmonkeypatch/MagicMockで十分に回っているため、一律追加はしない(過度な抽象化を避ける既存方針を維持)。
- `services/notebook_ingest_service.py`・`services/footprints_organize_service.py`の型ヒントを、具象クラスではなくProtocolに向ける。

### 2. CLAUDE.md / CLAUDE.local.md / Skills運用方針

- サブディレクトリへの`CLAUDE.md`追加は「必要であれば」行う。本リポジトリの現状(`src/scpt/`はファイル1本、`src/python/`の規約は`docs/development-guidelines.md`に一元化済み)を踏まえ、現時点では追加不要と判断(重複ドキュメントによる方針の二重管理を避けるため)。この判断と「今後必要になったら追加する」方針自体をドキュメント化する。
- `CLAUDE.local.md`(Git管理対象外、個人の作業スタイル用)の運用を開始する。`.gitignore`に追加し、雛形ファイルを作成する。
- プロジェクト固有のSkills(`.claude/skills/`)を、繰り返し発生する定型作業向けに積極的に作成する方針とする。第一弾として、本プロジェクトのテスト方針(下記3.)に沿ったテスト生成Skillを作成する。

### 3. テスト方針の強化(正常系・異常系・境界値 + カバレッジ80%以上)

- 既存のテスト方針(`docs/development-guidelines.md`の「テスト方針」セクション、unit/service分割)に以下を追加する:
  - 新規にテストを書く際は、正常系(2ケース以上)・異常系(例外系、2ケース以上)・境界値(該当する場合1ケース以上)を揃える。
  - カバレッジ80%以上を維持する。ただし既存の「テストしない」対象(`cli/*.py`、curses UI、外部CLI終了コードを信頼するだけの箇所)はカバレッジ計測から除外し、実質的にテスト対象となるrepositories/servicesで80%以上を満たす。
- 現状(本作業着手時点)のカバレッジ: 64%(`pytest-cov`導入済み、`cli/*`等除外前の生数値)。80%未達の主な箇所: `done_repository.py`(28%)、`pdf_repository.py`(54%)、`prompt_repository.py`(45%)、`footprints_organize_service.py`(65%)、`notebooklm_cli_repository.py`(73%)、`footprints_repository.py`(75%)、および0%の`screenshot_repository.py`・`footprints_status_repository.py`・`pdf_build_service.py`・`status_service.py`・`chapter_template_service.py`・`book_selection_service.py`・`logging_setup.py`。
- 既存の「テストしない」方針(`cli/*.py`、curses UIループ、外部CLI終了コード信頼箇所)は変更しない。これらは`pyproject.toml`の`[tool.coverage.run] omit`で明示的に除外し、「意図して測らない」ことをコード上でも分かるようにする。

## 成功の定義

- `notebooklm_cli_repository.py`・`claude_cli_repository.py`にProtocolが定義され、対応するサービス層の型ヒントが切り替わっている。既存テスト(`make test`)が全て通る。
- `docs/development-guidelines.md`に、インターフェース方針・CLAUDE.md運用方針・テスト方針(正常系/異常系/境界値+カバレッジ80%)が追記されている。
- `CLAUDE.local.md`が`.gitignore`に追加され、雛形が作成されている。
- `.claude/skills/`配下にテスト生成用Skillが追加されている。
- `pytest-cov`導入済みで、`omit`設定後の実質対象範囲でカバレッジ80%以上を達成している。
- `make test`(カバレッジ込み)が実機で成功することを確認済み。
