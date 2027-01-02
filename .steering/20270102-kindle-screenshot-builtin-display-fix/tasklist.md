# タスクリストと進捗状況

- [x] Issue作成(#20)
- [x] requirements.md / design.md 作成
- [x] `src/scpt/get_builtin_display_origin.js` を新規作成
- [x] `kindle2jpeg.scpt` のウィンドウ配置ロジックを内蔵ディスプレイ基準に変更
- [x] `README.md` のトラブルシューティングに一言追記
- [x] 実機検証(2枚構成・外部がメイン): `verify-builtin-display-fix`で撮影し、内蔵ディスプレイ上のKindle本文(目次ページ)が正しく撮影されることを確認(確認後テスト画像は削除)
- [x] 実機検証(2枚構成・外部がメイン、4ページ連続撮影): `verify-builtin-display-fix-2`で4ページ撮影し、いずれも内蔵ディスプレイ上のKindle本文(第1章、Location 395→416→439→455と順にページ送り)が欠けなく撮影されることを目視確認(確認後テスト画像は削除)
- [ ] 実機検証(1枚構成、回帰が無いこと) - 外部ディスプレイ未接続環境での確認は未実施(ユーザー側で必要に応じて実施)
- [x] PR作成(#21)
- [x] `/pr-review`指摘対応: try/on errorで保護、ループ外1回呼び出しの意図をコメント化(詳細は[[blockers]]・[[decisions]])
- [x] 修正後の実機再検証(`verify-review-fix`、2ページ撮影・ダイアログ出ず正常完了を確認)
