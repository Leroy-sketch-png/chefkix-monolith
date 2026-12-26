# M-02 member acceptance handoff, 26 December 2026

## Latest deployed web recheck

M-02 remains open. The [latest authenticated browser run](live-recheck-20261226/README.md) used seven existing photos. Three had a visible sourced result, two also had a matching YOLO box, and none met 3,000 ms. The title timing excludes confirmation wait; source visibility was checked separately. Four read-only graph controls passed with explicit constraints. The deployed revision was not attested.

A [subsequent run](live-recheck-20261226/source-timing-summary.json) timed the title and matching source visible in the same frame. The two matching YOLO results, garlic and potato, took 9,788 ms and 8,125 ms excluding confirmation wait.

## Combined candidate integration

M-02 remains open. The [combined local test](candidate-integration-20261226/README.md) ran the AI, backend and frontend PR candidates together. Five of seven photo flows passed with observed source and target records, and two withholding controls passed. Rice lacked a matching YOLO box and garlic did not offer direct confirmation within the test timeout. Private vision was disabled for browser testing. The separate missing-reference probe withheld the result as expected. These results do not attest the deployed web revision or production latency.

## Expanded existing-photo evaluation

M-02 remains open. The [expanded test and live receipt](full-test-split-20261226/README.md) cover 116 filtered test-split images and 16 browser uploads across 13 classes. Nine uploads returned a matching YOLO box, seven also showed a source and cleared on unconfirmation. The nine visible results had a median machine time of 8,561 ms, with none under 3,000 ms. Existing annotations were not independently reviewed and training overlap is unknown. No fresh cohort was collected.

## Latest web check and source layout

M-02 remains open. The [latest browser receipt](live-profile-refresh-20261226/README.md) records visible titles for all three chicken and rice runs. None met 3 seconds. Rice still lacked a matching YOLO box in all three responses. Corrected link-fragment hit testing found the sources visible in all six runs. The earlier bounding-box test could misclassify wrapped links. The saved-allergy test withheld suggestions and restored the test profile.

