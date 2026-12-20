# 設計: make status v2(実装済み)

## 実行方法

```bash
make status
```

内部的には以下を実行する(コンテナ内、footprintsを読み取り専用マウント)。

```bash
docker run --rm \
  -v $(PWD):/workspace \
  -v ~/projects/footprints:/footprints:ro \
  -w /workspace \
  kindle2jpeg-notebooklm \
  python3 pipeline/status.py
```

## `pipeline/status.py` の構成

| 関数 | 内容 |
|---|---|
| `print_kindle_stage("00_screenshot", ...)` | `src/kindle-screenshots/00_screenshot/`配下の本のフォルダ名を列挙 |
| `print_kindle_stage("01_pdf", ...)` | 同様に`01_pdf/`を列挙 |
| `print_kindle_stage("02_done", ...)` | 同様に`02_done/`を列挙(Issue #2 の要望に合わせて追加) |
| `print_inbox_book_todo()` | `/footprints/obsidian/070.inbox/075.tasks/**/*.md`を再帰的に読み、frontmatterの`tags`に`inbox/book`を含み`status`に`1.TODO`を含むものを列挙 |
| `print_summarized_books()` | `/footprints/obsidian/020.reference/books/**/*.md`を読み、ファイル名(`^\d{8}_(.+?)(?:-ch\d+)?\.md$`)からスラッグを抽出してグルーピングし、タイトルごとの件数を表示 |
| `print_audio_books()` | `src/kindle-screenshots/02_done/<本名>/audio/*.m4a`が存在する本を列挙 |

frontmatterの読み取りは`read_frontmatter()`で行う。ファイル先頭が`---`で始まる場合に2つ目の`---`までをYAMLとして`yaml.safe_load()`する(PyYAML)。パースに失敗した場合は空dictを返し、処理を止めない(1ファイルの異常で全体がクラッシュしないように)。

## 動作確認結果(2026-12-20)

```
=== 00_screenshot (スクショ・章振り分け中) : 1冊 ===
  - スモールビジネスの教科書

=== 01_pdf (PDF化完了・NotebookLM投入待ち) : 1冊 ===
  - 図解入門TCPIP

=== footprints: inbox/book タグのTODOタスク : 8件 ===
  (8ファイルのパスを列挙)

=== footprints: 要約済みの本 : 28タイトル ===
  (タイトルごとの要約件数を列挙。例: solopreneur-ma-success-strategy: 9件)

=== Audio Overview化済みの本 : 0冊 ===
```

既存の28タイトルの要約・8件のTODOタスクを正しく検出できることを確認した。

## 今後の拡張候補(未実装)

- `01_pdf`/`02_done`にも、章ごとのPDF件数を表示する(現状は冊数のみ)
