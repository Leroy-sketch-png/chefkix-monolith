"""Train only on the locked L-01 train partition, then score the frozen new slate.

This deliberately reuses previously exposed training labels as training data;
it never reads old ranks/results and never evaluates the old dev/test cohort.
The frozen slate pairs are excluded from both positive labels and full-softmax
negative candidates. Output checkpoints and ranks belong in a private directory
outside Git.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np
import torch
from torch import nn

from tools.research.l01.train_only_artifact_export import (
    ARMS,
    EARLIER_SCORED_SHA256,
    FEATURE_SHA256,
    FROZEN_CASES_COMMIT,
    FROZEN_CASES_SHA256,
    HOLDOUT_DENYLIST_SHA256,
    LOCKED_SHA256,
    RUNNER_SHA256,
    SEEDS,
    _canonical_pairs,
    instrument_runner_source,
    load_holdout_denylist,
    mask_train_candidates,
    sha256,
    validate_export_records,
)


REPLACEMENT_SLATE_SHA256 = "be54d172d3d26c7f3acbcbbb7c721cb2b5523a65d5405ffee5d103261e1f9103"
REPLACEMENT_CASE_IDS = {"P-LETTUCE-01", "P-MELON-01", "N-WHITES-CONTROL-01"}
TRAIN_ONLY_EXPOSURE = (
    "reused original locked strict train labels; previously exposed in the earlier "
    "five-fold scored-pair manifest; not independent/fresh training"
)


def _canonical_newlines(raw: bytes) -> bytes:
    return raw.replace(b"\r\n", b"\n")


def _pair_key(left: str, right: str) -> tuple[str, str]:
    if left == right:
        raise ValueError("query and candidate IDs must differ")
    return tuple(sorted((left, right)))


def _original_holdout_pairs(holdout: dict[str, Any]) -> set[tuple[str, str]]:
    pairs = set()
    for key in holdout.get("holdout_pair_keys", []):
        endpoints = key.split("/")
        if len(endpoints) != 2 or endpoints[0] >= endpoints[1]:
            raise ValueError("original holdout pairs must be canonical endpoint keys")
        pairs.add((endpoints[0], endpoints[1]))
    return pairs


def validate_replacement_slate(
    raw: bytes,
    locked: dict[str, Any],
    source_frame: dict[str, Any],
    prior_manifest: dict[str, Any],
    original_holdout: dict[str, Any],
) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    canonical = _canonical_newlines(raw)
    if sha256(canonical) != REPLACEMENT_SLATE_SHA256:
        raise ValueError("replacement slate bytes do not match the pre-score freeze pin")
    slate = json.loads(canonical)
    pins = slate.get("locked_inputs", {})
    expected_pins = {
        "runner_sha256": RUNNER_SHA256,
        "locked_manifest_sha256": LOCKED_SHA256,
        "feature_frame_sha256": FEATURE_SHA256,
        "prior_pair_manifest_sha256": EARLIER_SCORED_SHA256,
    }
    if any(pins.get(key) != value for key, value in expected_pins.items()):
        raise ValueError("replacement slate is not bound to the pinned L-01 inputs")
    if (
        pins.get("original_five_case_commit") != FROZEN_CASES_COMMIT
        or pins.get("original_five_case_sha256") != FROZEN_CASES_SHA256
    ):
        raise ValueError("replacement slate changed or failed to bind the original five-case freeze")
    cases = slate.get("cases", [])
    if {case.get("case_id") for case in cases} != REPLACEMENT_CASE_IDS or len(cases) != len(
        REPLACEMENT_CASE_IDS
    ):
        raise ValueError("replacement slate case IDs changed")

    strict = locked["scopes"]["strict"]
    features = strict["features"]
    source_features = source_frame["features"]
    expected_pairs: set[tuple[str, str]] = set()
    for case in cases:
        query_id = case.get("query_id")
        candidates = case.get("candidate_ids")
        if not isinstance(query_id, str) or not isinstance(candidates, list) or not candidates:
            raise ValueError("replacement case must have one query and a fixed candidate list")
        identity = case.get("feature_identity", {})
        ids = [query_id, *candidates]
        if len(set(ids)) != len(ids):
            raise ValueError("replacement query/candidate IDs must be distinct")
        for node_id in ids:
            if node_id not in features or node_id not in source_features:
                raise ValueError(f"replacement case feature is not covered: {case['case_id']}")
            declared = identity.get(node_id)
            source = source_features[node_id]
            if not declared or declared.get("fdc_id") != source.get("fdc"):
                raise ValueError(f"replacement source identity mismatch: {case['case_id']}")
            if declared.get("description") != source.get("desc"):
                raise ValueError(f"replacement source form mismatch: {case['case_id']}")
        labels = case.get("candidate_labels", {})
        if set(labels) != set(candidates):
            raise ValueError("every fixed candidate must have a frozen source label")
        expected_case_pairs = sorted(_pair_key(query_id, candidate) for candidate in candidates)
        declared_case_pairs = [tuple(pair.split("/")) for pair in case.get("pair_keys", [])]
        if declared_case_pairs != expected_case_pairs:
            raise ValueError(f"replacement pair keys mismatch: {case['case_id']}")
        expected_pairs.update(expected_case_pairs)

    declared_new = {tuple(pair.split("/")) for pair in slate.get("all_new_case_pair_keys", [])}
    if declared_new != expected_pairs:
        raise ValueError("replacement manifest does not enumerate every active pair")

    locked_pairs = set()
    for scope in locked["scopes"].values():
        for split in scope["parts"].values():
            locked_pairs.update(_pair_key(left, right) for left, right in split)
    prior_pairs = {
        tuple(sorted(key.split("/"))) for key in prior_manifest.get("folds", {})
    }
    if expected_pairs & (locked_pairs | prior_pairs):
        raise ValueError("a replacement pair was previously scored or occurs in a locked split")

    original_pairs = _original_holdout_pairs(original_holdout)
    feature_ids = set(features)
    # Some original cases were frozen but never had exact-form feature rows.
    # Those pairs cannot be positive labels or full-softmax candidates in this
    # refit; retain only the original denylist pairs that are representable,
    # while requiring every active replacement pair to be represented above.
    represented_original_pairs = {
        pair for pair in original_pairs if pair[0] in feature_ids and pair[1] in feature_ids
    }
    all_holdout_pairs = sorted(represented_original_pairs | expected_pairs)
    if not all_holdout_pairs:
        raise ValueError("combined score-slate denylist cannot be empty")
    return slate, all_holdout_pairs


def reused_train_manifest(locked: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    strict = locked["scopes"]["strict"]
    train = strict["parts"]["train"]
    unordered = {tuple(sorted(pair)) for pair in train}
    if len(unordered) != 185 or len(train) != 245:
        raise ValueError("locked train partition changed from its reviewed 185-group/245-direction pin")
    manifest = {
        "plan": locked["plan"],
        "program": locked["program"],
        "scopes": {"strict": {"features": strict["features"], "parts": {"train": train}}},
    }
    metadata = {
        "fit_source": TRAIN_ONLY_EXPOSURE,
        "train_directed_pairs": len(train),
        "train_unordered_groups": len(unordered),
        "train_pair_sha256": sha256(_canonical_pairs(train)),
        "excluded_dev_and_test": True,
        "old_scores_or_ranks_read": False,
        "feature_universe_is_transductive": True,
    }
    return manifest, metadata


def build_feature_tensors(
    features: dict[str, Any],
) -> tuple[list[str], dict[str, int], torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    keys = sorted(features)
    index = {key: position for position, key in enumerate(keys)}
    size = len(keys)

    def block(kind: str) -> tuple[torch.Tensor, torch.Tensor]:
        columns = sorted({column for row in features.values() for column in row[kind]})
        values = torch.zeros(size, len(columns))
        mask = torch.zeros_like(values, dtype=torch.bool)
        col_index = {key: position for position, key in enumerate(columns)}
        for row_index, key in enumerate(keys):
            for column, value in features[key][kind].items():
                values[row_index, col_index[column]] = np.log1p(value)
                mask[row_index, col_index[column]] = True
        return values, mask

    chem, chem_mask = block("C")
    nutrition, nutrition_mask = block("N")
    semantic = torch.zeros(size, 64)
    for row_index, key in enumerate(keys):
        for column, value in features[key]["S"].items():
            semantic[row_index, int(column) % 64] += np.log1p(value)
    semantic = nn.functional.normalize(semantic, dim=1)
    return keys, index, chem, chem_mask, nutrition, nutrition_mask, semantic


def rank_cases(
    runner_namespace: dict[str, Any],
    manifest: dict[str, Any],
    slate: dict[str, Any],
    export_dir: Path,
) -> list[dict[str, Any]]:
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    features = manifest["scopes"]["strict"]["features"]
    keys, index, chem, chem_mask, nutrition, nutrition_mask, semantic = build_feature_tensors(
        features
    )
    size = len(keys)
    parts = manifest["scopes"]["strict"]["parts"]
    train = list(zip(*[(index[a], index[b]) for a, b in parts["train"]]))
    swaps = torch.zeros(size, size)
    swaps[train[0], train[1]] = 1
    swaps[train[1], train[0]] = 1
    train_nodes = swaps.bool().any(1)
    args = (semantic, chem, nutrition, chem_mask, nutrition_mask, swaps, train_nodes)

    # Verify every persisted state dictionary before loading it.
    export_manifest = json.loads((export_dir / "export-manifest.json").read_bytes())
    records = export_manifest["artifacts"]
    validate_export_records(records)
    for record in records:
        artifact = export_dir / record["file"]
        if sha256(artifact.read_bytes()) != record["sha256"]:
            raise ValueError("checkpoint bytes do not match the export manifest")

    results = []
    for arm in ARMS:
        for seed in SEEDS:
            record = next(item for item in records if item["arm"] == arm and item["seed"] == seed)
            checkpoint = torch.load(export_dir / record["file"], map_location="cpu", weights_only=True)
            model = runner_namespace["HGAT"](chem.shape[1], nutrition.shape[1], arm)
            model.load_state_dict(checkpoint["state_dict"], strict=True)
            model.eval()
            with torch.no_grad():
                scores = model(*args).cpu().numpy()
            for case in slate["cases"]:
                query = index[case["query_id"]]
                candidate_ids = case["candidate_ids"]
                candidate_scores = np.asarray([scores[query, index[item]] for item in candidate_ids])
                order = np.argsort(-candidate_scores, kind="stable")
                ranked_ids = [candidate_ids[position] for position in order]
                results.append(
                    {
                        "case_id": case["case_id"],
                        "arm": arm,
                        "seed": seed,
                        "ranked_candidate_ids": ranked_ids,
                        "top_label": case["candidate_labels"][ranked_ids[0]],
                    }
                )
    return results


def compare_arms(results: list[dict[str, Any]]) -> dict[str, Any]:
    by_key = {(row["case_id"], row["seed"], row["arm"]): row for row in results}
    summary: dict[str, Any] = {arm: {} for arm in ARMS}
    for arm in ARMS:
        for case_id in REPLACEMENT_CASE_IDS:
            counts: dict[str, int] = {}
            for seed in SEEDS:
                label = by_key[(case_id, seed, arm)]["top_label"]
                counts[label] = counts.get(label, 0) + 1
            summary[arm][case_id] = counts

    paired = {"wins": 0, "losses": 0, "ties": 0, "unpaired_unknown": 0}
    order = {
        "source_supported": 2,
        "explicitly_contraindicated_for_this_step": 0,
    }
    for case_id in REPLACEMENT_CASE_IDS:
        for seed in SEEDS:
            gating = by_key[(case_id, seed, "gating")]["top_label"]
            concat = by_key[(case_id, seed, "concat")]["top_label"]
            if gating not in order or concat not in order:
                paired["unpaired_unknown"] += 1
            elif order[gating] > order[concat]:
                paired["wins"] += 1
            elif order[gating] < order[concat]:
                paired["losses"] += 1
            else:
                paired["ties"] += 1
    return {"top_choice_counts_by_arm_case_seed": summary, "gating_vs_concat": paired}


def execute(inputs: Path, output: Path) -> dict[str, Any]:
    inputs = inputs.resolve(strict=True)
    output = output.resolve(strict=True)
    repo = Path(__file__).resolve().parents[3]
    if output == repo or repo in output.parents or any((p / ".git").exists() for p in (output, *output.parents)):
        raise ValueError("model output must be outside the repository and Git worktrees")
    if any(output.iterdir()):
        raise ValueError("model output directory must be empty")

    runner = inputs / "l01-actual-hgat-20261210.py"
    locked_path = inputs / "l01-actual-hgat-locked.json"
    source_frame_path = inputs / "l01-native-sr-chem-frame.json"
    prior_path = inputs / "l01-sr-exploratory-manifest.json"
    for path, pin in (
        (runner, RUNNER_SHA256),
        (locked_path, LOCKED_SHA256),
        (source_frame_path, FEATURE_SHA256),
        (prior_path, EARLIER_SCORED_SHA256),
    ):
        if sha256(path.read_bytes()) != pin:
            raise ValueError(f"pinned input hash mismatch: {path.name}")

    if sys.version_info[:3] != (3, 10, 11) or torch.__version__ != "2.9.0+cpu" or np.__version__ != "2.2.6":
        raise RuntimeError("train-only refit requires the original pinned Python/Torch/NumPy environment")

    source = runner.read_text(encoding="utf-8")
    locked = json.loads(locked_path.read_bytes())
    source_frame = json.loads(source_frame_path.read_bytes())
    prior = json.loads(prior_path.read_bytes())
    repository = Path(__file__).resolve().parents[3]
    original_holdout, _ = load_holdout_denylist(
        (repository / "evidence" / "lead-l01-cook-centered-holdout-pairs-20261211.json").read_bytes()
    )
    slate_raw = (repository / "evidence" / "lead-l01-cook-centered-replacement-slate-20261211.json").read_bytes()
    slate, holdout_pairs = validate_replacement_slate(
        slate_raw, locked, source_frame, prior, original_holdout
    )
    train_manifest, metadata = reused_train_manifest(locked)
    metadata.update(
        {
            "replacement_slate_sha256": REPLACEMENT_SLATE_SHA256,
            "original_holdout_denylist_sha256": HOLDOUT_DENYLIST_SHA256,
            "original_holdout_pairs_represented_in_train_frame": sum(
                left in train_manifest["scopes"]["strict"]["features"]
                and right in train_manifest["scopes"]["strict"]["features"]
                for left, right in _original_holdout_pairs(original_holdout)
            ),
            "original_holdout_pairs_not_representable_in_train_frame": sum(
                left not in train_manifest["scopes"]["strict"]["features"]
                or right not in train_manifest["scopes"]["strict"]["features"]
                for left, right in _original_holdout_pairs(original_holdout)
            ),
            "combined_pair_denylist": sorted("/".join(pair) for pair in holdout_pairs),
            "evaluation_performed": "replacement slate only",
            "old_scores_or_ranks_read": False,
        }
    )

    patched = instrument_runner_source(source, RUNNER_SHA256)
    namespace: dict[str, Any] = {"__file__": str(runner)}
    exec(compile(patched, str(runner), "exec"), namespace)
    namespace.update(
        TRAIN_ONLY_MANIFEST=train_manifest,
        EXPORT_DIR=output,
        EXPORT_METADATA=metadata,
        EXPORT_RECORDS=[],
        HOLDOUT_PAIR_KEYS=holdout_pairs,
        mask_train_candidates=mask_train_candidates,
        validate_records=validate_export_records,
    )
    namespace["execute"](LOCKED_SHA256)

    ranks = rank_cases(namespace, train_manifest, slate, output)
    (output / "replacement-slate-ranks.json").write_text(
        json.dumps({"metadata": metadata, "ranks": ranks}, sort_keys=True, indent=2),
        encoding="utf-8",
    )
    report = compare_arms(ranks)
    (output / "aggregate-only.json").write_text(
        json.dumps(report, sort_keys=True, indent=2), encoding="utf-8"
    )
    return report


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path, help="directory with the hash-pinned L-01 inputs")
    parser.add_argument("--output", required=True, type=Path, help="existing empty owner-restricted directory outside Git")
    args = parser.parse_args()
    result = execute(args.inputs, args.output)
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
