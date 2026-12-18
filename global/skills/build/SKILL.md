---
name: build
description: Build one step of an approved plan end to end on its own branch, tests first, then review and a PR. Use only after the owner approved both the plan and the spec of that step.
argument-hint: "<spec path>"
---

Build the approved spec: $ARGUMENTS

Before starting, check each of these. If one fails, stop and tell the owner which one, before
writing any code, tests or workflows.
- The plan that the spec names says approved, and this is the next step in it.
- The spec says approved.
- The owner approved both in plan mode. The hook keeps a copy of each approved file in
  `.git/claude-approvals/`, under `docs/plans/` and `specs/`, with `%` for each `/` in the branch
  name. The files in `docs/` differ from it only in status lines, links and added decisions. A
  changed order or scope needs a new approval.
- Git ignores the plan and the spec: `git check-ignore <plan> <spec>` prints both paths.
- No other Claude session is working in this repo, and you can explain every uncommitted change.
- The project CLAUDE.md says `Git mode: PR workflow`. If it says read-only, do every step
  except the git ones, and give the owner the branch name, commit grouping and PR text instead.

Then:
1. **Branch** from an up-to-date `main`, with the branch name in the spec. Never commit the plan or
   the spec. Spec-scope tests go in `claude_scratchpad/<branch name>/spec_tests/`, dev tests in
   `dev_tests/` next to it, and other scratch work in the branch folder.
2. **Protect the plan-scope tests this step adds:** add them to `.claude/protected-files.txt`,
   under a comment line naming the branch. They stay protected for good, so no later change can
   weaken them. The `spec_tests/` line in that list already protects the spec-scope tests.
3. **Write the failing tests** from the spec's test cases, on the project's test datasets: the
   plan-scope tests this step adds, then the spec-scope tests. Run them and confirm they fail for
   the right reason.
4. **Write the code,** one logical change per commit. Each commit message is a short capitalized
   imperative sentence. Decide small choices yourself and name them in the PR. If something can't
   be built as the spec says, stop and ask. Change the spec first, then the code. Write dev tests
   whenever they help. They need no approval. Never change the version.
5. **After the code is written, run the full test suite,** the step's spec-scope tests and dev
   tests, plus lint and the type check. If a test
   fails, fix it and rerun only that test. Never weaken an approved test. If one seems wrong, stop,
   ask, and notify the owner (see below).
6. **Update the docs** that the change makes wrong: README, docs, config comments.
7. **Commit, then run `/review`.** It says how to start the reviewer, what to do with its findings,
   and when a second review is allowed. After each fix, rerun only the test it affects.
8. **After the review, right before opening the PR, run the full test suite again only if the code
   changed** since the last full run, because of a failed test or a review finding. If nothing
   changed, the first run is enough. The PR shows the results of the last full run. If a test fails
   here, fix it, rerun that test, and say in the PR what changed after the review.
9. **Learn from the mistakes this build found.** Each test failure caused by a mistake (not the
   expected first failure of a new test) and each blocking reviewer finding becomes a memory, as
   `~/.claude/CLAUDE.md` describes: what went wrong, what's right instead, why, and how to apply
   it. If the same lesson already exists, update it.
   - When a lesson comes up a second time, propose it as a rule for the matching rule file in
     the repo's `.claude/rules/`. Committed rules also reach other sessions.
10. **Write the test report** in the project's format (`~/.claude/templates/test-report.md` plus
    the project additions).
11. **Open a draft PR** from `.github/pull_request_template.md`: the problem, the acceptance
    criteria word for word from the spec, what was built, related changes, what the tests check,
    the raw results with a link to the CI run, and the review findings with what was done. For the
    time after the merge, say what users
    will notice, and separately what developers need to do or monitor. Say when the plan and the
    spec were approved, without a link, because they aren't on GitHub. Set the step's status in
    the plan to `in review in PR #<number>`.
12. **Save what the next chat needs:** the step's status in the plan, and open points in memory.
13. **Mark the PR ready** once CI is green, and request the owner's review. GitHub notifies the
    owner by its own settings: the bell on github.com, email, the GitHub mobile app. Post the
    link in chat, and send a push notification (below). End the message with: "After you merge it,
    type `/clear`, then `/plan-work`."

Then stop. After the merge, `/plan-work` cleans up this step and writes the spec of the next one, or
runs `/check-plan` if this was the last step.

## Reaching the owner

When something needs the owner's decision and they may be away, send a push notification with
the PushNotification tool, as well as the chat message. One line, saying what to act on. It
appears on the desktop, and on the phone when Remote Control is on. Send one for:
- a paid run that needs a yes (with the reason and the estimated cost)
- a stop: a test that seems wrong, an unclear requirement, a failing step
- a PR ready for review

Permission prompts from Claude Code reach the owner through its own input-needed notification.

Never merge, never push to `main`, never deploy.
