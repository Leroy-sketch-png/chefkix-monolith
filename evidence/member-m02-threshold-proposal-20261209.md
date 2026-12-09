# M-02 prospective evaluation proposal — 2026-12-09

**Status: MEMBER proposal for LEAD decision; not approved and not run.** No new detector scores were generated while preparing this proposal. LEAD must approve and freeze the cohort, source, labels, and acceptance rule before the run.

## Pinned detector and scope

- Checkpoint: `models/yolov8_food_ingredients.pt`; SHA-256 `06e0965c4ab1530a3e2e82914c204556f4f3e9ad653775874e1e46344272311f`.
- Keep the existing 30 classes and current operating point unchanged. Confidence threshold: `0.20`, the endpoint default recorded in the frozen baseline protocol.
- Supported classes: apple, banana, beef, bell pepper, cabbage, carrot, chicken, chili, crab, egg, eggplant, garlic, ginger, jalapeno, kiwi, lemon, lettuce, mango, mushroom, onion, oyster, pea, pork, potato, rice, salmon, shrimp, spinach, tofu, tomato.
- Evaluate raw ingredient imagery/forms represented by the checkpoint contract. Prepared dishes, Butter, milk, and other absent classes/forms are out of scope (OOS), not supported-class misses.
- Do not retrain, tune confidence, change post-processing, or select model settings using the evaluation cohort.

## Proposed fresh cohort

For LEAD approval, MEMBER proposes a **new, held-out, image-level cohort** with:

1. **Supported-class positives:** at least 50 distinct positive images for each of the 30 classes (at least 1,500 positive image-class observations). One image may count for more than one class only when each class is visibly present and all labels are annotated.
2. **Supported-class negatives:** at least 50 distinct verified-negative images for each class. Annotate presence/absence for all 30 classes on every image; unclear labels are marked unknown before freeze and are not silently treated as negatives.
3. **OOS-only set:** at least 60 distinct images containing OOS targets/forms and no supported class. At the proposed 5% point threshold, this permits at most 3 OOS-only images with any supported prediction.
4. **Independence and integrity:** no reuse of any of the frozen 12 convenience-baseline photos; no duplicates or near-duplicates; record source, use permission, labeler/adjudication, file SHA-256, and any available split/provenance showing separation from detector training data. Freeze this inventory and labels before inference.

The 50/50 per-class counts are MEMBER's proposed minimums, not a LEAD-approved requirement. Report exact denominators and 95% binomial confidence intervals alongside point estimates; these finite-cohort thresholds do not by themselves prove population-wide accuracy.

## Metric definitions and candidate acceptance criteria

For each supported class on each eligible image, truth is image-level presence in the declared food form; prediction is at least one returned box for that class at confidence `>= 0.20`. Multiple boxes for one class on one image count once for image-class scoring; separately report raw box counts and the existing overlap diagnostic.

- `TP_c`: class is present and predicted.
- `FP_c`: class is absent and predicted.
- `FN_c`: class is present and not predicted, including a successful HTTP 200 response with zero detections (also report that response as an abstention).
- `Precision_c = TP_c / (TP_c + FP_c)`; `Recall_c = TP_c / (TP_c + FN_c)`.
- Macro precision and macro recall are the unweighted means of the 30 per-class values. Report all per-class numerators and denominators. If a class has fewer than 50 ground-truth positives, fewer than 50 verified negatives, or fewer than 50 predicted-positive image-class records for precision, mark that class `NOT_EVALUABLE`; the full-30-class result cannot pass.
- Separately report supported-class false predictions on **all photos containing OOS targets**, including mixed supported/OOS photos, as image-class and image counts. The OOS-only FPR below is an additional metric, not a replacement for these false-positive counts.
- `OOS-only image FPR = OOS-only images with >=1 supported-class prediction / all frozen OOS-only images submitted`. The denominator must be at least 60.
- Retain and report every request failure, timeout, abstention, and withheld result separately. A request failure is not an abstention and must not be dropped or counted as a successful empty prediction; any such case prevents an unqualified pass unless LEAD approves a treatment before freeze.

For the **new cohort only**, MEMBER proposes:

1. Macro image-class precision **>= 90%**.
2. Macro image-class recall **>= 90%**.
3. Per-class precision and recall **>= 80% for every one of the 30 classes**.
4. OOS-only image false-positive rate **<= 5%**.

LEAD may approve or revise the sample counts, denominators, confidence-interval role, and thresholds. No criteria apply retrospectively to the frozen 12-image baseline.

## Data availability and run disposition

The local AI-service repo contains the pinned detector but no fresh ingredient-image cohort. Its detector card records the training data path as `/content/dataset/data.yaml`; that training manifest/images are not present in this checkout, so training-set overlap cannot currently be checked. The AI-service `data/` directory contains graph JSON artifacts, not an image dataset. The previously supplied 12 photos are already frozen and observed; they cannot satisfy this proposal.

**Cohort inventory: NOT AVAILABLE. Evaluation: NOT RUN.** Exact missing input: a permitted held-out image set meeting the proposed per-class and OOS counts, plus source/training-split provenance sufficient for LEAD to review overlap and permitted use. Do not substitute Butter/milk collection or the old 12 images.

## Separate latency and integration gate

The signed user-visible photo-to-suggestion target remains **< 3,000 ms**. Reuse the three Lemon timings only at their recorded single-photo/local-build/runner scope; they are not a 30-class or cohort-wide latency pass. M-02 also remains open until the real photo-to-identity-to-substitute flow, allergen disposition/abstention, and same-pair evidence are reproducibly verified as required by the backlog.

## LEAD decision required before execution

- Approve or revise the 30-class/food-form scope and the proposed 50 positive + 50 negative examples per class and 60 OOS-only images.
- Approve the image source/use and review training-split overlap evidence.
- Approve or revise metric denominators, confidence-interval reporting, and all four thresholds.
- Freeze exact image inventory, labels, file hashes, model/checkpoint hash, and operating point before inference.
- If an eligible independent cohort cannot be assembled, record `NOT_RUN` with the missing source/provenance; do not score a substitute cohort.
