# M-02 frozen image cohort and protocol — 2026-12-08

Status: frozen before the next detector run. This is a 12-image, convenience cohort for a reproducible local baseline; it is not a representative estimate of production accuracy.

## Runtime and frozen operating point

- AI-service container image: chefkix-ai-service:afaa902-warmup-test
- Image ID: sha256:8cd29c7aa734734fda7e0b5e8b1035bc2a2559913dc72adcab42fb95992dbf4e
- Detector checkpoint: yolov8_food_ingredients.pt
- Checkpoint SHA-256: 06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f
- Supported labels (30): apple, banana, beef, bell pepper, cabbage, carrot, chicken, chili, crab, egg, eggplant, garlic, ginger, jalapeno, kiwi, lemon, lettuce, mango, mushroom, onion, oyster, pea, pork, potato, rice, salmon, shrimp, spinach, tofu, tomato.
- Confidence threshold: **0.20**. This is the current detector endpoint default, chosen from source before rerun; do not tune it on these 12 images.
- Unit of primary scoring: image-class presence. One or more boxes for an expected class count as one class hit for that image. A class not visibly present in the image is a false positive for that image.
- Out-of-scope (OOS): ingredient targets absent from the checkpoint class list or whose form is not represented by the checkpoint's class contract. OOS labels are recorded separately and do not count as supported-class misses.
- Abstention: HTTP 200 with zero detections. If a supported target is visibly present, also count its class as missed. HTTP error/timeout is a failed attempt, not abstention.
- Duplicate-box diagnostic: report all boxes and flag each lower-confidence same-class box whose normalized IoU with a higher-confidence same-class box is at least 0.50. This is a box-overlap diagnostic, not a ground-truth duplicate rate; the images have image-level labels, not annotated bounding boxes.
- Latency: separately record endpoint/service time and user-visible time from confirming image selection/submission until the scan result is visibly rendered. Retain every failed/withheld/empty result. Target for a successful user-visible result: **< 3,000 ms**. Do not infer UI latency from meta.speed.total_ms.
- Accuracy interpretation: report TP/FP/FN at image-class level and list OOS/abstention/failure counts. Do not present this convenience cohort as a generalization estimate or as a safety/suitability result. Box-level object recall and adjudicated duplicate rate remain unmeasured without box annotations.

## Frozen labels and files

Each filename is in C:\Users\Windows\Downloads. SHA-256 values pin the exact input bytes.

| # | File | Expected supported classes | OOS target / notes | SHA-256 |
|---:|---|---|---|---|
| 1 | Glass-and-bottle-of-milk-fe0997a.jpg | — | milk | EE092911347A6DCCD740F90CB1B0597C53CEBE471A76C4A23B7487244EEB2506 |
| 2 | Soya-Bean-Milk-2W.jpg | — | soy milk and soybeans | 470978F9D1F6C110BFB1C1ED1FCD63E5A323D5CA1930ECA99A39481D47D8CAF3 |
| 3 | apple-cider-vinegar.jpg | apple | apple cider vinegar; apples are visible context and scored as apple | 10D608D909B854E0BCC04893F58B7770149CE535CCC3971BC47EFA54D56A7B0E |
| 4 | images (4).jpg | — | ghee and butter | 2ECEBAE97D060C2030A4DF1C3BFB892DCFF9A9EC90F4B7767091407760CA38A2 |
| 5 | Health-GettyImages-1826614930-72c08b81b4474af9a9f86438e5f78485.jpg | lemon | — | CB50505D3E63380A67C0F01AB3A88BC64543F920ABAB19350D536C44D32827B7 |
| 6 | images (3).jpg | — | salt and seasoning/spice forms | 3060AFA504F8651D8121511206037AB651F3E1177B81C37A52C562F5DF82A2B5 |
| 7 | how-to-properly-store-spices.jpg | — | ground spices; no form-specific supported label | D51E67C1B61438DC7B13D3DD7748DA38CE2A382BAA73C0486E892AD43A097FF6 |
| 8 | 5-Vegetables-That-Are-Healthier-Cooked-8c1c0fcf83684bca8d11a189ad8a0373.jpg | carrot, eggplant, onion | — | E5712C311276F028356BEB0466B3B2001350B5396FC1EED5CA2A9611F9E04E46 |
| 9 | images (2).jpg | bell pepper, carrot, tomato | broccoli is visible but OOS | 9FD9F26D86E5EA8E76BA754768EED4A3222AC95FBB5F776101B546AE7708721F |
| 10 | Health-GettyImages-932322578-0ca6dcbbd61c44ee9ec5c593250e3060.jpg | garlic | — | 1A3E0756EBBB166DF0D38F70F7FAA0AF5D69E3A23964EF47D9DEE01097C298CE |
| 11 | images (1).jpg | — | butter | 39B2F5B5C7FA7BEE0B057B79E3E2A54B4619F2A9B68F78933F67ED4C6A5F5B75 |
| 12 | Ot_Da_Lat_1.jpg | chili | fresh red chilies | 6A89DCD444DFE0A6EC71B5976FAF3982A235C00C49601063AB46843ACD344D8E |

Expected supported image-class positives: **10** (apple 1, lemon 1, carrot 2, eggplant 1, onion 1, bell pepper 1, tomato 1, garlic 1, chili 1). The 12-image rerun must retain all samples; no sample is dropped because it is OOS, empty, slow, or failed.

## Run sequence

1. Verify all 12 hashes and the detector container/checkpoint identity above.
2. Send each image once to the local detector at confidence_threshold=0.20; save the raw response per sample.
3. Record predicted class, confidence, normalized box, count per class, endpoint latency, and status. Compute image-class TP/FP/FN, abstentions, OOS-only results, failures, and overlapping-box diagnostics.
4. Through local /scan, measure image submission to visible result separately from service timing. After one warm-up, repeat the same eligible supported-target scan three times and retain all three user-visible durations and outcomes.
5. Do not use this cohort to tune the threshold or train the checkpoint. A later tuning/training experiment needs a separate train/validation set; this frozen cohort remains held out.
