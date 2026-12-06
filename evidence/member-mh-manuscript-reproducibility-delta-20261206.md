# M-H manuscript and reproducibility delta — 2026-12-06

## Scope

- Monolith revision: `996ae2b`; AI-service revision: `6209795`; FE revision: `d8e1ec81`.
- Compared the pinned `SOURCE.json` map and its destination files, the active Lead/Member boards, Chapter 11 v0.3, Chapter 14, R38 reconciliation, and the three AI-service source references in the map.
- This is a bounded citation/hash delta, not a new manuscript version, claim-register update, independent scientific review, or acceptance decision. No research rows, labels, model outputs, or private workspaces were accessed.

## Handoff map integrity

- The 14 direct-authored chapter copies in `SOURCE.json` all match their recorded destination SHA-256 values (14/14).
- Across the 29 locally addressable mapped records, 24 match the recorded hash as raw working-tree bytes. Five map entries identify four unique paths whose current bytes require attention: three content/revision changes and one line-ending-only difference. The L36 file is listed in two map categories and is one unique path.

| Mapped path | Historical map SHA-256 | Current observation | Provenance delta |
| --- | --- | --- | --- |
| `evidence/lead-l36-adjudicated-strict-a5-operational-v1-20261106.md` | `d7a8583da9116f29f747a7df5c06ee3a1e889879ca87e9de6d158b881910b914` | Current Git blob SHA-256 `b46e0a3aa43b93057ac05fdd3517b5c6d2a5240063bbf31a8b9172f891d226b4` | Updated through Lead commit `e514d2e` (2026-11-20); retain the later decision, do not restore the historical copy. Appears twice in `SOURCE.json`. |
| `evidence/iron-chef-lead-member-handoff-20261105/claims/claims-register-r38-reconciliation-20261105.md` | `e442d94d29fa1c660b667c8cfd6166ed7e9c81298df461e3b04499f68aa9b98b` | Current Git blob SHA-256 `ae58c758859cf43f8f00ca414cd897c145722f3e2ee52489817b8b48774980de` | Updated through Lead commit `eb9fe41` (2026-11-24); this is the current R38 reconciliation, not the November 5 snapshot. |
| `evidence/lead-l43-judge-family-prompt-decision-20261106.md` | `a2b12f6f092af856acada976cd97f9184efbc35e6e89151fdf73917f46a13390` | Current Git blob SHA-256 `5226b19970820399bfa387548eba9bcf0728e4e8ecd1255e62d89e3fc2bc1611` | Updated through Lead commit `0791e56` (2026-11-23); use the later dated decision when current scope is needed. |
| `evidence/lead-l13-shift-aware-selector-scope-20261106.md` | `b094eeea2eb612b3895edc2ed1134d376b2c64c5561fe282f56de1804a973c88` | Raw checkout hash differs; LF-normalized hash equals the map pin exactly | EOL-only working-copy difference. The content's latest file commit remains `4a4b4f2` (2026-11-06). |

## AI-service pins and current revisions

`SOURCE.json` pins two files at AI-service commit `2363b2ba2531d2db73dc68f349c731911916d2f9`; both historical commit blobs match their recorded SHA-256. The current `main` checkout contains later code at `6209795`:

| File | Historical pin | Current Git blob SHA-256 | Latest file commit |
| --- | --- | --- | --- |
| `src/services/substitution_calibration_receipt_v2.py` | `2496d130286f9547003adfe7f5a94267ba35f3f9101697f235848d19c567dd93` — verified at pinned commit | `50ee1c006d25f97ea1b360f3d1ae29653303f2e89d3a77ec71093bb01469241c` | `063d4df` (2026-11-15) |
| `tests/test_substitution_calibration_receipt_v2.py` | `1724714645406a844776c5a10aef8c2df9cf0a15a28342ff5ea1bde2fe5fcf9b` — verified at pinned commit | `547a99d3330ead7ccae056102ef063f63ab4d2882db569a16976ffbbf5bc9710` | `063d4df` (2026-11-15) |
| `tests/test_graph_preflight_app_composition.py` | Expected `46eb9bbb13df224fecf4f5506c9e9f1b108dde5f18a8609cdd2bf91cee1a3299` at map commit `ca0577115fed853c4c9179390e56000ff2bc3484`; the Git blob's LF SHA-256 is `e148c628fecb5777a650d29045b7f058cccef1f270b4ac87a9d73d777ea27a11`, while its CRLF-rendered SHA-256 matches the map exactly | `84a604c09d57b1fab7bcea9dfaa2325a1db1fd56cb5a032713b5c9760f2cbb1c` | `9492fe4` (2026-11-22) |

The first two files match their historical pins and were later changed. The third historical map pin also matches its stated commit when the committed LF bytes are rendered as the Windows CRLF working copy; the apparent mismatch is EOL-only, not a wrong commit. Its current file was later changed at `9492fe4`. Keep historical checkout hashes distinct from Git blob hashes; no `SOURCE.json` correction is needed for this pin.

## Current handoff pin recheck — 2026-12-06

After the M-G and M-D receipt updates, the 14 destination paths listed under `direct_authored_copies` in `SOURCE.json` were rehashed from the current monolith working tree: **14/14 match** their declared destination hashes. `protocol-v1.md` also remains at its declared SHA-256 `b295259909c72a5c3473a117b4711af829b84949a60004ce21c963721b6d5c12`. This confirms handoff-byte integrity only; it does not resolve the manuscript's stale claims or citation review. No chapter or `SOURCE.json` was edited.

## Manuscript-impacting deltas

1. **Chapter 11 v0.3 is a November 2 snapshot.** Its §§11.4–11.5 say there is no verified product-facing Graph Explorer exhibit and that the feature-flagged walkthrough remains absent. The Dec 6 Lead board now records bounded GPD product interactions on FE `d8e1ec81` and deployed product graph behavior. Chapter 11 should be updated in the thesis owner's current copy to distinguish those new product observations from the separate study artifact; they do not establish the `graph_eval_v4_clean` served path, T-09, full T56/C5, substitution fit, safety, or user value.
2. **Chapter 14's milestone table is historical, not current.** It records total 19/25 and C5 5/5 complete. The active Lead board explicitly says the historical C5 summary and unexposed-test claim are not current and says the campaign register is stale/unreconciled. No current overall score can be safely substituted from this snapshot. The thesis copy needs an owner-approved current register/disposition before changing milestone wording.
3. **R38 remains narrowly bounded.** The 2026-11-24 reconciliation adopts the clean-graph structural subclaim but defers full live Explorer proof; it records that the four browser captures and `C5-G4-runtime-walkthrough.md` were not found in the checked paths. Do not cite it as complete runtime/demo evidence.

## Decision and remaining work

- Preserve the 2026-11-05 handoff chapters and `SOURCE.json` as historical byte-pinned copies; no chapter text, claim, score, or status was edited.
- Use this delta when updating the owner-held current thesis/report. Before milestone wording is changed, reconcile against the current accepted register and Lead decisions; the Lead board says the campaign register is stale/unreconciled.
- Treat the AI-service test hash as a CRLF working-copy pin for the stated historical commit; use the separately recorded current Git blob hash for current `main`.
- M-H remains active: this receipt identifies changed manuscript inputs and reproducibility gaps but does not update the thesis owner's current manuscript or close its citation review.
