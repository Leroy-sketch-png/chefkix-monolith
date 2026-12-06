# M-G crosswalk integrity reconciliation — 2026-12-06

## Scope and revision

- Repository: `chefkix-monolith`; checked at `996ae2b` plus the local changes recorded below.
- Compared the 45-row [`member-mg-shared-artifact-crosswalk-20261122.csv`](member-mg-shared-artifact-crosswalk-20261122.csv) against [`claims-register-r01-r45-v20.csv`](iron-chef-lead-member-handoff-20261105/claims/claims-register-r01-r45-v20.csv).
- Checked shared paths only within the monolith checkout. No private research roots were searched, no model/source rows or labels were read, and no claim was re-adjudicated.

## Results

1. **Status/outcome consistency:** 45/45 crosswalk `recorded_status` and `recorded_outcome` pairs match the corresponding v20 register rows. This confirms snapshot consistency only; it does not validate claim truth or make v20 current.
2. **Shared path availability:** all 36 populated artifact paths and all 7 populated tool paths in the crosswalk exist in this checkout (17 unique paths total). There are no missing populated shared paths. Nine artifact entries are explicitly `NO_EXACT_COPY_IN_HANDOFFS`; tool entries remain `NO_REFERENCE` or `NO_EXACT_COPY_IN_HANDOFFS` as recorded. These omissions are preserved, not filled with substitutes.
3. **Pinned hashes:** 43 populated artifact/tool references have a corresponding v20 hash. After normalizing the four R12/R13 working-tree files described below, all 43/43 SHA-256 checks match the v20 register pins.
4. **R12/R13 Windows checkout correction:** with `core.autocrlf=true`, these four files initially had CRLF working copies whose raw hashes differed from their v20 pins; LF-normalized bytes matched exactly. Added path-specific `text eol=lf` rules to the root `.gitattributes` and restored the four working files to their pinned LF bytes. Recheck result: 19/19 files listed in the R12/R13 handoff byte manifest now match their listed SHA-256 values as raw working-tree bytes.

| File restored to its pinned bytes | SHA-256 |
| --- | --- |
| `evidence/lead-shareable-claim-evidence-20261105/claims/r12-foodb-service-inventory-reproduction-20261021.json` | `14a3bf7f66a74e303f09d61d3329b0d308b077aa1916de33e5017bf74b6dbd2d` |
| `evidence/lead-shareable-claim-evidence-20261105/claims/r13-profile-pair-arithmetic-reproduction-20261021-v2.json` | `c63db935d919d5c87c3bbffe4aafb2a1ff476ef66a3a1d7a5db34d9c8d6482fa` |
| `evidence/lead-shareable-claim-evidence-20261105/tools/reproduce_foodb_service_inventory.py` | `77bde878ec1f8636ff3760ea5ab269b02dd08c5a7121838d4bc54bded803d029` |
| `evidence/lead-shareable-claim-evidence-20261105/tools/reproduce_foodb_profile_pair_arithmetic.py` | `bbf10b9f0f5aa3dfdf559fa61555973c90550c633673df56c337c5269bfa9006` |

## Evidence limits and remaining work

- The v20 register is identified by the Lead board as stale/unreconciled. This check does not promote any status or outcome.
- The v20 register's historical `ai/...` source paths are not all present at those paths in this monolith checkout; their absence here does not prove absence from an owner-held private workspace. No private workspace was inspected.
- This receipt verifies path availability, snapshot status/outcome consistency, and pinned bytes for the handoff. It does not complete M-G's citation-to-current-source review, verify every external citation, reproduce any research result, or replace the owner's current claims register.
- No claim row, score, protocol, label, or evidence ceiling was edited. No test or reproduction script was run.

## Files changed

- Root `.gitattributes`: added `text eol=lf` rules for the four exact-byte R12/R13 handoff files so Windows checkout does not rewrite their pinned LF bytes.
- Four working files listed above: line endings restored to the exact bytes identified by the existing byte manifest. Git blob content IDs are unchanged.

## Verification commands

- Imported the crosswalk and v20 CSVs; joined by R01–R45 claim ID.
- Checked every populated crosswalk path with `Test-Path`.
- Compared all populated crosswalk SHA pins with `Get-FileHash -Algorithm SHA256`.
- Parsed the existing 19-entry handoff byte manifest and rechecked each raw file SHA-256.
- `git diff --check` returned no whitespace errors for the current textual changes.
