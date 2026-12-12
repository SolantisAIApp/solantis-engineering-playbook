# Solantis engineering playbook

The one place for the rules, skills, agents, hooks and templates that every Solantis project
follows, plus two commands that copy them to a computer and into projects.

Git mode: PR workflow
<!-- Claude commits, pushes its branches and opens PRs as claude4242. The owner approves and
merges. -->

## Commands

Python 3.13 with Poetry, never uv. Run everything from the repo root.

- Install: `poetry install --with dev`
- Copy the global files to `~/.claude` on this computer: `poetry run install-global`
- Update the copies in a project: `poetry run update-project <path to the project>`
- Test everything: `poetry run pytest`
- Test one: `poetry run pytest tests/test_copies.py::<test>`
- Lint and format: `poetry run ruff check .` and `poetry run ruff format .`
- Type check: `poetry run mypy src tests`

## Architecture

- `global/` holds the originals, in the same layout as `~/.claude`.
- `src/engineering_playbook/copies.py` holds both commands.
- `.claude/rules/global/` and `.claude/agents/` hold this repo's own copies, made with
  `update-project`.

## Project rules

- Change a rule only in `global/`, through a PR. Never edit a copy.
- After a change is merged, run `install-global` on the owner's computer and `update-project` in
  each project, with one PR per project. Ask the owner before running either.
- `~/.claude/settings.json` isn't in this repo, because it holds settings of one computer.
- No secrets, personal data or project facts in `global/`.

## Tests

- Repo tests live in `tests/`. They copy the real files in `global/` to a temporary folder.
- Scratch tests live in `claude_scratchpad/`, which is gitignored.