The [FE source placement fix](https://github.com/Leroy-sketch-png/chefkix-fe/pull/105) passed 23 related tests and TypeScript checking. It has not been deployed. The receipt also separates live detection-stage timings from local experiments.

## Additional rice and dataset diagnostic

[Four existing rice images](roboflow-existing-20261226/README.md) were checked on the deployed web. Three returned rice and one had a matching YOLO box. All three displayed graph panels cleared on unconfirmation. The three title timings were approximately 8 seconds after subtracting confirmation wait. The local, selected Roboflow sample covers 14 classes with unreviewed labels and unknown checkpoint overlap. It cannot establish generalization or satisfy the fresh cohort protocol.

## Latest web recheck with existing photos

**M-02 remains open.** The [new receipt](post-image-existing-photos-20261226/README.md) records 16 licensed existing photos across six classes. Thirteen had a matching YOLO box, all 16 cleared on unconfirmation, and nine showed both the title and source link in the viewport. Median time to the card title was 6,579 ms after subtracting confirmation wait. None met 3,000 ms. The historical rice image still lacked a matching YOLO box in all three runs.

All 24 explicit allergen-constrained requests withheld candidates. The existing thumbnails do not meet the fresh, independently reviewed cohort protocol. The [backend source proposal](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70) now restricts the lemon-juice source to explicit lemon-juice requests. The proposed AI optimization still needs deployment and live measurement.

## Latest authenticated web recheck

The [26 December UI and API receipt](web-session-20261226/README.md) records three runs each for historical chicken, rice and lemon photos on the deployed scan page. Chicken and rice displayed pair sources in all six runs. Lemon displayed graph links without pair sources. Separate authenticated API replays found matching YOLO boxes for chicken and lemon, but none for rice. Only chicken satisfied both observed conditions. Median UI times were 6,087 ms, 6,844 ms and 9,397 ms respectively, with 1/9 runs below 3 seconds. These browser-tool measurements lack deployed revision attestation or same-request API correlation. The soy test withheld one option and the saved test preference was restored and rechecked. A manual butter lookup still listed Ghee without an exact FooDB mapping or pair source. **M-02 remains open.**

## Additional source and latency proposals

[Backend PR 70](https://github.com/Leroy-sketch-png/chefkix-monolith/pull/70) adds eight narrowly bound source notes on top of #68 and #69. The earlier 41/41 projection counted source notes on a snapshot. It does not establish eligible recommendations. In particular, lemon-juice evidence is withheld for whole lemon, and the ginger–galangal example applies to one Thai-style curry. Recount after integration using actual requests and the frontend gate.

[AI PR 45](https://github.com/Leroy-sketch-png/chefkix-ai-service/pull/45) overlaps the private proposal with YOLO, on top of #44. Its [local benchmark](https://github.com/Leroy-sketch-png/chefkix-ai-service/tree/member/m02-overlap-detector-proposal-20261226/docs/m02-detector-prefetch-20261226) used real local YOLO and pinned image embeddings, a synthetic reference bank and a simulated two-second proposal. Three paired runs per historical image preserved identity and boxes in all nine pairs. Median times were 4,266 → 3,060 ms for chicken, 4,124 → 3,442 ms for rice and 4,416 → 3,189 ms for lemon. These are local scheduling results. The private model, production latency and three-second target remain unverified.

The earlier browser session required sign-in. The later authenticated recheck above produced new observations. The collection workstation still had no images to review. LEAD must verify the deployed revision and review the remaining proposals before final acceptance. M-02 remains open.

## Latest deployed-browser check

M-02 remains open. The authenticated deployed scan now produced visible graph cards for historical chicken and rice images. Unchecking rice removed its cards. A soy-profile test withheld an option, and the test profile was restored. A manual canned-tomato lookup showed no substitution link.

The live UI still displayed Ghee after correcting a tofu detection to butter, with no exact FooDB mapping and no visible pair-specific source. Rice cards also did not display pair-specific sources in the observed runs. The UI did not establish YOLO lineage or the deployed revision. Do not treat these cards as fully accepted source-backed suggestions.

Three viewport-checked runs per image gave median observed times of 6,293 ms for chicken and 2,246 ms for rice after subtracting the entire automated confirmation action. The browser automation introduces overhead and may overlap application work. The measurement checks candidate-title intersection, not full source-card visibility. See the [detailed Vietnamese report](web-acceptance-20261226/README.md), screenshots and JSON receipts in the same directory.

The FE PR includes an additional end-to-end regression for the corrected butter case. LEAD should verify deployed revisions, integrate the relevant changes and repeat the checks. A fresh independently reviewed cohort is still missing.

## Earlier checks

## Status

M-02 remains open. In the earlier checks below, the deployed browser did not complete the photo flow. The changes in this pull request were tested locally and were not deployed by MEMBER.

## Deployed web

Historical chicken and rice images each produced “Unable to connect to the server. Please try again later.” before confirmation. A manual chicken graph lookup also displayed a connection error. This separates the observed graph error from photo detection, but does not identify the server-side cause. No HTTP status, server trace or deployed revision was available. No visible suggestion latency, allergy outcome or unconfirmation outcome could be measured in this run.

## Isolated local acceptance

A production frontend container ran with the actual local detector, backend and MongoDB on an isolated Docker network. Test authentication and historical images were used. The browser measured the first card in the viewport, including automated scrolling. Confirmation wait is reported separately.

| Image | Scan to visible | Confirmation wait | Active time |
| --- | ---: | ---: | ---: |
| Chicken | 3,089 ms | 48 ms | 3,041 ms |
| Rice | 1,158 ms | 48 ms | 1,110 ms |

Each image had one measured run. Chicken exceeded the 3,000 ms target. Both produced source-backed cards locally. Unconfirmation cleared the cards. A saved soy-allergy profile withheld candidates. When the butter label was corrected, the backend returned three candidates without usable sources and the frontend rendered zero cards. These checks do not establish clinical safety or production latency.

The read-only runtime check passed locally. AI liveness returned 200, missing authentication returned 401, an authenticated empty image returned 400, and the backend graph read returned 200. Unauthenticated frontend detector and graph requests returned 401. This verifies routing and authentication boundaries only.

Frontend targeted tests passed 125 cases and type checking and production build succeeded. Backend tests passed 1,066 cases with 19 skipped. AI tests passed 64 cases. The staging configuration suite passed 5 cases, including 3 for M-02, and the runtime helper passed 3 cases.

## Repeated local timing

A second isolated run repeated the same historical chicken and rice images five times each, alternating order. Together with the first run, the active times were 3,041, 2,861, 1,264, 1,212, 1,130 and 1,127 ms for chicken, and 1,110, 1,064, 1,037, 971, 960 and 963 ms for rice. Five of six chicken runs and six of six rice runs were below 3,000 ms. All twelve runs displayed source-backed cards. The median was 1,238 ms for chicken and 1,004 ms for rice.

These are repeated measurements of two images on one local setup. They do not establish performance on the deployed site or on a fresh cohort. Automated scrolling is included and confirmation wait is excluded.

The detector runs YOLO and a single-subject grain check. A separate direct check of the historical rice image returned the dry-grain evidence label. That label is not a YOLO bounding-box prediction. The browser timing receipts did not record the detection identifier for every run.

The [sanitized outcome summary](ui-outcome-summary.json) accounts for 14 local attempts across the two browser runs. Twelve showed a substitute, two withheld candidates, and none recorded no suggestion, a request error or a timeout. Eleven of the twelve visible results were under 3,000 ms. This summary describes the recorded UI observations and does not score the frozen 30-class cohort.

The summary tool accepts local browser audit receipts and preserves assertion failures separately. Run its unit tests with `python3 -m unittest discover -s tools -p 'test_m02_ui_acceptance_summary.py' -v`. The original browser receipts remain in the member handoff.

## Remaining work

- LEAD should verify the running revisions and environment, run the infrastructure diagnostic, inspect server logs for the web error, and decide whether to deploy the changes. The version-controlled staging Compose file lacked the explicit detector URL. The November handoff in `MASTER_HANDOFF.md` section 6.2 reported that the URL was present on GPD at that time. A host environment file may already supply it, so this is not a confirmed production root cause.
- MEMBER should repeat the authenticated photo flow on the deployed site after deployment, including correction, unconfirmation, allergy profiles, missing evidence and self-substitution. Measure through the first visible card and exclude confirmation wait.
- Collect and independently review a fresh, consented photo cohort under the approved 10 December protocol. Historical images and synthetic tool checks do not satisfy this gate. No fresh cohort or independent reviews were available for this run.
- User survey results and physical-device timing are still unavailable. Record these gaps before closing M-02.

Full local receipts and marked screenshots are retained in the member handoff package. They are not included here.

## Authentication diagnostic follow-up

The latest signed-in browser recheck still stopped before confirmation for both historical images. A separate manual chicken graph lookup also failed. No deployed HTTP status, revision or server trace was captured. See `web-recheck-auth-probe-20261226.json`.

The infrastructure PR now probes the backend authentication endpoint and both frontend routes using a deliberately invalid, non-user bearer value. In the isolated local runtime all three returned 401. This checks rejection and the authentication dependency. It does not validate a signed-in request or prove the deployed issue is fixed. See `container-runtime-auth-diagnostic.json`.

## Detection source recorded per run

Two further isolated browser runs recorded the selected detection identifier and bounding box. Chicken was a YOLO box and displayed a sourced tofu suggestion. Rice used the semantic grain check and displayed a sourced cauliflower rice suggestion. Both cleared after unconfirmation. The application measured 2,826 ms and 1,189 ms to the first visible card after excluding 61 ms and 67 ms of confirmation wait, respectively. Independent browser timings were 2,936 ms and 1,282 ms after excluding 66 ms and 73 ms. These are single runs on historical images, not deployed measurements. See `container-browser-lineage.json`.

## Concurrent session refresh regression

Another signed-in web check still stopped before confirmation for both historical chicken and rice images with the generic connection message. No deployed HTTP status, trace or revision was captured. No card latency or post-confirmation gate was measured in that check.

A separate local regression reproduced a frontend defect. The refresh cooldown was checked before the in-flight queue, so a concurrent caller could fail before the first refresh completed. The frontend change joins the in-flight refresh first and retains the cooldown for new attempts. It also distinguishes refresh failures from a changed session in the user message. The tests cover concurrent scans, network failure without logout, an explicitly rejected refresh and a session change before image submission. This is a verified local defect. Its role in the deployed failure remains unverified.

Frontend commit `ac39bd15` passed the full local Jest run with 2,278 tests passed, 21 skipped and no failures. Type checking and the production build also passed. An initial run disabled event tracking and failed four event-tracking tests. The successful rerun enabled tracking in the test environment. See `fe-auth-recheck.json`.

FE PR CI run [631](https://github.com/Leroy-sketch-png/chefkix-fe/actions/runs/51860732722) completed successfully for this commit. The staging-image publication job was skipped. See `fe-ci-refresh-20261226.json`.

The production container built from that commit passed four isolated browser cases. Chicken and rice displayed sourced cards and cleared them after unconfirmation. Application active times were 2,643 ms and 1,163 ms, excluding confirmation waits of 58 ms and 45 ms. Independent viewport timings were 2,737 ms and 1,256 ms. The soy-allergy profile withheld all cards. Correcting the butter label produced three candidates without usable sources and rendered no cards. These are single runs on historical local images. See `container-browser-refresh.json`, `container-refresh-build-receipt.json` and `container-runtime-refresh-diagnostic.json`.

LEAD should integrate the frontend PR, check the deployed revision and inspect the authenticated request and server logs if the site still fails. MEMBER must then repeat the visible-card, allergy, unconfirmation and missing-evidence checks on the deployed site. M-02 remains open.
