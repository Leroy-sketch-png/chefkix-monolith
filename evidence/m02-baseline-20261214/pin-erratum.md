# M-02 baseline checkpoint pin erratum

Recorded 2026-12-14 (Asia/Saigon), after the 2026-12-13 UTC baseline run.

## Correction

Several initial baseline metadata fields copied a transposed hash from the earlier M-02 proposal:

- Original value: `06e0965c4ab1530a3e2e82914c204556f4f3e9ad653775874e1e46344272311f`
- Correct value: `06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f`

The checked-in AI model card and the SHA-256 of the host checkpoint bytes report the corrected value. The original baseline AI runtime inventory records Docker image ID `sha256:3a42f5dd74ea45155ed64d268e7b90a0927d1f03f78c7e2a7d12149e474ebfba`. That tag resolves to the same image ID on the current Docker host. A read-only command in a network-disabled, read-only container computed SHA-256 directly over `/app/models/yolov8_food_ingredients.pt` and returned the corrected value. No model was loaded and no inference was run for this audit.

This establishes that the baseline inference used the pinned model bytes even though its first metadata string was mistyped. The freeze time, image manifest hash, per-image hashes, raw detector output, class metrics, timings, threshold, and graph responses are unchanged. The affected metadata and scoring constant have been corrected in this directory; Git history retains the original commit, and the original value is recorded above.

The readable `source-attribution.csv` had its trailing blank line normalized after the freeze, changing its byte hash without changing its 14 data rows. The exact pre-inference bytes were reconstructed by restoring the original trailing CRLF and matched the recorded SHA-256 `aa44eed26f7913ce1ab3e729aa26c62b176c4d69237c8755ecfb4e4c2b6b360e`; they are preserved as `source-attribution-frozen.csv`. Both receipts name that exact frozen file. The readable CSV and frozen-byte copy parse to the same 14 attribution rows.

## Class-name map

The same pinned checkpoint's ZIP member `archive/data.pkl` was inspected with Python's `pickletools` opcode parser. The inspection did not call `pickle.loads`, `torch.load`, or model inference. It found 30 classes in the expected order, including Rice at index 24. The reproducible inspection utility is `tools/m02_inspect_yolo_checkpoint_names.py`, and its output is `checkpoint-class-map-audit.json`.

This rules out a mismatch between the checkpoint's embedded class-index map and the documented contract. It does not explain the three Rice misses, validate the detector's learned visual decision boundary, or establish broad performance.
