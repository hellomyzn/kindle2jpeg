# 設計

## 1. インターフェース(Protocol)導入

- `typing.Protocol`を使う(`abc.ABC`は使わない)。理由: 既存のDI方式(`repo or RealRepo()`、コンストラクタでNone許容)はダックタイピング前提で、テストも`MagicMock`で代替している。`ABC`による継承強制は既存のテスト資産・DIパターンに対して過剰。`Protocol`は構造的型付けなので、既存の`MagicMock`ベースのテストを一切変更せずに型ヒントだけ導入できる。
- 配置場所: 各repositoryファイル自身にPort用のProtocolクラスを定義する(例: `notebooklm_cli_repository.py`内に`NotebooklmCliPort(Protocol)`を追加)。`repositories/ports.py`のような集約ファイルは作らない(実装の近くに置いたほうが「この具象はこのPortを満たす」という対応が読みやすく、本プロジェクトの「ファイル単位で完結させる」既存スタイルに合う)。
- サービス側(`services/notebook_ingest_service.py`・`services/footprints_organize_service.py`)のコンストラクタ引数の型ヒントを、具象クラス(`NotebooklmCliRepository | None`等)からPort(`NotebooklmCliPort | None`)に変更する。デフォルト生成(`or NotebooklmCliRepository(...)`)はそのまま具象クラスを使う。
- 対象外: `screenshot_repository.py`等のファイルシステム直アクセス系repositoryは、差し替え対象が存在しない(テストはmonkeypatchで十分)ため、Protocol化しない。

## 2. CLAUDE.md / CLAUDE.local.md / Skills運用方針

- **サブディレクトリCLAUDE.mdの採用基準**: 以下の両方を満たす場合のみ追加する。
  1. そのサブディレクトリで作業する際にAIエージェントが知っておくべき規約が、`docs/`の恒久ドキュメントに書かれているだけでは見落とされやすい(ディレクトリ単体で見た時に文脈が無いと分かりにくい)。
  2. その規約が`docs/development-guidelines.md`と重複せず、むしろそこからの抜粋・要約で済む。
  - 現状判定: `src/scpt/`はファイル1本のみで規約もdocs/development-guidelines.mdに既述、`src/python/`も同様にdocs側へ一元化済みのため、**現時点ではサブディレクトリCLAUDE.mdは追加しない**。将来、例えば`src/python/repositories/`配下だけ特有の注意点(秘匿情報の扱い等)が増えてきたら、そのタイミングで追加する。
- **CLAUDE.local.md**: `.gitignore`に追加し、個人の作業スタイル(コミット言語、コメント方針等)を書く雛形を作成する。内容は本人が後から埋める前提(ここでは架空の個人設定を捏造しない)。
- **Skills**: `.claude/skills/<name>/SKILL.md`形式(現行形式)で、繰り返し発生する定型作業から追加していく。第一弾として、3.のテスト方針に沿った「テスト生成Skill」を作成する(グローバルSkill一覧に同等のものが無いことを確認済み)。

## 3. テスト方針強化(正常系・異常系・境界値 + カバレッジ80%)

- `pytest-cov`を導入する(`pyproject.toml`に`[tool.coverage.run]`を追加)。
- `omit`設定で、既存の「テストしない」方針に合致する箇所を明示的に除外する:
  - `*/cli/*`(薄すぎるため`--help`の手動確認で足りる、と既存方針に明記済み)
  - `*/tests/*`(テストコード自体)
  - 他に「外部CLIの終了コードをそのまま信頼するだけの箇所」に該当する部分がないか、カバレッジ計測後に個別確認する。
- `Makefile`の`test`ターゲットに`--cov=src/python --cov-report=term-missing --cov-fail-under=80`を追加し、80%を割ったらCIならぬ`make test`自体が失敗するようにする(個人開発でも退行に気づけるように)。
- 既存コードに対し、`omit`後の対象モジュールのうちカバレッジ80%未満のものへ、以下の方針でテストを追加する:
  - リポジトリ層でファイルシステム直操作のみのもの(`screenshot_repository.py`・`done_repository.py`・`pdf_repository.py`・`prompt_repository.py`・`footprints_status_repository.py`)は、既存の`tests/unit/test_pdf_repository.py`等と同様に`tmp_path`+`monkeypatch`で実ファイルを使った純粋なユニットテストを追加する(モック不要方針を踏襲)。
  - サービス層でテストが薄い/無いもの(`pdf_build_service.py`・`status_service.py`・`chapter_template_service.py`・`book_selection_service.py`・`footprints_organize_service.py`の未カバー分岐)は、`tests/service/`にリポジトリをモックしたテストを追加する。
  - `logging_setup.py`はログハンドラ構成の検証(ファイル/コンソールへの出力先・レベル)をユニットテストで追加する。
  - 各テストファイルで、正常系(最低2ケース)・異常系(最低2ケース、例外発生時の挙動)・境界値(該当する場合最低1ケース、例: 空リスト・空文字列・ch00/ch99のような境界的な入力)を意識してケースを揃える。既存テストで既にこの3観点を満たしている箇所は追加不要。
- 実データ(footprintsヴォルト)に触れるテストは引き続き書かない。`FOOTPRINTS_ROOT`は必ずテスト用一時ディレクトリに向ける既存ルールを維持する。

## 作業順序

1. Protocol導入(1.) → 既存テストが通ることを確認。
2. `pytest-cov`導入・`omit`設定・現状カバレッジの詳細把握(3.)。
3. 不足テストの追加(3.) → カバレッジ80%以上を達成。
4. `docs/development-guidelines.md`へ1.〜3.の方針を追記(2.のCLAUDE.md判断も含む)。
5. `CLAUDE.local.md`雛形・`.gitignore`追記(2.)。
6. テスト生成Skill新設(2.)。
7. `make test`相当の実行で最終確認。
