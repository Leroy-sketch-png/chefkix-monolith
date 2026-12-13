# Dish scanner review — 13/12/2026

Review package for the prepared-dish scanner only. This is a local diagnostic candidate, not an M-02 acceptance or production deployment claim.

## What to review

- [Current implementation report](evidence-v1/report.md): image preparation, ingredient evidence, conditional crop review, uncertainty separation, limits and test results.
- [Before/after comparison](evidence-v1/comparison.csv): exact same 10 input image hashes and name-only context.
- [Raw 10-image run](evidence-v1/predictions.json) and [three final-code checks](evidence-v1/final-policy-smoke.json): retained separately; no best-of-run aggregation.
- [Original baseline](report.md), [first retry/prompt rerun](rerun-report.md), and [name-context diagnostic](context-report.md).
- [Source URLs](sources.json), [ingredient references](labels.json) and [frozen run manifest](evidence-v1/frozen-manifest.json).

## Observed result

10/10 upgraded endpoint requests returned 200. Chicken recovered carrot instead of bell pepper; onion was removed from the omelette result; salmon no longer returned creme fraiche as visible. Core-label recall remained 24/25 before and after, with a different missed item. This is **not 96% full-ingredient accuracy** and does not demonstrate a 90% precision/recall target. Median endpoint time increased from 2,347 to 3,649 ms; only 2/10 upgraded requests were below 3 seconds.

The final three targeted checks recovered egg/mushroom, separated mayonnaise as inferred, and left blended soup with no actionable visible ingredients. Do not replace the original 10-image outcomes with these better later outcomes.

15 backend tests and 13 frontend tests passed, as did the frontend TypeScript check. These checks have also been repeated on the isolated review commits based on the newest remote heads. No browser-to-visible-substitute walkthrough, real graph/allergy API exercise, independent image cohort or production deployment was performed for this change.

## Scope and evidence provenance

Code review commits:

- [AI service](https://github.com/Leroy-sketch-png/chefkix-ai-service/commit/02fad9ffac0f6cc2319e9d824a22af5fa886e1ee) — 6 files.
- [Frontend](https://github.com/Leroy-sketch-png/chefkix-fe/commit/be41cca12aabbb5cfd2e31306ccff68c64feaebd) — 8 files.

All three repositories use branch `member/dish-scanner-review-20261213`. The monolith branch contains this report package only; it changes no Java service, settings, raw scanner or MEMBER/LEAD backlog.

The JSON/CSV/Markdown records are copied from the local evidence folder. Historical reports and receipts preserve their original run-time claims, including their earlier “not committed” status; this publication note supersedes only that publication status. Source image paths in sources.json were reduced to filenames for portability. Original photos/contact sheet are not included in this report commit; source URLs and exact input hashes are preserved. Public source/training overlap and full visual ingredient ground truth remain unverified.

The live 10-image run preceded the final coordinate/coating/puree guards; those guards have unit regressions and the three final-code live checks. Review completion is another model pass, not human verification. User-provided dish names may themselves reveal ingredients and can bias predictions. FooDB IDs are never invented by these name-normalization rules.
