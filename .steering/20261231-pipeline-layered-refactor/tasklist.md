# タスクリスト

- [x] requirements.md / design.mdの作成(承認済みプランを転記)
- [x] ステップ1: 雛形作成(`src/.env.example`・`common/`・`models/`・空の`repositories/`・`services/`・`controllers/`・`cli/`・`tests/`・`data/`への既存データ移動、`pyproject.toml`新設、`REPO_ROOT`カナリアテスト)
- [x] ステップ2: chapters_template.py移行
- [x] ステップ3: status.py移行
- [x] ステップ4: select_book.py移行
- [x] ステップ5: build_chapter_pdfs.py移行
- [x] ステップ6: notebooklm_runner.py移行(実機: テスト本でノートブック作成〜Audio Overview生成〜02_done移動まで確認、生成物は削除済み)
- [x] ステップ7: footprints_organize.py移行(TaskDocumentのユニットテスト→サービス層のモックテスト→スクラッチ用ヴォルトでの実機検証の順で実施)
- [x] ステップ8: 旧`pipeline/`削除・`docs/`更新・`make test`追加

## 完了条件

- [x] 全6本が新構成で動作し、`make notebook`のフルフローが実機で成功する(テスト本での実機検証で確認)。
- [x] `make test`が通る(ユニットテスト15件)。
- [x] `docs/development-guidelines.md`・`docs/repository-structure.md`が新構成を反映している。

## 補足: 移行完了後のドキュメント総点検(2026-12-31)

上記8ステップのコミット後、ユーザーから「ドキュメント全体を整理し、今後の開発でAIが困らないか確認してほしい」という依頼を受け、`docs/`配下・README.md・`kindle2jpeg.scpt`を横断的に見直した。見つかった不整合:

- **`kindle2jpeg.scpt`の`saveToLocation`が旧パス`src/kindle-screenshots/00_screenshot/`のままだった**(本移行のステップ1で実体を`src/data/kindle-screenshots/`へ移したが、AppleScript側の更新が漏れていた)。ステップ8で移行用シンボリックリンクを削除したことで、このまま放置すると`make screenshot`が壊れる状態だった。実機確認のうえ`src/data/kindle-screenshots/00_screenshot/`へ修正。
- `README.md`の`saveToLocation`説明・保存先の例も同様に旧パスのままだったため修正。
- `docs/development-guidelines.md`の命名規則セクションが実装と異なる命名(`<BookName>_Chapter<N>.pdf`等)のままだったため、実際の命名(`<本名>_<章名>.pdf`、章名は`ch00`〜`ch10`・`ch99`)に合わせて修正。
- `docs/workflow.md`・`docs/architecture.md`のMermaid図に旧スクリプト名(`chapters_template.py`、`select_book.py`)や、`template`/`pdf`分離前の古いコマンド説明(「make pdf (2回目)」)が残っていたため、現行のコマンド名(`cli.template_cli`等)に更新。

教訓: AppleScript(`kindle2jpeg.scpt`)はPython側の移行作業(ステップ1〜8)のレビュー対象に含めていなかったため、パス変更の影響範囲から漏れた。今後、`src/`配下のデータ実体パスを変更する際は、Python以外の実行ファイル(AppleScript等)・ドキュメント内の具体的パス例もあわせて確認すること。
