# M-02 photo-to-graph code trace — 2026-12-11

## What the current code does

This is a source trace and focused component-test receipt. It is not a new photo inference, authenticated browser walkthrough, or latency measurement.

1. The FE scan component sends the selected photo to the scan service. The user reviews and confirms detections.
2. `ScanIngredientWorkspace` stores the confirmed ingredient list in owner-scoped state, deduplicates scan and manual entries, and passes the selected list to `PhotoIntelligencePanel`.
3. The panel shows recipe matches separately from the graph-substitution section. For each ingredient, the user must explicitly request graph options. The graph component sends the selected source ingredient, the confirmed ingredient list, and current allergen constraints through `findIngredientGraphSubstitutions`.
4. The FE service posts to `/api/photo-intelligence/photo-substitutions`; the monolith controller maps this to `POST /knowledge/substitutions/from-photo` and calls `KnowledgeGraphService.resolvePhotoSubstitutions`.
5. The backend resolves identities by exact catalog identity, verifies the requested source occurs in the confirmed dish list, and returns explicit states for ambiguous, missing, or edge-free sources. Candidate pairs carry exact FooDB identity evidence when the catalog can resolve them. If allergen/diet constraints are present, the graph has no completeness marker for negative evidence, so unverified candidates are withheld rather than treated as safe.
6. `PhotoIngredientGraphSubstitution` aborts the previous request and resets its result when the ingredient list or allergen context changes. The visible card is rendered separately from recipe cards.

## Focused FE checks

On FE revision `86528062`, this command passed:

```text
node node_modules/jest/bin/jest.js --runInBand src/components/scan/__tests__/PhotoIngredientGraphSubstitution.test.tsx src/components/scan/__tests__/PhotoIntelligencePanel.test.tsx src/components/scan/__tests__/ScanIngredientWorkspace.test.tsx
```

Result: 3 suites, 32 tests passed. Coverage includes confirmed scan handoff, separate source labeling, allergen forwarding, stale-result reset, and aborting requests after context changes. Jest printed a non-failing duplicate-package-name warning from `.next/standalone/package.json`.

The M-02 synthetic recorder fixture separately passed on the working tree based on monolith revision `719495e`, including the strict-value checks recorded in [the synthetic receipt](member-m02-recorder-synthetic-20261211.md).

## Timing interpretation and remaining checks

- This flow requires explicit user review/confirmation and a separate “find graph options” action. A future end-to-end timing record must include both upload-to-visible wall time and processing-only time, with confirmation and button-action time called out separately. A recipe card, manual search result, or model-only duration is not a graph-substitute result.
- A valid latency positive requires a correctly detected supported ingredient, a visible actual substitute, and the applicable pair evidence. Keep misses, wrong detections, no suggestion, policy withholding, failures, and timeouts in the denominator and report them separately.
- No real image/model/API/UI attempt was run for this receipt. The historical three warm Lemon timings remain scoped to their prior single-image local run; this receipt does not extend them.
- To start the frozen prospective cohort, use only original, permitted captures made after the checkpoint metadata timestamp, freeze the image hashes and all-30-class labels before inference, and perform exact/near-duplicate and capture-group review. The frozen minimum remains 50 positives and 50 verified negatives per supported class, plus 60 OOS-only images. The 12-image baseline and downloaded candidate datasets cannot fill this new lane. Do not retrain or tune the 0.20 threshold.

## Source files traced

- FE: `src/components/scan/ScanIngredientWorkspace.tsx`, `PhotoIntelligencePanel.tsx`, `PhotoIngredientGraphSubstitution.tsx`, `src/services/photo-substitution.ts`, and the three focused tests listed above.
- Monolith: `culinary/src/main/java/com/chefkix/culinary/features/knowledge/controller/KnowledgeGraphController.java` and `.../service/KnowledgeGraphService.java`.

The trace establishes that a scan-to-graph path exists in code and focused component tests. It does not establish recognition quality, a production deployment result, a fresh-cohort result, or the under-3-second user-visible target.
