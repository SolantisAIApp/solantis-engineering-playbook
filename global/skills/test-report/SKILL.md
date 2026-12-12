---
name: test-report
description: Write the test report for the latest test round in the agreed format with raw outputs. Use after every test round and for the PR description.
---

Write the test report for the latest test round. Follow `~/.claude/templates/test-report.md` and
the project additions in the project CLAUDE.md "Tests" section.

- Failures first.
- Name each test by what it checks.
- Expected and actual are raw values. The Results section holds the exact command and its raw
  output, unedited.
- Say which test datasets were used, and why any generated inputs were needed.
- Mask any secrets in the output.
