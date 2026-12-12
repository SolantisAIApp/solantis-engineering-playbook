#!/bin/bash
# PreToolUse hook on Edit, Write and MultiEdit. Asks before changing an existing file that
# matches a glob in the repo's .claude/protected-files.txt (approved tests, tested prompt
# versions). New files are always allowed. Allows everything it can't parse.

input=$(cat)
file_path=$(printf '%s' "$input" | /usr/bin/jq -r '.tool_input.file_path // empty' 2>/dev/null)
[ -z "$file_path" ] && exit 0
[ -f "$file_path" ] || exit 0

root=$(git -C "$(dirname "$file_path")" rev-parse --show-toplevel 2>/dev/null)
[ -z "$root" ] && exit 0
list="$root/.claude/protected-files.txt"
[ -f "$list" ] || exit 0

relative="${file_path#"$root"/}"
while IFS= read -r pattern || [ -n "$pattern" ]; do
  case "$pattern" in ''|'#'*) continue ;; esac
  # in [[ ]] a * also matches slashes; the second test lets **/ match zero folders too
  flat_pattern="${pattern//\*\*\//}"
  if [[ "$relative" == $pattern ]] || [[ "$relative" == $flat_pattern ]]; then
    /usr/bin/jq -n --arg reason "$relative is protected ($pattern). Change it only with the owner's yes. For prompts, add a new version file instead." '{hookSpecificOutput: {
      hookEventName: "PreToolUse", permissionDecision: "ask",
      permissionDecisionReason: $reason}}'
    exit 0
  fi
done < "$list"

exit 0
