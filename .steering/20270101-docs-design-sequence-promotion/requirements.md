# requirements.md

## 背景

`docs/dev/design/`(CLIごとのAPI仕様書)・`docs/dev/sequence/`(Mermaidシーケンス図)を、`docs/dev/`配下から`docs/`直下(`docs/design/`・`docs/sequence/`)へ移動してほしいという要望がユーザーから挙がった。

## 要求内容

- `docs/dev/design/` → `docs/design/`
- `docs/dev/sequence/` → `docs/sequence/`
- 上記移動に伴い、各ファイル内の相対リンク、および移動先を参照している他ドキュメント(`CLAUDE.md`・`docs/dev/repository-structure.md`・`docs/dev/development-guidelines.md`・`.claude/skills/design-impl-check/SKILL.md`・`.claude/skills/docs-consistency-check/SKILL.md`)のパス記述を整合させる。
- `CLAUDE.md`の「永続的ドキュメントの分類」節(`docs/`直下=プロダクト・利用者向け / `docs/dev/`配下=開発者向け、2026-12-31時点のルール)も、`design/`・`sequence/`の所属変更に合わせて更新する。

## 制約

- git履歴を保つため`git mv`を使う。
- `design/`↔`sequence/`間の相互リンク(`../design/...`・`../sequence/...`)は移動後も兄弟ディレクトリのままなので変更不要。一方、`docs/dev/`配下の他ファイル(`architecture.md`・`development-guidelines.md`)や`docs/workflow.md`への相対パスは深さが変わるため修正が必要。
- コード変更は伴わないが、`docs/`の恒久的な方針(`CLAUDE.md`の分類ルール)に影響するため、CLAUDE.mdに定める軽量な例外(ブランチ・PR省略)は適用せず、通常のフル手順(ブランチ作成・PR作成・レビュー)に従う。
