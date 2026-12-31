# decisions.md

## 2026-12-31: 3つの問題をGitHub Issueとして個別に起票してから修正した

**背景**: ユーザーから「ch00がなぜ要約されてしまうか」の調査依頼を受けて根本原因(Issue #9)を特定した後、ユーザーから追加で2件の問題(Issue #10・#11相当)の報告があった。ユーザーからは「まずIssueにしてから対応して」と明示的な指示があった。

**決定**: 3件それぞれ独立したGitHub Issue(#9, #10, #11)として起票し、各Issueに実際に発生したログの引用・根本原因・修正方針を記載した上で実装した。3つは互いに関連する(#10を直すと#11の問題がより頻繁に顕在化する)が、原因箇所が異なる3つの別モジュール(`models/chapter.py`, `services/notebook_ingest_service.py`, `services/footprints_organize_service.py`)に跨るため、1つのIssueにまとめず分割した。

**検討した選択肢**:
- 1つのIssueにまとめる: 根本原因の調査過程は1つのログから連続して見つかったが、修正の影響範囲・テスト対象が完全に独立しているため、追跡性のために分割を選んだ。

## 2026-12-31: footprints organizeの「要約整理」をAudio完了条件から切り離した(Issue #11)

**背景**: `organize()`は従来「要約+Audioが両方完了した章(done_chapters)」を唯一の基準に、organize-book実行・タスク更新・02_done移動の全てを判定していた。Issue #10を修正すると、要約だけ先に完了しAudioが後から追いつくケースが増える見込みで、この基準のままだとAudio待ちの間ずっと要約の整理・TODO反映が止まる。

**決定**: 基準を2段階に分離した。
- `summary_ready`(要約のみ完了): organize-book実行・「要約を読む」チェックリストへのリンク反映に使う。
- `fully_done`(要約+Audio完了、`summary_ready`の部分集合): 「要約する」「Audio化」チェックボックスの一括チェック・`02_done/`への移動判定に使う。

**検討した選択肢**:
- Audio完了も含めて即座に`02_done/`へ移動する基準を緩める: 却下。既存テスト`test_summary_only_done_chapter_blocks_move_to_done`が「Audio未完了の章が1つでもあれば02_done/へ移動しない」ことを明示的に固定化しており、この制約自体は正しい(Issue #7の経緯を踏まえた意図的な設計)。今回変えたのは「要約整理」と「02_done移動」を同じ基準で縛っていた部分だけ。

## 2026-12-31: 既存の壊れたデータ(今回の本のキャッシュ・footprints要約MD)を修復した

**背景**: Issue #9の不具合により、「現役CTOが教えるAI仕様駆動開発AIエージェント開発の新常識」で以下が壊れた状態になっていた。
- `01_pdf/<book>/.sources/`内のch00・ch01のソースIDキャッシュファイルが、本来の短いキー(`ch00.id`/`ch01.id`)ではなく壊れた長いキー(`<book>_ch00.id`等)で保存されていた。
- footprintsの`020.reference/books/`直下に、本名が二重になった壊れたファイル名(`<book>_<book>_ch00_raw.md`、`<book>_<book>_ch01_raw.md`)で要約MDが作られていた。frontmatterの`chapter:`フィールドも同様に壊れていた。

**決定**: ユーザーに確認の上、以下の通り修復した。
- `.sources/現役CTO..._ch01.id` → `.sources/ch01.id`へリネーム(既にアップロード済みのch01ソースを次回実行時に再利用させるため)。
- `.sources/現役CTO..._ch00.id`は削除(`.author`が既にキャッシュ済みのため実質無関係。重複アップロードされたソースの片方の記録に過ぎない)。
- footprintsの`<book>_<book>_ch01_raw.md` → `<book>_ch01_raw.md`へリネームし、frontmatterの`chapter:`を`ch01`に修正(次回`summary_exists(book, "ch01")`が正しく`True`を返し、要約の再生成を避けるため)。
- footprintsの`<book>_<book>_ch00_raw.md`は削除(ch00は本来要約対象外のため、このファイル自体が存在してはいけないもの)。

**関連**: [[blockers]]

## 2026-12-31: `find_organized_path()`のtitle比較を空白差に寛容にする

**背景**: organize-bookワークフロー(footprintsヴォルト側、本リポジトリ外)がtitleに空白を挿入する事象が実機で見つかった。このワークフロー定義ファイル自体は本リポジトリのgit管理外であり、修正しても次に別の表記揺れが起きれば同じ問題が再発しうる。

**決定**: 外部ワークフローの出力を完全には制御できない前提に立ち、本リポジトリ側の比較ロジックを「多少の表記揺れを許容する」方向で堅牢にする。`_normalize_title()`(空白を全て除去してから比較)を追加し、`find_organized_path()`の`title == book`比較をこれに置き換えた。

**検討した選択肢**:
- footprintsヴォルト側の`organize-books.md`プロンプトを修正して空白を挿入させないようにする: 根本対応としては有効だが、(1)本リポジトリのgit管理外でありテスト・レビューの対象にできない、(2)LLMベースのワークフローである以上、将来また別の些細な表記揺れ(全角/半角、句読点等)が起きる可能性を完全には排除できない。このため却下はしないが、本リポジトリ側の堅牢化を優先し、こちらは別途ユーザー自身の判断でfootprintsヴォルト側のプロンプトを調整する余地として残す。
- `chapter`フィールドのみで一致判定する(titleを見ない): 却下。将来複数の本が偶然同じchapter命名(`ch01`等、ごく一般的)になるケースで誤マッチする危険があり、titleでの絞り込み自体は妥当なため、比較の厳密さだけを緩めた。

**フォローアップ**: `find_task_path()`も同じ「見出し文字列の完全一致」方式で、organize-taskワークフロー側の表記揺れに対して同じ脆弱性を持っていたため、予防的に同じ正規化(`_normalize_whitespace`、`_normalize_title`から改名)を適用した。この修正が無い状態で実機確認のため`footprints_organize_cli`を手動再実行した際、既存タスクを「無い」と誤判定してorganize-task(`claude -p`)が1回余分に実行されてしまった(重複ファイルは作られず、既存タスクが更新される形で収束したため実害は無かったが、意図しない課金/クォータ消費が発生した)。この事象自体がフォローアップの必要性を裏付けている。

## 2026-12-31: タイトル表記揺れの対症療法(空白除去)から、根本側(構造化JSON返却)への切り替え

**背景**: ユーザーから「organize-bookのプロンプト側でtitle・ファイル名が決まっているのに、こちら側から追跡できないのが根本問題では。スクリプトが変更点をJSONで返すプロンプトにすれば追跡できるのでは」という指摘があった。調査の結果、`extract_book_info.py`・`organize.py`・`organize_book.py`(いずれもfootprintsヴォルト側、本リポジトリ外)はいずれも文字列を素通しするだけで書き換えていないことを確認した。表記が変わる箇所は一つだけ: organize-books.mdのステップ2.3で、Claude(LLM)が`extract_book_info.py`のJSON出力を読んでから`organize_book.py --title "..."`という新しいシェルコマンドを**自分で打ち直す**瞬間。ここはLLMの生成(非決定的)であり、本リポジトリのコードからは制御も予測もできない。

**決定**: ユーザーの提案を採用し、両リポジトリにまたがる構造化レスポンス対応を実装した。

1. `organize_book.py`(footprintsヴォルト): 移動後のfrontmatterを読み直し、`{"status": "success", "original_path", "new_path", "title", "chapter", "short_title"}`を1行JSONで標準出力に返すよう変更。
2. `organize-books.md`(footprintsヴォルト): ステップ2.3に「このJSONは転記するだけにし、値を見て打ち直さない」という指示と、その理由(タイトル打ち直しによる表記揺れの実例)を明記。完了報告(ステップ3)に、各ファイルのJSONを集約した`{"results": [...]}`を最終メッセージ末尾に単独で出力する要件を追加(ユーザー指示により「なぜJSONで返すか」の理由をプロンプト内に明記した)。
3. `repositories/claude_cli_repository.py`(本リポジトリ): `_run_claude()`を切り出し、新設の`run_organize_books_workflow()`が最終メッセージ末尾の`{.*}`を正規表現で抜き出してJSONパースし、`results`配列を返す(パース失敗時は空リストを返し、呼び出し元に「構造化結果が得られなかった」と伝える)。既存の`run_workflow()`(organize-task等)はbool一本のまま維持。
4. `services/footprints_organize_service.py`(本リポジトリ): `organize()`が、構造化結果が得られた場合は`original_path`のファイル名(`{book}_{chapter}_raw.md`、こちら側が決定的に生成した文字列なのでLLMの打ち直しを経由しない)をキーに`new_path`を直接引けるようにし、`find_organized_path()`(title検索)は構造化結果が無い場合のフォールバックに格下げした。

**検討した選択肢**:
- `find_organized_path()`の空白正規化(前回の対応)だけで済ませる: 却下(ただし残してある)。空白挿入以外の表記揺れ(将来別のパターンが起きる可能性)には対応できず、対症療法の域を出ない。構造化JSON返却の方が、そもそも「LLMが自由記述のtitleを打ち直す」という表記揺れの発生源そのものを(ほぼ)無くせるため、より根本的。
- organize-books.mdのtitle受け渡しをやめ、スクリプト側でfrontmatterから直接titleを再抽出する(Claudeが打ち直す必要自体を無くす): より完全な根治だが、`organize_book.py`の呼び出しインターフェース自体を変える大きめの変更になるため、今回は見送った。将来的な改善候補として残す。

**関連**: [[blockers]]

## 2026-12-31: book引数のNFC/NFD不一致を、個別箇所対応ではなく入口での一点正規化で解消する

**背景**: 構造化JSON対応後の実機確認で、整理済みのはずの`ch01`要約が再生成される新たな不具合が見つかった。調査の結果、原因はLLMのtitle打ち直し(前回の問題)ではなく、`book`引数自体のNFC/NFD不一致だった。Issue #9で`parse_chapter_name()`に対症療法を入れ、その後`find_organized_path()`・`find_task_path()`にも同様の対症療法(空白除去)を入れてきたが、この時点で「比較が発生する箇所ごとに後追いで気づいて直す」というモグラ叩きになっていることが明らかになった。

**決定**: 比較箇所を1つずつ直すのではなく、`book`という文字列が各サービスに**入ってくる入口**(`NotebookIngestService.ingest()`・`FootprintsOrganizeService.ensure_task()`/`organize()`)で`unicodedata.normalize("NFC", book)`を1回だけ適用し、以降の処理(章名抽出・footprints側のパス構築・キャッシュキー等)が全て同じ正規化形式の`book`を使うようにした。あわせて、`footprints_repository.py`の比較ヘルパー(`_normalize_for_match`)にもNFC正規化を追加し、過去の実行で既にNFC/NFD不一致のまま書き込まれてしまった既存データとの比較にも耐えられるようにした(入口対応だけでは「today以降に新しく作られるデータ」しか救えないため、既存データ向けの多重防御として残す)。

**検討した選択肢**:
- 気づいた比較箇所ごとに都度`_normalize_for_match`等を足していく(これまでの対応の延長): 却下。`book`という同じ文字列が複数のモジュール(`pdf_repository`・`footprints_repository`・`cache_repository`)を横断して生の文字列比較に使われている設計である以上、どこかの比較漏れは今後も起き続ける。入口で正規化してしまえば、新たな比較箇所が増えてもその心配がなくなる。
- `PdfRepository`/`CacheRepository`等、個々のリポジトリメソッド内で正規化する: 却下。呼び出し元によって一部だけ正規化済み・一部だけ未正規化のbookが混在する中間状態を作ってしまい、かえって混乱する。サービス層の入口1箇所に正規化を集約する方が見通しが良い。

**関連**: [[blockers]]

## 2026-12-31: ノートブック消失を専用例外(NotebookNotFound)による準正常ケースとして扱う

**背景**: 実機確認で`notebooklm use <id>`が「Notebook not found」エラーで`CalledProcessError`としてクラッシュし、トレースバックがそのまま表示された。ユーザーから「そのような場合は専用のExceptionを作って、ユーザーにわかるように準正常ケースとして対応してほしい」と明示的な指示があった。

**決定**:
- `models/exceptions.py`に`NotebookNotFound`例外を新設(既存の`QuotaExceeded`と同じ構成)。
- `repositories/notebooklm_cli_repository.py`の`_run()`に、既存の`QUOTA_ERROR_PATTERNS`と同様のパターンマッチ(`NOTEBOOK_NOT_FOUND_PATTERN = r"notebook not found"`)を追加し、該当時は生の`CalledProcessError`ではなく`NotebookNotFound`を送出する。
- `repositories/cache_repository.py`に`clear_notebook_and_sources(book)`を追加。`.notebook_id`と`.sources/`配下を削除するが、`.author`(ノートブックに依存しない、本自体の既知の事実)は残す。
- `services/notebook_ingest_service.py`の`_ensure_book_notebook()`で`NotebookNotFound`を捕捉し、クラッシュさせる代わりに(1)ログで何が起きたかを明示、(2)キャッシュを破棄、(3)新規ノートブックを作り直す、という自動復旧フローにした。

**検討した選択肢**:
- クォータ超過(`QuotaExceeded`)と同様に処理を打ち切ってユーザーに再実行を促す: 却下。クォータ超過は「待てば直る」一時的な制限だが、ノートブック消失は「待っても直らない」ため、再実行を促すだけでは同じ場所で再度クラッシュする。自動でキャッシュを破棄して作り直す方が、個人用ツールとしてユーザーの手間が少ない。

**関連**: [[blockers]]
