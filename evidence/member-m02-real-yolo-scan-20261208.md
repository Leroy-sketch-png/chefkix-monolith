# Member M-02: real local YOLO scan and graph handoff

**Date:** 2026-12-08 (Asia/Saigon)
**Result:** Live service integration verified; visual recognition quality is not yet acceptable for butter/milk.

## What was exercised

Signed in to the local Chefkix web app as the seeded test user and used `/scan` to upload three supplied ingredient photos. The app's server-side detector proxy was configured in the FE `.env.local` as `http://localhost:8001/api/v1/ingredient-detection`. Docker showed `chefkix-ai-m02` healthy with host port `8001` mapped to container port `8000`.

The `chefkix-ai-m02` container logs confirm the images reached the real endpoint `POST /api/v1/ingredient-detection?confidence_threshold=0.2`, and identify the loaded model as `yolov8_food_ingredients`. Four requests were observed: butter (3 detections, 470.36 ms), milk (0 detections, 576.44 ms), a repeat milk scan (0 detections, 573.06 ms), and lemon (3 detections, 464.63 ms). All returned HTTP 200. These are service-side elapsed times from the container logs.

## Results against the visible contents

| Supplied image | UI detector output | Assessment |
|---|---|---|
| `butter.jpg` | tofu 0.41, mango 0.40, tofu 0.36 | Miss: butter was not recognized; all returned labels are false for this image. |
| `Glass-and-bottle-of-milk-fe0997a.jpg` | No detections (twice) | Miss: milk was not recognized in either run. |
| `Health-GettyImages-1826614930-72c08b81b4474af9a9f86438e5f78485.jpg` | lemon 0.93, 0.90, 0.85 | Correct ingredient class, with three boxes for a photo containing several lemons. This is one positive image, not an accuracy estimate. |

The UI displayed `PyTorch UNKNOWN` beside timing data. In the UI this is the runtime/device label, not the model name; the container logs independently identify `yolov8_food_ingredients`. The UI did not show a device value, so use the service log as the model-identity evidence for this run.

## Verified downstream connection

After explicitly confirming one lemon detection in the UI, the scan flow:

1. sent the confirmed name `lemon` to recipe matching (zero exact-overlap recipes were available in the local catalog for this scan);
2. loaded the ingredient knowledge-graph options for lemon;
3. showed the graph edge **Lemon → lime**, ratio 1, described by the graph as similar acidity with a different flavor profile;
4. resolved the exact FooDB crosswalk identities **Lemon `FOOD00054` / foodb:1.0:food-id:54** and **Lime `FOOD00053` / foodb:1.0:food-id:53**; and
5. returned **192 shared listed compounds matched by exact source compound ID** from the pinned FooDB export.

The second graph option, `white vinegar`, had no exact FooDB identity, so the UI correctly withheld a compound comparison. This confirms fail-closed behavior for an unmapped name. Shared compound presence is not evidence of recipe suitability, taste, amount, nutrition, allergen status, or safety.

## Status and follow-up

- **Live AI service path:** PASS. The browser upload reached the M-02 container and the named YOLOv8 model, not the FE mock path.
- **Lemon → graph → FooDB crosswalk → compound evidence:** PASS for this one confirmed example.
- **Recognition baseline:** FAIL for the butter and milk examples; both need to be included as labeled misses in the evaluation set.
- **Coverage/accuracy claim:** Not established. Three distinct photos (with milk repeated once) are only a smoke test, not a benchmark.
- **M-02 closure:** Do not mark fully complete from this run. Preserve this as a real-runtime baseline, then evaluate a labeled multi-class set; verify duplicate-box handling and expose the model name in the UI. Re-run the misses after any model, threshold, or post-processing change.

The FE evidence manifest still describes real YOLOv8 and CLIP endpoints as leader dependencies (`src/features/thesis-engineering/data/thesisEvidenceManifest.ts`). This run verifies YOLO for this local configuration only; CLIP was not exercised. Reconcile that manifest with the lead before using it as a closure checklist.

No model training, code change, database mutation, commit, or push was performed during this test.
