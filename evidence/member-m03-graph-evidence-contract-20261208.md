# M-03 Graph Evidence consumer and join contract — 2026-12-08

Status: contract draft grounded in the current graph-evidence.v1 API. Local T395 artifact integrity and one authenticated bounded snapshot are now runtime-verified; a FooDB-to-T395 identity join and end-user consumer flow are not verified.

## Named consumer

The authenticated Graph Explorer evidence panel in chefkix-fe consumes the monolith's versioned read-only evidence endpoint:

- GET /api/v1/graph/evidence?sourceIngredientId={id}&candidateIngredientId={id}
- For neighborhood context: GET /api/v1/graph/evidence/snapshot?centerIngredientId={id}&depth={n}&limit={n}

The first route is the pair-evidence consumer. It reports graph observations and an explicit display/abstention decision; it is not a substitute recommender and cannot establish culinary suitability or safety.

## Identity and join rules

1. Each request ID must be the stable canonical ingredient identity already present in the selected graph node. A display name is never an ID. A FooDB Food.id, a ChefKix canonical ingredient ID, and a T395 graph-node ID are separate namespaces; no implicit cast or name-based join is allowed.
2. Preserve ingredient form in identity. Raw/cooked, fresh/dried/ground, and distinct products remain distinct unless an approved crosswalk explicitly links them. Do not normalize quantities by guessing.
3. Join only to rows inside the enabled, version-pinned T395 graph evidence bundle. Preserve each source's sourceId, licenseStatus, split, evidenceTier, artifact SHA-256, and manifest SHA-256. Require artifactIntegrity.status=VERIFIED and equality of expected/observed manifest hashes before displaying evidence.
4. trainPairEvidence.unit must equal TRAIN_PAIRS. trainCount is a count of training-set records, not a probability, confidence, quality score, or proof of substitution suitability. Null count means unavailable; it must not be coerced to zero.
5. Compound/nutrient availability and declared-group screening are reported only as their typed statuses and record counts. No unit conversion or nutrient claim is made unless the source record explicitly supplies the unit and a separately reviewed conversion rule exists.
6. Do not combine T395 counts with FooDB composition overlap as if they share one scale. FooDB composition evidence is separately versioned presence data; neither source alone proves safety or functional equivalence.

## Required unmatched / ambiguous behavior

- Unknown identity: return UNAVAILABLE / IDENTITY_UNKNOWN; show no pair evidence and do not search by display name.
- Multiple candidate identities: return UNAVAILABLE / IDENTITY_AMBIGUOUS; show the ambiguous status and candidate IDs for review, but no joined evidence.
- Requested/canonical ID mismatch or malformed provider result: return UNAVAILABLE / PROVIDER_RESULT_INVALID; do not display partial rows.
- Missing provider or artifact: return explicit UNAVAILABLE reason (PROVIDER_NOT_REGISTERED or ARTIFACT_MISSING).
- Hash mismatch/unverified artifact: return REFUSED / ARTIFACT_UNVERIFIED; fail closed.
- Exact identity with no pair observation: show only an explicit absent/unavailable state as defined by the provider contract; never substitute a related node or infer a positive count.
- Known graph abstention, unavailable calibration, or no-show decision remains an abstention; the UI must not relabel it as a negative suitability decision.

## Runtime evidence and remaining gap

The supplied T395 add-on was checked against its package manifest: all five files matched their declared sizes and SHA-256 values, with bundle manifest pin `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1`. A separate local Compose override mounts it read-only at `/opt/chefkix/graph_eval_v4_clean`; the authenticated `graph-evidence-snapshot.v1` request returned HTTP 200 / AVAILABLE, artifact integrity VERIFIED, a RESOLVED canonical center, and equal expected, observed, and snapshot provenance manifest hashes. The bounded request used `depth=0&limit=1`; no graph rows were retained in the report. It reported aggregate counts of 6,633 nodes and 23,185 edges.

The local data kit's 992-row FooDB identity capture is source-side only and does not authorize a target-side canonical-name join. FooDB `Food.id`, FooDB public IDs, ChefKix canonical ingredient IDs, and T395 graph-node IDs remain separate namespaces. Therefore, the authenticated T395 read verifies artifact serving and the typed contract, but not the multi-source join required for M-03 closure. The provider is exact-ID only; unknown IDs remain unavailable and no alias lookup is attempted. Controller tests exercise UNKNOWN and AMBIGUOUS refusal; a production/lead-owned crosswalk or target-side identity snapshot is still needed for a cross-source consumer. Additional USDA rows remain out of scope until LEAD authorizes the exact consumer/output.

## 2026-12-08 crosswalk candidate and backend follow-up

The supplied FooDB archive and pinned T395 bundle have now been compared with a reproducible exact-label-only generator. It produces a **candidate** artifact with 365 unique exact-label candidates, 627 unmatched source rows and 0 ambiguous rows; all 365 remain pending lead review. The local authenticated backend route accepts FooDB `Food.id`, checks the crosswalk SHA and T395 manifest pin, and refuses to call the graph provider for pending candidates. Unit and local-artifact endpoint tests cover that refusal, an approved-fixture positive join, unknown IDs, ambiguous IDs, invalid IDs and hash mismatch. This is a backend integration increment, not approval or user-visible acceptance. See [M-03 crosswalk execution](member-m03-crosswalk-execution-20261208.md) for the endpoint table, 15 lead-listed identity candidates, T395 edge checks and test totals.
