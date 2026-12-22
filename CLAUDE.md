# Solantis engineering playbook

The one place for the rules, skills, agents, hooks and templates that every Solantis project
follows, plus the commands that copy them to `~/.claude` and into projects.

Git mode: PR workflow
<!-- Claude commits, pushes its branches and opens PRs as claude4242. The owner approves and
merges. -->

## Commands

Python 3.13 with Poetry, never uv. Run everything from the repo root.

- Install: `poetry install --with dev`
- Copy the global files to `~/.claude`: `poetry run install-global`
- Update the copies in one project: `poetry run update-project <path to the project>`
- Test everything: `poetry run pytest`
- Test one: `poetry run pytest tests/test_copies.py::<test>`
- Lint and format: `poetry run ruff check .` and `poetry run ruff format .`
- Type check: `poetry run mypy src tests`

## Architecture

- `global/` holds the originals, in the same layout as `~/.claude`.
- `src/engineering_playbook/install.py` copies them to `~/.claude`.
- `global/hooks/update-at-session-start.sh` runs when a Claude Code session starts. It clones this
  repo's `main` to `~/.claude/playbook/` and runs `src/engineering_playbook/session_start.py` there,
  which updates `~/.claude` and the local `main` of the open repo. It uses the Python 3.9 of macOS, so
  `session_start.py` and `install.py` can't use newer syntax.
- `src/engineering_playbook/update.py` updates the copies in projects, either in one local repo or
  through a PR in every repo of the GitHub App `solantis-playbook-updates`.
- `.github/workflows/update-repos.yml` opens those PRs after each merge that changes `global/` or
  `src/`. "Run workflow" on GitHub starts it by hand.
- `.claude/rules/global/` and `.claude/agents/` hold links to `global/`. `README.md` has a list of
  the slash commands between two marker lines, and `.github/pull_request_template.md` is a copy with a note.
  `poetry run update-project .` updates all of them.

## Project rules

- Change a rule only in `global/`, through a PR. Never edit a copy. The steps are in
  [Change a rule](./README.md#change-a-rule).
- `~/.claude/settings.json` isn't in this repo, because each person has their own.
- No secrets, personal data or project facts in `global/`.
