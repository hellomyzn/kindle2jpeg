---
name: dependency-audit
description: 本プロジェクト(kindle2jpeg)の依存ライブラリのバージョン・既知脆弱性(CVE)を点検する(pending diffのセキュリティレビューではなく、依存全体の定期点検)
---

本プロジェクトの依存は固定のlockファイルを持たず、以下に分散して宣言されている。まずこれらを確認する:

- `infra/Dockerfile`の`pip install`行: `notebooklm-py[headless]`, `img2pdf`, `pypdf`, `pyyaml`
- ホスト側で手動インストールされているテスト用パッケージ: `pytest`, `pytest-cov`

## 手順

1. `pip show <package>`またはPyPIで各パッケージの現在のインストール済みバージョンと最新バージョンを確認する。
2. 各パッケージ名でCVE/既知の脆弱性を調べる(PyPI Advisory Database、GitHub Security Advisories、OSVなど)。インターネット検索が必要な場合はWebSearch/WebFetchを使う。
3. `notebooklm-py`は非公式ライブラリのため、通常のCVEだけでなく「メンテナンス状況(最終更新日・Issue対応状況)」「Googleの仕様変更による機能停止の兆候」も確認する(`docs/dev/architecture.md`「技術的制約・既知のリスク」参照)。
4. Python本体(ホスト3.9 / コンテナ3.12)のEOL状況も確認する(`docs/dev/development-guidelines.md`に両対応の記載あり)。

## 対応方針

- 深刻な脆弱性が見つかった場合でも、その場でバージョンを上げない。`.steering/[YYYYMMDD]-dependency-update/`を新規作成し、`requirements.md`(何が見つかったか)→`design.md`(どう上げるか、互換性リスク)→`tasklist.md`の順で記録してから対応する(`CLAUDE.md`の開発プロセスに従う)。
- 軽微な更新(破壊的変更が無いパッチ更新等)は、見つかったバージョンとその根拠を報告したうえで、ユーザーの判断を仰いでから`infra/Dockerfile`等を更新する(無断で更新しない)。
- 全パッケージが現状で問題なければ「問題なし」と明記して終わる(無理に指摘を作らない)。

## 報告形式

パッケージごとに: 現在のバージョン → 最新バージョン → 既知の脆弱性(あれば深刻度とCVE番号)→ 対応要否、を一覧で報告する。
