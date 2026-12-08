# M-01 ingredient-pair crosswalk and local integration receipt — 2026-12-08

## Status

**Integrated increment verified; M-01 acceptance remains open.** The source-to-UI path now has a typed, authenticated boundary and exact FooDB IDs flow into the pinned product graph explanation. All 59 substitution edges currently authored in `KnowledgeGraphSeeder` plus the shared Butter seed catalog were inventoried. The bridge resolves only exact reviewed Food names; the other endpoints remain visibly unresolved. This is deliberately not presented as complete FooDB coverage.

The final live same-proposal check through the cooking `CookingSubstitutionButton` is still open. The signed-in local `Cook Now` page had no recipe loaded, so its AI-proposed substitution control could not be exercised. The local scan-to-graph photo path did run and is recorded below; that is useful connection evidence, but does not satisfy the M-01 same-proposal acceptance gate in `BACKLOG_MEMBER.md`.

## What is connected

1. The cooking substitution consumer collects the actual source and candidate names returned for the current proposal and calls the authenticated monolith endpoint `POST /api/v1/knowledge/product/pair-identities`.
2. `FoodbProductGraphController` resolves the pair using `FoodbIngredientIdentityCatalog`. Lookup permits only case/whitespace normalization against the explicit crosswalk; it does not fuzzy-search, infer a related food, or convert FooDB `public_id` to the numeric `Food.id`.
3. The response returns each endpoint's exact numeric FooDB Food ID, official FooDB name, public ID, release, and `Food.json` SHA-256. A partially known pair preserves the known endpoint and leaves the other one unresolved.
4. The FE validates that the response still corresponds to the original and candidate names and to the pinned crosswalk provenance. Only a pair with two valid, distinct numeric Food IDs is sent to the product graph composition routes.
5. `CompoundExplanation` intersects the exact source Compound IDs and displays both food identities, graph/crosswalk provenance, and the presence-only limitation. An unresolved identity or failed request does not render a compound comparison.

Relevant files: `culinary/src/main/java/com/chefkix/culinary/features/knowledge/product/FoodbIngredientIdentityCatalog.java`, `FoodbProductGraphController.java`, `KnowledgeGraphService.java`, and FE `src/components/cooking/CookingSubstitutionButton.tsx`, `src/features/graph-explorer/services/productGraphService.ts`, `src/components/recipe/CompoundExplanation.tsx`.

## Inventory and coverage

Scope is the **59 current directed substitution pairs** in the two seed sources below, after resolving the existing exact KG alias `lemon juice` → KG node `lemon` for inventory counting. It is not every ingredient in the database or the full `kg_ingredients` catalog.

| Measure | Result |
|---|---:|
| Current directed seed pairs | 59 |
| Unique canonical endpoints after the KG alias above | 79 |
| Exact FooDB `Food.json` names represented in the reviewed crosswalk | 25 |
| Endpoints without an exact reviewed FooDB Food name | 54 |
| Pair rows with both endpoint IDs by strict proposal-name crosswalk | 9 |
| Of those, pairs with both endpoints in the pinned export scope | 8 |

An unresolved endpoint means **this crosswalk has no exact reviewed mapping for that string**. It does not prove that FooDB contains no relevant entity under another name. No ID is guessed for synonyms, composites, preparations, or related foods.

Crosswalk source: **FooDB 1.0 JSON 2020-04-07**, `Food.json` SHA-256 `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`.

## Every current seed pair

`—` means no exact crosswalk ID is assigned. IDs below are FooDB numeric `Food.id` values. Compound counts are present only for pairs whose two Food IDs and composition records are in the pinned product graph export; those counts are not substitution scores.

