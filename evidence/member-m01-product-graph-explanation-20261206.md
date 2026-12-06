# M-01 first integration increment — 2026-12-06

## Status

**ĐANG LÀM — typed consumer and fixture path implemented; FE tests/typecheck pass. Authenticated local UI verification and a real proposed-pair identity are still open.** This is a local integration fixture, not an AI proposal observed in a live recipe.

## Change made

- The AI substitution response now carries `productGraphIdentity`. Its default is `unresolved` with both source IDs null. A resolved identity requires two distinct positive FooDB Food IDs; unresolved or ambiguous identities cannot carry IDs.
- The cooking explanation card consumes that identity. It requests the two pinned Food compositions only for a resolved pair, checks each returned Food ID and source name against the requested pair, verifies pinned provenance, and intersects relations by identical source Compound IDs. It never searches or joins by suggestion name.
- Unresolved and ambiguous pairs show why no comparison was made. Missing, out-of-scope, mismatched-ID, mismatched-name, invalid-provenance, or failed endpoint responses show unavailable. No empty or failed result is presented as “zero shared compounds.”
- The card displays the exact Food IDs, shared Compound IDs, source manifest, and a warning that listed presence is not quantity, recipe fit, nutrition, flavor, allergen or safety evidence.

## Fixed-ID fixture evidence

The chosen fixture is Butter → Coconut oil with FooDB 1.0 Food IDs `667` and `973`. They were selected in the authenticated deployed Explorer and are present in the preserved FooDB-native package. Rechecking the package files against their saved SHA-256 pins passed for manifest, nodes, and edges. Filtering its export-eligible `has_compound` presence edges by exact Food IDs produced 86 listed links for Butter, 17 for Coconut oil, 17 shared IDs, 69 Butter-only IDs, and 0 Coconut-oil-only IDs. This agrees with the live Explorer receipt. It remains a fixture, not a retained AI proposal or substitution validation.

## Verification

- AI tests: **57 passed** across `tests/test_substitution_evidence_assessment.py`, `tests/test_substitution_free_route.py`, and `tests/test_allergen_safety_unit.py` (2 upstream warnings). The focused contract file contains 8 passing tests, including the unresolved default, valid fixed-ID pair, and rejection of partial, duplicate, or IDs attached to unresolved/ambiguous states.
- Backend boundary check: the router constructs `Substitution` from explicitly selected model fields and does not copy an LLM-supplied `productGraphIdentity`; the response therefore keeps the safe unresolved default unless a trusted application source is added.
- FE regressions passed: **21/21** across `productGraphService.test.ts` and `compound-evidence.test.tsx`. `tsc --noEmit` passed. Jest reports a non-failing haste-map name collision because `.next/standalone/package.json` shares the FE package name.
- Local browser check: `/explore/graph?original=Butter&candidate=Coconut+oil` loads and renders Compare. The FE search request reaches the local monolith but returns **401**, as the product graph endpoints require authentication. The Docker monolith and AI containers are running. Container inspection found no FooDB/product-graph environment setting, command override, or bundle mount; `enabled` defaults to false. Thus login alone cannot produce the positive graph result: the local API must first be configured with the pinned bundle. No credentials were entered on localhost.
- `git diff --check` passed for the FE and AI changes. Locale JSON parsed successfully.
- No authenticated API or deployed UI test was made against this new code. The fixed 667/973 positive result remains fixture-only and is not an observed AI proposal.

## Exact remaining work

1. Configure a local API instance with the exact pinned FooDB bundle, then complete the authenticated browser check; record the exact UI/API result. The current local container has the graph disabled by default.
2. Keep live AI suggestions explicitly unresolved until a trusted source can bind an actual proposal's original and alternative to two exact FooDB Food IDs. A pair-specific reviewed identity is enough to test the positive route; a catalog-wide `kg_ingredients` snapshot is not required to keep M-01 moving.
3. On an authorized real ChefKix proposal, capture the proposal pair, exact IDs, pinned provenance, and visible result. Until then, the positive result is fixture-only and the real path correctly abstains.
