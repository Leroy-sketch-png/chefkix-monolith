# Member M-01 / M-02 / M-03 verification — 2026-12-09

## Executive result

| Work item | Result today | Closure boundary |
| --- | --- | --- |
| **M-01** | **Closed for the current local acceptance case.** The real Banana Bread AI proposal Butter → Coconut Oil is now resolved and displayed in the same recipe substitution UI, with exact FooDB IDs and pinned composition evidence. | No claim that this proves culinary suitability or safety. Changes are local and uncommitted. |
| **M-02** | **The frozen 12-image descriptive baseline, supported Lemon photo → graph/FooDB path, 3/3 under-3-second repeat, and profile-specific fail-closed check are demonstrated locally.** | The quality evaluation is still open: the 12-image convenience cohort has no owner-approved scope/threshold, and it is too small and narrow to establish broad model quality. No model was retrained. |
| **M-03** | **The lead-approved local-only research panel passed a fresh-tab positive and out-of-allowlist UI retest against the pinned local sources.** | This does not approve a product-wide identity crosswalk or hosted deployment. A prior tab continued showing an old generic failure until a fresh tab was opened; the current panel request passed. |

## M-01 — the exact live proposal reaches the UI

The integration gap was in the actual recipe consumer. `RecipeIngredientChecklistItem` and the Cook Now recipe flow use `SubstitutionButton`; exact pair resolution had been wired to a separate cooking component. The local change now resolves the source plus every candidate returned by the actual AI response through the authenticated exact-name identity endpoint before `SubstitutionEvidencePanel` renders them.

On the local Banana Bread recipe, the AI itself proposed Coconut Oil, Vegetable Oil, and Applesauce. The proposal was not rewritten or forced. The visible panel showed:

- Butter FooDB `Food.id=667` → Coconut oil `Food.id=973` for the same Coconut Oil candidate returned by AI;
- 17 shared listed compound IDs in the pinned FooDB composition export;
- Vegetable Oil and Applesauce remained unresolved because no exact trusted identity was available.

FooDB identity source: `FooDB 1.0 JSON 2020-04-07`, SHA-256 `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`. FooDB product-graph manifest: `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`.

If identity lookup fails, the UI now marks identity unavailable and withholds pair evidence; it does not reuse IDs supplied by the language model. Focused regression coverage exercises the resolved and unresolved candidates and resolver failure.

**M-01 result:** the remaining same-proposal Cook Now UI gate is now demonstrated locally. Exact identity and listed composition are not evidence of fit, taste, nutrition, allergen status, or safety.

### M-01 backend exact-pair/composition integration recheck — 2026-12-11

The prior controller identity test mocked the graph service, while the opt-in real-artifact test selected an arbitrary food. A focused integration regression now connects the exact pair-identity controller response to both real composition endpoint calls using the checked-in byte-pinned FooDB bundle; no database, Docker service, model, or graph-reader stub is involved. The positive pair resolves Butter `667` → Coconut oil `973`. The actual unresolved M-01 candidate Vegetable oil retains its ChefKix identity but remains `unresolved` with a null FooDB ID; the test does not submit a composition lookup for that unresolved identity.

The production graph reader verifies the manifest, node and edge output hashes plus the source archive hash before serving the two compositions. The test confirms the exact shared `has_compound` IDs: **17 shared, 69 Butter-only, 0 Coconut-oil-only**. It asserts the product graph manifest `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`; package pins are nodes `ca26f6001a50c0ebe668019541fe392e6aee87cecd78c89b2429c3090ddbac94`, edges `d611e9effb7a0b2b7fd2d5bd9e09d78bb8822681d2955bb1f024cec39a8f403f`, and FooDB archive `3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c`; the exact identity source Food.json pin is `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`.

Reproduce from a clean checkout with the approved local research package present:

```powershell
.\mvnw.cmd -pl culinary '-Dchefkix.productGraph.realArtifactTest=true' '-Dtest=FoodbProductGraphServiceTest#realPinnedArtifactResolvesButterCoconutPairAndServesBothCompositionsWithUnresolvedControl' test
```

Observed: **1 test passed; 0 failures/errors/skips**. This is a standalone MockMvc/controller plus real service-layer artifact test; it does not exercise Spring method-security enforcement, reverse proxy/authentication, or the signed-in FE. It verifies exact pair binding and source composition only—not substitution suitability, culinary benefit, or safety. The test uses no shared state and emits no compound rows.

