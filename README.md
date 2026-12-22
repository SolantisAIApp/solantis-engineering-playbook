# Solantis engineering playbook

**Stop reading every line Claude writes, and still get what you want.**

A release is a set of steps. For each step, Claude Code builds the code, tests it, has a separate
reviewer agent check it and opens a PR. Three things are left to you:

- approve the plan of the release, with its steps and tests
- approve the spec of each step in the release, with its tests
- review and merge the PR of each step

## Why

Claude Code can build a whole feature on its own. The hard part is trusting the result:

- **If Claude starts without a plan,** it builds on its own assumptions. You get something you didn't
  want, and you've paid for the tokens.
- **If you review every line,** you stay in control, but Claude can only go as fast as you read.
- **If you explain your way of working in the chat,** you explain it again in the next project.

This playbook lets you give Claude more autonomy without giving up control. It takes a way of working
that proved itself with manual reviews and turns it into slash commands, rules and automatic checks,
the same in every project. Claude has to stop where a short read tells you whether it understood you:

1. **The plan of a release:** Claude explores the repo, asks about everything that's unclear and breaks
   the release down into steps. You give feedback until the plan is what you want.
2. **The spec of each step:** it states the problem, the exact inputs and outputs, and how to tell that
   the step is done. You correct it before any code exists.
3. **The PR of each step:** it always has the same structure, from the problem to the raw test results.
   You can decide without opening every file.

In between, Claude works on its own. It writes the tests before the code, runs the full test suite and
has a separate Claude agent review the change against the spec. You spend your time on what gets built,
and the workflow does the checks that you'd otherwise do by hand.

## Set up

