---
name: tech-debt-review
description: 本プロジェクト(kindle2jpeg)の設計・リファクタリング候補・テスト戦略・技術的負債を定期的に棚卸しする(レビューのみ、実装はしない)
---

以下4観点で現状を棚卸しし、レポートしてください。**このSkillはレビューのみを行い、コード変更は行いません。** 対応が必要な指摘が見つかった場合は、個別に実装するのではなく「対応が必要な項目一覧」として報告し、まとまった作業になりそうなら`.steering/[YYYYMMDD]-[作業タイトル]/`を新規作成して着手することをユーザーに提案してください(`CLAUDE.md`の開発プロセスに従う)。

## 1. 設計レビュー

- `docs/dev/development-guidelines.md`の「レイヤーの責務」(`cli/` → `controllers/` → `services/` → `repositories/`)に違反する直接呼び出しが無いか(`cli/`から`services/`を直接呼ぶ等)。
- 外部依存境界(`NotebooklmCliPort`/`ClaudeCliPort`)以外に、新たにProtocol化すべき境界(将来壊れうる外部依存)が増えていないか。
- DI方式(`repo or RealRepo()`)から逸脱した生成パターンが紛れ込んでいないか。

## 2. リファクタリング候補

- `docs/dev/development-guidelines.md`「リファクタリング方針」の観点(パフォーマンス: 不要なI/O・subprocess呼び出しの重複、O(n²)処理)で気になる箇所を洗い出す。
- **スレッドセーフ性**: `services/notebook_ingest_service.py`のワーカースレッド周り(キャッシュファイル書き込み、`threading.Event`、`queue.Queue`)を中心に、共有状態への同時アクセスが新たに紛れ込んでいないか確認する。スレッド/非同期処理を使う箇所が増えていないかもあわせて確認する。
- 重複ロジック(複数ファイルで同じ処理が再実装されている箇所)。
- 推測のリファクタリング提案はしない。実際のコードを読んで具体的な箇所(ファイル:行)を指摘する。

## 3. テスト戦略の確認

- `PYTHONPATH=src/python python3 -m pytest --cov --cov-report=term-missing`を実行し、カバレッジが80%を割っていないか、割っている場合はどのモジュールか。
- 新しく追加されたrepository/service/controllerに、正常系/異常系/境界値が揃っているか(`docs/dev/development-guidelines.md`「テスト方針」参照)。
- `pyproject.toml`の`[tool.coverage.run] omit`に新たに追加すべき「テストしない」対象が増えていないか(安易に増やさない)。

## 4. 技術的負債の棚卸し

- `TODO`/`FIXME`コメント、および`docs/dev/architecture.md`「技術的制約・既知のリスク」に記載済みのリスク(`notebooklm-py`非公式依存等)の現状を確認する。
- 依存ライブラリ(`infra/Dockerfile`の`pip install`対象、ホスト側の`pytest`/`pytest-cov`)のメンテナンス状況に懸念が無いか(具体的なバージョン・CVEの調査は`/dependency-audit`に任せ、ここでは「調査が必要そうな兆候」の指摘に留める)。

## 報告形式

4観点それぞれについて「問題なし」または「指摘事項(ファイル:行、具体的な内容、対応要否)」を箇条書きで報告する。対応が必要な項目は優先度(今すぐ/次回でよい)を添える。
