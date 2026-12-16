#!/bin/bash
# PreToolUse and PostToolUse hook. Records each plan and spec the owner approves in plan mode,
# and asks before the first file edit on a branch that has no approved plan and spec.
# Only covers repos that have a docs/plans or docs/specs folder, or whose .gitignore covers
# docs/plans. Allows everything it can't parse.

input=$(cat)

# Prints one field of the hook input, or nothing when it's missing.
field() {
  printf '%s' "$input" | /usr/bin/jq -r "$1 // empty" 2>/dev/null
}

event=$(field '.hook_event_name')
tool=$(field '.tool_name')
file_path=$(field '.tool_input.file_path // .tool_input.notebook_path')

if [ "$tool" = "ExitPlanMode" ]; then
  folder=$(field '.cwd')
elif [ -n "$file_path" ]; then
  folder=$(dirname "$file_path")
  while [ ! -d "$folder" ]; do folder=$(dirname "$folder"); done
else
  exit 0
fi

root=$(git -C "${folder:-.}" rev-parse --show-toplevel 2>/dev/null)
[ -z "$root" ] && exit 0
# worktrees share the main repo's .git folder, so an approval counts in all of them
approvals="$(git -C "$root" rev-parse --path-format=absolute --git-common-dir)/claude-approvals"

if [ "$tool" = "ExitPlanMode" ]; then
  [ "$event" = "PostToolUse" ] || exit 0
  # after a rejection the response is an error text, without a plan in it
  approved=$(field '.tool_response.plan')
  [ -z "$approved" ] && exit 0
  # a spec names its branch, a plan names its own file
  branch=$(printf '%s' "$approved" | sed -n 's/^- Branch: `\([^`]*\)`.*/\1/p' | head -1)
  plan=$(printf '%s' "$approved" | sed -n 's/^- File: `\(docs\/plans\/[^`]*\)`.*/\1/p' | head -1)
  record="$plan"
  [ -n "$branch" ] && record="specs/${branch//\//%}"
  case "$record" in ''|*..*) exit 0 ;; esac
  mkdir -p "$(dirname "$approvals/$record")"
  printf '%s\n' "$approved" > "$approvals/$record"
  exit 0
fi

# a fresh clone or worktree has neither folder, because git ignores plans and specs
[ -d "$root/docs/plans" ] || [ -d "$root/docs/specs" ] ||
  git -C "$root" check-ignore -q docs/plans/ || exit 0
# git resolves links in the root, so the folder is resolved the same way
resolved="$(cd "$folder" && pwd -P)/"
case "${resolved#"$root"/}${file_path#"$folder"/}" in
  docs/plans/*|docs/specs/*|claude_scratchpad/*|.claude/protected-files.txt) exit 0 ;;
esac

branch=$(git -C "$root" branch --show-current)
[ -z "$branch" ] && exit 0
record="${branch//\//%}"
[ -f "$approvals/skipped/$record" ] && exit 0
missing="spec"
if [ -f "$approvals/specs/$record" ]; then
  plan=$(sed -n 's/^- Plan: `\(docs\/plans\/[^`]*\)`.*/\1/p' "$approvals/specs/$record" | head -1)
  [ -n "$plan" ] && [ -f "$approvals/$plan" ] && exit 0
  missing="plan"
fi

if [ "$event" = "PostToolUse" ]; then
  # the edit went through, so the owner said yes to the question below; main is never skipped
  case "$branch" in main|master) exit 0 ;; esac
  mkdir -p "$approvals/skipped"
  touch "$approvals/skipped/$record"
  exit 0
fi

/usr/bin/jq -n --arg reason "Branch $branch has no approved $missing. Yes lets Claude work on this branch without it. No sends Claude back to /plan-work." '{hookSpecificOutput: {
  hookEventName: "PreToolUse", permissionDecision: "ask",
  permissionDecisionReason: $reason}}'
exit 0
