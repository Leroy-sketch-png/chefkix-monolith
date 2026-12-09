"""Offline, one-notice identity diagnostic. Never a current recall or safety check."""

import hashlib
import json
import re


NOTICE = {
    "source": "https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts/"
    "mellace-family-brands-california-inc-issues-allergy-alert-undeclared-milk-allergen-wegmans-semi",
    "fda_published": "2025-06-30",
    "reason": "undeclared milk",
    "product": "Wegmans semi-sweet chocolate nonpareils, 18.5 oz",
    "retail_upc": "077890497876",
    "lots": ("55021", "55031", "55491", "55501", "56061", "56071"),
}


def historical_match(upc: str | None, lot: str | None) -> str:
    """Compare package identifiers to the single frozen notice's retail scope."""
    # Accept only a full retail UPC and literal package lot. No inferred brand,
    # substring matching, prefix matching, or reformatted alternate barcodes.
    upc = re.sub(r"[ -]", "", upc.strip()) if upc is not None else ""
    lot = lot.strip() if lot is not None else ""
    if not re.fullmatch(r"[0-9]{12}", upc) or not re.fullmatch(r"[0-9]{5}", lot):
        return "INSUFFICIENT_IDENTIFIERS"
    if upc != NOTICE["retail_upc"] or lot not in NOTICE["lots"]:
        return "DIFFERENT_FROM_THIS_NOTICE"
    return "EXACT_HISTORICAL_NOTICE_MATCH"


CASES = (
    ("affected", "0 77890 49787 6", "55021", "EXACT_HISTORICAL_NOTICE_MATCH"),
    (
        "different_product_same_lot",
        "036000291452",
        "55021",
        "DIFFERENT_FROM_THIS_NOTICE",
    ),
    (
        "same_product_different_lot",
        "077890497876",
        "55022",
        "DIFFERENT_FROM_THIS_NOTICE",
    ),
    ("missing_lot", "077890497876", None, "INSUFFICIENT_IDENTIFIERS"),
    ("lot_without_product", None, "55021", "INSUFFICIENT_IDENTIFIERS"),
    ("generic_food_name_only", None, None, "INSUFFICIENT_IDENTIFIERS"),
    ("partial_lot", "077890497876", "5502", "INSUFFICIENT_IDENTIFIERS"),
)


def main() -> None:
    outcomes = {case: historical_match(upc, lot) for case, upc, lot, _ in CASES}
    expected = {case: result for case, _, _, result in CASES}
    if outcomes != expected:
        raise SystemExit(f"Historical recall control mismatch: {outcomes}")
    for lot in NOTICE["lots"]:
        if (
            historical_match(NOTICE["retail_upc"], lot)
            != "EXACT_HISTORICAL_NOTICE_MATCH"
        ):
            raise SystemExit("A listed lot failed the source mapping")
    print(
        json.dumps(
            {
                "notice_fields_sha256": hashlib.sha256(
                    json.dumps(NOTICE, sort_keys=True, separators=(",", ":")).encode(
                        "utf-8"
                    )
                ).hexdigest(),
                "outcomes": outcomes,
                "passed_controls": len(outcomes),
                "source_listed_lots_matched": len(NOTICE["lots"]),
                "scope": "one historical FDA company announcement; no current clearance or safety claim",
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
