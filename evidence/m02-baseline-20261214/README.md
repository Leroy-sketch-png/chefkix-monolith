# M-02 baseline diagnostic (2026-12-14, Asia/Saigon)

This folder contains a reproducible, bounded diagnostic of the current ingredient detector and direct product-graph route. It is **not** the full 30-class dataset evaluation and does **not** pass M-02's safe, visible end-to-end acceptance path.

## Start here

- [`report.md`](report.md): detailed findings, scope, measured performance, and limitations.
- [`data-curation.md`](data-curation.md): image selection rules, exclusions, labels, and quality caveats.
- [`source-attribution.csv`](source-attribution.csv): source page, creator, license, original dimensions, and download URL for each committed image.
- [`source-attribution-frozen.csv`](source-attribution-frozen.csv): exact source-attribution bytes referenced by the pre-inference freeze hash; it contains the same 14 rows, with original trailing CRLF preserved.
- [`case-design.csv`](case-design.csv): frozen case order and intended target/role.
- [`frozen-manifest.csv`](frozen-manifest.csv): per-image SHA-256, local dimensions, full supported-class labels, and provenance.
- [`freeze-receipt.json`](freeze-receipt.json), [`run-receipt.json`](run-receipt.json): freeze and inference integrity records.
- [`detector-run.json`](detector-run.json), [`per-case-results.csv`](per-case-results.csv), [`class-metrics.csv`](class-metrics.csv), [`scored-summary.json`](scored-summary.json): raw outputs and derived scores.
- [`runtime-inventory.json`](runtime-inventory.json), [`graph-runtime-checks.json`](graph-runtime-checks.json): runtime pins and direct graph-route observations.
- [`pin-erratum.md`](pin-erratum.md), [`checkpoint-class-map-audit.json`](checkpoint-class-map-audit.json): post-run checkpoint hash correction and non-executing class-map audit.
- [`images/`](images/): all 14 JPEG inputs used in this run.

## Reproduction

The inference runner is [`run_detector.py`](run_detector.py). It reads the API key from the process environment without printing or serializing it, checks each input hash against the frozen manifest, sends one sequential request per image at confidence threshold `0.20`, waits 2.5 seconds between requests, and writes `detector-run.json`. It targets the recorded local AI-service route. Do not run it against a different model/container and call the result the same baseline; record new runtime pins and freeze a new manifest instead.

The scoring script is [`score_results.py`](score_results.py). It scores target-class image presence, counts duplicate boxes once for each image/class in those presence metrics, and preserves all raw boxes in the run output.

The checkpoint hash copied into the initial baseline metadata was corrected after the run by inspecting the exact recorded AI image. The erratum preserves the original value and explains why the measured model bytes remain verified.

Labels were set before inference by visual review and Commons page/description cross-check. They were not independently adjudicated, so this is a transparent diagnostic set rather than a gold-standard benchmark.
