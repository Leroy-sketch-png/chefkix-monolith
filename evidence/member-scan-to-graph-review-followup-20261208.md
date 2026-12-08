# Scan-to-graph review follow-up — 2026-12-08

## Result

The P2 stale-result issue in the scan graph card is fixed in the FE working tree and its focused tests/typecheck pass. M-01 and M-02 remain open. This receipt records an exploratory 12-image screen, not a frozen acceptance evaluation.

## P2 frontend fix

`PhotoIngredientGraphSubstitution` now binds its result state to the selected ingredient, confirmed ingredient list, and allergen constraints. A context change immediately hides the prior result, aborts the active request, closes the card, and resets loading/error/result state. Response handlers ignore a cancelled or superseded request.

Verification in `chefkix-fe`:

- Focused rerender suite — **6/6 passed**. It separately changes the confirmed ingredient list, allergy profile, and selected source after a completed result; for in-flight requests it verifies ingredient-list abort plus ignored late success, and allergy-change abort plus ignored `AbortError`.
- Focused component coverage — **73.21% statements, 50% branches, 80% functions, 72.72% lines**. Remaining uncovered lines are status-message variants, the explicit close-card path, and the ordinary non-abort error display; these are outside the stale-context behavior under review.
- `node node_modules/typescript/bin/tsc --noEmit --pretty false` — **passed**.
- `git diff --check` — **passed**.
- A broad coverage invocation ran **305 passing suites / 1,462 passing tests / 1 skipped**. Jest returned exit 1 because the repository-wide 70% branch threshold was applied while collecting coverage for this one component (50% branches); its reporter also failed to resolve the positional test-path argument. The corrected focused coverage command passes with the repository threshold disabled for this scoped measurement. This is not a clean full-suite coverage run.

## M-01 — still open

The local browser reached `/scan` as a guest; the prior test session had expired. The local Cook Now route had no recipe loaded in the previous walkthrough, so no actual AI proposal was submitted to `CookingSubstitutionButton` in this follow-up. I did not claim live same-proposal acceptance or create/publish a recipe. The current Chrome UI input call failed with `GetCursorPos: Access is denied`, preventing local sign-in through the available UI automation.

The remaining proof is unchanged: sign in locally, load a real recipe/cooking session, capture the actual AI-proposed supported pair (Butter → Coconut oil, FooDB 667 → 973 if proposed), and verify provenance plus the visible exact-ID compound comparison on that same proposal. Also capture an unresolved/mismatched proposal and confirm that no compound comparison is shown.

## M-02 — exploratory cohort only

I screened the 12 supplied photos once against the local `yolov8_food_ingredients` endpoint at confidence threshold `0.2`. The endpoint returned HTTP 200 for all 12. Labels below are image-level presence labels for classes supported by the checkpoint; box localization and duplicate boxes were not scored. `Expected supported classes: —` means the pictured target is outside the checkpoint's class list, not that the picture contains no ingredient. Predictions on those rows are counted as false positives for this exploratory calculation.

| Photo | Expected supported classes | Detected classes | Image-level result |
|---|---|---|---|
| `Glass-and-bottle-of-milk-fe0997a.jpg` | — (milk unsupported) | — | No supported class predicted |
| `Soya-Bean-Milk-2W.jpg` | — (soy milk unsupported) | tofu | FP |
| `apple-cider-vinegar.jpg` | apple (visible apples) | apple | TP; vinegar itself unsupported |
| `images (4).jpg` | — (ghee/honey unsupported) | lemon | FP |
| `Health-GettyImages-1826614930-72c08b81b4474af9a9f86438e5f78485.jpg` | lemon | lemon | TP |
| `images (3).jpg` | — (salt/spices unsupported) | rice | FP |
| `how-to-properly-store-spices.jpg` | — (pictured spices unsupported) | — | No supported class predicted |
| `5-Vegetables-That-Are-Healthier-Cooked-8c1c0fcf83684bca8d11a189ad8a0373.jpg` | carrot, eggplant, onion | carrot, eggplant, onion | 3 TP |
| `images (2).jpg` | bell pepper, carrot, tomato | bell pepper, carrot, tomato | 3 TP |
| `Health-GettyImages-932322578-0ca6dcbbd61c44ee9ec5c593250e3060.jpg` | garlic | garlic | TP |
| `images (1).jpg` | — (butter unsupported) | tofu | FP |
| `Ot_Da_Lat_1.jpg` | chili | chili | TP |

