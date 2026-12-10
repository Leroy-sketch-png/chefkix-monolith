# LEAD — Cook Now fixed-payload paired result (2026-12-11)

## Execution

Reproduced from the frozen protocol and nine-row case manifest:

- Monolith case/protocol base: `126447b54946a0530b0fe719419bcb82758d3d52`.
- AI route: clean `origin/main` `662036e3e900a9155b542d0137b25aae0dbfcb54`.
- Case-manifest SHA-256: `7E1C7A57B3D0BF5E0642D011A487B158F7D0611456A02444FF2B7E706F284059`.
- Recipe response hashes: Mushroom Risotto `280CE73EE737346A96A3A6E08FEB1E899956817E3EE55C8FFEAB1CEB968EF7CA`; Banana Bread `EC70037AB99A5894228B74EE04BD03637E5461D8B8C935AED486AEBF49BCAB00`.
- Command: `python tools/research/run_cooknow_paired_fixed_payload.py --ai-root <clean-AI-checkout-at-662036e3e900a9155b542d0137b25aae0dbfcb54>`.
- The script ran the real `/api/v1/suggest_substitutions` FastAPI route for both arms. Its provider HTTP boundary used `httpx.MockTransport`, required the pinned free-model string and `allow_fallbacks=false`, and returned the identical frozen per-case payload to both arms. No model/provider request escaped the process; no FE proxy, signed-in app, database, save, or participant path was exercised.

## Results

Denominator: 9 fixed purposive case rows, 18 paired route requests, 18 mocked upstream requests. No unattempted rows.

| Outcome | Plain | Cook Now |
|---|---:|---:|
| Candidate returns | 7 | 4 |
| Mechanical candidate withholds | 0 | 3 |
| Fixed empty-response abstentions | 1 | 1 |
| Invalid-response failures (HTTP 502) | 1 | 1 |

Cook Now retained the same fixed candidates in C01, C02, C04 and C05. It withheld C03 for a step span absent from the active step, C06 because the candidate was absent from the cook-confirmed pantry, and C07 because the fixed candidate lacked an exact span. C08 remained an empty-response abstention, not a failure. C09 failed in both arms on the deliberately malformed envelope. C01 is a synthetic FE fixture and is excluded from positive AI/product evidence.

The intervention is demonstrably a mechanical pantry/name and literal-step-span gate in this run. It did **not** establish whether any AI candidate was a good or bad culinary action: the five other returned candidate cases include source-unknown or synthetic content, and no independent suitability labels were part of this frozen frame. The route retained unknown pair/job candidates in the Risotto toast and finish steps (C04/C05) because both the supplied name and span matched; this is not evidence that Ghee is suitable there. One missing-span candidate was withheld (C07), but its actual suitability is unknown, so this is only a potential over-withhold, not a measured useful loss.

## Overlap with prior evidence

This result is not represented as new evidence for already-covered controls. AI PR #34 (`a0c279188d52aa797adcb182128cd0c97dd38e96`, now an ancestor of pinned AI main) already paired plain and Cook Now for wrong-step, out-of-pantry, and literal-span/in-pantry controls; C02/C03/C06 are analogous recipe-specific rows, not novel guard behavior. The pinned AI tests also cover empty abstention and malformed-output failure; C08/C09 confirm the paired runner preserves those states, not a new defect. C01 reuses the synthetic Cacio e Pepe FE fixture and is not catalog proof. C04/C05 reuse the Risotto source boundary in the Dec 10 receipt. The only additional boundary probe is C07's missing-span candidate; since its suitability is unknown, it establishes neither a useful-loss rate nor an over-withhold error.

**Adjudicated source-backed AI candidates: 0.** Therefore wrong actions prevented, useful guidance kept/lost/added, and user benefit are not estimable. The observed three candidate removals are guard-trigger counts, not confirmed errors prevented. No improvement over the plain candidate-list baseline is demonstrated; no fresh-model comparison was made.

## Staging and product-renderer boundary

Read-only staging checks succeeded anonymously: `/welcome` rendered; public catalog GET returned Banana Bread and Mushroom Risotto records. `ops.py status` reported 13 running containers and no service issues at its captured status time. Public recipe view offered Sign In / Guest Mode. There was no already-authenticated authorized QA session available in the browser, so Cook Now could not be tested through the signed-in FE→proxy→AI route without crossing the documented gate. No sign-in attempt, suggestion request, save, profile mutation, or recipe write was made. This is the exact blocker; Docker availability is not.

The existing FE replay/browser evidence is separate and not counted here: it uses mocked FE/API fixtures and does not render these nine paired AI-route responses. No same-payload Cook Now browser result is claimed.

## Interpretation and next gate

This is a deterministic endpoint conformance slice only. It does not meet the signed proposal's integrated product or stratified-evaluation deliverables, and does not close any C1–C5 outcome. The signed original proposal SHA-256 is `961159F1314740E6557625D3F35CBC2BDFE6641FA33BF2CD5E173A13E042B26E`. The highest-value follow-up for this particular boundary is an already-authorized signed-in staging session plus independently adjudicated, recipe-specific candidate/action labels; without those, the route cannot be credited for culinary usefulness or errors prevented. No source code, deployment, account, profile, participant, H4, BB-01, or M-02 state was changed.
