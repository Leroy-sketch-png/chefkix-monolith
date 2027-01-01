"""Check bounded local graph fields used by the source projections."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def relevant_fields(row, alternative):
    edges = row.get("substitutions") or []
    matches = [edge for edge in edges if isinstance(edge, dict)
               and str(edge.get("alternative", "")).strip().lower() == alternative]
    return {
        "canonicalName": row.get("canonicalName"), "name": row.get("name"),
        "aliases": row.get("aliases"), "category": row.get("category"),
        "commonUnits": row.get("commonUnits"), "allergenFlags": row.get("allergenFlags"),
        "isCommon": row.get("isCommon"),
        "matchingEdges": [{key: edge.get(key) for key in
                           ("alternative", "context", "ratio", "culinaryUses", "techniqueEvidence")}
                          for edge in matches],
    }


def matches_projection(fields, ingredient):
    expected = {
        "canonicalName": "garlic", "name": "Garlic", "aliases": ["ail", "ajo", "toi"],
        "category": "produce", "commonUnits": ["cloves", "heads", "tsp minced"],
        "allergenFlags": [], "isCommon": True,
        "matchingEdges": [{"alternative": "Garlic powder", "context": "general", "ratio": 0.25,
                           "culinaryUses": None, "techniqueEvidence": None}],
    } if ingredient == "garlic" else {
        "canonicalName": "tomato", "name": "Tomato", "aliases": ["tomate"],
        "category": "produce", "commonUnits": ["whole", "cups diced", "can (400g)"],
        "allergenFlags": [], "isCommon": True,
        "matchingEdges": [{"alternative": "Canned tomatoes", "context": "in cooking", "ratio": 1.0,
                           "culinaryUses": None, "techniqueEvidence": None}],
    }
    if ingredient == "lemon":
        expected = {
            "canonicalName": "lemon", "name": "Lemon", "aliases": [], "category": "produce",
            "commonUnits": ["whole", "tbsp juice", "tsp zest"], "allergenFlags": [], "isCommon": True,
            "matchingEdges": [{"alternative": "Lime", "context": "general", "ratio": 1.0,
                               "culinaryUses": None, "techniqueEvidence": None}],
        }
    return fields == expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ingredient", choices=("garlic", "tomato", "lemon"), required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    request = Request("http://localhost:8080/api/v1/knowledge/ingredients/" + args.ingredient,
                      headers={"Accept": "application/json"})
    with build_opener(NoRedirect).open(request, timeout=15) as response:
        raw = response.read(1_048_577)
        if response.status != 200 or len(raw) > 1_048_576:
            raise ValueError("Unexpected local graph response")
    envelope = json.loads(raw)
    if envelope.get("success") is not True or not isinstance(envelope.get("data"), dict):
        raise ValueError("Unexpected local graph envelope")
    alternative = {"garlic": "garlic powder", "tomato": "canned tomatoes", "lemon": "lime"}[args.ingredient]
    fields = relevant_fields(envelope["data"], alternative)
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    receipt = {"observedAtUtc": datetime.now(timezone.utc).isoformat(), "httpStatus": 200,
               "scope": "Local legacy GET, selected " + args.ingredient + " fields only",
               "selectedFields": fields, "selectedFieldsSha256": hashlib.sha256(canonical).hexdigest(),
               "matchesProjection": matches_projection(fields, args.ingredient),
               "limitation": "Running image is not pinned to this checkout. The new response field is not deployed."}
    Path(args.output).write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Local graph matches projection:", receipt["matchesProjection"])
    return 0 if receipt["matchesProjection"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
