# M-02 prospective evaluation proposal — 2026-12-09

**LEAD freeze decision, 2026-12-10 (updated): diagnostic protocol and thresholds adopted; historical frozen-12 result remains descriptive; new prospective cohort not yet collected/scored.** MEMBER may proceed without further LEAD approval on a fresh-photo lane once the objective admission checks in [the lineage and collection receipt](lead-m02-yolo-lineage-and-collection-plan-20261210.md) are recorded: exact checkpoint/protocol pin; already permitted source/use; original captures after the embedded run timestamp; no downloads, reused photos or derivatives; protected capture provenance/group IDs and hashes; blind all-class labels and frozen manifest; and deduplication/grouping. This permits local descriptive inference and timing; it does not establish broad training independence or a held-out claim. The old trainer bundle is optional for retrospective overlap checks on the frozen 12 and MEMBER v4 cohorts, not a prerequisite for the fresh lane. MEMBER should record per-class and OOS shortfalls rather than wait for another LEAD approval. Build and exercise the timing/outcome recorder with synthetic fixture events only; these are not detector runs or latency observations. No retraining or new permissions. The owner defers rotation: no key rotation, revocation or testing freeze on account of the reported output exposure. Residual risk is acknowledged; misuse is not established. Never log secret values.

| Decision field | Frozen ruling |
| --- | --- |
| Model and form | Use only the checkpoint SHA, 30 named classes, raw forms and confidence >=0.20 listed below. Pin preprocessing, NMS and runtime versions; no tuning. A supported name in an unsupported prepared form is OOS. |
| Inventory and labels | Minimum 50 distinct positive and 50 verified-negative images per class, 60 OOS-only images. Label all 30 classes present/absent/unknown and visible form before prediction; use independent label review and resolve disagreements or retain unknown. Exclude unknown cells from precision/recall, report their counts. Freeze permitted source, file hashes, label version and grouping. Collapse exact copies; group near-duplicates, crops and same capture/session before selection; retain one representative per group. Exclude the observed 12 and their derivatives. |
| Scoring | Adopt all four point thresholds below jointly: macro precision and recall each >=90%, every class each >=80%, OOS-only image FPR <=5%. At least 50 predicted-positive known-label observations per class required for precision. Report counts and Wilson 95% intervals per proportion; intervals describe uncertainty, not extra pass gates. No averaging around missing classes. Multiple boxes count once per image/class; report box totals and same-class IoU>=0.50 flags separately, not a duplicate-object rate. Preserve mixed/OOS false labels. Successful empty response on a positive is an FN; record abstentions, policy withholds, errors and timeouts separately. No unqualified pass with failed requests. |
| Previous evidence | Frozen 12: 10 TP / 4 FP / 0 FN, all four FP on OOS-only photos, two OOS-only abstentions; descriptive only. Reported 18/30 class coverage leaves 12 unrepresented; coverage is not precision, recall or a 30-class pass. Keep that coverage separate from the 12-image baseline; require the class-by-form inventory and receipt before treating it as verified. No retrospective thresholds. |
| Latency | Strictly <3,000 ms, not <=. Before measurement freeze case order, repeats, cold/warm status, physical device model, OS/browser versions, network, server CPU/accelerator, FE/AI/monolith revisions or digests, detector hash and route/fallback. Time image submission through first visible actual substitute; mark detection, identity confirmation, required taps, allergen disposition and same-pair evidence separately. Report wall time including user action and processing-only time, each attempt and count under target / all prespecified attempts. No positive-path pass for errors, withholding, timeout, manual search or recipe cards. No cohort pass unless all planned positive attempts produce the intended result under target. Emulation is a separate diagnostic, not phone evidence. Three warm local Lemon repeats are not three independent photos; retain earlier 3,131 ms evidence outlier. |
| Independence and ownership | LEAD owns any stronger retrospective/official held-out claim, not approval of the objective-gated fresh-photo lane. Fresh original captures after the embedded run timestamp, with documented permitted use, protected source/date/hash/group provenance, no reused/downloaded photos or derivatives, and frozen blind labels may be scored descriptively without the old training manifests or further LEAD approval. This supports only a time-based, timestamp-conditional non-use statement for the recorded run, not broad training independence. The original source/version and train/validation/test manifests, class/form map, settings, selection history and augmentation lineage remain optional inputs for retrospective frozen-12/MEMBER-v4 overlap review and stronger independence claims. Do not request keys or private image contents. If the fresh-lane admission checks fail or source/use is not permitted, do not capture/score that item; state the exact shortfall. |

## Pinned detector and scope

