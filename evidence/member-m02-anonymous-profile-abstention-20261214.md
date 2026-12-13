# M-02 follow-up: unauthenticated graph requests abstain

Date: 2026-12-14 (Asia/Saigon)

## Finding

The photo-substitution controller previously initialized saved allergen flags to an empty list. If a request had no authenticated JWT principal, the empty list flowed into `resolvePhotoSubstitutions`; a Lemon request with no explicit constraints could receive graph candidates even though no user profile had been checked. The committed M-02 baseline's unauthenticated Lemon response is a pre-change observation of this behavior and must not be treated as post-change evidence.

## Change

`KnowledgeGraphController.resolvePhotoSubstitutions` now initializes the saved-profile value as unavailable. It only becomes a list after an authenticated principal's profile has been read. The existing response branch maps a missing principal, missing profile, or profile-store `DataAccessException` to `photoSubstitutionsWithoutProfile`, which returns `allergen_profile_unavailable` with no candidates. An existing authenticated profile with an explicitly empty allergen list remains distinct and may follow normal candidate evaluation.

This change is limited to the product graph controller. It does not alter the YOLO checkpoint, class mapping, confidence threshold, detector post-processing, substitution data, or frontend copy. The FE already maps `allergen_profile_unavailable` to its abstention message.

## Verification status

- Static control-flow review confirms a null principal now reaches the existing fail-closed response branch.
- No automated test or runtime request was run for this follow-up. Prior P0/P1 receipts cover authenticated profiles and profile-read failures, but they predate this unauthenticated-principal change and do not verify it.
- Re-run the controller regression and make one local unauthenticated request before treating the change as verified. Expected result: HTTP 200 application response with status `allergen_profile_unavailable` and an empty candidate list. Also retain the authenticated empty-profile and authenticated unavailable-profile checks.

## Baseline interpretation

`evidence/m02-baseline-20261214/graph-runtime-checks.json` records direct unauthenticated route results from before this code change. Its Lemon candidate response is historical evidence of the prior route state, not a measurement of the updated controller. The immutable baseline artifacts remain unchanged.
