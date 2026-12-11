# M-01/M-02 local runtime refresh — 2026-12-12

This receipt records local source/runtime checks after the earlier M-01 source audit plus the diagnostic UI smoke below. It contains no secret values and does not represent a real M-01 provider proposal or an admitted M-02 cohort evaluation.

## M-01 AI service

- Fetched AI service `origin/main`; tip was `2ade0bf848a6a984d096bcca96d0fa203698779b`, matching the required backlog pin.
- Refreshed and matched all three default tips at the same snapshot: FE `main@65451f856b017b8769b9f395b0053af05e9b9cc5`, monolith `master@cac3cde4a45834d9d28dd76d84aca199ae53a741`, and AI service `main@2ade0bf848a6a984d096bcca96d0fa203698779b`. The monolith tip includes the required `e82e635` identity/evidence revision; later changed paths are backlog/evidence artifacts with no application source changes. The FE tip adds runbook/demo documentation; scan/app component code matches the recorded M-01 implementation.
- Preserved the previous local `main@662036e` in ref `codex-saved-main-662036e-before-2ade0bf`; local `main` now checks out `2ade0bf`.
- Ran `.venv\Scripts\python.exe -m pytest tests/test_substitution_free_route.py -q`: **39 passed**, 2 dependency warnings, 24.77 seconds. This is the targeted substitution-route suite, not the full AI test suite.
- Built image `chefkix-ai-service:2ade0bf-m01`, image ID `sha256:2d988832f5bfe7e7a6432d0842e9b94b7be12751cad1a6e7ec42ce9228bec87e`.
- Recreated only the local Compose `ai-service` container from that image. Existing dependencies, monolith, and volumes were left running/unchanged. The running container image ID equals the built image ID.
- `GET /health/live` returned `alive`; `GET /health` returned `healthy`, `ai_mode=multi_provider`, `gemini_model=gemini-2.0-flash-exp`, `available_providers=1`.
- No proposal-generation endpoint was called. Health/configuration does not prove a real model response. M-01 remains open until an unforced real Cook Now proposal visibly resolves to exact mapped pair evidence; any paid/external request still needs explicit budget approval.

## M-02 detector runtime

- Existing local container `chefkix-ai-m02` was running and Docker reported it healthy; its tag remains `chefkix-ai-service:afaa902-warmup-test`.
- Read the checkpoint inside that container without running inference: `/app/models/yolov8_food_ingredients.pt`, **155,624,177 bytes**, SHA-256 `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`. This matches the byte-verified checkpoint and LEAD/model-card pin in the cohort receipt.
- At the time of this runtime-pin check, no image had yet been submitted and no UI latency had been measured. The prospective intake remains empty: 0/50 positive and 0/50 verified-negative observations per class, 0/60 OOS-only images. Admission and blind-label freeze checks therefore still prohibit the prospective inference lane.
- The December 8 frozen-12 baseline, historical Lemon timing, and all single-photo smoke runs remain diagnostic only. M-02 is open until the admitted fresh cohort is frozen, evaluated at the unchanged 0.20 threshold, and the required detector/UI and end-to-end latency evidence is recorded.

## Focused scan-to-graph UI regression refresh

- On FE `main@65451f856b017b8769b9f395b0053af05e9b9cc5`, ran `node_modules\\.bin\\jest.cmd --runInBand src/components/scan/__tests__/PhotoIngredientGraphSubstitution.test.tsx src/components/scan/__tests__/PhotoGraphPairEvidence.test.tsx src/components/scan/__tests__/PhotoIntelligencePanel.test.tsx`: **3 suites passed, 34 tests passed** (10.634 seconds).
- Coverage includes confirmed-ingredient-only graph requests, exact FooDB IDs and pair evidence, allergy constraints, fail-closed graph outcomes, and abort/clear behavior when ingredients, source selection, or allergies change. This confirms those FE regressions only; it is not a live provider proposal, detector cohort evaluation, or UI latency measurement.
- Jest emitted a non-failing haste module naming collision warning between the FE root `package.json` and `.next/standalone/package.json`.
- A targeted Java graph-evidence Maven test run was attempted but **not run**: this Windows environment has no valid `JAVA_HOME`/Java executable. No Java result is claimed by this refresh.

## Authenticated local photo-to-graph diagnostic smoke (2026-12-12)

