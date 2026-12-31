script?=src/scpt/kindle2jpeg.scpt
b?=Untitled Bookname
p?=0
organize_budget?=2
FOOTPRINTS_DIR := $(HOME)/projects/footprints
# src/python/配下のcommon/cli/controllers/services/repositories/modelsをトップレベル
# パッケージとしてimportできるようにする(クリーンアーキテクチャ移行、2026-12-31〜)。
# ホスト実行(python3 -m cli.X)はこれで解決し、コンテナ側はinfra/DockerfileのENV PYTHONPATHで解決する。
export PYTHONPATH := $(PWD)/src/python

# --- テスト(ユニット・サービス層。pyproject.tomlのtestpaths=src/python/testsを参照) ---
# カバレッジ80%未満ならmake test自体が失敗する(pyproject.tomlのfail_under、要pytest-cov)。
.PHONY: test
test:
	python3 -m pytest --cov --cov-report=term-missing

# --- 品質ゲート(lint/format。pyproject.tomlの[tool.ruff]参照、要ruff) ---
.PHONY: lint
lint:
	python3 -m ruff check src/python

.PHONY: format
format:
	python3 -m ruff format src/python

.PHONY: format-check
format-check:
	python3 -m ruff format --check src/python

# lint/format-check/testをまとめて実行する(pre-commitフックは変更ファイルのみ対象にするが、
# こちらはリポジトリ全体に対して手動で確認したい時に使う)。
.PHONY: check
check: lint format-check test

.PHONY: screenshot
screenshot:
	osascript "$(script)" -b "$(b)" -p "$(p)"

# --- notebooklm-py 用コンテナ(Docker Compose、infra/Dockerfile・docker-compose.yml参照) ---
# 認証(notebooklm login)はGoogleの実ブラウザログインが必要なため、
# ホスト側であらかじめ実行し、生成された認証情報(~/.notebooklm-kindle2jpeg)を
# コンテナにマウントして使い回す。コンテナ自体はログイン処理を行わない。
NOTEBOOKLM_HOST_HOME := $(HOME)/.notebooklm-kindle2jpeg

.PHONY: notebooklm build

notebooklm: build
	mkdir -p $(NOTEBOOKLM_HOST_HOME)
	docker compose run --rm app

build:
	docker compose build

# --- フェーズ1: 章ごとの画像振り分け(人間の手動作業)・PDF化 ---
# 章の振り分けはClaude Codeによる自動検出をやめ、常に人間が手動で行う
# (自動検出は章の境界判定の精度が低く、品質に問題があったため廃止した。
#  詳細な経緯は .steering/20261220-pipeline-design/blockers.md・decisions.md を参照)。
# コマンド名から連想しやすいよう、「テンプレート作成」と「PDF化」を別コマンドに分けている:
#   1. make screenshot でスクショ撮影
#   2. make template book="<本名>" -> 00_screenshot/<book>/00_pending/ch00,ch01,ch99のひな形 と
#                                      01_approved/ を作成(既に00_pending/があれば何もしない)
#   3. 人間が00_screenshot/<book>/の原本画像を見ながら00_pending/chNN/へ手動で仕分け
#      (30枚を超える章はchNN-0, chNN-1, ... に分割する)、問題なければ01_approved/へ手動で移動
#   4. make pdf book="<本名>" -> 01_approved/の内容をPDF化し、01_pdf/<book>/ に生成
#      (テンプレート未作成の場合はエラーにし、先にmake templateを実行するよう案内する)
# book= を省略した場合、00_screenshot/ 配下の本を全件処理する(バルク実行)。
# 特定の1冊だけ処理したい場合は book="<本の名前>" を指定する(make screenshot の -b と同じ要領)。
.PHONY: template

template:
	@if [ -z "$(book)" ]; then \
		for d in src/python/data/kindle-screenshots/00_screenshot/*/; do \
			b=$$(basename "$$d"); \
			echo "=== $$b ==="; \
			$(MAKE) template book="$$b" || exit 1; \
		done; \
	else \
		python3 -m cli.template_cli --book "$(book)"; \
	fi

.PHONY: pdf

pdf: build
	@if [ -z "$(book)" ]; then \
		for d in src/python/data/kindle-screenshots/00_screenshot/*/; do \
			b=$$(basename "$$d"); \
			echo "=== $$b ==="; \
			$(MAKE) pdf book="$$b" || exit 1; \
		done; \
	else \
		docker compose run --rm app python3 -m cli.build_pdfs_cli --book "$(book)"; \
	fi

