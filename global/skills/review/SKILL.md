---
name: review
description: Run the independent reviewer agent on the current branch or a PR against its spec and the project rules.
argument-hint: "[PR number or spec path]"
---

Run the `reviewer` agent with fresh context on: $ARGUMENTS. If no argument is given, review the
current branch against `main`. The spec is the one in `docs/specs/` that names the branch, or the
PR's branch when a PR number is given.

Pass it the diff command, the spec path and the PR number if there is one. Don't pass your own
view of the change, so its read stays independent.

When it returns, show the owner the blocking findings first, then the verdict. In `/build`, fix
the blocking findings and run it again.

Each blocking finding that was a real mistake becomes a memory: the bad example from the diff,
the good example from the fix, why, and how to apply it. The reviewer itself stays read-only;
the caller saves the lesson. When a lesson comes up a second time, propose it as a rule in the
repo's `.claude/rules/`, so the CI reviewer checks it too.
