"""Explicit new-fit exporter for the locked L-01 HGAT arms.

This tool requires a separately pinned fresh-label file disjoint from every
pair in the previously scored cohort. It never consumes the old locked train,
dev, or test pair labels, never runs evaluation or writes ranks, and exports
strict-scope gating/concat state dictionaries only. It uses the pinned feature
universe (transductive node features) but no old pair labels. The caller must
provide an empty, owner-restricted output directory outside Git; ACLs must be
verified by the operator. This is separate from replay_locked_hgat_ranks.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np
import torch


RUNNER_SHA256 = "9a23118d261aa37846391e256f3f5f2e96601603590489d3b6dfbeb7c4a2eff2"
LOCKED_SHA256 = "feee01158589e7c275e5e2f34f4f26ec1b1f8c4b7ad08cb4dbad7c1ce420647a"
FEATURE_SHA256 = "82f2a97f1b4b230a26a5d0ed1c7222ca2a1e64b7e309ae09e67ea140bc539da0"
EARLIER_SCORED_SHA256 = "2fe603f043f5e3dc5fc98bb67cdceede7d9ec24e3e1bbe6e222bf5557546c363"
SEEDS = (31, 67, 101)
ARMS = ("gating", "concat")

LOAD_MANIFEST = '    manifest=json.loads(bound(OUT,pin))'
CHECK_TEST_HASH = '        assert scope["test_sha256"]==sha(json.dumps(parts["test"]).encode())'
ASSERT_EVAL_DISJOINT = (
    '        assert all(sw[idx[a],idx[b]]==0 for a,b in parts["test"]+parts["dev"])'
)
BUILD_TEST = '        test=[(idx[a],idx[b],tuple(sorted((a,b)))) for a,b in parts["test"]]'
BUILD_GROUPS = '        groups=sorted({g for _,_,g in test})'
MODE_LOOP = '        for mode in ("gating","concat","semantic"):'
SCORE_BLOCK = '''                with torch.no_grad():
                    scores=model(*args).masked_fill(~valid,-torch.inf).numpy()'''
POST_SCORE_START = '                vals=c.defaultdict(list)'
AVERAGE_MODE = '            arrays[mode]=np.mean(seeds,axis=0)'
EVALUATE = '        rng=np.random.default_rng(4009)'
CLI_MARKER = 'if sys.argv[1:]==["freeze"]: freeze()'
FREEZE_START = "def freeze():\n"
ATTENTION_START = "class Attention(nn.Module):\n"


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical_pairs(pairs: list[list[str]]) -> bytes:
    return json.dumps(pairs, separators=(",", ":"), ensure_ascii=False).encode()


def load_fresh_labels(raw: bytes, expected_sha256: str) -> dict[str, Any]:
    if len(expected_sha256) != 64 or any(c not in "0123456789abcdef" for c in expected_sha256):
        raise ValueError("fresh label source must be bound to a lowercase SHA-256")
    if sha256(raw) != expected_sha256:
        raise ValueError(
            "fresh independent train-label file SHA-256 does not match the operator pin"
        )
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("fresh independent train-label file must be valid JSON") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("train_pairs"), list):
        raise ValueError("fresh independent train-label file must contain train_pairs")
    return payload


def build_train_only_manifest(
    locked: dict[str, Any],
    fresh_labels: dict[str, Any],
    fresh_labels_sha256: str,
    previously_scored: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build a new fit manifest from separately pinned, unseen training labels."""
    if locked.get("program") != RUNNER_SHA256:
        raise ValueError("locked manifest is not bound to the pinned HGAT program")
    strict = locked["scopes"]["strict"]
    raw_pairs = fresh_labels.get("train_pairs")
    if not isinstance(raw_pairs, list) or not raw_pairs:
        raise ValueError(
            "fresh independent training pairs are required; old labels are not reusable"
        )
    train = [list(pair) for pair in raw_pairs]
    feature_ids = set(strict["features"])
    if any(
        not isinstance(pair, list)
        or len(pair) != 2
        or pair[0] == pair[1]
        or pair[0] not in feature_ids
        or pair[1] not in feature_ids
        for pair in train
    ):
        raise ValueError(
            "fresh training pairs must be distinct directed pairs in the pinned feature frame"
        )

    key = lambda pair: tuple(sorted(pair))
    train_keys = [key(pair) for pair in train]
    if len({tuple(pair) for pair in train}) != len(train):
        raise ValueError("duplicate directed fresh training pair")
    old_scored_keys = set()
    for pair_key in previously_scored["folds"]:
        endpoints = pair_key.split("/")
        if len(endpoints) != 2 or endpoints[0] == endpoints[1]:
            raise ValueError("previously scored manifest has an invalid pair key")
        old_scored_keys.add(tuple(sorted(endpoints)))
    locked_parts = strict["parts"]
    locked_cohort_keys = {
        key(pair)
        for split in ("train", "dev", "test")
        for pair in locked_parts[split]
    }
    excluded_old_keys = old_scored_keys | locked_cohort_keys
    if set(train_keys) & excluded_old_keys:
        raise ValueError("fresh training labels overlap a previously scored or locked-run pair")

    train_manifest = {
        "plan": locked["plan"],
        "program": locked["program"],
        "scopes": {
            "strict": {
                "features": strict["features"],
                # Only the separately pinned fresh-label file supplies fit pairs.
                "parts": {"train": train},
            }
        },
    }
    metadata = {
        "scope": "strict",
        "arms": list(ARMS),
        "seeds": list(SEEDS),
        "train_directed_pair_count": len(train),
        "train_pair_sha256": sha256(_canonical_pairs(train)),
        "excluded_old_or_locked_unordered_pair_count": len(excluded_old_keys),
        "excluded_old_or_locked_pair_sha256": sha256(
            json.dumps(sorted(excluded_old_keys), separators=(",", ":")).encode()
        ),
        "feature_node_count": len(strict["features"]),
        "locked_manifest_sha256": LOCKED_SHA256,
        "runner_sha256": RUNNER_SHA256,
        "fresh_label_source_sha256": fresh_labels_sha256,
        "evaluation_performed": False,
        "feature_universe_is_transductive": True,
    }
    return train_manifest, metadata


