"""Put two eligible-cohort conditions side by side.

The first run used the raw feature blocks. The second uses the same graph with
each block z-scored across eligible nodes. Everything else is identical: same
split seed, same model seeds, same candidate universe, same arms, same epochs.

This tool only reads the two receipts and reports what each one measured. It
does not select a winner: a difference between conditions is a difference
between inputs, not evidence that gating works.

Usage:
    python -m tools.research.l50.compare_conditions \
        --unnormalized evidence/l50-eligible-20261207/eligible-comparison.json \
        --standardized evidence/l50-eligible-standardized-20261207/eligible-comparison.json \
        --json-out evidence/l50-eligible-standardized-20261207/condition-comparison.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
from typing import Any, Dict, List, Optional, Sequence

ARMS = ("concat", "gated", "semantic_only", "chemical_only")


def _sha256(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _mean(values: Sequence[float]) -> float:
    return statistics.mean(values) if values else float("nan")


def _summarise(report: Dict[str, Any]) -> Dict[str, Any]:
    runs = report["runs"]
    per_arm: Dict[str, Any] = {}
    for name in ARMS:
        entry: Dict[str, Any] = {}
        for k in (1, 5, 10):
            values = []
            for run in runs:
                arms = {arm["name"]: arm for arm in run["arms"]}
                values.append(arms[name]["overall"]["hit@k"][f"hit@{k}"])
            entry[f"hit@{k}"] = {"mean": _mean(values), "per_seed": values}
        mrr = []
        losses = []
        for run in runs:
            arms = {arm["name"]: arm for arm in run["arms"]}
            mrr.append(arms[name]["overall"]["mrr"])
            losses.append(arms[name]["train_loss_last_epoch"])
        entry["mrr"] = {"mean": _mean(mrr), "per_seed": mrr}
        entry["train_loss_last_epoch"] = {"mean": _mean(losses), "per_seed": losses}
        per_arm[name] = entry

    gates = []
    for run in runs:
        arms = {arm["name"]: arm for arm in run["arms"]}
        gates.append(arms["gated"]["mean_gate_weights"])

    paired = report["summary"]["paired"]["gated_vs_concat"]["hit@1_delta"]
    return {
        "state": report["state"],
        "claim_eligible": report["claim_eligible"],
        "cohort": report["cohort"],
        "contract": report["contract"],
        "split": report["split"],
        "strata_counts": report["strata_counts"],
        "per_arm": per_arm,
        "gate_weights_per_seed": gates,
        "gate_weights_mean": [
            _mean([gate[index] for gate in gates if gate is not None])
            for index in range(len(gates[0]) if gates and gates[0] else 0)
        ],
        "gated_minus_concat_hit@1": {
            "mean": paired["mean"],
            "per_seed": paired["per_seed"],
            "seeds_positive": paired["seeds_positive"],
            "seeds_negative": paired["seeds_negative"],
            "seeds_exact_p_below_0_05": paired["seeds_exact_p_below_0_05"],
        },
    }


def compare(unnormalized: Dict[str, Any], standardized: Dict[str, Any]) -> Dict[str, Any]:
    left = _summarise(unnormalized)
    right = _summarise(standardized)

    deltas: Dict[str, Any] = {}
    for name in ARMS:
        deltas[name] = {}
        for k in (1, 5, 10):
            a = left["per_arm"][name][f"hit@{k}"]["mean"]
            b = right["per_arm"][name][f"hit@{k}"]["mean"]
            deltas[name][f"hit@{k}"] = b - a
        deltas[name]["mrr"] = (
            right["per_arm"][name]["mrr"]["mean"] - left["per_arm"][name]["mrr"]["mean"]
        )
        deltas[name]["train_loss_last_epoch"] = (
            right["per_arm"][name]["train_loss_last_epoch"]["mean"]
            - left["per_arm"][name]["train_loss_last_epoch"]["mean"]
        )

    same_split = (
        left["split"] == right["split"]
        and left["strata_counts"] == right["strata_counts"]
        and left["contract"]["model_seeds"] == right["contract"]["model_seeds"]
        and left["contract"]["epochs"] == right["contract"]["epochs"]
        and left["cohort"]["nodes"] == right["cohort"]["nodes"]
    )

    return {
        "record_type": "lead_l50_condition_comparison",
        "state": "SIDE_BY_SIDE_OF_TWO_FEATURE_CONDITIONS",
        "claim_eligible": False,
        "design_controlled": same_split,
        "control_note": (
            "split seed, model seeds, epochs, arms, candidate mode and node set are identical; "
            "the only change is per-block z-scoring"
            if same_split
            else "the two receipts are not a controlled pair"
        ),
        "conditions": {"unnormalized": left, "standardized": right},
        "standardized_minus_unnormalized": deltas,
        "reading": (
            "a positive delta means the standardized condition scored higher. The comparison is "
            "still a single frozen 144-case split with 5 model seeds, so a small delta is "
            "directional only; it cannot support a contract claim."
        ),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unnormalized", required=True)
    parser.add_argument("--standardized", required=True)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)

    unnormalized = json.load(open(args.unnormalized, "r", encoding="utf-8"))
    standardized = json.load(open(args.standardized, "r", encoding="utf-8"))
    report = compare(unnormalized, standardized)
    report["inputs"] = {
        "unnormalized_sha256": _sha256(args.unnormalized),
        "standardized_sha256": _sha256(args.standardized),
    }

    payload = json.dumps(report, indent=2, sort_keys=True)
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload + "\n")
    print(
        json.dumps(
            {
                "design_controlled": report["design_controlled"],
                "hit@1": {
                    name: {
                        "unnormalized": round(
                            report["conditions"]["unnormalized"]["per_arm"][name]["hit@1"]["mean"], 4
                        ),
                        "standardized": round(
                            report["conditions"]["standardized"]["per_arm"][name]["hit@1"]["mean"], 4
                        ),
                        "delta": round(report["standardized_minus_unnormalized"][name]["hit@1"], 4),
                    }
                    for name in ARMS
                },
                "gated_minus_concat_hit@1": {
                    condition: {
                        "mean": round(block["gated_minus_concat_hit@1"]["mean"], 4),
                        "seeds_positive": block["gated_minus_concat_hit@1"]["seeds_positive"],
                    }
                    for condition, block in report["conditions"].items()
                },
                "gate_weights_mean": {
                    condition: [round(value, 4) for value in block["gate_weights_mean"]]
                    for condition, block in report["conditions"].items()
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
