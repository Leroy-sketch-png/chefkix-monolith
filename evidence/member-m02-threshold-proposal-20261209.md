# M-02 prospective evaluation proposal — 2026-12-09

**LEAD freeze decision, 2026-12-10: diagnostic rules adopted; inventory not admitted; NOT RUN. local diagnostic execution authorized after manifest and label freeze.** MEMBER may independently assemble the permitted cohort, annotate all classes and forms, verify negatives and OOS-only labels, and check hashes against the frozen 12 and any available training/split manifests. Record matching, nonmatching and unavailable comparisons separately. Build and exercise the timing/outcome recorder with synthetic fixture events only; these are not detector runs or latency observations. MEMBER owns offline preparation and may run approved local descriptive inference and timing once the permitted manifest and labels are frozen, without waiting for LEAD. Official held-out claims still require LEAD verification of checkpoint and split provenance. No retraining or new permissions. The owner defers rotation: no key rotation, revocation or testing freeze on account of the reported output exposure. Residual risk is acknowledged; misuse is not established. Never log secret values.

| Decision field | Frozen ruling |
| --- | --- |
| Model and form | Use only the checkpoint SHA, 30 named classes, raw forms and confidence >=0.20 listed below. Pin preprocessing, NMS and runtime versions; no tuning. A supported name in an unsupported prepared form is OOS. |
| Inventory and labels | Minimum 50 distinct positive and 50 verified-negative images per class, 60 OOS-only images. Label all 30 classes present/absent/unknown and visible form before prediction; use independent label review and resolve disagreements or retain unknown. Exclude unknown cells from precision/recall, report their counts. Freeze permitted source, file hashes, label version and grouping. Collapse exact copies; group near-duplicates, crops and same capture/session before selection; retain one representative per group. Exclude the observed 12 and their derivatives. |
| Scoring | Adopt all four point thresholds below jointly: macro precision and recall each >=90%, every class each >=80%, OOS-only image FPR <=5%. At least 50 predicted-positive known-label observations per class required for precision. Report counts and Wilson 95% intervals per proportion; intervals describe uncertainty, not extra pass gates. No averaging around missing classes. Multiple boxes count once per image/class; report box totals and same-class IoU>=0.50 flags separately, not a duplicate-object rate. Preserve mixed/OOS false labels. Successful empty response on a positive is an FN; record abstentions, policy withholds, errors and timeouts separately. No unqualified pass with failed requests. |
| Previous evidence | Frozen 12: 10 TP / 4 FP / 0 FN, all four FP on OOS-only photos, two OOS-only abstentions; descriptive only. Reported 18/30 class coverage leaves 12 unrepresented; coverage is not precision, recall or a 30-class pass. Keep that coverage separate from the 12-image baseline; require the class-by-form inventory and receipt before treating it as verified. No retrospective thresholds. |
| Latency | Strictly <3,000 ms, not <=. Before measurement freeze case order, repeats, cold/warm status, physical device model, OS/browser versions, network, server CPU/accelerator, FE/AI/monolith revisions or digests, detector hash and route/fallback. Time image submission through first visible actual substitute; mark detection, identity confirmation, required taps, allergen disposition and same-pair evidence separately. Report wall time including user action and processing-only time, each attempt and count under target / all prespecified attempts. No positive-path pass for errors, withholding, timeout, manual search or recipe cards. No cohort pass unless all planned positive attempts produce the intended result under target. Emulation is a separate diagnostic, not phone evidence. Three warm local Lemon repeats are not three independent photos; retain earlier 3,131 ms evidence outlier. |
| Independence and ownership | LEAD owns checkpoint provenance and admission of official held-out claims, not approval of individual local diagnostic runs. Request from checkpoint custodian: original source/version, permitted use, training/validation/test image manifests or privacy-preserving hashes and capture groups, class/form map, training/export settings, weights hash and lineage linking that run to the shipped artifact. Do not request keys or private image contents. LEAD must check rights and split/group overlap against a pinned inventory. If unavailable, independence is UNKNOWN: report permitted local results as descriptive, with independence unverified, never held-out acceptance. If no permitted cohort, NOT RUN. Unknown independence limits claims, not preparation: do not describe a cohort as independent or results as held-out without verified separation. |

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

## Original MEMBER request for held-out acceptance (superseded by ruling above)

- Approve or revise the 30-class/food-form scope and the proposed 50 positive + 50 negative examples per class and 60 OOS-only images.
- Approve the image source/use and review training-split overlap evidence.
- Approve or revise metric denominators, confidence-interval reporting, and all four thresholds.
- Freeze exact image inventory, labels, file hashes, model/checkpoint hash, and operating point before inference.
- If an eligible independent cohort cannot be assembled, record `NOT_RUN` with the missing source/provenance; do not score a substitute cohort as held-out. Report any permitted local diagnostic separately.
