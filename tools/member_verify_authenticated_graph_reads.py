"""Bounded local T-09 diagnostic. Stores only HTTP status and response digests."""

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "http://localhost:8080/api/v1"
ROUTES = {
    "suggestions": "/knowledge/ingredients/lemon/substitutions",
    "legacyGraph": "/knowledge/graph?root=lemon&depth=1&limit=25",
    "researchSnapshot": "/graph/evidence/snapshot?centerIngredientId=726&depth=0&limit=1",
    "researchPair": "/graph/evidence?sourceIngredientId=726&candidateIngredientId=1351",
    "productExplorer": "/knowledge/product/foods?q=rice&limit=10",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def request_json(opener, path, token=None, body=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(BASE + path, headers=headers,
                      data=json.dumps(body).encode() if body is not None else None)
    try:
        response = opener.open(request, timeout=20)
    except HTTPError as exc:
        response = exc
    with response:
        status = response.status
        raw = response.read(4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("response_too_large")
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeError):
        payload = None
    return status, payload


def observe(opener, route, token):
    status, body = request_json(opener, route, token)
    result = {"httpStatus": status}
    if body is not None:
        result["responseSha256"] = digest(body)
        if isinstance(body, dict):
            result["domainSha256"] = digest(body.get("data", body))
            if isinstance(body.get("success"), bool):
                result["success"] = body["success"]
            if isinstance(body.get("status"), str):
                result["state"] = body["status"]
    return result


def required_reads_available(before, reads, after):
    observations = [*before.values(), *reads.values(), *after.values()]
    return (
        all(item["httpStatus"] == 200 and item.get("success", True) for item in observations)
        and all(reads[name].get("state") == "AVAILABLE"
                for name in ("researchSnapshot", "researchPair"))
    )


def run(opener, username, password):
    status, login = request_json(opener, "/auth/login",
                                 body={"emailOrUsername": username, "password": password})
    token = (login or {}).get("data", {}).get("accessToken") if isinstance(login, dict) else None
    if status != 200 or not isinstance(token, str) or not token:
        raise ValueError("local_login_failed")
    before = {name: observe(opener, ROUTES[name], token)
              for name in ("suggestions", "legacyGraph")}
    reads = {name: observe(opener, ROUTES[name], token)
             for name in ("legacyGraph", "researchSnapshot", "researchPair", "productExplorer")}
    after = {name: observe(opener, ROUTES[name], token)
             for name in ("suggestions", "legacyGraph")}
    equal = {name: before[name] == after[name] for name in before}
    equal["legacyGraphRead"] = before["legacyGraph"] == reads["legacyGraph"]
    return {
        "observedAtUtc": datetime.now(timezone.utc).isoformat(),
        "scope": "local authenticated GETs, one running configuration",
        "before": before, "reads": reads, "after": after,
        "unchanged": equal,
        "requiredReadsAvailable": required_reads_available(before, reads, after),
        "limitations": [
            "No feature flags were changed or independently verified.",
            "Response equality does not prove database-wide non-mutation.",
            "Unavailable routes do not demonstrate a successful research or Explorer read.",
            "No source revision is established for the running image.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    user, password = os.getenv("M02_TEST_USER"), os.getenv("M02_TEST_PASSWORD")
    if not user or not password:
        parser.error("local test credentials are required in environment variables")
    try:
        result = run(build_opener(NoRedirect), user, password)
        with open(args.output, "x", encoding="utf-8") as output:
            json.dump(result, output, indent=2)
            output.write("\n")
        print(json.dumps({"unchanged": result["unchanged"],
                          "readStatuses": {k: v["httpStatus"] for k, v in result["reads"].items()}}))
        return 0 if all(result["unchanged"].values()) and result["requiredReadsAvailable"] else 1
    except (OSError, URLError, ValueError) as exc:
        print(json.dumps({"status": "unavailable", "errorType": type(exc).__name__}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
