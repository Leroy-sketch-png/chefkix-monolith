# L-01 · USDA-native three-block expert-food audit (2026-12-10)

**No-go for training or a +5 pp claim on this frame.** Native chemistry coverage is real, independent of the earlier GISMo/FooDB intersection, but 108 strict unordered pairs are too few, and the expert outcomes themselves were informed by nutrition.

Started with all 785 native USDA NDB endpoints in the [pinned expert release](lead-l01-native-nutrition-id-sources-20261210.md). Before building pair memberships, froze exact NDB→FDC IDs, source descriptions, masks and feature values at SHA-256 `82f2a97f1b4b230a26a5d0ed1c7222ca2a1e64b7e309ae09e67ea140bc539da0`. Endpoint IDs were read separately from the two columns to define the universe; no pair memberships or scores were used for inclusion. This was not a blind replication of the already known total pair count.

- **Semantic:** 785/785 official SR descriptions; normalized word unigram/bigram counts in 512 SHA-256 buckets. This is a reproducible lexical representation of source semantics, not a pretrained embedding. It uses no label, candidate list, or graph features.
- **Nutrition:** 746/785 have complete, unique finite nonnegative protein, fat, carbohydrate, energy and fiber on the pinned FDC basis. The frozen JSON rule caption says “four”; the executed predicate uses all **five** IDs and verifies every declared unit before deciding completeness.
- **Chemistry:** no documented SR/NDB key in the local FooDB food schema. Instead used the [USDA flavonoid database release 3.3](https://catalog.data.gov/dataset/usda-database-for-the-flavonoid-content-of-selected-foods-release-3-3-march-2018), CC0 as cataloged, ACCDB SHA-256 `12c19c3638b6b8e434824486369069f3b38a9c426d5f726ec7b4deb0248846e3`. Joined `FOOD_DES` and `FLAV_DAT` by native NDB, and `NUTR_DEF` by compound number. Retained positive finite summary values with positive data-point counts, mg per 100 g. This is sparse flavonoid coverage, not an exhaustive chemical profile; missing/zero values were not treated as measured absence or imputed.

115/785 had chemistry and exact normalized form-description agreement; 137/785 had positive chemistry on the same native ID when descriptor differences were allowed. The latter is only a mapping sensitivity, not accepted form equivalence. Five hash-group folds keep reciprocal directions together; validation and training omit each held-out unordered pair. Endpoint counts below use only that fold's training pairs.

| Scope | Three-block nodes | Directed pairs | Unordered held-out pairs | Per-fold held out | 0 / 1 / 2 train-seen endpoints | Detectable gain, pp (10% / 30% / 50% discordance) |
| --- | ---: | ---: | ---: | --- | --- | --- |
| Strict form agreement | 113 | 148 | 108 | 21–22 | 9 / 38 / 61 | 8.5 / 14.8 / 19.1 |
| Same-ID sensitivity | 135 | 197 | 147 | 29–30 | 7 / 40 / 100 | 7.3 / 12.7 / 16.3 |

Optimistic paired Hit@K sensitivity assumes independent unordered pairs, two-sided 5% alpha, 80% power, and hypothetical discordance; reused endpoints and overlapping training can make precision worse. Neither scope meets +5 pp even at 10% discordance. The expert labels also explicitly use nutrition criteria, so even adequate power would not establish improvement on independently observed cook swaps. No training, scores, or BB-01 changes.
