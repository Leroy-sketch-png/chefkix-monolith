"""Summarise an existing development seed sweep without retraining.

The sweep receipt stores per-case ranks, so Hit@K, MRR and paired comparisons can
be recovered for every arm and stratum without touching the model. This is a
derived view of existing bytes, not new evidence: the source receipt keeps its
own state and claim blockers.

Usage:
    python -m tools.research.l50.summarize_seed_sweep \
        --sweep evidence/l50-real-graph-20261206/seed-sweep.json \
        --out evidence/l50-real-graph-20261206/seed-sweep-summary.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
from typing import Any, Dict, List, Optional, Sequence

from tools.research.l50.arm_comparison import mcnemar_exact

K_LIST = (1, 5, 10)
STRATA = ("repeated", "unseen")


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _dist(values: Sequence[float]) -> Dict[str, Any]:
    return {
        "mean": statistics.mean(values),
        "sample_sd": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "max": max(values),
        "per_seed": list(values),
    }


def _block(arm: Dict[str, Any], stratum: Optional[str]) -> Dict[str, Any]:
    return arm["overall"] if stratum is None else arm["by_stratum"][stratum]


def _arm_metrics(arm: Dict[str, Any], stratum: Optional[str]) -> Dict[str, Any]:
    block = _block(arm, stratum)
    return {
        "denominator": block["n"],
        "hit": {f"hit@{k}": block["hit@k"][f"hit@{k}"] for k in K_LIST},
        "mrr": block["mrr"],
        "hit@1_ci": block["hit@1_ci"],
        "failures": arm["failures"],
    }


def _rank_delta(left_ranks: Sequence[int], right_ranks: Sequence[int], k: int) -> Dict[str, Any]:
    left_hits = [rank <= k for rank in left_ranks]
    right_hits = [rank <= k for rank in right_ranks]
    only_left = sum(1 for a, b in zip(left_hits, right_hits) if a and not b)
    only_right = sum(1 for a, b in zip(left_hits, right_hits) if b and not a)
    n = len(left_ranks)
    return {
        "k": k,
        "n": n,
        "only_left": only_left,
        "only_right": only_right,
        "hit_rate_delta": (only_left - only_right) / n if n else 0.0,
        "mcnemar_exact_p": mcnemar_exact(only_left, only_right),
    }


def _mrr_delta(left_ranks: Sequence[int], right_ranks: Sequence[int]) -> float:
    left = sum(1.0 / rank for rank in left_ranks) / len(left_ranks)
    right = sum(1.0 / rank for rank in right_ranks) / len(right_ranks)
    return left - right


def build_summary(sweep_path: str) -> Dict[str, Any]:
    sweep = json.load(open(sweep_path, "r", encoding="utf-8"))
    if sweep.get("record_type") != "lead_l50_dev_seed_sweep":
        raise ValueError("input is not a lead_l50_dev_seed_sweep receipt")
    runs = sweep["runs"]
    if not runs:
        raise ValueError("sweep has no runs")

    arm_names = [arm["name"] for arm in runs[0]["arms"]]
    for run in runs:
        names = [arm["name"] for arm in run["arms"]]
        if names != arm_names:
            raise ValueError("arm order differs across seeds")

    per_arm: Dict[str, Any] = {}
    for name in arm_names:
        arm_seeds = []
        for run in runs:
            arm = next(entry for entry in run["arms"] if entry["name"] == name)
            arm_seeds.append(_arm_metrics(arm, None))
        summary = {
            "overall": {
                "denominator": arm_seeds[0]["denominator"],
                "hit": {
                    f"hit@{k}": _dist([entry["hit"][f"hit@{k}"] for entry in arm_seeds])
                    for k in K_LIST
                },
                "mrr": _dist([entry["mrr"] for entry in arm_seeds]),
                "hit@1_ci_per_seed": [entry["hit@1_ci"] for entry in arm_seeds],
                "failures_total": sum(entry["failures"] for entry in arm_seeds),
            },
            "by_stratum": {},
        }
        for stratum in STRATA:
            stratum_seeds = []
            for run in runs:
                arm = next(entry for entry in run["arms"] if entry["name"] == name)
                stratum_seeds.append(_arm_metrics(arm, stratum))
            summary["by_stratum"][stratum] = {
                "denominator": stratum_seeds[0]["denominator"],
                "hit": {
                    f"hit@{k}": _dist([entry["hit"][f"hit@{k}"] for entry in stratum_seeds])
                    for k in K_LIST
                },
                "mrr": _dist([entry["mrr"] for entry in stratum_seeds]),
            }
        per_arm[name] = summary

    pair_names = sorted({name for run in runs for name in run["paired"]})
    pairs: Dict[str, Any] = {}
    for pair_name in pair_names:
        left_name, right_name = pair_name.split("_vs_")
        per_seed = []
        for run in runs:
            left = next(entry for entry in run["arms"] if entry["name"] == left_name)
            right = next(entry for entry in run["arms"] if entry["name"] == right_name)
            per_seed.append(
                {
                    "hit_deltas": {
                        f"hit@{k}": _rank_delta(left["ranks"], right["ranks"], k)
                        for k in K_LIST
                    },
                    "mrr_delta": _mrr_delta(left["ranks"], right["ranks"]),
                }
            )
        pairs[pair_name] = {
            "left": left_name,
            "right": right_name,
            "per_seed": per_seed,
            "hit@1_delta": _dist([entry["hit_deltas"]["hit@1"]["hit_rate_delta"] for entry in per_seed]),
            "hit@5_delta": _dist([entry["hit_deltas"]["hit@5"]["hit_rate_delta"] for entry in per_seed]),
            "hit@10_delta": _dist([entry["hit_deltas"]["hit@10"]["hit_rate_delta"] for entry in per_seed]),
            "mrr_delta": _dist([entry["mrr_delta"] for entry in per_seed]),
            "hit@1_positive_seed_count": sum(
                entry["hit_deltas"]["hit@1"]["hit_rate_delta"] > 0 for entry in per_seed
            ),
            "hit@1_negative_seed_count": sum(
                entry["hit_deltas"]["hit@1"]["hit_rate_delta"] < 0 for entry in per_seed
            ),
            "interpretation": "descriptive across model seeds; seed is the unit, not a case; not an inferential claim",
        }

    return {
        "record_type": "lead_l50_seed_sweep_derived_summary",
        "state": "DERIVED_VIEW_OF_EXISTING_SWEEP_NOT_NEW_EVIDENCE",
        "claim_eligible": False,
        "source_sweep_path": os.path.abspath(sweep_path),
        "source_sweep_sha256": sha256_file(sweep_path),
        "source_state": sweep.get("state"),
        "source_claim_blockers": sweep.get("claim_blockers"),
        "seeds": sweep.get("seeds"),
        "epochs": sweep.get("epochs"),
        "holdout_definition": sweep.get("holdout_definition"),
        "per_arm": per_arm,
        "paired": pairs,
        "limits": [
            "recomputed from the original per-case ranks; no model was retrained",
            "the source sweep remains exploratory and claim-ineligible",
            "the 10-case unseen stratum supports only coarse descriptive statements",
            "paired McNemar is per seed; it is not a cross-seed inferential test",
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sweep", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    report = build_summary(args.sweep)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({k: report[k] for k in ("state", "source_sweep_sha256")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
