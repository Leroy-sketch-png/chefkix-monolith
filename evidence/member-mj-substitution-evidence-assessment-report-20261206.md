# M-J substitution evidence assessment report — 2026-12-06

## Plain-language summary

When ChefKix suggests replacing an ingredient, the result now says what was checked for that exact pair. If a pinned compound source supports only that both foods have listed compounds, the result says **compound presence only** and names the source pin. If the source is absent or invalid, it says **evidence unavailable**. In both cases the recommendation stays **unverified**, and fit for the recipe or cooking step stays **not evaluated**.

This prevents the app from presenting a chemistry overlap as proof that two ingredients taste alike, work the same in a recipe, or are safe for a person.

## What changed

### AI service

- Added a typed response model with exact original/candidate ingredient names, evidence status, recommendation status, recipe-fit status, context-presence flag, and optional source authority/SHA-256.
- Added a builder that reports compound-presence evidence only when source provenance is available and well-formed. Missing or malformed provenance fails closed to unavailable.
- Attached the assessment to each generated substitution candidate. Recipe context is recorded only as present/absent; it is not echoed as a finding.

### Frontend

- Added the TypeScript response shape and an explanation block for the evidence assessment.
- The UI checks that the assessment's original and candidate names match the pair currently shown before rendering it.
- Added coverage for a matching pair and for hiding an assessment attached to a different pair.

### Data and model training

- No dataset was edited or retrained.
- No new scientific claim, flavor similarity, recipe compatibility, conversion ratio, or allergen-safety result is inferred by this change.
- Existing compound-index provenance is reused; this work reports its scope conservatively.

## Verification results

- AI service focused tests: **31 passed**.
- AI service full suite: **736 passed, 19 skipped**, with 2 warnings; reported total coverage was 76%.
- Frontend full Jest suite: **302 passed suites, 1 skipped suite; 1,444 passed tests, 1 skipped test**.
- Frontend TypeScript `--noEmit`: **passed**.
- `git diff --check` in both changed code repositories: **passed**. The frontend emitted a line-ending normalization warning, not a whitespace error.
- Chrome Guest loaded local `http://127.0.0.1:3001/` (redirected to `/welcome`) and `/explore/graph`; both rendered. The graph page correctly required sign-in before data exploration.

## What is still unverified

The local AI service liveness endpoint (`127.0.0.1:8000/health/live`) returned **200 / alive**. The monolith's `/api/v1/health` endpoint at `127.0.0.1:8080` responded **401 / unauthenticated** in Guest mode. I corrected the FE launch config: setting `NEXT_PUBLIC_BASE_URL=/` sent auth requests into the same-origin AI-only proxy and returned 404; the FE now runs at `http://localhost:3000` with its app API pointed at the monolith (`http://localhost:8080`). A single password sign-in attempt failed, and `testuser` still checks as available in the local profile store. One separate direct local AI endpoint request did return live candidates and attached assessments; it does not verify the authenticated FE-to-monolith-to-AI flow. Its manual camelCase context fields were ignored by the Pydantic request model, while the frontend sends snake_case and the model-only parse recognizes those fields. The earlier Keycloak redirect rejection was from the non-default port 3001; Google SSO was not retried on port 3000. Authenticated browser integration remains **unverified**. Automated API/model and frontend component tests also pass, but they are not a substitute for that integration check.

## Data-boundary disclosure

One broad configuration search unintentionally matched and displayed a line from the monolith's tracked USDA JSON file. That content was not used, summarized, or transformed into findings or artifacts; the dataset was not changed. Further broad searches were stopped. This accidental access is recorded here for transparency.

## Demo-account seeder check

No backend account seeder was found in the identity/application source, SQL, or bootstrap/migration code. The frontend's demo config lists `testuser` and demo credentials, but that file only supports demo UI flows; `DevQuickLogin` sends a real API sign-in request and then validates the user profile. A read-only local username check returned `available: true`, which means the monolith profile store currently has no `testuser` profile. It does not check whether that username exists in Keycloak's separate user store.

## Direct endpoint result and forecast

One direct product endpoint call (`POST /api/v1/suggest_substitutions`) returned HTTP 200 with `Olive oil`, `Coconut oil`, and `Margarine`. Each candidate carried an `evidenceAssessment` whose original ingredient was `Butter` and whose candidate matched the returned name. The compound service supplied no source pin in this run, so all assessments correctly said `evidenceStatus=unavailable`, `recommendationStatus=unverified`, and `recipeFit=not_evaluated`. The compound explanation itself was degraded and had no source authority or SHA-256. These are LLM suggestions, not verified recipe substitutes.

This one manual request used camelCase `recipeContext` and `dietaryTags`, while the request model accepts snake_case `recipe_context` and `dietary_tags`. The endpoint therefore reported `contextProvided=false`; this was a request-shape mismatch in the manual probe, not the frontend payload, which sends snake_case. A model-only parse confirmed the frontend shape. `currentStep` is accepted as an alias, but this Gemini route only sanitizes/uses it on the free-only route, so it did not add context here. I did not make a second LLM call. The request also omitted `session_id`, so no candidate receipt was issued.

An offline simulation of the assessment builder with a synthetic valid source pin produced `compound_presence_only`; with no source it produced `unavailable`. Both kept the recommendation unverified and recipe fit unevaluated. The synthetic pin is only a contract fixture, not scientific evidence. Given the live service's current missing provenance, the forecast for another suggestion call is **evidence unavailable** unless a valid compound index with pinned source metadata is loaded.

## Suggested next steps for the member

1. Provision or locate a non-production account in the local monolith profile store (`testuser` currently checks as available).
2. Use the frontend's snake_case request fields and include a session ID if a candidate receipt is required.
3. If using Google SSO, confirm the Keycloak client allows the callback generated from `http://localhost:3000`.
4. Sign in and capture the same request in the browser; this authenticated FE-to-backend path remains unverified.
5. If future work should rank replacements by flavor or recipe function, define a separate labeled evaluation set and evaluation method before model training.

## Disposition

Implementation and automated verification are complete for the scoped evidence-assessment contract. Authenticated local end-to-end integration remains the next verification item. Nothing was deployed.
