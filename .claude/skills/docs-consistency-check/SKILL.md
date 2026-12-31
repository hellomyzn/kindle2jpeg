---
name: docs-consistency-check
description: 本プロジェクト(kindle2jpeg)のdocs/配下全体の内部整合性(パス・コマンド名・用語・リンク切れ)をチェックする(レビューのみ、実装はしない)
---

`docs/`配下全体(`docs/`直下のプロダクト・利用者向けドキュメントと`docs/dev/`配下の開発者向け技術ドキュメントの両方)を対象に、以下の内部整合性を確認してください。**レビューのみを行い、ドキュメントの修正は行いません。** 指摘が見つかった場合は、ファイル:該当箇所・問題点・修正案をセットで報告してください。

## チェック観点

1. **ファイルパスの実在性**: ドキュメント本文中で言及されているファイルパス・ディレクトリ(例: `src/python/cli/template_cli.py`、`.claude/skills/write-tests/`)が実際に存在するか。
2. **コマンド名の一致**: `Makefile`のコマンド名(`make template`等)への言及が、実際の`Makefile`の`.PHONY`ターゲットと一致しているか。
3. **用語の表記揺れ**: `docs/glossary.md`で定義されている用語(NotebookLM、Audio Overview、notebooklm-py等)が、他のドキュメントで異なる表記(大文字小文字・送り仮名等)になっていないか。
4. **Markdownリンクの解決**: 各ドキュメント内の相対パスのMarkdownリンク(`[text](path)`)が実際に解決するファイル/ディレクトリを指しているか。以下のPythonスニペットで機械的にチェックできる(`.steering/`配下は過去の作業記録でありリンク切れを許容するため対象外):

   ```python
   import re, os
   link_re = re.compile(r'\]\(([^)]+)\)')
   for root, dirs, files in os.walk('docs'):
       for f in files:
           if not f.endswith('.md'):
               continue
           path = os.path.join(root, f)
           for link in link_re.findall(open(path, encoding='utf-8').read()):
               if link.startswith('http') or link.startswith('mailto:'):
                   continue
               target = os.path.normpath(os.path.join(root, link.split('#')[0]))
               if link.split('#')[0] and not os.path.exists(target):
                   print(f"BROKEN: {path} -> {link}")
   ```

5. **`docs/dev/design/README.md`の一覧の鮮度**: `src/python/cli/*.py`の実際のファイル一覧と、`docs/dev/design/README.md`に載っているCLI一覧が一致しているか(新しいCLIが追加/削除されたのに一覧が更新されていない、等)。
6. **分類の整合性**: `CLAUDE.md`の「永続的ドキュメントの分類」に書かれている`docs/`直下・`docs/dev/`配下のファイル一覧が、実際のディレクトリ構成(`docs/dev/repository-structure.md`のツリーも含む)と一致しているか。

## 報告形式

観点ごとに「問題なし」または「指摘事項(ファイル:箇所、問題点、修正案)」を箇条書きで報告してください。