# --- 現在の状態を表示(00_screenshot / 01_pdf / footprintsのinbox/book TODO・要約済み・Audio化済み) ---
# footprintsのMarkdown(YAML frontmatter)を確実に読むため、PyYAML入りのコンテナ内で実行する。
# footprintsは読み取り専用でマウントし、誤って書き換えないようにする。
.PHONY: status
status: build
	docker compose run --rm app python3 -m cli.status_cli

# --- フェーズ2: 01_pdf/配下の章PDFをNotebookLMに投入し、要約・Audio Overviewを生成する ---
# NotebookLMアカウントにはトークン/クォータ制限があり、バルク処理では最後まで
# 完走できないため、book= を省略した場合は cli/select_book_cli.py で対話的に
# 1冊だけ選ばせる(book=本の名前 で指定してスキップすることも可能)。
# 3段階構成:
#   1. (book=省略時) select_book_cli.py で01_pdf/配下から処理する本を1冊選ぶ。
#   2. コンテナ内で cli.notebook_ingest_cli --book "<本名>" を実行し、
#      章ごとに「要約は既にあるか」「Audioは既にあるか」を確認したうえで
#      無いものだけノートブック作成・要約生成・Audio Overview生成・ダウンロードを行う。
#      要約の生MDは footprints の 020.reference/books/ へ書き込みマウント経由で
#      直接ドロップする。クォータ/レート制限を検知した場合は終了コード2で打ち切り、
#      次回実行時に未処理分から再開できるようにする。
#   3. 終了コードが0(全章完了)または2(クォータ制限で中断)の場合、ホスト側
#      (コンテナの外)で cli.footprints_organize_cli --book "<本名>" を実行し、
#      organize-book/organize-taskスキルをヘッドレスのclaude CLIで呼び出して
#      タグ付け・リネーム・「本を読む」タスク作成(既存なら作成をスキップ)を行う。
#      02_done/への移動は全章完了時のみ行われる(footprints_organize_service.py側の
#      判定)ため、クォータ制限時は完了済みの章だけ整理し、本のフォルダは01_pdf/に
#      残る(Issue #7: 以前はexit 0で早期終了しており、完了済み章が未整理のまま
#      放置される不具合があった)。終了コードがそれ以外(1等、本当のエラー)の
#      場合はfootprints_organize_cliを呼ばずに打ち切る。
#      organize-book/organize-taskはBashでPythonスクリプトを実行するためAllow
#      するが、暴走対策としてTask/Agent(サブエージェント起動)は禁止し、
#      --max-budget-usd で支出上限を設ける(make chaptersの暴走の反省を踏襲)。
# ログ: コンソールには進捗(章の開始・スキップ・完了・失敗)のみを表示し、
# 実行した notebooklm/claude -p コマンドの詳細・stdout/stderr全文は
# src/python/data/logs/<本名>/<タイムスタンプ>.log にのみ記録する(ルールはdocs/dev/development-guidelines.md参照)。
# cli.notebook_ingest_cli・cli.footprints_organize_cliの両方が同じログファイルに追記する。
.PHONY: notebook
notebook: build
	mkdir -p $(NOTEBOOKLM_HOST_HOME)
	mkdir -p $(FOOTPRINTS_DIR)/obsidian/020.reference/books
	@book="$(book)"; \
	if [ -z "$$book" ]; then \
		book=$$(python3 -m cli.select_book_cli) || exit 1; \
	fi; \
	echo "=== $$book を処理します ==="; \
	mkdir -p "src/python/data/logs/$$book"; \
	log_file="src/python/data/logs/$$book/$$(date +%Y%m%d_%H%M%S).log"; \
	echo "(詳細ログ: $$log_file)"; \
	python3 -m cli.footprints_organize_cli --book "$$book" --budget $(organize_budget) --log-file "$$log_file" --ensure-task || exit 1; \
	docker compose run --rm app python3 -m cli.notebook_ingest_cli ingest --book "$$book" --log-file "/workspace/$$log_file"; \
	status=$$?; \
	if [ $$status -eq 2 ]; then \
		echo "NOTE: クォータ/レート制限に達したため中断しました。完了済みの章だけfootprints側を整理します。しばらく待ってから再度 make notebook book=\"$$book\" を実行すると、未処理分から再開します。"; \
	elif [ $$status -ne 0 ]; then \
		exit $$status; \
	fi; \
	python3 -m cli.footprints_organize_cli --book "$$book" --budget $(organize_budget) --log-file "$$log_file"