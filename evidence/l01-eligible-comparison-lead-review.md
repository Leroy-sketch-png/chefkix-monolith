# L-01: did standardizing inputs reverse the ranking result?

No, on this development split. Aggregate receipt review; no retraining or independent replication.

| Input | Gated minus concat, mean Hit@1 (percentage points) | Seeds favoring gated | SHA-256 of eligible-comparison.json |
|---|---:|---:|---|
| Original | -1.81 | 0/5 | 08f4fd76a1ffd8e2a7db689e01e57748ebbf1bdcbf3b43932e1c3a8cc8f1c349 |
| Standardized | -1.67 | 0/5 | 589eb03cd231a3607eb5167adcf267bb4adc3cd49933d5f10946796e183139a9 |

Receipts: monolith model-comparison worktree, under evidence/l50-eligible-20261207 and evidence/l50-eligible-standardized-20261207 respectively. Same reported test counts: 138 repeated, 6 unseen. Five seeds are not five independent cohorts. This does not establish general inferiority of gating or resolve its internal mechanism.

The standardized receipt reports 95 of 1,152 training edges removed before message passing by the held-out-pair guard, leaving 1,057. That guard concerns the graph used to pass information, not all uses of supervised training labels. Do not cite it as a split-wide leakage audit. Neither receipt establishes the full thesis comparison: restricted 266-node catalog, no nutrition block, development rather than independent benchmark labels.
