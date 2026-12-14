# M-02 — bounded integrated-pipeline baseline run plan

Prepared 2026-12-14 (Asia/Saigon). This is a run plan and blank capture sheet, not a new inference, timing result, or M-02 acceptance claim.

## Scope

Use the already-frozen 14-image diagnostic set for an integrated local pipeline baseline. It contains 9 raw-form positives (three each for Lemon, Chicken, and Rice) and 5 controls, with varied contexts and source attribution. Its image and label freeze predates the detector run. The source pages and licenses are recorded in [`source-attribution-frozen.csv`](m02-baseline-20261214/source-attribution-frozen.csv); retain those attributions when reusing the images.

- Case order/design: [`case-design.csv`](m02-baseline-20261214/case-design.csv)
- Per-image hashes and all-30-class labels: [`frozen-manifest.csv`](m02-baseline-20261214/frozen-manifest.csv), SHA-256 `03e03577b32d6006f69bc7ae3e9f78020ba1df2052f37b5c88572eb0451d9e6a`
- Checkpoint: `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`
- Detector threshold: `0.20`; single-ingredient UI minimum score `0.55`, minimum lead `0.12`. Do not tune these values on this set.

This is a bounded integration and latency diagnostic, not a fresh-photo cohort, an independent detector evaluation, a 30-class result, or a population claim. Reusing the previously inferred images is allowed only for this scoped path/latency check; do not present the run as new model-quality evidence.

## Freeze before starting the run

Complete these runtime fields in the run receipt before the first scored attempt:

1. FE, monolith, and AI-service Git revisions; built image IDs/digests; running container IDs; model hash from the running image.
2. Device/host model, OS, browser and version, network, server CPU/accelerator, and browser viewport class.
3. Authenticated test-profile state. Use a test account with an explicitly saved empty allergen list for the main latency cohort. Do not record account identifiers or secret values.
4. Confirm the exact FE path and fallback configuration. A repository revision does not substitute for a runtime image digest.
5. Use the fixed case order in `case-design.csv`, repeated three times, with one separately recorded Lemon warm-up before the scored passes. Keep the warm-up visible in the report but outside the 42 scored rows.

The FE scanner revision `212b6283076f43e6bef675a3c22645ba0eba2a67` is currently local and one commit ahead of the local `origin/main` tracking ref. This plan therefore targets a pinned local build; it is not a remote-default verification.

## Per-attempt path and timing

For each of the 42 scored attempts, use the existing scanner in single-ingredient mode and follow the real UI path:

1. Start at photo submission through the scanner file input. Do not use manual ingredient entry to rescue a miss.
2. Record the first visible detection or explicit abstention.
3. If a candidate is shown, record whether the operator confirms or rejects it. A rejected or wrong label stays a failed/no-suggestion attempt; do not substitute the known target label into the UI.
4. For a confirmed candidate, open the graph action and record identity resolution, response status, allergen disposition, and the first visible terminal result.
5. If pair evidence is offered, record the time it becomes visible separately. It is not the timestamp for the first visible substitute.
6. Reset the scan and result state before the next case. Preserve timeouts, wrong labels, graph-missing results, withheld candidates, and errors.

Capture timestamps for submit, detection/abstention visible, confirmation/rejection action, graph request, first visible terminal result, and pair evidence. Report:

- `processing-only`: submit to visible terminal result with the same immediate, standardized UI actions used on every attempt; do not include operator deliberation.
- `user-inclusive`: submit to visible terminal result with actual operator decision time included. If not captured, mark `NOT_CAPTURED`; do not estimate it from the processing-only run.
- Strict target: **less than 3,000 ms**. Exactly 3,000 ms fails. The positive-path denominator is the prespecified Lemon cases/repeats; only a correctly identified Lemon with a visible Lime result counts as the intended positive. Rice vinegar is unresolved in the pair map and does not count as a verified positive. Any miss, wrong candidate, error, timeout, or withholding remains in the planned-attempt count and is not converted into a pass.

The template has three full passes over all 14 cases (42 rows). This yields three distinct Lemon images and nine positive-path attempts if the scanner and graph path accept them; repeated attempts on one image are not independent photos. Report both the attempt count and the three distinct positive image count.

## Model roles and known graph boundary

- Ingredient scanner: FE `detectIngredients` calls the ingredient-detection proxy, which forwards the image to the YOLOv8 `/scan` route. For photo-derived input, only names in the confirmed scan list continue; raw/unconfirmed detections do not. Manual entries can also be queried, but remain visibly separate and do not count as photo-confirmed outcomes.
- Substitution: after confirmation, Java resolves identity and queries its ingredient graph. The backend uses the saved authenticated allergen profile and fails closed when that profile is unavailable.
- Pair evidence: the UI can fetch exact FooDB pair evidence separately from the graph suggestion. Record that result and provenance when offered; do not treat shared compounds as proof of suitability or safety.
- CLIP: the FE client `retrieveRecipesFromDishPhoto` targets `/api/photo-intelligence/dish-retrieval`, but source search found no UI call site. The separate dish panel on `/scan` calls `analyzeDishPhoto` through the food-image-analysis endpoint; it has its own upload and does not share its image state with the ingredient scanner. Therefore the current photo → confirmed ingredient → graph-substitution path exercises YOLO and the graph, not CLIP. Record CLIP as an unexercised integration gap; do not claim a separate CLIP adapter or the dish-analysis panel proves YOLO/CLIP fusion. If the signed M-02 interpretation requires CLIP to contribute to the same path, keep that requirement open until a real integration is authorized and observed.
- The prior direct graph receipt found Lemon candidates (Lime and Rice vinegar), while Chicken and Rice returned `source_not_in_graph`. It was unauthenticated and did not evaluate a saved profile. Treat those statuses as historical observations only; record the actual authenticated result in the new run. Do not count a missing graph source as a substitute.

