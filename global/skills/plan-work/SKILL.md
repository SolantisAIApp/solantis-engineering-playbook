---
name: start-story
description: Start a story from its source (GitHub issue, Notion page, file or pasted text) and turn it into an approved spec with test cases. Only the owner starts this.
argument-hint: "<gh issue number | Notion URL | file path | pasted text>"
disable-model-invocation: true
model: fable
---

Start work on this story: $ARGUMENTS

If Fable isn't available, continue on Opus.

0. **Clean up merged stories first.** For each folder in `claude_scratchpad/` whose branch is
   merged (`gh pr list --state merged --head <branch>`), delete the folder and its scratch
   entries in `.claude/protected-files.txt`. Keep the entries for repo tests. Say in one line
   what was removed.
1. **Read the source** with the right tool, always the latest version: `gh issue view <n>
   --comments` for a GitHub issue, the Notion fetch tool for a Notion page, Read for a file.
   Read every link and note it contains.
2. **Read the current state of the repo** for every part the story touches. Read the project
   CLAUDE.md, the release plan if there is one, and the relevant memory.
3. **Restate the objective and the task** in two or three plain sentences.
4. **List everything unclear or conflicting** as numbered questions, with your recommended
   answer for each. If there are any, stop here and wait for the answers. Don't share an
   implementation idea first.
5. **Give the implementation idea at a high level:** the problem solved, the logic, exact inputs
   and exact outputs. Include what gets reused, the design choice and why it's the most efficient
   way that meets the quality bar, and any actions the owner must take outside the code.
6. **Write the spec** at `docs/specs/<id>-<slug>.md` from `~/.claude/templates/spec.md`. Use
   full sentences and bullets, and follow `docs/specs/EXAMPLE-*.md` if the repo has one.
   - Inputs: what each one is, who provides it, and where it enters (page and component, or
     endpoint).
   - Outputs: what the user receives and where, apart from what the system stores or sends and
     to which system.
   - Changes: one section per system part with a plain heading, one bullet per key change.
   - Acceptance criteria: one checkable fact each.
   - Test cases: inputs from the project's test datasets, and the exact raw result expected in
     each place it shows (UI, API response, storage, logs). Say why if a case needs generated
     inputs.
   - What to show after tests: each extra piece of evidence and what it proves.
   - List the test files that will be protected once the spec is approved.
7. **Ask for approval of the spec.** Changes the owner asks for go into the spec. Approval is the
   start signal for `/build`.

Never edit the GitHub issue or the Notion page. If the source should change, show the exact text
you'd change and ask.
