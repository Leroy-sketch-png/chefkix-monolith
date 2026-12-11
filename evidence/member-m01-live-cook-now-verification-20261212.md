# M-01 live Cook Now diagnostic — 2026-12-12

**Status: successful diagnostic run; not M-01 closure under the newest backlog.** The actual UI path resolved one real AI proposal to exact FooDB evidence, but the running AI image came from checkout `662036e`, not the required AI default `main@2ade0bf`. Current repository tips were checked after this run, not before it. This receipt does not establish that the substitute is safe or suitable for the recipe.

## Run details

- **UI flow:** signed-in local Chefkix → Banana Bread recipe → Cook Now → Find substitute for the recipe's Butter ingredient. No candidate was forced into the request.
- **Actual AI proposal:** Coconut oil; the same result also listed Vegetable oil and Applesauce.
- **Visible exact graph evidence on the Coconut oil proposal:** Butter `foodb:1.0:food-id:667` (`FOOD00648`) → Coconut oil `foodb:1.0:food-id:973` (`FOOD00941`); 17 shared compounds joined by exact source compound IDs.
- **Unresolved controls:** Vegetable oil and Applesauce remained without trusted FooDB IDs and without compound comparison. No generic/related-food mapping appeared.
- **Visible provenance:** FooDB 1.0 JSON dated 2020-04-07; identity-crosswalk SHA-256 `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`; Top-255 export-eligible profile SHA-256 `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`.
- **AI-service record:** request `caec2836`, HTTP 200, duration `1703.81 ms`; configured/requested model `gemini-2.5-flash`, provider-reported model `gemini-3.5-flash-lite`, response-ID hash `869ee848d3eb152ab1259b5aadad412c65f00ad199fa5b4407cb5be5e3883db4`.
- The AI service logged the successful request at `2026-12-11 16:55:22` (container timestamp; timezone was not independently verified). This receipt was recorded on 2026-12-12.
- A minimal provider connectivity probe returned HTTP 200. Earlier UI attempts had returned 503 `all_providers_unavailable`; the evidence shows recovery on this run but does not identify the exact cause of those earlier provider errors.

## Revisions and runtime

- **Current default tips, verified after the run:** FE `main@65451f856b017b8769b9f395b0053af05e9b9cc5`; monolith `master@92f9f22` with M-01 identity/evidence code at `e82e635`; AI service `main@2ade0bf848a6a984d096bcca96d0fa203698779b`.
- **FE actually used:** checkout `87f80c5233656444a9d55d59d8f886f0f54c4a8c`. The current backlog identifies this as the same app-component code as FE `main@65451f8`; the later delta is an E2E/demo spec and runbook.
- **Monolith actually used:** source `e99767709191534e8655a6769feafe2821400db2`; image `chefkix-infrastructure-chefkix`, ID `sha256:b0e0027134e8b52271630a515e98ae8df11c4e8ca87c013272b915f5039b1604`, created `2026-12-11T16:22:49.9316203Z`. Compose build context is `../chefkix-monolith`; there is no image revision label. The tracked-file delta from `e997677` to designated identity/evidence revision `e82e635` contains no M-01 graph/identity files, but the request was served by the older checkout and the current tips were not verified before it.
- **AI service actually used:** source checkout `662036e3e900a9155b542d0137b25aae0dbfcb54` (clean; commit `2026-12-10T15:26:25+07:00`); image `chefkix-infrastructure-ai-service`, ID `sha256:35df5e4eb538ab3c10e9c3d5bfa62bb5db4ac81fa5cd6f9d1ae51588c6543bbb`, created `2026-12-11T16:22:49.6890265Z`; Compose context is `../chefkix-ai-service`. It does not match the required AI default `main@2ade0bf`, so this run cannot satisfy the latest M-01 close condition.

## Regression verification

- Frontend focused Jest run: 3 suites passed, 81 tests passed. Suites covered the cooking proposal flowing through the exact FooDB crosswalk to visible evidence, absent/malformed graph provenance, and unavailable evidence behavior.
- Backend focused Maven run in `maven:3.9.9-eclipse-temurin-21`: 25 tests, 0 failures, 0 errors, 2 skipped. Coverage included exact pinned Butter/Coconut evidence, unknown and non-exact identities staying unresolved, invalid IDs, unavailable pinned graph behavior, ambiguous crosswalks, and wrong crosswalk hashes failing closed.
- These were focused suites, not the full frontend or Maven suites.
- The passing suites verify code behavior, but they do not replace the required real-provider run on the currently named default tips.

## Limits

- The UI explicitly labels the AI recommendation unverified and says recipe/step fit was not evaluated, even though recipe context was sent. The 17 shared compounds are presence links only; they do not prove concentration, cooking suitability, nutrition, taste, allergen safety, or substitution quality.
- No suggestion was accepted and the recipe was not modified.
- `1703.81 ms` is the AI-service request duration, not image-to-visible UI end-to-end timing. It is not evidence for M-02's `<3 s` target.
- No database reseed or account mutation was performed. The test did not use uploaded image data.
