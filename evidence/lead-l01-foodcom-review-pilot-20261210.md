# L-01 · Fresh Food.com directional review pilot (2026-12-10)

**Do not scale this extraction-and-matching workflow.** On a frozen draw of 16 directional reports, adding verbatim ingredient-form wording resolved one endpoint, but yielded no additional pairs with verified nutrition at both ends. The prespecified scaling threshold was four net new unique unordered pairs. This is an exploratory development diagnostic, not a recovery of historical DIISH rows or a measurement of generalization.

Recipient attested local thesis use of the original Food.com review corpus is permitted; this is not independent legal review or redistribution permission. Downloaded only `RAW_interactions.csv` from the [original authors' dataset listing](https://www.kaggle.com/datasets/shuyangli94/food-com-recipes-and-user-interactions). Archive SHA-256 `44780256d8c496624a22e51b612bc31f6dd208d9029d8b4097fff06876a91b1c`; member SHA-256 `4e278d2f687b1020f5694e51003a7d6174344b51aebbdf4530de88b5c6a78ee4`. Stored the archive with restricted local access. No raw quotes, review IDs, or content hashes tied to individuals were exported.

Before USDA lookup, scanned 1,132,367 reviews, finding 6,091 candidates under three literal first-person past-tense patterns with one directional original→replacement extraction per review and bounded spans. Drew 16 by lowest salted hash of pinned CSV ordinal plus review-content hash; rules digest `97830e7c318e9f3f702db19d27e19f25a465f187791ebcac274bc02b11171468`, private sample/direction digest `aedefb126d8c36fd808017a0fe818d4e5b72084c8fe27e597bfb3e138c0623a7`. All 16 directions and unordered span pairs were unique. The source ordinal and hash bind the report in this snapshot, not a platform-wide review ID. Pattern selection captures self-reported changes, not independent confirmation of what was cooked.

Compared the same endpoints using form tokens removed versus original form tokens retained in the matched report spans. This is a form-word ablation, not arbitrary inference from the rest of the review. Required unique exact descriptor/form and complete native FDC nutrients in verified units per 100 g, using the same two byte-pinned releases as the [independent USDA scan](lead-l01-t395-independent-usda-20261210.md). One sampled report changed the literal lookup when form was retained.

| Arm | Both endpoints | One endpoint | Neither | Ambiguous endpoints | Unresolved endpoints |
| --- | ---: | ---: | ---: | ---: | ---: |
| Names only | 0 | 0 | 16 | 0 | 32 |
| Report wording | 0 | 1 | 15 | 0 | 31 |

Unique both-end pairs: 0 before, 0 after, 0 gained, 0 lost. No candidate advances to semantic/FooDB pair alignment or power analysis. No model scores, training, or BB-01 changes.
