# タスクリストと進捗状況

- [x] AI活用セキュリティガイドラインを`development-guidelines.md`に追加(個人開発向けに翻案)
- [x] `docs/dev/design/`の全6設計書に「データフロー」節を追加、README.mdに対応表を追加
- [x] `docs/dev/design/_template.md`を新規作成
- [x] `CLAUDE.md`に技術スタック・開発コマンド早見表・CLI出力フォーマット変更の注意事項を追加
- [x] `write-tests` SKILL・development-guidelines.mdのテスト方針にケース列挙の推奨例を追加
- [x] `pr-review` SKILLのチェックリストを8項目→10項目に拡張(バグリスク・可読性を新設)、出力フォーマットを明文化
- [x] 「8項目チェックリスト」表記を関連ファイル全体で「10項目」に修正
- [x] feature/20261231-ai-doc-templates-alignment ブランチへコミット・push
- [x] PR #18作成、`/pr-review`による独立エージェントレビュー(指摘2件、いずれも軽微)
  - [重要度: 中] コミット単位が1つにまとまっている → 再pushは必須ではないとの指摘のため今回は対応せず、今後の運用で`git add -p`等によるコミット分割を徹底する
  - [重要度: 低] PR本文に`requirements.md`へのリンクが無い → PR #18の本文を修正して対応済み
- [x] pr-reviewの指摘・対応をPRコメントでやり取りするルールを`development-guidelines.md`/`pr-review` SKILLに追記(同PRに追加コミット)
- [x] ユーザー確認のうえmainへマージ
