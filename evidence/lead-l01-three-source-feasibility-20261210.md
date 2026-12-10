# L-01 three-source feasibility: no run on the audited cohort

**Dec 10 ruling:** A fresh proposal-aligned HGAT/gating versus ordinary concatenation study does not need the historical 359-node, 511-D, or 206-compound layout. The independently selected source leads audited here do not support that experiment. This is a cohort-specific no-go, not a claim that three-source data are impossible to assemble.

## Freeze before topology

Starting from the 89 existing semantic/chemical-overlap leads, the source pass read the pinned Epicure-Cooc vocabulary and vectors, FooDB Food records and authored presence-fingerprint projection, and official [USDA FDC](https://fdc.nal.usda.gov/download-datasets/) descriptions, nutrient identities, amounts, and units. The USDA inputs are Foundation April 2026 and SR Legacy April 2018; use grams or kcal per 100 g from the source tables without imputation or form/unit conversion. Each row records all considered source IDs/form descriptions, the eligibility disposition, and why it did not pass. Mechanical eligibility requires a unique source candidate with full description/form equality, one finite nonnegative amount for each of the five pinned nutrients, exact semantic vocabulary row, unique FooDB Food identity, and matching compound presence vector. This is a conservative screening rule, not authorization or independent identity adjudication. Exact cross-source identity/form approval remains unestablished.

The separate expansion admitted alternate descriptions from the existing official-source candidate list, preserving explicit preparation terms in reversible comma-order variants (no dropping raw/cooked/dried/frozen qualifiers, no guessed aliases). No topology or scores were used for either selection. A source replay confirmed **96/96 semantic vectors and 96/96 projected compound vectors** on the expanded leads against the source tuples, using Epicure-Cooc source SHA-256 `5ce3bdd03deb8cc8e30bd2a574e04a997b9990422d9203dac4f148949b701a87` and FooDB fingerprint SHA-256 `e4940b6f3c6092fa32f061da4011dd446caa58122f563afdad83ce7e1cf5b3e1`. Product graph IDs are not interchangeable with original research-space labels.

| Frozen source-only cohort | Leads checked | Lacked exact-form candidate | Mechanical candidates | Directed / unordered induced edges |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 89 | 84 | 5 | 0 / 0 |
| Alternate descriptions | 96 | 91 | 5 (same nodes) | 0 / 0 |

Private source-frame SHA-256: baseline `a7ae3502c9ccae8be91d39c74eaaa11dd5637092f00a1c0c0f59005af18509db`; expanded `8ff5f3cd0649392d10a5f9c59faf741487c60bcb51ef18c2b2782c2cf7c7b991`. Rule/replay SHA-256: `c9b971a0b00a0bc7c52bce8ccd5f8c02d3713ab676215874d210793fff4755d3`. Only after both files existed were their exact hashes supplied to the topology pass on the pinned graph `5ac1deed3ac1ae1241fbd832d4c7558ab8ccc097145d8127873c8563da9709e9`. No row content, private review files, or graph exports are attached.

## Decision and fairness

All five predeclared pair-group folds have **zero train, validation and test groups** for both cohorts; no repeated-pair or new-pair contrast, train-node support, or meaningful power estimate exists. Zero overlap here is vacuous. This rules out training or scoring on these candidates. Do not create topology-selected identities or impute missing modalities to rescue the cohort.

ARCHITECT owns the next decision: whether to predeclare a new, independently eligible design with approved source identity/form coverage or report the proposal-aligned comparison as uncompleted. Any future contrast must bind the same complete three-source features, candidate universe, normalization, train/selection budget, seeds and evaluator for both arms; group reciprocal pairs before splitting; exclude held-out pairs from message passing; and predeclare a meaningful effect and sufficient independent pair count or precision. Prior restricted scores, matched ingredient names, and source availability are not evidence of that contrast.
