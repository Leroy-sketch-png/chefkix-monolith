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

## Separate source-supported positive/control — Cacio e Pepe

This is a separate, one-case author-supported UI diagnostic, not an expansion or rerun of the nine-case fixed-payload benchmark above. Before comparing paths, the useful-action criterion was fixed as: preserve the recipe author's exact pasta choice and whole-recipe quantity, make clear that quantity is not the amount remaining, and do not invent a conversion or imply that a substitution was made.

Anonymous staging recipe-detail GET for Cacio e Pepe (`6afd5f083c6d3b37d144bb78`) returned `Tonnarelli or spaghetti`, `200 g`; step 2 says to use less water for starchier pasta water and cook to one minute under al dente. SHA-256 of the exact response bytes: `786890BC5AD9F0ED30C3D6E27B6021B59F9AE56EEF552183405EFE5FF08B37E2`. No account, write, save, or provider call was made.

Compared user-facing paths in the existing FE test surface:

- **Author-supported path:** the existing 390px mobile Playwright test opens the recipe's step 2 and ingredient card in both EN and VI. It shows `200 g Tonnarelli or spaghetti` with the whole-recipe/not-remaining disclosure before any suggestion request. The recipe payload is mocked in the browser test, but its relevant fields match the separately fetched staging response above. Result: 1/1 source-backed action-and-amount shown; 0 suggestion requests. Screenshot files are `cacio-e-pepe-authored-option-en-390px.png` and `cacio-e-pepe-authored-option-vi-390px.png` under the test's `test-results/e2e/authored-recipe-option-mob-a6328-tion-before-AI-in-EN-and-VI-mobile-iphone/` output directory.
- **Plain fixed-suggestion comparator:** a temporary focused test in the existing Jest component suite rendered the same Cacio e Pepe props with a fixed `spaghetti` response. In the actual `CookingSubstitutionButton`, the candidate and authored card both remained visible. The candidate contributes the action name (1/1) but does not supply the recipe's 200 g whole-recipe amount (0/1); the authored card continues to carry that information. This is a deterministic component-level fixed payload, not a fresh model response or a signed-in staging interaction. The temporary test was removed after execution; no test harness or product source was added.
- **Close control:** the same component test marks the ingredient fully added. The informational full-recipe option remains visible, but no suggestion request is made (1/1 no duplicate active suggestion). This is an ingredient-action-state control, not a claim about the user reaching a later cooking step.

Executed checks from the FE checkout at `c54cac545651265067941b7ff95424e84dcd13dd` (the relevant component and E2E sources match FE `origin/main`):

```text
npm test -- --runInBand src/components/cooking/__tests__/cooking-substitution-feedback.test.tsx
PASS · 1 suite · 34 tests
npm test -- --runInBand src/components/cooking/__tests__/cooking-substitution-feedback.test.tsx -t "contrasts the authored Cacio"
PASS · 1 temporary paired component test · removed after execution
npm run test:e2e -- tests/e2e/authored-recipe-option.spec.ts --project=mobile-iphone
PASS · 1 mobile browser test · EN and VI rendered at 390px
```

**Narrow paired count:** source-supported useful action-and-amount preserved: **1/1** in the authored path; **0/1** complete action-and-amount in the plain fixed-suggestion candidate alone (the action name itself is retained, while the amount/detail is absent). The full-recipe amount is not a suggested remaining dose. This demonstrates a bounded information-preservation benefit, not better recipe outcome, preference, model quality, or suitability of other alternatives. Browser proof uses the real FE renderer and a matched catalog fixture, not a signed-in live session.

No product fix was indicated: the existing authored-evidence path already preserves this source value without calling AI, and the fully-added control does not request a duplicate suggestion. No new harness, provider call, recipe mutation, study access, or BB-01 access was used.
