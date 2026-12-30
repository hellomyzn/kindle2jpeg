# タスクリスト

- [x] requirements.md / design.mdの作成(承認済みプランを転記)
- [ ] ステップ1: 雛形作成(`src/.env.example`・`common/`・`models/`・空の`repositories/`・`services/`・`controllers/`・`cli/`・`tests/`・`data/`への既存データ移動、`pyproject.toml`新設、`REPO_ROOT`カナリアテスト)
- [ ] ステップ2: chapters_template.py移行
- [ ] ステップ3: status.py移行
- [ ] ステップ4: select_book.py移行
- [ ] ステップ5: build_chapter_pdfs.py移行
- [ ] ステップ6: notebooklm_runner.py移行
- [ ] ステップ7: footprints_organize.py移行
- [ ] ステップ8: 旧`pipeline/`削除・`docs/`更新・`make test`追加

## 完了条件

- 全6本が新構成で動作し、`make notebook`のフルフローが実機で成功する。
- `make test`が通る。
- `docs/development-guidelines.md`・`docs/repository-structure.md`が新構成を反映している。
