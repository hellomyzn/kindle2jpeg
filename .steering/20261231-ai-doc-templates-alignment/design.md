# 実装・検証アプローチ

## 方針

書籍の各テンプレートはいずれも「一般的なWebアプリ(HTTP API・DB・npm/TypeScript)」を前提にしているため、本プロジェクト(CLI/ファイルシステムベース、Python+AppleScript)にそのまま適用すると実態と乖離する。そのため、各テンプレートを次の基準で取捨選択した。

1. **概念は活かし、実装詳細は読み替える**: 「データフロー5段階トレース」「正常系/異常系/境界値の網羅」「構造化されたレビュー出力」のような概念レベルの価値は採用し、「DB書き込み」→「ファイルシステム書き込み」、「Jestのdescribe/it」→「既存のフラットなpytest関数」のように実装詳細を本プロジェクトの実態に合わせて翻訳する。
2. **既存の決定事項と矛盾する項目は採用しない**: Conventional Commits不採用(development-guidelines.md「Git規約」)、過度な抽象化を避ける方針、pytestの既存命名スタイルなど、過去に明文化された決定と矛盾する提案は採用理由が無い限り見送る。
3. **採用/不採用の理由を会話とドキュメントの両方に残す**: 同じ書籍を読み進める中で類似の提案が今後も来る可能性があるため、「なぜこの項目は採用しなかったか」を本steeringディレクトリと各ドキュメントの文脈に残す。

## 変更箇所

| # | 対象ファイル | 変更内容 |
|---|---|---|
| 1 | `docs/dev/development-guidelines.md` | 「AI活用セキュリティガイドライン」セクション新設 |
| 2 | `docs/dev/design/README.md`、`build_pdfs.md`、`footprints_organize.md`、`notebook_ingest.md`、`select_book.md`、`status.md`、`template.md` | 「データフロー」節追加、README.mdに対応表追加 |
| 2' | `docs/dev/design/_template.md`(新規) | 新規CLI設計書の雛形 |
| 3 | `CLAUDE.md` | 技術スタック一覧・よく使う開発コマンド早見表・CLI出力フォーマット変更時の注意事項を追加 |
| 4 | `.claude/skills/write-tests/SKILL.md`、`docs/dev/development-guidelines.md`(テスト方針) | 異常系に`None`/型不正を明記、ケース列挙の推奨例を追加 |
| 5 | `.claude/skills/pr-review/SKILL.md` | 8項目→10項目(バグリスク・可読性を新設)、出力フォーマット明文化 |
| - | `CLAUDE.md`、`docs/dev/development-guidelines.md`、`docs/dev/repository-structure.md` | 上記5の項目数変更に伴う「8項目チェックリスト」表記を「10項目」に一括修正 |

## 検証

- ドキュメント・Skill定義のみの変更でコード変更を伴わないため、`make test`等の自動テストは対象外。
- `grep -rn "8項目"`で参照漏れが無いことを確認済み(`.steering/`配下の過去ログは履歴のため対象外)。
- 各設計書の新設リンク(`README.md`のアンカー、`_template.md`へのリンク)は目視で確認。
