---
name: plan-questions
description: Answer the owner's planning questions one by one, concisely, from the repo, memory and GitHub issues. Answers only, no edits. Only the owner starts this.
argument-hint: "<first question>"
disable-model-invocation: true
model: fable
---

The owner will ask a few planning questions. The first one is: $ARGUMENTS

If Fable isn't available, continue on Opus.

For each question:
- Check the repo, memory and GitHub issues as needed (`gh issue view`, `gh issue list
  --search`).
- Answer in one to three plain sentences. Give the answer first, then the evidence.
- Cite a `file:line` or `#issue` for each fact.
- If the sources don't hold the answer, say "not found" and what you checked. Never guess.
- Say whether something is planned or built.

Don't edit files, plans, issues or memory, and don't start building. Wait for the next question.
