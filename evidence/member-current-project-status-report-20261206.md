# Current research-project status report — 2026-12-06

## Checkout baseline and scope

This report consolidates the current Member/Lead boards and dated receipts for the three authorized application repositories only.

| Repository | HEAD checked | Worktree note |
| --- | --- | --- |
| `chefkix-monolith` | `853e8f8` | M-01 local-browser receipt update is local. |
| `chefkix-ai-service` | `61f3727` | M-01 identity contract is committed; no follow-up edit in this checkpoint. |
| `chefkix-fe` | `f474e264` | M-01 type-narrowing fix and async test cleanup are local. |

This checkpoint adds the M-01 exact-ID product-graph explanation path and its fixture-focused regression coverage. It does not add a name-to-ID resolver or change any scientific claim. No private labels/rows, Kaggle storage, or external source was accessed. No GISMo run, paid call, or GPU use occurred. See the receipt below for test limits.

## Lane ledger

| Lane | Current status | Verified work and receipt | Remaining item / next owner action |
| --- | --- | --- | --- |
| **M-A — USDA scope** | Member proposal delivered; Lead review pending (`ĐANG LÀM`) | Documentation-only replacement scope proposal and boundary receipt: [proposal](member-ma-usda-replacement-scope-proposal-20261206.md), [receipt](member-ma-usda-replacement-scope-receipt-20261206.md). Based on existing source documentation and Git-tree metadata; no USDA payload rows were opened for this proposal. | Lead reviews the proposed scope/method. No source admission or nutrient processing before written disposition. |
| **M-B — identity bridge** | `CHỜ` | No authoritative GPD `kg_ingredients` snapshot, revision/hash, or permitted identity-only locator has been supplied. | Lead identifies the custodian and authoritative source. The 25-row seed and name-only matching remain disallowed substitutes. |
| **M-C — product/runtime** | `CHƯA XÁC MINH` (partial live check; M-01 in progress) | Static contract/security/source-pin checks remain recorded. The authenticated deployed and local Explorers compared Butter/Coconut oil IDs **667/973**, with 17 shared listed compounds. M-01 now has a typed exact-ID contract, fail-closed explanation consumer, and fixed-ID fixture; see the [M-01 receipt](member-m01-product-graph-explanation-20261206.md). | AI regression suites pass **57 tests** (2 upstream warnings); FE M-01 regressions pass **21/21** and TypeScript passes. Local monolith is now configured with the pinned product graph and original FooDB archive in read-only mounts; authenticated Graph Explorer returned the exact 17/69/0 comparison and caveats. Router review confirms LLM output cannot assign graph IDs; without a trusted ID for an actual proposal, suggestions remain unresolved. Java tests and live missing/wrong-pin refusal remain open. |
| **M-D — saved outputs** | `CHƯA XÁC MINH` | Availability receipt records that the prescribed directory and all four exact GISMo/lookup JSONLs are absent from the three checkouts: [availability receipt](member-md-saved-output-availability-20261206.md). The reported `en-core-web-lg==2.2.5` pin is absent from the tracked dependency manifests/config in these repos: [Kaggle installer triage](member-md-kaggle-installer-triage-20261206.md). | Owner provides the exact saved files or a recovery disposition, plus current resource/authorization state. The Kaggle environment cell/YAML is still needed to locate its pin. Do not recreate the environment or rerun GISMo before the M-D gates clear. |
| **M-E — upload/T56 QA** | `CHƯA XÁC MINH` | No incident-specific sanitized trace or request ID was found in the three repos: [correlation receipt](member-me-upload-500-correlation-check-20261206.md). | Operator supplies an existing sanitized trace. Do not replay the upload; failure cause and integrated QA remain unobserved. |
| **M-F — Vietnamese pilot** | Member intake `ĐÃ KIỂM (bounded)`; Lead decision `CHỜ` | Bounded intake artifact is [L40 intake](member-mf-l40-bun-nuoc-tuong-intake-20261124.md). | Lead decides admit/hold/reject after target/use, region, context, and qualified native-review fit are documented. No reacquisition. |
| **M-G — evidence register** | `LÀM NGAY` (bounded passes returned; reconciliation open) | Integrity receipt: 45/45 v20 status/outcome pairs, 43/43 populated path/hash pins, and 19/19 handoff byte-manifest pins: [integrity receipt](member-mg-crosswalk-integrity-reconciliation-20261206.md). Current recheck of the 22-path citation index: five literal paths present, 17 absent; pinned aliases and the R39/R40 receipt limits are itemized in the [citation delta](member-mg-citation-current-path-delta-20261206.md). | Current owner register, missing primary artifacts, and citation-to-current-source review remain open. Three R39/R40 receipts do not recover the original Round-0 package; no claim status/outcome changed. |
| **M-H — manuscript/reproducibility** | `LÀM NGAY` (bounded delta returned; owner reconciliation open) | [M-H delta](member-mh-manuscript-reproducibility-delta-20261206.md) records 14/14 chapter destination pins, historical AI-test CRLF pin resolution, later mapped-document revisions, and stale Chapter 11/14 statements. A current recheck confirms 14/14 `SOURCE.json` destinations and the Protocol v1 pin. | Thesis owner reconciles Chapter 11/14 wording against the current accepted register/manuscript. Historical chapters and `SOURCE.json` remain unchanged. |
| **M-I — protected C1/C3 package** | `CHƯA XÁC MINH` | No current protected-source receipt plus permitted private locator/hash is present in the shared handoff. No package or label access was performed. | Lead verifies the current receipt/locator first. If absent, leave the package unverified and stop before label access. If present, prepare the hash-bound overlap/exposure manifest for review before scoring. |

