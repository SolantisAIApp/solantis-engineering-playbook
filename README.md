# Solantis engineering playbook

The one place for the rules, skills, agents, hooks and templates that every Solantis project
follows.

## Why

Claude on your computer reads `~/.claude`. Claude in the cloud and in CI can't see that folder. It
only sees the files in the project's own repo. So the originals live here, and two commands copy
them to where Claude reads them.

## What's inside

- `global/CLAUDE.md`: how we work, for every project
- `global/rules/`: rules per file type, such as Python or tests
- `global/shared/`: rules for kinds of projects, such as LLM apps
- `global/skills/`: the slash commands, such as `/plan-work`, `/build` and `/check-plan`
- `global/agents/`: the independent reviewer
- `global/hooks/`: the scripts that guard commands, protected files, secrets and approvals
- `global/templates/`: the starting files for plans, specs, PRs, CI and new projects

`~/.claude/settings.json` stays out, because it holds the settings of one computer. A new computer
needs its own, including the entries that switch the hooks on.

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

## Set up

You need Python 3.13 and [Poetry](https://python-poetry.org/docs/) 2.

```bash
poetry install --with dev
```

The Claude review on GitHub also needs the Claude GitHub App on this repo and the
`CLAUDE_CODE_OAUTH_TOKEN` secret.

## Change a rule

1. Change the file in `global/` and open a PR.
2. After the merge, copy it to your computer. Files that differ are backed up first, in
   `~/.claude/backups/`.

   ```bash
   poetry run install-global
   ```

3. Update the copies in each project, and open a PR there.

   ```bash
   poetry run update-project ../my-project
   ```

`update-project` stops if the project has uncommitted changes in `.claude/`. It can't see changes in
files that git ignores.

Never edit a copy in a project. Each copy says at the top where its original is.

When you delete or rename a file in `global/`, delete the old one from `~/.claude` yourself.
`install-global` never deletes anything there.

## What a project gets

- `global/CLAUDE.md`, as `.claude/rules/global/how-we-work.md`
- every file in `global/rules/`, in `.claude/rules/global/`
- the reviewer, in `.claude/agents/`
- the hooks and shared files it already has a copy of

`update-project` removes a file from `.claude/rules/global/` when it has no original here. It
leaves the project's own rules alone.

Files made from `global/templates/`, such as the CI workflows, are copied once when a project is
set up. After that they belong to the project, and `update-project` doesn't change them. When a rule
change also needs a new PR template, review workflow or `.gitignore`, change those by hand.

## Check the code

- Test: `poetry run pytest`
- Lint: `poetry run ruff check .`
- Type check: `poetry run mypy src tests`

## License

[MIT](./LICENSE)
