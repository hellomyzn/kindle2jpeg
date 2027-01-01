# design.md

## アプローチ

1. `git mv docs/dev/design docs/design`、`git mv docs/dev/sequence docs/sequence`で履歴を保ったまま移動する。
2. 移動後、`docs/design/*.md`・`docs/sequence/*.md`内の相対リンクを深さの変化に合わせて修正する。
   - `../design/...`・`../sequence/...`(design⇔sequence間)は兄弟ディレクトリのままなので**変更不要**。
   - `../development-guidelines.md` → `../dev/development-guidelines.md`(`development-guidelines.md`は`docs/dev/`に残るため)
   - `../architecture.md` → `../dev/architecture.md`(同上)
   - `../../workflow.md` → `../workflow.md`(`workflow.md`は`docs/`直下のまま。移動後は1階層浅くなる)
3. 移動先を参照している以下のファイルのパス記述を`docs/dev/design`→`docs/design`、`docs/dev/sequence`→`docs/sequence`に置換する。
   - `CLAUDE.md`(L22, L118、および分類節の記述)
   - `docs/dev/repository-structure.md`(ディレクトリツリー図、L21、L151の分類文)
   - `docs/dev/development-guidelines.md`(L187)
   - `.claude/skills/design-impl-check/SKILL.md`(description・本文複数箇所)
   - `.claude/skills/docs-consistency-check/SKILL.md`(L31)
4. `CLAUDE.md`の「永続的ドキュメントの分類」節を更新する。`design/`・`sequence/`の説明を「`docs/dev/`配下」のリストから外し、「`docs/`直下」側の説明に統合する。ただし`product-requirements.md`・`workflow.md`・`glossary.md`(プロダクト・利用者向け)と`design/`・`sequence/`(CLIの実装レベル仕様書)は性質が異なるため、一緒くたにせず「`docs/`直下(利用者向け+CLI仕様書)」「`docs/dev/`配下(アーキテクチャ・規約等の開発者向け文書)」のように書き分ける。
5. `grep -rn "dev/design\|dev/sequence"`で取りこぼしが無いか全体を再確認する。
6. コミットは「移動(git mv)」「リンク修正」「参照ファイル更新」で分け、1コミット=1変更の粒度を保つ。
7. `feature/20270101-docs-design-sequence-promotion` → `main`のPRを作成し、独立エージェントによる`/pr-review`を依頼する(本セッションでは実施しない旨をユーザーに伝える)。

## 検証方法

ドキュメントのみの変更でテスト対象コードが無いため、`grep`によるリンク切れ・パス文字列の網羅確認を検証手段とする。Markdownリンクの実際のレンダリング確認は手動(GitHub上のPRプレビュー)に委ねる。
