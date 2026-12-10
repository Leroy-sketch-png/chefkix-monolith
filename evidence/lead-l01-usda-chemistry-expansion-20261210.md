# L-01 · USDA-native chemistry expansion (2026-12-10)

**No-go for training on this cohort.** Expanding beyond [flavonoid-only chemistry](lead-l01-native-sr-chemistry-feasibility-20261210.md) adds 98 strict unordered expert pairs (108 → 206). The broader same-ID sensitivity reaches 280, but neither meets the +5 pp screen, even under optimistic assumptions.

Verified the prior feature frame, retained its exact NDB→FDC links, five nutrition inputs and lexical semantic representation, then froze new source-only profiles at SHA-256 `b4e795befd6da27ba1232e8b137968050a96503e16e8509fdeb423b9e708f0ca` before recounting pair membership. Added positive finite compound/component values with positive sample counts and native mg/100 g basis, namespaced by source/code; removed duplicate identical values and excluded conflicting duplicates, totals, and zero/missing values. No fuzzy mapping or reuse of five nutrition inputs as chemistry. SR carotenoids were not duplicated into the union. Strict matches require both same native NDB and normalized descriptor agreement; differing descriptions on a shared ID are a sensitivity, not accepted form equivalence.

Sources actually read:

- [Isoflavone r2.1](https://catalog.data.gov/dataset/usda-database-for-the-isoflavone-content-of-selected-foods-release-2-1-november-2015), ACCDB SHA-256 `6b56a73dfcd23512664afc97ed8a6efd994d6828b465341f8b18740512d942d6`: `FOOD_DES` + `ISFL_DAT` + `NUTR_DEF`; individual named analytes, not total isoflavones.
- [Proanthocyanidin r2.1](https://www.ars.usda.gov/northeast-area/beltsville-md-bhnrc/beltsville-human-nutrition-research-center/methods-and-application-of-food-composition-laboratory/mafcl-site-pages/proanthocyanidin/), ACCDB SHA-256 `153117375741555dfacc40d8c7fddc3a21828208385a55400f9ba29643092d13`: `FOOD_DES` + `PA_DAT` + `NUTR_DEF`; measured-source oligomer/polymer groups, not individual molecular identities.
- [Choline r2](https://catalog.data.gov/dataset/usda-database-for-the-choline-content-of-common-foods-release-2-2008), ZIP SHA-256 `84bc4ebff4b1fe5b7825c986279f46d40a43cb1bda749a699c1097811487cb8d`: `FOOD_DES.txt` + `NUT_DATA.txt` + `NUTR_DEF.txt`; codes 450–455, not calculated total choline.

These releases publish analytical-source summaries, not raw assay observations. Isoflavone and PA documentation allow aggregation and lower-limit handling; the positive-summary filter does not prove every contributing sample was directly quantified or eliminate threshold estimates. No release-wide imputation workbook was used. Composition of these classes is not flavor similarity or evidence of culinary substitutability.

| Added to strict flavonoid baseline | New eligible nodes | Directed pairs | Unordered pairs | Increment vs 108 |
| --- | ---: | ---: | ---: | ---: |
| Isoflavones alone | 38 | 184 | 140 | +32 |
| Proanthocyanidins alone | 8 | 159 | 116 | +8 |
| Choline components alone | 51 | 241 | 174 | +66 |
| Union (deduplicated, including cross-source endpoints) | 82 | 275 | 206 | +98 |

| Union scope | Eligible nodes | Directed / unordered | Held out per fold | 0 / 1 / 2 train-seen endpoints | Detectable gain, pp (10% / 30% / 50% discordance) |
| --- | ---: | ---: | ---: | ---: | --- |
| Strict descriptor agreement | 195 | 275 / 206 | 41–42 | 9 / 63 / 134 | 6.2 / 10.7 / 13.8 |
| Same-ID sensitivity | 246 | 363 / 280 | 56 | 14 / 88 / 178 | 5.3 / 9.2 / 11.8 |

Five hash-group folds keep reciprocal directions together; test/validation/train groups are disjoint in each fold. Detectable gain assumes independent unordered pairs, two-sided 5% alpha, 80% power and hypothetical discordance, not measured precision. The same-ID sensitivity added 133 over its own 147-pair baseline; it does not relax the strict primary rule. The expert labels remain nutrition-informed, so this expansion would not establish improvement on independently observed cook swaps even if the power gate passed. No training, scores, or BB-01 changes.
