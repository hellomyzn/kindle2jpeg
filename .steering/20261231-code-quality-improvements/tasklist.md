# タスクリスト

- [x] requirements.md / design.mdの作成
- [x] ステップ1: `notebooklm_cli_repository.py`・`claude_cli_repository.py`にProtocol導入、サービス層の型ヒント切り替え(既存51件のテストが通ることを確認)
- [x] ステップ2: `pytest-cov`導入(`pyproject.toml`、`Makefile`の`test`ターゲット更新)、`omit`設定、現状カバレッジの詳細確認(導入直後52%)
- [x] ステップ3: 不足テスト(正常系/異常系/境界値)を追加し、カバレッジ80%以上を達成(15ファイル新規追加、本番コードは無変更。最終89.83%、124件パス)
- [x] ステップ4: `docs/development-guidelines.md`へ方針追記(インターフェース・CLAUDE.md運用・テスト方針)
- [x] ステップ5: `CLAUDE.local.md`雛形作成・`.gitignore`追記
- [x] ステップ6: テスト生成Skill新設(`.claude/skills/write-tests/SKILL.md`)
- [x] ステップ7: `make test`相当(`pytest --cov --cov-report=term-missing`)実行で最終確認。124 passed、カバレッジ89.83%(fail_under=80達成)

## 完了条件

- [x] 全ステップ完了、`make test`がカバレッジ80%以上で成功する(89.83%)
- [x] `docs/development-guidelines.md`が今回の3方針(インターフェース・CLAUDE.md運用・テスト方針)を反映している

## 補足: 作業中に追加された要望への対応

作業途中で以下の追加要望があり、同じ作業単位の中で対応した。

- 既存コードからの逆引きで「命名規則(コード識別子)」「例外処理の方針」が未文書化だったことが判明 → `docs/development-guidelines.md`に新設。
- リファクタリング時はパフォーマンス観点も見ること → `docs/development-guidelines.md`「リファクタリング方針」に明記、feedbackメモリにも保存。
- 外部API/サービスの料金・レート制限を把握し無料枠内で完結させること → `CLAUDE.md`注意事項に一般ルールとして追加、`docs/architecture.md`に現状把握済みの制限(notebooklm-pyのクォータ、`claude -p`の`--max-budget-usd`)を記録。
- 「設計レビュー/リファクタリング/テスト戦略/技術的負債棚卸し/CVE点検」の定期Skill化 → `.claude/skills/tech-debt-review/`・`.claude/skills/dependency-audit/`を新設。`/schedule`による自動実行は見送り、手動呼び出し(`/tech-debt-review`・`/dependency-audit`)のみとする(ユーザー確認済み)。
- リファクタリング時はスレッドセーフ性も確認すること → `docs/development-guidelines.md`「リファクタリング方針」・`tech-debt-review` Skillに明記、feedbackメモリも更新。
- 「指示範囲外への波及リスクとAI出力のレビュー原則」(Subagent実行後の4ステップ検証ルーティン、AI出力レビューチェックリスト) → `CLAUDE.md`「開発プロセス」に新設。feedbackメモリにも保存し、以後のsubagent/fork実行後に毎回適用する。
- steering→ブランチ作成→実装→PR→別エージェントレビューのワークフロー化、ブランチ・コミットルールの制定 → `CLAUDE.md`「開発プロセス」・`docs/development-guidelines.md`「Git規約」に反映。`main`/`develop`/`feature/[YYYYMMDD]-[作業タイトル]`の3ブランチ構成を採用し、`develop`ブランチと本作業用の`feature/20261231-code-quality-improvements`ブランチを作成、本セッションの未コミット変更を`main`から退避した。
- 「AI生成コードの過剰設計と分業レビュー体制」の観点追加 → `CLAUDE.md`のレビューチェックリストを5項目→8項目に拡張(セキュリティリスク・過剰設計・テスト漏れを追加、パフォーマンス・規約準拠は既存項目と統合)。「AIを一次フィルタとして使う分業体制」の考え方を明文化。
- hooksによるローカル品質ゲートの自動化 → `ruff`(lint+format)を導入、`pyproject.toml`の`[tool.ruff]`・`Makefile`の`lint`/`format`/`format-check`/`check`ターゲットを追加。2層構成で実装・実機確認済み:
  1. `.githooks/pre-commit`(Gitネイティブ、誰がコミットしても効く。`git config core.hooksPath .githooks`の手動有効化が必要)
  2. `.claude/settings.json`のhooks(PostToolUse `Edit|Write`→`post-edit-format.sh`で自動整形、PreToolUse `Bash`→`pre-commit-gate.sh`で`git commit`時に層1を呼び出してブロック)。両方ともライブでの発火(PostToolUseはscratchファイルの実整形、PreToolUseはsentinelファイルへの書き込み)で動作確認済み。
  - この過程でセッション内の変更ファイル(claude_cli_repository.py等5件+新規テスト19件)に`ruff format`/`ruff check --fix`を適用済み(import順序・フォーマットのみ、ロジック変更なし。適用後124件のテストが引き続き全てパスすることを確認)。既存の未変更ファイル(36件)は意図的に未整形のまま(導入時の無関係な大規模差分を避けるため。触れない限りゲートはブロックしない設計)。
- PR #12(feature→develop)・#14(develop→main)としてマージ完了。レビュー指摘(ruffバージョン未固定・`git commit`判定の誤検知・xargsの単語分割)はPR #12内で修正済み。レビューの基準は後から`.claude/skills/pr-review/SKILL.md`に集約(PR #15、feature→mainへ直接マージ)。
- **ブランチ戦略をmain/develop/featureの3つからmain/featureの2つに簡素化**(個人開発には`develop`が冗長との判断)。`develop`ブランチは削除(ローカル・リモート両方)。今後の`feature/*`は`main`から分岐し、`main`へ直接PRを出す。`CLAUDE.md`「開発プロセス」・`docs/development-guidelines.md`「ブランチ戦略」を更新。
