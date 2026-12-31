---
name: write-tests
description: 本プロジェクト(kindle2jpeg)のテスト方針に沿って、指定したクラス/メソッドのpytestテストを作成する
---

対象(`$ARGUMENTS`)のpytestテストを、`docs/dev/development-guidelines.md`の「テスト方針」に従って作成してください。

## 配置の判断

- `src/python/tests/unit/`: モック不要な純粋関数・クラス、またはファイルシステムのみを扱うrepository。
  - repositoryのテストは、対象モジュールの`PDF_ROOT`等のルート定数を`monkeypatch.setattr`で`tmp_path`に差し替え、実ファイルを使って検証する(モックは使わない)。`src/python/tests/unit/test_pdf_repository.py`・`test_footprints_repository.py`を参考にする。
- `src/python/tests/service/`: service層。コンストラクタ注入されるrepositoryを`unittest.mock.MagicMock`でモックし、分岐(冪等性スキップ、例外伝播、クォータ超過時の打ち切り等)を検証する。`src/python/tests/service/test_notebook_ingest_service.py`の`make_service(...)`ヘルパーのパターンを参考にする。
- controller層も対象(`cli/*.py`とcurses UI・外部CLIの終了コードをそのまま信頼するだけの箇所以外はテスト対象)。serviceをモックし、標準出力への表示内容・終了コードを検証する。

## ケース設計(必須)

- 正常系: 最低2ケース
- 異常系(例外系): 最低2ケース(例外が正しく送出される/伝播することを確認。`None`や想定外の型を渡した場合も対象に含める)
- 境界値: 該当する場合は最低1ケース(空リスト・空文字列、`ch00`/`ch99`のような境界的な入力等)

### 呼び出し時の書き方(推奨)

分岐が多い関数・条件が複雑な関数をテストする際は、`$ARGUMENTS`で対象を指定するだけでなく、正常系・異常系・境界値それぞれで網羅してほしい具体的なケースを列挙すると、意図したケースの抜け漏れが減る。例:

```
services/pdf_build_service.py の PdfBuildService.build のユニットテストを生成してください。
以下のケースを網羅すること:
【正常系】
- 全章が正常にPDF化され、画像枚数とページ数が一致する
- 一部の章が画像0枚でスキップされる
【異常系】
- 対象の本が00_screenshot/に存在しない
- 画像枚数とPDFページ数が一致しない章がある(mismatch)
【境界値】
- 00_pending/に未承認の章が1件だけ残っている場合
```

テストファイル名は既存の命名(`test_<対象モジュール名>.py`)に合わせ、既存ファイルがあれば新規ファイルを作らず追記する。

## 安全ルール

- `FOOTPRINTS_ROOT`に依存するコードは、必ず`monkeypatch`/`tmp_path`でテスト用の一時ディレクトリに向ける。実際のfootprintsヴォルト(ユーザーの実データ)には絶対に触れない。

## 完了確認

テスト追加後、`PYTHONPATH=src/python python3 -m pytest --cov --cov-report=term-missing`を実行し、追加したテストが通ること・対象ファイルのカバレッジが向上していることを確認してから報告してください。
