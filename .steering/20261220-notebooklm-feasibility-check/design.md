# 検証アプローチ

## 方針

`requirements.md`の検証項目1〜8を、番号順に**一つずつ**実行して結果を確認する。前の項目が「不可能」と判定された場合でも、依存しない後続項目があれば検証を続け、全体像を把握してから代替策を検討する。

## 環境準備

```bash
pip install notebooklm-py
```

- 初回実行時、Playwrightのブラウザ(Chromium, 約170MB)が自動ダウンロードされる想定。
- 認証方式は以下の順で試す:
  1. インタラクティブログイン(`notebooklm login`) - 最も手軽なため最初に試す
  2. 問題があればCookieインポート(`notebooklm login --browser-cookies chrome`)
  3. 長期運用を見据え、最終的にはマスタートークン認証への切り替えを検討(セッション切れの影響を受けにくいため)

## 検証手順(項目ごと)

### 項目1: インストール・認証
```bash
pip install notebooklm-py
notebooklm login
notebooklm whoami   # または同等のアカウント確認コマンド
```

### 項目2: ノートブック作成
```bash
notebooklm create --title "KindleTest_Chapter1"
```

### 項目3: PDFソース追加
サンプルの章スクショから手動で1つPDFを作り(既存の`kindle2jpeg.scpt`で撮ったJPEGをまとめる)、追加する。
```bash
notebooklm source add ./sample_chapter1.pdf
```

### 項目4: カスタムプロンプトで要約生成
```bash
echo "この章の要点を箇条書き3つで、具体例を含めて要約してください。" > summary_prompt.txt
notebooklm ask --prompt-file summary_prompt.txt
```

### 項目5・6: Audio Overview生成(カスタム指示 + 完了検知)
```bash
notebooklm generate audio "ポッドキャスト風に、初心者にもわかりやすく解説して" --wait
```
`--wait`なしの場合は生成状態のポーリング手段(ステータス確認コマンド)も合わせて確認する。

### 項目7: 任意フォルダへの保存
```bash
notebooklm download audio ~/Desktop/KindleTestOutput/chapter1_audio.m4a
```
要約についても同様にファイル保存できるか確認する(標準出力のリダイレクトで十分かも含め検討)。

### 項目8: バッチ処理
項目1〜7が個別に成功した場合のみ、2〜3章分をシェルスクリプトのループで連続実行し、エラーの有無を確認する。

## 結果の記録方法

- 各項目の結果(成功/失敗/条件付き)は`tasklist.md`のステータス欄に反映する。
- 想定外の挙動・回避策が必要だった場合は`decisions.md`を作成し、背景・検討した選択肢・採用した対処を記録する。
- 障害や中断が発生した場合は`blockers.md`を作成する。
