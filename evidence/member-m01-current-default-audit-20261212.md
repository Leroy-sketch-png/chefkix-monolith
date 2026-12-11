# M-01 current-default source and run gate — 2026-12-12

**Status: still open. No new provider request was made.** The existing successful Cook Now receipt remains a diagnostic because it did not verify all default revisions before the run.

## Revision evidence checked

- The public monolith `master` ref was read through GitHub and returned `392175c7ca5f0db988ec4bed9f2891d1ecf8db0b`.
- The public FE `main` ref was read through GitHub and returned `65451f856b017b8769b9f395b0053af05e9b9cc5`.
- The local AI-service checkout and its local `origin/main` tracking ref both point to `662036e3e900a9155b542d0137b25aae0dbfcb54`. The required AI default named in the current member backlog, `2ade0bf`, is absent from the local object database.
- I could not refresh the AI checkout in this environment: `git fetch` could not write `.git/FETCH_HEAD`, `git ls-remote` could not resolve `github.com`, and the connected GitHub API returned 404 for the AI repository. Therefore `662036e` is only the last local tracking ref, not independently verified as the current remote default.

## Exact remaining M-01 gate

1. Obtain the AI-service default source revision named by the current backlog (or have LEAD update the required pin if that decision has changed), then verify FE, monolith, and AI tips before the run.
2. Rebuild/restart only the local test stack from those exact source revisions and verify the provider/model version without writing secrets to logs.
3. Run one unforced real Cook Now proposal and confirm the unchanged proposal visibly carries exact FooDB pair evidence; keep unmatched proposals unresolved and do not claim suitability or safety.
4. The backlog forbids a new paid/external request without explicit budget approval. No API key is needed from you unless the already-configured local provider is absent; do not paste keys into chat or receipts.

Until the exact AI source and spend authorization are in place, repeating the old request would not close M-01.
