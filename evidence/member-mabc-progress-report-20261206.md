# Member progress report — M-A / M-B / M-C — 2026-12-06

## Summary

| Work package | Current status | December 6 checkpoint |
| --- | --- | --- |
| M-A | IN_PROGRESS; metadata receipt on hold for Lead scope review | A full-document parse was disclosed; no nutrient processing or graph build followed. |
| M-B | BLOCKED | No authoritative, permitted kg_ingredients runtime snapshot is available. The local startup seed is not a substitute. |
| M-C | IN_PROGRESS | Live FooDB Graph and bounded no-match behavior were observed. Authenticated local API/runtime and fail-closed checks remain open. |

No package completion, scientific acceptance, or C5 credit is claimed by this report.

## M-A — FDC source admission

The selected candidate remains USDA FoodData Central Foundation Foods, October 2026 JSON. During the private 73-path schema inventory, the entire JSON document was parsed in memory to derive schema paths. This exceeded the approved metadata-only boundary, which prohibited opening or reading nutrient-row values. No nutrient values were emitted, retained, or analyzed, and no nutrient processing or graph construction followed. The private receipt was corrected to HOLD_FOR_LEAD_SCOPE_REVIEW.

The archive and receipt remain private and are not included in this Git change. Further handling of the source requires Lead disposition of the inventory method and receipt. This report does not treat the source as admitted.

## M-B — kg_ingredients identity snapshot

The approved target is the exact stored legacyKnowledge.KnowledgeIngredient.canonicalName within a hash-pinned kg_ingredients runtime snapshot. No authoritative runtime identity snapshot or permitted read-only capture route was available for this checkpoint.

A 25-record startup_seeder snapshot was created locally, but it is seeded fixture data and cannot stand in for the target runtime collection. The supplied local-environment bundle contains no database dump and directs the operator to start Docker Desktop; this host has no Docker CLI or Mongo listener. No mapping rows were created.

Next input: identify the authoritative runtime source, its custodian, and a permitted read-only route. Only then capture the identity rows and source/release metadata, hash the snapshot, and leave case-fold/trim collisions unresolved.

## M-C — live GPD Explorer

The browser route /explore/graph was checked on 2026-12-06. The host, account identifiers, credentials, cookies, and tokens are omitted. This rerun did not expose an identity or deployment marker, so it does not independently establish that the browser session was authenticated or identify the served revision.

The Explorer displayed FooDB 1.0, release 2020-04-07, selected top-255 profile subset, CC BY-NC 4.0, and these pins:

- Manifest SHA-256: a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f
- Node SHA-256: ca26f6001a50c0ebe668019541fe392e6aee87cecd78c89b2429c3090ddbac94
- Edge SHA-256: d611e9effb7a0b2b7fd2d5bd9e09d78bb8822681d2955bb1f024cec39a8f403f

Observed Graph and search behavior:

- Selecting Apple resolved the pinned Food record foodb:1.0:food-id:105.
- The graph showed the first 40 of 201 returned eligible links and disclosed 4 additional known relations withheld by the export.
- Selecting Pentadecanoic acid from the accessible node list showed foodb:1.0:compound-id:10035.
- Searching for Ghee returned: “No matching record in this selected subset. That does not show whether the food exists elsewhere in FooDB.”
- The earlier live Compare check recorded Apple foodb:1.0:food-id:105 against Butter foodb:1.0:food-id:667: 86 shared, 115 listed only for Apple, and 0 listed only for Butter. The UI warned that withheld links may make the overlap incomplete.

These observations establish only visible UI behavior for this session and the returned source subset. They do not establish ingredient-name mapping, nutrition, substitution suitability, safety, complete coverage, authenticated local browser-to-API/runtime binding, or refusal for missing/wrong pins. No screenshot was saved to the receipt; no raw API response, HTTP status, or deployment revision was captured.

## Revision-bounded checks

Previously recorded local checks passed: monolith targeted suites 25/25 on checkout commit 833bbd8; FE Explorer/Graph suites 54/54 plus typecheck and diff check on the then-current FE worktree; AI route suite 24/24. These results predate the latest fetched graph-traversal commits and are not evidence for those revisions.

The shared defaults advanced during this checkpoint to monolith 055d34d2ce3f5b28c746dcdf75cb6af2cabc2a48 and FE 361c515ff4a2bac08934c7f7683ec3a58dbe3493. The monolith adds exact compound-presence traversal code and tests. A rerun was attempted but could not start: this host has no valid JAVA_HOME, and the sandboxed Maven-wrapper attempt could not resolve repo.maven.apache.org. The new traversal tests therefore remain unverified in this environment.

## Remaining member work

- M-A: wait for Lead's scope disposition before further source handling.
- M-B: obtain the approved read-only runtime source/custodian and create the exact identity-only snapshot; do not use the seed snapshot.
- M-C: run the authenticated local API/Explorer check for exact pins, non-empty typed results, unknown behavior, and missing/wrong-pin refusal when the local runtime and auth session are available.
- Outside M-A/B/C, the current backlog still lists M-G and M-H as IN_PROGRESS; M-F is READY_FOR_LEAD. Their existing scopes remain separate from this checkpoint.
