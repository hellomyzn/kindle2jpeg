# 要求内容

関連Issue: [#4](https://github.com/hellomyzn/kindle2jpeg/issues/4)、[#3](https://github.com/hellomyzn/kindle2jpeg/issues/3)

## 背景

フェーズ1(スクショ→章ごとPDF化)は実装・運用済み(`make screenshot` → `make template` → 人間が手動仕分け → `make pdf`)。
次はフェーズ2、`01_pdf/<本名>/`に揃った章PDFをNotebookLMに投入し、要約・Audio Overviewを生成して保存するところまでを実装する。

NotebookLM連携自体(`notebooklm-py`)は`.steering/20261220-notebooklm-feasibility-check/`で全項目実現可能と検証済み(ノートブック作成・PDFソース追加・カスタムプロンプト要約・カスタム指示Audio Overview生成・完了検知・ローカル保存・いずれも成功)。

## やりたいこと

1. `pipeline/notebooklm_runner.py`を実装する
   - `01_pdf/`配下の全ての本をバルクスキャン(`book=`引数は不要。デフォルトでバルク処理)
   - 各本の章PDF(`ch00`・`ch99`は要約・Audio Overview対象外)についてループ
     - ノートブック作成・PDFをソースとして追加
     - カスタムプロンプトで要約生成(`ask --prompt-file`)
     - カスタム指示でAudio Overview生成(`generate audio` + `--wait`)
2. `Makefile`に`make notebook`ターゲットを追加(コンテナ内で起動)
3. プロンプトファイルの解決順序を実装する(優先順: 章別 → 本別 → デフォルト)
4. 生成物の保存
   - Audio Overview: `02_done/<本名>/audio/<本名>_<章名>_audio.m4a`
   - 要約: footprintsの`020.reference/books/`へドロップ → `organize-book`スキルで整理
   - 1冊分の処理完了後、footprintsの`070.inbox/075.tasks/`に「本を読む」タスクを`inbox-book.md`テンプレートで作成 → `organize-task`スキルで整理
   - 全処理完了後、本のフォルダを`02_done/<本名>/`へ移動
5. Issue #3(要約生成時にタイトル・著者・章情報を明示し、title frontmatterの表記揺れを解消する)も合わせて対応する。プロンプトに本のタイトル・著者・章情報を含める設計にすること。

## 成功の定義

- `make notebook`で`01_pdf/`配下の本が1コマンドでNotebookLM要約・Audio Overview生成・保存まで一気通貫で処理される。
- ch00/ch99が要約・Audio Overview対象から正しく除外される。
- 要約frontmatterにタイトル・著者・章情報が正しく表記され、表記揺れがない(Issue #3)。
- トークン・コストを浪費する暴走が起きない設計になっている(フェーズ1の`make chapters`暴走の反省を踏まえる)。

## 未確定事項(ブロッカー)

- ~~要約用・Audio Overview用プロンプトの具体的な文面が未確定。~~ → ユーザーから受領済み。`pipeline/prompts/`に保存済み。

## 追加要件(2026-12-30、実機検証中にユーザーから追加指示)

NotebookLM・Audio Overview生成にはアカウント単位のトークン/クォータ制限があり、**バルク処理では最後まで完走できないことが分かっているため**、以下の方針に変更する。

1. **バルク処理の廃止**: `01_pdf/`配下の本を全件処理するのではなく、**1回の`make notebook`で1冊だけ**処理する。
2. **本の選定はコマンド実行時にユーザーに選ばせる**: `book=`引数で指定するのではなく、`01_pdf/`配下の本を一覧表示し、ユーザーに対話的に選ばせる。
3. **クォータ制限時のレジューム可能な設計**: Audio Overview生成などでクォータ制限に達した場合、エラーで異常終了するのではなく、そこまでの進捗を保持したまま処理を打ち切り、次回の`make notebook`実行時に未処理分だけ再開できるようにする。
4. **リソースごとの冪等性チェック(作り直し防止)**: 「要約」「Audio Overview」「『本を読む』TODOタスク」はそれぞれ独立に存在チェックを行い、**既に存在するものは作り直さず**、無いものだけ生成する(章単位の単一の完了マーカーに頼らない)。
