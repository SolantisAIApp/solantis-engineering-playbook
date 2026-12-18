# Plan: {work item}

- File: `docs/plans/{work-item}.md`
- Status: draft | approved on {date} | released in PR #{number}
- Source: {link to the Notion page or GitHub issue, or "chat message on {date}"}

## Objective

- **Problem:** {what is wrong or missing today, and for whom}
- **Value:** {what changes for the user once everything in this plan is built}
- **Done when:** {the result that closes this plan}

## How it fits together

{A few simple sentences that name each technology and say what it does, from the first input to the
final output. Say what exists today and what is new.}

## Steps, in build order

### {Step name, such as "Post approved texts on LinkedIn"}

- **Status:** not started | spec approved | in review in PR #{number} | merged in PR #{number}
- **What gets built:** {the parts and their technologies, in two or three sentences}
- **Result:** {what works once this step is merged}
- **Why now:** {why it comes before the next step}
- **Spec:** {link, once it's approved}

## Tests for the whole work item

Exactly 5 plan-scope tests. They stay in the repo, and CI runs them on every PR. Each one checks the
system as a whole, or several parts together. `/check-plan` runs all of them at the end.

1. {What it checks, with the input and the expected result}. Added in the step "{step name}".

## What the owner provides

Everything the owner prepares, in the order it's needed, so they can work on it while Claude builds.

- [ ] **{Content, decision, account or key}**, needed before the step "{step name}": {what it's for,
  what it must contain or which questions it answers, how long it should be, and where to put it.
  Say what exists already}

## Costs

- {Service}: {price, once or per month, and from when}

## Not in this plan

- {What was left out on purpose, and why.}

## Open questions

1. {Question, with the recommended answer. All answered before approval.}

## Decisions

- {Date}: {what the owner decided, in one sentence}
