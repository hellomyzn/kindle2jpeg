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
- 異常系(例外系): 最低2ケース(例外が正しく送出される/伝播することを確認)
- 境界値: 該当する場合は最低1ケース(空リスト・空文字列、`ch00`/`ch99`のような境界的な入力等)

## 安全ルール

- `FOOTPRINTS_ROOT`に依存するコードは、必ず`monkeypatch`/`tmp_path`でテスト用の一時ディレクトリに向ける。実際のfootprintsヴォルト(ユーザーの実データ)には絶対に触れない。

## 完了確認

テスト追加後、`PYTHONPATH=src/python python3 -m pytest --cov --cov-report=term-missing`を実行し、追加したテストが通ること・対象ファイルのカバレッジが向上していることを確認してから報告してください。
