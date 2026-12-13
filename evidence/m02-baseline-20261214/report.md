# M-02 baseline performance report

**Measurement window:** 2026-12-13 17:52:29–17:59:43 UTC (2026-12-14 in Asia/Saigon)
**Result:** bounded detector and graph diagnostics completed; **M-02 end-to-end acceptance remains open**.

## Executive result

The current detector recognized all three Lemon positives in this small sample, two of three Chicken positives, and none of the three Rice positives at confidence threshold `0.20`. It also produced a target-class Lemon prediction on the Lime hard negative, and at least one prediction on three of five control images. The most serious scoped gap is Rice: the detector returned no Rice prediction for any positive Rice image.

The direct product-graph checks returned candidates for Lemon only. Chicken and Rice returned `source_not_in_graph`. The Lemon response included a Lime candidate whose graph identity resolved, and Rice vinegar whose identity did not resolve. The calls had no authenticated user or allergen profile, no constraints, no image-derived confirmation, and no visible UI step. They therefore do not establish safe substitutions or a complete photo-to-visible-suggestion flow.

These findings are descriptive, not population estimates. Three positive images per class are insufficient to make a reliable general accuracy claim. The current evidence does not support describing M-02 as passed.

## What was measured

This is the reduced, bounded M-02 diagnostic for Lemon, Chicken, and Rice. It includes 14 frozen image cases: nine positives and five controls. All 30 supported detector classes were labeled present/absent per case, but only the three scoped targets are summarized as target-class metrics below. The separate full 30-class cohort is not part of these results.

The frozen manifest was corrected and validated before any inference. The committed freeze receipt records the final manifest SHA-256 as `03e03577b32d6006f69bc7ae3e9f78020ba1df2052f37b5c88572eb0451d9e6a`. Fourteen images were submitted once each, sequentially, at threshold `0.20`; the runner waited 2.5 seconds between requests and used a 20-second client timeout. There were 14 HTTP 200 responses, 10 responses with detections, four empty-success responses, and no request errors, timeouts, or retries.

## Detector results

Image-level presence is used for the target class: multiple boxes for the same class in an image count as one predicted presence. A target is a TP if it was present and predicted, an FN if present and missed, an FP if absent and predicted, and a TN if absent and not predicted. Precision/recall are shown only as descriptive values for this frozen sample.

| Class | Positive / negative images | TP | FP | FN | TN | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lemon | 3 / 11 | 3 | 1 | 0 | 10 | 0.75 | 1.00 |
| Chicken | 3 / 11 | 2 | 0 | 1 | 11 | 1.00 | 0.67 |
| Rice | 3 / 11 | 0 | 0 | 3 | 11 | undefined (no predictions) | 0.00 |

The model emitted 24 raw boxes, corresponding to 13 unique image/class predictions. Examples of errors retained in the per-case output:

- `RICE-01` (`rice_bowl_raw.jpg`): missed Rice; predicted Lemon at 0.7051 and Kiwi at 0.2120.
- `RICE-02` and `RICE-03`: no detections.
- `CHICKEN-02` (`chicken_butcher.jpg`): missed Chicken; predicted Beef at 0.4060 and Garlic eight times (0.2012–0.3590).
- `LEMON-03` (`lemon_tree_winter.jpg`): detected Lemon but also predicted Mango twice.
- Controls with at least one prediction: Lime → Pea (0.4979); cooked chicken → Crab (0.7549); butter → Tofu (0.8066 and 0.2128). Milk and bread returned no detections.

False predictions on positive images are not included in the three target-class confusion tables unless they affect that row's target. They are preserved in `per-case-results.csv` and `detector-run.json` for review. Threshold `0.20` is the recorded diagnostic setting; changing it changes the operating point and would require a separately identified run.

## Detector response time

Each request posted a JPEG directly to the local AI-service detection endpoint. Request elapsed time is measured by the runner around the HTTP request, including local upload and response transfer. Detector-internal time is the service-reported total. These measurements exclude frontend rendering, user confirmation, the graph call, user/profile lookup, and time spent deciding whether a suggestion is acceptable.

| Timing measure | Minimum | Median | p95 (nearest rank) | Maximum |
|---|---:|---:|---:|---:|
| HTTP request elapsed (n=14) | 293.300 ms | 395.563 ms | 1,095.151 ms | 1,095.151 ms |
| Detector-reported internal total (n=14) | 275.710 ms | 377.435 ms | 932.440 ms | 932.440 ms |

The 14 calls ran over roughly 39 seconds with spacing between them. This is a single local sequential run on the pinned container, not a concurrency, load, cold-start, or multi-host benchmark. API metadata reported device as null; the runtime inventory says CUDA was unavailable and Torch was CPU-only.

## Product-graph route checks

After detector inference, three independent direct POST requests were made to `/api/v1/knowledge/substitutions/from-photo`. These were not triggered by a submitted image or detector confirmation and did not pass through the frontend.

| Source | HTTP / elapsed | Route status | Returned candidates |
|---|---:|---|---|
| Lemon | 200 / 477.624 ms | `recommendations` | Lime (target and product-graph identity resolved; FooDB IDs 54→53); Rice vinegar (identity unresolved) |
| Chicken | 200 / 45.485 ms | `source_not_in_graph` | None |
| Rice | 200 / 209.032 ms | `source_not_in_graph` | None |

