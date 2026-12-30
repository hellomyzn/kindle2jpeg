# 開発ガイドライン

## コーディング規約

### AppleScript (`src/scpt/kindle2jpeg.scpt`)

- 既存コードのスタイルを踏襲する: 変数は`camelCase`、エラーは`try`/`on error`で捕捉し`display dialog`でユーザーに通知する。
- 既存の引数パース方式(`-b/--book`, `-p/--pages`, `-h/--help`)を変更する場合は、READMEのオプション表も必ず同時に更新する。
- 保存先パス・ウィンドウ位置/サイズ等の設定値は、リポジトリ直下の`.env`(Git管理対象外。Pythonパイプラインと共用する単一ファイル)で上書き可能にしてある([GitHub Issue #1](https://github.com/hellomyzn/kindle2jpeg/issues/1))。`do shell script`で`.env`をsourceして`system attribute`ではなく`echo`経由で値を1回の呼び出しでまとめて取得し、空の場合はスクリプト内のデフォルト値にフォールバックする方式(`set -a && { [ -f .env ] && source .env; } 2>/dev/null; echo "..."`)。新しい設定値を追加する際はこのパターンと`.env.example`を両方更新すること。
- `src/scpt/kindle2jpeg.scpt`から見たリポジトリルートは2階層上(`dirname`を2回)。`path to me`から求めているため、ファイルを移動する際はこの計算式も合わせて更新すること。

### Python (`src/python/`配下、クリーンアーキテクチャ構成)

2026-12-31のレイヤードアーキテクチャ移行以降、パイプラインスクリプトは単一ファイルの寄せ集め(`pipeline/*.py`)ではなく、`src/`配下に**クリーンアーキテクチャ**(`cli/` → `controllers/` → `services/` → `repositories/`、横断的に`models/`・`common/`)で構成する。本ルールが従来の「過度な抽象化は避ける」方針からの意図的な転換である経緯は[.steering/20261231-pipeline-layered-refactor/design.md](../.steering/20261231-pipeline-layered-refactor/design.md)を参照(`make notebook`が状態・冪等性チェック・クォータ由来の再開を持つ複雑なフローに育ち、重複ロジックの温床になっていたため)。

- **レイヤーの責務**:
  - `cli/`: `argparse`の定義と`main()`のみ。パースした引数を対応する`controllers/`の1メソッドへそのまま渡し、戻り値(終了コード)を`SystemExit`する。業務ロジックは一切書かない。Makefileの各コマンドと1:1対応する(フェーズ分けではなくコマンド単位でフラットに並べる)。
  - `controllers/`: `cli/`から渡された引数を受け取り、`services/`を呼び出し、結果(DTO)を元に何を標準出力へ表示するか・どの終了コードを返すかを決める。
  - `services/`: ビジネスロジック本体。リポジトリをコンストラクタ注入で受け取る(`def __init__(self, repo=None): self._repo = repo or RealRepo()`、DIフレームワークは使わない)。長時間処理(Audio生成の進捗表示等)のリアルタイムなログ出力は、このレイヤーがロガー経由で直接行ってよい(controllerが事後にまとめて表示するのではない)。
  - `repositories/`: データアクセス・外部プロセス呼び出し(ファイルシステム、`notebooklm`/`claude` CLIのsubprocess、footprintsヴォルト)の境界。
  - `models/`: DTO(`dataclass`)。どのレイヤーからも参照可。
- 新しいレイヤー要素が必要な場合(例: 新しい外部システムとの連携)は、既存の4層+DTOのいずれかに当てはめて追加する。レイヤーをまたいだ直接呼び出し(例: `cli/`から`services/`を直接呼ぶ)は行わない。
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
- `FOOTPRINTS_ROOT`は特に、テスト実行時に実際のObsidianヴォルト(ユーザーの実データ)を誤って書き換える事故を防ぐため、環境変数での上書きを必須とする(過去の事故の経緯: [.steering/20261230-notebooklm-ingest-pipeline/decisions.md](../.steering/20261230-notebooklm-ingest-pipeline/decisions.md))。footprintsヴォルトへの書き込みを伴う変更を検証する際は、`FOOTPRINTS_ROOT`をスクラッチ用ヴォルトのコピーに向けてから行い、実ヴォルトでの確認は最後にする。

## テスト方針

- 配置: `src/python/tests/`(`unit/`と`service/`に分割)。設定はリポジトリルートの`pyproject.toml`(`[tool.pytest.ini_options]`、`testpaths = ["src/python/tests"]`、`pythonpath = ["src/python"]`)。実行は`make test`(`python3 -m pytest`)。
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

## 命名規則

- 章名: `ch00`〜`ch10`・`ch99`(前付け・索引奥付はそれぞれch00/ch99で固定、`EXCLUDED_CHAPTERS`として要約・Audio化の対象外)。1章が30枚を超える場合は`chNN-0`, `chNN-1`, ... のように分割する。
- 章ごとのPDFファイル名: `<本名>_<章名>.pdf`(例: `本名_ch01.pdf`)
- Audio Overview出力ファイル名: `<本名>_<章名>_audio.m4a`
- 要約の生MD(footprints未整理時)ファイル名: `<本名>_<章名>_raw.md`

## Git規約

- コミットメッセージは変更の「なぜ」が分かるよう簡潔に書く。
- `docs/`配下の恒久的ドキュメントを変更するコミットと、通常の実装コミットは分けることを推奨(レビューしやすくするため)。
- スクリーンショット・PDF・音声ファイルなどの生成物はコミットしない。

## ドキュメント更新ルール

- 恒久的ドキュメント(`docs/`)は基本方針が変わった時のみ更新する。
- 個々の作業の詳細・検証結果は`.steering/[YYYYMMDD]-[作業タイトル]/`に記録し、`docs/`を肥大化させない。