| # | Seed pair | FooDB Food IDs (original → candidate) | Pinned graph result / note |
|---:|---|---|---|
| 1 | butter → olive oil | 667 → 941 | 2 shared listed compounds |
| 2 | butter → coconut oil | 667 → 973 | 17 shared listed compounds |
| 3 | butter → ghee | 667 → — | Candidate unresolved |
| 4 | eggs → flax eggs | 633 → — | Candidate unresolved |
| 5 | eggs → chia eggs | 633 → — | Candidate unresolved |
| 6 | eggs → applesauce | 633 → — | Candidate unresolved |
| 7 | milk → almond milk | — → 969 | Source `milk` unresolved |
| 8 | milk → oat milk | — → — | Both unresolved |
| 9 | milk → coconut milk | — → 970 | Source `milk` unresolved |
| 10 | flour → almond flour | 825 → — | Candidate unresolved |
| 11 | flour → coconut flour | 825 → — | Candidate unresolved |
| 12 | flour → gluten-free flour blend | 825 → — | Candidate unresolved |
| 13 | sugar → honey | 670 → 643 | Both IDs map; Sugar has no eligible composition relation in current Top-255 export scope |
| 14 | sugar → maple syrup | 670 → — | Candidate unresolved |
| 15 | sugar → coconut sugar | 670 → — | Candidate unresolved |
| 16 | sugar → stevia | 670 → — | Candidate unresolved |
| 17 | soy sauce → tamari | 716 → — | Candidate unresolved |
| 18 | soy sauce → coconut aminos | 716 → — | Candidate unresolved |
| 19 | soy sauce → liquid aminos | 716 → — | Candidate unresolved |
| 20 | heavy cream → coconut cream | — → — | Both unresolved |
| 21 | heavy cream → cashew cream | — → — | Both unresolved |
| 22 | heavy cream → Greek yogurt | — → — | Both unresolved |
| 23 | breadcrumbs → panko | — → — | Both unresolved |
| 24 | breadcrumbs → crushed crackers | — → — | Both unresolved |
| 25 | breadcrumbs → almond meal | — → — | Both unresolved |
| 26 | buttermilk → milk + lemon juice | 714 → — | Composite candidate unresolved |
| 27 | buttermilk → milk + vinegar | 714 → — | Composite candidate unresolved |
| 28 | buttermilk → plain yogurt | 714 → — | Candidate unresolved |
| 29 | tomato paste → tomato sauce (reduced) | — → — | Both unresolved |
| 30 | tomato paste → ketchup | — → 781 | Source `tomato paste` unresolved |
| 31 | tomato paste → sun-dried tomatoes | — → — | Both unresolved |
| 32 | garlic → garlic powder | 8 → — | Candidate unresolved |
| 33 | garlic → garlic paste | 8 → — | Candidate unresolved |
| 34 | olive oil → avocado oil | 941 → 977 | 0 shared listed compounds; both compositions were checked |
| 35 | olive oil → vegetable oil | 941 → — | Candidate unresolved |
| 36 | onion → shallots | — → — | Both unresolved |
| 37 | onion → leeks | — → — | Both unresolved |
| 38 | chicken → tofu | 334 → 718 | 170 shared listed compounds |
| 39 | chicken → turkey | 334 → 505 | 173 shared listed compounds |
| 40 | rice → cauliflower rice | 125 → — | Candidate unresolved |
| 41 | rice → quinoa | 125 → 450 | 176 shared listed compounds |
| 42 | salt → soy sauce | 666 → 716 | 71 shared listed compounds |
| 43 | salt → lemon juice | 666 → — | Deliberately unresolved: `lemon juice` is a KG alias of Lemon, not an exact FooDB Food mapping |
| 44 | black pepper → white pepper | — → — | Both unresolved |
| 45 | fish sauce → soy sauce + lime | — → — | Composite pair unresolved |
| 46 | fish sauce → Worcestershire sauce | — → — | Both unresolved |
| 47 | coconut milk → heavy cream | 970 → — | Candidate unresolved |
| 48 | coconut milk → oat cream | 970 → — | Candidate unresolved |
| 49 | lemon → lime | 54 → 53 | 192 shared listed compounds |
| 50 | lemon → white vinegar | 54 → — | Candidate unresolved |
| 51 | ginger → ground ginger | 206 → — | Candidate unresolved |
| 52 | cilantro → parsley | — → 131 | Source `cilantro` unresolved |
| 53 | cilantro → Thai basil | — → — | Both unresolved |
| 54 | parmesan → pecorino romano | — → — | Both unresolved |
| 55 | parmesan → nutritional yeast | — → — | Both unresolved |
| 56 | pasta → rice noodles | 274 → — | Candidate unresolved |
| 57 | pasta → zucchini noodles | 274 → — | Candidate unresolved |
| 58 | tomato → canned tomatoes | — → — | Both unresolved |
| 59 | tomato → roasted red peppers | — → — | Both unresolved |

### Pair rows with composition evidence in the pinned export

| Pair | Food IDs | Shared listed compounds |
|---|---:|---:|
| butter → olive oil | 667 → 941 | 2 |
| butter → coconut oil | 667 → 973 | 17 |
| olive oil → avocado oil | 941 → 977 | 0 |
| chicken → tofu | 334 → 718 | 170 |
| chicken → turkey | 334 → 505 | 173 |
| rice → quinoa | 125 → 450 | 176 |
| salt → soy sauce | 666 → 716 | 71 |
| lemon → lime | 54 → 53 | 192 |

Presence of shared compounds is not evidence of ingredient interchangeability, amounts, recipe fit, flavor, nutrition, allergen compatibility, or safety. Zero shared listed compounds means no intersection in this export, not no chemical similarity.