- Signed into the local FE at `http://localhost:3000/scan` with the seeded test account and uploaded the user-supplied Getty lemon photo `Health-GettyImages-1826614930-72c08b81b4474af9a9f86438e5f78485.jpg` (118,567 bytes; SHA-256 `CB50505D3E63380A67C0F01AB3A88BC64543F920ABAB19350D536C44D32827B7`). This downloaded image is diagnostic only and is not eligible for the fresh-capture cohort.
- The UI showed the unchanged score threshold **0.20** and detector output `PyTorch UNKNOWN`, total **927.37 ms** (inference 728.49 ms, preprocessing 52.24 ms, postprocessing 29.25 ms). It returned three lemon boxes with scores **0.93, 0.90, and 0.85**. These are three boxes from one photo, not three independent correct images; no calibrated accuracy claim follows.
- Confirmed the three lemon boxes in the scan UI. The confirmed ingredient list remained one unique item (`lemon`; 1 of 30), so repeated boxes did not create duplicate ingredient entries. The confirmed item then produced two graph options; the separate recipe area showed its labeled exact-name catalog fallback and was not treated as a substitution result.
- The graph card displayed `Lemon · foodb:1.0:food-id:54 → Lime · foodb:1.0:food-id:53`, graph ratio 1, with exact FooDB mapping. Expanding same-pair evidence showed **192 shared compound relations** in the pinned export; the source records list 193 and 194 eligible relations. The UI explicitly cautions that overlap does not establish quantity, cooking suitability, or allergen safety.
- A second graph option, Rice vinegar, had no exact mapped FooDB record; the UI stated exact IDs were not resolved for both foods and no compound comparison was made. This is the expected fail-closed behavior for that unresolved endpoint.
- This was a real local scan-to-graph diagnostic path, but its image-submit-to-visible-suggestion elapsed time was **not instrumented**. The 927.37 ms detector display is not the end-to-end timing measure. No allergy profile was set or verified during this run, so allergen disposition remains unverified. The UI’s general allergy-data caveat is not an allergen clearance.
- No proposal-generation endpoint was called for M-01. M-01 remains open pending the unforced current-default Cook Now proposal proof. M-02 remains open pending the fresh, label-frozen cohort and validated under-3-second image-submit-to-visible-suggestion measurements with failures/abstentions/timeouts retained.

## Repeat local UI timing and graph verification (2026-12-12)

- Repeated the same authenticated local scan with the same user-supplied Getty lemon image and unchanged **0.20** detector threshold. This remains a single-photo diagnostic, not a fresh-cohort observation.
- Instrumented from pressing Enter to submit the selected file in the native picker through the first accessibility-tree state containing the visible model-score suggestion: **1,364 ms**. A follow-up screenshot confirmed the suggestion was rendered. This is one local sample; it excludes time spent opening the picker and selecting the file, and does not establish cohort mean/p95 or timing for graph-option retrieval.
- The repeated output was again **3 lemon boxes** at **0.93, 0.90, 0.85**. The source photo contains several lemons, so these are multiple boxes from one image, not independent image-level observations; this run does not determine whether any boxes overlap the same fruit. Detector timing showed **397.04 ms** total, **368.45 ms** inference, **5.12 ms** preprocessing, and **2.28 ms** postprocessing. Threshold remained **0.20**.
- Confirming one box yielded one unique confirmed ingredient (`lemon`). The photo-to-graph path returned the exact mapped pair Lemon `foodb:1.0:food-id:54` → Lime `foodb:1.0:food-id:53`, graph ratio 1, and **192 shared compound relations** (source records list 193 and 194 eligible relations). Presence overlap is not proof of quantity or cooking suitability.
- Local FE request logs for the repeated flow showed detector **200**, photo-to-graph substitutions **200** (both calls), but `/api/photo-intelligence/ingredient-recipes` **503** (both calls). The UI displayed two recipes via its labeled exact-name overlap catalog fallback; those cards do not count as successful responses from the failing photo-intelligence endpoint. The graph substitution branch still completed independently.
- Rice vinegar remained an unresolved graph option with no exact FooDB mapping; the UI correctly withheld compound comparison. The graph UI continued to state allergy data may be incomplete and is not a safety guarantee. No allergy profile or candidate-specific allergen disposition was verified.
- The measured 1,364 ms is below the 3 s target for this one diagnostic event only. It does not close M-02: the required fresh cohort is still empty (0/50 positive and 0/50 verified-negative per class; 0/60 OOS-only), and this single photo cannot establish box-level duplicate behavior. M-01 is unchanged and remains open because no unforced Cook Now provider proposal was generated.