You need macOS, Python 3.13, [Poetry](https://python-poetry.org/docs/) 2 and the
[GitHub CLI](https://cli.github.com/), logged in.

1. If you don't work at Solantis, fork this repo first. `update-at-session-start.sh` installs whatever is
   merged into the `main` branch of the repo it points to, so point it to yours. Replace `SolantisAIApp`
   with your GitHub user or organization in three files, and merge that into your `main`:
   - `global/hooks/update-at-session-start.sh`, in `address`
   - `src/engineering_playbook/session_start.py`, in `ORGANIZATION`
   - `tests/test_session_start.py`, in both places

2. If you have your own `~/.claude/CLAUDE.md`, copy it to another folder. The next command replaces it.

3. In your clone of the repo, copy the files to `~/.claude`:

   ```bash
   poetry install --with dev
   poetry run install-global
   ```

4. Add these entries to `~/.claude/settings.json`. They switch the hooks on. `claudeMdExcludes` keeps
   Claude Code from loading the same rules twice, from `~/.claude` and from the project's copies.

   <details>
   <summary>Show the entries</summary>

   ```json
   {
     "claudeMdExcludes": ["**/.claude/rules/global/**"],
     "hooks": {
       "SessionStart": [
         {
           "matcher": "startup|clear",
           "hooks": [
             { "type": "command", "command": "~/.claude/hooks/update-at-session-start.sh", "timeout": 30 }
           ]
         }
       ],
       "UserPromptSubmit": [
         { "hooks": [{ "type": "command", "command": "~/.claude/hooks/scan-prompt-secrets.sh" }] }
       ],
       "PreToolUse": [
         {
           "matcher": "Bash",
           "hooks": [{ "type": "command", "command": "~/.claude/hooks/guard-bash.sh" }]
         },
         {
           "matcher": "Edit|Write|MultiEdit",
           "hooks": [{ "type": "command", "command": "~/.claude/hooks/protect-files.sh" }]
         },
         {
           "matcher": "Edit|Write|MultiEdit|NotebookEdit",
           "hooks": [{ "type": "command", "command": "~/.claude/hooks/check-approval.sh" }]
         },
         {
           "matcher": "Agent|Task|Bash|Read|Grep|Glob",
           "hooks": [{ "type": "command", "command": "~/.claude/hooks/limit-reviews.sh" }]
         }
       ],
       "PostToolUse": [
         {
           "matcher": "Edit|Write|MultiEdit",
           "hooks": [{ "type": "command", "command": "~/.claude/hooks/format-on-edit.sh" }]
         },
         {
           "matcher": "ExitPlanMode|Edit|Write|MultiEdit|NotebookEdit",
           "hooks": [{ "type": "command", "command": "~/.claude/hooks/check-approval.sh" }]
         }
       ]
     }
   }
   ```

   </details>

5. Open one of your projects in Claude Code and type `/plan-work` with something you want to build. The
   next section shows what happens from there.

The review on GitHub is optional. It needs the Claude GitHub App on the repo and the repo secret
`CLAUDE_CODE_OAUTH_TOKEN`.

## How the slash commands work together

Every release follows this order:

1. **`/plan-work <Notion page, GitHub issue or text>`, when you have something to build:** Claude asks
   its questions and writes the plan of the release. You correct and approve it.
2. **`/plan-work next step`:** Claude writes the spec of the next step in the plan. You correct and
   approve it.
3. **`/build <spec path>`, once the spec is approved:** Claude builds the step, runs `/review` and opens
   a PR.
4. **`/pr-feedback <PR number>`, only if you requested changes in the PR:** Claude answers every comment
   and changes the code. Repeat it until you approve and merge the PR.
5. **`/plan-work next step`, after the merge:** Claude cleans up and writes the spec of the next step,
   so you continue with `/build`. After the last step, it runs `/check-plan` instead.
6. **`/check-plan <plan path>`, when every step is merged:** Claude tests the whole release and compares
   it with the plan. Work that's still needed goes back to `/plan-work` as a new step. Otherwise, Claude
   opens the release PR once you're happy.

Type `/clear` before `/plan-work` and `/build`. The plan and the spec hold everything the next chat
needs, and a short chat costs fewer tokens.

Use the other commands when you need them:

- **`/new-project`:** you start a new repo. It sets up the rules, CI and the first `CLAUDE.md`.
- **`/plan-questions`:** you have questions about a plan or the project and want only answers, without
  any change.
- **`/precheck`:** you're about to start a run that costs money, takes long or goes through the whole
  system.
- **`/triage`:** you have an error, a log or a failed run and want to know the cause.
- **`/test-report`:** you want the results of the last test run in a fixed format. `/build` uses the same
  format in its PR.
- **`/review`:** you want an independent review outside `/build`. `/check-plan` uses the same reviewer
  for the whole release.

Claude can also start most of these on its own when they fit. `/new-project`, `/plan-questions` and
`/pr-feedback` start only when you type them.

<!-- Slash commands, written by solantis-engineering-playbook. Updates replace everything down to the line "End of the slash commands". -->
## Slash commands

- `/build <spec path>`: Build one step of an approved plan end to end on its own branch, tests first, then review and a PR.
- `/check-plan <plan path>`: Final check and release of a work item.
- `/new-project <project name and one line on what it does>`: Set up a new project so everything a good project needs is defined before any feature code is written or pushed.
- `/plan-questions <first question>`: Answer the owner's planning questions one by one, concisely, from the repo, memory and GitHub issues.
- `/plan-work <Notion URL | gh issue number | file path | pasted text | 'next step'>`: Plan new work before anything is built.
- `/pr-feedback <PR number>`: Act on the owner's review of a PR.
- `/precheck <what will be run>`: Before a paid, long or end-to-end run, check the code path will work and state the expected outcome.
- `/review [PR number or spec path]`: Run the independent reviewer agent on the current branch or a PR against its spec and the project rules.
- `/test-report`: Write the test report for the latest test round in the agreed format with raw outputs.
- `/triage <pasted log or error>`: Explain a pasted error, log or failed run, find the root cause with evidence, and propose the fix.
<!-- End of the slash commands -->

## What's inside

Everything in `global/` is copied to `~/.claude`, where Claude Code finds it in every project.

- `global/CLAUDE.md`: the workflow, and how Claude communicates, tests and uses git
- `global/skills/`: the slash commands
- `global/agents/`: the reviewer, which checks a change against its spec and can't edit files
- `global/rules/`: rules that load only for matching files, such as Python or tests
- `global/shared/`: rules that a project imports in its `CLAUDE.md`, for LLM apps and for data projects
- `global/templates/`: the starting files for plans, specs, PRs, CI and new projects
- `global/hooks/`: the scripts that enforce the workflow, even when Claude forgets a rule
- `src/`: the Python commands that copy these files to `~/.claude` and into your projects

What each hook does:

- `check-approval.sh` saves each plan and spec you approve in plan mode. If a branch has none, it asks
  you before Claude edits the first file.
- `guard-bash.sh` blocks merges, pushes to `main`, force pushes and production deploys. It asks you
  before other changes on GitHub, such as closing an issue.
- `protect-files.sh` asks you before Claude changes a file that's listed in the project's
  `.claude/protected-files.txt`, such as an approved test. So Claude can't weaken a test to make it pass.
- `limit-reviews.sh` starts every review with the same text and on Opus, so Claude can't influence its
  own reviewer. It stops the reviewer's commands after 5 minutes, or 7 for a whole release.
- `scan-prompt-secrets.sh` blocks a prompt that contains a password or an API key.
- `format-on-edit.sh` runs the project's formatter and linter after each edit, if the project uses Ruff
  or Prettier.
- `update-at-session-start.sh` gets merged changes of the playbook, as described in
  [Updates at session start](#updates-at-session-start).

## Change a rule

The rules, slash commands and hooks are plain files, so you can change them to fit how you work.

1. Change the file in `global/` and commit it. Never edit a copy in a project or in `~/.claude`, because
   the next update overwrites it.
2. In your clone of the playbook, update the playbook's own files. Commit them too, and open a PR.

   ```bash
   poetry run update-project .
   ```

   This updates the list of [slash commands](#slash-commands), the PR template in `.github/` and the
   links in `.claude/`, which point to the rules and the reviewer in `global/`. If a slash command starts
   or stops using another one, change
   [How the slash commands work together](#how-the-slash-commands-work-together) by hand.

3. Merge the PR. The next session you open in Claude Code has the change in `~/.claude`.
4. Merge the PR "Update the playbook files" in each project that gets one.

## What a project gets

Cloud sessions and GitHub Actions don't have your `~/.claude`, so each project's repo has its own copies:

- `global/CLAUDE.md`, as `.claude/rules/global/how-we-work.md`
- every file in `global/rules/`, in `.claude/rules/global/`
- the reviewer, in `.claude/agents/`
- the hooks and shared files that it has a copy of
- the PR template, as `.github/pull_request_template.md`, if the project has a copy of it

Each copied file has a line at the top that starts with "Copied from global/". Updates change only
files with that line, and delete the ones in `.claude/` whose original was deleted from `global/`. All
other files in the project's `.claude/` are its own rules and settings, and updates never touch them.

Other files made from `global/templates/`, such as the CI workflows, are copied once when a project is
set up. They belong to the project, and updates don't change them. If a rule change also affects the
review workflow or `.gitignore`, change those by hand in each project.

## Updates at session start

When you open Claude Code or type `/clear`, `update-at-session-start.sh` gets the merged files of the
playbook from GitHub. Then it shows one line that says what it did, such as
`Playbook: 2 files updated in ~/.claude. solantis-evals: main updated, 3 commits.`

- **`~/.claude`:** changed files are copied, and files that were deleted from `global/` are deleted from
  `~/.claude` too. The old versions are in `~/.claude/backups/`, in the folder that starts with
  `playbook-`. Only the newest one is kept. `settings.json` and your own files stay as they are.
- **The repo you opened:** if it belongs to `SolantisAIApp`, the `main` branch in your clone gets
  everything that was merged on GitHub. Always work on a branch, so `main` never has uncommitted changes
  or commits of its own. If git can't update `main`, it stays as it is and the line says why.
- **Feature branches:** they're never updated, because a merge can cause conflicts and mix other code
  into unfinished work. Claude still follows the current main rules on them, because it reads those in
  `~/.claude`. The branch's copies in `.claude/shared/`, `.claude/agents/` and `.claude/hooks/` stay
  older until you merge `main`. To do that, open the branch, commit your changes and run:

  ```bash
  git merge main
  ```

- **Without internet:** the session starts as usual, with the rules that are in `~/.claude`.

If the repo has an open update PR, the line has its link.

## Update PRs in every project

The workflow [Update repos](./.github/workflows/update-repos.yml) runs after each merge that changes
`global/` or `src/`. It opens one PR in each project with outdated copies. If an update PR is still
open, it adds a commit to that one.

- **Set it up in a fork:** create a GitHub App that can write contents and pull requests, and install it
  in your organization. In your fork, save its client ID as the variable `PLAYBOOK_APP_CLIENT_ID` and its
  private key as the secret `PLAYBOOK_APP_PRIVATE_KEY`.
- **Start it by hand:** on GitHub, open Actions, "Update repos" and "Run workflow".
- **Add a project:** on GitHub, open the organization's Settings, "GitHub Apps" and the app
  `solantis-playbook-updates`. Select the project's repo, then start the workflow by hand.
- **If "Update repos" is red in Actions:** at least one project couldn't be updated and got no PR, while
  the others did. Start the workflow by hand once more. If it's red again, run this command in your clone
  of the playbook, with the path to your clone of that project. It shows the error. Once it works, open
  the PR yourself.

  ```bash
  poetry run update-project ../my-project
  ```

  Commit your changes in the project's `.claude/` folder and PR template first, otherwise the command
  stops.

## Check the code

- Test: `poetry run pytest`
- Lint: `poetry run ruff check .`
- Type check: `poetry run mypy src tests`

## License

[MIT](./LICENSE)
