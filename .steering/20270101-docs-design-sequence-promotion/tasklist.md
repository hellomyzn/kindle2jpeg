# tasklist.md

- [x] `feature/20270101-docs-design-sequence-promotion`ブランチを`main`から作成
- [x] `git mv docs/dev/design docs/design`
- [x] `git mv docs/dev/sequence docs/sequence`
- [x] `docs/design/*.md`の相対リンク修正(`../development-guidelines.md`→`../dev/development-guidelines.md`、`../../workflow.md`→`../workflow.md`)
- [x] `docs/sequence/*.md`の相対リンク修正(`../architecture.md`→`../dev/architecture.md`、`../../workflow.md`→`../workflow.md`)
- [x] `CLAUDE.md`更新(L22, L118、分類節)
- [x] `docs/dev/repository-structure.md`更新(ツリー図、L21、L151)
- [x] `docs/dev/development-guidelines.md` L187更新
- [x] `.claude/skills/design-impl-check/SKILL.md`更新
- [x] `.claude/skills/docs-consistency-check/SKILL.md` L31更新
- [x] `grep -rn "dev/design\|dev/sequence"`で取りこぼし確認(`.steering/`配下の過去の作業記録のみ残存、これは意図通り)
- [x] コミット分割(move / link修正 / 参照ファイル更新)
- [ ] PR作成(レビューは別エージェントで`/pr-review`実行、mainマージはユーザー判断)
