#!/bin/sh
# PreToolUse(Bash)。コマンドに"git commit"が含まれる場合のみ、.githooks/pre-commitと
# 同じ品質ゲート(lint/format/test)を実行し、失敗したらexit 2でBashツール呼び出し自体を
# ブロックする(docs/development-guidelines.md「品質ゲート」参照)。
# ロジックの実体は.githooks/pre-commitに一本化し、ここでは重複させない
# (git commitを人間が直接叩いた場合にもcore.hooksPath経由で同じスクリプトが効く)。
command=$(jq -r '.tool_input.command // empty' 2>/dev/null)

# 単純な部分一致("git commit"を含む)だと、`git log --grep "git commit"`のような
# 無関係なコマンドにも誤反応する。コマンド区切り(;/&/|/行頭)の直後に
# `git commit`が来る場合のみ対象にする(クォート内の文字列等を除外するため)。
if ! printf '%s' "$command" | grep -qE '(^|[;&|])[[:space:]]*git[[:space:]]+commit([[:space:]]|$)'; then
    exit 0
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
if [ -z "$ROOT" ]; then
    exit 0
fi

if "$ROOT/.githooks/pre-commit"; then
    exit 0
else
    echo "lint/format/testのいずれかが失敗したため、git commitをブロックしました(詳細は上記の出力を参照)。" >&2
    echo "'.githooks/pre-commit' を手動実行して修正してから再試行してください。" >&2
    exit 2
fi