## M-02 — real photo through the graph result

### Frozen image-class baseline

The 12-image convenience cohort and confidence threshold `0.20` remain frozen. The rerun used `chefkix-ai-service:afaa902-warmup-test`, image ID `sha256:8cd29c7aa734734fda7e0b5e8b1035bc2a2559913dc72adcab42fb95992dbf4e`, and checkpoint `yolov8_food_ingredients.pt`, SHA-256 `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`.

- 12/12 frozen images returned a detector result.
- Image-class presence: **10 TP, 4 FP, 0 FN** across 10 supported-class positives; derived precision **71.4%**, recall **100%** for this convenience cohort.
- Two zero-detection outcomes were OOS-only abstentions; milk and ground spices are outside the detector's supported label/form contract.
- 92 boxes were returned. The configured same-class IoU ≥ 0.50 diagnostic flagged 0 pairs, but there is no box-annotated ground truth; this is not a measured duplicate-box rate.
- Per-image review of the raw receipt shows all four image-class false positives are on OOS-only photos: tofu on soy milk/soybeans, lemon on ghee/butter, rice on salt/seasonings, and tofu on butter. The cow-milk and ground-spice photos returned zero boxes (two OOS-only abstentions). None of the six images with supported expected targets missed an expected class in this convenience cohort.
- The detector returned 92 boxes total; one chili photo alone returned 60 chili boxes, with 8 apple boxes, 3 lemon boxes, 4 boxes on the carrot/eggplant/onion image, 8 on the mixed-vegetable image, and 5 garlic boxes. Recomputing the frozen protocol's same-class IoU ≥ 0.50 diagnostic from all saved normalized boxes finds 0 qualifying pairs. There are no box-annotated labels, so neither these counts nor the overlap diagnostic can establish true object recall or a duplicate-box rate. The 60-box chili case should be reviewed with box-labeled images in a future evaluation.
- **Correction to the prior draft's service-time range:** the only pinned raw cohort receipt, `member-m02-baseline-20261208.json`, records per-image endpoint times from **148 to 434 ms** (12/12 HTTP 200). The earlier 236–441 ms range was a transcription error. Service time is not user-visible end-to-end latency.

The frozen cohort is not representative of production accuracy. Butter and milk are absent from the current 30-class checkpoint. These held-out images must not be used to train or tune the checkpoint. If those classes remain in scope, training and validation images must be collected separately.

### Live local `/scan` path and timed repeats

The user-provided Lemon photo (SHA-256 `CB50505D3E63380A67C0F01AB3A88BC64543F920ABAB19350D536C44D32827B7`) was uploaded in the signed-in local `/scan` page. YOLO returned Lemon detections at 0.93, 0.90, and 0.85; one was explicitly confirmed in the UI. The same scan then displayed:

- graph-listed candidate **Lime**, ratio 1;
- exact FooDB pair **Lemon `54` → Lime `53`**;
- **192 shared listed compounds** matched by exact source compound ID;
- graph manifest `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`;
- Rice vinegar remained without a trusted FooDB ID, and no compound comparison was shown for it.

One complete unmeasured pass was used as warm-up. For the backlog's acceptance endpoint (image submission to visible graph suggestion), three measured browser runs were:

| Attempt | Graph suggestion visible | Same-pair FooDB evidence visible | Both `<3,000 ms` |
| ---: | ---: | ---: | --- |
| 1 | 2,739 ms | 2,768 ms | Met |
| 2 | 2,284 ms | 2,455 ms | Met |
| 3 | 1,468 ms | 1,603 ms | Met |

These are browser-automation wall-clock observations; the measured path includes UI and automation orchestration overhead but excludes human deliberation. The current positive-path latency criterion is **met 3/3** for both visible suggestion and same-pair evidence. An earlier separate, stricter evidence-endpoint batch measured 2,312 ms, 2,278 ms, and 3,131 ms; retain the 3,131 ms outlier as a diagnostic observation, but do not combine it with the later acceptance cohort. The detailed raw JSON is retained locally at `evidence/local-only/m02-ui-e2e-20261209.json`; `.gitignore` intentionally excludes that directory, so the timing table here is the shareable report evidence.

