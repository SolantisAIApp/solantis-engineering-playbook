#!/bin/bash
# PreToolUse and PostToolUse hook. Records each plan and spec the owner approves in plan mode,
# and asks before the first file change or commit on a branch that has no approved plan and spec.
# Only covers repos with a docs/plans or docs/specs folder. Allows everything it can't parse.

input=$(cat)

# Prints one field of the hook input, or nothing when it's missing.
field() {
  printf '%s' "$input" | /usr/bin/jq -r "$1 // empty" 2>/dev/null
}

event=$(field '.hook_event_name')
tool=$(field '.tool_name')
folder=$(field '.cwd')
file_path=$(field '.tool_input.file_path // .tool_input.notebook_path')

if [ "$tool" = "Bash" ]; then
  # git commit as its own command, also with options in between, as in git -c user.name=x commit
  field '.tool_input.command' |
    grep -Eq '(^|[;&|(])[[:space:]]*git([[:space:]]+-[cC][[:space:]]+[^[:space:]]+)*[[:space:]]+commit([[:space:]]|$)' ||
    exit 0
elif [ -n "$file_path" ]; then
  folder=$(dirname "$file_path")
  while [ ! -d "$folder" ]; do folder=$(dirname "$folder"); done
elif [ "$tool" != "ExitPlanMode" ]; then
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
  record="${branch:+specs/$branch}"
  record="${record:-$plan}"
  case "$record" in ''|*..*) exit 0 ;; esac
  mkdir -p "$(dirname "$approvals/$record")"
  printf '%s\n' "$approved" > "$approvals/$record"
  exit 0
fi

[ -d "$root/docs/plans" ] || [ -d "$root/docs/specs" ] || exit 0
if [ -n "$file_path" ]; then
  # git resolves links in the root, so the folder is resolved the same way
  resolved="$(cd "$folder" && pwd -P)/"
  rest="${file_path#"$folder"/}"
  case "${resolved#"$root"/}$rest" in
    docs/plans/*|docs/specs/*|claude_scratchpad/*) exit 0 ;;
  esac
fi

branch=$(git -C "$root" branch --show-current)
[ -z "$branch" ] && exit 0
[ -f "$approvals/skipped/$branch" ] && exit 0
spec="$approvals/specs/$branch"
missing="spec"
if [ -f "$spec" ]; then
  plan=$(sed -n 's/^- Plan: `\(docs\/plans\/[^`]*\)`.*/\1/p' "$spec" | head -1)
  [ -n "$plan" ] && [ -f "$approvals/$plan" ] && exit 0
  missing="plan"
fi

if [ "$event" = "PostToolUse" ]; then
  # the change went through, so the owner said yes to the question below
  mkdir -p "$(dirname "$approvals/skipped/$branch")"
  touch "$approvals/skipped/$branch"
  exit 0
fi

/usr/bin/jq -n --arg reason "Branch $branch has no approved $missing. Yes lets Claude work on this branch without it. No sends Claude back to /plan-work." '{hookSpecificOutput: {
  hookEventName: "PreToolUse", permissionDecision: "ask",
  permissionDecisionReason: $reason}}'
exit 0
