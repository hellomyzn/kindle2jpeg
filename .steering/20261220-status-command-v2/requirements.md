# 要求内容: make status の拡張(footprints連携)

## 背景

[.steering/20261220-pipeline-design](../20261220-pipeline-design/requirements.md)で実装した`make status`は、kindle2jpeg内の`00_screenshot`/`01_pdf`/`02_done`の件数のみを表示していた(Issue [#2](https://github.com/hellomyzn/kindle2jpeg/issues/2))。footprints(Obsidianボルト)側の状態も合わせて見たいという要望が出たため拡張する。

## 要求事項

1. `00_screenshot`: 冊数 + タイトルリスト
2. `01_pdf`: 冊数 + タイトルリスト
3. footprintsの`obsidian/070.inbox/075.tasks/`のうち、tagsに`inbox/book`を含み`status`が`1.TODO`のものの件数 + ファイルリスト
4. footprintsの`obsidian/020.reference/books/`の要約済みファイルを本ごとにグルーピングし、タイトル数 + タイトルごとの要約(章)件数
5. kindle2jpeg側`02_done/<本名>/audio/`にAudio Overviewがある本の件数 + タイトルリスト

## 決定事項

- **本のグルーピング方法**: `020.reference/books/`のfrontmatter `title`フィールドは本によって章番号を含んだり含まなかったりする表記揺れがあることを確認した(例: 「おうちで学べるネットワークのきほん」は章番号なし、「おうちで学べるデータベースのきほん ch00」は章番号あり)。そのため、`title`フィールドではなく**ファイル名から`-chNN`サフィックスを除いたスラッグ**(例: `YYYYMMDD_solopreneur-ma-success-strategy-ch01.md` → `solopreneur-ma-success-strategy`)でグルーピングする。
- **実装言語**: Claude(LLM)は使わず、決定的なPythonスクリプトで実装する。
- **YAML frontmatterの読み取り**: 自前の正規表現パースは将来のフォーマット変化(例: `tags: [a, b]`のようなインライン記法への変更)で静かに誤判定するリスクがあるため採用しない。footprints自身が`python-frontmatter`/`PyYAML`に依存している実績に倣い、**PyYAML**を使う。
- **実行環境**: PyYAML依存を追加するため、既存のDockerイメージ(`img2pdf`/`pypdf`と同じコンテナ)に`pyyaml`を追加し、コンテナ内で実行する。footprintsのObsidianフォルダは`-v ~/projects/footprints:/footprints:ro`で**読み取り専用**マウントする(誤って書き換えないため)。
