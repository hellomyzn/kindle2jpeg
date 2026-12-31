# タスクリスト

- [x] requirements.md / design.mdの作成
- [x] ステップ1: `feature/20261231-cli-design-and-sequence-docs`ブランチを作成
- [x] ステップ2: 6CLI分の`docs/design/<cli名>.md`・`docs/sequence/<cli名>.md`・`docs/design/README.md`を作成(背景読み取りをforkに委譲、`make notebook`の合成呼び出し実態も正確に反映)
- [x] ステップ3: `CLAUDE.md`・`docs/repository-structure.md`に新設ディレクトリを反映
- [x] ステップ4: `docs-consistency-check`・`design-impl-check`の2 Skillを作成
- [x] ステップ5: `make test`で確認(124 passed、カバレッジ89.83%)
- [ ] ステップ6: PR作成(Issue #13をclose)、`/pr-review`で独立レビュー

## 完了条件

- [x] Issue #13の完了条件(6CLI分のdesign/sequence、README一覧、2 Skill)を満たしている
- [x] `make test`が成功する

## 補足: 作業中に追加された要望(docs/dev/への再編)

作業途中で「開発系のドキュメントはdocs/dev/のようなフォルダにまとめてほしい」という追加要望があり、同じ作業単位の中で対応した。

- `architecture.md`・`repository-structure.md`・`development-guidelines.md`・`design/`・`sequence/`を`docs/`直下から`docs/dev/`へ移動(「何を作るか・どう使うか」の`product-requirements.md`・`workflow.md`・`glossary.md`は`docs/`直下に残す)。
- `CLAUDE.md`・`README.md`・`Makefile`・全Skillからの参照パス、ドキュメント間の相対リンクを全て修正し、スクリプトでリンク切れが無いことを確認済み。
- `CLAUDE.md`の永続的ドキュメント分類・`docs/dev/repository-structure.md`のツリー・ファイル配置ルールを新構成に合わせて更新。
