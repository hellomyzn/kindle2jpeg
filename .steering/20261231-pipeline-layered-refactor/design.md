# パイプラインのレイヤードアーキテクチャ化(pipeline/ → src/配下、クリーンアーキテクチャ構成)

## Context

`pipeline/`配下は現在6本の独立したPythonスクリプト(計約1300行)で、お互いにimportし合わず、`REPO_ROOT`・`EXCLUDED_CHAPTERS`・`setup_logging()`・`chapter_name()`・`is_excluded()`・`target_chapters()`・`read_frontmatter_title_chapter()`などがファイルごとに重複定義されている。フェーズ2(NotebookLM投入)実装の過程で「ソースコードをsrc/配下に揃えたい」「クリーンアーキテクチャ(CLI/controller/service/repository/DTOモデル)で構成し、テストも書いていきたい。テスト方針もドキュメント化してほしい」という要望があり、複数回の壁打ちを経てこの構成に収束した。

`docs/development-guidelines.md`は現状「標準ライブラリ+最小限の依存に留め、過度な抽象化は避ける」という方針だが、本件はユーザーが意図的にこの方針を転換する決定であり、その理由をドキュメントに明記する。

過去の検証作業(`.steering/20261230-notebooklm-ingest-pipeline/decisions.md`決定2)で、footprintsヴォルト(ユーザーの実際のObsidianノート)への検証がユーザーの実データ7件を巣き込んだ事故があった。今回の変更はfootprints連携箇所を分割するため、`FOOTPRINTS_ROOT`を`.env`で上書き可能にして事故を防ぐ。

## 決定事項(壁打ちの末に確定)

- 配置先: `src/`配下に`pipeline/`という中間ラッパーディレクトリは作らない。
- レイヤー構成(クリーンアーキテクチャ): **`cli/`(エントリポイント) → `controllers/`(リクエスト処理・結果の整形) → `services/`(ビジネスロジック) → `repositories/`(データアクセス)**、横断的に`models/`(DTO)と`common/`(設定・ロギング)。
- コントローラ単位はフェーズ分け(phase1/phase2)ではなく、**コマンド単位(Makefile呼び出しと1:1)でフラット**に並べる。
- `logs/`・`kindle-screenshots/`・`prompts/`は**`src/data/`**という1つの親ディレクトリにまとめる。
- 設定値は`config.py`へのベタ書きではなく**`src/.env`**で管理する。
- footprintsヴォルトのパス(`FOOTPRINTS_ROOT`)は`.env`で上書き可能にする。
- テストスイートを追加し、テスト方針をdocs/に明文化する。

## パッケージ構成

