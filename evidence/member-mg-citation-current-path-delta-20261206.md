# M-G current citation/source-path delta — 2026-12-06

## Scope

- Refreshed the 22 distinct file references in [`member-mg-citation-source-paths-20261105.csv`](member-mg-citation-source-paths-20261105.csv) against only the current monolith, AI-service, and frontend checkouts.
- Revisions observed: monolith `996ae2b`, AI service `6209795`, frontend `d8e1ec81`; the check includes the current local working trees.
- Checked literal relative paths, hash-pinned handoff aliases where named below, and the content/limitations of the newly found R39/R40 receipts. No private research root, external source, label, or source data row was accessed. No claim was re-adjudicated.

## Results

- **Literal path availability:** 5 of 22 referenced paths resolve in the three current checkouts; 17 do not. This is a scoped checkout result, not proof that missing files do not exist in an owner-held workspace.
- **Pinned alternate copies:** Protocol v1, the SSoT wording snapshot, the strategy mirror, and the R42 review copy are present under their handoff paths with their declared hashes. Chapter 12 has a current hash-pinned handoff destination, but it intentionally differs from the historical source hash. R12/R13 report files also exist under the handoff, but the old path inventory supplies no source-file digest to prove byte equivalence.
- The three exact R39/R40 paths now found in monolith are bounded receipts, not the missing original Round-0 measurement package. Their own limitations keep R39/R40 quarantined.

