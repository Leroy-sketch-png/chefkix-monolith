# Dish context diagnostic run — 2026-12-13

Added optional `context` multipart form field (max 500 characters), wired through the dish upload UI and service. The UI asks for dish name or preparation before choosing an image. Existing image-only clients continue to work. Context is JSON-encoded in the prompt as untrusted descriptive data. The prompt requests inspection of small ingredients and excludes non-food objects. Up to two automatic retries for transient HTTP errors remain enabled.

## Live run

Used the same 10 image bytes (all SHA-256 values match), existing Gemini model, and each recipe title as optional context. The context inputs were saved before the calls in `context-name-only-inputs.json`. Full ingredient lists were not passed. Some titles themselves reveal ingredients (e.g. black pepper and creme fraiche); treat this as assisted analysis, not image-only recognition.

- HTTP success: 10/10; all returned identified.
- Median endpoint latency: 2347 ms; mean 2904 ms; range 1874–6057 ms. 7/10 below 3 seconds.
- Coleslaw encountered upstream 503 once and recovered after automatic retry.
- Timings include endpoint/provider work only, not browser upload, graph/substitution, allergy processing or UI rendering.

| Image | Dish returned | Ingredients | ms | Interpretation |
|---|---|---|---:|---|
| beef_mushroom_greens | Beef and mushroom greens stir-fry | beef (visible), mushroom (visible), greens (visible), rice (visible) | 2194 | Main visible ingredients unchanged. |
| chicken_stir_fry | Chicken stir-fry | noodles (visible), chicken (visible), bell pepper (visible), sesame seeds (visible), cilantro (visible) | 2348 | Name now stir-fry; carrot still missing, bell pepper still returned. |
| coleslaw | Coleslaw | cabbage (visible), carrot (visible), red onion (visible), dill (visible), paprika (visible) | 6057 | Main vegetables remain; no mayonnaise guess this time. Provider 503 recovered with one retry. |
| egg_fried_rice | Egg-fried rice | rice (visible), egg (visible), scallion (visible) | 2078 | Rice, egg and scallion remain. |
| mushroom_omelette | Mushroom omelette | egg (visible), mushroom (visible), onion (visible), herbs (visible) | 2912 | Onion still returned although absent in source ingredient list; cheddar omitted. |
| potato_salad | Potato salad | potato (visible), parsley (visible), mayonnaise (visible) | 1874 | Mayonnaise labelled visible; exact dressing composition cannot be verified from appearance alone. |
| prawn_stir_fry | Prawn and vegetable stir-fry with noodles | prawn (visible), noodle (visible), bok choy (visible), bean sprout (visible), baby corn (visible), chili pepper (visible), carrot (visible), black pepper (visible) | 3069 | Name now stir-fry; black pepper now returned visible, but this also appears in the supplied title so cannot establish visual recognition. |
| salmon_lemon | Salmon en papillote | salmon (visible), lemon (visible), dill (visible), crème fraîche (visible) | 2340 | Creme fraiche now labelled visible; supplied title contains it. Exact dairy identity is not verifiable by appearance alone. |
| tofu_stir_fry | Tofu stir-fry | tofu (visible), broccoli (visible), carrot (visible), bell pepper (visible), rice (visible), sesame seeds (visible), scallion (visible), cilantro (visible) | 2346 | Core tofu and vegetables retained. |
| tomato_soup | Tomato soup | tomato (inferred) | 3821 | Now identified using title; tomato correctly marked inferred. Hidden recipe ingredients still omitted. |

## Conclusion and limits

Context improved dish naming for chicken and prawns and resolved the previously uncertain soup using its known name. It did not fix carrot/bell pepper confusion or the omelette onion prediction. Creamy dressing identity and black pepper may be anchored by the supplied title. No claim of 90% ingredient accuracy is supported.

A credible 90% target should specify both ingredient precision (correct returned ingredients / all returned ingredients) and recall (correct returned ingredients / all labelled ingredients), measured against reviewed labels set before predictions on new examples. Keep visible ingredients and hidden recipe ingredients separate; same-image reruns here are development diagnostics, not independent evidence. Supplied ingredient answers must never count as ingredients recovered from an image.

No recipe-reference retrieval was added: the graph/FooDB identities describe foods, not the actual recipe used for a photographed plate. A title cannot prove which hidden oil, seasoning or sauce was used. For exact full recipes, the recipe actually used is needed; for visible recognition, the current low-resolution recipe photos limit small-piece identification.

## Checks

- Backend context forwarding, length validation and recovery after two HTTP 503 responses: 2 tests passed.
- Frontend context submission and existing dish graph display: 2 tests passed.
- Frontend TypeScript check passed.
- Existing unrelated FE working-tree edits were preserved. No commit or deployment performed.

Raw results: `context-name-only-predictions.json`. Prior no-context results: `rerun-2-retries-predictions.json`. Source pages, hashes and original recipe references remain in this directory. No credentials saved in these artifacts.