```
src/
├── .env                                 # 設定値の実体(gitignore対象、個人の値)
├── .env.example                         # デフォルト値付きテンプレート(コミット対象)
├── common/                              # 設定読み込み・ロギングなど横断的な共通モジュール
│   ├── __init__.py
│   ├── config.py                        # .envを読み込み、REPO_ROOT/DATA_ROOT等の定数を公開
│   └── logging_setup.py                 # setup_logging(name, log_file), StatusLine
├── cli/                                 # 最薄のエントリポイント(argparse定義+終了コードのreturn/exitのみ)
│   ├── __init__.py
│   ├── template_cli.py                   # was pipeline/chapters_template.py
│   ├── build_pdfs_cli.py                 # was pipeline/build_chapter_pdfs.py
│   ├── status_cli.py                     # was pipeline/status.py
│   ├── select_book_cli.py                # was pipeline/select_book.py
│   ├── notebook_ingest_cli.py            # was pipeline/notebooklm_runner.py
│   └── footprints_organize_cli.py        # was pipeline/footprints_organize.py
├── controllers/                         # cliから渡された引数を受け、serviceを呼び、結果を
│   │                                     # 終了コード/表示用データへ変換する(6本、cli/と1:1対応)
│   ├── __init__.py
│   ├── template_controller.py
│   ├── build_pdfs_controller.py
│   ├── status_controller.py
│   ├── select_book_controller.py
│   ├── notebook_ingest_controller.py
│   └── footprints_organize_controller.py
├── services/                            # ビジネスロジック・オーケストレーション
│   ├── __init__.py
│   ├── chapter_template_service.py
│   ├── pdf_build_service.py
│   ├── status_service.py
│   ├── book_selection_service.py
│   ├── notebook_ingest_service.py
│   └── footprints_organize_service.py
├── repositories/                        # データアクセス・外部システム境界
│   ├── __init__.py
│   ├── screenshot_repository.py          # 00_screenshot/ アクセス
│   ├── pdf_repository.py                 # 01_pdf/ アクセス(Chapter一覧化・ページ数検証含む)
│   ├── done_repository.py                # 02_done/ アクセス(移動・pdf/サブフォルダ整理)
│   ├── cache_repository.py               # .notebook_id / .author / .sources/*.id
│   ├── notebooklm_cli_repository.py      # `notebooklm` CLIのsubprocessラッパー
│   ├── claude_cli_repository.py          # `claude -p` のsubprocessラッパー
│   ├── footprints_repository.py          # footprintsヴォルトの読み書き(要約・タスクファイル)
│   ├── footprints_status_repository.py   # footprintsの読み取り専用ダッシュボード集計
│   └── prompt_repository.py              # プロンプト解決順序(本別/章別/デフォルト)
├── models/                              # DTO
│   ├── __init__.py
│   ├── chapter.py                        # Chapter, parse_chapter_name(), is_excluded_chapter()
│   ├── book.py                           # Book
│   ├── notebook_context.py               # NotebookContext
│   ├── task_document.py                  # TaskDocument, TaskSection(汎用プリミティブ)
│   ├── generation_result.py              # ChapterStatus, ChapterOutcome, GenerationResult
│   └── exceptions.py                     # QuotaExceeded, PromptNotFoundError
├── data/                                # ランタイムデータ・資材(すべてGit管理対象外、.envのみ対象外から除外して個別管理)
│   ├── prompts/                          # pipeline/prompts/から移動
│   │   ├── summary_prompt.txt
│   │   └── audio_overview_prompt.txt
│   ├── kindle-screenshots/               # 既存の00_screenshot/01_pdf/02_done(中身は変更なし)
│   └── logs/                             # 既存のログ(中身は変更なし)
└── tests/
    ├── __init__.py
    ├── unit/                             # 純粋関数(モック不要)
    └── service/                          # リポジトリをモックしたサービス層テスト
```

`common`/`cli`/`controllers`/`services`/`repositories`/`models`/`tests`はいずれも`src/`直下の独立したトップレベルパッケージ(`pipeline`という束ねパッケージは作らない)。`data/`はコードを持たない、純粋なランタイム資材ディレクトリ。

## レイヤーの役割分担(クリーンアーキテクチャ)

`cli/` → `controllers/` → `services/` → `repositories/` という一方向の依存関係にする(`models/`はどのレイヤーからも参照可)。

- **`cli/`**: argparseの定義と`main()`のみ。パースした引数を対応する`controllers/`の1メソッドへそのまま渡し、戻り値(終了コード)を`SystemExit`する。業務ロジックは一切書かない。
- **`controllers/`**: `cli/`から渡された引数を受け取り、`services/`を呼び出し、結果(DTO)を元に何を標準出力へ表示するか・どの終了コードを返すかを決める。「リクエストを受けて、処理させて、応答を整形する」調整役。
- **`services/`**: ビジネスロジック本体(当初案のservices/と同じ中身)。リポジトリをコンストラクタ注入で受け取る。
- **`repositories/`**: データアクセス・外部プロセス呼び出し(ファイルシステム、`notebooklm`/`claude` CLI、footprintsヴォルト)。
- **`models/`**: DTO(dataclass)。

### 具体例: notebook_ingest

```python
# cli/notebook_ingest_cli.py — 最薄のエントリポイント
def main() -> int:
    parser = argparse.ArgumentParser(...)
    parser.add_argument("command", choices=["ingest"])
    parser.add_argument("--book", required=True)
    parser.add_argument("--log-file", type=Path, default=None)
    args = parser.parse_args()
    return NotebookIngestController().handle(book=args.book, log_file=args.log_file)

if __name__ == "__main__":
    raise SystemExit(main())
```

```python
# controllers/notebook_ingest_controller.py — serviceを呼び、結果を終了コードへ変換
class NotebookIngestController:
    def __init__(self, service: NotebookIngestService | None = None):
        self._service = service or NotebookIngestService.default()

    def handle(self, book: str, log_file: Path | None) -> int:
        setup_logging("notebook_ingest", log_file)
        result: GenerationResult = self._service.ingest(book)
        return result.exit_code
```

