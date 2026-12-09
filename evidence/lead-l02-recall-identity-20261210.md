# L-02: historical food-recall identity diagnostic

The signed `De-cuong-chi-tiet-KLTN-v4.docx` specifies using food-recall data in the symbolic safety layer. That requirement is open in the product: the ordinary Cook Now substitution request at [AI main 69c5f3e](https://github.com/Leroy-sketch-png/chefkix-ai-service/blob/69c5f3ead1aa0fa76fc09a014e38ea7162cd8290/src/models/pantry.py) carries free-text ingredient/context/available names and profile flags, not a verified retail product identifier and lot. The inspected substitution consumer and policy have no FDA/openFDA recall join. The SSoT’s FDA enforcement export (August 11, 2026; 29,278 records) and its 228-event blinded pack are research artifacts, not a product recall feed or adjudicated runtime evidence.

The standalone diagnostic uses the [FDA-posted June 30, 2025 Wegmans nonpareils announcement](https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts/mellace-family-brands-california-inc-issues-allergy-alert-undeclared-milk-allergen-wegmans-semi). It transcribes only the retail UPC and six lot identifiers for that one notice. Canonical fixture-field SHA-256: `04ccfe70f99a9e480c99bc49e5f4a56628c416d824afcf7d2c04e42ae410937c`; this pins the transcribed fields, not FDA page bytes. The different-product and different-lot cases are synthetic controls, not other recall or clearance records.

Run from the monolith checkout root with Python 3.10+ (stdlib only, no network):

```text
python tools/research/c3/l02_historical_recall_identity.py
```

Observed: **7/7 controls pass**. Exact retail UPC plus listed lot matches; a different UPC with the same lot and the same UPC with a different lot each differ from this notice; a missing lot, partial lot, lot without a UPC, and generic food name have insufficient identifiers. **6/6 source-listed lots** match the pinned retail UPC. A mismatch, incomplete identifiers, or a historical match must not be used as a current clearance or safety decision.

This is not a product feature, a full-feed parser, a backtest of the blinded pack, or a prevalence/performance estimate. The next product prerequisite is a trusted package identifier and lot bound to the actual candidate, plus an independently scoped current recall source and freshness policy. Do not block generic ingredients based on a branded recall.
