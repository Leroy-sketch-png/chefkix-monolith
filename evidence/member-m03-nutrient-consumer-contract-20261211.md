# M-03 proposed multi-source consumer and identity contract — 2026-12-11

**Status: LEAD reports local source preparation complete; consumer/integration proposal only.** Workspace D017 authorizes LEAD to process the exact Foundation Foods October 2026 source locally into a private, source-native package. This docs-only review did not independently inspect the local archive, hashes, or package records. D017 does not authorize MEMBER access/transfer, any FDC-to-ChefKix mapping, an API/UI consumer, serving, deployment, or product claims.

## Current situation

- The existing `/explore/graph` `ProductCompositionExplorer` consumes FooDB product-composition evidence. A separate local research panel has a two-endpoint, pin-bound T395 category comparison for Butter and Coconut oil. That narrow panel is not a broad source identity map and is not deployed product behavior.
- FooDB `Food.id`, T395 node IDs, ChefKix canonical ingredient IDs, USDA FDC `fdc_id`, FDC `food_nutrient.id`, and FDC `nutrient_id` are different namespaces. In the download field descriptions, `food_nutrient_derivation.source_id` is explicitly the nutrient-source ID associated with a derivation; in the API schema, `foodNutrientDerivation.foodNutrientSource.id` represents that source object. Neither is a sample ID. The API schema separately names `nutrientAnalysisDetails.subSampleId` and `nutrientAcquisitionDetails.sampleUnitId`; their exact relationship to any proposed consumer must be documented before use. Equal-looking IDs or display names must never be joined implicitly.
- LEAD's preparation note reports that they verified the Foundation Foods October 2026 archive and JSON member against pinned hashes, then generated and readback-verified a 424-record source-native package in ignored local-only storage. Those checks and the 424-record count have not been independently reproduced in this docs-only review. That preparation is not a consumer, mapping, API, or product route. A prior metadata-only schema inventory used a full-document `json.load`; D017 does not retroactively authorize that operation.

## Proposed consumer and output (requires LEAD decision)

| Contract field | Proposal |
| --- | --- |
| Consumer | A research-only, clearly separated “USDA Foundation observations” section in `/explore/graph` (`ProductCompositionExplorer`), beside the existing FooDB composition section and any separately approved local T395 evidence. It must not power user recommendations or safety decisions. |
| Source and release | Foundation Foods October 2026 JSON only, as reported in LEAD's preparation note. FDC's current public Download Data page lists October 2026 in “Latest Downloads” and links both JSON and CSV. This verifies the public release listing, not the identity or hashes of LEAD's local archive/JSON or the contents of the generated package; those were not independently inspected here. The reported source-native package remains private and local-only. No SR Legacy, FNDDS, Branded Foods, Experimental Foods, or non-USDA source is included. |
| Versioned output | LEAD's preparation note identifies the local package as `chefkix.fdc.foundation-source.v1` and describes it as source-native records only; MEMBER did not inspect the package. A future `nutrient_observation_v1` component inside a separately versioned `graph_product_v4` output needs a new LEAD decision; keep it out of frozen `graph_eval_v4`. No FDC consumer route or FDC-enriched graph output exists. |
| Join key | No join is approved. Do not interpret nutrient-source `source_id` / `foodNutrientSource.id` as a sample ID or invent a sample key. The published API schema names separate analysis/acquisition references, but their applicability to the private October 2026 pin has not been verified by MEMBER. Any future identity link needs a separately reviewed, exact food-record/form-to-ChefKix mapping with source, release and provenance. No name-only chains across FDC, FooDB, T395 and ChefKix. |
| Unmatched behavior | Zero reviewed links → `UNMATCHED`; multiple applicable links → `AMBIGUOUS`; record/form mismatch or incomplete provenance → `REFUSED`. Do not display an attached observation for those states. Preserve the source record for later review without assigning it to an ingredient. |
| Observation fields | For any later authorized consumer, preserve source/release, `fdc_id`, `food_nutrient.id`, `nutrient_id`, exact reported amount/unit/basis, form/state, derivation, available sample/statistical metadata, `loq` when present, and footnote. Foundation Foods documentation describes a separate numeric LOQ field in downloads and the API. The currently published OpenAPI `FoodNutrient` schema omits `loq`; that schema omission does not establish whether the field occurs in a live API response or a download. The exact LEAD-pinned October 2026 payload was not reviewed by MEMBER, so field presence there remains unresolved. Do not infer below-LOQ from amount `0` alone; preserve `loq` when present and keep unavailable values unknown. No conversions, averaging, imputation, or completeness inference. |
| User-facing claim | Show only source-reported observations with record/form and provenance. Never label them as substitute suitability, nutrient equivalence, health benefit, allergen safety, or a product recommendation. |

