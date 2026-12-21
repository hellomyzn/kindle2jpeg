script?=kindle2jpeg.scpt
b?=Untitled Bookname
p?=0
max_pages?=30
budget?=1
FOOTPRINTS_DIR := $(HOME)/projects/footprints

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

# --- フェーズ1: 章の境界特定(Claude Code)・長い章の分割・画像振り分け・PDF化 ---
# chapters.json が無ければ、目次・章扉のスクショをClaude Codeに読ませて自動生成し、
# 続けて1章あたり max_pages ページを超える章を均等なページ数に分割する(例: ch02 -> ch02-0, ch02-1。0始まり)。
# NotebookLMの要約・Audio Overviewが薄まらないよう、章が長すぎないようにするため。
# Read/Write/Glob のみ許可し、--dangerously-skip-permissions のような全権限バイパスは使わない。
# 注意: --allowedTools は「確認なしで自動承認する」リストであって、
# リストに無いツールを禁止するものではない(検証済み: allowedToolsにBashを
# 入れていなくても、ワークスペース内であればBashが普通に実行できてしまった)。
# 禁止するには --disallowedTools を使う必要がある。暴走時にBashやサブエージェント
# (Task/Agent)が勝手に使われてトークンを浪費した実績があるため明示的に禁止する。
# 加えて --max-budget-usd で支出上限を設け、想定外に長時間・高コストな探索を自動停止させる。
# --output-format stream-json + jq で、Claudeが何を読み書きしているかをリアルタイムに表示する
# (デフォルトのテキスト出力は完了するまで何も表示されず「固まった」ように見えるため)。
.PHONY: chapters
chapters:
	@if [ -z "$(book)" ]; then \
		echo "ERROR: book=<本の名前> を指定してください。例: make chapters book=\"儲かるスモールビジネス\""; \
		exit 1; \
	fi
	claude -p "src/kindle-screenshots/00_screenshot/$(book)/ にある目次・章扉ページのスクリーンショットを確認し、章ごとの開始・終了スクリーンショット番号を特定して、同フォルダに chapters.json を作成してください。フォーマットは src/kindle-screenshots/01_pdf/図解入門TCPIP/chapters.json を参考にしてください(ch00=前付け、ch99=索引・奥付という命名規則)。長い章の分割は別工程で行うので、ここでは実際の章構成(本来の章の区切り)だけを特定してください。" \
		--allowedTools "Read,Write,Glob" \
		--disallowedTools "Bash,Task,Agent" \
		--max-budget-usd $(budget) \
		--verbose \
		--output-format stream-json --include-partial-messages 2>&1 | jq -r --unbuffered ' \
			if .type == "assistant" then \
				(.message.content // [])[] | \
				if .type == "tool_use" then \
					"🔧 " + .name + ( \
						if .input.file_path then ": " + .input.file_path \
						elif .input.pattern then ": " + .input.pattern \
						else "" end \
					) \
				elif .type == "text" and (.text | length > 0) then \
					"💬 " + .text \
				else empty end \
			elif .type == "result" then \
				"✅ 完了 (" + ((.duration_ms / 1000) | tostring) + "秒)" \
			else empty end \
		'
	@if [ -f "src/kindle-screenshots/00_screenshot/$(book)/chapters.json" ]; then \
		python3 pipeline/split_long_chapters.py --book "$(book)" --max-pages $(max_pages); \
	else \
		python3 pipeline/chapters_manual_fallback.py --book "$(book)"; \
	fi

# make pdf は1回で「(必要なら)chapters.jsonの自動生成」→「未振り分けの画像をpendingへ振り分け」
# →「承認済み(approved)をPDF化」を行う。同じコマンドを繰り返し実行する運用を想定:
#   1. make screenshot でスクショ撮影
#   2. make pdf        -> chapters.jsonが無ければ自動生成 -> 00_screenshot/<book>/00_pending/<章名>/ に振り分け
#   3. 人間が00_pending/を確認し、問題なければ01_approved/へ手動で移動
#   4. make pdf (再実行) -> 01_approved/の内容をPDF化し、01_pdf/<book>/ に生成
# book= を省略した場合、00_screenshot/ 配下の本を全件処理する(バルク実行)。
# 特定の1冊だけ処理したい場合は book="<本の名前>" を指定する(make screenshot の -b と同じ要領)。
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
		if [ ! -f "src/kindle-screenshots/00_screenshot/$(book)/chapters.json" ]; then \
			$(MAKE) chapters book="$(book)"; \
		fi; \
		status=$$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('status',''))" \
			"src/kindle-screenshots/00_screenshot/$(book)/chapters.json" 2>/dev/null); \
		if [ "$$status" = "out_of_budget" ]; then \
			echo "NOTE: '$(book)' は予算超過のため章の自動検出が未完了です(chapters.json: status=out_of_budget)。"; \
			echo "      00_pending/ への手動振り分け・01_approved/ への移動が完了するまで、自動振り分けはスキップします。"; \
			docker run --rm \
				-v $(PWD):/workspace \
				-w /workspace \
				$(IMAGE_NAME) \
				python3 pipeline/build_chapter_pdfs.py --book "$(book)"; \
		else \
			docker run --rm \
				-v $(PWD):/workspace \
				-w /workspace \
				$(IMAGE_NAME) \
				bash -c "python3 pipeline/distribute_chapters.py --book '$(book)' && python3 pipeline/build_chapter_pdfs.py --book '$(book)'"; \
		fi; \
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