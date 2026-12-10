# M-03 proposed multi-source consumer and identity contract — 2026-12-11

**Status: design proposal only.** This document does not authorize opening, importing, hashing, parsing, or serving nutrient rows. The current LEAD instruction is to obtain an exact decision naming the consumer, output, and source-use scope by 24/12 before any USDA nutrient-row operation.

## Current situation

- The existing `/explore/graph` `ProductCompositionExplorer` consumes FooDB product-composition evidence. A separate local research panel has a two-endpoint, pin-bound T395 category comparison for Butter and Coconut oil. That narrow panel is not a broad source identity map and is not deployed product behavior.
- FooDB `Food.id`, T395 node IDs, ChefKix canonical ingredient IDs, USDA FDC `fdc_id`, FDC sample `source_id`, FDC `food_nutrient.id`, and FDC `nutrient_id` are different namespaces. Equal-looking numbers or display names must never be joined implicitly.
- The adopted source candidate is Foundation Foods October 2026 JSON, but the exact protected archive/schema receipt is still deferred in the lead decision. Existing repository inventory does not establish an admitted payload or schema. This proposal uses only the already permitted design documents; no source rows were accessed.

## Proposed consumer and output (requires LEAD decision)

| Contract field | Proposal |
| --- | --- |
| Consumer | A research-only, clearly separated “USDA Foundation observations” section in `/explore/graph` (`ProductCompositionExplorer`), beside the existing FooDB composition section and any separately approved local T395 evidence. It must not power user recommendations or safety decisions. |
| Source and release | USDA FoodData Central Foundation Foods October 2026 JSON only, after exact source/archive/schema admission and source-use scope are confirmed. No SR Legacy, FNDDS, Branded Foods, Experimental Foods, or non-USDA source in this increment. |
| Versioned output | A proposed source-native `nutrient_observation_v1` component inside a separately versioned `graph_product_v4` output. Keep it out of frozen `graph_eval_v4`. No such runtime route or generated output is claimed to exist. |
| Join key | A reviewed, exact mapping from the complete source-qualified FDC food record and declared food form/state to a ChefKix canonical ingredient identity. Preserve `fdc_id` and `source_id` separately. Any FooDB/T395 display join also requires its own reviewed source-qualified link; no chain of name matches. |
| Unmatched behavior | Zero reviewed links → `UNMATCHED`; multiple applicable links → `AMBIGUOUS`; record/form mismatch or incomplete provenance → `REFUSED`. Do not display an attached observation for those states. Preserve the source record for later review without assigning it to an ingredient. |
| Observation fields | If later authorized: preserve source/release, `fdc_id`, `source_id` when present, `food_nutrient.id`, `nutrient_id`, exact reported amount/unit/basis, form/state, source/derivation, sample/statistical metadata, footnote and LOQ/censoring fields. Missing values remain unknown; reported zero remains a reported value; below-LOQ remains censored. No conversions, averaging, imputation, or completeness inference in this increment. |
| User-facing claim | Show only source-reported observations with record/form and provenance. Never label them as substitute suitability, nutrient equivalence, health benefit, allergen safety, or a product recommendation. |

## Proposed join envelope

Every identity link and observation should carry an explicit namespace and version, conceptually:

```text
IdentityLink {
  source_namespace, source_id, source_release,
  target_namespace, target_id, target_form,
  review_state, evidence_ref, mapping_version
}

NutrientObservation {
  source_namespace = "usda_fdc_foundation",
  source_release, fdc_id, source_id?, food_nutrient_id,
  nutrient_id, amount?, unit?, basis?, food_form?, derivation?,
  sample_and_statistics?, footnote?, loq?, provenance_hash
}
```

This is a proposal, not a schema already accepted by LEAD or present in the current API. Source-native observation and identity mapping remain separate: an FDC observation can be valid source data while its ingredient link stays unmatched.

## Acceptance tests to implement only after authorization

1. Exact reviewed food-record/form link returns an observation with all source IDs and provenance intact.
2. No mapping returns `UNMATCHED`; two applicable mappings return `AMBIGUOUS`; mismatched form or pin returns `REFUSED`.
3. FDC food/sample/nutrient IDs remain namespaced and cannot collide with FooDB, T395, or ChefKix IDs.
4. Missing amount/unit/basis, reported zero, LOQ/censoring, derivation, footnote, and conflicting sample records are retained without zero-fill, conversion, or aggregation.
5. UI/API never uses this component for suitability, health, allergy, safety, or recommendation claims.

## Exact decision requested before implementation

LEAD must name and authorize, in one bounded decision: (1) the specific consumer/component; (2) the exact versioned output and endpoint/display behavior; (3) the exact FDC release, input locator and permitted source-use operation; (4) whether and how a source-qualified FDC-to-ChefKix mapping may be authored; and (5) prohibited claims and the stop condition. Until that decision and the existing protected archive/schema admission requirements are satisfied, do not process nutrient rows. If LEAD does not authorize by 24/12, record that no USDA processing is authorized and continue only already approved FooDB/T395 work.

## Basis and limits

This proposal follows [the LEAD nutrient-observation admission decision](lead-nutrient-observation-admission-20261123.md), the [existing metadata-only scope proposal](member-ma-usda-replacement-scope-proposal-20261206.md), the [current M-03 backlog](../BACKLOG_MEMBER.md#3-m-03-register-and-consume-the-approved-multi-source-graph), and the [bounded M-03 local crosswalk receipt](member-m03-crosswalk-execution-20261208.md). The cited decisions allow only the bounded prior T395 research panel and document the USDA payload gate; they do not approve this proposed broader consumer or output.
