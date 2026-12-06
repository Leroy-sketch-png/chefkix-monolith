# L-02 runtime allergen-policy sentinels (2026-12-06)

Status: bounded offline implementation check; **not** a legal-compliance, clinical-safety, product-label, or recall-coverage assessment. No code, policy, labels, or production state changed.

## Exact runtime and boundary

- AI default source: `chefkix-ai-service` commit `61f37270054f8599681a31ca27aec06d5ec3cae6`; `src/allergen_safety.py` blob `0ba52a27a906816a08872cd7f5a6009608ddfc6d`.
- Caller: `src/routers/pantry.py` at the same commit; after parsing substitution candidates, `/api/v1/suggest_substitutions` passes each through `filter_substitutions` with the request's reason, dietary tags, and profile flags. The returned product status is still `check`; candidate names do not establish product ingredients or cross-contact.
- Crosswalk reference: monolith `master` commit `a4534342aab092cd1a9ca792648fde2abf3c24de`, `evidence/iron-chef-lead-member-handoff-20261105/c3/l39-jurisdiction-taxonomy-crosswalk-v1-20261112.md` (blob `2c3b5830130bbdd48fb1e27cf7223f3b1bbe00f0`). Its 13 benchmark group names are metadata, not runtime rules or ingredient-level labels.

## Deterministic sentinels

Inputs below are authored test strings, not benchmark cases or user data. “Kept” is the actual `filter_substitutions` output count for one candidate.

| Sentinel | Runtime result | What it establishes / does not establish |
|---|---|---|
| Profile `crustaceans`, proposed `mussel` (source `shrimp`) | `blocked`; kept 0 | Runtime maps both `crustaceans` and `molluscs` to one `shellfish` policy group. Reciprocal test (profile `molluscs`, proposed `shrimp`) is also `blocked`; the policy does not preserve the FDA/EU category split. This is conservative name-policy behavior, not proof either food is clinically cross-reactive. |
| Profile `cereals_gluten`, proposed `barley flour` (source `wheat flour`) | `blocked`; kept 0 | Positive control: barley maps to the shared `wheat_gluten` policy group. |
| Same profile/source, proposed `oat milk` | `allow_bounded`; kept 1 | The exact-name oat-milk exception discards `wheat_gluten`. The policy has no product-label/certification field to distinguish a particular oat product. EU guidance lists oats within “cereals containing gluten”; this is a mapping/evidence gap, not proof this authored oat-milk string contains gluten or a legal conclusion. |
| Allergy source and profile flag `sulphites`, proposed `olive oil` | `unknown`; kept 0 | The source name is outside the bounded ingredient policy, so this call abstains. `assess_substitution` accepts no amount/concentration input and has no 10 mg/kg or 10 mg/L threshold check. No sulphite-containing product was evaluated. |

The mollusc/crustacean split and oat-milk allow require an explicit policy/product-contract review before any code change. The sulphites source abstention is observed for this input but does not demonstrate threshold coverage. Recall screening was not present in this caller check and remains **not established**.

## Replay

Replay from the root of a clean AI checkout at the exact commit above; verify `git rev-parse HEAD` matches the pinned SHA before running:

```powershell
git rev-parse HEAD
$env:PYTHONPATH=(Get-Location).Path
python -c "from src.allergen_safety import assess_substitution,filter_substitutions; cases=[('crustaceans_profile_vs_mussel','shrimp','mussel',['crustaceans']),('molluscs_profile_vs_shrimp','mussel','shrimp',['molluscs']),('eu_gluten_profile_vs_oat_milk','wheat flour','oat milk',['cereals_gluten']),('eu_gluten_profile_vs_barley_flour','wheat flour','barley flour',['cereals_gluten']),('sulphites_source_quantity_absent','sulphites','olive oil',['sulphites'])]; [print(name,(a:=assess_substitution(src,cand,'allergy',allergen_flags=flags)).decision.value,'filter_kept='+str(len(filter_substitutions(src,[{'name':cand}],'allergy',allergen_flags=flags))),a.reason) for name,src,cand,flags in cases]"
```

Observed output:

```text
crustaceans_profile_vs_mussel blocked filter_kept=0
molluscs_profile_vs_shrimp blocked filter_kept=0
eu_gluten_profile_vs_oat_milk allow_bounded filter_kept=1
eu_gluten_profile_vs_barley_flour blocked filter_kept=0
sulphites_source_quantity_absent unknown filter_kept=0
```

## Official category sources checked 2026-12-06

- FDA, *Guidance for Industry: Questions and Answers Regarding Food Allergens*, Edition 5, §B.9: crustacean shellfish are major food allergens; molluscan shellfish are not within that U.S. major-allergen category. This is labeling scope, not a clinical-risk statement: <https://www.fda.gov/media/117410/download#page=11>.
- European Commission, *Allergies*, 2026 factsheet: lists gluten-containing cereals including oats; separate crustacean and mollusc categories; sulphur dioxide/sulphites above 10 mg/kg or 10 mg/L. This check did not evaluate product identity or measure concentration: <https://food.ec.europa.eu/food-safety/campaign-2026/allergies_en>.