## Immediate dependency order

1. Lead reviews M-A and supplies the M-B custodian/source decision; Lead verifies whether the M-I protected-source receipt and permitted locator/hash exist.
2. Lead selects a Java-capable M-C runner. Run the corrected service pin test and the application filter-chain test, then separately verify authenticated real-artifact responses and missing/wrong-pin refusal. The FE tests already pass locally.
3. Owner supplies M-D's exact saved outputs or recovery disposition and current resource gate. Supply the Kaggle environment cell/YAML separately before changing its dependency source.
4. Operator supplies the existing sanitized M-E trace; Lead makes the M-F pilot decision.
5. Member continues M-G citations/register reconciliation and M-H manuscript delta only against current owner-authoritative materials.

## Verification boundary

`git diff --check` passed on the prior local textual changes. M-01 FE tests and TypeScript pass. The authenticated local real-artifact/API comparison now passes for the fixed 667/973 pair. Maven/Java tests did not start; live missing/wrong-pin refusal, a trusted ID for an actual AI proposal, saved-output files, and several owner decisions/sources remain outstanding. This is a checkpoint report, not project completion or scientific acceptance.

## M-C UI E2E follow-up — 2026-12-06

The Graph Explorer Playwright case was attempted in desktop and mobile projects. The production FE build compiled and generated 62 static pages, then failed during standalone trace copying with Windows `EBUSY`. The fallback `next start` emitted a ready message but no reachable local listener was available; both browser navigations timed out before reaching the page. See the [M-C Playwright receipt](member-mc-playwright-ui-followup-20261206.md). A later authenticated check on the deployed site did reach the real pinned search/comparison path for Butter and Coconut oil; see the [live ID-join receipt](member-mc-live-product-graph-id-join-receipt-20261206.md). Local API access, Java tests, and live missing/wrong-pin refusal are still outstanding; M-C remains partial and is not accepted as complete.

## M-01 first integration increment — 2026-12-06

Added `productGraphIdentity` to the AI response with unresolved as the safe default; router review confirms LLM output cannot set it. The FE explanation consumer requests pinned compositions only for two distinct trusted IDs and compares by source Compound ID. The Butter 667/Coconut oil 973 positive case has now been verified in the authenticated local Graph Explorer against the pinned graph and original FooDB archive mounted read-only: 17 shared listed compounds, 69 Butter-only, 0 Coconut-oil-only, with an incomplete-export warning. This remains a fixed-pair fixture, not an observed AI proposal. AI regression suites passed 57 tests (2 upstream warnings); FE M-01 regressions passed 21/21 and TypeScript passed. See the [M-01 receipt](member-m01-product-graph-explanation-20261206.md). M-01 remains `ĐANG LÀM`; the remaining gate is a trusted ID binding for an actual AI proposal and observing the FE consumer render that proposal's evidence. A pair-specific reviewed mapping is enough; a catalog-wide identity snapshot is not required.
