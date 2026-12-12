---
name: triage
description: Explain a pasted error, log or failed run, find the root cause with evidence, and propose the fix. Use when the owner pastes an error or log and asks what happened.
argument-hint: "<pasted log or error>"
---

Triage this: $ARGUMENTS

1. **What happened,** in one plain sentence.
2. **The root cause,** with the exact log line or code location that proves it. If it can't be
   proven yet, say what you assume and how to check it. Never guess silently.
3. **The fix,** and why it fixes the root cause rather than the symptom. Give the smallest
   change.
4. **How to verify the fix** with a test on real data.

Don't change any code until the owner agrees, unless you're inside `/build` or `/pr-feedback`
on the same story. Mask any secrets that appear in the log.
