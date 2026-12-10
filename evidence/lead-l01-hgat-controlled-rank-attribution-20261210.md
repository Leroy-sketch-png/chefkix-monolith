# L-01 · Controlled post-hoc HGAT rank attribution

**Expanding the candidate pool alone can reduce semantic-only Hit@10, but it explains only one of the four original semantic threshold losses under the matched broad scores.** The strict diagonal does not reproduce after fixing the feature universe and training negatives to broad; do not attribute the full historical shift to candidate pool or graph.

Using the [locked original ranks](lead-l01-hgat-rank-replay-20261210.md) and the exact original HGAT executable/model definitions, ran the same three seeds, initialization order, optimizer and fixed epochs. All cells use the broad node universe and exact same feature values/masks, broad train-endpoint negatives and property-node aggregation mask, scoring and stable tie-breaking. Only the earlier supervised swap labels (185 vs 223 unordered), swap-message adjacency (same two options, toggled independently), and evaluation candidate pool (246 vs 281 non-self options) varied. Both original dev/test swap sets were excluded from the matching train relations. Only the 37 shared test groups / 42 directions were evaluated. Candidate-only reranks reused the identical logits, and expansion never improved an individual rank. No retuning.

Frozen design digest `4b6b0071c4a75a9b4a17052528dd630e502da34afddf42c01c48e439a66199eb`; local executable `python tmp/l01-hgat-posthoc-20261210.py <private-rank-directory>` SHA-256 `483dd7b85dcc7232e7589fb4aadfa59b18a268e530978d53909c017e94d7c580`. Private factorial rank log: 2,016 rows, SHA-256 `110f3a996ade7fb1ddbd91ddbc935859039ee8a9cb35c631c87e0cd2bbdb1db0`. No IDs or row-level scores published.

### Hit@10 (%)

| Supervised labels | Swap messages | Evaluation pool | Gating | Semantic-only | Gated − semantic (pp) |
| --- | --- | --- | ---: | ---: | ---: |
| Strict | Strict | Narrow | 0.90 | 0.00 | +0.90 |
| Strict | Strict | Broad | 0.90 | 0.00 | +0.90 |
| Strict | Broad | Narrow | 0.90 | 1.35 | −0.45 |
| Strict | Broad | Broad | 0.90 | 0.45 | +0.45 |
| Broad | Strict | Narrow | 5.41 | 8.11 | −2.70 |
| Broad | Strict | Broad | 5.41 | 5.41 | 0.00 |
| Broad | Broad | Narrow | 3.15 | 2.25 | +0.90 |
| Broad | Broad | Broad | 3.15 | 0.45 | +2.70 |

At the narrow pool, changing labels only from the strict control moved the contrast **−3.60 pp**, changing swap messages only **−1.35 pp**, and their interaction added **+4.95 pp**. At the broad pool those terms were **−0.90 / −0.45 / +3.15 pp**. Moving both training factors together changed the contrast by **0 pp** at the narrow pool and **+1.80 pp** at the broad pool, a **+1.80 pp** bundle-by-pool interaction. These are controlled contrasts for the fixed broad features and masks, not independent causal estimates for the historical scope change.

### Rank checks and original crossings

The broad diagonal reproduced **126/126 directional seed ranks for each arm**. The strict-control diagonal matched only 1/126 gated and 0/126 semantic ranks; mean absolute rank differences were 103.74 and 107.93. Its Hit@10 contrast is +0.90 pp rather than the original −0.90 pp, a +1.80 pp residual. Fixing broad features/masks, parameter shapes and negatives was necessary for the controlled factors, but this result cannot identify the separate effects of those fixed differences.

| Original losing semantic direction (anonymous) | Seed | Original strict rank | Broad model, narrow pool | Original broad rank |
| --- | ---: | ---: | ---: | ---: |
| 1 | 31 | 4 | 17 | 17 |
| 2 | 31 | 8 | 28 | 29 |
| 3 | 67 | 3 | 163 | 194 |
| 4 | 101 | 5 | 9 | 12 |

Only the fourth loss crosses 10 when the broad model is held fixed and its pool is expanded. That rerank causes three semantic losses total (the other two are not original losing directions), zero semantic gains and no gated crossings. Under the strict training bundle the pool rerank causes zero crossings for either arm. At fixed narrow pool, broadening both training factors gives gated 4 gains/1 loss and semantic 4 gains/0 losses; at fixed broad pool, gated 4/1 and semantic 1/0. The original gated rank-3→204 loss stays outside top 10 at rank 174 on the narrow pool, while its original rank-246→2 gain stays rank 2.

This is a small in-catalog post-hoc diagnostic over nutrition-informed expert judgments, with sparse successes and shared endpoints. It supports a pool penalty conditional on broad training and interactions with supervised labels/message edges; it does not establish an effect of food-form relaxation or actual cook-swap accuracy. No BB-01 change.
