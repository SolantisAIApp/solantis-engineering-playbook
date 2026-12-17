---
name: pr-feedback
description: Act on the owner's review of a PR. Read every comment, change the code, reply to each comment, push new commits and re-request review.
argument-hint: "<PR number>"
disable-model-invocation: true
---

Address the review on PR #$ARGUMENTS.

1. **Read every review comment and review summary:**
   - `gh pr view $ARGUMENTS --comments`
   - `gh api repos/{owner}/{repo}/pulls/$ARGUMENTS/comments` for line comments
   - `gh api repos/{owner}/{repo}/pulls/$ARGUMENTS/reviews` for review summaries
2. **Sort the comments:** change requests, questions and decisions to confirm. A question isn't
   an objection. Answer it, and keep the choice unless the reason is weak.
3. **List the planned changes** in a few plain sentences. If a comment is unclear, ask before
   changing anything.
4. **Make the changes** as new commits. Never force-push, so "changes since your last review"
   stays exact. After each change, rerun only the tests it affects. When all changes are done, run
   the full test suite once. Run `/review` again only if the owner asks for it.
5. **Reply to each comment:** what changed, or why it stays as it is, with the commit link.
   Replies need no approval. List them in the chat summary.
6. **Update the PR description's test results** with the new raw output. If the spec's acceptance
   criteria changed, update them there too.
7. **Learn from the review.** Each change request that corrects a mistake becomes a memory: the
   bad example from the code, the good example from the owner's comment, why, and how to apply
   it. If the same lesson already exists, update it. When a lesson comes up a second time,
   propose it as a rule for the matching file in `.claude/rules/`.
8. **Re-request review:** `gh pr edit $ARGUMENTS --add-reviewer <owner>`. GitHub notifies the
   owner. Post one short message in chat, and send a push notification if the owner may be
   away.
