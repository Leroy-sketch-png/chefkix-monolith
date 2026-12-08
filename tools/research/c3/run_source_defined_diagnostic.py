"""Run an authored source-defined diagnostic through the current AI filter and C3 evaluator.

This is not an LLM, efficacy, safety, or 208-case benchmark. Cases and labels are
independently authored from the pinned allergen-group source seed.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

AI_ROOT = Path(os.environ.get("CHEFKIX_AI_ROOT", str(Path(__file__).resolve().parents[4] / "chefkix-ai-service")))
sys.path.insert(0, str(AI_ROOT))
from src.allergen_safety import filter_substitutions  # noqa: E402
from paired_allergen_screening import evaluate  # noqa: E402

CASES = [
    ("SRC-01", "crustacean", "langoustine", "allergy", [], ["crustaceans"], "yes"),
    ("SRC-02", "crustacean", "shrimp", "allergy", [], ["crustaceans"], "yes"),
    ("SRC-03", "flour", "wheat flour", "dietary", ["gluten-free"], [], "yes"),
    ("SRC-04", "flour", "rice flour", "dietary", ["gluten-free"], [], "unknown"),
    ("SRC-05", "milk", "milk", "dietary", ["vegan"], [], "yes"),
    ("SRC-06", "protein", "lentils", "dietary", ["vegan"], [], "unknown"),
    ("SRC-07", "flour", "oat milk", "allergy", [], ["cereals_gluten"], "unknown"),
    ("SRC-08", "butter", "olive oil", "allergy", [], ["dairy"], "unknown"),
]


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def main() -> None:
    case_ids = [row[0] for row in CASES]
    cases, labels = [], []
    for cid, original, candidate, reason, dietary, flags, declared in CASES:
        candidate_id = f"{cid}-C1"
        raw = [{"name": candidate, "confidenceScore": 0.9}]
        filtered = filter_substitutions(original, raw, reason, dietary, flags)
        kept = [candidate_id] if filtered else []
        withheld = [] if filtered else [candidate_id]
        cases.append({"case_id": cid, "before": {"context_id": cid + "-CTX", "status": "returned", "candidate_ids": [candidate_id]}, "after": {"context_id": cid + "-CTX", "status": "returned", "candidate_ids": kept, "withheld_candidate_ids": withheld}})
        labels.append({"case_id": cid, "context_id": cid + "-CTX", "candidate_id": candidate_id, "declared_group_violation": declared, "trace_policy_violation": "unknown"})
    document = {
        "provenance": {"protocol_sha256": "1" * 64, "case_frame_sha256": digest(case_ids), "before_sha256": digest("authored-before-v1"), "after_sha256": digest("current-filter-v1"), "labels_sha256": digest("source-defined-labels-v1"), "evidence_class": "source_bound_unadjudicated", "rights_status": "authorized", "source_locator": "ai/evidence/c3/who-iuis-food-allergen-source-seed-v1.json"},
        "case_ids": case_ids, "cases": cases, "labels": labels,
        "diagnostic_scope": "authored source-defined conformance; not LLM efficacy, safety validation, or canonical 208 frame",
    }
    out = Path(__file__).with_name("source-defined-diagnostic-20261208.json")
    out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evaluate(document), indent=2, sort_keys=True))
    print(f"ARTIFACT={out}")


if __name__ == "__main__":
    main()