The requests were unauthenticated, supplied an empty allergen constraint set, and did not evaluate a user profile. A response with zero blocked or withheld candidates cannot be interpreted as safe. The response did not return compound-pair evidence for the candidates. Lemon is the only source in this scoped check with a product-graph candidate response; the graph path is not currently evidenced for Chicken or Rice.

## Runtime and implementation identity

- **AI service:** `chefkix-ai-service:m02-local-02fad9f`, image ID `sha256:3a42f5dd74ea45155ed64d268e7b90a0927d1f03f78c7e2a7d12149e474ebfba`. Container source tag corresponds to AI commit `02fad9ffac0f6cc2319e9d824a22af5fa886e1ee`; the host repository was at `d8209ed04e019bb690d02f1e0e0de0950bfd8996`. Detector route, loader, and config files were unchanged between the tag and host HEAD.
- **Model:** `/app/models/yolov8_food_ingredients.pt`, SHA-256 `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`.
- **Libraries/hardware:** Ultralytics 8.3.40; Torch 2.4.1+cpu; CUDA unavailable; 16 reported CPUs.
- **Monolith:** host HEAD `6c70ea745e45c938698e3f9f3a1b8174709eb790`; the running local container image has no source revision bound to it. The host worktree contained unrelated/in-progress changes, and only this evidence folder is included in the baseline commit.
- **Frontend:** host HEAD `7be09343d62d5dbc344aeca0922769a04d126be9`; its in-progress UI changes were not measured.
- **CLIP:** CLIP belongs to a separate cross-modal/dish-retrieval path. Neither the detector call nor the direct graph checks invoked CLIP.
- **Visible UI:** no fresh UI timing was collected because local browser access was denied by the browser security gate. No alternate browser surface was used.

See `runtime-inventory.json` for the captured runtime record and `graph-runtime-checks.json` for exact route scope and caveats.

## Checkpoint pin correction and class-map audit

A post-run audit found that the original freeze/scoring metadata copied a transposed SHA-256 from the earlier M-02 proposal. The corrected pin is `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`. The recorded AI image ID (`sha256:3a42f5dd74ea45155ed64d268e7b90a0927d1f03f78c7e2a7d12149e474ebfba`) was re-inspected, and a read-only checksum inside that exact image matched the corrected pin. Therefore, the detector run used the byte-pinned checkpoint; the error was in the recorded hash string. No inference was rerun and no raw image or detector output changed. The corrected metadata and scorer now carry the verified hash; the original value and correction evidence are preserved in [`pin-erratum.md`](pin-erratum.md).

The checkpoint's embedded `names` map was parsed from its ZIP `data.pkl` opcode stream using `pickletools`, without pickle deserialization, `torch.load`, model execution, or inference. It contains all 30 contract classes in the expected order, with Rice at index 24. This rules out an observed class-index ordering mismatch in the checkpoint; it does not explain the Rice misses or establish model accuracy. See [`checkpoint-class-map-audit.json`](checkpoint-class-map-audit.json) and [`tools/m02_inspect_yolo_checkpoint_names.py`](../../tools/m02_inspect_yolo_checkpoint_names.py).

## Data and measurement limits

- Only three positive images per scoped class; values are too sparse for population accuracy claims or meaningful class ranking.
- Wikimedia Commons downloads, not original camera captures; training-data independence is unknown.
- Labels were set by visual review plus source-page cross-check, without independent human adjudication.
- Visual screening rejected four low-quality/ambiguous candidates, but no perceptual-hash or expert quality audit was performed.
- Single sequential local run; no concurrency, cold/warm comparison, latency confidence interval, or production network measurement.
- Detector API timing is component-only. No photo-to-confirmation-to-profile-aware-substitute-to-visible-UI end-to-end elapsed time was collected.
- The graph calls lacked an authenticated profile and allergen constraints, so no allergy safety outcome was evaluated.
- The graph container image is not bound to a recorded source revision, limiting source-level reproducibility of that route result.

## Acceptance status and next evidence needed

**M-02 remains open.** The current evidence is useful for a bounded baseline, but not sufficient for the requested integrated safe flow. The clearest immediate gaps are:

1. Investigate the Rice misses and cross-class predictions, especially `RICE-01`, before relying on this detector for rice identification.
2. Establish product-graph coverage and resolved identity/evidence for Chicken and Rice, or explicitly constrain the supported M-02 path to evidenced sources.
3. Run a fresh authenticated photo flow that records image detection, user confirmation, profile/allergen evaluation, candidate evidence or abstention, and the rendered suggestion.
4. Measure machine elapsed for each stage and total elapsed, while keeping human deliberation separate.
5. Independently adjudicate labels and expand the image sample before making broad accuracy claims; keep any full 30-class evaluation separately identified.

The committed artifacts preserve this run's 14 input images, licensing/provenance, frozen labels and hashes, raw detections, derived metrics, runtime records, route responses, and reproduction scripts.
