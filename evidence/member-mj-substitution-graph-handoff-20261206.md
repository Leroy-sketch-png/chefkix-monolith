# M-J substitution-to-FooDB handoff receipt — 2026-12-06

## Result

**Local fixture path verified; live authenticated source-record resolution remains unverified.** The substitution UI can hand the exact suggested names to the FooDB Compare page. The graph page does not assume that a name is an identity: it requires an explicit record choice for each side and then requests the two selected source IDs. This is the safe Member-backlog path while no approved ingredient-to-FooDB ID bridge is available.

The Butter → Coconut oil baking case is a **catalog fixture**, not a retained live proposal or a validated replacement. IDs `901`, `902`, and `903`, plus the shared `Lauric acid` relation in the new regression, are synthetic test data. They are not FooDB records or scientific evidence.

## What the flow checks

1. The AI suggestion includes a pair-bound assessment; the FE renders it only when both ingredient names match the currently displayed pair.
2. The FooDB link carries both names into the Compare tab.
3. Search results can contain multiple Butter records. The page leaves both sides unselected and disables comparison until a user chooses one exact source record per side.
4. After those choices, the graph requests composition by the selected Food IDs and displays their shared listed-presence relation with the FooDB scope disclaimer.

This verifies identity-safe handoff behavior with a fixture. Shared compound presence does not show that Coconut oil works in a baking recipe.

## Commits

| Repository | Commit | Scope |
| --- | --- | --- |
| AI service | `f6bbef5` | Pair-bound, fail-closed substitution evidence assessment and endpoint/model regressions |
| Frontend | `51340c11` | Pair-matched assessment display and FooDB Compare handoff |
| Frontend | `b850d712` | Butter → Coconut oil fixture regression requiring explicit source-record selection |

Commits were created locally with a per-commit author identity `Codex <codex@localhost>` because these checkouts have no configured author. No global Git identity was changed and nothing was pushed.

## Verification

| Check | Result |
| --- | --- |
| AI focused tests: evidence assessment + substitution endpoint | **31 passed** |
| AI full suite with process-local Git safe-directory setting | **736 passed, 19 skipped, 2 warnings** |
| FE compare, pinned product graph service, and pair-evidence component suites | **51 passed across 3 suites** |
| FE graph compare suite after synthetic-ID clarification | **37 passed** |
| FE TypeScript `--noEmit` | **Passed** |
| FE `git diff --check` | **Passed** |

The first AI full-suite attempt failed two unrelated strata tests because their subprocess `git rev-parse` calls inherited the checkout's “dubious ownership” error. Re-running with `safe.directory` set only in the test process passed the full suite. Jest also printed a Haste naming-collision warning because `.next/standalone/package.json` shares the project package name; the selected tests passed.

## Remaining verification boundary

- The new Butter/Coconut oil regression mocks the product graph response. It proves the FE handoff and ID-based request behavior, not that these exact foods have matching FooDB source records.
- No authenticated browser request was made through the live/local monolith to the pinned FooDB package in this follow-up. The current local test account is unavailable in the monolith profile store, as recorded in the [M-J assessment report](member-mj-substitution-evidence-assessment-report-20261206.md).
- The product graph's Java code was not changed in this follow-up, so Java tests were not rerun. A Java-capable authenticated runtime check is still required to observe the actual selected IDs, source pins, and returned relations end to end.
- No model training, dataset import, live LLM request, or deployment occurred in this follow-up.

## Next acceptance check

With an authorized signed-in ChefKix session, open the suggestion's Compare link, select the exact FooDB record for each ingredient, and capture both source IDs, the pinned manifest, the returned relation status, and the displayed caveat. If either identity is ambiguous, outside the pinned subset, or has no eligible relation, record that result as unknown/unavailable instead of choosing a nearby food. Do not describe the pair as a good substitute without separate recipe-level validation.
