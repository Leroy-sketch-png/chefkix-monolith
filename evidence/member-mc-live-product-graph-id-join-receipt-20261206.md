# M-C live product-graph ID join receipt — 2026-12-06

## Result

The deployed Graph Explorer completed a real authenticated search and comparison for **Butter → Coconut oil** at:

`https://desktop-buiavs5.tail3c6ec8.ts.net/explore/graph?original=Butter&candidate=Coconut%20oil`

The UI returned the exact source records selected in the compare flow:

| Food | FooDB 1.0 source ID |
| --- | --- |
| Butter | `foodb:1.0:food-id:667` |
| Coconut oil | `foodb:1.0:food-id:973` |

Selecting **Show what they share** returned **17 matching compounds**, **69 compounds listed for Butter only**, and **0 compounds listed for Coconut oil only** in the returned lists. The UI stated that the source export withheld additional known links for one or both foods, so this overlap may be incomplete. The expanded shared list displayed source compound IDs, including `foodb:1.0:compound-id:12360` (Phytomenadione), `foodb:1.0:compound-id:13401` (Nitrogen), `foodb:1.0:compound-id:16258` (Iron), `foodb:1.0:compound-id:2431` (gamma-Tocopherol), and `foodb:1.0:compound-id:565` (alpha-Tocopherol).

## Provenance shown by the live UI

- Source: FooDB 1.0, released 2020-04-07; CC BY-NC 4.0.
- Scope: selected top-255 profile subset; export-eligible edges only.
- Manifest SHA-256: `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`.
- Nodes SHA-256: `ca26f6001a50c0ebe668019541fe392e6aee87cecd78c89b2429c3090ddbac94`.
- Edges SHA-256: `d611e9effb7a0b2b7fd2d5bd9e09d78bb8822681d2955bb1f024cec39a8f403f`.

## What this verifies

- Authenticated deployed UI search returned both candidate source records.
- The compare flow selected the exact `Butter` and `Coconut oil` records; the result displayed their FooDB node IDs.
- The compare action returned listed overlaps and exposed compound IDs. This is evidence that the live Explorer can compare these selected records through the pinned product-graph path.
- The UI explicitly warns that missing links are unknown and that listed presence does not describe quantity, nutrition, flavor, safety, allergens, or substitution suitability.

## What remains unverified or unsupported

- This comparison was a **manual exact-record selection**, not an automatic resolver from an AI suggestion name to a FooDB ID. No authoritative crosswalk was supplied for that automatic mapping. As required by `BACKLOG_MEMBER.md`, do not join by name alone or choose a related record when identity is ambiguous.
- The 17-edge overlap is not proof that coconut oil can replace butter in any recipe.
- A local UI session was also opened and authenticated, but its pinned-food search displayed “could not be reached.” The local API health and search requests to port 8080 timed out. Docker CLI access to the local engine returned permission denied, so this receipt does not claim local-backend acceptance.
- The targeted Jest rerun was not available in this shell because `npm` was not on `PATH`. This does not affect the live UI observation; it means no new local unit-test result is claimed here.

## Next implementation step

Keep the verified manual FooDB comparison as the evidence fallback. For substitution-card enrichment, add the smallest resolver only after an authorized, versioned identity crosswalk is available. Carry the resolved original and alternative source IDs through the explanation request; fail closed with unavailable/ambiguous status for missing, conflicting, or out-of-scope identities. Add positive exact-pair and negative mismatch/unresolved regressions before enabling automatic enrichment.
