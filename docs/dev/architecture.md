# 技術仕様書

## パイプライン全体構成

本の自動化パイプラインは、**独立した2つのフェーズ**で構成される。両フェーズの間に人間によるレビュー・承認を挟み、誤った章分割のままNotebookLMに投入してしまう事故を防ぐ。

```mermaid
graph TD
    A[Kindleアプリ] -->|make screenshot| B["00_screenshot/本名/ にスクショが溜まる"]
    B -->|"make template (cli.template_cliがひな形を作成)"| C["00_screenshot/本名/00_pending/ に ch00・ch01・ch99 のひな形"]
    C -->|人間が原本を見ながら手動で仕分け| D{OK?}
    D -->|Yes: 人間が手動で移動| E["00_screenshot/本名/01_approved/章名/"]
    D -->|No| C
    E -->|"make pdf (PDF化・ページ数検証、cli.build_pdfs_cli)"| F["検証成功後: 元画像・00_pending/・01_approved/ を削除し 01_pdf/本名/ にPDFを生成"]
    F -->|"make notebook (cli.select_book_cliで1冊選択。ch00/ch99は対象外)"| G[NotebookLM ノートブック作成・ソース追加]
    G -->|notebooklm ask --prompt-file --json| H[章ごとの要約]
    G -->|notebooklm generate audio| I[Audio Overview]
    H --> J["footprints の 020.reference/books/ へドロップ → organize-bookワークフローで整理"]
    I --> K["01_pdf/本名/audio/ に保存(Obsidianとは紐付けない)"]
    J --> L["footprints の inbox/tasks/ へ「本を読む」タスク作成(既存ならスキップ) → organize-taskワークフローで整理"]
    K --> M{全章完了?}
    L --> M
    M -->|Yes| N[本のフォルダを 02_done/ へ移動]
    M -->|No(クォータ制限等で中断)| O[再度 make notebook で未処理分から再開]
```

詳細なフォルダ構成・各フェーズの仕様は[.steering/20261220-pipeline-design/design.md](../../.steering/20261220-pipeline-design/design.md)、実現可能性の検証記録は[.steering/20261220-notebooklm-feasibility-check](../../.steering/20261220-notebooklm-feasibility-check/requirements.md)を参照。初めてこのプロジェクトを操作する人向けの「いつ・誰が・何をするか」が分かる運用ワークフロー図は[docs/workflow.md](../workflow.md)を参照。

## ステージ別の技術選定

