# 開発ガイドライン

## コーディング規約

### AppleScript (`src/scpt/kindle2jpeg.scpt`)

- 既存コードのスタイルを踏襲する: 変数は`camelCase`、エラーは`try`/`on error`で捕捉し`display dialog`でユーザーに通知する。
- 既存の引数パース方式(`-b/--book`, `-p/--pages`, `-h/--help`)を変更する場合は、READMEのオプション表も必ず同時に更新する。
- 保存先パス・ウィンドウ位置/サイズ等の設定値は、リポジトリ直下の`.env`(Git管理対象外。Pythonパイプラインと共用する単一ファイル)で上書き可能にしてある([GitHub Issue #1](https://github.com/hellomyzn/kindle2jpeg/issues/1))。`do shell script`で`.env`をsourceして`system attribute`ではなく`echo`経由で値を1回の呼び出しでまとめて取得し、空の場合はスクリプト内のデフォルト値にフォールバックする方式(`set -a && { [ -f .env ] && source .env; } 2>/dev/null; echo "..."`)。新しい設定値を追加する際はこのパターンと`.env.example`を両方更新すること。
- `src/scpt/kindle2jpeg.scpt`から見たリポジトリルートは2階層上(`dirname`を2回)。`path to me`から求めているため、ファイルを移動する際はこの計算式も合わせて更新すること。

### Python (`src/python/`配下、クリーンアーキテクチャ構成)

2026-12-31のレイヤードアーキテクチャ移行以降、パイプラインスクリプトは単一ファイルの寄せ集め(`pipeline/*.py`)ではなく、`src/`配下に**クリーンアーキテクチャ**(`cli/` → `controllers/` → `services/` → `repositories/`、横断的に`models/`・`common/`)で構成する。本ルールが従来の「過度な抽象化は避ける」方針からの意図的な転換である経緯は[.steering/20261231-pipeline-layered-refactor/design.md](../../.steering/20261231-pipeline-layered-refactor/design.md)を参照(`make notebook`が状態・冪等性チェック・クォータ由来の再開を持つ複雑なフローに育ち、重複ロジックの温床になっていたため)。

- **レイヤーの責務**:
  - `cli/`: `argparse`の定義と`main()`のみ。パースした引数を対応する`controllers/`の1メソッドへそのまま渡し、戻り値(終了コード)を`SystemExit`する。業務ロジックは一切書かない。Makefileの各コマンドと1:1対応する(フェーズ分けではなくコマンド単位でフラットに並べる)。
  - `controllers/`: `cli/`から渡された引数を受け取り、`services/`を呼び出し、結果(DTO)を元に何を標準出力へ表示するか・どの終了コードを返すかを決める。
  - `services/`: ビジネスロジック本体。リポジトリをコンストラクタ注入で受け取る(`def __init__(self, repo=None): self._repo = repo or RealRepo()`、DIフレームワークは使わない)。長時間処理(Audio生成の進捗表示等)のリアルタイムなログ出力は、このレイヤーがロガー経由で直接行ってよい(controllerが事後にまとめて表示するのではない)。
  - `repositories/`: データアクセス・外部プロセス呼び出し(ファイルシステム、`notebooklm`/`claude` CLIのsubprocess、footprintsヴォルト)の境界。
  - `models/`: DTO(`dataclass`)。どのレイヤーからも参照可。
- 新しいレイヤー要素が必要な場合(例: 新しい外部システムとの連携)は、既存の4層+DTOのいずれかに当てはめて追加する。レイヤーをまたいだ直接呼び出し(例: `cli/`から`services/`を直接呼ぶ)は行わない。
- **外部依存境界のインターフェース化(`typing.Protocol`)**: `notebooklm-py`(非公式ライブラリ)経由の`notebooklm` CLI・`claude -p`のように「将来の仕様変更で予告なく壊れうる」外部依存をラップするrepository(`repositories/notebooklm_cli_repository.py`の`NotebooklmCliPort`、`repositories/claude_cli_repository.py`の`ClaudeCliPort`)には、同じファイル内に`typing.Protocol`でPortを定義し、サービス層のコンストラクタ引数の型ヒントは具象クラスではなくPort型に向ける(`abc.ABC`は使わない。既存のDI方式が`repo or RealRepo()`というダックタイピング前提で、テストも`MagicMock`で代替しているため、継承を強制しないPortの方が整合する)。
  - 一律の適用はしない: ファイルシステムに直接アクセスするだけのrepository(`screenshot_repository.py`等)は実装が1つしかなく差し替え対象も無いため、Protocol化しない(過度な抽象化を避ける既存方針を優先)。インターフェースを増やす際は「この依存は将来壊れうるか」「テストでの差し替え・モック化の意図を明示する価値があるか」を基準に判断する。
- 標準ライブラリ + 最小限の依存(`img2pdf`, `notebooklm-py`, `pypdf`, `pyyaml`等)に留める。
- CLIスクリプトは`argparse`で引数を定義し、`kindle2jpeg.scpt`と同様に `-h/--help` を提供する。
- ホスト実行は`python3 -m cli.<name>_cli`(例: `python3 -m cli.status_cli`)、コンテナ内も同様の呼び出し規約に揃える(`pipeline/x.py`のような相対パス実行はしない)。`PYTHONPATH`はMakefile(`export PYTHONPATH := $(PWD)/src/python`)と`infra/Dockerfile`(`ENV PYTHONPATH=/workspace/src/python`)の両方で解決する。
- Python 3.9(ホスト)/3.12(コンテナ)の両対応のため、`X | None`等のPEP 604構文を使うファイルには`from __future__ import annotations`を付ける。
- Google認証情報・トークンの類は**絶対にリポジトリにコミットしない**(`.gitignore`で除外、認証情報は`~/.notebooklm`等のホームディレクトリ配下に保存)。

## インフラ(コンテナ実行環境)

- コンテナイメージの定義(`Dockerfile`)は`infra/`配下に置く。ビルドコンテキストはリポジトリルート(`.`)のまま、`-f infra/Dockerfile`で参照する。
- コンテナの起動・ボリュームマウント定義は、リポジトリ直下の`docker-compose.yml`に集約する(Docker Composeの慣例に合わせ、Dockerfileとは別にルート直下へ置く)。Makefileの各ターゲットは個別の`docker run`フラグを持たず、`docker compose run --rm app <コマンド>`を呼ぶだけにする。
- マウントするボリューム(`~/.notebooklm-kindle2jpeg`、footprintsヴォルト等)はコマンドによらず`docker-compose.yml`側に固定で定義する(コマンドごとに必要な分だけ出し分けない)。未使用のマウントが存在しても実害はないため、複雑さより一貫性を優先する。

## 設定管理(`.env`)

- 環境ごとに変わりうる・チューニングしうる値(`FOOTPRINTS_ROOT`, `AUDIO_TIMEOUT_SECONDS`等)はリポジトリ直下の`.env`(Git管理対象外)で管理する。コミット対象のテンプレートは`.env.example`。この`.env`はkindle2jpeg.scpt(AppleScript)の設定とも共用する単一ファイルであり、Python用に別ファイルを持たない。
- 計算済みパス・プロトコル上の定数(`REPO_ROOT`, `EXIT_OK`等、`__file__`から計算する値やドメイン固定の命名規則)は`.env`に置かず、`common/config.py`にPythonの定数として直接書く。
- 優先順位: 実際のシェル環境変数 > `.env`の値 > `common/config.py`内のフォールバックデフォルト値。
- 外部ライブラリ(`python-dotenv`等)は使わず、標準ライブラリのみの素朴な`.env`パーサーで足りる(`KEY=VALUE`形式、`#`コメント・空行は無視)。
- `FOOTPRINTS_ROOT`は特に、テスト実行時に実際のObsidianヴォルト(ユーザーの実データ)を誤って書き換える事故を防ぐため、環境変数での上書きを必須とする(過去の事故の経緯: [.steering/20261230-notebooklm-ingest-pipeline/decisions.md](../../.steering/20261230-notebooklm-ingest-pipeline/decisions.md))。footprintsヴォルトへの書き込みを伴う変更を検証する際は、`FOOTPRINTS_ROOT`をスクラッチ用ヴォルトのコピーに向けてから行い、実ヴォルトでの確認は最後にする。

## テスト方針

- 配置: `src/python/tests/`(`unit/`と`service/`に分割)。設定はリポジトリルートの`pyproject.toml`(`[tool.pytest.ini_options]`、`testpaths = ["src/python/tests"]`、`pythonpath = ["src/python"]`)。実行は`make test`(`python3 -m pytest --cov --cov-report=term-missing`)。ホストに`pytest`に加えて`pytest-cov`が必要(`pip install pytest pytest-cov`。コンテナ側のテスト実行は現状想定していない)。
- **カバレッジ基準**: `pyproject.toml`の`[tool.coverage.report] fail_under = 80`により、カバレッジ80%未満だと`make test`自体が失敗する。`[tool.coverage.run] omit`で`cli/*`・`tests/*`を計測対象から除外している(下記「テストしない」対象と整合させるため)。新しいrepository/service/controllerを追加した際にこの基準を割る場合は、計測除外(既存の「テストしない」基準に本当に合致する場合のみ)かテスト追加のどちらかで対応し、`fail_under`は下げない。
- **新規テストのケース設計**: 新しくテストファイルを書く・既存ファイルに追加する際は、正常系(最低2ケース)・異常系(例外系、最低2ケース。`None`や想定外の型を渡した場合も含める)・境界値(該当する場合最低1ケース。例: 空リスト/空文字列、`ch00`/`ch99`のような境界的な入力)を意識して揃える。既存テストで3観点を既に満たしている場合は無理に追加しなくてよい。分岐が多い関数をAI(`/write-tests`)に依頼する際は、網羅してほしい具体的なケースを3観点ごとに列挙すると抜け漏れが減る(`.claude/skills/write-tests/SKILL.md`参照)。
- **ユニットテスト(`unit/`)**: モック不要な純粋関数・クラスを対象にする。特に、実データ(footprintsヴォルト等)を直接書き換えるロジック(`models/task_document.py`の`TaskDocument`/`build_task_draft_text()`等)は、ファイルI/Oを持たない純粋なテキスト操作として切り出し、**実データに触れる前に**ユニットテストで固める(最優先)。
- **サービス層テスト(`service/`)**: リポジトリをモックし、分岐(冪等性スキップ、エラー伝播、クォータ超過時の打ち切り等)を検証する。
- **テストしない**: `cli/*.py`(薄すぎるため、`--help`が壊れていないかの手動確認で足りる)、OS/ターミナル固有のUIループ(`select_book_cli.py`のcurses部分)、外部CLIの終了コードをそのまま信頼するだけの箇所。
- 実データ・実クォータを伴う最終確認(NotebookLM呼び出し、footprints実ヴォルトへの書き込み)は、ユニットテスト→モックテスト→使い捨てデータでの実機確認→実データ、の順で段階的に行う。

## ログ設計ルール

パイプラインの各サービス(`src/python/services/*.py`)は、バグ発生時にAI(Claude Code)が後から原因調査できるよう、標準ライブラリの`logging`(`common/logging_setup.py`の`setup_logging()`)でコンソール表示とログファイルを使い分ける。

- **保存場所**: `src/python/data/logs/<本名>/<YYYYMMDD_HHMMSS>.log`(`src/python/data/kindle-screenshots/`と同様にGit管理対象外。`.gitignore`参照)。`make notebook`の1回の実行につき1ファイルを生成し、`notebook_ingest_cli`(コンテナ内)・`footprints_organize_cli`(ホスト側)の両方が同じファイルに追記する(1回の実行を1つの時系列ログとして追えるようにするため)。
- **レベルの使い分け**:
  - `INFO`: 章ごとの進捗(開始・スキップ・完了・失敗)、全体のサマリ。**コンソール + ログファイル**の両方に出す。
  - `DEBUG`: 実行した`notebooklm`/`claude -p`コマンドの内容、終了コード、実行時間、stdout/stderr全文。**ログファイルのみ**(コンソールには出さず、要点だけを見やすくする)。
  - `WARNING`/`ERROR`: クォータ超過・想定外の失敗。コンソール + ログファイルの両方に出す。
- **フォーマット**(ログファイル): `YYYY-MM-DD HH:MM:SS LEVEL  [ロガー名] メッセージ`
- **進捗の表示**: Audio Overview生成(1章あたり最大20分程度)はメインスレッドをブロックしない専用ワーカースレッドで処理するため(下記「並列化」参照)、`\r`で1行を上書きするステータスバー表示は廃止した(別スレッドの通常ログと同じ端末行を取り合うと表示が壊れるため)。開始・完了のタイミングでINFOログを出すのみに簡略化している。
- **ローテーション**: 自動削除・自動ローテーションは行わない(個人利用の小規模ツールのため、溜まってきたら手動で削除する運用)。

## 並列化の方針(Audio Overview生成)

`notebook_ingest_service.py`は、要約生成(メインスレッド、章ごとに逐次)とAudio Overview生成(専用ワーカースレッド、`queue.Queue`経由で1件ずつ)を分離している(Issue #5)。

- 1ノートブックにつき同時に実行できるAudio Overview生成は1件までであることを実機で確認済み(2件同時に`generate audio`すると2件目は`RateLimitError`になり、`--retry`付きでも解消しない)。そのため「真の並列」ではなく、Audio生成の待機中に次の章の要約生成を進める**パイプライン構成**にしている。
- `.notebook_id`/`.author`/`.sources/*.id`キャッシュファイルへの書き込みは**メインスレッドのみ**が行う。Audioワーカーには解決済みのsource_idだけをAudioJob(`models/audio_job.py`)として渡し、2スレッドが同じキャッシュファイルへ同時書き込みする競合を避ける。
- Audioのダウンロードは`notebooklm download audio --artifact <task_id>`で明示的にartifact IDを指定する(`generate audio`が返すtask_idはそのままartifact_idとして使える仕様)。「最新のAudio」を取得する`--latest`(デフォルト)ではなく、確実にその章のものを取得するため。
- クォータ/レート制限はどちらのスレッドでも検知しうる。検知した側が共有の`threading.Event`を立て、メインスレッドは以降の章の処理を打ち切り、ワーカーはキューに残っている未処理分を生成せずに読み捨てて終了する。
- ワーカースレッド内の例外は(想定内のQuotaExceeded/CalledProcessErrorに加えて)`Exception`全体を捕捉し、必ずその章の結果をFAILEDとして記録する。これを怠ると、スレッドが黙って落ちた章の結果が永久に欠落し、`ingest()`の最後でKeyErrorになる(実装時に実際に踏んだ不具合)。
- 新しいサービスを追加する際は、`print()`で直接標準出力に書くのではなく、`setup_logging(name, log_file)`を踏襲すること。

## 例外処理の方針

既存コードの実際の使い分け(`models/exceptions.py`、各repository/service)を明文化したもの。「全ての例外をカスタム例外でラップする」方式は採らない。

- **カスタム例外(`models/exceptions.py`に集約)**: 呼び出し元(主に`services/`)が種類を見分けて分岐する必要があるドメイン固有の条件にのみ定義する。現状: `QuotaExceeded`(クォータ/レート制限)、`NotebookNotFound`(キャッシュ済みnotebook_idが外部要因で消失)。新しいカスタム例外を追加する基準も同様に「呼び出し元が分岐するために種類を区別する必要があるか」とする。
- **標準ライブラリの例外**: 分岐の必要がない単純な入力エラー・外部プロセス失敗は、無理にラップせずそのまま使う(例: 不正な引数に`ValueError`、ファイル不在に`FileNotFoundError`、外部CLIの非ゼロ終了に`subprocess.CalledProcessError`)。
- **`AssertionError`**: 「呼び出し元のバグでしか起こり得ない」防御的チェック専用(例: ch00/ch99をNotebookLM投入処理に渡そうとした場合)。実行時に正常系として起こりうるエラーハンドリングには使わない。
- **層ごとの責務**: `repositories/`が例外を送出し、`services/`がキャッチして結果DTO(`GenerationResult`の`ChapterStatus.FAILED`等)に変換する。`controllers/`は例外を一切キャッチしない(DTOの内容だけを見て表示・終了コードを決める)。想定外の例外は`controllers/`・`cli/`まで素通りしてトレースバックで落ちてよい(個人利用CLIのため、top-levelでの握りつぶしはしない)。

## 命名規則

### コード識別子(Python)

PEP8に準拠する(既存コード全体で一貫している実際の慣習を明文化したもの)。

- 変数・関数・メソッド名: `snake_case`(例: `book_dir`, `has_pending`, `target_chapters`)
- クラス名: `PascalCase`(例: `ScreenshotRepository`, `NotebookIngestService`)
- モジュールレベル定数: `UPPER_SNAKE_CASE`(例: `SCREENSHOT_ROOT`, `QUOTA_ERROR_PATTERNS`)
- bool値を返すメソッド/関数は`is_`/`has_`接頭辞を付ける(例: `is_excluded_chapter()`, `has_pending()`)
- レイヤー内部でのみ使う非公開メソッドは先頭に`_`を付ける(例: `_run()`, `_parse_organize_results()`)。外部依存境界の`Protocol`(`NotebooklmCliPort`等)には、この`_`付きメソッドは含めない(公開APIのみをPortの対象とする)。

### ドメイン固有の命名

- 章名: `ch00`〜`ch10`・`ch99`(前付け・索引奥付はそれぞれch00/ch99で固定、`EXCLUDED_CHAPTERS`として要約・Audio化の対象外)。1章が30枚を超える場合は`chNN-0`, `chNN-1`, ... のように分割する。
- 章ごとのPDFファイル名: `<本名>_<章名>.pdf`(例: `本名_ch01.pdf`)
- Audio Overview出力ファイル名: `<本名>_<章名>_audio.m4a`
- 要約の生MD(footprints未整理時)ファイル名: `<本名>_<章名>_raw.md`

## リファクタリング方針

- 構造・可読性だけでなく、パフォーマンスの観点(不要なファイルI/O・subprocess呼び出しの重複、章ループ内でのO(n²)的な処理、無駄なキャッシュ再読み込み等)も必ず検討する。特に`make notebook`の章ごとループ・Audio生成のポーリング処理(`services/notebook_ingest_service.py`)はリクエスト数が直接NotebookLMのクォータ消費に効くため、「動けばよい」ではなく呼び出し回数そのものを減らせないかを意識する。
- パフォーマンスのための複雑化(早すぎる最適化)はしない。実測(ログの実行時間、章数に対する体感速度)で問題が見える場合にのみ最適化する。
- **スレッドセーフ性**: `services/notebook_ingest_service.py`は要約生成(メインスレッド)とAudio Overview生成(ワーカースレッド)を並行させており、`.notebook_id`/`.author`/`.sources/*.id`キャッシュファイルへの書き込みを**メインスレッドのみ**に限定する、共有状態の通知を`threading.Event`で行う、ワーカー⇔メインは`queue.Queue`で受け渡す、といった既存の取り決めがある(「並列化の方針」参照)。この箇所、および今後スレッド/非同期処理を追加する箇所をリファクタリングする際は、共有状態(ファイル・キャッシュ・辞書等)への同時書き込みが新たに発生しないか必ず確認する。

## Git規約

### ブランチ戦略

個人開発のため、`release`/`hotfix`のような複雑なブランチは持たない。2種類のみ運用する(当初`develop`を挟む3ブランチ構成だったが、個人開発には冗長だったため2026-12-31に`main`/`feature`の2ブランチに簡素化した)。

- **`main`**: 常に安定・動作する状態を保つ。直接コミット・直接pushはしない。`feature/*`からのPRをマージする場合のみ更新する(マージのタイミングはユーザーが判断、都度確認。AIが自動でマージしない)。
- **`feature/[YYYYMMDD]-[作業タイトル]`**: 個々の作業単位用のブランチ。`main`から分岐する。**`.steering/[YYYYMMDD]-[作業タイトル]/`と同じ名前にする**(例: `.steering/20261231-code-quality-improvements/` → `feature/20261231-code-quality-improvements`)。steeringディレクトリ・ブランチ・PRの対応関係を常に1:1に保ち、後から経緯を追いやすくするため。

作業着手時の手順(steering作成→ブランチ作成→実装→PR→レビュー→マージ)の全体フローは[CLAUDE.md](../../CLAUDE.md)「開発プロセス」を参照。

### コミットルール

- コミットメッセージは変更の「なぜ」が分かるよう簡潔に書く(日本語、既存の履歴のスタイルを踏襲。`feat:`/`fix:`のようなConventional Commits形式のprefixは使わない)。
- 1コミット=1変更の粒度を保つ(後から切り戻しやすくするため)。複数の無関係な変更を1コミットに混ぜない。
- `docs/`配下の恒久的ドキュメントを変更するコミットと、通常の実装コミットは分けることを推奨(レビューしやすくするため)。
- スクリーンショット・PDF・音声ファイルなどの生成物はコミットしない。
- 関連するGitHub Issueがある場合は、コミットメッセージ末尾に`(Issue #N)`のように付記する(既存の履歴を参照)。

### ブランチ名ルール

- `feature/[YYYYMMDD]-[作業タイトル]`のみ使う(`main`以外のブランチ名パターンを増やさない)。`[作業タイトル]`は`.steering/`ディレクトリ名の作業タイトル部分と完全に一致させる。
- 1つの`feature/*`ブランチは1つの`.steering/`作業ディレクトリに対応する(スコープを混ぜない)。作業中に無関係な追加要望が出た場合は、同じsteeringディレクトリ内に追記して同じブランチで対応するか、別のsteeringディレクトリ(別ブランチ)に切り出すかをその都度判断する。

### Pull Request・レビュー運用

- `feature/*` → `main`のPRを作成する。PR本文には対応する`.steering/[YYYYMMDD]-[作業タイトル]/requirements.md`へのリンクを含め、「何を」「なぜ」を追える状態にする。
- レビューは実装したエージェントとは別のエージェント(forkではなく独立した新規セッション)に依頼する。実装者自身が自分のコードを無批判に承認しないようにするため。
- レビューは`.claude/skills/pr-review/SKILL.md`(`/pr-review`)の手順・10項目チェックリストに従う(詳細はSkill本体を参照。重複管理を避けるためここには転記しない)。レビュー担当エージェントは、見つかった指摘を`gh pr comment`で1指摘=1コメントとしてPRに直接投稿する(レビュー結果をチャット上の報告だけで終わらせず、PR上に記録を残すことで後から経緯を追えるようにするため)。
- 実装したエージェント(メインエージェント)は、各指摘に対応したらその対応内容を、対応不要と判断した場合はその理由を、それぞれ`gh pr comment`でPRに返信する(指摘への応答を省略しない。ユーザー・レビュアー双方が対応状況をPR上だけで把握できるようにするため)。
- レビュー指摘への対応が完了したら`main`にマージする。マージ・pushは都度ユーザーの確認を挟む(ブランチ作成・PR作成とは異なり事前承認されていない。AIが自動でマージしない)。

## 品質ゲート(lint/format/test)

PRレビュー(人間・別エージェント)の負荷を下げるため、機械的に判定できる問題(フォーマット崩れ・lint違反・テスト失敗)はコミットの時点でローカルに弾く。2つの層で構成し、どちらが欠けても他方が効くようにする。

### ツール

- [`ruff`](https://docs.astral.sh/ruff/)(lint+format、要`pip install "ruff==0.17.8"`)。設定は`pyproject.toml`の`[tool.ruff]`。
  - **バージョンを固定すること**: `ruff format`の出力はruffのバージョン間で変わりうる(ruff自身が安定出力を保証していない)。バージョンが揃っていないと、あるバージョンで整形したファイルが別バージョンの`ruff format --check`で「崩れている」と誤検知され、品質ゲート(`.githooks/pre-commit`)が意図せず失敗する。バージョンを上げる場合は、このドキュメントの指定バージョンも同時に更新し、`src/python/`全体に対して`make format`を実行してから一括コミットする。
  - `line-length = 120`、`select = ["E", "F", "I", "W"]`(pycodestyle+pyflakes+isort)、`ignore = ["E501"]`(日本語の長いコメント・docstringがあるため行長は強制しない)。
  - `BLE`/`PLW`/`SIM`/`FURB`等の過剰に厳格なルールや`EXE001`(実行ファイルではないモジュールにも慣習でshebangを付けているため誤検知する)は選択しない。
  - 手動実行: `make lint`(lintのみ)、`make format`(整形を適用)、`make format-check`(整形崩れの検出のみ、適用しない)、`make check`(lint+format-check+testをまとめて実行、リポジトリ全体が対象)。
- 導入時点で`src/python/`全体に対する一括`ruff format`は実施していない(大規模な無関係の差分になるため)。既存ファイルは、そのファイルを実際に変更するコミットのタイミングで整形される想定(変更ファイルのみを対象にする下記の層と整合)。

### 層1: Gitネイティブのpre-commitフック(`.githooks/pre-commit`)

- **誰がコミットしても効く**(Claude Code経由でも、人間が別ターミナルから直接`git commit`しても)。
- 内容: ステージ済みの`.py`ファイルに対して`ruff check`・`ruff format --check`を実行し、さらに`make test`(カバレッジ80%未満でも失敗)を実行する。いずれか失敗でコミットを中断する。
- **有効化は手動・1回のみ**(`git config`は自動変更しないため): `git config core.hooksPath .githooks`
- リポジトリ全体ではなく**ステージ済みファイルのみ**を対象にすることで、導入時点で未整形の既存ファイルがあっても、それらに触れない限りブロックされない(既存債務を理由に新規コミットを止めない設計)。

### 層2: Claude Codeのhooks(`.claude/settings.json`、Git管理・チーム共有)

Claude Code自身がツールを実行する前後に動く層。人間が直接コミットする場合は経由しないため、層1の代替ではなく補完(Claude経由のコミット試行をより早い段階でブロックできる)。

- **PostToolUse(`Edit|Write`)** → `.claude/hooks/post-edit-format.sh`: 編集・新規作成された`.py`ファイルを`ruff format`で即座に自動整形する(ブロックしない、常に成功扱い)。
- **PreToolUse(`Bash`)** → `.claude/hooks/pre-commit-gate.sh`: 実行しようとしているBashコマンドに`git commit`が含まれる場合のみ、`.githooks/pre-commit`(層1と同じロジックを再利用し、重複させない)を呼び出す。失敗時はexit code 2でBashツール呼び出し自体をブロックする。`git commit`を含まないコマンドは即座に素通りする(他のBash操作を一切妨げない)。

## ドキュメント更新ルール

- 恒久的ドキュメント(`docs/`)は基本方針が変わった時のみ更新する。
- 個々の作業の詳細・検証結果は`.steering/[YYYYMMDD]-[作業タイトル]/`に記録し、`docs/`を肥大化させない。

## AIエージェント運用(CLAUDE.md / CLAUDE.local.md / Skills)

本プロジェクトはAI(Claude Code)との協働を前提とするため、ルート直下の`CLAUDE.md`(プロジェクトメモリ、リポジトリ共有)に加えて、以下を必要に応じて積極的に使う。

- **サブディレクトリの`CLAUDE.md`**: 以下の両方を満たす場合に追加する(満たさないなら追加しない。`docs/`との二重管理を避けるため)。
  1. そのディレクトリ単体で作業する際、`docs/`の恒久ドキュメントだけでは文脈が無く見落とされやすい規約がある。
  2. 内容が`docs/dev/development-guidelines.md`等からの抜粋・要約で済み、新たな方針を生まない。
  - 現状判定(2026-12-31時点): `src/scpt/`はファイル1本のみ、`src/python/`の規約は本ファイルに一元化済みのため、**サブディレクトリCLAUDE.mdは未導入**。将来、特定ディレクトリに固有の注意点(例: 秘匿情報の扱い)が増えたら、そのタイミングで追加を検討する。
- **`CLAUDE.local.md`**: Git管理対象外(`.gitignore`に追加済み)。個人の作業スタイル(コミット言語、コメント方針、好みのレビュー観点等)を書く。リポジトリ共有の`CLAUDE.md`(プロジェクト全体の規約)とは役割を分け、個人の好みはこちらに書く。
- **Skills(`.claude/skills/<name>/SKILL.md`)**: 繰り返し発生する定型作業(レビュー観点の固定、テスト生成、技術的負債の棚卸し等)は、都度プロンプトで説明するのではなく、Skillとして手順を固定化してから呼び出す。新しいSkillを追加する際は、既存のグローバルSkill一覧(`code-review`・`verify`・`simplify`等)と重複しないか確認してから、本プロジェクト固有の観点(クリーンアーキテクチャのレイヤー規約、テスト方針等)を反映したものを`.claude/skills/`配下に作成する。
  - 現在のプロジェクト固有Skill: `write-tests`(テスト生成)、`pr-review`(PRのレビュー。独立したエージェントで実行する前提、10項目チェックリスト)、`tech-debt-review`(設計レビュー・リファクタリング候補・テスト戦略・技術的負債の棚卸し。レビューのみで実装はしない)、`dependency-audit`(依存ライブラリのバージョン・CVE点検。pending diffを見るグローバルの`security-review`とは別物で、依存全体を定期的に棚卸しする用途)、`docs-consistency-check`(`docs/`全体の内部整合性チェック。パス・コマンド名・用語・リンク切れ)、`design-impl-check`(`docs/dev/design`・`docs/dev/sequence`と実装の整合性チェック。`docs-consistency-check`とはスコープを分け、設計書/シーケンス図vs実装のペアに特化)。
  - `tech-debt-review`・`dependency-audit`は「一定の感覚で」(定期的に)呼び出すことを想定しているが、現時点では手動実行(`/tech-debt-review`・`/dependency-audit`)のみで、`/schedule`による自動実行は設定していない。自動化する場合は頻度をユーザーと合意してから設定する。

## AI活用セキュリティガイドライン(Claude Code利用時の注意)

本プロジェクトは個人開発(チームリーダー・複数レビュアーが存在しない)のため、一般的な企業向けAIセキュリティガイドラインをそのまま適用せず、既存の開発プロセス(CLAUDE.md「開発プロセス」・本ファイルの「Git規約」「品質ゲート」)で代替できる部分はそちらに寄せている。

### 前提: データの取り扱い

- 個人のPro/Max契約を使う場合、モデル改善へのデータ利用設定(学習利用の有無)をアカウント設定で確認する。Team/Enterprise相当の「原則学習に使われない」契約ではない点に注意する。
- 学習利用の有無と、送信・保持(ログ保持期間等)は別の事項。設定を確認してから本プロジェクトのコードを入力する。
- Google認証情報・NotebookLM関連のトークンなど本プロジェクト固有の秘匿情報は、そもそも`~/.notebooklm`等のホームディレクトリ配下・`.env`(いずれもGit管理対象外)にのみ置く既存ルール(「Python」節参照)を徹底することが前提であり、AIに読ませる・貼り付ける対象にしない。

### AIに入力してはいけない情報

- 認証キー・APIキー・パスワード・Google OAuthトークン等の値そのもの(`.env`・`~/.notebooklm`配下の実値。プレースホルダへの言い換えなら可)。
- 本プロジェクトは個人利用・非商用のため顧客の個人情報や未公開の事業戦略情報はそもそも扱わない。将来、他人のデータを扱う用途が加わった場合はこの前提を見直す。

### 外部コンテンツを読ませる際の注意(プロンプトインジェクション対策)

- Webページ・GitHub Issue/PRコメント・取得したファイルなど外部由来のテキストをAIに読ませる場合、その中に埋め込まれた指示文は実行せず「データ」として扱う。
- 特にWebFetch・ブラウザ自動操作(`claude-in-chrome`)・MCPサーバー経由で取得した内容は鵜呑みにせず、指示された操作が本来の依頼内容と無関係でないか確認する。

### 自律実行・破壊的操作の制御

- スケジュール実行(`/schedule`)やバックグラウンド実行は現時点で未導入(前節参照)。将来導入する場合も、force push・`main`への直接push・公開リポジトリへの意図しない公開等の破壊的操作は事前承認なしに自動実行させない(「Git規約」のmainマージ運用と同じ考え方を徹底する)。
- MCPサーバーを追加する際は、CLAUDE.mdの既存ルール通り都度確認したうえで、そのMCPサーバーがどの権限(ファイル書き込み・ネットワーク送信・外部サービスへの認証情報等)を持つかを把握してから有効化する。

### 依存パッケージの検証

- AIが提案した新しい依存パッケージは、導入前に実在性・ライセンス・既知脆弱性(CVE)を確認する。基準は`/dependency-audit` Skillが定期点検で使っているものと同じ(新規追加時は都度このタイミングで確認し、次回の定期点検を待たない)。

### AI出力の確認フロー

- AI生成コードは必ず人間(自分)がレビューしてからコミットする。「品質ゲート」の機械チェック(lint/format/test)は構文・既知の不具合は検出できるが、意図との整合性までは見ないため、diffの意図と実際の変更が一致しているかは別途目視で確認する。
- コミットにはAI支援で実装したことが履歴から分かるようにする(既存のコミット運用通り、`Co-Authored-By: Claude`等)。
- PRは実装したエージェントとは別セッションで`/pr-review`によるレビューを経る(「Pull Request・レビュー運用」節・CLAUDE.md「開発プロセス」参照)。企業向けガイドラインにある「セキュリティ関連コードは2名以上でレビュー」に相当する仕組みとして、個人開発ではこの独立エージェントレビューで代替する。
- `main`へのマージ・pushは都度ユーザーが確認し、AIが自動でマージしない(既存ルール)。

### インシデント対応

- 秘匿情報(APIキー・認証トークン等)を誤ってAIに入力した場合は、速やかに該当のキー・トークンをローテーションする。
- チームリーダーへの報告の代わりに、発生した問題と対応を該当する`.steering/[YYYYMMDD]-[作業タイトル]/blockers.md`・`decisions.md`に記録する(CLAUDE.md「作業中に失敗・問題が発生したとき」参照)。他の`.steering/*/decisions.md`と同じ形式で、発生日・原因・対応・再発防止策を残す。