## Separate allergen disposition check

Outside the 42-row latency cohort, run one explicitly labeled Lemon case with a synthetic Milk restriction on the authenticated test account. Record whether the result is withheld/abstained and confirm that no candidate is visible when evidence is incomplete. Restore the test profile to its original state and verify the restoration. This single check is a bounded fail-closed observation, not an allergen-safety guarantee; do not include it in the positive latency denominator.

## Reporting boundary

The run can establish bounded local pipeline behavior and latency for these frozen inputs only. It cannot close M-02 by itself if the positive path, allergen disposition, same-pair evidence where offered, model roles, or strict latency result are missing. Report counts for suggestion, no-suggestion, withheld, error, timeout, and under-target positive attempts. Do not claim the optional comprehensive detector benchmark or broad model accuracy.

The capture sheet is [`m02-integrated-pipeline-run-template-20261214.csv`](m02-integrated-pipeline-run-template-20261214.csv). It contains 42 latency attempts, one separately reported warm-up, and one separate allergen-disposition row; only the 42 latency attempts count in the latency cohort. Case IDs, hashes, labels, and source/license references are prefilled; runtime outputs and timestamps are intentionally blank.

## Runtime preflight snapshot (2026-12-14)

This is a read-only inventory, not an integrated run.

- FE source: `212b6283076f43e6bef675a3c22645ba0eba2a67`, committed 2026-12-14 04:41 +07; the FE working copy has no running FE container in the current Docker inventory.
- Monolith source: `4522d18d149ac97296035bda2d4768073ecc2603`, committed 2026-12-14 07:47 +07. The running `chefkix-monolith` container uses image digest `sha256:b049fe6a505b7806f6da25d480105bdcbebc72f191b61b947eec362a92b2ba42`, created 2026-12-13 10:10 UTC, before this source revision.
- AI-service source: `d8209ed04e019bb690d02f1e0e0de0950bfd8996`, committed 2026-12-13 16:45 +07. The running `chefkix-ai` container uses `chefkix-ai-service:m02-local-02fad9f`, digest `sha256:3a42f5dd74ea45155ed64d268e7b90a0927d1f03f78c7e2a7d12149e474ebfba`, created 2026-12-13 09:35 UTC, before that source revision. The model hash is pinned separately above; matching weights do not make the service code revision current.
- Therefore the 14-image run is **not ready against current source**. Build and pin the FE, monolith, and AI-service runtime first, then record each digest and the model hash from the running image. This inventory did not restart or mutate the running containers.
- CLIP remains a separate integration gate: no UI call site was found for `retrieveRecipesFromDishPhoto`; the FE adapter sends multipart image data and expects normalized recipe matches. FE .env.local contains `CROSS_MODAL_RETRIEVAL_BACKEND_URL`, but its configured value did not parse as an absolute HTTP(S) URL (whitespace present, no scheme/colon). The local AI service only exposes `/api/v1/cross-modal/search-vector` (JSON 512-D vector) and `/search-text`; neither accepts an image. The checkout has `recipe_faiss_metadata.json` but no `recipe_faiss.index` or projection weights; `text_search_ready` is explicitly hard-coded false. Its image-analysis endpoint uses Gemini, and its production Dockerfile does not copy FAISS/CLIP artifacts. No compatible local upstream was identified; do not point the FE image route at the vector endpoint. The value was not printed; no endpoint request or model call was made.

## Code-matched local images (2026-12-14)

These are build artifacts only; they were not started and no photo was submitted.

- Monolith: `chefkix-monolith:m02-4522d18`, image ID `sha256:799942fe33f188bded8210e53a51a9634d5f9b6ef1ffa07d637857c5e2bd072a`. Built from the Dockerfile at the pinned source revision; the Docker build uses `-DskipTests`.
- AI service: `chefkix-ai-service:m02-d8209ed`, image ID `sha256:4f5c165f9364a9f95b637a5d629d69f7a16c507ef8362eecbdbc5e26cd251028`. Built with the CPU detector runtime. SHA-256 inside the built image is `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`, matching the pinned checkpoint. No inference was run.
- FE: source revision `212b6283076f43e6bef675a3c22645ba0eba2a67` built successfully as `chefkix-fe:m02-212b6283`, image ID `sha256:1f7c2ba3448869eeb4233f8c7e6ce68d1fb7962935fe21143e35357d67e8e297`. The production build used the existing loopback API base from `.env.local`, plus `NEXT_PUBLIC_APP_URL=http://localhost:3000` and `NEXT_PUBLIC_KEYCLOAK_URL=http://localhost:8180` (the current local app and Keycloak ports). The image was not started. The `.env.local` CLIP setting still does not parse as an absolute HTTP(S) URL, so the CLIP proxy is unavailable until corrected.
- The existing monolith and AI containers remain unchanged and continue to use their earlier image digests. A full local UI run still needs an FE runtime with correct public config and a valid CLIP upstream; keep the integrated run unstarted until those are pinned.
