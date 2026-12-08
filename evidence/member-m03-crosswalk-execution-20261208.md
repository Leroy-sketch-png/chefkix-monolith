# M-03 FooDB ↔ T395 crosswalk execution — 2026-12-08

## Result

**Backend join path implemented and tested locally; M-03 remains open.** The supplied files support a reproducible *candidate* crosswalk. They do not include lead approval of FooDB-to-T395 identity pairs, so the runtime refuses to treat candidate names as resolved identities. The new API is ready to consume a reviewed, hash-pinned file; the local handoff file is intentionally review-only.

## Inputs and reproducibility

- FooDB: `FooDB 1.0 JSON 2020-04-07`, `Food.json` SHA-256 `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`; archive SHA-256 `3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c`.
- T395: `graph_eval_v4_clean`, manifest SHA-256 `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1`, 6,633 nodes and 23,185 edges. Its source status is provisional/private candidate and its split is train.
- Generator: [New-FoodbT395CrosswalkCandidate.ps1](../tools/m03/New-FoodbT395CrosswalkCandidate.ps1). It refuses any source or target pin mismatch. Matching is a unique exact label comparison after Unicode NFKC, invariant lowercase, underscore-to-space and whitespace collapse. It does not use aliases, token similarity, stemming or fuzzy matching.
- The generated 650 KB artifact is local-only and ignored by Git at `evidence/local-only/foodb-t395-crosswalk-candidate-20261208.json`; SHA-256 `c3cbfc549d467af14b19917b0a54f9497e20b6a36a4556744d695b8b6a0312d2`.

| Candidate inventory | Count |
|---|---:|
| FooDB Food rows | 992 |
| Unique exact-label candidates | 365 |
| No exact-label candidate | 627 |
| Ambiguous exact-label rows | 0 |

“No exact-label candidate” means this strict comparison found none; it does not establish that FooDB and T395 have no equivalent under another name. All 365 matches are marked `PENDING_LEAD_REVIEW` and are not usable identity joins.

## Lead-listed pair endpoints

These are exact-label candidate links between the supplied snapshots, **not** the lead-approved FooDB `Food.id` identities recast as T395 approval.

| FooDB Food.id | FooDB name | Candidate T395 canonical ID | T395 display name | Review |
|---:|---|---:|---|---|
| 667 | Butter | 726 | butter | Pending lead review |
| 973 | Coconut oil | 1351 | coconut_oil | Pending lead review |
| 941 | Olive oil | 4156 | olive_oil | Pending lead review |
| 977 | Avocado oil | 210 | avocado_oil | Pending lead review |
| 334 | Chicken | 1064 | chicken | Pending lead review |
| 718 | Tofu | 6003 | tofu | Pending lead review |
| 505 | Turkey | 6073 | turkey | Pending lead review |
| 125 | Rice | 5041 | rice | Pending lead review |
| 450 | Quinoa | 4813 | quinoa | Pending lead review |
| 666 | Salt | 5211 | salt | Pending lead review |
| 716 | Soy sauce | 5582 | soy_sauce | Pending lead review |
| 54 | Lemon | 3466 | lemon | Pending lead review |
| 53 | Lime | 3578 | lime | Pending lead review |
| 643 | Honey | 3071 | honey | Pending lead review |
| 670 | Sugar | 5750 | sugar | Pending lead review |

## T395 edge check for the nine directed pairs

This separately scans T395 `edges.jsonl` using the candidate endpoint IDs. Counts are train-pair record counts, not confidence or substitution-quality scores. They are not FooDB composition counts.

| FooDB pair | T395 candidate IDs | T395 directed edge | Train-pair count |
|---|---:|---|---:|
| Butter → coconut oil | 726 → 1351 | Present | 106 |
| Butter → olive oil | 726 → 4156 | Present | 368 |
| Olive oil → avocado oil | 4156 → 210 | Present | 3 |
| Chicken → tofu | 1064 → 6003 | **Absent** | — |
| Chicken → turkey | 1064 → 6073 | Present | 10 |
| Rice → quinoa | 5041 → 4813 | Present | 1 |
| Salt → soy sauce | 5211 → 5582 | Present | 9 |
| Lemon → lime | 3466 → 3578 | Present | 39 |
| Sugar → honey | 5750 → 3071 | Present | 270 |

Eight of nine directed pair edges occur in this T395 train snapshot. This shows potentially useful complementary evidence exists for review; it does not prove the name links are approved, that an edge is a suitable substitution, or that the candidate is safe. FooDB composition coverage is a different source and must remain separately attributed.

## Backend integration

- Added authenticated `GET /api/v1/graph/evidence/foodb-pair?sourceFoodId=667&candidateFoodId=973`.
- It reads FooDB `Food.id` only through a version/hash-pinned crosswalk tied to the configured T395 manifest pin. There is no request-time name lookup.
- Candidate rows return `503 CROSSWALK_REVIEW_REQUIRED`, expose the proposed T395 ID only under `candidateT395CanonicalId`, omit `resolvedT395CanonicalId`, and return no graph evidence.
- Only rows explicitly marked `EXACT_IDENTITY_APPROVED` with `approvedBy`, `approvedAt` and `approvalReference` are passed as T395 IDs to the existing graph-evidence controller. Unknown, unmatched, ambiguous, malformed or hash-mismatched input fails closed.
- `compose.m03.local.override.yaml` mounts the candidate file read-only and pins its SHA-256 alongside the existing T395 mount. The override must be merged with the infrastructure `compose.yaml`; it cannot be validated by itself because it intentionally has no service image/build declaration.

## Verification

- Focused backend resolver/join tests: **7 passed, 0 failed**.
- Authenticated route regression: **1 passed, 0 failed**.
- Combined M-03 graph-evidence suite against the local handoff crosswalk: **38 passed, 0 failed, 3 skipped**. Skips are existing tests requiring separate bundle paths or a different older T154 artifact; the new handoff-candidate endpoint integration test ran and passed.
- Complete monolith Maven suite: **623 tests, 0 failures, 0 errors, 4 skipped**.
- **Authenticated live runtime check from Windows host:** test-user login returned HTTP `200`. The actual running API returned HTTP `503 CROSSWALK_REVIEW_REQUIRED` for Butter `667` → Coconut oil `973`; candidates `726`/`1351` were present, both resolved IDs were `null`, and `graphEvidence` was `null`. Unknown FooDB ID `999999` returned HTTP `503 FOOD_ID_NOT_IN_CROSSWALK`. A first request from the restricted command sandbox could not reach host localhost; rerunning the read-only request with authorized host-network access succeeded. No database or volume was changed.
- The monolith container was restarted once to refresh Docker networking; it is up with port `8080` published and FooDB, T395 and crosswalk mounts all read-only. No database container was restarted.

## Remaining acceptance gate

M-03 is **not closed** until LEAD reviews/approves the target-side identity rows and confirms use of the private/provisional T395 source for the named consumer. The authenticated Graph Explorer UI also does not yet call this new endpoint. After approval: issue the reviewed artifact with a new SHA-256, update the read-only runtime pin, run a positive same-pair API request plus unmatched/ambiguous requests, then wire the reviewed consumer and capture the visible result. Keep the graph train count, FooDB compound presence and suitability/safety claims separate.
