#!/bin/bash
# PreToolUse hook on Bash. Blocks merges, pushes to main, force pushes, production deploys and
# in-place sed edits, and asks before staging deploys and before git writes in repos whose
# CLAUDE.md says "Git mode: read-only". Allows everything it can't parse.

input=$(cat)
command=$(printf '%s' "$input" | /usr/bin/jq -r '.tool_input.command // empty' 2>/dev/null)
workdir=$(printf '%s' "$input" | /usr/bin/jq -r '.cwd // empty' 2>/dev/null)
[ -z "$command" ] && exit 0
lowered=$(printf '%s' "$command" | tr '[:upper:]' '[:lower:]')

# Prints the hook decision as JSON and ends the hook.
decide() {
  /usr/bin/jq -n --arg decision "$1" --arg reason "$2" '{hookSpecificOutput: {
    hookEventName: "PreToolUse", permissionDecision: $decision,
    permissionDecisionReason: $reason}}'
  exit 0
}

# Returns success when the lowered command matches the extended regex.
matches() {
  printf '%s' "$lowered" | grep -Eq -- "$1"
}

matches 'gh[[:space:]]+pr[[:space:]]+merge' &&
  decide deny "Claude never merges. The owner merges PRs."

if matches 'git([[:space:]]+[^[:space:];|&]+)*[[:space:]]+push'; then
  # a force flag, or a refspec starting with + that forces the update
  matches 'push.*(--force|[[:space:]]-[a-z]*f[a-z]*([[:space:]]|$)|[[:space:]]\+[^[:space:]])' &&
    decide deny "Force pushes are never allowed."
  # main or master as a whole word or after a colon, as in HEAD:main
  matches 'push.*(^|[[:space:]:])(main|master)([[:space:]]|$)' &&
    decide deny "Claude never pushes to main. Push the feature branch and open a PR."
fi

matches 'gh[[:space:]]+workflow[[:space:]]+run.*prod' &&
  decide deny "Production deploys are run by the owner only."
matches 'vercel([[:space:]]+[^[:space:]]+)*[[:space:]]+(promote|rollback)' &&
  decide deny "Vercel promotions and rollbacks are run by the owner only."
matches 'vercel.*--prod' &&
  decide deny "Production deploys are run by the owner only."
matches 'aws[[:space:]].*ecs[[:space:]]+(update-service|register-task-definition|create-service|delete-service).*--profile[[:space:]=]+prod' &&
  decide deny "Production infrastructure changes are run by the owner only."
matches 'make([[:space:]]+[^;|&]*)?[[:space:]](start|stop|scale_up|scale_down|dev_as)_[a-z_]*prod([[:space:];|&]|$)' &&
  decide deny "Production make targets are run by the owner only."
matches '(^|[;&|[:space:]])sed[[:space:]]+(-[a-z]*i|--in-place)|perl[[:space:]]+-[a-z]*i' &&
  decide deny "Code changes go through the Edit tool, not in-place sed or perl."

# Comments on issues and PRs are allowed without asking (Claude tells the owner in chat);
# every other GitHub write asks first.
matches 'gh[[:space:]]+(issue|label|release|project)[[:space:]]+(create|edit|close|delete|reopen|transfer|pin|unpin|lock|unlock|upload|item-add|item-edit|item-delete)' &&
  decide ask "This writes to GitHub issues, labels, releases or projects. Show the exact text first."
matches 'gh[[:space:]]+pr[[:space:]]+(close|reopen|review)' &&
  decide ask "This closes, reopens or reviews a pull request."
# a reply to a PR review comment, e.g. gh api repos/o/r/pulls/12/comments/345/replies -f body=...
reply_path='gh[[:space:]]+api[[:space:]]+[^[:space:]]*/(pulls|issues)/[0-9]+/comments(/[0-9]+/replies)?([[:space:]]|$)'
if ! matches "$reply_path"; then
  matches 'gh[[:space:]]+api([[:space:]].*)?[[:space:]](-x|--method)[[:space:]=]*(post|put|patch|delete)|gh[[:space:]]+api([[:space:]].*)?[[:space:]](-f|-F|--field|--raw-field|--input)[[:space:]]' &&
    decide ask "This gh api call changes data on GitHub."
fi
matches 'gh[[:space:]]+workflow[[:space:]]+run|gh[[:space:]]+run[[:space:]]+rerun' &&
  decide ask "This triggers a workflow. Staging deploys need the owner's request in chat."
matches 'aws[[:space:]].*ecs[[:space:]]+(update-service|register-task-definition)' &&
  decide ask "This changes running infrastructure."
matches 'make([[:space:]]+[^;|&]*)?[[:space:]](start|stop|scale_up|scale_down)_[a-z_]*' &&
  decide ask "This make target starts, stops or scales running infrastructure."

# Global rules live in ~/.claude and the playbook repo, so the owner approves every change to them.
global_paths='(~|\$home|/users/[^/[:space:]]+)/\.claude/(claude\.md|settings\.json|rules|skills|templates|hooks|agents|shared)|solantis-engineering-playbook'
case "$workdir" in
  */solantis-engineering-playbook|*/solantis-engineering-playbook/*) in_playbook=true ;;
  *) in_playbook=false ;;
esac
if $in_playbook || matches "$global_paths"; then
  # a file-writing command, a redirect into a file other than /dev/null, or a git or gh write
  matches '(^|[;&|[:space:]])(cp|mv|rm|ln|rsync|install|tee|touch|chmod)[[:space:]]|[^0-9&]>>?[[:space:]]*([^/[:space:]]|/[^d])|git([[:space:]]+[^[:space:];|&]+)*[[:space:]]+(add|commit|push|checkout|switch|restore|reset|merge|rebase|cherry-pick|revert|stash|apply|pull|rm|mv|tag)([[:space:]]|$)|gh[[:space:]]+pr[[:space:]]+(create|edit|ready)' &&
    decide ask "This changes the global rules in ~/.claude or the playbook. The owner approves each change."
fi

if matches 'git([[:space:]]+[^[:space:];|&]+)*[[:space:]]+(commit|push|add|mv|rm|tag|stash)([[:space:]]|$)'; then
  # git stays read-only for Claude unless the repo's CLAUDE.md opts into the PR workflow
  root=$(git -C "${workdir:-.}" rev-parse --show-toplevel 2>/dev/null)
  if [ -n "$root" ] && ! grep -qis 'git mode: pr workflow' "$root/CLAUDE.md"; then
    decide ask "Git is read-only for Claude in this repo (its CLAUDE.md doesn't say Git mode: PR workflow)."
  fi
fi

exit 0
