# L-01: three-source coverage built from the T395 vocabulary

**No training on this cohort.** Unlike the [first observed-pair check](lead-l01-observed-pair-feasibility-20261210.md), this scope starts with all **6,633** ingredient records in the train-only T395/GISMo graph, not the 359 MISKG nodes or their 26-node subset. This is private local exploratory use under the existing [Recipe1MSubs terms boundary](member-recipe1msubs-use-terms-review-20261025.md); T395 is derived from [GISMo](https://github.com/facebookresearch/gismo) train comments, not an independent source or proof of a cooked outcome. No validation or test payload was read.

## Source-only eligibility before reading pairs

The node-only pass verified bundle manifest `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1` and node bytes `c6739326cdba0310f33fdfa61cef6771e36d842517a56ba04ac02654c49014ed`. It used exact unique normalized ingredient joins only: NFKC, case, whitespace and underscore normalization, no fuzzy alignment. Epicure-Cooc source vectors (`5ce3bdd0…`) must be unique, finite and nonzero. FooDB requires a unique native Food plus at least one native Compound edge. The scan verified actual `Food.json`, `Compound.json` and `Content.json` against the existing official-source receipt; Content SHA-256 `d0b9b151d54ec5491b53a1b2166d2a3e2d93c111953c82e828778a8c496968ed`. The representation is a sparse set of **recorded native compound IDs**, not the historical 206 columns or a missing-compound assertion.

The nutrition pass read the official [USDA FDC](https://fdc.nal.usda.gov/download-datasets/) Foundation April 2026 and SR Legacy April 2018 source rows (source-file pin index `b3e5812bfd1cb8a2f4d8d55cd7612bf3b55ef641ac49d794de36ca717e91ef59`). It required a unique best-source descriptor and finite energy (kcal) plus protein, fat, carbohydrate and fiber (g) per 100 g. Exact descriptors or reversible explicit form order qualify mechanically; generic concepts can add an explicitly named raw proxy only without stripping a conflicting preparation qualifier. Foundation priority was fixed up front; same-priority alternatives are refused. These are mechanically joined records, not independently adjudicated exact food identities; no imputation or chemistry-as-suitability claim.

| Source-only gate | Count |
| --- | ---: |
| Starting T395 ingredients | 6,633 |
| Unique finite Epicure rows | 960 |
| Unique native FooDB Food matches, independent of Epicure | 365 |
| Epicure + unique FooDB Food | 268 |
| Epicure + native compound records | 267 |
| Exact-form complete nutrition | 7 |
| Added explicitly labeled raw proxies | 22 |

At the nutrition gate, **238 of 267** fell short: 227 had no eligible descriptor under the frozen rule, 10 had descriptors but lacked complete values, and one remained nonunique. The raw-proxy-inclusive frame has a union of 6,776 native compound IDs. The private cohort was written and hashed before the topology pass: SHA-256 `3f5167816f312cba3c04f4df035b7877da6ab8019509a5f745b6b4681afd0280`; rule/replay SHA-256 `fa10c86b1d3a30b1c72e96094c6e39efe7039ca439c5b0a4b930b7b010346dd1`.

## Pinned train-only topology and fairness

| Frozen profile | Nodes | Non-isolated | Train observations | Directed / unordered pairs |
| --- | ---: | ---: | ---: | ---: |
| Exact-form | 7 | 2 | 1 | 1 / 1 |
| Exact-form + raw proxy | 29 | 8 | 36 | 10 / 7 |

The separate pair pass verified edge/evidence bytes and exact train-source provenance/counts. Reciprocal directions were grouped before deterministic five-fold allocation. Exact-form has no train pairs in any fold. The proxy profile has 4 train groups per fold, 1–2 validation and 1–2 held-out groups; only **5/10** held-out directions have both endpoints seen in that fold's training graph. A single pooled unordered group is 14.3 percentage points before shared-node or recipe-context dependencies. For scale only, an optimistic independent-pair normal approximation at 80% power, two-sided 5%, fixed 10% discordance would require about 307 pairs for a five-point effect (865 for three points); these are assumed sensitivity values, not fitted power or approval criteria. This snapshot has seven pairs. No meaningful comparison is supported.

The binding issue in this run is independently justified cross-source coverage, especially eligible USDA descriptions after the available semantic/chemical intersection, not the historical feature width. A broader prospective cohort must establish permissions and source identity before inspecting edges, keep reciprocal pairs and recipe context from leaking, and give gated and concat arms the same three-source features, splits, candidates, training budget and evaluator. No training, scores, raw rows or source identities were published.
