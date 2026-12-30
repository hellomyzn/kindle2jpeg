# 要求内容

関連Issue: [#6](https://github.com/hellomyzn/kindle2jpeg/issues/6)

## 背景

`make notebook`で`book=`を省略すると、`pipeline/select_book.py`が`01_pdf/`配下の本を一覧表示し、番号を入力して選ぶ方式になっている。

## やりたいこと

番号入力ではなく、矢印キー(↑/↓)で選択してEnterで決定する対話的なメニューにしたい。

## 制約・注意点

- 標準ライブラリ + 最小限の依存の方針(`docs/development-guidelines.md`)に従い、追加の外部パッケージは入れない。`curses`(標準ライブラリ)で実装する。
- `make notebook`は`book=$$(python3 pipeline/select_book.py)`のように、Makefile側が標準出力を`$$()`で捕捉して本の名前を受け取る構造になっている。cursesはターミナルデバイスでないfdには初期化できないため、描画中は標準出力(fd 1)を`/dev/tty`へ一時的に差し替え、選択確定後に元のfd(パイプ)へ戻してから本の名前だけを書く必要がある。
- `input()`経由で発生した既知の不具合(プロンプト文字列が標準出力に混ざる)を再発させない設計にする。

## 成功の定義

- `make notebook`(`book=`省略)を実行すると、矢印キーで本を選びEnterで決定できる。
- 選択結果が`make notebook`に正しく渡り、意図した本が処理される(標準出力に余計な文字列が混ざらない)。
- キャンセル(qやEscなど)した場合はエラーで終了し、後続処理が走らない。
