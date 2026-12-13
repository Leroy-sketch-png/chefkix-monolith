# M-02 Prepared-Dish Image Baseline

- Run date: 2026-12-13 (Asia/Saigon).
- Scope: AI service `/api/v1/food-vision/analyze` only, invoked in-process through authenticated FastAPI TestClient. This did not include browser upload, user confirmation, substitute graph lookup, allergy filtering, or result-render latency.
- Provider/model: Gemini, `gemini-3.5-flash-lite`; one image request per recipe, sent sequentially at ~12.2-second spacing to respect configured 5 RPM.
- Inputs: 10 public recipe lead photos from BBC Good Food; all downloaded to this local-only evidence folder. Hashes are in `predictions.json` and `results.csv`.
- Data caveat: public/editorial photos; possible overlap with foundation-model training is unknown. Target dish names were preselected, but detailed visible-core labels were finalized after seeing predictions; therefore this is a diagnostic smoke baseline, not a blinded accuracy benchmark.

## Result

- Endpoint success: **9/10** (HTTP 200); **1/10 HTTP 502** for the chicken stir-fry image. Backend logs show upstream provider returned 503; no ingredient prediction was returned for this case.
- Model status: all 9 successful responses returned `identified`; no `uncertain`/`not_food` outcome occurred in this all-positive cohort.
- Backend request latency: successful median **2364 ms**, mean **2529 ms**, range **2043–3097 ms**; **8/9 successful calls** were below 3 seconds. Overall median including the failed call: 2348 ms.
- The 3-second thesis target is **not proven**: these are backend AI endpoint timings only, not upload-to-visible-result UI timings or the substitution/allergy pipeline. One successful analysis took 3,097 ms.

## Per-image outcomes

| Target | HTTP / ms | Returned dish | Visible ingredient examples | Observation |
|---|---:|---|---|---|
| Beef & mushroom greens stir-fry | 200 / 3097 | Beef and Mushroom Stir-Fry with Rice | beef; mushrooms; rice; greens | Rice appears in the photographed serving but the recipe page suggests serving over rice/noodles. |
| Easy chicken stir-fry | 502 / 1822 | — | none returned | Provider/API error: no model output. |
| Classic homemade coleslaw | 200 / 2301 | Coleslaw | cabbage; carrot; red onion; dill; paprika | Dressing ingredients are not all visually verifiable. |
| Easy egg-fried rice | 200 / 2575 | Egg Fried Rice | rice; egg; green onion | Oil/seasoning are not visually verifiable. |
| Mushroom omelette | 200 / 2738 | Mushroom Omelette | egg; mushroom; parsley; onion | Model additionally claimed onion visible; onion is not in this page recipe and should be reviewed as a possible false positive. |
| Classic potato salad | 200 / 2331 | Potato Salad | potato; parsley; onion; mayonnaise | Some components are chopped/mixed; not every recipe item can be judged from image. |
| Prawn & black pepper stir-fry | 200 / 2325 | Shrimp Chow Mein | shrimp; noodles; baby corn; bok choy; bean sprouts; carrot; chili pepper | Model called this Shrimp Chow Mein (approximate dish label); shrimp/noodles/vegetables were recognized. |
| Salmon en papillote with dill crème fraîche | 200 / 2364 | Baked Salmon in Parchment | salmon; lemon; dill; parchment paper | Baked salmon in parchment is a semantically matching name. |
| Tofu stir-fry | 200 / 2988 | Tofu and Vegetable Stir-Fry | Tofu; Broccoli; Red bell pepper; Carrot; Rice; Sesame seeds; Cilantro; Green onion | Recipe page says serve with rice; image shows rice too. |
| Tomato soup | 200 / 2043 | Tomato Soup | none returned | Pureed soup makes ingredient identities visually hidden; tomato is a recipe-level/inferred label, not a visually confirmed ingredient. |

## Single retry: chicken stir-fry (not counted in 10-image baseline)

- Re-sent the exact same image once after its original HTTP 502; SHA-256 stayed identical.
- Retry result: HTTP 200, `identified`, 4,099 ms. The model returned “Chicken Chow Mein” / “Chicken Stir-Fry Noodles” and visibly listed chicken, noodles, bell pepper, sesame seeds and cilantro. The page recipe is “Easy chicken stir-fry”; the model did not return carrot.
- Interpretation: a retry recovered a usable but approximate dish name and missed at least one expected recipe ingredient. It exceeded 3 seconds, so this case does not meet the timing target. Keep original baseline at 9/10 success; report the retry separately rather than replacing the first failure.

## Findings

1. The image-to-dish path can recognize several prepared dishes and returns a structured visible/inferred split (rice, omelette, slaw, potato salad, salmon, tofu and beef examples).
2. Reliability is not yet stable: one provider failure becomes HTTP 502, and no UI-level retry/abstention behavior was exercised here.
3. Some outputs need review: the shrimp stir-fry was named “Shrimp Chow Mein”; the tomato soup was marked identified while also listing pumpkin/butternut soup as alternatives; the omelette output included visible onion even though the selected recipe list does not include onion.
4. Ingredient inference must not be scored as image proof. The soup photo is a puree; oil, salt, stock and other hidden ingredients cannot be validated from pixels. Use recipe metadata as provenance, not as visually observed ground truth.
5. This 10-image set has no negative/non-food image, ambiguous dish, repeatability run, allergy constraint, substitute query, graph result, or independent-train split verification.

## Artifacts

- `sources.json`: source page, image URL and local filename.
- `labels.json`: target recipe and ingredient reference notes.
- `predictions.json`: raw endpoint response, HTTP status, elapsed time and SHA-256 for each of the 10 baseline inputs.
- `chicken_stir_fry_retry_1.json` and `retry-results.csv`: separate result of one retry for the failed chicken image.
- `rerun-report.md`, `rerun-results.csv`, and `rerun-2-retries-predictions.json`: second run of the same 10 images with the revised prompt and up to two automatic retries.
- `results.csv`: compact per-image summary.
- `contact-sheet.jpg`: visual check of the 10 image inputs.

All artifacts are in a local-only evidence directory and contain no API key.
