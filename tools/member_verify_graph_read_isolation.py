"""Compare public local graph and suggestion responses around graph reads.

Only GETs to the local development server are permitted. The receipt contains
response hashes and counts, never response bodies or credentials.
"""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE = "http://localhost:8080/api/v1/knowledge"
SUGGESTIONS = "/ingredients/lemon/substitutions"
GRAPH = "/graph?root=lemon&depth=1&limit=25"


def read_data(path):
    request = Request(BASE + path, method="GET", headers={"Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise ValueError(f"Unexpected HTTP status {response.status}")
        body = json.load(response)
    if body.get("success") is not True or "data" not in body:
        raise ValueError("Unexpected response envelope")
    return body["data"]


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def run():
    suggestion_before = read_data(SUGGESTIONS)
    graph_before = read_data(GRAPH)
    graph_read = read_data(GRAPH)
    suggestion_after = read_data(SUGGESTIONS)
    graph_after = read_data(GRAPH)
    if not isinstance(suggestion_before, list) or not isinstance(suggestion_after, list):
        raise ValueError("Unexpected suggestion shape")
    if not isinstance(graph_before, dict) or not isinstance(graph_after, dict):
        raise ValueError("Unexpected graph shape")
    if not suggestion_before or not graph_before.get("nodes"):
        raise ValueError("Empty baseline cannot demonstrate this scenario")
    unchanged = (
        suggestion_before == suggestion_after
        and graph_before == graph_read == graph_after
    )
    return {
        "observedAtUtc": datetime.now(timezone.utc).isoformat(),
        "scope": "local legacy public GET routes, Lemon",
        "suggestions": {
            "beforeSha256": digest(suggestion_before),
            "afterSha256": digest(suggestion_after),
            "count": len(suggestion_before),
        },
        "graph": {
            "beforeSha256": digest(graph_before),
            "readSha256": digest(graph_read),
            "afterSha256": digest(graph_after),
            "nodeCount": len(graph_before["nodes"]),
            "edgeCount": len(graph_before.get("edges", [])),
        },
        "unchanged": unchanged,
        "limitations": [
            "Response equality does not establish database-wide non-mutation.",
            "Authenticated research snapshot, product Explorer and feature flags are not exercised.",
            "The running image is not asserted to match the source checkout.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", help="Write the sanitized receipt to this JSON file")
    args = parser.parse_args()
    try:
        receipt = run()
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        print(json.dumps({"status": "unavailable", "errorType": type(exc).__name__}))
        return 2
    result = json.dumps(receipt, indent=2) + "\n"
    if args.output:
        with open(args.output, "x", encoding="utf-8") as output:
            output.write(result)
    print(result, end="")
    return 0 if receipt["unchanged"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
