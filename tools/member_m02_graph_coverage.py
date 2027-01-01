"""Inspect local exact-name graph coverage for the frozen M-02 target labels."""

import argparse
import json
import os
from datetime import datetime, timezone
from urllib.parse import quote
from member_verify_authenticated_graph_reads import NoRedirect, build_opener, request_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--supplement", action="store_true")
    args = parser.parse_args()
    user, password = os.getenv("M02_TEST_USER"), os.getenv("M02_TEST_PASSWORD")
    if not user or not password:
        raise SystemExit("Local test credentials required")
    opener = build_opener(NoRedirect)
    status, login = request_json(opener, "/auth/login",
                                 body={"emailOrUsername": user, "password": password})
    token = (login or {}).get("data", {}).get("accessToken")
    if status != 200 or not token:
        raise SystemExit("Local login failed")
    observations = []
    targets = ("garlic", "carrot", "tomato", "potato", "banana", "apple") if args.supplement else ("lemon", "chicken", "rice")
    for target in targets:
        status, response = request_json(opener, "/knowledge/ingredients?q=" + quote(target), token)
        rows = (response or {}).get("data") or []
        if status != 200 or not isinstance(rows, list):
            raise SystemExit("Graph search unavailable")
        matches = [{"canonicalName": row.get("canonicalName"),
                    "substitutionCount": len(row.get("substitutions") or [])}
                   for row in rows]
        observations.append({"target": target, "httpStatus": status, "matches": matches,
                             "exactCanonicalMatch": any(
                                 (row.get("canonicalName") or "").lower() == target for row in rows)})
    print(json.dumps({"observedAtUtc": datetime.now(timezone.utc).isoformat(),
                      "scope": "local legacy graph name search only",
                      "observations": observations,
                      "limitation": "A substring match does not authorize an identity mapping or a new edge."},
                     indent=2))


if __name__ == "__main__":
    main()