## Proposed join envelope

Every identity link and observation should carry an explicit namespace and version, conceptually:

```text
IdentityLink {
  source_namespace = "usda_fdc_foundation",
  source_release, fdc_id, source_food_form,
  target_namespace = "chefkix", target_id, target_form,
  review_state, evidence_ref, mapping_version
}

NutrientObservation {
  source_namespace = "usda_fdc_foundation",
  source_release, fdc_id, food_nutrient_id, nutrient_id,
  amount?, unit?, basis?, food_form?, derivation?,
  sample_and_statistics?, loq?, footnote?, provenance_hash
  // Nutrient-source IDs belong to derivation provenance; they are not sample IDs.
  // Preserve analysis/acquisition references only after their release-specific semantics are approved.
  // Foundation Foods docs describe LOQ; the current OpenAPI schema omits it.
  // Presence in LEAD's October 2026 local artifact has not been checked here.
}
```

The `IdentityLink`/`NutrientObservation` envelope is a proposal, not a schema already accepted by LEAD or present in the current API. The built source-native package is separate from identity mapping: an FDC observation can be valid source data while its ingredient link stays unmatched.

## Acceptance tests to implement only after authorization

1. An authorized exact food-record/form link returns an observation with all IDs present in that source release and provenance intact.
2. No mapping returns `UNMATCHED`; two applicable mappings return `AMBIGUOUS`; mismatched form or pin returns `REFUSED`.
3. FDC food, food-nutrient and nutrient IDs remain namespaced and cannot collide with FooDB, T395, or ChefKix IDs; do not fabricate a sample ID.
4. Missing amount/unit/basis, reported zero, derivation, footnote, LOQ when present, and available sample/analysis references are retained without zero-fill, conversion, or aggregation. Do not infer below-LOQ from zero when LOQ is absent; do not invent a sample ID or use a reference until its release-specific semantics are approved.
5. UI/API never uses this component for suitability, health, allergy, safety, or recommendation claims.

## Exact decision requested before transfer or integration

D017 already authorizes LEAD's private local source-native preparation; it does not need to be re-requested. Before MEMBER processes tracked rows, receives the private package, creates an identity mapping, implements the proposed consumer, or serves/deploys data, HUMAN/LEAD must decide: (1) the exact consumer and outcome; (2) permitted data flow, output and rights; (3) mapping contract and unknown behavior; and (4) prohibited claims and stop condition. For this proposal, the decision record must also identify the exact local October 2026 archive/JSON artifacts and hashes that the consumer would use (the public listing is verified, but LEAD's local bytes were not checked in this review), whether the consumer reads the download or API surface, how to resolve the Foundation documentation/OpenAPI LOQ mismatch using release-specific evidence, and which explicit sample/analysis references may be preserved with their approved semantics. HUMAN must also decide the disposition of the source archive/JSON already tracked in the remote default. The prior metadata-only `json.load` operation is a separate past action; D017 does not retroactively authorize it, and it must not be repeated pending explicit disposition. If no specific consumer/path is chosen by 24/12, keep the generated package private, do no row processing or integration, and continue approved FooDB/T395 work.

## Basis and limits

This proposal follows workspace [D017](https://github.com/Leroy-sketch-png/chefkix-workspace/blob/master/DECISION_LOG.md), which permits only LEAD's private local source-native preparation; the [historical nutrient-observation admission decision](lead-nutrient-observation-admission-20261123.md); the [MEMBER metadata-only scope proposal](member-ma-usda-replacement-scope-proposal-20261206.md); [MEMBER's current backlog](../BACKLOG_MEMBER.md); the [bounded M-03 local crosswalk receipt](member-m03-crosswalk-execution-20261208.md); and this [official FDC docs-only review](member-m03-official-fdc-docs-review-20261214.md). D017 does not authorize MEMBER access/transfer, identity mapping, the proposed Explorer consumer, serving/deployment, or product claims. The earlier metadata-only `json.load` remains a separate HUMAN disposition, and the archive/JSON already tracked in the remote default remain a separate source-disposition decision.
