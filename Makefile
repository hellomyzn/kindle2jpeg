script?=kindle2jpeg.scpt
b?=Untitled Bookname
p?=0
organize_budget?=2
FOOTPRINTS_DIR := $(HOME)/projects/footprints
# src/配下のcommon/cli/controllers/services/repositories/modelsをトップレベル
# パッケージとしてimportできるようにする(クリーンアーキテクチャ移行、2026-12-31〜)。
# ホスト実行(python3 -m cli.X)はこれで解決し、コンテナ側はDockerfileのENV PYTHONPATHで解決する。
export PYTHONPATH := $(PWD)/src

.PHONY: screenshot
screenshot:
	osascript "$(script)" -b "$(b)" -p "$(p)"

# --- notebooklm-py 用コンテナ ---
# 認証(notebooklm login)はGoogleの実ブラウザログインが必要なため、
# ホスト側であらかじめ実行し、生成された認証情報(~/.notebooklm-kindle2jpeg)を
# コンテナにマウントして使い回す。コンテナ自体はログイン処理を行わない。
IMAGE_NAME := kindle2jpeg-notebooklm
CONTAINER_NAME := kindle2jpeg-notebooklm
NOTEBOOKLM_HOST_HOME := $(HOME)/.notebooklm-kindle2jpeg

.PHONY: notebooklm build

notebooklm: build
	mkdir -p $(NOTEBOOKLM_HOST_HOME)
	docker run -it --rm \
		--name $(CONTAINER_NAME) \
		-v $(PWD):/workspace \
		-v $(NOTEBOOKLM_HOST_HOME):/root/.notebooklm \
		$(IMAGE_NAME)

build:
	docker build -t $(IMAGE_NAME) .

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
		for d in src/kindle-screenshots/00_screenshot/*/; do \
			b=$$(basename "$$d"); \
			echo "=== $$b ==="; \
			$(MAKE) template book="$$b" || exit 1; \
		done; \
	else \
		if [ ! -d "src/kindle-screenshots/00_screenshot/$(book)" ]; then \
			echo "ERROR: 00_screenshot/$(book)/ が見つかりません。本の名前(book=)を確認してください。"; \
			exit 1; \
		fi; \
		if [ -d "src/kindle-screenshots/00_screenshot/$(book)/00_pending" ]; then \
			echo "NOTE: '$(book)' は既にテンプレート作成済みです(00_pending/ が存在します)。"; \
		else \
			python3 pipeline/chapters_template.py --book "$(book)"; \
		fi; \
	fi

.PHONY: pdf

pdf: build
	@if [ -z "$(book)" ]; then \
		for d in src/kindle-screenshots/00_screenshot/*/; do \
			b=$$(basename "$$d"); \
			echo "=== $$b ==="; \
			$(MAKE) pdf book="$$b" || exit 1; \
		done; \
	else \
		if [ ! -d "src/kindle-screenshots/00_screenshot/$(book)" ]; then \
			if [ -d "src/kindle-screenshots/01_pdf/$(book)" ] || [ -d "src/kindle-screenshots/02_done/$(book)" ]; then \
				echo "ERROR: '$(book)' は既に 01_pdf/ または 02_done/ に処理済みです。00_screenshot/ には存在しません。"; \
			else \
				echo "ERROR: 00_screenshot/$(book)/ が見つかりません。本の名前(book=)を確認してください。"; \
			fi; \
			exit 1; \
		fi; \
		if [ ! -d "src/kindle-screenshots/00_screenshot/$(book)/00_pending" ]; then \
			echo "ERROR: '$(book)' はまだテンプレートが作成されていません。先に 'make template book=\"$(book)\"' を実行してください。"; \
			exit 1; \
		fi; \
		docker run --rm \
			-v $(PWD):/workspace \
			-w /workspace \
			$(IMAGE_NAME) \
			python3 pipeline/build_chapter_pdfs.py --book "$(book)"; \
	fi

