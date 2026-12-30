# 要求内容

## 背景

`pipeline/`配下は現在6本の独立したPythonスクリプト(計約1300行)で、お互いにimportし合わず、`REPO_ROOT`・`EXCLUDED_CHAPTERS`・`setup_logging()`・`chapter_name()`・`is_excluded()`・`target_chapters()`・`read_frontmatter_title_chapter()`などがファイルごとに重複定義されている。

フェーズ2(NotebookLM投入)実装の過程で、以下の要望があった。

1. ソースコードを`src/`配下に揃えたい(現状`pipeline/`はリポジトリ直下)。
2. クリーンアーキテクチャ(CLI/controller/service/repository/DTOモデル)で構成し直したい。
3. テストを書いていきたい。テスト方針もドキュメント化してほしい。
4. 設定値は`.env`で管理したい。
5. ログ・Kindleスクショ・プロンプトは1つのデータ用ディレクトリにまとめたい。

`docs/development-guidelines.md`は現状「標準ライブラリ+最小限の依存に留め、過度な抽象化は避ける」という方針だが、本件はユーザーが意図的にこの方針を転換する決定である。

## やりたいこと

- `pipeline/`を廃止し、`src/`配下に`cli/` → `controllers/` → `services/` → `repositories/`のクリーンアーキテクチャ構成を新設する(`models/`・`common/`は横断的に参照可)。
- `logs/`・`kindle-screenshots/`・`prompts/`を`src/data/`にまとめる。
- 設定値を`src/.env`(個人の値、Git管理対象外)・`src/.env.example`(デフォルト値、コミット対象)で管理する。
- footprintsヴォルトのパス(`FOOTPRINTS_ROOT`)を`.env`で上書き可能にする(過去の実データ巣き込み事故の再発防止)。
- pytestによるテストスイートを追加し、テスト方針を`docs/development-guidelines.md`に明文化する。
- 6本のスクリプトを1本ずつ段階移行する(ビッグバンで一括書き換えしない)。

## 成功の定義

- `make notebook`・`make template`・`make pdf`・`make status`が全て新しい`src/`配下の実装で動作する。
- `make test`でユニットテスト・サービス層テストが実行できる。
- 旧`pipeline/`ディレクトリが削除され、`docs/`が新構成を反映している。
- 実際のfootprintsヴォルトに対して、移行前と同じ結果(要約整理・タスク作成・更新)が得られることを実機で確認済み。

## 詳細設計

設計の全文は承認済みプラン(`/Users/myzn/.claude/plans/stateless-watching-harbor.md`)を参照。要点は`design.md`に転記する。
