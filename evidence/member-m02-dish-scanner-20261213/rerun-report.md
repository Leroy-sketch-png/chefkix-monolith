# M-02 Prepared-Dish Baseline Rerun

- Run date: 2026-12-13 (Asia/Saigon).
- Inputs: same 10 BBC Good Food recipe images as the first run; all SHA-256 hashes match the original `predictions.json` inputs.
- Code under evaluation: revised grounding prompt and at most 2 retries after initial request (3 attempts total) for HTTP 408, 429 and 5xx responses; backoff honors numeric `Retry-After`, otherwise 0.5 s then 1.0 s.
- Route: authenticated local AI endpoint `/api/v1/food-vision/analyze`, through FastAPI TestClient. This is not a UI-to-graph end-to-end timing.
- Provider/model: Gemini `gemini-3.5-flash-lite`.

## Results

- API responses: **10/10 HTTP 200**. The salmon request got an upstream 503 once, retried, then succeeded. The retry was handled inside the request; no separate manual retry.
- Model dispositions: **9 identified, 1 uncertain**. Tomato soup now abstained instead of returning inferred tomato/broth/onion/garlic as before.
- Latency: median **2406 ms**, mean **2973 ms**, range **2107–7522 ms**; **8/10** below 3 seconds. Mushroom omelette took 3,244 ms; salmon took 7,522 ms after provider retry.
- Compared with first run: initial baseline was 9/10 HTTP 200, with chicken stir-fry failing 502. This rerun returned 10/10 after automatic retry; one of the 10 had a transient provider 503 and recovered.

## Accuracy observations

- Improved examples: beef stir-fry returned a concise set of visible core ingredients; egg-fried rice returned only rice, egg and scallion; tomato soup abstained when its contents were not visually distinguishable; salmon returned salmon, lemon and dill after retry.
- Still inaccurate/incomplete: chicken is still called “Chicken Chow Mein” and carrot is omitted; omelette still lists onion as visible and omits cheddar; prawn dish is still called chow mein and omits black pepper. Potato salad includes the generic label “dressing”.
- Therefore the prompt change reduced some unsupported guessing and improved abstention, but **did not make all ingredient lists accurate**. This 10-image set is still a diagnostic comparison, not a blinded accuracy score: visible-core labels were not locked before the first predictions, and overlap with model training is unknown.

## Limits

The measured time is backend endpoint latency. It excludes browser upload, UI rendering, user confirmation, substitution graph lookup and allergy handling. The 3-second full-flow target remains unverified. There is one all-positive dish cohort; no non-food/ambiguous negative case or repeated-image stability cohort was run.

## Artifacts

- `rerun-2-retries-predictions.json`: raw results, each input hash, status and elapsed time.
- `rerun-results.csv`: side-by-side original and rerun summary.
- `report.md`: first-run baseline and prior single retry.
- `contact-sheet.jpg`: the 10 images.

Artifacts remain local-only and contain no provider key.
