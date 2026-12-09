# Lead bounded ChefKix identity catalog v1 — 2026-12-09

## Status

Implemented and verified locally. This is a new bounded identity source for the currently authored substitution seed endpoints; it does not recover the historical 92-row Mongo observation, replace the full ChefKix product catalog, or establish that any substitution is suitable or safe.

## What changed

- Added `culinary/src/main/resources/knowledge/chefkix-ingredient-identities-v1.json`, catalog `chefkix-seed-ingredient-identities` version `1.0.0`, SHA-256 `0fd1ec057fc2f60dfc862ee03e0322590c756ebcd13f985a438dbdf467a1ae10c`.
- The catalog assigns explicit `CKI-0001` through `CKI-0079` IDs to the 79 endpoint labels in the 59 authored seed pairs. IDs are separate from canonical/display labels and must not be recycled; `SOURCE`, `CANDIDATE`, and `BOTH` only describe their use in those edges.
- It preserves source-recorded graph aliases as graph-lookup-only terms. `lemon juice` is a separate `CKF-0001` legacy graph-form record; it cannot inherit Lemon's FooDB ID.
- The catalog-backed crosswalk exposes ChefKix IDs separately from FooDB `Food.id`/`public_id`. Only the 25 exact reviewed mappings remain; the other 54 endpoints remain unresolved. Alias, form, composite, ambiguous, or unknown names do not gain FooDB IDs by similarity.

## Provenance and source boundary

- `KnowledgeGraphSeeder.java` SHA-256: `aa1f4fc99b516d9f8704831b649902677456bbad5f45c37efecfe7cf6e84858c`.
- `KnowledgeIngredientSeedCatalog.java` SHA-256: `635c2e6728680646ff8b8a84ced7ba13eccac5487dfa26ff62f36197edd3fedf`.
- Endpoint counts and the existing 25-entry FooDB crosswalk are documented in [the M-01 inventory receipt](member-m01-all-seed-pairs-crosswalk-20261208.md). FooDB source remains `FooDB 1.0 JSON 2020-04-07`, with `Food.json` SHA-256 `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`.
- The catalog is deliberately only the seed-endpoint scope. It does not imply a full ingredient ontology, broaden the existing FooDB mappings, or substitute FooDB's 992 source identities for ChefKix identities.

## Consumer integration and verification

- `FoodbIngredientIdentityCatalog` resolves through stable ChefKix IDs; both its pair endpoint and the photo-substitution service use this same resolver. Pair responses keep ChefKix identity IDs and FooDB source IDs distinct.
- Focused backend reactor command: `mvn -f pom.xml -pl culinary -am -Dtest=ChefKixIngredientIdentityCatalogTest,FoodbIngredientIdentityCatalogTest,FoodbProductGraphControllerTest,KnowledgeGraphServiceTest -Dsurefire.failIfNoSpecifiedTests=false test`.
- Result: **31 tests passed, 0 failures, 0 errors, 0 skipped** (3 catalog, 4 crosswalk, 4 controller, 20 graph-service tests).
- Tests cover stable ID uniqueness, 79/25/54 scope counts, pinned provenance, canonical normalization, graph-only aliases, the separate lemon-juice form, unresolved composites, and API/service propagation.

## Limits and next decision

- This does not migrate Mongo `KnowledgeIngredient` relationship documents or remove Mongo as the runtime store for substitution edges. An empty/unseeded Mongo graph can still prevent graph recommendations; this catalog only replaces the missing identity route for the bounded seed-endpoint scope and its exact FooDB crosswalk.
- No GPD runtime, database, container, deployment, or remote-default branch was changed. The monolith workspace is local and behind remote default; MEMBER cannot consume these edits until they are landed on the shared default branch.
- LEAD decides by **2026-12-24** whether a named product outcome requires broader-than-seed coverage. If yes, extend with a new scoped, sourced registry version and reviewed mappings; do not revive the old 92-row snapshot as an authority or mark broad coverage solved by v1.