# L-01 · Frozen exploratory USDA expert-pair benchmark (2026-12-10)

**Gating improved Hit@10 and MRR over concatenation in both scopes, but did not beat semantic-only on either metric.** The improvement over concat was below +5 percentage points at every Hit@K. Do not promote this exploratory run to the proposal's HGAT result or tune on these folds.

## Frozen execution

Inputs: expert CSV `5b3d6da07564893af2ff00daeeba8ba1bddfbdaca5f99066e86579eb57ec35db`, [SR feature frame](lead-l01-native-sr-chemistry-feasibility-20261210.md) `82f2a97f1b4b230a26a5d0ed1c7222ca2a1e64b7e309ae09e67ea140bc539da0`, [chemical expansion](lead-l01-usda-chemistry-expansion-20261210.md) `b4e795befd6da27ba1232e8b137968050a96503e16e8509fdeb423b9e708f0ca`. Before scores, froze executable SHA-256 `ba77fff59986527dfa17cc9e51e8ad9135ccd4250664d7d38729c2fcf2581649` and manifest `2fe603f043f5e3dc5fc98bb67cdceede7d9ec24e3e1bbe6e222bf5557546c363`. Exact local replay: `python tmp/l01-sr-exploratory-20261210.py freeze` once, then `python tmp/l01-sr-exploratory-20261210.py 2fe603f043f5e3dc5fc98bb67cdceede7d9ec24e3e1bbe6e222bf5557546c363` on the pinned frames (PyTorch 2.9.0 CPU); output SHA-256 `1e9d452952a92e0098d9aa126b4d0d7db3ed73cf7efab8a85f60cf52031dfced`. Executable and row-level frames remain local; this receipt publishes aggregates only.

Strict: 195 nodes, 275 directions, 206 unordered groups, 194 non-self candidates per query. Same-ID sensitivity: 246 nodes, 363 directions, 280 groups, 245 candidates. Shared 206 groups had identical fold assignments. The next fold was validation and excluded from training; no validation tuning or epoch selection. Train-only, undirected normalized adjacency for one-hop residual mean aggregation; no held-out or validation edge in message passing. FDC/lexical/chemistry features used fixed log1p, hashed value and observed-mask channels (hash buckets can collide), and training-endpoint RMS only. Unknown candidates were not filtered with held-out labels.

**Model is a lightweight mean graph encoder, not HGAT.** Three width-64 inputs, width-32 encoders and common fusion/readout; gating adds a 99-parameter softmax gate before concatenated projection. Semantic-only repeats lexical input across its three encoders to match concat capacity. All arms used 30 fixed AdamW epochs, seeds 31/67/101, LR 0.003, weight decay 0.001, identical splits/candidates within scope. No rerun after scores. All reported ranks checked for valid range; macro within unordered pair, pooled by pair count, then seed averaged. Cross-scope shared-pair scores still have different candidate pools and training graphs.

## Results

Metrics in percent, including 100×MRR.

| Scope | Arm | Hit@1 | Hit@5 | Hit@10 | MRR |
| --- | --- | ---: | ---: | ---: | ---: |
| Strict | Gating | 2.18 | 11.33 | 21.44 | 8.59 |
| | Concat | 2.27 | 8.41 | 17.88 | 7.85 |
| | Semantic-only | 2.27 | 14.64 | 26.46 | 10.01 |
| Sensitivity | Gating | 1.79 | 8.27 | 16.13 | 6.89 |
| | Concat | 1.79 | 8.15 | 14.52 | 6.56 |
| | Semantic-only | 1.43 | 10.60 | 19.70 | 7.45 |
| Sensitivity model, shared strict pairs only | Gating | 2.10 | 9.22 | 18.93 | 7.74 |
| | Concat | 1.78 | 10.11 | 17.56 | 7.45 |
| | Semantic-only | 1.62 | 12.78 | 23.87 | 8.66 |

Gating-minus-baseline deltas are percentage points. Fold consistency cells are wins/ties/losses from the unrounded within-fold scores, in Hit@1 / Hit@5 / Hit@10 / MRR order. Strict held-out groups per fold: 42/41/41/41/41 (directions 56/57/53/53/56); sensitivity: 57/56/56/56/55 (directions 74/76/71/70/72).

| Scope | Baseline | Δ Hit@1 / Hit@5 / Hit@10 / MRR | Fold consistency (same order) |
| --- | --- | --- | --- |
| Strict | Concat | −0.08 / +2.91 / +3.56 / +0.74 | 3/0/2 · 4/1/0 · 5/0/0 · 4/0/1 |
| Strict | Semantic | −0.08 / −3.32 / −5.02 / −1.42 | 2/0/3 · 1/0/4 · 1/0/4 · 1/0/4 |
| Sensitivity | Concat | 0.00 / +0.12 / +1.61 / +0.34 | 3/1/1 · 3/0/2 · 3/0/2 · 4/0/1 |
| Sensitivity | Semantic | +0.36 / −2.32 / −3.57 / −0.55 | 2/0/3 · 1/0/4 · 1/0/4 · 2/0/3 |
| Shared pairs in sensitivity | Concat | +0.32 / −0.89 / +1.38 / +0.29 | 3/2/0 · 2/0/3 · 3/0/2 · 4/0/1 |
| Shared pairs in sensitivity | Semantic | +0.49 / −3.56 / −4.94 / −0.92 | 3/0/2 · 0/0/5 · 1/0/4 · 1/0/4 |

Expert labels were informed by nutrition; this is not an independent observed-swap outcome. Sparse measured-source chemistry and partial description agreement are additional limits. The earlier power screen remains a limit, not a retroactive hypothesis test. No BB-01 change.
