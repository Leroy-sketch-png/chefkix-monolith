# M-01 current-default Cook Now verification — 2026-12-12

## Pre-run freeze

The test was frozen before sending a new provider request. It follows the M-01 same-proposal gate in `BACKLOG_MEMBER.md`: use an actual authorized provider response, do not force a candidate, and compare the proposal card's exact FooDB identity/evidence.

| Component | Revision/runtime recorded before request |
| --- | --- |
| Frontend | `main@65451f85` (`origin/main` matched) |
| Monolith | `master@e4a8db4` (`origin/master` matched); contains the required identity/evidence code at `e82e635`. Local container image: `sha256:b0e0027134e8b52271630a515e98ae8df11c4e8ca87c013272b915f5039b1604`; image has no OCI source-revision label. |
| AI service | `main@83047d8` (`origin/main` matched). This includes upstream `a70fb3c` and the explicit current-model configuration. Local image: `sha256:dbcc8433dca68a1b1f347e037725acc1b9ee2862ed409bd7e595813902523b04`. |
| Provider | Gemini API, model `gemini-3.5-flash-lite`; `/health` was healthy with one available provider, `gemini`. Google AI Studio showed the project on Free tier before the run. No paid provider fallback was enabled. |

The UI path is the existing Banana Bread recipe with Butter selected from its ingredient list while the Cook Now session is loaded. No candidate is supplied by the test. The result is a single diagnostic, not a suitability or safety evaluation.

Implementation checks before the live request: the pushed AI source passed `python -m compileall -q src tests`; the Docker image built successfully; `/health` returned healthy with the configured model and one Gemini provider. The targeted pytest suite was not run because `pytest` is not installed in the host Python environment. No test-suite pass is claimed.

## Result

The real local path was **Banana Bread → Cook Now (step 1 loaded) → Find substitute for Butter**. The button was not given a candidate and the response was not modified.

- Provider request ID: `d206769f`; AI endpoint returned HTTP `200`.
- Provider/model: `gemini` / `gemini-3.5-flash-lite`; requested and returned model matched. AI-service processing time was **1,084.83 ms**. From clicking the Butter action to the Coconut oil suggestion becoming visible in the UI was **1,497 ms**.
- The real response proposed **Coconut oil**, **Vegetable oil**, and **Applesauce**.
- The Coconut oil card showed the exact pinned FooDB pair: Butter `foodb:1.0:food-id:667 (FOOD00648)` → Coconut oil `foodb:1.0:food-id:973 (FOOD00941)`, with **17 shared listed compounds** from the pinned Top-255 profile export, hash `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`.
- Vegetable oil and Applesauce stayed unresolved: the UI showed no trusted exact FooDB ID and no compound comparison for either. No ambiguous candidate was returned; that branch is unobserved.
- The drawer's summary status said “Chưa có dữ liệu để so sánh các lựa chọn này” even though the Coconut oil card displayed its exact-pair evidence. This is a UI consistency caveat to review; the per-card identity and source evidence were visible.
- The AI result remained marked unverified, and recipe/step fit was not evaluated. The AI log reported `compound_grounded=0`; the displayed FooDB evidence is the separate exact-pair graph lookup, not evidence that the model used compounds to choose Coconut oil. Compound presence does not establish substitution suitability, nutrition, taste, allergy compatibility, or safety.

## M-01 gate result

**Positive same-proposal gate: PASS for this scoped local run.** A real, unforced provider proposal on the recorded current defaults displayed an exact mapped pair with pinned source evidence; the naturally returned unmatched options stayed un-compared. This does not close broader C5/product-value claims and is not a suitability or safety finding.