Exploratory class-presence counts: **TP 10, FP 4, FN 0; precision 71.4%, recall 100%** over the supported visible labels above. This is not object-detection accuracy or a representative benchmark. In particular, recall excludes out-of-taxonomy targets such as milk, butter, vinegar, ghee, honey, salt, and spices; the 100% figure must not be read as target-ingredient recall.

One-request local HTTP timing (upload plus response parsing): median **293.6 ms**, nearest-rank p95 **1,119.1 ms**, max **1,119.1 ms**; all 12 were under 3 seconds. Three earlier UI scan samples were approximately **0.79 s (butter), 1.07 s (milk/no detections), and 0.91 s (lemon)**. These are single scan-result observations, not the required repeated photo → confirmed ingredient → graph substitute → allergen disposition → same-pair FooDB evidence path. No repeated, warm-up-controlled end-to-end measurement was completed here.

## Required next steps

1. Sign in to the local app and load a real cooking recipe/session to finish M-01 same-proposal positive and unresolved cases.
2. Freeze the M-02 case labels and pass thresholds before rerun; evaluate every image for classes, boxes, false positives, misses, duplicates, and abstentions.
3. If butter remains in scope, collect separately labeled training/validation data and train/evaluate a checkpoint that includes butter; changing confidence alone cannot add an absent class.
4. Pin FE revision, AI image/checkpoint hash, device, graph/FooDB pins; after one warm-up, repeat the complete positive path three times and retain every result/failure.

No model was retrained. No recipe was created or published. No deployment database was changed. The M-01/M-02 acceptance gates remain open.

## Latest verification — signed-in deployed UI and full suites (2026-12-08)

This section records the later deployed-site run and supersedes the earlier note that only a guest/local browser attempt was available. It does not change the acceptance criteria or turn the exploratory screen into a benchmark.

### Automated checks

| Repository | Check | Result |
|---|---|---|
| `chefkix-fe` | Full Jest suite (`node_modules/.bin/jest.cmd --runInBand`) | **305 suites passed, 1 skipped; 1,478 tests passed, 1 skipped; 0 failed.** The suite included `PhotoIngredientGraphSubstitution` context-change, abort, and late-response regressions. Jest emitted a non-blocking haste-name collision for `.next/standalone/package.json`. |
| `chefkix-fe` | TypeScript (`node_modules/.bin/tsc.cmd --noEmit`) | **Passed.** |
| `chefkix-ai-service` | Full pytest suite (`python -m pytest -q`) | **754 passed, 16 skipped; 0 failed; 76% total coverage.** The PyTorch graph-loader tests were 2 passed, 1 skipped. |
| `chefkix-monolith` | Full Maven reactor (`mvn -B test`, Maven 3.9.9 + Temurin Java 21 container) | **BUILD SUCCESS across all 10 modules: 614 tests, 0 failures, 0 errors, 4 skipped (610 passed).** Surefire XML totals were aggregated from all module reports. |

The AI suite exposed that the detector runtime pins PyTorch 2.4.1, which has `add_safe_globals` but not the scoped `safe_globals` context manager. The loader now allowlists only the trusted PyG container types on 2.4.1 and keeps `weights_only=True`; newer PyTorch versions continue using the scoped context manager. No unrestricted pickle fallback was added. The repository checkpoint currently matches the pinned SHA-256 `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f` (155,624,177 bytes). The deployed UI did not expose its image or checkpoint hash, so this does not prove that the live deployment used that exact checkpoint.

