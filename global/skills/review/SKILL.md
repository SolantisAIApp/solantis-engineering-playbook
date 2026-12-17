---
name: review
description: Run the independent reviewer agent on the current branch or a PR against its spec and the project rules.
argument-hint: "[PR number or spec path]"
---

Review: $ARGUMENTS. If no argument is given, review the current branch against `main`. The spec is
the one in `docs/specs/` that names the branch, or the PR's branch when a PR number is given.

## Start the reviewer

The reviewer is a separate agent with fresh context. It already has its own instructions, so you only
tell it what to review.

Start it only when the full test suite has passed and the work is committed. Start the `reviewer`
agent with `model: opus` and exactly this text. Fill in only what is in angle brackets:

```text
Review `<branch, or PR #number>` against `main`. Spec: `<path, or none>`. Type: <full review, or only the fixes since commit abc1234>.
```

Add nothing: no view of the change, no extra checks, no context. This way every review checks the same
things. The `limit-reviews.sh` hook blocks the start when the text or the model is different. It also
refuses the reviewer's commands after 5 minutes, so the reviewer then reports what it has.

## After the report

1. Show the owner every finding, the blocking ones first, then what the reviewer didn't get to, and
   then the verdict. Say for each finding what you did about it, or why you left it.
2. Fix the blocking findings. Fix the others only if that's quick and within the spec.
3. Only if the verdict was BLOCK, start one second review with the type "only the fixes since
   commit", naming the last commit the first review saw.
4. If the second review blocks too, stop and ask the owner. Never start a third one on your own.

Each blocking finding that was a real mistake becomes a memory: the bad example from the diff,
the good example from the fix, why, and how to apply it. The reviewer itself stays read-only;
the caller saves the lesson. When a lesson comes up a second time, propose it as a rule in the
repo's `.claude/rules/`, so the CI reviewer checks it too.