def validate_export_records(records: list[dict[str, Any]]) -> None:
    expected = {(arm, seed) for arm in ARMS for seed in SEEDS}
    observed = {(item["arm"], item["seed"]) for item in records}
    if len(records) != len(observed) or observed != expected:
        raise ValueError("export must contain exactly both arms for every frozen seed")


def instrument_runner_source(source: str, expected_sha256: str | None = None) -> str:
    """Patch the exact runner into export-only mode; fail closed on source drift."""
    if expected_sha256 is not None and sha256(source.encode()) != expected_sha256:
        raise ValueError("runner source hash does not match the pinned executable")
    if source.count(CLI_MARKER) != 1:
        raise ValueError("unexpected runner CLI boundary")
    patched = source[: source.index(CLI_MARKER)]
    if patched.count(FREEZE_START) != 1 or patched.count(ATTENTION_START) != 1:
        raise ValueError("unexpected runner freeze/model boundary")
    freeze_start = patched.index(FREEZE_START)
    model_start = patched.index(ATTENTION_START)
    if model_start <= freeze_start:
        raise ValueError("unexpected runner definition order")
    # Drop the source-rebuilding function, which contains network access and is
    # irrelevant to fitting from the already hash-verified locked input.
    patched = patched[:freeze_start] + patched[model_start:]

    def replace_once(old: str, new: str) -> None:
        nonlocal patched
        if patched.count(old) != 1:
            raise ValueError(f"expected one source marker, found {patched.count(old)}: {old!r}")
        patched = patched.replace(old, new, 1)

    replace_once(LOAD_MANIFEST, "    manifest=TRAIN_ONLY_MANIFEST")
    replace_once(CHECK_TEST_HASH, '        assert set(parts)=={"train"}')
    replace_once(ASSERT_EVAL_DISJOINT, '        assert set(parts)=={"train"}')
    replace_once(BUILD_TEST + "\n" + BUILD_GROUPS, "        test=[]; groups=[]")
    replace_once(MODE_LOOP, '        for mode in ("gating","concat"):')

    save_state = '''                artifact_path=EXPORT_DIR/f"{name}-{mode}-seed{seed}.pt"
                payload={"metadata":dict(EXPORT_METADATA,arm=mode,seed=seed),
                    "state_dict":{k:v.detach().cpu() for k,v in model.state_dict().items()}}
                torch.save(payload,artifact_path)
                EXPORT_RECORDS.append({"arm":mode,"seed":seed,"file":artifact_path.name,
                    "sha256":sha(artifact_path.read_bytes())})
                continue'''
    replace_once(SCORE_BLOCK, save_state)
    if patched.count(POST_SCORE_START) != 1 or patched.count(AVERAGE_MODE) != 1:
        raise ValueError("unexpected per-query ranking block")
    rank_start = patched.index(POST_SCORE_START)
    rank_end = patched.index(AVERAGE_MODE)
    if rank_end <= rank_start:
        raise ValueError("unexpected ranking block order")
    # The injected continue ends each seed iteration after saving weights.
    # Delete the unreachable rank/metric code too, so it cannot be mistaken
    # for part of this export path.
    patched = patched[:rank_start] + patched[rank_end:]
    replace_once(AVERAGE_MODE, "            arrays[mode]=None")
    write_index_and_stop = '''        validate_records(EXPORT_RECORDS)
        index_path=EXPORT_DIR/"export-manifest.json"
        index_path.write_text(json.dumps(dict(metadata=EXPORT_METADATA,
            artifacts=EXPORT_RECORDS),sort_keys=True,indent=2),encoding="utf-8")
        return'''
    if patched.count(EVALUATE) != 1:
        raise ValueError("unexpected evaluation boundary")
    patched = patched[: patched.index(EVALUATE)] + write_index_and_stop + "\n"
    score_markers = ("scores=model(", "rank=int(", 'parts["test"]', 'parts["dev"]')
    remaining = [marker for marker in score_markers if marker in patched]
    if remaining:
        raise ValueError(f"scoring/evaluation code remains in export-only runner: {remaining}")
    return patched


