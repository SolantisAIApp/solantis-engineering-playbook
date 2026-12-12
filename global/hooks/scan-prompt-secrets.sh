#!/bin/bash
# UserPromptSubmit hook. Blocks a prompt that contains something shaped like a secret, so it
# never reaches the model or the prompt history. Allows everything it can't parse.

input=$(cat)
prompt=$(printf '%s' "$input" | /usr/bin/jq -r '.prompt // empty' 2>/dev/null)
[ -z "$prompt" ] && exit 0

# AWS access key ids, URLs with a password (redis, postgres, mysql, mongodb, amqp), private
# keys, and Anthropic, GitHub, Slack and OpenAI tokens
pattern='AKIA[0-9A-Z]{16}|(rediss?|postgres(ql)?|mysql|mongodb(\+srv)?|amqps?)://[^[:space:]/@:]*:[^[:space:]/@]+@|-----BEGIN [A-Z ]*PRIVATE KEY-----|sk-ant-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9]{32,}'

if printf '%s' "$prompt" | grep -Eq -- "$pattern"; then
  echo "Blocked: this prompt looks like it contains a secret (a key, token or a URL with a password). Remove or mask it and send again." >&2
  exit 2
fi

exit 0
