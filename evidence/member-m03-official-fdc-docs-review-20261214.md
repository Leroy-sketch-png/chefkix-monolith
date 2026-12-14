# M-03 official FDC documentation review — 2026-12-14

## Scope and method

This was a docs-only review of `member-m03-nutrient-consumer-contract-20261211.md` against official USDA FoodData Central pages and the currently published OpenAPI JSON. I did not open LEAD's local archive, pinned JSON, hashes, or generated package; I did not process food or nutrient rows, build a mapping, or implement a consumer.

## Evidence matrix

| Topic | What the official source establishes | What remains unverified |
| --- | --- | --- |
| Public release | FDC's “Latest Downloads” table lists Foundation Foods **10/2026**, with October 2026 JSON and CSV links. The same page also has an April 2026 entry under **Historical Downloads**. The public release listing for October 2026 is verified. | Whether LEAD's local archive and JSON bytes match the linked public artifacts, their hashes, or whether the reported 424-record package was generated from those exact bytes. |
| Nutrient-source ID | The downloadable field reference defines `food_nutrient_derivation.source_id` as the nutrient-source ID associated with a derivation. The API schema models it as `foodNutrientDerivation.foodNutrientSource.id`. These are provenance references, not sample identifiers. | No cross-namespace identity mapping is established or approved by these documents. |
| Sample/analysis references | The API schema has separate `nutrientAnalysisDetails.subSampleId` and `nutrientAcquisitionDetails.sampleUnitId` properties. The legacy download reference also documents sample/sub-sample tables. | Field names alone do not establish how those references relate to a nutrient observation in the exact October 2026 download or LEAD's private package. The release-specific semantics and permitted use remain unresolved. |
| LOQ | Foundation Foods documentation says downloads and the API have a numeric LOQ field; for an under-LOQ result, the component amount may be `0` while the LOQ field carries the numeric limit. It also says LOQ may be unavailable in older records and unavailable values may be reported as zero. | The current published OpenAPI `FoodNutrient` property list contains no `loq`. This is a documentation/schema mismatch; the schema does not prove whether a live API response or the October 2026 download carries the field. Neither runtime responses nor LEAD's exact package were inspected. |
| Download field guide age | The Download Data page links a field-description PDF named `Download_Field_Descriptions_Oct2020.pdf`. | That older guide cannot settle all field semantics for the October 2026 release. |
| Data-use statement | The FDC API Guide says FDC data are public domain/CC0, asks users to cite FDC, and says no permission is needed for use. | This source-rights statement does not decide workspace D017's approved data flow, local/remote artifact disposition, or authorization for MEMBER to access LEAD's package or build an integration. |

## Correction to the earlier draft

The previous review said April 2026 was the latest public Foundation Foods release and treated October 2026 as a private-only pin. That was incorrect: I read the **Historical Downloads** table and missed October 2026 in **Latest Downloads**. The public listing now verifies the October 2026 release date and links its JSON/CSV files. It does not independently verify LEAD's local bytes, hashes, or generated package.

## Contract conclusions

1. Keep `food_nutrient_derivation.source_id` / `foodNutrientSource.id` in nutrient-source provenance. Never reinterpret it as a sample ID.
2. Preserve sample and analysis references only as explicitly named, namespaced source fields; do not join or infer their relationships without release-specific documentation and approval.
3. Preserve `loq` if present. Treat amount `0` as ambiguous when LOQ is unavailable; do not infer below-LOQ from zero alone. Resolve the documentation/OpenAPI mismatch against the selected exact artifact or API response before coding a typed consumer.
4. Identify the exact local archive/JSON and hashes before any consumer reads LEAD's package. The public release listing is not byte-level verification.
5. Keep all FDC rows unmatched to ChefKix unless a separate mapping decision and reviewed identity evidence authorize a mapping.

## Decision needed before transfer or integration

HUMAN/LEAD still need to specify the consumer and intended outcome, permitted data flow and output, mapping/unknown behavior, prohibited claims and stop condition. The decision record should name the exact October 2026 archive/JSON artifacts and hashes, choose the download or API surface, resolve how to handle LOQ based on release-specific evidence, and define which sample/analysis references may be retained. The source archive/JSON's tracked remote disposition and the earlier metadata-only `json.load` operation are separate decisions. This review does not authorize package access, row processing, identity mapping, product behavior, serving, or deployment.

## Official sources checked

- [FDC Download Data](https://fdc.nal.usda.gov/download-datasets/) — Latest Downloads and Historical Downloads tables; the October 2026 Foundation Foods JSON/CSV are listed as current downloads.
- [Foundation Foods documentation](https://fdc.nal.usda.gov/Foundation_Foods_Documentation/) — current cited document version is April 2024; LOQ explanation and treatment.
- [FDC API Guide](https://fdc.nal.usda.gov/api-guide/) — API spec availability and licensing statement.
- [Current FDC API OpenAPI JSON](https://api.nal.usda.gov/fdc/v1/json-spec?api_key=DEMO_KEY) — `FoodNutrient`, nutrient-source, analysis, and acquisition field definitions; no `loq` match in this published schema.
- [Download Field Descriptions (October 2020)](https://fdc.nal.usda.gov/docs/Download_Field_Descriptions_Oct2020.pdf) — nutrient-source ID definition and legacy sample/sub-sample field relationships.
