# M-02 — scanner-to-graph confirmation handoff

Recorded 2026-12-14 (Asia/Saigon). This is a bounded handoff trace assembled from existing local runtime receipts and a static trace of the committed frontend. No new model request, private photo, endpoint, or UI run was used.

## Revision and source of each claim

- Frontend implementation reviewed: local FE commit `212b6283076f43e6bef675a3c22645ba0eba2a67` (`Improve photo ingredient scan safety flow`). At preparation, FE `main` was one commit ahead of the current local `origin/main` tracking ref, so this revision was not in that recorded remote-default tip. No fresh fetch or push was done for this receipt.
- Existing detector results: [`m02-p0-p1-rerun-20261213.json`](local-only/m02-p0-p1-rerun-20261213.json), from the local AI container at threshold `0.20`.
- Existing scan/UI and graph results: [`m02-p0-p1-ui-rerun-20261213.json`](local-only/m02-p0-p1-ui-rerun-20261213.json) and [`member-m02-p0-p1-rerun-20261213.md`](member-m02-p0-p1-rerun-20261213.md). These record the earlier local run, not a new run on the current remote default.
- State transitions below are traced in FE `IngredientScanner.tsx`, `ScanIngredientWorkspace.tsx`, and `scanIngredientDraftStore.ts`. They are implementation evidence, not a new runtime observation.

## Example: Lemon candidate → confirmation → removal

Existing local detection for `Health-GettyImages-1826614930-72c08b81b4474af9a9f86438e5f78485.jpg` returned three Lemon boxes at `0.9331`, `0.8964`, and `0.8550`. In single-ingredient mode the UI reduced these same-name boxes to one candidate.

| Moment | What the scanner/confirmed list contains | What may continue downstream | Evidence type |
| --- | --- | --- | --- |
| After detection, before the cook checks Lemon | Draft candidate `Lemon`; `confirmedDetectionIds=[]`; confirmed scan list is `[]`. | No confirmed scan ingredient is supplied to the graph action. | Existing detection receipt plus code trace; the prior UI receipt does not log this exact state snapshot. |
| After the cook checks Lemon | The selected detection ID resolves to `lemon`; confirmed scan list becomes `["lemon"]`. | The cook can explicitly open graph options. The existing local rerun records Lemon reaching graph and returning Lime/Rice vinegar options. | Existing local graph outcome plus code trace. |
| After removing Lemon from the confirmed ingredient chip | Store removal makes the confirmed scan list `[]`; the scanner synchronizes the removed name back to an unchecked detection. | Lemon is no longer supplied as a confirmed scan ingredient. Manual entries remain a separate list. | Static code trace only; removal was not captured in the existing runtime receipt. |

The scanner clears confirmed values when a new scan starts. Its selection callback includes only checked, displayed detections; the outer workspace removes a scan-confirmed chip through `removeConfirmedScanIngredient`. `PhotoIntelligencePanel` receives `confirmedScanIngredients` separately from the combined recipe-search ingredients, so a manual entry is not silently recorded as a confirmed photo detection.

## Example: unconfirmed detection stays out

The existing local run for `Soya-Bean-Milk-2W.jpg` returned `tofu` at `0.4338`. In single-ingredient mode this was below the candidate minimum of `0.55`; the UI showed no candidate, the confirmed scan list remained empty, and the existing UI receipt recorded no visible scan item. It therefore could not be confirmed or passed to the graph as a photo-confirmed ingredient.

Separately, even the displayed Lemon candidate above stays out until the cook checks it. This is the intended distinction between a model proposal and a cook-confirmed scan ingredient.

## Missing control and limits

- The existing receipts record detections, visible items, timing, and graph outcomes, but do not contain an attempt-level event tying a specific detection ID to confirmation and later removal. The after-removal row is therefore code-traced, not empirically replayed.
- The FE commit is local in this checkout; remote-default presence and a fresh default-build walkthrough are not established here.
- These examples do not establish cohort-wide detector quality or the under-3-second integrated latency target. The existing 13-image diagnostic cohort still includes wrong accepted labels and is not an independent evaluation set.

This receipt documents the photo-to-confirmed-list handoff only. Recipe matching remains separate, and a recipe match is not a substitution proposal.
