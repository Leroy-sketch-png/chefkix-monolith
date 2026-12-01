# Member continuation and regression validation — 2026-12-01

## Source boundary

- Monolith checkout: `30a57d213283f4e4d1cc620f0ec36b10c8b7fdee`.
- FE checkout: `c23e6bf4d1ca1dcbc4dc811fcb4f12cb5c55317f`, plus the local test changes described below. These results do not certify an unchanged remote commit or a newly published image.
- Publication follow-up: the two validated FE test changes were committed as `afd9213233cb29373074f9231a246172b56ae0fd` and pushed to `origin/main` on 2026-12-01. The local check results below cover those test changes; this publication does not itself establish a new successful CI run or deployed image.
- Lead's 2026-11-30 staging receipt identifies deployed FE `d16854717d2bf24ce575ce9e71cb7dc04b3eabf4` and OCI index `sha256:fa0087d477b881061ac06c9fe0e7902f25f25868a549612ba273a84fa31a61e3`. It is an ancestor of the current FE checkout. Deployment and local validation are different revisions.

## Changes made

1. Replaced the stale literal-source assertion in FE `src/lib/__tests__/next-build-output-contract.test.ts` with checks that import the actual exported Next configuration in fresh Node processes. Five cases cover development, development preview, production with/without the preview flag, and test mode. Production must retain `.next` and standalone output; preview uses `.next-preview` and its own TypeScript config only in development. All three generated output directories must be ignored by Git.
2. Added a fixture setup in `tests/e2e/mobile-phone-moments.spec.ts` that models unavailable service-worker support. Playwright's `serviceWorkers: block` can leave Workbox with an undefined registration. The initial production fixture run surfaced `TypeError: Cannot read properties of undefined (reading 'waiting')`. Removing the service-worker API in these isolated browser fixtures prevents registration without suppressing page-error assertions or enabling real API traffic. This is fixture isolation, not a production Workbox fix or PWA/offline acceptance.

## Recorded checks

| Check | Result and boundary |
| --- | --- |
| Initial FE full Jest | Reproduced one stale config assertion failure; 1,308 passed, 1 skipped. |
| Updated config test | 7/7 passed, including imports of the real exported config. |
| Final FE full Jest | 291 suites passed, 1 skipped; 1,313 tests passed, 1 skipped; 0 failures. `npm test -- --runInBand --json --outputFile=tmp/member-validation-20261201/jest-final-results.json`. |
| FE lint | Passed before and after the config-test change. |
| FE TypeScript | Final `npm run typecheck` passed. An intermediate run caught a widened `string` type for `NODE_ENV` in the new test matrix; the matrix now uses `as const`. The seven affected tests were rerun and passed after this type-only correction; production build also performs its type check. |
| Default production standalone build | Passed after retrying outside the restricted sandbox. The first attempt hit Windows `EPERM` creating `.next/types/app/api/v1`. |
| CI auth-return browser case | Passed on local production standalone, mobile-iphone, installed Chrome. Synthetic sign-in returns to the intended recipe without starting a cook. |
| Graph-enabled standalone build and final browser journeys | Passed production build with both `NEXT_PUBLIC_GRAPH_EXPLORER_ENABLED=true` and `NEXT_PUBLIC_GRAPH_EVIDENCE_ENABLED=true`; all 62 static pages generated. After standalone asset preparation, **14/14 browser cases passed, 0 skipped**, across desktop-chromium and mobile-iphone (Chromium emulation, installed Chrome executable). This covers comparison provenance/control reachability, signed-out recipe intent, sign-in return, signup/verification return, preview hardware/session guards, step/timer recovery and constrained recipe layout. This is synthetic API-fixture coverage, not physical-iPhone or staged-serving proof. |
| Monolith affected suites, including real FooDB artifact | 20/20 passed, 0 skipped: `KnowledgeGraphControllerTest` 3, `KnowledgeGraphServiceTest` 12, `FoodbProductGraphServiceTest` 5. Run with `-Dchefkix.productGraph.realArtifactTest=true`; no running application/database is implied. |

Monolith command (JDK 21, cached Maven 3.9.11, offline dependencies): `mvn -o -B -pl culinary -am -Dtest=KnowledgeGraphServiceTest,KnowledgeGraphControllerTest,FoodbProductGraphServiceTest -Dsurefire.failIfNoSpecifiedTests=false -Dchefkix.productGraph.realArtifactTest=true test`.

