# L-01 observed substitution pairs: train-only feasibility

**Decision: do not train this cohort.** [GISMo/Recipe1MSubs](https://github.com/facebookresearch/gismo) preserves extracted, directed recipe-comment substitutions; these are reported substitutions, not independent proof that the food was cooked, tasted, or found suitable. The 49,044-row train input is local and byte-pinned (`b4d58e6c6c6747671e531812393397acf75c02d2a9ce00c2edcc7794bf567c81`). The [project terms review](member-recipe1msubs-use-terms-review-20261025.md) supports private local noncommercial thesis analysis but leaves the exact pickle/comment grant unresolved. No row or context is published, and no validation or test payload was opened. This is train-only development reuse; prior split exposure remains unchanged.

## Freeze and counts

Reused the [source-only form and nutrition proxy cohort](lead-l01-concept-proxy-feasibility-20261210.md): five mechanical exact-form nodes and a separate 26-node exploratory frame with 21 explicitly labeled raw-nutrition proxies. Both require the prior source-bound Epicure-Cooc, USDA and FooDB records. Missing/ambiguous identities are excluded, and the two pair sources cannot promote a node into the cohort. A fixed exact normalized endpoint map, pair grouping, and fold rule were pinned before the edge count (private freeze SHA-256 `040977ce97a70378e26b127766bb0ad61e00da7ce63caaa044f7b0d5950e9b25`; replay SHA-256 `a4a206c373f02304c5a2d0b927474e61e44cc14a27bc57a3e6cafccb0dbed5d5`). The T395 check uses the bundle's documented lower-case `resolved` node status, plus exact unique display-name lookup for this exploratory aggregate; it is not a product identity crosswalk.

| Source boundary | Eligible / exactly joined nodes | Non-isolated nodes | Observations | Directed pairs | Unordered pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recipe1MSubs train, exact-form | 5 | 0 | 0 | 0 | 0 |
| Recipe1MSubs train, exploratory proxy | 26 | 6 | 35 | 9 | 6 |
| T395 train evidence, exact-form | 5 | 0 | 0 | 0 | 0 |
| T395 train evidence, exploratory proxy | 23 | 6 | 35 | 9 | 6 |

The [internal T395 bundle](lead-t395-runtime-recheck-20261208.md) (manifest `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1`) binds the **same Recipe1MSubs train SHA**. For the matched graph slice, all nine directions and all per-edge train observation counts were identical; retained evidence rows matched the train split, source hash and edge counts. The 35 observations are not 35 independent pairs. T395 is corroboration of the transformation, not another label source. Its three unjoined nodes do not change the nine-edge result.

A separate possible observed source is the [DIISH Food.com review subset](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2020.621766/full): the paper reports 3,313 extracted directed pairs. Its [repository](https://github.com/solashirai/FoodSubstitutionDataScripts) licenses code and points to review inputs; it does not establish permission for the exact derived payload in this project, and no pinned local subset was found. The guide-derived DIISH subsets are authored alternatives, not observations. MISKG's prior induced graph (16 directed / 11 unordered on the proxy frame) remains a separate, not source-equivalent lineage; do not pool it as observed recipe-comment evidence.

## Sensitivity and next gate

Reciprocal groups stay together in five deterministic exploratory folds. The proxy folds have 3–4 train, one validation, and 1–2 test groups; only 5 of 9 held-out directions have both endpoints in their fold's training graph, with two folds at zero. Exact-form folds are empty. On six pooled unordered groups one pair changes the rate by 16.7 percentage points, before dependence from repeated ingredients or recipes. This cannot estimate a small gating benefit or establish independent new-pair generalization.

ARCHITECT owns any next expansion: require separate permission and source identity, freeze three-feature eligibility before topology, check recipe-context and reciprocal-pair overlap, and require a meaningful paired precision target before training. Compare the same candidate universe, input preprocessing, folds, seeds and train/selection budget, without held-out edges in message passing. No results were scored and no raw observations were transferred.