| Referenced path | Claims | Current check in the three repos |
| --- | --- | --- |
| `BACKLOG_LEAD.md` | R01–R03, R07–R08, R15–R18, R20–R37, R43–R45 | Present in monolith; SHA-256 at scan time (before this delta note was appended) was `bbdc819f4795e79fb5d099782fed4edf64a8dbe640d6a8cf6b20ffd5e5857fc8`. It differed from the prior inventory hash as the board was updated; it is process/status context, not empirical claim evidence. |
| `C5-G4-runtime-walkthrough.md` | R38 | Not found. The current R38 reconciliation also records that the runtime walkthrough and four browser captures were not found in its checked paths. |
| `IRON-CHEF-PROTOCOL-v1.md` | R14, R19 | Literal name absent; handoff copy `evidence/iron-chef-lead-member-handoff-20261105/protocol-v1.md` is present and matches SHA-256 `b295259909c72a5c3473a117b4711af829b84949a60004ce21c963721b6d5c12`. |
| `academic_vision_and_strategy.md` | R01–R45 | Original path absent. The handoff's `academic_vision_and_strategy-operative-mirror-20261106.md` is present at SHA-256 `f2a87eabba85d0cc787d92d8dccdfa8054ca6816216be91759c335eb9b8dfe41`, matching the mirror pin in `SOURCE.json`; it is a pinned mirror, not the original source file. |
| `ai/campaigns/iron-chef-outcome-push-20261021/tasks/T06-r05-reproduction-review.md` | R05 | Not found. |
| `ai/campaigns/iron-chef-outcome-push-20261021/tasks/T07-r04-reproduction-review.md` | R04 | Not found. |
| `ai/campaigns/iron-chef-outcome-push-20261021/tasks/T11-r13-reproduction-independent-review.md` | R13 | Not found. |
| `ai/campaigns/iron-chef-outcome-push-20261021/tasks/T22-r12-independent-review.md` | R12 | Not found. |
| `ai/evidence/claims-register/instantiated-r01-r45-v1/ssot-15-1-claim-wording-source.md` | R05 | Original path absent; handoff copy `evidence/lead-shareable-claim-evidence-20261105/claims/ssot-15-1-claim-wording-source.md` is present and matches the recorded SHA-256 `2adebe9b039e26eaa9609b60fde5c40b5c9f2bfb1f3ec1e7ffff0d077925be6a`. It provides wording/provenance only. |
| `ai/evidence/claims-register/r04-full-split-reproduction-20261021.md` | R04 | Not found. |
| `ai/evidence/claims-register/r12-foodb-service-inventory-reproduction-20261021.md` | R12 | Original path absent. A same-named handoff report exists at SHA-256 `6079a124f10ca81b5c144ff3559cdd73f4d172581845f48967a445a6003bd92d`; no source-file pin in the old path index establishes byte equivalence. The separate pinned R12 JSON/script checks remain as recorded in the M-G integrity receipt. |
| `ai/evidence/claims-register/r13-profile-pair-arithmetic-reproduction-20261021-v2.md` | R13 | Original path absent. A same-named handoff report exists at SHA-256 `7c9f62e3148e22af99c0c06b178b732ca3ab1d463b4441ed10cb2f95e11d79af`; no source-file pin in the old path index establishes byte equivalence. The separate pinned R13 JSON/script checks remain as recorded in the M-G integrity receipt. |
| `ai/out/iron-chef-lead-v23/cross_source_identity_matrix.json` | R40 | Not found. The later coverage receipt cites this matrix and its generator/exports as absent locally. |
| `ai/out/iron-chef-lead-v41/VALIDATION.json` | R10 | Not found. |
| `ai/tools/audit_ssot_appendix_a1.py` | R41 | Not found. The pinned audit report copy does not include the cited audit script. |
| `chefkix-fe/public/data/flavor_pairing_report.json` | R09 | Present in frontend; current SHA-256 `0dee6f284487d3dac1671b610e4f357b4dd54167c0600ea4baf18699350f8cbc`, unchanged from the prior inventory. This check confirms the file/hash only, not an independent reproduction. |
| `chefkix-monolith/evidence/lead-ma-live-graph-after-rebuild-20261021.json` | R39 | Present; SHA-256 `0de4160f33831190c98beefb49c36c208f6d1a96a9e411153461190854f078b4`. It is a later local runtime receipt (92 nodes/25 edges), explicitly says R39/R40 remain quarantined, and is not the original Round-0 measurement artifact. |
| `chefkix-monolith/evidence/lead-ma-round0-preserved-source-search-20261021.json` | R39 | Present; SHA-256 `bfa276901e569741835663be6dca0d28494c908210fdcace3d9a753c89319994`. It records `NOT_FOUND_WITHIN_SCOPED_LOCAL_SEARCH` for the original Round-0 report and raw measurements. |
| `chefkix-monolith/evidence/lead-ma-source-family-coverage-curve-20261021.json` | R40 | Present; SHA-256 `f5bcbd22c752697596ce85f7b3b19e6fb3fd5417d7dfde74f9d290b8e6563ddd`. It is a bounded v23 source-family receipt; the cited matrix, generator, and exported CSV are absent in these checkouts, and the receipt keeps R40 quarantined. |
| `data/vlm_instruction_dataset.json` | R11 | Not found. |
| `research/chapters/12-bounded-negatives.md` | R06, R10 | Original source path absent. Current handoff destination `evidence/iron-chef-lead-member-handoff-20261105/chapters/12-bounded-negatives.md` is SHA-256 `480ae58863ccaa649944f71b0139e392136469133a0f8a9cc3074460b995a4cf`, matching its `SOURCE.json` destination pin. The historical source pin is `651432fa8198ca1067417a5834877e374917ff38cf8865c9c372382ee0704c0f`; the manifest documents an intentional Lead boundary refresh from a local working copy. Treat the shared destination as the current bounded handoff, not byte-identical historical source evidence. |
| `tasks/T132-independent-r42-partial-status-review-report.md` | R42 | Original path absent; handoff copy `evidence/lead-shareable-claim-evidence-20261105/reviews/T132-independent-r42-partial-status-review-report.md` is present and matches expected SHA-256 `96c9b0889fe66852f2d7a381c0cfede574efa684dd669202fce2018c4ea65425`. |

## M-G disposition

- The November 5 path inventory is now stale for the three R39/R40 receipt files, which are present in the current monolith checkout. Their presence does not recover the original R0 package, validate the underlying matrix, or change R39/R40's recorded status.
- The source-wording file, protocol, and R42 review have exact hash-bound handoff copies. The strategy is represented by a pinned mirror. Chapter 12 has an updated, destination-pinned handoff copy whose source and destination hashes differ by declared transformation. Do not substitute these copies for an absent original where source lineage matters.
- The current v20 register remains stale/unreconciled, many primary evidence/tool paths remain absent, and citations have not been checked against a current owner-authoritative register or independently reproduced. No status/outcome, claim wording, or scientific conclusion changed. M-G remains active.

## Verification

- Rechecked the 22 path entries from the existing CSV against the three current repository roots; calculated raw SHA-256 for every found file and each alternate listed above.
- Confirmed the three HEADs using per-command `git -c safe.directory=<repo>`; no global Git configuration was changed.
- This is a filesystem/path/hash and receipt-content review only. No tests, reproduction scripts, external lookups, or source-data processing were run.
