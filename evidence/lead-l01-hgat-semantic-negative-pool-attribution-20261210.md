# L-01 · Semantic-only negative-pool attribution

**Broadening the training negative pool alone moved all three traced semantic-only directions out of the top 10.** Expanding the node universe, changing chemistry values/masks, and using the broader initialization dimensions did not change any strict rank under otherwise strict training conditions. The full broad graph/label change partially recovered ranks but did not return those three directions to the top 10.

Strict control reproduced **126/126** saved semantic ranks before any bridge ran; broad endpoint reproduced **126/126** afterward, and broad training with narrow evaluation matched the prior factorial ranks **126/126**. Exact original executable, locked manifest, original rank log and factorial log were digest-verified. All bridges reused the three original seeds, original optimizer/budget, same shared test directions and deterministic tie-breaking. The local executable `tmp/l01-hgat-semantic-attribution-20261210.py` has SHA-256 `82a11f665ecf04ae54fc725b606fd683bf4522f2ab045942784d54947cec15d3`; private rank-log SHA-256 `a4662fc07566ce62411ecce3ff1f48d3c43d994e960cdecbf572464c577e00bf`. The targeted cases were the three original semantic losses already outside the top 10 when broad scores were reranked against the narrow pool. This diagnostic is post-hoc; no hyperparameter retuning.

| Bridge, in comparison order | Training candidate nodes (self excluded per query) | Focus ranks (seeds 31 / 31 / 67) | Semantic Hit@10 on all 37 shared pairs |
| --- | ---: | --- | ---: |
| Original strict | 143 | 4 / 8 / 3 | 4.05% |
| Add 35 nodes; preserve strict negatives, labels/messages and narrow eval pool | 143 | 4 / 8 / 3 | 4.05% |
| Use broad initialization dimensions only | 143 | 4 / 8 / 3 | 4.05% |
| Broaden training negatives only; preserve 245 positive directions, swap adjacency and narrow eval pool | 179 | 147 / 152 / 164 | 0.00% |
| Broad initialization dimensions plus broadened negatives | 179 | 147 / 152 / 164 | 0.00% |
| Also broaden training labels and swap messages to original broad (289 directions); narrow evaluation | 179 | 17 / 28 / 163 | 2.25% |
| Original broad evaluation pool | 179 | 17 / 29 / 194 | 0.45% |

All 247 shared lexical feature rows were bit-identical. Chemistry masks differ (1,393 vs 1,748 observed entries), but zeroing chemistry and nutrition values and inverting masks gave bit-identical logits in every tested semantic arm/seed. The disabled property modules and embeddings had no gradients. Compound dimension stayed 42 and active initialization witness hashes were identical; alternate initialization dimensions changed zero of 126 ranks with either negative mask. Expanding the universe alone changed zero ranks. Expanding negatives changed 126/126 and removed five directional-seed hits with no gains at that bridge. In semantic-only the mask is active for the softmax training denominator, not for chemistry message passing.

The [prior factorial](lead-l01-hgat-controlled-rank-attribution-20261210.md) independently separated labels and swap messages under broad negatives. This bridge shows that the strict-diagonal failure there was already reproduced by the negative-pool change alone, not by extra feature rows or chemistry. It does not estimate an order-invariant share of the historical flip: broad labels/messages interacted with the changed negatives, the broader candidate rerank can still affect other directions, and this was a selected three-case diagnostic within a small nutrition-informed expert set. No raw IDs, tuning, or BB-01 changes.
