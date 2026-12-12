#!/bin/bash
# PostToolUse hook on Edit, Write and MultiEdit. Formats the edited file with the project's own
# formatter and reports lint problems back to Claude. Runs only when the project already uses
# ruff (Python) or prettier (web files), so it never imposes a formatter on a repo.

input=$(cat)
file_path=$(printf '%s' "$input" | /usr/bin/jq -r '.tool_input.file_path // empty' 2>/dev/null)
[ -z "$file_path" ] && exit 0
[ -f "$file_path" ] || exit 0

# Prints the first ancestor folder of the file that holds the given relative path.
find_up() {
  local folder
  folder=$(dirname "$file_path")
  while [ "$folder" != "/" ]; do
    [ -e "$folder/$1" ] && { echo "$folder"; return 0; }
    folder=$(dirname "$folder")
  done
  return 1
}

case "$file_path" in
  *.py)
    config_dir=$(find_up pyproject.toml) || config_dir=$(find_up ruff.toml) || exit 0
    grep -qs 'ruff' "$config_dir/pyproject.toml" "$config_dir/ruff.toml" || exit 0
    venv_dir=$(find_up .venv/bin/ruff)
    if [ -n "$venv_dir" ]; then
      ruff_bin="$venv_dir/.venv/bin/ruff"
    else
      ruff_bin=$(command -v ruff) || exit 0
    fi
    "$ruff_bin" format --quiet "$file_path" >/dev/null 2>&1
    problems=$("$ruff_bin" check --quiet "$file_path" 2>&1)
    if [ -n "$problems" ]; then
      printf 'ruff found problems in %s. Fix them now:\n%s\n' "$file_path" "$problems" >&2
      exit 2
    fi
    ;;
  *.ts|*.tsx|*.js|*.jsx|*.css|*.json|*.mjs)
    module_dir=$(find_up node_modules/.bin/prettier) || exit 0
    "$module_dir/node_modules/.bin/prettier" --write --log-level warn "$file_path" >/dev/null 2>&1
    ;;
esac

exit 0
