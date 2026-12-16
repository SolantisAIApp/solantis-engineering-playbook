---
name: check-plan
description: Final check of a work item. Compares what was built with its approved plan and reports every difference. Use it after the last step of a plan is merged, or when the owner asks whether the build still matches the plan.
argument-hint: "<plan path>"
---

Check the build against this plan: $ARGUMENTS

If no path is given, use the plan in `docs/plans/` whose steps are merged and whose status isn't
done. This skill changes no code. It expects that `/plan-work` has cleaned up after the last step and
set its status to merged. If not, do that first, as `/plan-work` describes.

1. **Update `main`** and read the plan, the spec of each step, and the merged PRs.
2. **Run the tests for the whole work item** that the plan lists. Ask first if a run costs money.
3. **Run the `reviewer` agent with fresh context.** Give it the paths of the plan and the specs, and
   ask it to check the code on `main` against them instead of a diff. Don't give it your own view.
   For each of these it says built, different or missing, with the file and line that prove it:
   - the plan's objective and its "Done when" line
   - the result of each step
   - each acceptance criterion in the specs
   - each decision in the plan
   - anything that was built but isn't in the plan
4. **Check each finding yourself** in the code before you report it.
5. **Report to the owner** in chat. Start with one sentence that says whether everything in the plan
   works. Then list each difference as a numbered point: what the plan says, what was built, and
   whether you'd keep it or change it. Show the raw test output.
6. **Stop and let the owner decide** on each difference. Work that's still needed goes through
   `/plan-work` as a new step in the same plan.
7. **Once the owner is happy,** set the plan's status to `done on <date>`, through a PR.