`services/notebook_ingest_service.py`以降は既存案(前回提示分)と同じ内容。他5本のコントローラも同じパターン(cliは引数を渡すだけ、controllerはserviceを呼んで結果を解釈するだけ)で、Makefile呼び出し単位(6本)とcli/controller/serviceがそれぞれ1:1対応する。`status`/`select_book`のようにフェーズを跨ぐものも、フェーズではなく「コマンド単位」で割り切るため迷いなく配置できる。

## 設定管理: `.env`方式

- `src/.env`(gitignore対象、個人の実際の値) / `src/.env.example`(コミット対象、デフォルト値付きテンプレート)の2ファイル構成。
- `common/config.py`が起動時に`.env`を読み込む。標準ライブラリのみで素朴なパーサーを実装(`KEY=VALUE`形式、`#`コメント・空行は無視)。外部ライブラリ(`python-dotenv`)は追加しない。
- 優先順位: 実際のシェル環境変数 > `.env`の値 > Pythonコード内のフォールバックデフォルト値。
- `.env`に置く値: `FOOTPRINTS_ROOT`、`AUDIO_TIMEOUT_SECONDS`、`SOURCE_ADD_TIMEOUT_SECONDS`、`AUDIO_POLL_INTERVAL_SECONDS`、`CLAUDE_DEFAULT_BUDGET`、`CLAUDE_ALLOWED_TOOLS`、`CLAUDE_DISALLOWED_TOOLS`。
- `.env`に置かない値(ドメイン固定・計算値): `REPO_ROOT`/`DATA_ROOT`/`PDF_ROOT`/`DONE_ROOT`/`SCREENSHOT_ROOT`(`__file__`からの計算値)、`EXCLUDED_CHAPTERS`(ch00/ch99という命名規則)、`EXIT_OK`/`EXIT_ERROR`/`EXIT_QUOTA_EXCEEDED`(プロトコル定数)。
- `QUOTA_ERROR_PATTERNS`正規表現は`common/config.py`ではなく`repositories/notebooklm_cli_repository.py`に置く(その CLIの出力解釈に特化した関心事のため)。

## 既存ロジックの移動先(要点)

`cli`/`controllers`を除く部分は前回案から変更なし。主な対応表:

| 新モジュール | 元の実装 |
|---|---|
| `models/chapter.py`(`Chapter`, `parse_chapter_name()`, `is_excluded_chapter()`) | 両スクリプトに重複していた`chapter_name()`/`is_excluded()`/`target_chapters()`を統合した唯一の実装 |
| `models/generation_result.py`(`ChapterStatus`, `ChapterOutcome`, `GenerationResult`) | `process_chapter()`の戻り値(bool)、`main()`内の手動集計 |
| `models/task_document.py`(`TaskDocument`, `TaskSection`) | `update_task_chapters()`の生`list[str]`操作(`_block_end`/`_chapter_present`)を汎用プリミティブ化 |
| `repositories/pdf_repository.py` | build_chapter_pdfs.pyの`page_num()`、notebooklm_runner.py/footprints_organize.pyの重複する章一覧化ロジック |
| `repositories/notebooklm_cli_repository.py` | notebooklm_runner.pyの`run()`と各`notebooklm`コマンド呼び出し |
| `repositories/claude_cli_repository.py` | footprints_organize.pyの`run_claude_workflow()` |
| `repositories/footprints_repository.py` | 両スクリプトに重複していた`read_frontmatter_title_chapter()`等 |
| `repositories/footprints_status_repository.py` | status.pyのフルYAML読み取り(書き込み系の`footprints_repository.py`とは分離) |
| `common/logging_setup.py` | 両スクリプトにほぼ同一実装で重複していた`setup_logging()`、`print_status()`/`clear_status()` |

## Python 3.9/3.12 両対応

- 全ファイルに`from __future__ import annotations`を一貫して付ける。
- `src/`配下の各パッケージ(`common`/`cli`/`controllers`/`services`/`repositories`/`models`/`tests`)に`__init__.py`を置く。
- 呼び出し方式を`python3 pipeline/x.py`から`python3 -m cli.x_cli`へ変更。
- Makefile冒頭で`export PYTHONPATH := $(PWD)/src`を1回宣言。`Dockerfile`に`ENV PYTHONPATH=/workspace/src`を追加(`COPY`は行わずbind mountのまま)。
- `common/config.py`の`REPO_ROOT`計算は`Path(__file__).resolve().parent.parent.parent`(`src/common/config.py` → `common/` → `src/` → リポジトリルート)。これを検証するユニットテスト(カナリア)を最初に書く。
- 実装の最初のステップで`docker run ... python3 -c "import common; print(common.__file__)"`のスモークテストを行う。

