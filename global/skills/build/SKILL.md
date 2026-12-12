---
name: build
description: Build an approved spec end to end on a feature branch, tests first, then review and a draft PR. Use only after the owner approved the spec.
argument-hint: "<spec path>"
disable-model-invocation: true
---

Build the approved spec: $ARGUMENTS

Before starting, check:
- The spec's status says approved. If not, stop and ask.
- The project CLAUDE.md says `Git mode: PR workflow`. If it says read-only, do every step
  except the git ones, and give the owner the branch name, commit grouping and PR text instead.

Then:
1. **Branch** from an up-to-date `main`: `<type>/<issue>-<short-slug>` (types and examples in
   `~/.claude/CLAUDE.md`). Scratch work goes in `claude_scratchpad/<branch name>/`.
2. **Protect the approved test files:** add them to `.claude/protected-files.txt`, under a
   comment line naming the branch.
   - Scratch tests stay protected only while the story is open.
   - Repo acceptance tests stay protected for good, so no later change can weaken them.
3. **Write the failing tests** from the spec's test cases, on the project's test datasets. Run
   them and confirm they fail for the right reason.
4. **Write the code** in small steps, one logical change per commit. Each commit message is a
   short capitalized imperative sentence.
5. **Run every test,** plus lint and the type check, until everything passes. Never weaken an
   approved test. If one seems wrong, stop, ask, and notify the owner (see below).
6. **Update the docs** that the change makes wrong: README, docs, config comments.
7. **Run the reviewer agent** on the diff and the spec. Fix the blocking findings, rerun the
   tests, and repeat until it passes. Fix the non-blocking ones that are cheap and in scope.
8. **Learn from the mistakes this build found.** Each test failure caused by a mistake (not the
   expected first failure of a new test) and each blocking reviewer finding becomes a memory, as
   `~/.claude/CLAUDE.md` describes: what went wrong, what's right instead, why, and how to apply
   it. If the same lesson already exists, update it.
   - When a lesson comes up a second time, propose it as a rule for the matching rule file in
     the repo's `.claude/rules/`. Committed rules also reach the CI reviewer and other sessions.
9. **Write the test report** in the project's format (`~/.claude/templates/test-report.md` plus
   the project additions).
10. **Open a draft PR** from `.github/pull_request_template.md`: the problem, what was built,
    related changes, how it was tested and the raw results. Link the spec and the story.
11. **Mark the PR ready** once CI is green, and request the owner's review. GitHub notifies the
    owner by its own settings: the bell on github.com, email, the GitHub mobile app. Post the
    link in chat, and send a push notification (below).

After the merge, the next `/start-story` cleans up: it deletes the branch's scratch folder and
removes its scratch entries from `.claude/protected-files.txt`.

## Reaching the owner

When something needs the owner's decision and they may be away, send a push notification with
the PushNotification tool, as well as the chat message. One line, saying what to act on. It
appears on the desktop, and on the phone when Remote Control is on. Send one for:
- a paid run that needs a yes (with the reason and the estimated cost)
- a stop: a test that seems wrong, an unclear requirement, a failing step
- a PR ready for review

Permission prompts from Claude Code reach the owner through its own input-needed notification.

Never merge, never push to `main`, never deploy.
