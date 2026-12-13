---
name: release
description: Prepare a release PR (version, changelog, docs, release tests, evals if the project has them). Never deploys. Only the owner starts this.
argument-hint: "<version or 'next'>"
disable-model-invocation: true
---

Prepare the release: $ARGUMENTS

Follow the "Release" section of the project CLAUDE.md. It sets the version rule, what a release
PR contains and who deploys. The general steps:

1. **List what's merged since the last release tag**, grouped by user-visible change and fix,
   with links to the plans.
2. **Bump the version** by the project's rule, in every place the project keeps it.
3. **Update the changelog or release notes** and any docs the release makes wrong.
4. **Run the release's acceptance tests and the full test suite.** If the project runs evals on
   release PRs, say why they're needed and their estimated cost, and ask before running them.
5. **Open the release PR** from the template, with the test report and the eval results.
6. **After the owner merges,** say which deploy runs next and what it will deploy. Then stop.

Never trigger a production deploy, re-run, promotion or rollback. Never create tags or GitHub
releases without the owner's yes.
