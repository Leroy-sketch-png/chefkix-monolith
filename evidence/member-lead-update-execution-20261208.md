# MEMBER execution report — latest lead update — 2026-12-08

## Status

- **M-01: partial.** A real local AI API call proposed Butter → Coconut oil, and the authenticated backend resolved that exact proposal to reviewed FooDB IDs and composition evidence. The same proposal has not yet been captured visibly in Cook Now, so the UI acceptance gate remains open.
- **M-02: baseline recorded; acceptance open.** The 12-image cohort and threshold were frozen before the local detector run. Image-class baseline and endpoint timings are recorded. Full user-visible scan-to-result timing under 3 seconds remains unmeasured.
- **M-03: local T395 serving verified; cross-source join open.** The add-on bundle was verified, mounted read-only, and returned a valid authenticated snapshot with exact pin equality. No FooDB-to-T395 identity crosswalk has been demonstrated.

No production service or database was changed. No local database reseed was run. These local overrides and evidence files are not committed or pushed.

## M-01 — actual proposal and exact pair path

The local AI service initially failed a Butter substitution request at `provider_response_parse` with a provider `ValueError`. The fix enables Gemini JSON response mode for prompts that explicitly require JSON and retains stage-only error logging. The full local AI suite then passed **758 tests**, with **16 skipped** and **2 warnings**; overall measured coverage was 76%. The focused frontend graph/feedback regressions passed **46/46**.

A subsequent real local AI API call for Butter in Banana Bread context returned HTTP 200 in **1,648 ms** and actually proposed **Coconut oil**, along with Margarine and Applesauce. No candidate was forced or rewritten. The authenticated monolith pair-identity endpoint then returned HTTP 200 for that same proposal: Butter resolved to FooDB `Food.id=667`, Coconut oil to `Food.id=973`; Margarine and Applesauce remained unresolved. The composition endpoint returned both records as available and **17 shared listed compound IDs**, matching the reviewed pair table.

This verifies proposal generation plus the exact identity/composition backend path for the same pair. It does not show the response in Cook Now, and it does not prove culinary suitability or safety. I started the local FE preview and Next reported ready on port 3001, but the Chrome runner timed out (`ERR_CONNECTION_TIMED_OUT`) for both `127.0.0.1` and `localhost`; no visible same-proposal result was captured. Capture the same unmodified AI proposal visibly in Cook Now before closing M-01. If the model stops proposing it, record that output and diagnose the gap without substituting another candidate.

## M-02 — frozen local detector baseline

The protocol and 12 image hashes/labels were frozen at threshold **0.20** before rerunning the real local detector checkpoint. The exact cohort and raw outputs are in [the frozen protocol](member-m02-frozen-cohort-20261208.md) and [the baseline JSON](member-m02-baseline-20261208.json).

- All **12/12** requests returned HTTP 200.
- Image-class presence scoring: **10 TP, 4 FP, 0 FN** across the 10 expected supported-class positives.
- **2 abstentions** occurred on OOS-only samples (milk and ground spices); all OOS labels remain separate from supported-class misses.
- **92 boxes** were returned. The configured same-class IoU ≥ 0.50 overlap diagnostic flagged **0** pairs. This is not a box-level duplicate rate because there is no box-annotated ground truth; the separate deployed UI run still showed repeated boxes.
- Detector endpoint elapsed time was **148–434 ms**. This is service/API time, not image submission-to-visible-result time.

This is a small convenience cohort, not representative accuracy. No model was retrained. The local Next preview was ready, but the Chrome runner timed out on localhost, so UI timing was not captured. M-02 still needs declared pass thresholds, any required class/scope decision, and three pinned end-to-end UI runs after one warm-up, retaining failures and withheld outcomes and meeting the **<3,000 ms** visible-result target. The 24/12 baseline deadline remains in force.

## M-03 — verified local T395 read

The supplied `member-t395-graph-evidence-addon-20261208` package contains **38,867,550 bytes** across five files. All five file sizes and SHA-256 values matched `package-manifest.json`; the graph bundle manifest pin is `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1`. The separate local data kit confirms that `graph_product_v4` is a different artifact and must not replace T395.

An isolated local Compose override now mounts `graph_eval_v4_clean` read-only at `/opt/chefkix/graph_eval_v4_clean` and supplies the verified manifest pin. The first authenticated probe returned 503 because the newly written override contained a mistyped expected pin; after correcting it from the package manifest and recreating only the local monolith service, the authenticated request returned:

- HTTP **200**, contract `graph-evidence-snapshot.v1`, status **AVAILABLE**;
- artifact integrity **VERIFIED**, center identity **RESOLVED**;
- `expectedSha256`, `observedSha256`, and `snapshot.provenance.manifestSha256` all equal the pinned manifest hash;
- aggregate artifact counts of **6,633 nodes** and **23,185 edges**.

The query used one canonical ID read from the T395 bundle and bounded `depth=0&limit=1`; raw graph rows were not recorded. Existing controller/provider regressions cover unknown and ambiguous identity behavior; this exact-ID provider does not resolve aliases. The draft [M-03 consumer and join contract](member-m03-graph-evidence-contract-20261208.md) records that unmatched/ambiguous inputs must remain unavailable and that FooDB IDs and T395 node IDs are separate namespaces.

This verifies local authenticated T395 serving and integrity only. The local data kit's 992-row identity artifact is source-side (`Food.public_id`/`foodbPublicId`), not the target-side canonical ingredient snapshot, so it does not create a FooDB-to-T395 join. A named consumer still needs an approved exact cross-source mapping and demonstrated valid/unmatched behavior before M-03 can close. The artifact remains a provisional private research candidate; this report makes no product, thesis, substitution, or safety acceptance claim.
