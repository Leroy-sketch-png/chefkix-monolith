# M-C product API static contract review — 2026-12-06

## Scope and baseline

- Monolith `996ae2b`; frontend `d8e1ec81`.
- Reviewed the product graph controller/service, application security/context-path configuration, existing Java tests, and FE API client/tests.
- This is static source and test review. No endpoint was started and no successful API/runtime result is claimed.

## Contract found in source

- `application/src/main/resources/application.yml` sets servlet context path `/api/v1`; `FoodbProductGraphController` maps `/knowledge/product/foods` and `/knowledge/product/foods/{foodId}/compounds`. The FE `API_PREFIX` is also `/api/v1`, so the client and monolith source compose to the same paths.
- The controller has class-level `@PreAuthorize("isAuthenticated()")`; `SecurityConfig` enables method security and the product routes are in the protected product knowledge namespace.
- `FoodbProductGraphService` pins the production manifest to `a187fe108dc2e716169344f3cb120c881a8e481b923351acfd49881cf5a6a01f`. Before loading it checks the configured pin against that required value, then checks manifest bytes, output hashes, and the source archive hash. Unknown Food IDs return `UNKNOWN_OR_OUT_OF_SCOPE`; absent eligible relations remain explicitly unknown.
- The FE client checks manifest/node/edge pins and validates unknown/missing response consistency. Its focused Jest file covers the product search path and composition status handling.

## Test gaps found and source changes

1. The previous service test named “wrong manifest pin” constructed the service with the same all-zero value as both the required and configured pin. It therefore did not test a wrong configured pin against the production required value. The test now uses the production constructor for both a missing pin and an all-zero configured pin, while retaining the changed-output-bytes check.
2. The existing controller test uses standalone MockMvc and only checks the reverse endpoint; it does not traverse the application security filter chain or exercise the two M-C product routes. Added `FoodbProductGraphEndpointAuthenticationTest` under the application module. Its test source sends anonymous and synthetic-authenticated requests to both product search and composition routes through the actual configured filter chain. Anonymous requests expect 401; authenticated requests against the deliberately disabled graph expect the controller's fail-closed 503 response.
3. The FE Jest test already covers the requested client path/pins and unknown semantics; no FE source change was needed.

These changes add regression coverage; they do not establish a passing test result or a successful real-artifact response.

## Execution result and remaining gate

- From the monolith root, the combined Maven command was attempted: `mvnw.cmd -pl culinary,application -am '-Dtest=FoodbProductGraphServiceTest,FoodbProductGraphEndpointAuthenticationTest' test`. It stopped before Maven because the wrapper could not create `C:\Users\Windows\.m2` under this host's filesystem permissions. No Java test started. The host also has no `java` on PATH and `JAVA_HOME` is unset.
- WSL reports that the Linux subsystem is not installed, and `docker.exe` is not available; neither provides an alternate local Java runner here.
- Node is not on `PATH`, but the Codex runtime contains `C:\Program Files\WindowsApps\OpenAI.Codex_26.1201.5006.0_x64__2p2nqsd0c76g0\app\resources\cua_node\bin\node.exe`. Using that executable, `node.exe node_modules/jest/bin/jest.js --runInBand src/features/graph-explorer/__tests__/productGraphService.test.ts` **passed: 1 suite, 8 tests**.
- The same Node executable ran `node.exe node_modules/typescript/bin/tsc --noEmit --pretty false --incremental false`; the FE TypeScript check **passed** with exit code 0 and no diagnostics.
- These FE checks verify the mocked client adapter and repository type consistency; they do not prove a live authenticated API call or deployment binding.
- `git diff --check` passed for tracked textual changes. No auth token, source bundle, or graph configuration was used.

M-C stays `CHƯA XÁC MINH`. A selected runner must execute the service and new application-level auth tests, the FE focused test, and the separate authenticated real-artifact/API check with exact pins and missing/wrong-pin refusal. The synthetic 503 case only proves intended fail-closed behavior when executed; it is not the successful runtime result.

The subsequent targeted Graph Explorer Playwright attempt also stopped before page load: the Next standalone build failed during Windows trace copying with `EBUSY`, and the fallback server had no reachable local listener. See the [Playwright UI follow-up](member-mc-playwright-ui-followup-20261206.md); this does not change the M-C status.
