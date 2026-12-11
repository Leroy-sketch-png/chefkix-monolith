# M-01/M-02 local runtime refresh — 2026-12-12

This receipt records local source/runtime checks after the earlier M-01 source audit. It contains no secret values and does not represent a real provider proposal or a new detector evaluation.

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
- No new image was submitted to the detector and no UI latency was measured in this follow-up. The prospective intake remains empty: 0/50 positive and 0/50 verified-negative observations per class, 0/60 OOS-only images. Admission and blind-label freeze checks therefore still prohibit the prospective inference lane.
- The December 8 frozen-12 baseline, the existing Lemon timing, and prior scan receipts remain diagnostic only. M-02 is open until the admitted fresh cohort is frozen, evaluated at the unchanged 0.20 threshold, and the required detector/UI and end-to-end latency evidence is recorded.

## Focused scan-to-graph UI regression refresh

- On FE `main@65451f856b017b8769b9f395b0053af05e9b9cc5`, ran `node_modules\\.bin\\jest.cmd --runInBand src/components/scan/__tests__/PhotoIngredientGraphSubstitution.test.tsx src/components/scan/__tests__/PhotoGraphPairEvidence.test.tsx src/components/scan/__tests__/PhotoIntelligencePanel.test.tsx`: **3 suites passed, 34 tests passed** (10.634 seconds).
- Coverage includes confirmed-ingredient-only graph requests, exact FooDB IDs and pair evidence, allergy constraints, fail-closed graph outcomes, and abort/clear behavior when ingredients, source selection, or allergies change. This confirms those FE regressions only; it is not a live provider proposal, detector cohort evaluation, or UI latency measurement.
- Jest emitted a non-failing haste module naming collision warning between the FE root `package.json` and `.next/standalone/package.json`.
- A targeted Java graph-evidence Maven test run was attempted but **not run**: this Windows environment has no valid `JAVA_HOME`/Java executable. No Java result is claimed by this refresh.
