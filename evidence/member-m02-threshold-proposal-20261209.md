# M-02 prospective evaluation threshold proposal — 2026-12-09

**Status: MEMBER proposal for LEAD decision; not approved and not run.** The decision must be recorded before any new evaluation cohort is run. These criteria do not apply retroactively to the frozen 12-image descriptive baseline.

## Proposed scope

- Keep the existing `yolov8_food_ingredients.pt` checkpoint and its 30 supported classes unchanged.
- Keep Butter, milk, and all other labels absent from the checkpoint out of the supported-class acceptance scope.
- Score image-class presence: each expected class counts once per image, regardless of box count. Report per-class values and macro averages so common classes cannot hide weak classes.
- Report out-of-scope-only images separately; a supported-class prediction on an image containing only out-of-scope targets counts as a false positive for the OOS-only rate.

## Candidate acceptance thresholds

For a **new, frozen evaluation cohort only**, MEMBER proposes:

1. Macro image-class precision **≥ 90%**.
2. Macro image-class recall **≥ 90%**.
3. Precision and recall **≥ 80% for every in-scope class**; a class without the pre-approved minimum number of positive and negative examples is `NOT_EVALUABLE`, and the overall result cannot be called a pass for the full 30-class scope.
4. OOS-only image false-positive rate **≤ 5%**.

LEAD must approve or revise these values and the per-class minimum sample counts before the cohort is run. Retain all abstentions, failed requests, timeouts, and withheld outcomes in the report; do not drop them from the cohort.

## Separate latency observation

The existing `< 3,000 ms` target remains unchanged. Keep the Lemon timing evidence scoped to the previously measured single-photo local run/repeats on that build and runner; it is not an accuracy result, a 30-class latency claim, or a deployment claim.

## Existing baseline boundary

The frozen 12-image cohort remains descriptive only (10 TP / 4 FP / 0 FN at image-class presence). It was already observed, so it is not used to choose, tune, or pass/fail against this proposal. Do not use it for training or threshold tuning.

## LEAD decision to record before execution

- Approved supported-class scope (default proposal: the checkpoint's 30 classes).
- Approved thresholds and per-class minimum sample counts.
- Approved new-cohort inventory, labels, and permitted source/use.
- Decision on whether the proposed evaluation is feasible with the available cohort; otherwise record `NOT_RUN` and the exact missing input.
