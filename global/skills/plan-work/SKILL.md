---
name: plan-work
description: Plan new work before anything is built. Turns a work item (Notion page, GitHub issue, file or chat message) into an approved plan, then writes the spec of the next step for approval. Use it whenever the owner brings new work, changes the order or scope, or asks for the next step.
argument-hint: "<Notion URL | gh issue number | file path | pasted text | 'next step'>"
model: fable
---

Plan this work: $ARGUMENTS

If Fable isn't available, continue on Opus.

This skill writes only plans and specs, never code, tests or workflows. The owner approves each
file in plan mode. Both stay on the owner's computer and are never committed.

- For a new work item, or a change to the order or scope, start with "Understand the work".
- When the plan in `docs/plans/` is approved and a step isn't built yet, start with "Clean up after
  merged steps", then go to "Write the spec of the next step".
- When every step is merged, do "Clean up after merged steps", then run `/check-plan`.

## Clean up after merged steps

- Find the branches that are merged: `gh pr list --state merged --head <branch>` for each folder in
  `claude_scratchpad/`. Delete that folder. The plan-scope test entries in
  `.claude/protected-files.txt` stay.
- Set the status of each merged step in the plan to `merged in PR #<number>`.
- Say in one line what was cleaned up.

## Understand the work

1. **Read the source** with the right tool, always the latest version: the Notion fetch tool for a
   Notion page, `gh issue view <n> --comments` for a GitHub issue, Read for a file. Read every link
   and note it contains.
2. **Read the current state of the repo** for every part the work touches. Read the project
   CLAUDE.md, the files in `docs/plans/`, and the relevant memory.
3. **Restate the objective and the work** in two or three plain sentences.
4. **List everything unclear or conflicting** as numbered questions, with your recommended answer
   for each. Agree on the build order here if the source doesn't set it. If there are any
   questions, stop and wait for the answers. Don't share an implementation idea first.

## Write the plan

5. **Enter plan mode and write the plan** from `~/.claude/templates/plan.md`. The session must be in
   the repo that the plan is for, because the approval is recorded there. Keep the `- File:` line
   exactly in that form, because the `check-approval.sh` hook reads it.
   - Break the work into steps as "How big a step is" in `~/.claude/CLAUDE.md` describes.
   - Keep it to the big picture: how the parts fit together, the order and why. Details go into
     the specs.
   - Propose exactly 5 plan-scope tests that together check the whole plan, and say which step
     adds each one. The owner picks.
   - List everything the owner provides, pays for or decides, so nothing comes as a surprise
     during the build.
   - For a small work item, write a few lines with one step, and leave out the sections that have
     nothing to say.
6. **Ask for the review.** Post the link to the plan file in chat with one sentence, without a
   summary, and present the plan for approval. Expect a few rounds. Put all feedback in the file
   and present it again.
7. **After the approval, save it** as `docs/plans/<work-item>.md`, word for word, with the date in
   the status line. Approving the plan doesn't start the build. Go on with the spec.

## Write the spec of the next step

The spec shows the owner what one step will build, so they can skim it and stop a mistake early.
Write it for the next step only, because what we learn in one step changes the next.

8. **Enter plan mode and write the spec** from `~/.claude/templates/spec.md`. Keep its `- Plan:` and
   `- Branch:` lines exactly in that form, because the hook reads them. Use full sentences and
   bullets, and follow `docs/specs/EXAMPLE-*.md` if the repo has one.
   - Objective: the problem solved and the value for the user.
   - Inputs: what each one is, who provides it, and where it enters (page and component, or
     endpoint).
   - Outputs: what the user receives and where, apart from what the system stores or sends and to
     which system.
   - Changes: one section per system part with a plain heading, one bullet per key change. Say what
     gets reused, and why this is the most efficient design that meets the quality bar.
   - Acceptance criteria: one checkable fact each.
   - Test cases: at most 5, chosen with the owner. First the plan-scope tests this step adds, then
     spec-scope tests, each marked with its kind. Inputs from the project's test datasets, and the
     exact raw result expected in each place it shows (UI, API response, storage, logs). Say why if
     a case needs generated inputs.
   - What to show after tests: each extra piece of evidence and what it proves.
   - List the test files that will be protected once the spec is approved.
9. **Ask for the review** the same way: the link to the file, then present it for approval.
10. **After the approval, save it** as `docs/specs/<work-item>-<step>.md`, word for word, with the
    date in the status line. Link it in the plan and set the step's status to `spec approved`. The
    approval is the start signal for `/build`. Save open points in memory, then end with: "Type
    `/clear`, then `/build <spec path>`."

Never edit the GitHub issue or the Notion page. If the source should change, show the exact text
you'd change and ask.