- Checkpoint: `models/yolov8_food_ingredients.pt`; SHA-256 `06e0965c4ab1530a3e2e82914c204556f4f3e9ad653775874e1e46344272311f`.
- Keep the existing 30 classes and current operating point unchanged. Confidence threshold: `0.20`, the endpoint default recorded in the frozen baseline protocol.
- Supported classes: apple, banana, beef, bell pepper, cabbage, carrot, chicken, chili, crab, egg, eggplant, garlic, ginger, jalapeno, kiwi, lemon, lettuce, mango, mushroom, onion, oyster, pea, pork, potato, rice, salmon, shrimp, spinach, tofu, tomato.
- Evaluate raw ingredient imagery/forms represented by the checkpoint contract. Prepared dishes, Butter, milk, and other absent classes/forms are out of scope (OOS), not supported-class misses.
- Do not retrain, tune confidence, change post-processing, or select model settings using the evaluation cohort.

## Proposed fresh cohort

MEMBER's fresh prospective collection target is the following **descriptive image-level cohort**. It is not held out from training by default. Once the objective admission checks above are recorded, no additional LEAD approval is required to collect, freeze and run the already-authorized local descriptive diagnostic:

1. **Supported-class positives:** at least 50 distinct positive images for each of the 30 classes (at least 1,500 positive image-class observations). One image may count for more than one class only when each class is visibly present and all labels are annotated.
2. **Supported-class negatives:** at least 50 distinct verified-negative images for each class. Annotate presence/absence for all 30 classes on every image; unclear labels are marked unknown before freeze and are not silently treated as negatives.
3. **OOS-only set:** at least 60 distinct images containing OOS targets/forms and no supported class. At the proposed 5% point threshold, this permits at most 3 OOS-only images with any supported prediction.
4. **Independence and integrity:** no reuse of any of the frozen 12 convenience-baseline photos; no duplicates or near-duplicates; record source, use permission, labeler/adjudication, file SHA-256, and any available split/provenance showing separation from detector training data. Freeze this inventory and labels before inference.

The 50-positive/50-negative per-class counts and 60 OOS-only count are the frozen minimum denominators. Report exact denominators and 95% binomial confidence intervals alongside point estimates; these finite-cohort thresholds do not by themselves prove population-wide accuracy or power.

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

For this **new cohort only**, the frozen joint point thresholds are:

1. Macro image-class precision **>= 90%**.
2. Macro image-class recall **>= 90%**.
3. Per-class precision and recall **>= 80% for every one of the 30 classes**.
4. OOS-only image false-positive rate **<= 5%**.

These thresholds, denominators, and the role of intervals are frozen for this run; do not revise them after capture or after seeing predictions. No criteria apply retrospectively to the frozen 12-image baseline.

## Data availability and run disposition

At the time of the original proposal, no fresh ingredient-image cohort was inventoried. The local AI-service repo contains the pinned detector but no training dataset. Its detector card records `/content/dataset/data.yaml`; those training files are not present in this checkout, so old-cohort overlap cannot currently be checked. The AI-service `data/` directory contains graph JSON artifacts, not an image dataset. The previously supplied 12 photos are already frozen and observed; they cannot satisfy the fresh lane.

**At the original proposal freeze: cohort inventory NOT AVAILABLE; evaluation NOT RUN.** MEMBER may now fill the fresh descriptive cohort using the admission checks above; the old training-split bundle is not a prerequisite for that lane. Do not substitute the frozen 12 or previously selected MEMBER v4 photos. A broad independence/held-out statement remains unavailable without source manifests and augmentation lineage.

## Separate latency and integration gate

The signed user-visible photo-to-suggestion target remains **< 3,000 ms**. Reuse the three Lemon timings only at their recorded single-photo/local-build/runner scope; they are not a 30-class or cohort-wide latency pass. M-02 also remains open until the real photo-to-identity-to-substitute flow, allergen disposition/abstention, and same-pair evidence are reproducibly verified as required by the backlog.

## Original MEMBER request for held-out acceptance (superseded for the fresh descriptive lane)

- The objective-gated fresh lane above does not require another LEAD approval for source admission, denominators, or thresholds.
- Historical frozen-12/MEMBER-v4 overlap review remains optional and requires the original source/split/augmentation metadata if a stronger retrospective claim is sought.
- Freeze exact image inventory, labels, file hashes, model/checkpoint hash, and operating point before inference.
- If an eligible independent cohort cannot be assembled, record `NOT_RUN` with the missing source/provenance; do not score a substitute cohort as held-out. Report any permitted local diagnostic separately.