| ステージ | 技術 | 状態 |
|---|---|---|
| Kindleスクショ取得 | AppleScript(`screencapture`, System Events) | 実装済み(`src/scpt/kindle2jpeg.scpt`、`make screenshot`。保存先は`00_screenshot/<本名>/`) |
| 章ごとの画像振り分け・PDF化 | Python(`cli/template_cli.py`, `cli/build_pdfs_cli.py`、controllers/services/repositories層に分割) + コンテナ内処理(`img2pdf`/`pypdf`) | 実装済み(`make pdf`に統合)。図解入門TCPIP(445枚・7章)で欠落・重複なし、画像枚数とPDFページ数の完全一致を確認済み。ページ数検証に成功した場合のみ元画像を削除する安全設計。章ごとの画像振り分けはClaude Codeによる自動検出を試したが精度が低く廃止し、常に人間が手動で仕分ける方式に変更(詳細: [.steering/20261220-pipeline-design/decisions.md](../../.steering/20261220-pipeline-design/decisions.md)) |
| ノートブック作成・ソース追加 | [`notebooklm-py`](https://github.com/teng-lin/notebooklm-py)(非公式) | 実装済み(`cli/notebook_ingest_cli.py`、`make notebook`)。NotebookLMアカウントのトークン/クォータ制限により**1回の実行で1冊だけ**処理する(`cli/select_book_cli.py`で対話的に選択)。`ch00`/`ch99`は対象外 |
| 要約生成(カスタムプロンプト) | `notebooklm-py` の `ask --prompt-file --json` | 実装済み。`--json`を付けないと会話継続の案内文(`Continuing conversation...`等)が回答本体に混入するため`--json`で`answer`フィールドのみを取り出す(詳細: [.steering/20261230-notebooklm-ingest-pipeline/blockers.md](../../.steering/20261230-notebooklm-ingest-pipeline/blockers.md))。`source add`直後は索引付けが非同期のため、`source wait`で索引完了を待ってから呼び出す |
| Audio Overview生成(カスタム指示) | `notebooklm-py` の `generate audio` + `--prompt-file` | 実装済み。日本語・カスタム指示で生成(`--no-wait` + `artifact poll`で自前にポーリングし、経過時間をステータスバーに表示) |
| 要約・AudioLM・TODOの冪等性チェック | `cli/notebook_ingest_cli.py` / `cli/footprints_organize_cli.py` | 章ごとに要約(footprints上の生MDまたはorganize-book済みファイル)・Audio(ローカルファイル)の存在を個別に確認し、無いものだけ生成する。クォータ/レート制限を検知した場合は終了コード2で即座に打ち切り、次回実行時に未処理分から再開する |
| 要約の整理・保存 | footprintsの`.agents/skills/organize-book`ワークフロー(`organize-books.md`) | 実装済み。`claude -p`でワークフロー本文をヘッドレス実行(SKILL.mdはスラッシュコマンドとして機能しないため使わない。詳細は上記blockers.md) |
| 「本を読む」タスク作成 | footprintsの`.agents/skills/organize-task`ワークフロー(`organize-tasks.md`) + `inbox-book.md`テンプレート | 実装済み。タスクが既に存在する場合は重複作成しない(`task_already_exists`) |
| Audio Overviewの保存 | `notebooklm-py` の `download audio <path> --force`(位置引数。`--output`オプションは存在しない) | 実装済み。`01_pdf/<本名>/audio/`に保存し、本のフォルダごと`02_done/`へ移動する際に一緒に移動する。Obsidianとは紐付けない |

## 実行環境: コンテナ + ホスト初回ログインのハイブリッド構成

パイプラインの実行自体(`infra/Dockerfile`、`docker-compose.yml`、`Makefile`の`notebooklm`ターゲット)はコンテナ内で行う。ただし、Googleへの**初回ログインのみ**はホスト(Mac)で行う。

- コンテナ(Linux)にはGUI/ディスプレイがなく、Google OAuthログイン画面を描画できない(headlessでの自動ログインはGoogle側にブロックされる)。
- Xvfb+x11vnc+noVNCでコンテナ内に仮想ディスプレイを作りブラウザ操作をリモート表示する方式も技術的には可能だが、ログイン自体は月1回あるかないかの一度きりの作業であり、常時稼働部品を増やすコストに見合わないため採用しなかった(詳細は[decisions.md](../../.steering/20261220-notebooklm-feasibility-check/decisions.md)参照)。
- そのため「ホストで一度だけ認証情報を発行し、以降はコンテナにマウントして使い回す」構成とした。

### 認証方式

`notebooklm-py` は以下3方式に対応:

1. インタラクティブなPlaywrightログイン(デフォルト、初回Chromiumダウンロードあり)
2. 既存ブラウザからのCookieインポート(`login --browser-cookies chrome`)
3. **マスタートークン認証(`login --master-token`、採用)** — ブラウザでの認証は初回のみ。以降はブラウザなしでCookieを自己発行できるため、ヘッドレスサーバー/コンテナ向けと公式にも案内されている。

### 実際の運用手順(確立済み)

1. ホスト(Mac)で一度だけ: `NOTEBOOKLM_HOME=~/.notebooklm-kindle2jpeg notebooklm login --master-token --account <email>` を実行し、開いたブラウザでGoogleログインを完了する。
2. 生成された認証情報(`~/.notebooklm-kindle2jpeg/profiles/default/`)を、コンテナ実行時に`-v ~/.notebooklm-kindle2jpeg:/root/.notebooklm`でマウントする。
3. コンテナ内の`notebooklm`コマンドは、ブラウザなしでこの認証情報を使って動作する(`notebooklm auth check` / `notebooklm list`で動作確認済み)。

いずれもGoogleの内部(undocumented)APIを利用しているため、master tokenが失効・無効化された場合は手順1を再実行する必要がある。完全無人の自動化ではなく「半自動(認証切れ時のみホストでの手動再ログイン)」を前提とする。

## 技術的制約・既知のリスク

- **非公式ライブラリ依存**: `notebooklm-py`はGoogleの非公開APIを利用しており、予告なく仕様変更・停止される可能性がある。
- **非同期処理**: Audio Overview生成には数分かかる。`--wait`オプションでポーリング待機する。
- **1ノートブックあたりAudio Overviewの扱い**: NotebookLM Enterprise APIのドキュメントでは「ノートブックにつきAudio Overviewは1つまで」という制約が明記されている。`notebooklm-py`(非公式)でも同様の制約があるか未検証(要確認)。章ごとにノートブックを分ければ実質問題にならない想定。
- **利用規約リスク**: 非公式ライブラリの利用はGoogleの利用規約上グレーゾーン。個人の軽量な利用に留める。
- **料金/レート制限の把握**: 外部API・CLIを使う箇所は、無料枠を超えないよう上限を実装側にも反映する(`CLAUDE.md`「注意事項」参照)。現状把握している範囲:
  - `notebooklm-py`(無料・非公式): 明示的な課金は無いが、NotebookLMアカウント側のトークン/クォータ制限がある(1回の実行で1冊だけ処理する設計・Audio Overview同時実行1件までの制約はこの制限の実機確認に基づく、[development-guidelines.md](./development-guidelines.md)「並列化の方針」参照)。正確なクォータ値(回数・時間窓)はGoogle非公開のため未確定。クォータ超過を検知した場合は処理を打ち切り、再実行で再開する方式で対処している。
  - `claude -p`(Claude Code CLI、`footprints_organize_service.py`経由): 呼び出しごとに`--max-budget-usd`で予算上限を明示している(`Makefile`の`organize_budget`、デフォルト値あり)。無料枠ではなく実費が発生しうるため、上限フラグを外さないこと。

## 公式APIとの比較(採用しない理由)

| 項目 | NotebookLM Enterprise API | Gemini Notebook API (Public Preview) | notebooklm-py(採用) |
|---|---|---|---|
| 対象アカウント | Google Workspace Enterprise契約のみ | 個人Googleアカウント(Google AI Plus/Pro/Ultra含む) | 個人Googleアカウント |
| 料金 | $9/ライセンス/月 × 最低15ライセンス | プレビュー期間中無料 | 無料(MIT License) |
| 要約生成 | 対応 | 非対応(2026年12月時点) | 対応 |
| Audio Overview生成 | 対応 | 非対応(2026年12月時点) | 対応 |

個人利用かつ無料という要件を満たしつつ、要約・Audio Overview生成まで一気通貫で対応できるのは現時点で`notebooklm-py`のみ。公式のGemini Notebook APIが将来これらの機能に対応した場合は、移行を検討する([docs/product-requirements.md](../product-requirements.md)の制約を参照)。
