# タスクリスト: パイプライン実装

| # | タスク | ステータス | メモ |
|---|---|---|---|
| 1 | `kindle2jpeg.scpt`の保存先を`src/kindle-screenshots/00_screenshot/<本名>/`に変更 | 完了 | |
| 2 | `make run` を `make screenshot` に改名 | 完了 | |
| 3 | 既存データを`00_screenshot`/`01_pdf`/`02_done`構成に移行 | 完了 | 図解入門TCPIP→`01_pdf/`、ソロプレナーの教科書→`02_done/`(footprints側で処理完了済みと判断) |
| 4 | `.gitignore`に`src/kindle-screenshots/`を追加 | 完了 | |
| 5 | `pipeline/distribute_chapters.py`実装・新パス対応(承認済み章のスキップ機能含む) | 完了 | 図解入門TCPIPで動作確認済み |
| 6 | `pipeline/build_chapter_pdfs.py`実装・新パス対応(`01_pdf/<本名>/`へ出力) | 完了 | 図解入門TCPIP全7章で検証済み(画像枚数とPDFページ数が完全一致) |
| 7 | Dockerfileに`img2pdf`, `pypdf`を追加 | 完了 | |
| 8 | `make pdf book="..."`に統合(distribute→build-pdfsを1コマンドで、冪等) | 完了 | |
| 9 | レビュー用フォルダ名`00_pending` / `01_approved`、章命名規則`ch00`/`ch01-chNN`/`ch99` | 完了 | |
| 10 | 図解入門TCPIPで実際に`make pdf`→人間レビュー→`make pdf`の流れを確認 | 完了 | 445枚の画像から欠落・重複なくPDF化。`01_pdf/図解入門TCPIP/`に8PDF生成済み |
| 11 | `docs/architecture.md`・`docs/repository-structure.md`を最終構成に合わせて更新 | 完了 | README.mdの保存先パス記述も合わせて更新 |
| 12 | `README.md`から全体フローのドキュメントを参照できるようにする | 完了 | |
| 13 | `pipeline/notebooklm_runner.py`(フェーズ2本体)を実装 | 未着手 | プロンプト内容の提供待ち。`01_pdf/`をバルク処理し`02_done/`へ移動。ch00/ch99は対象外 |
| 14 | footprintsへの要約ドロップ・`organize-book`呼び出し処理を実装 | 未着手 | |
| 15 | footprintsへの「本を読む」タスク作成・`organize-task`呼び出し処理を実装 | 未着手 | `inbox-book.md`テンプレート+`Untitled6.md`の実例を参考に実装 |
| 16 | `make chapters`: Claude Codeをヘッドレス起動して目次からchapters.jsonを自動生成 | 完了 | `claude -p ... --allowedTools "Read,Write,Glob" --verbose`。「スモールビジネスの教科書」で動作確認済み(章扉ページで境界の正確性も目視確認) |
| 17 | `pipeline/split_long_chapters.py`: 上限ページ数(`max_pages`, デフォルト30)を超える章を均等分割 | 完了 | `ceil(ページ数/上限)`で分割数を決め、余りを先頭から配る均等分割。命名は`<章名>-0`, `<章名>-1`...(0始まり)。`make chapters`に自動組み込み |
| 18 | `distribute_chapters.py`/`build_chapter_pdfs.py`のNFC/NFD文字正規化バグを修正 | 完了 | macOSはファイル名をNFD、シェル引数はNFCで渡るため、globパターンに本の名前を埋め込むのをやめ`*_Page*.jpg`に変更して解決 |
| 19 | `pipeline/status.py` / `make status`: 各ステージの本の件数等を表示 | 完了 | Issue [#2](https://github.com/hellomyzn/kindle2jpeg/issues/2)として要望を記録した上で実装 |

## 完了条件

- 図解入門TCPIPで「振り分け→人間レビュー→PDF化→削除」の一連の流れが実際に成功する。(✅達成)
- `docs/`配下のドキュメントとREADMEが最終構成を正しく反映している。
- 長い章が適切に分割され、NotebookLMの要約・Audio Overviewが薄まらないようにする。(✅達成)
