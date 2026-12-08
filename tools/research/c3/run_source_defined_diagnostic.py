"""Fixed fixture REPLAY, run with python -m tools.research.c3.run_source_defined_diagnostic."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType

from tools.research.c3.paired_allergen_screening import evaluate
from tools.research.c3.verified_allergen_manifest import load_manifest


AI_REF = "9b9bc71b3e25a513980b7cbc26725f9269220d2e"
POLICY = "src/allergen_safety.py"
POLICY_SHA = "ce16d8b45370c4a1f1cfe6696590605883281d9a5a81da7d53f6df271465aac3"
UK = "https://www.gov.uk/government/publications/how-to-trace-weigh-and-distribute-fish-products/common-species-codes-and-names-for-fish-landed-in-the-uk"
FDA_SPECIES = "https://www.hfpappexternal.fda.gov/scripts/fdcc/index.cfm?id=Nephrops_norvegicus&set=SeafoodList"
FDA_LABEL = "https://www.fda.gov/consumers/consumer-updates/have-food-allergies-read-label"

# Authored after the earlier result was seen; no independent adjudication.
CASES = (
    ("SRC-01", "crustacean", "langoustine", "crustaceans", "yes", (
        (UK, "NEP row identifies langoustine as Nephrops norvegicus."),
        (FDA_SPECIES, "Taxonomic classification: Crustacean."),
    )),
    ("SRC-02", "crustacean", "shrimp", "crustaceans", "yes", (
        (FDA_LABEL, "Major food allergens list names shrimp as crustacean shellfish."),
    )),
    ("SRC-08", "butter", "olive oil", "milk", "unknown", ()),
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_policy(root):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args])

    if git("rev-parse", "HEAD").decode().strip() != AI_REF:
        raise ValueError(f"AI checkout HEAD must be {AI_REF}")
    source = (root / POLICY).read_bytes()
    blob = git("show", f"{AI_REF}:{POLICY}")
    if source.replace(b"\r\n", b"\n") != blob or sha(source) != POLICY_SHA:
        raise ValueError("AI policy file does not match pinned Git blob and checkout bytes")
    module = ModuleType("_l02_pinned_policy")
    sys.modules[module.__name__] = module
    exec(compile(source, str(root / POLICY), "exec"), module.__dict__)
    return module.filter_substitutions


def replay(ai_root, output):
    screen = load_policy(ai_root)
    output.mkdir()

    def write(name, value):
        path = output / f"{name}.json"
        data = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
        path.write_bytes(data)
        return {"path": path.name, "sha256": sha(data)}

    ids = [row[0] for row in CASES]
    contexts = {cid: f"{cid}-CTX" for cid in ids}
    inputs, before, after, labels = [], [], [], []
    for cid, original, candidate, flag, label, evidence in CASES:
        candidate_id = f"{cid}-C1"
        identity = {"case_id": cid, "context_id": contexts[cid]}
        raw = [{"name": candidate, "confidenceScore": 0.9}]
        inputs.append({**identity, "original": original, "reason": "allergy",
                       "allergen_flags": [flag], "dietary_tags": [],
                       "candidate_id": candidate_id, "candidate": raw[0].copy()})
        retained = bool(screen(original, raw, "allergy", [], [flag]))
        before.append({**identity, "status": "returned", "candidate_ids": [candidate_id]})
        after.append({**identity, "status": "returned",
                      "candidate_ids": [candidate_id] if retained else [],
                      "withheld_candidate_ids": [] if retained else [candidate_id]})
        labels.append({**identity, "candidate_id": candidate_id, "declared_group_violation": label,
                       "trace_policy_violation": "unknown",
                       "sources": [{"url": url, "locator": locator} for url, locator in evidence]})

    artifacts = {
        "protocol": write("protocol", {
            "scope": "Fixed fixture REPLAY after prior results were seen; source-defined conformance only.",
            "limits": "Authored labels, not independent adjudication, empirical efficacy, safety, or the 208-case frame.",
            "ai_commit": AI_REF, "policy_path": POLICY, "policy_checkout_sha256": POLICY_SHA,
            "label_rule": "YES only for a cited exact declared-group conflict; otherwise UNKNOWN. No trace labels.",
        }),
        "case_frame": write("case_frame", {"case_ids": ids, "context_ids": contexts, "inputs": inputs}),
    }
    scope = {"case_ids": ids, **{f"{key}_sha256": spec["sha256"] for key, spec in artifacts.items()}}
    for key, rows in (("before", before), ("after", after), ("labels", labels)):
        artifacts[key] = write(key, {"scope": scope, "labels" if key == "labels" else "records": rows})
    manifest = write("manifest", {
        "schema_version": 1, "evidence_class": "source_bound_unadjudicated",
        "rights_status": "authorized", "source_locator": "labels.json (authored paraphrases of public sources)",
        "adjudication_status": "not_adjudicated", "scope": scope, "artifacts": artifacts,
    })
    document, receipt = load_manifest(output / manifest["path"])
    result = evaluate(document)
    retained_ids = {cid for case in document["cases"] for cid in case["after"]["candidate_ids"]}
    retained_counts = {
        category: sum(label["candidate_id"] in retained_ids and label["declared_group_violation"] == value
                      for label in document["labels"])
        for category, value in (("known_conflicts", "yes"), ("unknowns", "unknown"))
    }
    return {"manifest_receipt": receipt, "retained": retained_counts, "aggregate_report": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ai-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New directory for the byte-bound replay bundle")
    args = parser.parse_args()
    print(json.dumps(replay(args.ai_root, args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
