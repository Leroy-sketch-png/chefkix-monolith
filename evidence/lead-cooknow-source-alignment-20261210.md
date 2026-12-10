# LEAD · Cook Now source-alignment check — 2026-12-10

## Frozen case and source expectation

Selected before inspecting the UI response: public ChefKix catalog **Mushroom Risotto** (`6afd5f083c6d3b37d144bc71`). Its returned recipe has butter in the full ingredient list; step 2 uses butter with shallots while toasting rice, and step 4 adds butter off heat with Parmesan. Both steps were fetched through the public recipe-detail GET on 2026-12-10. This record has no authored step variations.

Independent comparison source: [BBC Good Food, Mushroom risotto](https://www.bbcgoodfood.com/recipes/mushroom-risotto), Barney Desmazery / Good Food magazine, October 2006. That separate formula specifies olive oil for frying onion and garlic early, then uses butter after the pan is removed from heat to finish the risotto. **Source-derived expectation:** preserve the stage distinction as a fact about that source recipe; do not transfer its oil amount or infer a direct butter-to-oil replacement for the ChefKix formula. Its own butter-finish step is the close counterexample to treating early sauté oil as a finishing-fat substitute.

## Compared product behavior

The live public knowledge GET `/api/v1/knowledge/ingredients/butter/substitutions` returned Ghee (`context: for higher heat`, numeric ratio `1.0`, with a `SOURCE_EXAMPLE` tied to a separate Butter Chicken aromatics-before-tomato source) and Coconut oil (`context: vegan baking`, numeric ratio `1.0`, no technique evidence). This saved list does not contain an olive-oil technique record for Mushroom Risotto. The ratio fields are not supported by the independent Mushroom Risotto source and are not used here as conversion evidence.

On the FE default at `c54cac545651265067941b7ff95424e84dcd13dd`, the saved evidence card requires the exact source/substitute pair and job; its automatic stage gate requires butter, garlic, and ginger before tomato. The card labels its cited example as another recipe and states it does not validate this recipe, a replacement, a ratio, or safety. Thus the Mushroom Risotto step 2/4 facts do not qualify the stored Butter→Ghee example, and the separate BBC article does not qualify an Olive-oil-for-butter substitution. A pantry/provider list remains a list, not an endorsed choice.

Focused FE contract check from a clean checkout:

```text
npm test -- --runInBand src/components/cooking/__tests__/saved-technique-evidence-card.test.tsx
PASS · 1 suite · 2 tests
```

Those tests confirm the card rejects a mismatched source ingredient and does not create an unsafe source link. This was a focused component contract check, not a signed-in Cook Now/browser walkthrough; no provider call or state-changing request was made.

**Bounded counts:** the saved response contains 2 alternatives; 0/2 carries source-backed evidence applicable to this ChefKix Mushroom Risotto step. Ghee's one source example is for a different Butter Chicken pair/job; Coconut oil has no technique evidence. The independent recipe supplies one early sauté method fact and one distinct finishing-fat fact, but 0 is a validated butter-replacement action for the ChefKix formula. No provider output was generated or compared, so the number of wrong provider actions actually prevented is **not measured**. The focused UI test observed one mismatched-pair refusal and no unsafe link.

## Finding

No material product defect was demonstrated in this bounded case, so no UI or data change is justified. **Utility versus the plain candidate-list baseline: no improvement demonstrated for this recipe.** The public source usefully distinguishes its own early sauté from its own finish, but it does not establish an actionable substitution in the ChefKix version. The existing exact-pair evidence boundary prevents that unrelated source example from being promoted into a recommendation. A future positive substitution claim would require an approved, source-bound record for the same ingredient pair and cooking job (or a recipe-authored variation), not a borrowed amount or analogy.

Scope limits: one public catalog record, one independent published recipe, and the current saved substitution response; not a catalog-wide audit, a model-output evaluation, culinary validation, or safety evidence. No recipe was saved or altered; no participant study or BB-01 data was accessed.
