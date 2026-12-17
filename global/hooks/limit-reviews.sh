#!/bin/bash
# PreToolUse hook on Agent and on the reviewer's own tools. Starts the reviewer only on Opus and
# with the fixed text from the review or check-plan skill. Refuses the reviewer's commands after 5
# minutes, or 7 when it checks a whole plan, so it writes its report.

review_minutes=5
plan_minutes=7

input=$(cat)

# Prints one field of the hook input, or nothing.
read_field() {
  printf '%s' "$input" | /usr/bin/jq -r "$1 // empty" 2>/dev/null
}

# Blocks the tool call with a reason that Claude reads, and ends the hook.
deny() {
  /usr/bin/jq -n --arg reason "$1" '{hookSpecificOutput: {hookEventName: "PreToolUse",
    permissionDecision: "deny", permissionDecisionReason: $reason}}'
  exit 0
}

timer_folder="${TMPDIR:-/tmp}/claude-reviews"
# the main chat and its reviewer share the session id, so the start can pass on the time limit
limit_file="$timer_folder/limit-$(read_field '.session_id' | tr -cd '[:alnum:]_-')"

if [ "$(read_field '.agent_type')" = "reviewer" ]; then
  agent_id=$(read_field '.agent_id' | tr -cd '[:alnum:]_-')
  # without an id, the reviewer is the main agent of a session and has no limit here
  [ -z "$agent_id" ] && exit 0
  timer_file="$timer_folder/$agent_id"
  now=$(date +%s)
  # the timer starts with the reviewer's first command
  if [ ! -f "$timer_file" ]; then
    minutes=$(cat "$limit_file" 2>/dev/null)
    mkdir -p "$timer_folder"
    echo $((now + ${minutes:-$review_minutes} * 60)) > "$timer_file"
    exit 0
  fi
  [ "$now" -ge "$(cat "$timer_file")" ] &&
    deny "Your time is over. Write your report now with what you have, and say what you didn't check."
  exit 0
fi

case "$(read_field '.tool_name')" in
  Agent | Task) ;;
  *) exit 0 ;;
esac
[ "$(read_field '.tool_input.subagent_type')" = "reviewer" ] || exit 0

[ "$(read_field '.tool_input.model')" = "opus" ] ||
  deny "The reviewer runs on Opus. Start it with model: opus."

prompt=$(read_field '.tool_input.prompt')
# one line: the branch or PR, the spec or none, and one of the two review types
review_text='^Review `[^`]+` against `main`\. Spec: `[^`]+`\. Type: (full review|only the fixes since commit [0-9a-f]{7,40})\.$'
# one line: the plan, and its specs separated by commas
plan_text='^Check `main` against the plan `[^`]+`\. Specs: `[^`]+`(, `[^`]+`)*\.$'

if [[ "$prompt" == *$'\n'* ]]; then
  deny "Start the reviewer with exactly the one line in the review or check-plan skill."
elif [[ "$prompt" =~ $review_text ]]; then
  minutes=$review_minutes
elif [[ "$prompt" =~ $plan_text ]]; then
  minutes=$plan_minutes
else
  deny "Start the reviewer with exactly the text in the review or check-plan skill, and add nothing."
fi
mkdir -p "$timer_folder" && echo "$minutes" > "$limit_file"
exit 0