## 移行方針: スクリプトごとの段階移行(ビッグバンでない)

理由: `make notebook`は今日まさに実データを処理した、状態を持つ(キャッシュファイル・冪等性チェック・クォータ由来の再開)複雑なフローであり、一括書き換えは回帰の切り分けを困難にする。

推奨順序(影響範囲が小さい順 → 大きい順):

1. **雛形のみ**: `src/.env.example`・`src/common/`・`src/models/`・空の`src/repositories/`・`src/services/`・`src/controllers/`・`src/cli/`・`src/tests/`・`src/data/`(prompts/kindle-screenshots/logsを移動)を作成。`REPO_ROOT`カナリアテストを書く。Makefileはまだ変更しない。コミット。
2. **chapters_template.py**(最も単純)→ `cli/template_cli.py` + `controllers/template_controller.py` + `services/chapter_template_service.py` + `repositories/screenshot_repository.py`(一部)。Makefileの`template`ターゲットを更新。使い捨て本ディレクトリで確認してから実データへ。
3. **status.py**(読み取り専用)→ `cli/status_cli.py` + `controllers/status_controller.py` + `services/status_service.py` + `repositories/footprints_status_repository.py` + `pdf_repository.py`(読み取り部分)。新旧出力をバイト単位で突き合わせ。Makefileの`status`ターゲットを更新。
4. **select_book.py** → `cli/select_book_cli.py` + `controllers/select_book_controller.py` + `services/book_selection_service.py`。標準出力捕捉契約(選んだ本の名前のみ)を確認。`book=$$(...)`の行を更新。
5. **build_chapter_pdfs.py**(元ファイル削除を伴うためリスク高)→ `cli/build_pdfs_cli.py` + `controllers/build_pdfs_controller.py` + `services/pdf_build_service.py` + リポジトリ完成。使い捨てコピーで検証してから実データへ。Makefileの`pdf`ターゲットを更新。
6. **notebooklm_runner.py**(最も複雑)→ `cli/notebook_ingest_cli.py` + `controllers/notebook_ingest_controller.py` + `services/notebook_ingest_service.py` + 関連リポジトリ。全章完了済みの本でドライラン→1章残り→複数章残り、の順で確認(クォータ節約)。Makefileの該当行を更新。
7. **footprints_organize.py**(実際のObsidianヴォルトを書き換えるため最高リスク)→ `cli/footprints_organize_cli.py` + `controllers/footprints_organize_controller.py` + `services/footprints_organize_service.py` + `done_repository.py` + `claude_cli_repository.py` + `models/task_document.py`。`TaskDocument`/`update_task_chapters`はユニットテストを先に固め、`.env`の`FOOTPRINTS_ROOT`をスクラッチ用ヴォルトコピーに向けて検証してから実ヴォルトで確認。Makefileの2箇所を更新。
8. **旧`pipeline/`ディレクトリの削除**は、全6本の移行・Makefile更新・実機エンドツーエンド成功確認後、別コミットで行う(ロールバックしやすくするため)。

### Makefileの変更箇所(全7行、`cli.`配下の呼び出しに統一)

| 旧 | 新 |
|---|---|
| `python3 pipeline/chapters_template.py --book "$(book)"` | `python3 -m cli.template_cli --book "$(book)"` |
| `python3 pipeline/build_chapter_pdfs.py --book "$(book)"`(docker run内) | `python3 -m cli.build_pdfs_cli --book "$(book)"` |
| `python3 pipeline/status.py`(docker run内) | `python3 -m cli.status_cli` |
| `book=$$(python3 pipeline/select_book.py)` | `book=$$(python3 -m cli.select_book_cli)` |
| `python3 pipeline/notebooklm_runner.py ingest --book "$$book" --log-file "/workspace/$$log_file"`(docker run内) | `python3 -m cli.notebook_ingest_cli ingest --book "$$book" --log-file "/workspace/$$log_file"` |
| `python3 pipeline/footprints_organize.py --book "$$book" --budget $(organize_budget) --log-file "$$log_file" --ensure-task` | `python3 -m cli.footprints_organize_cli --book "$$book" --budget $(organize_budget) --log-file "$$log_file" --ensure-task` |
| `python3 pipeline/footprints_organize.py --book "$$book" --budget $(organize_budget) --log-file "$$log_file"` | `python3 -m cli.footprints_organize_cli --book "$$book" --budget $(organize_budget) --log-file "$$log_file"` |

