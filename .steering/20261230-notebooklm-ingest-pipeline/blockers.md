# 問題・障害の記録

## 障害1: `claude -p "/organize-book"`がスラッシュコマンドとして認識されない

- **発生日**: 2026-12-30
- **症状**: `organize-book`スキルをヘッドレス起動するために`claude -p "/organize-book" --allowedTools ... --verbose`を実行したところ、`Unknown command: /organize-book`と表示され、0.038秒で終了した。
- **調査で分かった根本原因**: `footprints/.agents/skills/organize-book/SKILL.md`はClaude Code本体のスキル機構(`.claude/skills/`)の配置場所ではなく、footprintsリポジトリ独自の参照用ディレクトリだった。`footprints/.claude/commands/`には`organize-book`は登録されておらず(`review-requirements`等4件のみ)、`/organize-book`はそもそもスラッシュコマンドとして存在しない。
- **対応**(詳細は[[decisions]]参照): `make chapters`の前例(プロンプト本文を直接`-p`に渡す方式)に倣い、`SKILL.md`が参照している実体のワークフローファイル(`organize-books.md`)の本文をそのまま`-p`に渡す方式に変更した。

## 障害2: `SKILL.md`の内容をそのまま`-p`に渡すとCLIがオプションと誤認してエラーになる

- **発生日**: 2026-12-30
- **症状**: 障害1の対応として`$(cat SKILL.md organize-books.md)`を`-p`に渡したところ、`error: unknown option '---\nname: organize-book\n...'`というエラーで終了した(exit code 5)。
- **調査で分かった根本原因**: `SKILL.md`はYAML frontmatter(`---`で始まる)を含んでおり、`claude` CLIの引数パーサが、`-p`の値の先頭が`-`で始まる文字列を見て、意図せず別のオプションフラグとして解釈してしまった。
- **対応**: `SKILL.md`を`cat`に含めるのをやめ、`organize-books.md`(先頭が`#`見出しで始まる、frontmatterの無いファイル)の本文のみを渡すように変更した。加えて、説明文を1行添えてから本文を続ける形にした。この変更後は正常に動作した(✅完了・39.2秒、エラー0件)。

## 障害3: `organize-task`の検証実行で、意図せず実際の未整理タスク7件も一括処理された

- **発生日**: 2026-12-30
- **症状**: `organize-task`の動作検証のため、ダミーのタスク下書き1件(`kindle2jpeg検証用ダミー本を読む.md`)を`070.inbox/075.tasks/`直下に置いて`claude -p`でヘッドレス起動したところ、ダミーファイルだけでなく、ユーザーの実際の未整理タスク7件(`Untitled.md`〜`Untitled6.md`、「ごみを片す」「ブラウザの整理」「砂肝を使った料理をする」「豚の角煮を作る」「ご飯を炊く」「おうちで学べるネットワークのきほんを読む」「ソロプレナーのM&A成功戦略を読む」)も同時にリネーム・`2026/12/`への移動がされてしまった。
- **調査で分かった根本原因**: `organize-tasks.md`のワークフロー仕様が「対象ディレクトリ直下の未整理ファイル全件」を一括処理する設計になっており、ダミーファイル1件だけを対象にする仕組みがなかった。検証対象を1件に絞るための事前確認・隔離(例: 一時ディレクトリでの検証)を行わずに実行してしまった。
- **対応**(詳細は[[decisions]]参照): 処理結果をユーザーに提示し、元に戻すか確認した。処理自体はエラー0件で正しく完了しており(タイトル更新・リネーム・移動のみで本文は無改変)、ユーザー自身が後でこの7件を整理する手間が省けた形になったため、ユーザーの判断で**そのまま維持**することに決定した。ダミーファイル由来の生成物(整理後のファイル)のみ削除した。

## 障害4: `notebooklm download audio --output <path>` が存在しないオプションでエラーになる

