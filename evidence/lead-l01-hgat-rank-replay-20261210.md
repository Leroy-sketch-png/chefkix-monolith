# L-01 · Instrumented HGAT replay and exact shared-pair decomposition

**The six additional pairs produced no Hit@10 successes in either arm.** On the 37 shared pairs, gated-minus-semantic changes from **−0.9009 pp** in the strict run to **+2.7027 pp** in the broader run. This change is driven by fewer semantic-only hits; gating's pair-weighted Hit@10 count was unchanged.

Authorized logging-only replay of the [locked protocol](lead-l01-locked-hgat-protocol-20261210.md): verified executable, manifest and all local feature pins, Python 3.10.11, PyTorch 2.9.0+cpu, NumPy 2.2.6; kept candidate order, original deterministic seeds, training, and evaluation unchanged. The replay JSON was byte-identical to the original result `2de96c73c1b7e8ed92b6277df1dbc35b80ae72de3c1460a04ab8915393797212`. An independent reducer reconstructed every arm metric, comparator delta, and percentile interval with max absolute discrepancy **8.89e−16** percentage points. The 810 rank rows (scope, candidate count, pair, direction, seed, arm, rank) are stored in a restricted, non-Git local folder; SHA-256 `b9378c5a4112ee29f3dea4c1d331dbfd5fa78a36b1ffdd69cdbd1b792f45f360`. No IDs or ranks are published.

| Test slice | Groups | Gated / semantic pair-weighted hit sums | Gated minus semantic Hit@10 |
| --- | ---: | --- | ---: |
| Strict, shared | 37 | 7/6 / 3/2 | −0.9009 pp |
| Broad, same shared pairs | 37 | 7/6 / 1/6 | +2.7027 pp |
| Broad, additional pairs | 6 | 0 / 0 | 0.0000 pp |
| Broad, all | 43 | 7/6 / 1/6 | +2.3256 pp |

Exact weighted decomposition of broad minus strict: **+3.1008 pp shared-performance change** `(37/43) × (+2.7027 − (−0.9009))`, plus **+0.1257 pp changed-mix contribution** `(6/43) × (0 − (−0.9009))`, totaling **+3.2265 pp**. The mix term dilutes a negative strict baseline; it does not mean the additional pairs improved. Correction: the earlier +1.94 pp was an arithmetic error (`7/6 − 1/6` is 1, not 5/6); the original +2.33 pp result is correct.

Across strict→broad on shared pairs, gains/losses crossing rank 10 by seed 31/67/101: gating **0/0, 1/1, 0/0**; semantic **0/2, 0/1, 0/1**. Within the strict run, gating-only/semantic-only top-10 counts were **0/1, 0/0, 1/1**; on broad shared pairs **1/0, 1/0, 1/0**; all zero on extra pairs. These directional counts are not the pair-weighted estimand.

The broad run used 281 non-self candidates and 223 train groups vs 246 and 185 in strict. The shared-pair change is therefore not an isolated effect of food-form coverage. The original whole-scope intervals include zero and do not give a cross-scope interval; this decomposition is descriptive.

Replay command from repo root: `python tools/research/l01/replay_locked_hgat_ranks.py <pinned-local-input-dir> <new-owner-restricted-output-dir>`. The input directory must contain the original pinned executable/manifest/results and four feature/earlier frames listed in the tool. The output directory must be newly prepared outside Git with access restricted to the research owner and system administrators. Use `--reduce-only` against the completed directory to independently reconstruct the aggregate without training. No tuning or BB-01 changes.
