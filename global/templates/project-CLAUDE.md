# {Project name}

{Two sentences: what it does and for whom.}

Git mode: read-only | PR workflow
<!-- "PR workflow" only once main has branch protection, required checks and Claude's own
GitHub identity. Until then git stays read-only for Claude. -->

@.claude/shared/llm-apps.md
<!-- Keep only the imports that apply: llm-apps.md, data.md. They're copies of ~/.claude/shared/
so CI and cloud sessions see them too. -->

## Commands

- Install: `{command}`
- Run locally: `{command}`
- Test everything: `{command}`
- Test one: `{command}`
- Lint and format: `{command}`
- Type check: `{command}`

## Architecture

{Five lines at most: the main parts and how a request flows through them.}

## Vocabulary

- `{term}`: {what it means here}

## Tests

- Repo tests live in `{path}`. A few per release, built on acceptance criteria.
- Scratch tests live in `{gitignored scratch folder}`.
- Test datasets: `{where they live}`. Use them by default.
- After a run, add these to the default test report: {project-specific results}

## Project rules

- {Rules that only apply here.}

## Release

- {How the version is bumped, what a release PR contains, who deploys.}

## Out of scope for now

- {Things not to build or suggest.}
