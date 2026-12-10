# L-01 · Locked fresh-pair HGAT results (2026-12-10)

**On the strict fresh test, gated HGAT ranked better than concat but worse than semantic-only. It beat both only in the broader same-ID sensitivity.** This was real typed node/relation attention, not the earlier mean aggregator. The test is descriptive and underpowered; neither scope reached the prespecified +5 pp practical difference on primary Hit@10.

Published the [locked protocol](lead-l01-locked-hgat-protocol-20261210.md) at commit `111a5f5a8adf20e5c8e9226de96af30df8934e07` before training. Ran once on CPU, PyTorch 2.9.0, using `python tmp/l01-actual-hgat-20261210.py feee01158589e7c275e5e2f34f4f26ec1b1f8c4b7ad08cb4dbad7c1ce420647a`. The runner verified the executable pin and test-list hashes, checked no held-out/dev swap edge entered message passing, checked ranks against the exact candidate denominators, and emitted result SHA-256 `2de96c73c1b7e8ed92b6277df1dbc35b80ae72de3c1460a04ab8915393797212`. No score-based retuning or rerun. The pinned executable and feature/test frames remain local; only aggregates are published.

The strict set contains 37 unordered groups (42 directions, 246 non-self candidates per query). Sensitivity contains 43 groups (48 directions, 281 candidates). Training endpoints per test group (0 / 1 / 2): 10 / 27 / 0 strict; 10 / 33 / 0 sensitivity. All 280 earlier scored groups remain outside test. Across three seeds, results are group-macro averages; MRR is shown ×100.

| Scope | Arm | Hit@1 | Hit@5 | Hit@10 | MRR ×100 |
| --- | --- | ---: | ---: | ---: | ---: |
| Strict | Gated HGAT | 0.00 | 1.80 | 3.15 | 2.23 |
| | Attentive concat | 0.00 | 0.90 | 0.90 | 1.70 |
| | Semantic-only | 0.00 | 3.15 | 4.05 | 2.49 |
| Same-ID sensitivity | Gated HGAT | 0.00 | 1.55 | 2.71 | 2.13 |
| | Attentive concat | 0.00 | 0.00 | 0.00 | 1.33 |
| | Semantic-only | 0.00 | 0.00 | 0.39 | 1.29 |

| Scope | Gated minus | Δ Hit@1 / Hit@5 / Hit@10 / MRR ×100 | 95% paired bootstrap interval for Δ Hit@10 |
| --- | --- | --- | --- |
| Strict | Concat | 0.00 / +0.90 / +2.25 / +0.53 | −1.35 to +6.77 pp |
| Strict | Semantic-only | 0.00 / −1.35 / −0.90 / −0.25 | −3.60 to +1.80 pp |
| Sensitivity | Concat | 0.00 / +1.55 / +2.71 / +0.80 | 0.00 to +6.59 pp |
| Sensitivity | Semantic-only | 0.00 / +1.55 / +2.33 / +0.84 | 0.00 to +6.20 pp |

All primary intervals include zero (some at the boundary). Sparse successes and shared endpoints limit the 5,000-group-resample intervals; the all-zero Hit@1 does not demonstrate equivalence. Sensitivity changes both the candidate set and which forms are admitted. No claim of benefit on actual cook swaps: the labels are nutrition-informed expert judgments and test pairs are unscored but from a previously inspected catalog. No BB-01 changes.
