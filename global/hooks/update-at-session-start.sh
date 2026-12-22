#!/bin/bash
# SessionStart hook. Gets the playbook's main from GitHub into ~/.claude/playbook, then runs its
# Python code, which updates ~/.claude and the main of the open repo and shows the owner one line.
# Always ends without an error, so a session starts even when the update fails.

playbook="$HOME/.claude/playbook"
address="https://github.com/SolantisAIApp/solantis-engineering-playbook.git"
github_seconds=8

# Shows the owner one line. The text can't contain double quotes.
show() {
  printf '{"systemMessage": "%s"}\n' "$1"
}

# macOS has no timeout command, so perl sets an alarm that ends git after the given seconds.
fetch_playbook() {
  git init --quiet "$playbook" &&
    GIT_TERMINAL_PROMPT=0 /usr/bin/perl -e 'alarm shift; exec @ARGV' "$github_seconds" \
      git -C "$playbook" fetch --quiet "$address" main
}

# The update can overwrite this file while it runs. Bash reads the braces as a whole first.
{
  if ! fetch_playbook > /dev/null 2>&1 < /dev/null; then
    show "Playbook: not updated, GitHub can't be reached. The installed rules still work."
  elif ! git -C "$playbook" reset --hard --quiet FETCH_HEAD; then
    show "Playbook: not updated, git can't write to ~/.claude/playbook. Start a new session. If it happens again, delete that folder."
  # the session's folder can hold files named like Python modules, so Python starts elsewhere
  elif ! cd "$playbook/src" || ! /usr/bin/python3 -E -m engineering_playbook.session_start; then
    show "Playbook: not updated, /usr/bin/python3 can't run the update."
  fi
  exit 0
}