ログファイルパスも`src/logs/`→`src/data/logs/`に、`01_pdf`等への参照も`src/kindle-screenshots/`→`src/data/kindle-screenshots/`に、Makefile内のパス変数(`FOOTPRINTS_DIR`マウント等)も実体パス変更に合わせて更新する。

## テストスイート

- 配置: `src/tests/`(`unit/`と`service/`に分割)。
- 設定: リポジトリルートに`pyproject.toml`を新設し、`[tool.pytest.ini_options]`で`testpaths = ["src/tests"]`・`pythonpath = ["src"]`を設定。
- Makefileに`test`ターゲットを追加: `python3 -m pytest`。
- **ユニットテスト対象(モック不要の純粋関数)**: `Chapter.parse_chapter_name()`/`is_excluded_chapter()`、`pdf_repository.page_num()`、**`TaskDocument`/`update_task_chapters()`の文字列操作**(最優先。現状テストゼロで実ヴォルトを直接書き換えている最もリスクの高いロジック)、`prompt_repository.resolve_prompt_file()`の解決順序、`footprints_repository.parse_title_chapter_frontmatter()`、`notebooklm_cli_repository.QUOTA_ERROR_PATTERNS`、`footprints_organize_service.build_task_draft()`、`common/config.py`の`.env`パーサー。
- **サービス層テスト(リポジトリをモック)**: `NotebookIngestService.process_chapter()`/`.ingest()`(冪等性スキップ、`QuotaExceeded`伝播)、`.generate_audio_with_progress()`(poll結果ごとの分岐)、`FootprintsOrganizeService.organize()`(organize-book呼び出し条件、task作成/更新、move_to_doneの条件)、`PdfBuildService.build()`(全OKかつpending空の2条件)。
- **コントローラ層の軽い動作確認**: `controller.handle()`に対しserviceをモックして、戻り値(`GenerationResult`等)が正しい終了コードに変換されることだけ確認する簡易テスト(薄いので厚いテストは不要)。
- **テストしない**: `cli/*.py`(argparseの`--help`が壊れていないかの簡易スモークのみ)、`select_book_cli.py`のcurses UIループと`/dev/tty`のfd切り替え(手動確認のみ)、外部CLIの終了コードをそのまま信頼するだけの箇所。

## ドキュメント更新

- `docs/development-guidelines.md`: 「標準ライブラリ+最小限の依存、過度な抽象化は避ける」を、新しいクリーンアーキテクチャ運用ルール(cli/controller/service/repository/modelそれぞれの責務、いつ新しいレイヤーの要素を追加するか)に置き換え、方針転換の理由を明記する。設定管理方針(`.env`/`.env.example`)、テストポリシー(上記3段階+`make test`)、`-m cli.X`呼び出し規約を明文化する。
- `docs/repository-structure.md`: `pipeline/`のツリーを新しい`src/`直下の構成(`common`/`cli`/`controllers`/`services`/`repositories`/`models`/`tests`/`data/`(prompts・kindle-screenshots・logs)/`.env`)に置き換える。
- `.gitignore`を更新: `src/kindle-screenshots/`→`src/data/kindle-screenshots/`、`src/logs/`→`src/data/logs/`、`src/.env`を追加(`.env.example`は対象外=コミットする)。
- `.steering/20261231-pipeline-layered-refactor/`(新設): `requirements.md`→`design.md`→`tasklist.md`。詳細な経緯はここに記録し、`docs/`は現状ルールのみ簡潔に保つ。

## 検証方法

- 各移行ステップごとに新旧動作を比較(status.pyはバイト単位、他は実データでの手動確認)。
- ステップ1直後: `docker run ... python3 -c "import common"`のスモークテストでimportパス解決を確認。
- `make test`でユニット・サービステストを実行(特に`TaskDocument`/`update_task_chapters`を重点的に)。
- 最終段階: `.env`の`FOOTPRINTS_ROOT`でスクラッチ用ヴォルトコピーを指定し、`make notebook`のフルフローを通してから実ヴォルトで最終確認する。
- 全6本移行・Makefile更新・実機エンドツーエンド成功確認後、旧`pipeline/`ディレクトリを別コミットで削除する。