The `/scan` UI passes the user's allergen flags to the photo-substitution request and explicitly warns that graph evidence does not establish allergen status or safety and that allergy data may be incomplete. With the local preview's exact settings routes enabled, a synthetic Peanuts flag saved and remained checked after reload. Running the confirmed Lemon scan with that flag displayed: “2 graph options were withheld because the graph cannot verify its allergen or dietary data for this request.” The flag was then removed, the setting saved, and a reload confirmed it was unchecked again. This verifies profile-specific withholding, not that any candidate is safe or allergen-free. No user profile setting was left changed. No AI model was retrained.

### M-02 remaining work

1. Keep the 3/3 under-3-second positive-path result and the earlier 3,131 ms diagnostic outlier together in future receipts; rerun if the build, runner, or accepted endpoint changes.
2. Before the scheduled evaluation, have LEAD/owner set the supported class scope and image-class acceptance thresholds. The current 12-image result (10 TP / 4 FP / 0 FN) is a descriptive convenience baseline, not a quality pass.
3. The profile-specific fail-closed check is now captured. The earlier save failure came from running a preview without its local settings-route rewrite; it was not evidence that the backend preference endpoint was broken.
4. Preserve the current 12 images as held-out evaluation data. If Butter or milk remain in detector scope, gather separately labeled training/validation photos because those classes are absent from the current checkpoint; do not use the held-out cohort to train or tune.
5. Before calling model quality acceptable, have the evaluation owner set supported-class scope and prospective image-class thresholds; then run the scheduled evaluation and report misses, false positives, out-of-scope abstentions, duplicate-box diagnostics, and all failed/withheld results.

## M-03 — local-only two-source research panel

Under the 2026-12-09 lead decision, the local panel uses the two reviewed category endpoints: FooDB Butter `667` ↔ T395 `726`, and FooDB Coconut oil `973` ↔ T395 `1351`. The panel is restricted to this two-endpoint pair allowlist and does not change the product identity resolver.

The fresh-tab positive panel showed the directed T395 observation `726 → 1351` with **106 TRAIN_PAIRS** records, alongside the separately attributed FooDB `667 → 973` result with **17 shared listed compounds**. It displayed the pinned T395 and FooDB graph manifests, the 6,633-node / 23,185-edge snapshot, and the pinned FooDB identity-source release/hash. These counts are observations in their own sources, not confidence, recommendation, suitability, or safety scores. The Butter → Olive oil case displayed the explicit refusal: it is outside the two-endpoint allowlist, no source request was made, and no graph evidence was shown. The older browser tab retained a previous generic error after reload; opening a fresh tab against the restarted local preview showed the current successful result. The cause of that stale tab state was not established.

Pins and runtime evidence:

- T395 bundle manifest SHA-256: `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1`;
- observed bundle size: 6,633 nodes and 23,185 edges;
- FooDB graph manifest SHA-256: `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`;
- FooDB identity-source SHA-256: `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`.

The negative case Butter → Olive oil was refused because it falls outside the two-endpoint allowlist; the panel made no source request and displayed no graph evidence. The category mappings remain local to this research panel and are not promoted to `EXACT_IDENTITY_APPROVED` in the product resolver. Do not deploy the panel or expose T395 evidence in the hosted product under the current approval.

**M-03 result:** the lead-approved local research increment has its positive and refused UI cases and is complete within that boundary. A product-wide cross-source identity join remains a separate future gate.

## Verification and working-tree state

- Latest FE targeted retest across M-01, scan-to-graph, product graph, M-03, and local preview routes: **9 suites passed, 115 tests passed**.
- FE `tsc --noEmit --pretty false`: **passed**.
- FE `git diff --check`: **passed**. Jest emitted a non-failing Haste warning because `.next/standalone/package.json` duplicates the root package name.
- FE base revision: `3590012c45e3dde7cefdd5c5605583f3e7148dc2`; relevant changes are uncommitted.
- Monolith base revision: `7400735daa88a3fbabee97b791e512ca1d3bc72d`; local Compose overrides and Maven user-home are untracked and remain local.
- No commit, push, production change, or database reseed was performed for this report.

## UI regression follow-up — 2026-12-09

During a follow-up inspection of the local `/scan` and signed-in app shell, these additional frontend issues were found and addressed in the working tree:

