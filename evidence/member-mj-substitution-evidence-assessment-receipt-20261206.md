# M-J substitution evidence assessment receipt — 2026-12-06

## Scope

Implemented and checked the member outcome: each proposed ingredient substitute carries an evidence assessment tied to the exact original/candidate pair. The assessment distinguishes a pinned-source compound-presence observation from missing evidence, and never upgrades an LLM suggestion into a verified recommendation or recipe-fit judgment.

## Changes

- AI service: added a fail-closed `SubstitutionEvidenceAssessment` response model and builder; attached the assessment to generated substitution candidates using the existing compound reasoning service provenance.
- Frontend: added the response type and a pair-matching explanation that only renders an assessment when its ingredient pair matches the displayed substitution.
- Tests: added model/builder and endpoint assertions plus frontend rendering/mismatched-pair coverage.
- No model training, dataset import, or deployment was performed. Existing user modifications in the AI service `.gitignore`/`Dockerfile` and the frontend test file were preserved.

## Verification receipt

| Check | Command or method | Result |
| --- | --- | --- |
| Focused AI service tests | `.venv\Scripts\python.exe -m pytest -q tests\test_substitution_evidence_assessment.py tests\test_allergen_safety_unit.py` | 31 passed |
| Full AI service suite | `.venv\Scripts\python.exe -m pytest -q` with process-local `safe.directory` for this checkout | 736 passed, 19 skipped; 2 warnings; 76% total coverage |
| Full frontend Jest suite | Jest full suite (run from `chefkix-fe`) | 302 passed suites, 1 skipped suite; 1,444 passed tests, 1 skipped test |
| Frontend TypeScript | `node_modules\.bin\tsc.cmd --noEmit --pretty false --incremental false` | Passed |
| Changed-tree whitespace check | `git diff --check` in AI service and frontend | Passed; frontend emitted only the existing LF-to-CRLF working-copy warning |
| Browser: local home | Chrome Guest opened `http://127.0.0.1:3001/` | Rendered and redirected to `/welcome`; no login or paid LLM request |
| Browser: local Graph Explorer | Chrome Guest opened `http://127.0.0.1:3001/explore/graph` | Rendered correctly; shows the sign-in gate, source/presence caveat, and graph description |
| Browser: corrected local origin | FE restarted at `http://localhost:3000` with `NEXT_PUBLIC_BASE_URL=http://localhost:8080`, `BACKEND_URL=http://localhost:8080`, and `AI_SERVICE_URL=http://localhost:8000` | Sign-in page rendered; local graph route returns HTTP 200. This fixes the earlier same-origin `/api/v1/auth/login` 404 caused by setting the FE API base to `/` |
| Local AI service liveness | `GET http://127.0.0.1:8000/health/live` | HTTP 200, `{"status":"alive"}` |
| Local monolith API reachability | `GET http://127.0.0.1:8080/api/v1/health` without credentials | HTTP 401 `Unauthenticated`; monolith responds, but this does not verify an authenticated recipe/pantry flow |
| Local password sign-in | One browser attempt with the documented demo account on `localhost:3000` | Sign-in failed; local profile lookup says `testuser` is available, so this account is not present in the monolith profile store |
| Earlier OAuth redirect attempt | FE at `127.0.0.1:3001` | Keycloak rejected `http://127.0.0.1:3001/oauth2/callback/google`; that was the non-default-origin attempt. Google SSO was not retried after the FE was moved to `localhost:3000` |
| Direct local substitution endpoint | One `POST http://127.0.0.1:8000/api/v1/suggest_substitutions` for Butter, preference | HTTP 200; returned Olive oil, Coconut oil, and Margarine. Every candidate had an assessment with the exact pair, `recommendationStatus=unverified`, `evidenceStatus=unavailable`, and `recipeFit=not_evaluated`. No source authority/hash or candidate receipt was returned. |
| Payload shape | Model-only parse of frontend snake_case fields and the manual camelCase fields | FE fields (`recipe_context`, `dietary_tags`, `current_step`) parse correctly. This endpoint probe used `recipeContext`/`dietaryTags`, which were ignored; it reported `contextProvided=false`. `currentStep` is an accepted alias, but this Gemini route only sanitizes/uses it on the free-only route, so it did not add context here. No second LLM request was sent. |
| Offline contract simulation | Assessment builder with a synthetic valid pin, then with no source | Synthetic pin yields `compound_presence_only`; no source yields `unavailable`. Both remain unverified and not evaluated. The synthetic pin is only a contract fixture, not scientific evidence. |

## Evidence limits

The browser checks establish that the local Next app, sign-in page, and graph route render in Chrome, and the FE now targets the monolith at `localhost:8080` instead of sending auth requests to its AI proxy. One separate direct AI endpoint call returned live candidates and assessments, but this is not an authenticated FE-to-monolith-to-AI browser flow. Its manual payload used camelCase for fields the model accepts as snake_case, so `contextProvided=false` is specific to that request; the FE's actual payload shape was checked by a local model parse. Google SSO was not retried on the corrected origin. The deployed site and its data were not changed.

## Data-boundary disclosure

While searching for local Keycloak configuration, an overly broad recursive `rg` search unintentionally matched and displayed a line from `vincent/artifacts/USDA/FoodData_Central_foundation_food_json_2026-10-29.json`. No USDA content was used for this implementation or its conclusions; no dataset-derived output was saved, and the file was not modified. Further broad searches were stopped.

## Local demo-account check

- Searched backend identity/application source, SQL, migrations, and bootstrap patterns; no test-account seeder was found. The account-related `ApplicationRunner` classes are profile/credential migrations, not demo-user creation.
- Frontend demo config references `testuser` and contains demo credentials, but that config is not an account seeder. The development quick-login component sends a real sign-in request and validates the returned profile.
- Read-only local `GET /api/v1/auth/check-username?username=testuser` returned HTTP 200 with `available: true`; the monolith profile lookup does not currently contain that username. This endpoint does not inspect Keycloak's user store.

## Result

The response/UI contract and automated suites pass. Pair binding, provenance fail-closed behavior, and explicit `unverified` / `not_evaluated` statuses are represented in tests. Live authenticated integration remains unverified.

## Direct endpoint result and forecast

One local product endpoint call returned HTTP 200 with candidates Olive oil, Coconut oil, and Margarine. All three included an `evidenceAssessment` bound to `Butter` and the exact candidate name. The compound service returned no pinned source in this run, so the endpoint correctly marked evidence unavailable, kept each suggestion unverified, and left recipe fit unevaluated. This does not prove any candidate works in the recipe.

The manual payload used `recipeContext` and `dietaryTags`; the request model accepts `recipe_context` and `dietary_tags`. Its `contextProvided=false` is specific to this manual request. The frontend service sends snake_case, and a model-only parse confirmed those fields are recognized. `currentStep` is accepted as an alias, but this Gemini route only sanitizes/uses it on the free-only route, so it did not add context here. No second LLM request was sent. No `session_id` was sent, so `candidateReceipt` was null.

Offline simulation with a synthetic valid authority/hash yielded `compound_presence_only`; simulation without a source yielded `unavailable`. Both kept `recommendationStatus=unverified` and `recipeFit=not_evaluated`. The synthetic pin is not real source evidence.
