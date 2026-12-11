# M-01 current-default source and run gate — 2026-12-12

**Status: still open. No new provider request was made.** The existing successful Cook Now receipt remains a diagnostic because it did not verify all default revisions before the run.

## Revision evidence checked

- The public monolith `master` ref was read through GitHub and returned `392175c7ca5f0db988ec4bed9f2891d1ecf8db0b`.
- The public FE `main` ref was read through GitHub and returned `65451f856b017b8769b9f395b0053af05e9b9cc5`.
- The local AI-service checkout and its local `origin/main` tracking ref both point to `662036e3e900a9155b542d0137b25aae0dbfcb54`. The required AI default named in the current member backlog, `2ade0bf`, is absent from the local object database.
- I could not refresh the AI checkout in this environment: `git fetch` could not write `.git/FETCH_HEAD`, `git ls-remote` could not resolve `github.com`, and the connected GitHub API returned 404 for the AI repository. Therefore `662036e` is only the last local tracking ref, not independently verified as the current remote default.

## Follow-up: AI source and local runtime refreshed

After the initial audit above, a shallow fetch of AI-service `origin/main` succeeded and returned `2ade0bf848a6a984d096bcca96d0fa203698779b`, matching the pin in `BACKLOG_MEMBER.md`. The earlier local `main@662036e` was preserved under the local ref `codex-saved-main-662036e-before-2ade0bf`; the working checkout was then moved to `2ade0bf`.

The cross-repository default-tip snapshot after fetch is FE `main@65451f856b017b8769b9f395b0053af05e9b9cc5`, monolith `master@cac3cde4a45834d9d28dd76d84aca199ae53a741`, and AI service `main@2ade0bf848a6a984d096bcca96d0fa203698779b`. Local checkouts and their fetched default refs matched at this snapshot. The monolith tip contains the required `e82e635` identity/evidence revision; later changed paths are backlog/evidence artifacts with no application source changes. The FE update from `87f80c5` to `65451f8` changes the demo runbook while retaining the same scan/app component code.

The targeted test command `.venv\Scripts\python.exe -m pytest tests/test_substitution_free_route.py -q` passed **39 tests** in 24.77 seconds (two dependency deprecation/future warnings). A local image was built from that checkout as `chefkix-ai-service:2ade0bf-m01`, image ID `sha256:2d988832f5bfe7e7a6432d0842e9b94b7be12751cad1a6e7ec42ce9228bec87e`. The local Compose `ai-service` alone was recreated from that image; no dependency, monolith container, or volume was recreated. Its image ID matches the built image, and `GET /health/live` plus `GET /health` returned healthy. The health payload reports `ai_mode=multi_provider`, `gemini_model=gemini-2.0-flash-exp`, and one available provider. This verifies service startup/configuration, not a successful generation request.

## Exact remaining M-01 gate

1. Immediately before the run, recheck that the FE, monolith, and AI default tips still match the snapshot above, plus the running image/provider metadata. This guards against a new default commit landing after the recorded snapshot.
2. Obtain explicit budget approval before any paid/external generation request. Do not log or copy secret values.
3. Run one unforced real Cook Now proposal on those defaults and verify that the unchanged proposal visibly carries an exact mapped FooDB pair with source evidence. Keep unmatched/ambiguous proposals unresolved; if none occurs, record that branch as unobserved. Make no suitability or safety claim.

No provider generation request was made in this follow-up. M-01 remains open until the real same-proposal UI proof is captured under the required authorization.