Final browser command: after the graph-enabled `npm run build` and `node scripts/prepare-standalone-e2e.mjs`, run `npx playwright test tests/e2e/mobile-phone-moments.spec.ts tests/e2e/mobile-recipe-detail-responsive.spec.ts --config=playwright.e2e.config.ts --output=test-results/member-final`. The existing config started and stopped its own local standalone server at port 3200. `PLAYWRIGHT_EXECUTABLE_PATH` selected the installed Chrome executable. Final output is in `tmp/member-validation-20261201/e2e-final.log`; fixture screenshots are under `test-results/member-final/`. Final Prettier and Git whitespace checks passed for both changed FE files.

The first sandboxed JVM run stalled at agent initialization and was stopped by its exact process tree; its incomplete reports were not counted. The successful run is recorded in `tmp/member-validation-20261201/monolith-retry.log` and current Surefire reports. FE local logs/results are in its `tmp/member-validation-20261201/`; those ignored machine outputs are not a remotely fetchable evidence package.

The skipped suite is `capturedGraphEvidenceRefusal.test.tsx`: it requires `GRAPH_EVIDENCE_CAPTURED_RESPONSE` pointing to exact historical capture bytes matching one of its two admitted hashes. The named `ai/out/T361` capture directory was absent in all three application checkouts inspected. No replacement response was fabricated. The initial graph-disabled browser run was stopped after identifying the build-flag mismatch and the Workbox fixture error; it is not counted as a passing run.

Final working-tree file SHA-256 pins (local bytes):

- `src/lib/__tests__/next-build-output-contract.test.ts`: `ad16096bc8a4f069c2df81489c474ce82e957e11e9dd39bff7c9f76db418e2d0`.
- `tests/e2e/mobile-phone-moments.spec.ts`: `fcc67dc672e4b300dd1e162ba8007b6bcdef02accaf1421c4cc7c5335380803d`.

## Current CI and staging

- Public GitHub API inspection of [FE run 46622704415](https://github.com/Leroy-sketch-png/chefkix-fe/actions/runs/46622704415) for the exact FE checkout reports **failure** at Test; lint/typecheck succeeded. Build, browser checks and staging publish were skipped. Detailed job-log retrieval returned HTTP 403. The local failing config test was reproduced and fixed; no assertion is made that it was CI's only failure. No new remote CI success is claimed.
- Browser navigation to the canonical staging `/explore/graph` rendered **Sign in to compare two foods**. This verifies reachable guest UI only. No authorized signed-in session was available in the connected browser, so Member did not perform the Food 105 or unknown-ID authenticated consumer checks.
- Lead's deployed FE identity and dated product/evaluation graph pin receipts are now available. Do not keep asking for these as if absent, and do not treat the older singleton packet's temporary tunnel as the canonical route.

## Remaining finish conditions

1. Existing account/session owner signs in on the canonical staging route. Member then performs read-only Food 105 search/detail and unknown-ID refusal, records exact manifest/node/edge hashes, scope and export-filter counts, and records which read requests were made. No credential transfer is needed. A GET-only check does not prove database-wide non-mutation.
2. Bind the deployed monolith JAR bytes to an actual source revision; image/JAR hashes alone do not establish source provenance. Preserve separate product manifest `a187fe10…` and evaluation manifest `ade85c33…`.
3. M-B still needs the authoritative, private, deterministic `kg_ingredients` identity snapshot with source/release metadata and hash, followed by the reviewed exact Food ID → canonicalName bridge. The butter use-tag change and repository seed catalog do not supply this snapshot or source-backed substitution evidence.
4. T54 real parent manifests/map/role bytes and C4's actual integrated final-label/identity inputs retain their existing gates. No live provider job, spend, source transfer or research acceptance occurred.
5. Preserve the 2026-11-29 withdrawal of the midterm clip upload/rehearsal request. Historical owner-table wording does not revive it. T395/T56/C5 and physical-device acceptance remain open until their actual evidence exists.
6. For the optional historical response replay, its artifact owner supplies the original admitted capture and private locator/hash; then run the existing captured-refusal test. Its absence does not justify changing the accepted hash or inventing a fixture.
