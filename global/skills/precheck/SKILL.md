---
name: precheck
description: Before a paid, long or end-to-end run, check the code path will work and state the expected outcome.
argument-hint: "<what will be run>"
---

Check before running: $ARGUMENTS

1. **Trace the code path end to end** for this run: config, inputs, every step, outputs.
2. **List any bugs or risks by severity,** each with file:line and the fix.
3. **State the expected outcome:** what gets logged, what gets returned or written, what the user
   sees, and how long it should take compared with past runs. Never estimate the owner's own
   time.
4. **If the run costs money,** give the reason it's needed and the estimated cost, and ask.
5. **Give the command to watch the run,** on one line.
