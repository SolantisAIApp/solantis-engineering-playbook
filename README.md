# Solantis engineering playbook

The one place for the rules, skills, agents, hooks and templates that every Solantis project
follows.

## Why

When you use Claude Code locally, it reads the rules in `~/.claude`. In the cloud and in CI it can't
see that folder, only the files in the project's own repo. So the originals live here. One command
copies them to `~/.claude`, and a GitHub workflow opens a PR in each project with outdated copies.

## What's inside

- `global/CLAUDE.md`: how we work, for every project
- `global/rules/`: rules per file type, such as Python or tests
- `global/shared/`: rules for kinds of projects, such as LLM apps
- `global/skills/`: the slash commands, such as `/plan-work`, `/build` and `/check-plan`
- `global/agents/`: the independent reviewer
- `global/hooks/`: the scripts that guard commands, protected files, secrets and approvals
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

## Set up

You need Python 3.13 and [Poetry](https://python-poetry.org/docs/) 2.

```bash
poetry install --with dev
```

The Claude review on GitHub also needs the Claude GitHub App on this repo and the
`CLAUDE_CODE_OAUTH_TOKEN` secret.

## Change a rule

1. Change the file in `global/` and commit it.
2. Update the copies in this repo, commit them too, and open a PR.

   ```bash
   poetry run update-project .
   ```

3. After the merge, copy the files to `~/.claude`. Files that differ are backed up first, in
   `~/.claude/backups/`.

   ```bash
   poetry run install-global
   ```

4. Merge the PR "Update the playbook files" in each project that gets one.

Never edit a copy in a project. Each copy says at the top where its original is.

When you delete or rename a file in `global/`, delete the old one from `~/.claude` yourself.
`install-global` never deletes anything there.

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
files with that line, and delete one from `.claude/rules/global/` if its original is gone. All other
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
