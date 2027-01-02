# 実装・検証アプローチ

## 調査結果(根本原因)

`screencapture -R`自体は全ディスプレイを跨ぐグローバル座標(Quartz座標系、原点は現在「メインディスプレイ」に設定されている方の左上)で動作する。`kindle2jpeg.scpt`は`System Events`でKindleウィンドウの`position`を`windowPosition`(既定`{10,20}`)に設定しているが、この座標は常にこのグローバル原点基準であり、**「メインディスプレイ」に設定されている方のディスプレイに配置される**。`screenshotRegion`はウィンドウの実測位置から動的算出される([[20261230-kindle-screenshot-full-capture-fix]]で対応済み)ため`screencapture`自体は正しくその領域を撮っているが、ウィンドウが外部ディスプレイ側に配置されてしまうため、撮影結果も外部ディスプレイ側になる。

実機(内蔵Retina + 外部ワイドモニタ、外部がメイン)で検証し、`osascript -l JavaScript`(JXA)から`NSScreen.screens`(AppKit)の`frame`と`CGDisplayIsBuiltin`(CoreGraphics)を使うと、追加ツール導入なしで内蔵ディスプレイの有無判定とグローバル原点座標の取得ができることを確認した。

```
osascript -l JavaScript -e '
ObjC.import("AppKit"); ObjC.import("CoreGraphics");
var screens = $.NSScreen.screens;
var mainH = screens.objectAtIndex(0).frame.size.height;
for (var i = 0; i < screens.count; i++) {
  var s = screens.objectAtIndex(i);
  var did = s.deviceDescription.objectForKey("NSScreenNumber").unsignedIntValue;
  if ($.CGDisplayIsBuiltin(did)) {
    var f = s.frame;
    (f.origin.x) + "," + (mainH - f.origin.y - f.size.height);
  }
}
'
```

検証環境での実測値: 内蔵ディスプレイのQuartzグローバル原点 = `{5120, 202}`(外部ワイドモニタがメイン・幅5120ptで左に配置されているため)。

NSScreenのCocoa座標系(原点は主ディスプレイの左下、Y上向き)とSystem Events/`screencapture -R`が使うQuartz座標系(原点は主ディスプレイの左上、Y下向き)は異なるため、`qy = mainScreenHeight - cocoaY - height`で変換する。`mainScreenHeight`は`screens[0]`(Cocoaのメインスクリーン、Quartzのメインディスプレイと一致)の高さ。

## 変更対象

- `src/scpt/get_builtin_display_origin.js`(新規、JXAヘルパー)
- `src/scpt/kindle2jpeg.scpt`
- `README.md`(トラブルシューティング注記への追記程度。`.env`変数表は変更なし)

## 実装方針

1. `src/scpt/get_builtin_display_origin.js`を新規作成する。内蔵ディスプレイが見つかればそのQuartzグローバル原点`"x,y"`を標準出力し、見つからない場合(内蔵ディスプレイが無いデスクトップMac等)やエラー時は`"0,0"`(=メインディスプレイ基準、従来動作)を出力する。
2. `kindle2jpeg.scpt`のウィンドウ位置・サイズ設定ブロック(101〜120行目)で、`position to windowPosition`を設定する直前に`do shell script "osascript -l JavaScript " & quoted form of (scptDirPosix & "/get_builtin_display_origin.js")`でオフセット`"x,y"`を取得し、`windowPosition`に加算してから`set position`する。
   - 1枚構成環境では内蔵ディスプレイ=メインディスプレイなのでオフセットは`{0,0}`となり、従来と同じ座標になる(後方互換)。
3. `screenshotRegion`の算出ロジック(実測値ベース)自体は変更不要(ウィンドウがどこに配置されてもその実測位置から正しく算出されるため)。
4. `README.md`の「⚠️ 注意事項・トラブルシューティング」に、複数ディスプレイ時は内蔵ディスプレイ側で自動的に撮影される旨を一言追記する。

## 検証方法

1. 内蔵+外部ディスプレイ2枚接続・外部をメインディスプレイに設定した状態でKindleアプリを開き、`osascript src/scpt/kindle2jpeg.scpt -b "verify-builtin-display-fix" -p 2`を実行。
2. 生成されたJPEGを目視し、内蔵ディスプレイに表示されていた本の内容が撮影されていることを確認する(外部ディスプレイ側の内容が写っていないこと)。
3. 検証用に撮影したテスト画像・フォルダは確認後に削除する。
4. 可能であれば1枚構成(外部ディスプレイを外す)でも実行し、従来通り動作することを確認する。
