# L-01 · Independent USDA coverage ruling (2026-12-10)

**No-go remains for a nutrition-inclusive comparison on the audited T395 source frame.** The direct USDA scan now includes all 960 unique finite semantic anchors, regardless of FooDB availability. This closes the selection limitation of the [initial mask replay](lead-l01-t395-missing-source-feasibility-20261210.md) for the pinned USDA releases and matching rules, not for arbitrary future sources or mappings.

Reused the native frozen source frame and byte-verified its USDA Foundation and SR Legacy index and all six food/nutrient/food_nutrient input CSVs. Verified declared units and required complete, unique, nonnegative finite values; exact descriptor/form takes precedence, and a bounded raw-profile proxy is sensitivity only. Confirmed that every existing compound-bearing row kept its prior USDA disposition. Before reading edges, froze private masks and selected USDA record lineage at SHA-256 `11868c6bb8346beae789320c9b3a4d0d1a122d7ec521aa268c04d9120696d9bd`. No rows published. The same five-fold unordered pair grouping/validation rule, T395 train-only edge/evidence pins, identical-input arm design, and predeclared +5 pp Hit@K screen were reused.

| Coverage | Eligible anchors | Nutrition-only auxiliary anchors | Unique held-out pairs | With nutrition at either endpoint | Original observations (not independent) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous exact | 267 | not audited | 825 | 34 | 4,507 |
| Independent USDA exact | 270 | 3 | 832 | 41 | 4,629 |
| Previous raw proxy sensitivity | 267 | not audited | 825 | 111 | 4,507 |
| Independent USDA raw proxy sensitivity | 277 | 10 | 883 | 169 | 4,773 |

Expanded exact endpoint patterns: SC/SC 791, SC/SCN 33, SC/SN 7, SCN/SCN 1. Proxy sensitivity: SC/SC 714, SC/SCN 104, SC/SN 47, SCN/SCN 7, SCN/SN 10, SN/SN 1 (S semantic, C compounds, N nutrition). Held-out fold sizes 166–167 exact and 176–177 with proxies. Training endpoint support 0/1/2 = 1/64/767 exact and 0/53/830 with proxies; 358 and 379 groups respectively had repeated source observations, including reciprocal directions where present. These are held-out pairs within train-source observations, not external validation.

Under the same optimistic independent-pair approximation (two-sided 5% alpha, 80% power, 30% assumed discordance), full-frame detectable gain stays 5.3 pp exact and moves from 5.3 to 5.2 pp with proxies, still above +5 pp. Nutrition-bearing subsets are much smaller: approximately 24 pp for 41 exact groups and 12 pp for 169 proxy-inclusive groups at that same assumed discordance. Discordance was not measured; shared ingredients and overlap in fold training make these estimates optimistic. The full-frame result could not isolate what nutrition adds.

Close this feasibility route without training, further post-count intersections, or a three-source success claim. Reopen only if materially new permitted independent source coverage is available before evaluation design is frozen. No BB-01 change.