def _require_empty_private_output(output: Path, repository: Path) -> None:
    output = output.resolve(strict=True)
    repository = repository.resolve(strict=True)
    if output == repository or repository in output.parents:
        raise ValueError("output directory must be outside the repository")
    if any((parent / ".git").exists() for parent in (output, *output.parents)):
        raise ValueError("output path must not be inside a Git worktree")
    if any(output.iterdir()):
        raise ValueError("output directory must be new and empty")


def export_train_only(inputs: Path, output: Path, expected_fresh_labels_sha256: str) -> None:
    inputs = inputs.resolve(strict=True)
    output = output.resolve(strict=True)
    repo = Path(__file__).resolve().parents[3]
    _require_empty_private_output(output, repo)

    runner = inputs / "l01-actual-hgat-20261210.py"
    locked_path = inputs / "l01-actual-hgat-locked.json"
    feature_path = inputs / "l01-native-sr-chem-frame.json"
    previous_path = inputs / "l01-sr-exploratory-manifest.json"
    expected = {
        runner: RUNNER_SHA256,
        locked_path: LOCKED_SHA256,
        feature_path: FEATURE_SHA256,
        previous_path: EARLIER_SCORED_SHA256,
    }
    for path, digest in expected.items():
        if sha256(path.read_bytes()) != digest:
            raise ValueError(f"pinned input hash mismatch: {path.name}")

    source = runner.read_text(encoding="utf-8")
    patched = instrument_runner_source(source)
    locked = json.loads(locked_path.read_bytes())
    fresh_labels_path = inputs / "fresh-independent-train-labels.json"
    if not fresh_labels_path.is_file():
        raise ValueError(
            "fresh independent train-label file is missing; old labels are not reusable"
        )
    fresh_bytes = fresh_labels_path.read_bytes()
    fresh_pin = sha256(fresh_bytes)
    fresh_labels = load_fresh_labels(fresh_bytes, expected_fresh_labels_sha256)
    previous = json.loads(previous_path.read_bytes())
    train_manifest, metadata = build_train_only_manifest(
        locked, fresh_labels, fresh_pin, previous
    )

    if (
        sys.version_info[:3] != (3, 10, 11)
        or torch.__version__ != "2.9.0+cpu"
        or np.__version__ != "2.2.6"
    ):
        raise RuntimeError("export requires the original pinned Python/Torch/NumPy environment")
    namespace: dict[str, Any] = {"__file__": str(runner)}
    exec(compile(patched, str(runner), "exec"), namespace)
    namespace.update(
        TRAIN_ONLY_MANIFEST=train_manifest,
        EXPORT_DIR=output,
        EXPORT_METADATA=metadata,
        EXPORT_RECORDS=[],
        validate_records=validate_export_records,
    )
    namespace["execute"](LOCKED_SHA256)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--inputs",
        required=True,
        type=Path,
        help="pinned L-01 inputs plus fresh-independent-train-labels.json",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="existing empty owner-restricted directory outside Git",
    )
    parser.add_argument(
        "--fresh-labels-sha256",
        required=True,
        help="independently reviewed exact SHA-256 for the fresh label file",
    )
    args = parser.parse_args()
    export_train_only(args.inputs, args.output, args.fresh_labels_sha256)


if __name__ == "__main__":
    main()