1. Local preview did not rewrite the monolith's exact profile-only and blocked-users routes. The profile fetch could fall back to “Profile Not Found” and the social shell generated 404s. Added only those two explicit local routes; the rewrite unit test still rejects broad API catch-alls.
2. Guest users could open the camera or choose an ingredient photo even though the scan API requires sign-in. The camera/upload controls are now disabled until auth hydration succeeds, a sign-in CTA is shown, and handlers reject a guest scan. A logout aborts pending detection and clears the previous photo/results.
3. The idle video element was announced as “Unable to play media” while the camera was not active. It is now marked `aria-hidden` until an active camera preview exists.
4. The scan safety disclaimer used vivid amber text on a pale amber panel. It now uses the normal high-contrast text color while retaining its warning surface.
5. Event tracking re-queued permanent 4xx failures such as local preview's missing `/events` route on every 10-second flush. Such batches are now dropped; transient network/5xx, 408 and 429 failures remain retryable. The local preview keeps telemetry disabled and does not write test browsing events into the local database.

Follow-up verification: the focused frontend regression run passed **6 suites / 49 tests**, covering the rewritten allowlist, scanner auth/logout/accessibility behavior, graph substitution, M-03 panel/evidence, and event retry policy. A broader scan + recipe-substitution run then passed **11 suites / 113 tests**, including both scan-correction locale flows. `tsc --noEmit` and `git diff --check` passed. Jest printed a non-failing Haste warning because `.next/standalone/package.json` duplicates the root package name.

A separate exploratory upload of `butter.jpg` had previously displayed tofu, mango, and tofu as the model detections. This image is outside the frozen 12-image cohort; it is an observed recognition failure for a class absent from the current checkpoint, not a presentation-only defect. It does not change the frozen baseline, and this UI follow-up did not edit the model or its labels.

At the time of the initial UI follow-up, the available browser was on an older preview and could not load the restarted local server; the changes were then only unit/typecheck verified. The authenticated retest below later checked the settings and scan UI in a refreshed local preview. The guest-only sign-in gate and idle-camera accessibility state remain unit-tested but were not manually rechecked in a guest browser session.

These findings do not change M-01/M-02/M-03 evidence, cohort counts, latency results, mapping approvals, or the lead boundary against hosted M-03 deployment.

## User-reported UI screenshot follow-up — 2026-12-09

The member's Settings screenshot confirmed two app-level defects:

1. The fixed mobile bottom navigation used a translucent surface, so allergen chips remained visible through it. It now uses the opaque `bg-bg-card` surface; the existing AppShell and settings-page bottom spacing still provide room to scroll the final controls above the navigation.
2. The route loading bar remained at 90%. `GlobalUIEnhancements` changed both `isNavigating` and `prevPathname` in the same effect; that rerender ran the effect cleanup and canceled its own 150 ms completion timer. The `useRouteNavigationProgress` hook now tracks the last committed pathname in a ref, and regression tests cover normal completion and a second route starting before the first timer ends.

`CompoundExplanation` now lists the identity and displayed pair fields used by its abortable evidence request as effect dependencies. This removed the build-time exhaustive-deps warning and keeps the request tied to its current pair.

The screenshot's “20 Issues” badge and Next.js version banner are development-tool UI. Its exact 20 entries were not opened. In a separate old local tab with an expired session, the issue overlay showed 23 entries, including repeated 401/404 requests; after sign-in, a fresh authenticated scan tab had no issue badge. The preview server also logged repeated `POST /api/v1/events` 404s while several old localhost tabs were open, and the specific requesting tab was not identified. A separate `127.0.0.1:3001` tab showed `sign-in request failed: HTTP 404`; that is a different preview origin. Treat the old issue counts as stale development-session noise unless reproduced in a clean authenticated tab; the source of every item was not established.

Final UI follow-up checks: **13 relevant suites / 140 tests passed**; the final focused rerun passed **4 suites / 37 tests**; `tsc --noEmit`, targeted ESLint, and `git diff --check` passed. The initial full FE run had 306 passing suites, one skipped suite, and one failing assertion because an existing test omitted the newly passed abort signal; that test was corrected and passes in the focused reruns. The full suite was not rerun after the correction. A production `next build` passed, compiled the local research route, and generated all 62 static pages. Build output noted an old Browserslist dataset and that one Edge-runtime page is not statically generated.

The mobile settings view was visually rechecked at 967×1005: the bottom navigation is opaque and allergen controls no longer show through it. The route progress behavior remains regression-tested. No commit or push was made. These UI fixes do not close M-02's broader detector-quality evaluation or authorize a product-wide M-03 source join.

