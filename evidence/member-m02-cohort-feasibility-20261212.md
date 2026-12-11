# M-02 fresh-cohort feasibility and checkpoint-pin reconciliation — 2026-12-12

**Status: full cohort NOT RUN; no admissible new prospective captures were staged in the inspected local M-02 workspace.** This is a scoped local audit, not a claim that no images exist elsewhere on the user's computer.

## Frozen acceptance remains unchanged

- Checkpoint: `models/yolov8_food_ingredients.pt`, 30 classes, confidence `0.20`; no retraining or tuning.
- At least 50 distinct positive and 50 verified-negative image-class observations for each of the 30 supported classes; at least 50 predicted-positive known-label observations per class are needed to evaluate precision.
- At least 60 OOS-only images, with every supported class verified absent.
- Joint point thresholds: macro precision and recall `>=90%`; every class precision and recall `>=80%`; OOS-only image FPR `<=5%`.
- Latency is a separate integration gate: image submission through the first visible actual substitute must be strictly `<3,000 ms`; retain every planned attempt and every error, timeout, abstention, or withheld result.

## Checkpoint pin reconciliation

- SHA-256 recomputed from the local checkpoint bytes with Windows `certutil`: `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f` (155,624,177 bytes).
- The local model card and LEAD's lineage/collection plan agree with that hash.
- The unchanged frozen threshold-proposal file SHA-256 is `cc9e73a39842efd446c122965f56cd6118c9d0e6112eee92a63b2d72e1330cf0`; the LEAD lineage/collection plan SHA-256 is `a66c2074e37d8673a1833a0342d020a4f34d057edcf09f8a2a1b05f1832e95ce`. Preserve both file pins with the verified checkpoint SHA and this erratum in any future frozen manifest.
- The frozen MEMBER threshold proposal contains `06e0965c4ab1530a3e2e82914c204556f4f3e9ad653775874e1e46344272311f`, which does not match the model bytes. Preserve that original decision record; for any future capture manifest and local run, use the byte-verified hash above and cite this erratum. This corrects only the artifact identity typo; it does not change class scope, operating point, thresholds, or denominators.
- Embedded checkpoint run timestamp recorded in LEAD's plan: `2026-01-28T08:08:52.767217` (timezone not included in the metadata string). Require authentic capture timestamps later than this recorded timestamp, plus the provenance checks below.

## Admissible cohort inventory as of this audit

The inspected local evidence areas were `m02-diagnostic-20261210`, `m02-diagnostic-20261211`, `m02-openimages-v7`, and `m02-roboflow-audit-20261210`. The new-lane staging folder has not been populated. The December 8 twelve-image convenience baseline is already frozen. Open Images V7 and Roboflow v4 materials are downloaded candidates and are explicitly ineligible for the fresh-capture lane; their labels/forms/source rights are not a substitute for the leader's original-capture rule. The December 11 directory contains the synthetic recorder fixture, not new food captures.

Per-class admitted counts and shortfalls are in [the feasibility ledger](member-m02-class-feasibility-20261212.csv). Every class currently has `0/50` eligible positive observations and `0/50` verified-negative observations; predictions are `NOT_RUN`, so predicted-positive precision denominators are not yet measurable. The OOS-only set is `0/60`. The prior 12-image baseline and the one-photo Lemon timing remain descriptive and do not fill these denominators.

## Objective admission checks

| Check | Current status | Evidence needed to pass |
| --- | --- | --- |
| Exact checkpoint/protocol pin | PARTIAL: checkpoint bytes verified; proposal typo recorded above | Use the reconciled SHA and keep threshold/protocol hash with the frozen manifest |
| Permitted source/use | NOT RECORDED for a new cohort | Original capture source and already-permitted use basis for every image |
| Original post-checkpoint capture | 0 staged | Unedited, newly captured original images with authentic date/time metadata |
| Protected provenance | NOT STARTED | Opaque image ID, SHA-256, capture group and source/date metadata |
| Blind all-class labels | 0 frozen | Human-reviewed `PRESENT/ABSENT/UNKNOWN` labels for all 30 classes before seeing predictions |
| Exact/near-duplicate and group review | NOT STARTED | Exact-hash deduplication, near-duplicate review, one representative per physical instance/session group |
| Detector inference and UI timing on this lane | NOT RUN | Run only after the objective checks and label freeze; preserve all outcomes and timing attempts |

## Next steps

1. Put permitted, original camera captures in a local-only intake folder; do not include web downloads, reused photos, crops, or the frozen 12.
2. Use the blank [intake template](member-m02-fresh-cohort-intake-template-20261212.csv). One photo may contribute to multiple positive classes only when each is visibly present. Label all 30 classes on every photo; use `UNKNOWN` rather than guessing. Mark an OOS-only image only when an unsupported target/form is present and all 30 supported classes are verified absent.
3. Have the labeler finish and freeze labels before any detector prediction. I can prepare candidate labels for your review from the photos; you must confirm or mark uncertainty, and the predictions must remain hidden until freeze.
4. After admission passes, run the pinned detector at `0.20`, score class presence, then separately run the real photo-to-graph path and user-visible latency. Do not describe this as broad training independence or an official held-out set without the missing trainer manifests.

## Execution note

No fresh-cohort inference or timing was run for this receipt. In this session the Docker engine pipe also returned permission denied, so there is no new container runtime result to report. Existing historical smoke, 12-photo baseline, and Lemon timings remain unchanged.

## Runtime follow-up (2026-12-12)

Docker access was subsequently available for read-only local verification. The existing `chefkix-ai-m02` container was healthy, and its `/app/models/yolov8_food_ingredients.pt` file was read and hashed at 155,624,177 bytes with SHA-256 `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`, matching the byte-verified checkpoint above. No inference was run: the fresh-photo admission and blind-label freeze conditions remain unmet. The fuller local runtime record is in the [M-01/M-02 runtime refresh receipt](member-m01-m02-runtime-refresh-20261212.md).
