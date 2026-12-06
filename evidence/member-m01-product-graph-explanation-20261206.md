# M-01 first integration increment — 2026-12-06

## Status

**ĐANG LÀM — typed consumer and fixture path implemented; FE verification and a real proposed-pair identity are still open.** This is a local integration fixture, not an AI proposal observed in a live recipe.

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
- FE regressions were added for the fixed 667/973 pair, identical source-ID intersection (including same-name/different-ID controls), unresolved and ambiguous no-call behavior, and returned ID/name mismatches.
- FE Jest could not run in this host. `pnpm test` attempted to bootstrap/install the missing FE dependencies, then failed with Windows `EPERM` while creating its project symlink. The FE checkout has no `node_modules` or lockfile; no dependency install was forced. TypeScript typecheck and browser integration of this new code therefore remain unverified.
- `git diff --check` passed for the FE, AI, and report changes. Locale JSON parsed successfully.
- No live API or deployed UI test was made against this new code. The local backend was unavailable in the prior UI check.

## Exact remaining work

1. Run the new FE Jest tests and TypeScript check in a checkout with the repository's pinned dependencies available.
2. Keep live AI suggestions explicitly unresolved until a trusted source can bind an actual proposal's original and alternative to two exact FooDB Food IDs. A pair-specific reviewed identity is enough to test the positive route; a catalog-wide `kg_ingredients` snapshot is not required to keep M-01 moving.
3. On an authorized real ChefKix proposal, capture the proposal pair, exact IDs, pinned provenance, and visible result. Until then, the positive result is fixture-only and the real path correctly abstains.