## Authenticated UI and allergen-gate retest — 2026-12-09

A fresh local sign-in with the seeded test account succeeded. The original settings view showed an empty allergen selection. I selected the synthetic **Peanuts** flag; the UI reported “Cooking preferences updated,” and after reload the flag remained selected in both overlapping EU 14 and FDA Top 9 controls. I uploaded the supplied lemon photo, confirmed one Lemon detection, and expanded graph options. The UI withheld both Lemon graph options because the graph could not verify their allergen or dietary data. This verifies the fail-closed presentation path; it does not prove any food is safe.

I then removed the synthetic flag. The save succeeded, and a reload showed Peanuts unchecked again. A new signed-in `/scan` tab had no development issue badge and showed the positive path: three Lemon detections (0.93 / 0.90 / 0.85), the graph candidate Lime with exact FooDB `54 → 53` and 192 shared listed compounds, and Rice vinegar unresolved with no FooDB comparison. The usual disclosure remained visible. No user profile change was left behind.

The same fresh preview logged `POST /api/photo-intelligence/ingredient-recipes` as HTTP 503. The repository's `.env.local` leaves `HGAT_RECIPE_MATCH_BACKEND_URL` empty. The UI visibly fell back to exact ingredient-name catalog matching, showed two recipe cards, and continued to graph options and the Lemon→Lime pair evidence. The graph path is verified for this case; the HGAT-backed recipe-match provider is **not** verified or available in this local configuration.

The original `m02-ui-e2e-20261209.json` records its own profile attempt as `NOT_CAPTURED`; that attempt did fail to save. The later successful profile exercise is recorded separately in the Git-ignored [allergen UI receipt](local-only/m02-allergen-ui-20261209.json). Keep the original receipt intact. A manual browser follow-up showed 23 entries in the old tab's development overlay while its session was expired; a fresh authenticated tab had no issue badge. This does not prove all prior entries were only stale-session noise: repeated event 404s were still logged by the preview while old tabs were open, but their requesting tab was not isolated. The 24,098 ms span from the multi-call manual run includes inter-step operator/orchestration time, so it is excluded from latency acceptance. Retain the three controlled under-3-second measurements and the 3,131 ms diagnostic outlier from the pinned timing receipt.

Final full FE Jest run after the UI fixes: **308 suites passed, 1 skipped; 1,505 tests passed, 1 skipped**. Jest emitted a non-failing Haste module-name collision because `.next/standalone/package.json` duplicates the root package name, plus existing console warnings in unrelated tests. No model retraining, production change, commit, or push was performed.

## Mobile scroll viewport follow-up — 2026-12-09

The user's latest Settings screenshot again showed the allergen controls meeting the bottom-navigation edge. The nav previously sat as a fixed overlay on top of the same scroll viewport as page content. It is now rendered in the app shell's bottom layout slot, after the independently scrolling `main-content`; it no longer covers that viewport. The shell retains its bottom inset for the floating MiniCookingBar. Repeated route-specific nav spacers were normalized to regular end spacing to avoid stacking a second nav-sized blank region. The Messages screen and its loading state now fill the shell's available height instead of sizing themselves from `100vh`, so they continue to fit above the bottom nav.

Verification: the full FE Jest suite after the shell/nav/spacer changes passed **308 suites, 1 skipped; 1,505 tests passed, 1 skipped**. After the final Messages wrapper adjustment, focused nav and Messages tests passed **2 suites / 4 tests**, FE typecheck passed, FE `git diff --check` passed, and `next build` passed. The build generated all 62 static pages; it also reported the existing stale Browserslist dataset and the Edge-runtime route that cannot be statically generated. Jest reports a non-failing Haste collision for the duplicate `.next/standalone/package.json` name. On a fresh visual retest, the read-only Docker status query showed the existing services up and local test-account sign-in plus `/auth/me` succeeded. However, Chrome and host HTTP clients could not reach the FE server on port 3000: the Node process launched by the isolated runtime bound internally, but `curl` to `127.0.0.1:3000` failed. The temporary server was stopped; no profile preference, database, or container was changed. The mobile layout therefore still awaits a live screenshot confirmation. The pictured “20 Issues” badge is not referenced in app source and Next's dev indicators are disabled; its exact entries were not opened, so this work does not claim to resolve those diagnostics.