Correction to the earlier note: Java/Maven were unavailable on the host `PATH`, but Docker Desktop was available with elevation, and the local Maven image contained Temurin Java 21. The full monolith suite was run with `docker run --rm ... maven:3.9.9-eclipse-temurin-21 mvn -B test`; it completed successfully in about 9 minutes. Test results: 614 total, 610 passed, 4 skipped, 0 failures/errors. The skipped cases are `FoodbProductGraphServiceTest` (1) and application tests (3). This verifies the automated suite on the current local source; it is not a live production integration test.

### M-01 — deployed Cook Now proposals

Using the signed-in test account, an actual Banana Bread cooking session was opened and its Butter substitution UI was queried. The visible candidates were **Vegetable oil** and **Applesauce (unsweetened)**. Both were marked source-unverified; the evidence panel said there were no trusted FooDB IDs for the exact pair and no compound comparison was made. A Peri-Peri Chicken Lemon query returned Lime juice, White wine vinegar, and Apple cider vinegar with the same unresolved status. This verifies the fail-closed/unresolved UI behavior on real recipe context; it does **not** satisfy the positive M-01 case with both exact reviewed IDs and visible evidence on the same AI proposal. M-01 remains open.

### M-02 — 12 supplied photos on deployed `/scan`

All 12 supplied images were uploaded separately through the deployed Kitchen Scanner. The table records visible labels/box counts, not a frozen accuracy score.

| Photo | Visible scan result |
|---|---|
| Milk bottle/glass | **0 ingredients found**; milk missed. |
| Soy milk with beans | `tofu` (0.43); soy/soy milk not identified. |
| Apple cider vinegar with apples | `apple` in **8 boxes**; vinegar not identified. |
| Ghee/butter photo | `lemon` (0.49), false label. |
| Lemon photo | `lemon` in **3 boxes** (0.93, 0.90, 0.85). |
| Salt photo | `rice` (0.93), false label. |
| Spice jars | No detection label was displayed. |
| Carrot/onion/eggplant | Eggplant, onion, and carrot; carrot appeared in **2 boxes** (4 boxes total). |
| Mixed vegetables | Bell pepper **2**, tomato **3**, carrot **2** boxes; broccoli was not shown. |
| Garlic | `garlic` in **5 boxes**. |
| Butter | `tofu` (0.84), false label. |
| Red chilies | `chili` in **60 boxes**; the UI reported “60 ingredients.” |

The UI’s model-stage measurements on scans that displayed a timing ranged from **233.99 ms to 581.59 ms**. These are inference/service-stage timings, not image-selection-to-visible-result latency. Three additional Lemon uploads completed after a warm-up, but a controlled per-run E2E timer and pinned deployment identity were not captured. The signed **under 3 seconds** end-to-end criterion therefore remains unverified.

The Lemon result’s **Explore graph** link opened `/explore/graph?q=lemon`, but the graph picker stayed empty; Lemon had to be searched and selected manually. After manual selection, the FooDB comparison showed Lemon `foodb:1.0:food-id:54`, Lime `foodb:1.0:food-id:53`, and **192 shared listed compounds**. The separate legacy ingredient-relationship view returned Lemon, Lime, and Rice Vinegar. This is a useful manual join smoke test, not proof that the scanner automatically confirmed an identity or that the AI proposed Lime as a safe replacement. The FooDB page explicitly says compound overlap does not prove suitability or safety. No allergen profile was active, so only the “add a profile” abstention state was observed.

### Current gate status

- **M-01: open.** An actual recipe proposal was exercised, but its Butter/Lemon candidates remain unresolved; no positive exact-ID proposal was captured.
- **M-02: open.** The deployed screen demonstrates both detections and visible failure modes. The cohort is still exploratory, detections contain repeated boxes, the deployed build/checkpoint are not pinned, the scanner-to-graph identity selection is manual, no personalized allergen outcome was run, and the complete repeated under-3-second path was not measured.
- **Frontend stale-result review item:** code and regressions pass the full FE suite and typecheck.
- No model was retrained. No deployment database or recipe was changed by this verification. The test account still has the Banana Bread cook session open from the Cook Now check.
