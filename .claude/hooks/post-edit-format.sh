#!/bin/sh
# PostToolUse(Edit|Write)。編集・新規作成された.pyファイルをruff formatで自動整形する。
# ブロックしない(常にexit 0)。docs/development-guidelines.md「品質ゲート」参照。
file=$(jq -r '.tool_input.file_path // empty' 2>/dev/null)

case "$file" in
    *.py)
        ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
        if [ -n "$ROOT" ]; then
            (cd "$ROOT" && python3 -m ruff format "$file") >/dev/null 2>&1
        fi
        ;;
esac

exit 0
