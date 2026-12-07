"""Plan the powered follow-up on the cohort that was actually scored.

The eligible comparison produced a real negative delta on a 144-case test split.
That split cannot resolve a small effect, so the useful next question is: what
would the same cohort need in order to answer it?

This tool reads the eligible comparison receipt, measures the disagreement and
delta that actually occurred, and reports the minimum detectable difference for
the two case counts the cohort supports:

- 1,440 directed substitution cases;
- 1,137 unique undirected pairs (removes 351 reciprocal duplicates).

It is planning arithmetic, not a result. The discordance and delta come from 144
cases, so they are themselves noisy; both are carried forward unchanged.

Usage:
    python -m tools.research.l50.plan_eligible_power \
        --comparison evidence/l50-eligible-20261207/eligible-comparison.json \
        --build-receipt evidence/l50-eligible-20261207/build_receipt.json \
        --json-out evidence/l50-eligible-20261207/eligible-power.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
from typing import Any, Dict, List, Optional, Sequence

from tools.research.l50.design_feasibility import mde_paired, power_paired


def _sha256(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _b_c(ranks_left: Sequence[int], ranks_right: Sequence[int], k: int) -> tuple:
    b = sum(1 for left, right in zip(ranks_left, ranks_right) if left <= k < right)
    c = sum(1 for left, right in zip(ranks_left, ranks_right) if right <= k < left)
    return b, c


def _reading(delta: float) -> str:
    if delta < 0:
        return (
            "the observed delta is negative, so power here is the chance of detecting a "
            "difference of that magnitude, not evidence that gating helps. A negative delta "
            "at the observed discordance needs the same case count to be called a loss."
        )
    if delta > 0:
        return (
            "the observed delta is positive, so power here is the chance of detecting a "
            "difference of that magnitude; it is not evidence that the difference is real."
        )
    return "the observed delta is zero, so the power figures describe a null result."


def plan(comparison: Dict[str, Any], build_receipt: Dict[str, Any]) -> Dict[str, Any]:
    runs = comparison["runs"]
    discordances: List[float] = []
    deltas: List[float] = []
    b_values: List[int] = []
    c_values: List[int] = []
    n_test = None
    for run in runs:
        arms = {arm["name"]: arm for arm in run["arms"]}
        left = arms["gated"]["ranks"]
        right = arms["concat"]["ranks"]
        if n_test is None:
            n_test = len(left)
        b, c = _b_c(left, right, 1)
        b_values.append(b)
        c_values.append(c)
        discordances.append((b + c) / len(left))
        deltas.append((b - c) / len(left))

    mean_discordance = statistics.mean(discordances)
    mean_delta = statistics.mean(deltas)
    cases = build_receipt["substitution_cases"]
    directed = int(cases["directed_edges"])
    unique_pairs = int(cases["unique_undirected_pairs"])

    def _row(n: int) -> Dict[str, Any]:
        mde = 100.0 * mde_paired(mean_discordance, n)
        power = power_paired(mean_delta, mean_discordance, n)
        return {
            "n": n,
            "mde_pp_at_80pct_power": mde,
            "power_at_observed_delta": power,
        }

    return {
        "record_type": "lead_l50_eligible_power_plan",
        "state": "PLANNING_ARITHMETIC_ON_OBSERVED_144_CASE_SPLIT",
        "claim_eligible": False,
        "observed": {
            "test_cases": n_test,
            "model_seeds": comparison["contract"]["model_seeds"],
            "discordance_mean": mean_discordance,
            "discordance_per_seed": discordances,
            "gated_minus_concat_hit@1_mean": mean_delta,
            "only_gated_hits": b_values,
            "only_concat_hits": c_values,
        },
        "single_split": {
            "n": n_test,
            "mde_pp_at_80pct_power": 100.0 * mde_paired(mean_discordance, n_test),
            "power_at_observed_delta": power_paired(mean_delta, mean_discordance, n_test),
        },
        "cross_fitting_directed_cases": _row(directed),
        "cross_fitting_unique_pairs": _row(unique_pairs),
        "reading": _reading(mean_delta),
        "limits": [
            "discordance and delta are estimated from 144 cases and are themselves uncertain",
            "discordance is gated-vs-concat disagreement, not positive-vs-catalog difficulty",
            "the mapping to recipe-level pairs assumes cases are exchangeable, which they are not",
            "the eligible cohort is 266 nodes, not the 359-node graph or a contracted cohort",
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", required=True)
    parser.add_argument("--build-receipt", required=True)
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)

    comparison = json.load(open(args.comparison, "r", encoding="utf-8"))
    build_receipt = json.load(open(args.build_receipt, "r", encoding="utf-8"))
    report = plan(comparison, build_receipt)
    report["inputs"] = {
        "comparison_sha256": _sha256(args.comparison),
        "build_receipt_sha256": _sha256(args.build_receipt),
    }

    payload = json.dumps(report, indent=2, sort_keys=True)
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload + "\n")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
