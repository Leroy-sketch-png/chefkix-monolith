# L-01 · T395 missing-source fusion feasibility (2026-12-10)

**No-go for an informative nutrition-inclusive gated-vs-concat comparison on this frame.** No scores, model runs, or external evaluation. This extends the [native source audit](lead-l01-t395-native-feasibility-20261210.md), not the historical complete-case D2 design.

Frozen before this topology replay: source-frame SHA-256 `3f5167816f312cba3c04f4df035b7877da6ab8019509a5f745b6b4681afd0280`; mask/rule frame SHA-256 `ed4d1ef7d5e6566b8a10fe4c59249ce1e3c332e69c1f25757367668222b11d8f`. The replay verified the T395 bundle, manifest, edges, and train observation evidence pins from the native audit. The rule needs a unique finite nonzero Epicure semantic anchor and at least one independently verified auxiliary block. C = native recorded FooDB compounds, not quantities or inferred absences; N = unique exact-form complete FDC record in declared units/basis. Raw proxy N is a separate sensitivity. Of 960 S anchors, 267 have C; 7 of those have exact N, or 29 including proxies. The inherited FDC search was restricted to the S+FooDB candidate frame: potentially valid nutrition-only rows outside it are **unmeasured**, not absent. The 693 other anchors were not promoted by imputing an auxiliary source.

Both proposed arms would see identical encoders, inputs, observed-block masks, learned missing-block tokens (no fabricated values), candidate universe, training-only message graph, splits, evaluator, seeds and budget; only fusion changes. Semantic-only on the same frame is diagnostic, not a substituted primary comparator. Freeze the candidate universe and score each unordered group once for the primary paired Hit@K comparison, averaging directions within group if both are observed; MRR is secondary. The optimistic binary planning approximation below treats each group as one paired binary result. This replay did not implement training or evaluate either arm.

Pooled across five folds, each with 528 train / 132 validation / 165 test unordered groups. Reciprocal directions and repeat observations stay together. Endpoint support counts membership in that fold's training groups only.

| Nutrition mask | Endpoint masks | Held-out pairs | Training endpoints: 0 / 1 / 2 | Original observations | Repeated groups / extra observations |
| --- | --- | ---: | ---: | ---: | ---: |
| Exact only | SC / SC | 791 | 1 / 50 / 740 | 4,097 | 339 / 3,306 |
| Exact only | SC / SCN | 33 | 0 / 2 / 31 | 409 | 16 / 376 |
| Exact only | SCN / SCN | 1 | 0 / 1 / 0 | 1 | 0 / 0 |
| Raw proxy sensitivity | SC / SC | 714 | 0 / 44 / 670 | 3,895 | 308 / 3,181 |
| Raw proxy sensitivity | SC / SCN | 104 | 1 / 8 / 95 | 576 | 42 / 472 |
| Raw proxy sensitivity | SCN / SCN | 7 | 0 / 1 / 6 | 36 | 5 / 29 |

Both masks cover the same 825 unordered pairs, 1,016 directions and 4,507 source observations. 771/825 have both endpoints previously seen in training, 53 have one, and one has neither. “Held out” means unseen pair in the fold, not unseen ingredient, unseen context, or independent external validation. Repeat observations do not increase the independent denominator.

Planning threshold frozen before this replay: **+5 percentage points** absolute paired Hit@K gain as a practically meaningful change for this feasibility screen, not a thesis amendment. With two-sided 5% alpha, 80% power, independent pairs, and assumed arm discordance 10% / 30% / 50%, the normal approximation gives detectable gains of 3.1 / 5.3 / 6.9 points for 825 pairs; roughly 314 / 942 / 1,570 pairs would be needed for +5 points. Discordance is assumed, not observed. Shared ingredients and overlapping fold training make this optimistic. At even 10% discordance the indicative detectable gain is about 15 points on the 34 exact nutrition-bearing pairs (small-sample approximation, not a guarantee); including raw proxies brings this to about 8 points on 111 pairs. A whole-frame gain would not isolate nutrition, and almost all pairs have no exact nutrition at either endpoint (791/825).

**Reopen** if an independent source-only extension verifies enough nutrition-bearing pairs under an unchanged split/effect criterion, including a direct search for nutrition-only anchors. A narrower semantic+chemistry study is a legitimate separate question, not evidence for the proposal's three-source contrast. No BB-01 work.
