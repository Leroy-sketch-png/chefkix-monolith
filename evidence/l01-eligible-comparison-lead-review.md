# L-01: did standardizing inputs reverse the ranking result?

No, on this development split. Aggregate receipt review; no retraining or independent replication.

| Input | Gated minus concat, mean Hit@1 (percentage points) | Seeds favoring gated | SHA-256 of eligible-comparison.json |
|---|---:|---:|---|
| Original | -1.81 | 0/5 | 08f4fd76a1ffd8e2a7db689e01e57748ebbf1bdcbf3b43932e1c3a8cc8f1c349 |
| Standardized | -1.67 | 0/5 | 589eb03cd231a3607eb5167adcf267bb4adc3cd49933d5f10946796e183139a9 |

Receipts: monolith model-comparison worktree, under evidence/l50-eligible-20261207 and evidence/l50-eligible-standardized-20261207 respectively. Same reported test counts: 138 repeated, 6 unseen. Five seeds are not five independent cohorts. This does not establish general inferiority of gating or resolve its internal mechanism.

The standardized receipt reports 95 of 1,152 training edges removed before message passing by the held-out-pair guard, leaving 1,057. That guard concerns the graph used to pass information, not all uses of supervised training labels. Do not cite it as a split-wide leakage audit. Neither receipt establishes the full thesis comparison: restricted 266-node catalog, no nutrition block, development rather than independent benchmark labels.

## Later five-fold comparison (December 8)

The later five-fold comparison on the original eligible graph reports 1,440 pooled cases. Do not generalize the single-split loss to every training protocol:

| Training protocol | Gated minus concat, Hit@1 (pp) | Seeds favoring gated | Folds favoring gated | MRR difference |
|---|---:|---:|---:|---:|
| Fixed 30 epochs | -0.85 | 0/5 | 0/5 | -0.0068 |
| Validation-selected epoch | +0.38 | 3/5 | 1/5 | +0.0143 |

Neither protocol satisfies the comparison's improvement criteria. Validation selection changes the direction of the mean; it does not establish a robust gain. Under that protocol semantic-only also has higher mean Hit@1 than gated (2.36% vs 2.19%). Keep concat as a comparator; do not present it as universally superior either.

Source: evidence/l50-crossfit-confirm-20261208/{crossfit.json,report.md,audit.json}. Cross-fit JSON SHA-256 independently matched the saved audit: e7f4e47c5c5d4cd1e30dd1a31a866d2791e8d4357e15943caa63a512d7b77d1b. The saved audit reports 5,765 checks and no failures; this review did not retrain the models.

Terminology: the original single-split builder (tools/research/l50/arm_comparison.py, split_edges) labels a test case by whether its **target** occurs among training targets, not whether the **source-target pair** occurred. Report the 138/6 as seen-target/unseen-target counts. Do not map these to the thesis pair strata.