# --- 現在の状態を表示(00_screenshot / 01_pdf / footprintsのinbox/book TODO・要約済み・Audio化済み) ---
# footprintsのMarkdown(YAML frontmatter)を確実に読むため、PyYAML入りのコンテナ内で実行する。
# footprintsは読み取り専用でマウントし、誤って書き換えないようにする。
.PHONY: status
status: build
	docker run --rm \
		-v $(PWD):/workspace \
		-v $(FOOTPRINTS_DIR):/footprints:ro \
		-w /workspace \
		$(IMAGE_NAME) \
		python3 pipeline/status.py

# --- フェーズ2: 01_pdf/配下の章PDFをNotebookLMに投入し、要約・Audio Overviewを生成する ---
# NotebookLMアカウントにはトークン/クォータ制限があり、バルク処理では最後まで
# 完走できないため、book= を省略した場合は pipeline/select_book.py で対話的に
# 1冊だけ選ばせる(book=本の名前 で指定してスキップすることも可能)。
# 3段階構成:
#   1. (book=省略時) select_book.py で01_pdf/配下から処理する本を1冊選ぶ。
#   2. コンテナ内で notebooklm_runner.py --book "<本名>" を実行し、
#      章ごとに「要約は既にあるか」「Audioは既にあるか」を確認したうえで
#      無いものだけノートブック作成・要約生成・Audio Overview生成・ダウンロードを行う。
#      要約の生MDは footprints の 020.reference/books/ へ書き込みマウント経由で
#      直接ドロップする。クォータ/レート制限を検知した場合は終了コード2で打ち切り、
#      次回実行時に未処理分から再開できるようにする。
#   3. 終了コードが0(全章完了)の場合のみ、ホスト側(コンテナの外)で
#      footprints_organize.py --book "<本名>" を実行し、organize-book/organize-task
#      スキルをヘッドレスのclaude CLIで呼び出してタグ付け・リネーム・
#      「本を読む」タスク作成(既存なら作成をスキップ)・02_done/への移動まで行う。
#      organize-book/organize-taskはBashでPythonスクリプトを実行するためAllow
#      するが、暴走対策としてTask/Agent(サブエージェント起動)は禁止し、
#      --max-budget-usd で支出上限を設ける(make chaptersの暴走の反省を踏襲)。
# ログ: コンソールには進捗(章の開始・スキップ・完了・失敗)のみを表示し、
# 実行した notebooklm/claude -p コマンドの詳細・stdout/stderr全文は
# src/logs/<本名>/<タイムスタンプ>.log にのみ記録する(ルールはdocs/development-guidelines.md参照)。
# notebooklm_runner.py・footprints_organize.pyの両方が同じログファイルに追記する。
.PHONY: notebook
notebook: build
	mkdir -p $(NOTEBOOKLM_HOST_HOME)
	mkdir -p $(FOOTPRINTS_DIR)/obsidian/020.reference/books
	@book="$(book)"; \
	if [ -z "$$book" ]; then \
		book=$$(python3 pipeline/select_book.py) || exit 1; \
	fi; \
	echo "=== $$book を処理します ==="; \
	mkdir -p "src/logs/$$book"; \
	log_file="src/logs/$$book/$$(date +%Y%m%d_%H%M%S).log"; \
	echo "(詳細ログ: $$log_file)"; \
	python3 pipeline/footprints_organize.py --book "$$book" --budget $(organize_budget) --log-file "$$log_file" --ensure-task || exit 1; \
	docker run --rm \
		-v $(PWD):/workspace \
		-v $(FOOTPRINTS_DIR)/obsidian/020.reference/books:/footprints-books \
		-v $(NOTEBOOKLM_HOST_HOME):/root/.notebooklm \
		-w /workspace \
		$(IMAGE_NAME) \
		python3 pipeline/notebooklm_runner.py ingest --book "$$book" --log-file "/workspace/$$log_file"; \
	status=$$?; \
	if [ $$status -eq 2 ]; then \
		echo "NOTE: クォータ/レート制限に達したため中断しました。しばらく待ってから再度 make notebook book=\"$$book\" を実行すると、完了済みの分はスキップして再開します。"; \
		exit 0; \
	elif [ $$status -ne 0 ]; then \
		exit $$status; \
	fi; \
	python3 pipeline/footprints_organize.py --book "$$book" --budget $(organize_budget) --log-file "$$log_file"