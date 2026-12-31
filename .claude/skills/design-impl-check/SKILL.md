---
name: design-impl-check
description: docs/dev/design・docs/dev/sequenceの内容が、CLI/controllers/servicesの実装と一致しているかを確認する(レビューのみ、実装はしない)
---

`docs/dev/design/*.md`(CLIごとのAPI仕様書)・`docs/dev/sequence/*.md`(Mermaidシーケンス図)の内容を、対応する`src/python/cli/*.py`・`controllers/*.py`・`services/*.py`の実装と突き合わせてください。**レビューのみを行い、ドキュメント・コードの修正は行いません。** [`docs-consistency-check`](../docs-consistency-check/SKILL.md)との違い: こちらは「設計書/シーケンス図 vs 実装」のペアに特化し、`docs-consistency-check`は`docs/`全体の内部一貫性(リンク切れ・用語揺れ等)を見る。スコープを分け、重複させない。

## チェック観点

対象のCLI(`template`・`build_pdfs`・`status`・`select_book`・`notebook_ingest`・`footprints_organize`)ごとに、以下を確認する。

1. **引数の一致**: `docs/dev/design/<cli名>.md`の「引数・オプション」表に書かれた引数名・必須/任意・デフォルト値が、`src/python/cli/<cli名>_cli.py`の実際の`argparse`定義(`add_argument`)と一致しているか。
2. **呼び出し順の一致**: `docs/dev/sequence/<cli名>.md`のMermaid `sequenceDiagram`に描かれているcontroller→service→repositoryの呼び出し順・分岐が、実際のコード(`controllers/<cli名>_controller.py`→`services/<対応するservice>.py`)の処理順と一致しているか。
3. **依存関係の一致**: `docs/dev/design/<cli名>.md`「依存関係」に書かれている外部プロセス呼び出し(`notebooklm`/`claude` CLI)・`.env`変数が、実際のサービス層の実装と一致しているか。
4. **新規差分の検出**: `cli/`・`controllers/`・`services/`に新しい引数・メソッド・CLIが追加/削除されたのに、対応する`docs/dev/design/*.md`・`docs/dev/sequence/*.md`が更新されていないものが無いか(`git log`で該当ファイルの更新日時を比較してもよい)。
5. **`make notebook`合成フローの整合性**: `docs/dev/design/notebook_ingest.md`・`select_book.md`・`footprints_organize.md`に書かれている`make notebook`の合成呼び出し順(`select_book_cli`→`footprints_organize_cli --ensure-task`→`notebook_ingest_cli`→`footprints_organize_cli`)が、実際の`Makefile`の`notebook`ターゲットと一致しているか。

## 報告形式

CLIごとに「問題なし」または「指摘事項(ファイル:行、実装側の該当箇所、ズレの内容、修正案)」を報告してください。
