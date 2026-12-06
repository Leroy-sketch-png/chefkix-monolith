# M-01 first integration increment — 2026-12-06

## Status

**ĐANG LÀM — typed consumer and fixture path implemented; FE tests/typecheck pass; authenticated local UI/API comparison verified. A trusted identity for a real AI-proposed pair is still open.** The browser result is a fixed-pair graph comparison, not an AI proposal observed in a recipe.

## Change made

- The AI substitution response now carries `productGraphIdentity`. Its default is `unresolved` with both source IDs null. A resolved identity requires two distinct positive FooDB Food IDs; unresolved or ambiguous identities cannot carry IDs.
- The cooking explanation card consumes that identity. It requests the two pinned Food compositions only for a resolved pair, checks each returned Food ID and source name against the requested pair, verifies pinned provenance, and intersects relations by identical source Compound IDs. It never searches or joins by suggestion name.
- Unresolved and ambiguous pairs show why no comparison was made. Missing, out-of-scope, mismatched-ID, mismatched-name, invalid-provenance, or failed endpoint responses show unavailable. No empty or failed result is presented as “zero shared compounds.”
- The card displays the exact Food IDs, shared Compound IDs, source manifest, and a warning that listed presence is not quantity, recipe fit, nutrition, flavor, allergen or safety evidence.

## Fixed-ID fixture evidence

The chosen fixture is Butter → Coconut oil with FooDB 1.0 Food IDs `667` and `973`. They were selected in the authenticated local Explorer and are present in the preserved FooDB-native package. Rechecking the package files against their saved SHA-256 pins passed for manifest, nodes, and edges. The downloaded original FooDB JSON archive was verified against SHA-256 `3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c`; the pinned bundle and archive are mounted read-only in the local monolith. The authenticated local UI/API returned 17 shared listed compounds, 69 Butter-only IDs, and 0 Coconut-oil-only IDs. The UI warns that the source export withheld additional known links, so overlap may be incomplete. This agrees with the pinned package calculation. It remains a fixture, not a retained AI proposal or substitution validation.

## Verification

- AI tests: **57 passed** across `tests/test_substitution_evidence_assessment.py`, `tests/test_substitution_free_route.py`, and `tests/test_allergen_safety_unit.py` (2 upstream warnings). The focused contract file contains 8 passing tests, including the unresolved default, valid fixed-ID pair, and rejection of partial, duplicate, or IDs attached to unresolved/ambiguous states.
- Backend boundary check: the router constructs `Substitution` from explicitly selected model fields and does not copy an LLM-supplied `productGraphIdentity`; the response therefore keeps the safe unresolved default unless a trusted application source is added.
- FE regressions passed: **21/21** across `productGraphService.test.ts` and `compound-evidence.test.tsx`. `tsc --noEmit` passed. Jest reports a non-failing haste-map name collision because `.next/standalone/package.json` shares the FE package name.
- Local browser check: authenticated `/explore/graph?original=Butter&candidate=Coconut+oil` reaches the configured local monolith and returns the exact IDs `667`/`973`, 17 shared listed compounds, 69 Butter-only, and 0 Coconut-oil-only. The UI displays the incomplete-export warning and the limits of presence-only evidence. Container inspection confirms product graph is enabled and the pinned graph bundle plus original archive are bind-mounted read-only. The local-only compose override is untracked and is not part of the commit.
- `git diff --check` passed for the FE and AI changes. Locale JSON parsed successfully.
- The local authenticated UI/API path was verified against the fixed exact-ID fixture. No live AI proposal was bound to those IDs, so the consumer's positive path has not yet been observed on a real proposal and no substitution claim is established.

## Exact remaining work

1. Keep live AI suggestions explicitly unresolved until a trusted source can bind an actual proposal's original and alternative to two exact FooDB Food IDs. A pair-specific reviewed identity is enough to test the positive route; a catalog-wide `kg_ingredients` snapshot is not required to keep M-01 moving.
2. On an authorized real ChefKix proposal, capture the proposal pair, exact IDs, pinned provenance, and visible result. Until then, the positive result is fixture-only and the real path correctly abstains.
