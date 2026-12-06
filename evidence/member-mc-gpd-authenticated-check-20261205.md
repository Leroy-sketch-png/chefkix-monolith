# M-C / T395 GPD Product Explorer authenticated check

## Receipt status

- Run date: 2026-12-05 (Asia/Saigon); exact time was not recorded.
- Result: observed pass with scope limitations.
- Check type: authenticated, read-only browser verification of the current GPD Product Explorer.
- Route: https://desktop-buiavs5.tail3c6ec8.ts.net/explore/graph
- Deployment/source revision: not surfaced or recorded during the run.
- Credentials, cookies, access tokens, and authorization headers: intentionally omitted.

This is a supplemental receipt for the signed-in GPD check in the December 5 Member sync. It does not replace the older local-runtime receipt at evidence/member-mc-product-explorer-validation-20261125.md, whose authenticated local API/runtime binding remains a separate check.

## Pinned product source shown by the Explorer

- Source: FooDB 1.0
- Release: 2020-04-07
- Profile scope: selected top-255 profile subset; export-eligible Food-to-Compound links only
- License shown: CC BY-NC 4.0
- Manifest SHA-256: a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f
- Nodes SHA-256: ca26f6001a50c0ebe668019541fe392e6aee87cecd78c89b2429c3090ddbac94
- Edges SHA-256: d611e9effb7a0b2b7fd2d5bd9e09d78bb8822681d2955bb1f024cec39a8f403f

## Reproduction steps

1. Open the route above and sign in with an account that is authorized for the Explorer. Do not put credentials in this receipt.
2. Open the product comparison/search view. If the current build has Graph and Compare tabs, choose Compare.
3. Search for Apple and select the exact result. Confirm the displayed record is Apple, Food ID 105, canonical ID foodb:1.0:food-id:105.
4. Search for Butter and select the exact result, Food ID 667, canonical ID foodb:1.0:food-id:667.
5. Compare the selected records. Record the counts, displayed source/manifest, and any missingness warning.
6. In the same supported search flow, search for Ghee. Record the exact no-match message. Do not choose a similarly named food to force a comparison.

## Observed results

- Apple resolved to FooDB Food ID 105.
- Butter resolved to FooDB Food ID 667.
- The comparison displayed 86 shared compounds, 115 compounds listed only for Apple, and 0 listed only for Butter.
- The Explorer warned that the source export withheld additional known links for one or both foods, so the displayed overlap may be incomplete.
- For Ghee, the UI displayed: “No matching record in this selected subset. That does not mean the food is absent from FooDB.”
- The source, release, license, manifest, node hash, edge hash, and scope shown matched the pins recorded above.

This exercised the supported name-search no-match path, not a direct Food-ID composition request returning UNKNOWN_OR_OUT_OF_SCOPE.

## Acceptance boundary

This run verifies the signed-in UI path, displayed product-source pins, visible missingness disclosure, and bounded no-match behavior in the current GPD session. It is a product FooDB check, separate from the frozen evaluation graph.

This receipt does not establish complete FooDB coverage, ingredient-name-to-Food-ID mapping, substitution suitability, recipe-step correctness, nutrition equivalence, allergen safety, or an authenticated local browser-to-API/runtime binding. The comparison counts refer only to the returned subset and are not chemistry or substitution scores.

## Evidence not captured

- No screenshot, HAR, raw API response, HTTP status, deployment identifier, or frontend/monolith revision was saved.
- No recipe or account data was changed.
- The observations above are the recorded browser result; a rerun should capture a redacted screenshot of the source details and comparison warning, plus any visible deployment identifier, without recording credentials or tokens.

## Rerun checklist

On a rerun, record the date/time, browser and route, visible build/deployment identifier if available, selected Food IDs, exact comparison counts, source/manifest hashes, and the exact Ghee search message. Keep screenshots redacted and do not save session material. If a source hash or expected status differs, record the exact failure rather than treating the old result as current.