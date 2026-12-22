# Solantis engineering playbook

The one place for the rules, skills, agents, hooks and templates that every Solantis project
follows.

## Why

When you use Claude Code locally, it reads the rules in `~/.claude`. In the cloud and in CI it can't
see that folder, only the files in the project's own repo. So the originals live here. A script copies
them to `~/.claude` when you open Claude Code, and a GitHub workflow opens a PR in each project with
outdated copies.

## What's inside

- `global/CLAUDE.md`: how we work, for every project
- `global/rules/`: rules per file type, such as Python or tests
- `global/shared/`: rules for kinds of projects, such as LLM apps
- `global/skills/`: the slash commands, such as `/plan-work`, `/build` and `/check-plan`
- `global/agents/`: the independent reviewer
- `global/hooks/`: the scripts that guard commands, protected files, secrets and approvals, and the
  one that updates `~/.claude`
- `global/templates/`: the starting files for plans, specs, PRs, CI and projects

`~/.claude/settings.json` isn't here, because each person has their own. It needs the entries below,
which switch the hooks on.

`check-approval.sh` needs two entries under `hooks`. The first asks before file edits without an
approved plan and spec. The second records what the owner approves in plan mode.

```json
"PreToolUse": [
  {
    "matcher": "Edit|Write|MultiEdit|NotebookEdit",
    "hooks": [{ "type": "command", "command": "~/.claude/hooks/check-approval.sh" }]
  }
],
"PostToolUse": [
  {
    "matcher": "ExitPlanMode|Edit|Write|MultiEdit|NotebookEdit",
    "hooks": [{ "type": "command", "command": "~/.claude/hooks/check-approval.sh" }]
  }
]
```

`limit-reviews.sh` keeps reviews short and all the same. It lets Claude start the reviewer only with
its fixed text and on Opus, and stops the reviewer's commands after 5 minutes, or 7 for a whole plan.
This entry under `PreToolUse` switches it on:

```json
{
  "matcher": "Agent|Task|Bash|Read|Grep|Glob",
  "hooks": [{ "type": "command", "command": "~/.claude/hooks/limit-reviews.sh" }]
}
```

`update-at-session-start.sh` keeps `~/.claude` and your local repos up to date, as described in
[Updates at session start](#updates-at-session-start). This entry under `hooks` switches it on:

```json
"SessionStart": [
  {
    "matcher": "startup|clear",
    "hooks": [
      { "type": "command", "command": "~/.claude/hooks/update-at-session-start.sh", "timeout": 30 }
    ]
  }
]
```

This setting makes Claude Code skip a project's copies of the rules on your Mac, because it reads the
same rules in `~/.claude`. It goes at the top level of the file:

```json
"claudeMdExcludes": ["**/.claude/rules/global/**"]
```

## Set up

You need Python 3.13 and [Poetry](https://python-poetry.org/docs/) 2.

```bash
poetry install --with dev
```

Copy the files to `~/.claude` once, then add the entries above to `~/.claude/settings.json`. From then
on, the script updates them.

```bash
poetry run install-global
```

The Claude review on GitHub also needs the Claude GitHub App on this repo and the
`CLAUDE_CODE_OAUTH_TOKEN` secret.

## Change a rule

1. Change the file in `global/` and commit it.
2. Update the copies in this repo, commit them too, and open a PR.

   ```bash
   poetry run update-project .
   ```

3. Merge the PR. The next session you open in Claude Code has the change in `~/.claude`.
4. Merge the PR "Update the playbook files" in each project that gets one.

Never edit a copy in a project or in `~/.claude`. Each copy in a project says at the top where its
original is.

## Updates at session start

When you open Claude Code or type `/clear`, it runs `~/.claude/hooks/update-at-session-start.sh`. The
script needs macOS and gets the merged files from GitHub. Then it shows one line that says what it did,
such as `Playbook: 2 files updated in ~/.claude. solantis-evals: main updated, 3 commits.`

- **`~/.claude`:** changed files are copied, and files that were deleted in `global/` are deleted there
  too. The old versions are in `~/.claude/backups/`, in the folder that starts with `playbook-`. Only
  the newest one is kept. `settings.json` and your own files stay as they are.
- **The repo you opened:** if it belongs to `SolantisAIApp`, its local `main` gets everything that was
  merged on GitHub. Always work on a branch, so `main` never has uncommitted changes or commits of its
  own. If git can't update `main`, it stays as it is and the line says why.
- **Feature branches:** they're never updated, because a merge can cause conflicts and mix other code
  into unfinished work. Claude still follows the current main rules there, because it reads them in
  `~/.claude`. The branch's copies in `.claude/shared/`, `.claude/agents/` and `.claude/hooks/` stay
  older until you merge `main`. To do that, open the branch, commit your changes and run:

  ```bash
  git merge main
  ```

- **Without internet:** the session starts as usual, with the rules that are in `~/.claude`.

The link to an open update PR in the line needs the [GitHub CLI](https://cli.github.com/), logged in.

## Update PRs in every project

The workflow [Update repos](./.github/workflows/update-repos.yml) runs after each merge that changes
`global/` or `src/`. It opens one PR in each project with outdated copies. If an update PR is still
open, it adds a commit to that one.

- **Start it by hand:** on GitHub, open Actions, "Update repos" and "Run workflow".
- **Add a project:** on GitHub, open the organization's Settings, "GitHub Apps" and the app
  `solantis-playbook-updates`. Select the repo there, then start the workflow by hand.
- **If "Update repos" is red in Actions:** at least one project couldn't be updated and got no PR, while
  the others did. Start the workflow by hand once more. If it's red again, update that project in your
  local clone of it, which shows the error, and open the PR yourself.

  ```bash
  poetry run update-project ../my-project
  ```

  Commit your changes in the project's `.claude/` folder first, otherwise the command stops.

## What a project gets

- `global/CLAUDE.md`, as `.claude/rules/global/how-we-work.md`
- every file in `global/rules/`, in `.claude/rules/global/`
- the reviewer, in `.claude/agents/`
- the hooks and shared files that it has a copy of

Each copied file has a line at the top that starts with "Copied from global/". Updates change only
files with that line, and delete them if their original is deleted here. All other
files in `.claude/` are the project's own rules and settings, and updates never touch them.

Files made from `global/templates/`, such as the CI workflows, are copied once when a project is
set up. They belong to the project, and updates don't change them. If a rule change also affects the
PR template, the review workflow or `.gitignore`, change those by hand in each project.

## Check the code

- Test: `poetry run pytest`
- Lint: `poetry run ruff check .`
- Type check: `poetry run mypy src tests`

## License

[MIT](./LICENSE)
