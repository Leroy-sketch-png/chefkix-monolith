# M-A replacement source-scope proposal — 2026-12-06

## Status

**Submitted for Lead scope review.** This proposal does not admit the USDA source, authorize source-row inspection, authorize nutrient processing, or authorize a graph build. The previously disclosed full-document parse remains a scope exception; this document does not reclassify it as metadata-only.

## Candidate source and repository-visible inventory

- Candidate: USDA FoodData Central Foundation Foods, October 2026 JSON release (`FoodData_Central_foundation_food_json_2026-10-29.zip`).
- Official release URL already recorded in the Lead source decision: `https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_foundation_food_json_2026-10-29.zip`.
- Git-visible files at monolith `996ae2b`:
  - `vincent/artifacts/USDA/FoodData_Central_foundation_food_json_2026-10-29.zip` — 696,866 bytes; Git blob object ID `f4f6c7563d7ddcb792562dea8641a4470730c0e0`.
  - `vincent/artifacts/USDA/FoodData_Central_foundation_food_json_2026-10-29.json` — 9,349,340 bytes; Git blob object ID `57553d1afc14a3a86864882c286c419189913357`.
  - `vincent/artifacts/USDA/.gitattributes` — 26 bytes; Git blob object ID `8f9f21400d35c674cb1c1d886968f4bad44460a8`.
- The object IDs above are Git blob identifiers, not SHA-256 checksums of the files. This inventory came from Git tree metadata; file contents were not opened for this proposal.

## Requested operation and output

Prepare a documentation-only field and source-scope inventory for the candidate release, using the official FDC release page, Foundation Foods documentation, data dictionary, Help/LOQ documentation, and API Guide already cited by the Lead decision. The proposed output is a source-cited table containing only fields and semantics those documents explicitly describe, with each field's source URL/section and an explicit `not documented` value wherever the documentation does not establish a field or type.

The inventory should cover the documented identity and observation concepts needed to decide whether a later source-native component is in scope: FDC food and sample identity; nutrient and nutrient-record identity; reported amount, unit and basis; derivation/source; documented sample/statistical fields; and LOQ/censoring semantics. This is a documentation map, not a claim that the tracked JSON conforms to it, not a complete 73-path payload schema, and not an ingredient mapping.

## Method boundary

1. Use only official source documentation and already permitted repository/Git metadata for this proposal.
2. Do not open, parse, deserialize, extract, query, or otherwise inspect the ZIP or JSON contents. Do not inspect nutrient-row values, emit row-derived values, calculate source-file hashes, or create source-derived outputs.
3. Do not reacquire the release. Keep the currently tracked files unchanged.
4. Do not admit the source, build a graph, process nutrient observations, create cross-source mappings, or serve the data.
5. If Lead still requires payload-level archive, member-hash, or schema-conformance evidence, stop and request a separately bounded method and written scope disposition before that operation. The prior 73-path inventory is not reused as an accepted metadata-only result.

## Decision requested from Lead

Review whether this documentation-only inventory is the accepted replacement scope proposal and identify any additional documentation-only fields needed. If Lead requires payload-level checks, specify the exact allowed operation, output, and stopping rule before Member performs it. Source admission and all processing remain separate future decisions.

## Evidence ceiling

This proposal can support a decision about a documentation-derived candidate schema and a safe future intake method. It cannot establish exact archive/member digests, actual JSON schema conformance, nutrient completeness, sample representativeness, food identity mapping, nutrient equivalence, health effect, allergen status, safety, recipe fit, or usefulness. It changes no frozen benchmark, claim status, protocol, or milestone.

## Source references

The official references and their previously recorded scope are in [`lead-nutrient-observation-admission-20261123.md`](lead-nutrient-observation-admission-20261123.md#official-source-documentation-checked): USDA FDC downloadable releases, Foundation Foods documentation, FDC Download Field Descriptions, FDC Help, and the FDC API Guide. Those citations are carried forward from the existing Lead decision; this proposal does not claim a fresh web check.

## Related checkpoint

The source handling disclosure and current M-A boundary are recorded in [`member-mabc-progress-report-20261206.md`](member-mabc-progress-report-20261206.md#member-progress-report--m-a--m-b--m-c--2026-12-06). The next step after this proposal is Lead review, not dataset processing.