- **発生日**: 2026-12-30
- **症状**: 実機で1冊(「実践で覚えるテスト駆動開発入門」ch01)を通して実行したところ、ノートブック作成・ソース追加・要約生成(`ask`)・Audio Overview生成(`generate audio --wait`)までは成功したが、最後の`notebooklm download audio --output <path>`が`Error: No such option '--output'.`で失敗した。
- **調査で分かった根本原因**: `notebooklm download audio --help`で確認したところ、出力パスは`--output`オプションではなく**位置引数**(`[OUTPUT_PATH]`)だった。
- **対応**: `pipeline/notebooklm_runner.py`の該当コマンドを`["notebooklm", "download", "audio", str(audio_out), "--force"]`に修正した(`--force`は再実行時の上書き許可のため追加)。既にNotebookLM側で生成済みだったAudioは、クォータを無駄にしないよう修正後のコマンドで直接ダウンロードして回収した(再生成はしていない)。

## 障害5: `notebooklm source add`完了直後に`ask`すると「ソースが1件も無い」という空の回答が返る

- **発生日**: 2026-12-30
- **症状**: 障害4の修正後、再度1冊を通して実行したところ、`notebooklm ask`の回答が「このノートブックにはソース(PDFファイルなど)が1件も登録されていないため...要約することができません」という、実際には追加したはずのPDFが存在しないかのような内容になっていた。
- **調査で分かった根本原因**: `notebooklm source add`はソースの登録を開始するだけで、索引付け(indexing)が完了するまで非同期処理になっている。索引完了前に`ask`を呼ぶと、ソースが見つからないという空の回答が返る。一方`generate audio`は内部で十分待つ(または索引完了を待つロジックがある)ためか、同じタイミングでも正常に動作していた。
- **対応**: `notebooklm source add ... --json`で登録したソースのIDを取得し、`notebooklm source wait <source_id> --timeout 180`で索引完了を明示的に待ってから`ask`を呼ぶように変更した(`pipeline/notebooklm_runner.py`)。

## 障害6: `notebooklm ask`の標準出力に会話継続の案内文が混入し、要約本文・著者抽出が汚染される

- **発生日**: 2026-12-30
- **症状**: 障害5対応後に生成された要約の生MDに、本文の前後に`Continuing conversation <id>...`/`Answer:`/`Resumed conversation: <id>`という案内文が混入していた。また1行目がこの案内文になるため、著者名抽出用の正規表現(`^著者[:：]\s*(.+)$`)が1行目にマッチせず、本来の「著者: 不明」という行が本文中に生のまま残ってしまっていた。
- **調査で分かった根本原因**: `notebooklm ask`はデフォルトでテキスト出力(人間向けの表示)をしており、会話継続状況の案内文が回答本体と一緒に標準出力に混ざる仕様だった。`notebooklm-py`のソース(`cli/chat_cmd.py`)を確認したところ、`--json`を付けると`AskResult`を`answer`フィールドに持つJSONのみが出力され、案内文はstderr側のステータス表示に回ることを確認した。
- **対応**: `notebooklm ask --prompt-file <path> --json`に変更し、`json.loads(stdout)["answer"]`で回答本文のみを取り出すようにした(`pipeline/notebooklm_runner.py`)。この修正後、著者抽出・要約本文ともに意図通りの内容になることを実機で確認した。

## 障害7: ホストのPython 3.9で`str | None`型注釈がエラーになる

- **発生日**: 2026-12-30
- **症状**: `pipeline/footprints_organize.py`をホストで実行したところ、`TypeError: unsupported operand type(s) for |: 'type' and 'NoneType'`でモジュール読み込み自体が失敗した。
- **調査で分かった根本原因**: `footprints_organize.py`はホスト側で直接`python3`実行する前提だが、ホストの`python3`は3.9.6であり、PEP 604の`X | None`型注釈構文(Python 3.10以降)が実行時評価されるとエラーになる(`notebooklm_runner.py`はコンテナ内のPython 3.12で動くため影響なし)。
- **対応**: `footprints_organize.py`の先頭に`from __future__ import annotations`を追加し、型注釈を遅延評価(文字列として扱う)させることで解決した。
