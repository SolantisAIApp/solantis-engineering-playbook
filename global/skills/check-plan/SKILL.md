---
name: check-plan
description: Final check and release of a work item. Runs its plan-scope tests and the project's release checks, compares what was built with the approved plan, and opens the release PR once the owner is happy. Use it after the last step of a plan is merged, or when the owner asks whether the build still matches the plan.
argument-hint: "<plan path>"
---

Check the build against this plan: $ARGUMENTS

If no path is given, use the plan in `docs/plans/` whose steps are merged and whose status isn't
released. This skill changes only the version. It expects that `/plan-work` has cleaned up after the
last step and set its status to merged. If not, do that first, as `/plan-work` describes.

1. **Update `main`** and read the plan, the spec of each step, and the merged PRs.
2. **Run the 5 plan-scope tests** that the plan lists, then the release checks that the project's
   `CLAUDE.md` lists under "Release", if any. Ask first if a run costs money, with the reason and
   the estimated cost.
3. **Run the `reviewer` agent with fresh context.** It already has its own
   instructions for checking a finished plan. Start it with `model: opus` and exactly this text, with the
   real paths and nothing added. The `limit-reviews.sh` hook blocks any other text, and gives the
   reviewer 7 minutes:

   ```text
   Check `main` against the plan `docs/plans/<work-item>.md`. Specs: `docs/specs/<first>.md`, `docs/specs/<second>.md`.
   ```

4. **Check each finding yourself** in the code before you report it.
5. **Report to the owner** in chat. Start with one sentence that says whether everything in the plan
   works. Then list each difference as a numbered point: what the plan says, what was built, and
   whether you'd keep it or change it. Show the raw output of the tests and the release checks.
6. **Stop and let the owner decide** on each difference. A failed test or release check is a
   difference too. Work that's still needed goes through `/plan-work` as a new step in the same
   plan, and no release PR opens.
7. **Once the owner says they're happy, open the release PR.** On a branch
   `chore/release-<version>` from `main`, bump the version where the project's `CLAUDE.md` says it's
   kept: minor for user-visible changes, patch for fixes. Open the PR from the template. Its
   description lists the work item's PRs, the raw results of the plan-scope tests and the release
   checks with their links, and what the merge starts. Set the plan's status to
   `released in PR #<number>`, post the link in chat and send a push notification.

Never merge, never push to `main`, never deploy.
