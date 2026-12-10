# M-02 synthetic recorder check — 2026-12-11

## Scope

Exercised the local outcome recorder with synthetic events only, as required by the current LEAD decision. No photos, detector checkpoint inference, API requests, real latency attempts, key access, or training were used.

The fixture covers correctly and incorrectly detected classes, `unknown` labels, visible substitutes, recipe cards, manual search, no suggestion, policy withholding, HTTP failure, timeout, an OOS-only false positive, and the exact 3,000 ms boundary. IDs accept only synthetic fixture IDs or opaque `m02-<16 hex>` run IDs; request errors/timeouts require an allowlisted error category; output preserves present, absent, and unknown class lists.

## Recorder correction

- The positive-path latency counter now requires a correctly detected supported class and a visible actual substitute. A recipe card or manual search cannot satisfy it; a substitute shown after a wrong detection or on an OOS-only image is reported separately.
- Exactly 3,000 ms is outside the strict `<3,000 ms` target.
- Predictions on explicitly `unknown` classes are excluded from false-positive counts. OOS-only image false positives have their own count and rate.
- Event IDs, class vocabulary, HTTP status, error categories, labels, and fixture flags are validated so free-form error text or raw paths cannot enter the receipt fields.
- Thirteen negative-value assertions reject uncontrolled IDs/raw paths, fixture-ID/flag mismatches, free-form or missing error categories, boolean/non-finite timestamps, malformed status/flags, invalid category/kind types, and incomplete label manifests.

## Synthetic result

Command on the working tree based on monolith `719495e`: `python -m py_compile tools/m02_outcome_recorder.py tools/m02_recorder_synthetic_fixture.py` and `python tools/m02_recorder_synthetic_fixture.py`.

Both completed successfully. The 11 fixture events yielded:

| Measure | Synthetic fixture result |
| --- | ---: |
| Actual substitutes under 3,000 ms on correctly detected positives | 1 |
| Actual substitutes at/over 3,000 ms | 1 |
| Visible recipe-card/manual-search results | 2 |
| Visible substitutes without a true supported-class detection | 3 |
| Image-class TP / FP / FN | 5 / 2 / 3 |
| Request errors and timeouts | 2 |
| OOS-only images with a false positive | 1 / 1 |

The raw synthetic output is kept under `evidence/local-only/m02-diagnostic-20261211/synthetic_recorder_fixture.json` and is not a real model result.

## Remaining M-02 gate

The fresh cohort has not been captured, frozen, or scored. The existing downloaded Roboflow and Open Images candidates are not admissible for this lane. Before local inference, document permitted use; capture original photos after the checkpoint metadata timestamp; freeze hashes, capture/group provenance, blind labels for all 30 classes, raw-form scope, and duplicate review. The frozen minimum is 50 distinct positives and 50 verified negatives per supported class, plus 60 OOS-only images. A shortfall must be reported as `NOT_EVALUABLE`; do not call the synthetic check or the older 12-image baseline an acceptance pass. No retraining or threshold tuning is authorized.
