# M-03 official FDC contract review — 2026-12-12

**Result: the documentation review is complete; the proposed consumer and any FDC–ChefKix join remain unapproved.** This review used public USDA/FDC documentation only. No tracked FDC rows, private LEAD package, database, or API response was read. No source data was transferred, mapped, or integrated.

## Findings and corrections

| Draft claim | Public documentation check | Required correction |
| --- | --- | --- |
| `foodNutrientDerivation.foodNutrientSource.id` is nutrient-source provenance, not a sample ID. | Supported. The API schema nests `foodNutrientSource` under `foodNutrientDerivation`. The download field guide defines `food_nutrient_derivation.source_id` as the nutrient source associated with a derivation. | Keep this distinction. Do not reuse that ID as a sample or food identity. |
| The payload has no distinct sample `source_id`. | This narrow field-name claim is compatible with the current public API schema, but it must not be read as “there are no sample references.” Public Foundation documentation says FDC IDs identify individual samples; the API schema documents `nutrientAnalysisDetails.subSampleId` and `nutrientAcquisitionDetails` (including sample unit and acquisition details). The older field guide also documents `sample_food`, `sub_sample_food`, and `sub_sample_result`. These are not the same as `food_nutrient_derivation.source_id`. | Keep the distinction. State that public documentation describes sample/analysis references, while the exact October 2026 source package's field names and relationships remain unverified. |
| The Foundation payload has no LOQ/censoring field. | Not supported as a blanket claim. USDA's Foundation Foods page says a new LOQ field was added to downloads and API, while explaining that older values may lack LOQ and that an LOQ value such as `<0.03` is represented as LOQ `0.03` with component amount `0`. The current public OpenAPI JSON inspected for this review does not enumerate an LOQ property. | Replace “absent” with “release-specific API/download field presence is unresolved.” The public documentation and published schema are inconsistent. Do not infer that numeric zero means a measured absence; preserve any LOQ/censoring metadata if the authorized release exposes it, and otherwise mark censoring status unknown. |
| FDC, FooDB, T395 and ChefKix identifiers must remain separate. | Supported and necessary. The API distinguishes food `fdcId`, a `foodNutrient` row `id`, nested nutrient identity, and analysis/sample references. The download guide separately defines `fdc_id`, `nutrient_id`, and derivation/source fields. | Keep all IDs explicitly namespaced and versioned. No numeric equality or display-name match creates a cross-source identity link. |
| Values can be displayed with their reported basis and provenance. | Partly supported at the documentation level. The field guide describes `food_nutrient.amount` as per 100 g and lists nutrient units, derivation, statistics, and footnotes. The exact October 2026 package schema and any record-specific basis are not verified here. | Keep value, unit, basis, food form, derivation, available sample/statistical details, footnotes, and source release distinct. Do not infer missing fields or convert/aggregate values. |

### Suggested replacement for the draft's sample/LOQ statement

> Public FDC documentation distinguishes nutrient-source provenance (`food_nutrient_derivation.source_id` / API `foodNutrientDerivation.foodNutrientSource.id`) from food and sample/analysis references (`fdcId`, `subSampleId`, and acquisition details). USDA documentation says an LOQ field was added to Foundation downloads and API, but the currently published public OpenAPI schema does not list that field. The exact October 2026 package/API shape has not been verified. Do not claim that sample references or LOQ are absent from that release, and do not interpret zero as a measured absence when LOQ status is unknown.

## Open questions and testable decision request

By 24/12, LEAD/HUMAN should record decisions that can be checked against a concrete artifact:

1. **Consumer and permitted data flow:** name the consumer and its outcome; decide whether the exact October 2026 package may be accessed, transferred, cached, displayed, and retained, including field-level restrictions and source disposition for the archive/JSON already tracked in Git.
2. **Release-specific field contract:** after access is authorized, identify the exact pinned release/schema and verify the field paths for `fdcId`, nutrient-row ID, nutrient ID, `subSampleId`, acquisition/sample details, LOQ, units, basis, and derivation. Resolve the public-doc/OpenAPI LOQ discrepancy with release-specific evidence.
3. **Identity mapping:** name the target namespace and allowed mapping source, reviewer, release/version, and evidence reference. Keep FDC-to-ChefKix links separate from FooDB/T395 links; specify `UNMATCHED`, `AMBIGUOUS`, and `REFUSED` behavior. No name-only mapping.
4. **Claims and stop condition:** approve exact research-only wording, prohibited recommendations/safety claims, and the condition that stops the consumer if provenance, form, rights, or mapping is incomplete.

Once authorization exists, acceptance can be tested with fixtures for namespace collision, exact/rejected mappings, missing versus zero amount, LOQ-present and LOQ-unknown records, sample-reference preservation, and provenance/version mismatch. This is a proposed test outline, not a request to implement now.

## Scope boundary

This closes MEMBER's assigned **docs-only M-03 contract review** in the current backlog. It does not close a consumer, row-level source audit, rights review, cross-source join, product/API/UI behavior, or deployment. D017 continues to authorize LEAD's private source-native preparation only. No FDC dataset rows or private package were accessed in this review. M-01 was not run because this turn did not establish that a real provider request would be within a verified free allowance.

## Public sources checked

- USDA, [Foundation Foods Documentation](https://fdc.nal.usda.gov/Foundation_Foods_Documentation/) — sample/FDC ID description and LOQ handling.
- USDA, [FoodData Central API Guide](https://fdc.nal.usda.gov/api-guide/) and its [published OpenAPI JSON](https://api.nal.usda.gov/fdc/v1/json-spec?api_key=DEMO_KEY) — current public API field structure, including `FoodNutrient`, `FoodNutrientSource`, and `NutrientAnalysisDetails`.
- USDA, [Download Field Descriptions (October 2020 PDF)](https://fdc.nal.usda.gov/docs/Download_Field_Descriptions_Oct2020.pdf) — definitions for `food_nutrient`, derivation/source IDs, analysis details, and sample/sub-sample relations. This older guide is schema context, not proof of the October 2026 package's exact layout.

All sources were checked on 2026-12-12. The review did not call the FDC data API or inspect source records.
