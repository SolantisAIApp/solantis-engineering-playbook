# Test report format

Show this after every test round, in chat and in the PR description. Failures come first.

## Data

{Which datasets or fixtures were used, and why they fit this change.}

## Problem

{The problem the change solves, in one or two sentences.}

## Solution

{What the code now does, in plain words, naming the real functions or components.}

## Tests

| Test | Input | Expected | Actual | Result |
|---|---|---|---|---|
| {name saying what it checks} | {dataset or fixture} | {raw expected} | {raw actual} | pass or FAIL |

## Results

{The exact command that was run, then its raw output, unedited, in a code block. Include at
least one full run. For long output, include the summary lines and every failure in full.}

{Project additions, for example eval metrics per test case against thresholds, plus run cost
and time.}