Product graph pins: manifest SHA-256 `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`; nodes SHA-256 `ca26f6001a50c0ebe668019541fe392e6aee87cecd78c89b2429c3090ddbac94`; edges SHA-256 `d611e9effb7a0b2b7fd2d5bd9e09d78bb8822681d2955bb1f024cec39a8f403f`; source archive SHA-256 `3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c`. Scope is Top-255, export-eligible product-graph edges only.

## Alias consistency fix

During this integration pass, `KnowledgeGraphService` was found to promote exact KG aliases into FooDB product identities. For example, KG's alias `lemon juice` pointed to canonical node `lemon`, which could make the product graph show whole Lemon's FooDB ID 54 for a `salt → lemon juice` edge. That was inconsistent with the stricter pair-resolver endpoint and could compare the wrong food form.

The photo-substitution service now maps product IDs from the original submitted name and stored candidate name through the explicit crosswalk, while KG identity/aliases remain available only for finding KG nodes. This keeps `salt → lemon juice` unresolved at the FooDB boundary. A regression asserts that the related KG alias does not inherit Lemon's Food ID. No seed edge or candidate was deleted.

## Verification

### Automated

- Backend targeted reactor suite after the alias fix: **27 passed, 0 failed, 0 skipped** (`KnowledgeGraphServiceTest` 20, `FoodbIngredientIdentityCatalogTest` 4, `FoodbProductGraphControllerTest` 3), using cached Maven 3.9.9 / Temurin 21 Docker image with network disabled.
- FE integration/unit suites from this work session: **46 passed** across 3 suites; `tsc --noEmit` passed. Suites cover productGraph service, visible compound explanation, and the actual cooking substitution consumer. (FE files were not changed by the final backend alias correction.)
- Both repos' scoped regressions include exact positive mapping, partial/unresolved mapping, and mismatch or provenance validation. No model training or identity guessing was performed.

### Local runtime

- Rebuilt and restarted **only** the `chefkix-monolith` container from the local source image. MongoDB, other services, and their volumes were left in place. `chefkix-monolith` reported `Up` on port 8080; the local `/scan` page returned HTTP 200.
- Anonymous POST to `/api/v1/knowledge/product/pair-identities` returned 401, confirming the endpoint is behind authentication. The signed-in UI used the existing local `Test User` session.
- Uploaded the user-provided lemon image into local `/scan`. The running scanner returned 3 lemon detections, scores 0.93 / 0.90 / 0.85; displayed PyTorch timing was 417.95 ms total, including 345.28 ms inference. After confirming one detection and expanding its graph options, the UI showed Lemon 54 → Lime 53, 192 shared compounds, the FooDB release/hash and product-graph manifest provenance. The `white vinegar` option stayed unmapped and showed that no compound comparison was made.
- This is a verified photo → confirmed KG ingredient → seed graph candidate → strict FooDB crosswalk → pinned compound evidence run. It is a single local observation, not an M-02 benchmark or proof that a substitution is suitable.
- The live `Cook Now` page reported “No cook-now recipe loaded”. Therefore no live AI proposal reached `CookingSubstitutionButton` in this browser run. The exact same-proposal positive path, plus a live mismatch/unavailable path in that consumer, remains an M-01 acceptance item.

## What remains / lead handoff

1. For M-01 closure, run one actual signed-in AI substitution proposal in `CookingSubstitutionButton` where both names have exact crosswalk IDs (Butter → Coconut oil is already suitable), and retain the proposal, numeric IDs `667` / `973`, source provenance, and visible compound result from the same UI action. Also capture one actual unresolved/mismatched suggestion and confirm it does not display a false comparison.
2. The local run currently has no recipe loaded in `Cook Now`, so it needs a recipe source/fixture available in the signed-in environment for that one UI flow. This report does not ask LEAD to choose a case or to review the entire identity catalog.
3. To connect additional seed pairs, an owner must provide or approve pair-specific exact identity evidence for the 54 unmapped endpoints, including whether composite/prepared forms (for example `flax eggs`, `milk + lemon juice`, `white vinegar`, `ghee`) should intentionally remain unmapped. Do not fill these with fuzzy, related-food, or model-generated IDs.

**Suggested status to report:** “M-01 has a reviewable integrated improvement: exact FooDB crosswalk, fail-closed FE explanation, and all 59 current seed pairs inventoried. Backend 27/27, FE 46/46 + TypeScript, and local photo→graph→FooDB evidence passed. M-01 remains open only for live same-AI-proposal proof in the cooking control; 54 of 79 current canonical endpoints intentionally remain without exact FooDB mapping.”

Seed source hashes audited: `KnowledgeGraphSeeder.java` `AA1F4FC99B516D9F8704831B649902677456BBAD5F45C37EFECFE7CF6E84858C`; `KnowledgeIngredientSeedCatalog.java` `635C2E6728680646FF8B8A84CED7BA13ECCAC5487DFA26FF62F36197EDD3FEDF`.
