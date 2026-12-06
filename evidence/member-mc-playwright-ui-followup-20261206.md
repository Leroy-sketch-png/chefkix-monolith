# M-C Playwright UI follow-up — 2026-12-06

## Scope and revision

- Frontend revision: `d8e1ec81` (`chefkix-fe`); monolith revision: `996ae2b`.
- Target: `tests/e2e/graph-explorer.spec.ts`, test `pinned one-food presence graph and Compare remain usable in Vietnamese`.
- The test stubs the product-search, composition, and authentication APIs. A passing run would establish the FE flow against its fixtures, not live authentication or backend artifact behavior.

## Runner and build result

- A local Chrome executable was available at `C:\Program Files\Google\Chrome\Application\chrome.exe`; the Playwright-managed browser cache was absent, so the test was configured to use that executable.
- Ran the production Next build with `NEXT_PUBLIC_GRAPH_EXPLORER_ENABLED=true` and telemetry disabled. Compilation succeeded in 49 seconds and Next proceeded through lint/type checking to page-data collection; all 62 static pages were generated.
- The build exited with code 1 while collecting build traces. Windows returned `EBUSY` copying `.next/server/edge-chunks/wasm_77d9faebf7af9e421806970ce10a58e9d83116d7.wasm` into `.next/standalone/.next/server/edge-chunks/`. The expected `.next/standalone/server.js` was not produced.
- Tried `next start -p 3200` as a local fallback. It printed `Ready in 3.4s` and warned that `next start` does not support this repository's `output: standalone` configuration. `Get-NetTCPConnection` showed no listener on port 3200, and a direct Node HTTP request to `127.0.0.1:3200` timed out.

## Playwright result

- Ran only the target test with `PLAYWRIGHT_BASE_URL=http://localhost:3200`, the explicit local Chrome path, and the Explorer flag enabled.
- Playwright selected both configured projects: `desktop-chromium` and `mobile-iphone`.
- Both failed before reaching the app: `page.goto('/explore/graph')` returned `net::ERR_CONNECTION_TIMED_OUT` for `http://localhost:3200/explore/graph`.
- The Playwright error contexts and traces were written under the frontend's ignored `test-results/e2e/` directory. These are diagnostic artifacts for a failed connection, not UI acceptance evidence.
- The FE checkout has no tracked or untracked source changes from this run. Existing FE Jest coverage (8/8) and TypeScript `--noEmit` remain passing from the separate M-C review.

## Disposition

The Graph Explorer UI E2E check is **not verified** because this runner did not produce a usable local server. Neither browser reached the page, so this result says nothing about product UI behavior and no application defect is inferred. M-C remains `CHƯA XÁC MINH`; a runner must complete the FE E2E flow, Java tests, and the separately required authenticated real-artifact API check with exact pins.
