# タスクリスト: notebooklm-py 実現可能性検証

ステータス: `未着手` / `進行中` / `成功` / `失敗` / `条件付き成功`

| # | タスク | 対応する検証項目 | ステータス | メモ |
|---|---|---|---|---|
| 1 | `pip install notebooklm-py` を実行する | 1 | 成功 | コンテナ(`kindle2jpeg-notebooklm`)に`notebooklm-py[headless]`をインストール済み。ビルド成功、CLI動作確認済み |
| 2 | `notebooklm login` でログインする | 1 | 成功 | ホスト(Mac)で一度だけ`--master-token`でブラウザログイン実施。`~/.notebooklm-kindle2jpeg/`に認証情報保存。詳細は`decisions.md`参照 |
| 2.5 | コンテナにマウントして認証済み状態でコマンドが動くか確認 | 1 | 成功 | `docker run -v ~/.notebooklm-kindle2jpeg:/root/.notebooklm ... notebooklm auth check` / `notebooklm list` で26件のノートブック取得に成功。ブラウザなしで動作 |
| 3 | サンプル章PDFを1つ用意する(既存スクショから手動でPDF化) | 3の準備 | 成功 | 既存の実データを使用: `/Users/myzn/screenshots/KindleScreenshots/ソロプレナーの教科書/pdf/ソロプレナーの教科書_ch01.pdf`(18MB) |
| 4 | ノートブックを作成する(`notebooklm create`) | 2 | 成功 | コンテナから`notebooklm create "KindleTest_..." --use`で作成・コンテキスト設定まで成功 |
| 5 | サンプルPDFをソースとして追加する | 3 | 成功 | `notebooklm source add /data/....pdf --timeout 180`で成功(18MBのPDFでもOK) |
| 6 | カスタムプロンプトで要約を生成する(`ask --prompt-file`) | 4 | 成功 | 本文内容を正確に反映した箇条書き要約が返ってきた。引用[1][2]付き |
| 7 | カスタム指示付きでAudio Overviewを生成する(`generate audio`) | 5 | 進行中 | `--prompt-file`+`--language ja`+`--length short`+`--wait`でバックグラウンド実行中 |
| 8 | Audio Overview生成完了の検知方法を確認する(`--wait`/ステータス確認) | 6 | 進行中 | `--wait --timeout 560`で検証中。デフォルトtimeoutは1200秒 |
| 9 | 要約・Audio Overviewを任意のローカルフォルダに保存する | 7 | 成功 | `notebooklm download audio`で`~/Desktop/KindleTestOutput/`(プロジェクト外・コンテナ外)に有効なAAC(.m4a)として保存成功 |
| 10 | 2〜3章分でバッチ処理(ループ実行)を試す | 8 | スキップ | ユーザー判断によりスキップ(1冊で仕組みが確認できれば十分なため) |
| 11 | 検証結果を`docs/architecture.md`の「公式APIとの比較」表・既知のリスクに反映する | - | 成功 | 認証方式・実行環境セクションを実績ベースに更新済み |
| 12 | 本実装(`pipeline/`配下のスクリプト作成)に進むか判断する | - | 成功 | 全項目が実現可能と判明。次の`.steering`で実装方針を壁打ちする方針に決定 |
| 13 | スクショ→章ごとPDF化が実際に動作するか検証する(別の本で追加検証) | - | 成功 | `図解入門TCPIP`(478ページ)で検証。目次から各章の開始ページを特定し、`スクリーンショット番号=印刷ページ+23`というオフセットでchapter1(p1-54, 54ページ)を抽出、コンテナ内`img2pdf`でPDF化・ページ数一致を確認。末尾の白紙ページも原本通り正しく再現 |

## 完了条件

- タスク1〜9のステータスが確定している(成功・失敗いずれであっても判定が明確になっている)。
- 「失敗」「条件付き成功」の項目について、代替策の方向性が`decisions.md`に記録されている。
- タスク12で次のステップ(本実装へ進む/別方式を検討する)が決まっている。
