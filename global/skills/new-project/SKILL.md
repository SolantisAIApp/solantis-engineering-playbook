---
name: new-project
description: Set up a new project so everything a good project needs is defined before any feature code is written or pushed. Only the owner starts this.
argument-hint: "<project name and one line on what it does>"
disable-model-invocation: true
model: fable
---

Set up the new project: $ARGUMENTS

If Fable isn't available, continue on Opus.

Work through this checklist with the owner, in order. Ask the questions of each item before
writing its files. Show each file set before creating it. The setup is done only when every
item is checked. Then the first work item starts with `/plan-work`.

1. **Objective and users.** What it does, for whom, and what done looks like for the first
   release. Which data it handles. Whether the repo will be public.
2. **Stack and commands.** Language, framework, package manager, and the exact commands to
   install, run, test one, test all, lint, format and type-check. Prefer the stack's standard
   tools.
3. **Project CLAUDE.md** from `~/.claude/templates/project-CLAUDE.md`, under 200 lines.
   - Import `~/.claude/shared/llm-apps.md` or `data.md` when they apply.
   - Start with `Git mode: read-only` until item 9 is done.
   - Private facts (budgets, infra, direction) go into a gitignored `CLAUDE.local.md` when the
     repo is public.
4. **`.claude/` committed to the repo,** so CI and cloud sessions have it too. `~/.claude` only
   exists on this machine. It holds:
   - `settings.json`: allow rules for the project's own commands, plus deny rules for its
     deploy commands and other package managers
   - `rules/` for project-specific path rules
   - `rules/global/` and `shared/`, copied from `~/.claude/rules/` and `~/.claude/shared/`. Import
     the shared files repo-relative (`@.claude/shared/llm-apps.md`), so CI and cloud sessions
     see the same rules
   - `agents/reviewer.md`, copied from `~/.claude/agents/reviewer.md`
   - `hooks/`, copied from `~/.claude/hooks/` when CI or cloud sessions need them
   - `protected-files.txt`, from the template, with the project's prompt files if any

   `.gitignore` covers `.claude/settings.local.json`, `CLAUDE.local.md`, the scratch folder,
   `docs/plans/`, `docs/specs/*` and any private `notes/`. To commit a spec template or example,
   add `!docs/specs/TEMPLATE.md` or `!docs/specs/EXAMPLE-*.md` below `docs/specs/*`.
5. **Linter, formatter and type checker** with the owner's standards mapped to the stack:
   80-character lines, docstrings with arguments and returns, imports at the top, names of at
   least 3 characters (a custom check if the linter can't do it), strict types.
6. **Pre-commit:** formatter, linter, gitleaks.
7. **Tests:** the test folder, the runner declared as a dependency, one passing acceptance
   test, the location of the test datasets, and the project's additions to the test report.
8. **CI** from `~/.claude/templates/ci.yml`, plus `claude-review.yml`. The owner runs
   `claude setup-token` and adds `CLAUDE_CODE_OAUTH_TOKEN` as a repo secret. Claude never
   handles the token.
9. **GitHub:** Claude's own GitHub identity added as a collaborator. Branch protection on `main`:
   - PR required, with 1 approval from the owner
   - every CI job and the Claude review required
   - force pushes and deletions blocked
   - admins included

   Then switch CLAUDE.md to `Git mode: PR workflow`.
10. **Deploys:** environments, who deploys what, and a manual production gate (a GitHub
    environment with the owner as required reviewer where the plan allows). Claude never
    deploys to production.
11. **Plans and specs:** the folders `docs/plans/` and `docs/specs/`, which stay on the owner's
    computer, and the PR template at `.github/pull_request_template.md`. The build order goes only
    into the plan, which `/plan-work` writes with the owner.
12. **README** (what, why, how to run, how to test), plus a LICENSE if the repo is public.
13. **Budgets:** the monthly cloud and LLM spend caps and alarms, and a per-run cost cap for LLM
    apps. The owner sets them in the provider consoles.
14. **First PR** with this setup, reviewed and merged by the owner.
