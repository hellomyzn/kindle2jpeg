# 実装・検証アプローチ

詳しい経緯・比較検討は[[blockers]]・[[decisions]]を参照。ここでは実装の要点のみ記す。

## 変更対象

- `kindle2jpeg.scpt`
- `README.md`(設定パラメータ表)

## 実装方針

1. `screenshotRegion`の固定値宣言を削除し、代わりに`titleBarHeight`(上端オフセット、28pt)のみを定数として宣言する。
2. ウィンドウの`position`/`size`を設定する`tell window 1`ブロック内で、設定直後に`position`/`size`を再取得し`actualPosition`/`actualSize`として保持する。
3. `actualPosition`/`actualSize`から`screenshotRegion`を算出する:
   - x = `actualPosition`のx
   - y = `actualPosition`のy + `titleBarHeight`
   - width = `actualSize`の幅
   - height = `actualSize`の高さ - `titleBarHeight`
4. 以降の`screencapture -R`呼び出しは、算出済みの`screenshotRegion`をそのまま使う(呼び出し箇所自体は変更不要)。

## 検証方法

1. Kindleアプリで何らかの本を開いた状態で`osascript kindle2jpeg.scpt -b "テスト" -p 3`を実行。
2. 生成された3枚のJPEGを`sips`で寸法確認し、`(算出width)*2 x (算出height)*2`と一致することを確認。
3. 画像を目視し、ページ上端(タイトルバーが写り込んでいないか)・右端・下端(本文が欠けていないか)を確認。
