"""Inventory the graph/arm artifacts the Lead model comparison depends on.

The Lead board's first instruction is: inventory existing experiment outputs
before rerunning. This script performs that inventory and nothing else. It
reads no target labels, launches no training, spends nothing, and promotes no
claim.

It follows the serving path instead of assuming it. The serving loader imports
`hgat_model` from the knowledge-graph checkout, not from `src/research/`, so
that is the class this script compares against the saved checkpoint.

Checks, in order:

1. Artifact existence and SHA-256 against the values the receipts recorded.
2. Which module the serving import actually resolves to.
3. The load chain, step by step: graph, import, instantiate, `weights_only`
   load, `load_state_dict`, forward.
4. Feature-layout agreement between the graph builder, the graph artifact and
   the gated model's declared signal slices.
5. Whether the loaded arm can distinguish ingredients at all (embedding
   degeneracy), measured on the deployed graph.
6. Whether a single multi-source graph artifact exists.

Exit codes:
    0  every checked property passes
    2  at least one blocker; the report names the exact mismatch

Usage:
    python -m tools.research.l50.inventory_arms --ai-service-root ../chefkix-ai-service
    python -m tools.research.l50.inventory_arms --json-out evidence/lead-l50-arm-inventory.json
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional

def _find_repo_root(start: str) -> str:
    """Walk up until the repository marker appears.

    A linked worktree stores `.git` as a file, so existence is the test, not
    directory-ness.
    """
    current = os.path.abspath(start)
    while True:
        if os.path.exists(os.path.join(current, ".git")) or os.path.isfile(
            os.path.join(current, "BACKLOG_LEAD.md")
        ):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            return os.path.abspath(start)
        current = parent


REPO_ROOT = _find_repo_root(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_ROOT = os.path.dirname(REPO_ROOT)

EXPECTED_ARTIFACTS = [
    {
        "path": "models/hgat_weights.pt",
        "sha256": "05f2690a730cadd86d6339806eb63b67a03f45cb92e167750eb71927976fbd1f",
        "source": "evidence/lead-ma-kaggle-hgat-current-inventory-20261021.json",
        "kind": "checkpoint",
    },
    {
        "path": "models/substitution_subgraph.pt",
        "sha256": "70005b57e835b9d18a4445d05c83bfdfeb44c8e4fcc73b03cc74944688f0125f",
        "source": "evidence/lead-ma-kaggle-hgat-current-inventory-20261021.json",
        "kind": "graph",
    },
]

MODEL_MODULE = "src/research/hgat_model.py"
BUILDER_MODULE = "build_heterodata.py"
SUBSTITUTION_EDGE = "ingredient|substitutes|ingredient"

CONTRACTED_GRAPH_CANDIDATES = [
    "models/contracted_graph.pt",
    "models/multisource_graph.pt",
    "models/miskg_graph.pt",
]

DEGENERACY_SAMPLE_UNIQUE_THRESHOLD = 0.5
MODAL_EMBEDDING_SHARE_THRESHOLD = 0.5


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_artifacts(ai_root: str) -> List[Dict[str, Any]]:
    results = []
    for item in EXPECTED_ARTIFACTS:
        absolute = os.path.join(ai_root, item["path"])
        actual = sha256_file(absolute)
        results.append(
            {
                "path": item["path"],
                "kind": item["kind"],
                "expected_sha256": item["sha256"],
                "actual_sha256": actual,
                "exists": actual is not None,
                "hash_matches": actual == item["sha256"],
                "bytes": os.path.getsize(absolute) if actual else None,
                "recorded_by": item["source"],
            }
        )
    return results


def resolve_serving_module(ai_root: str, kg_root: Optional[str]) -> Dict[str, Any]:
    """Reproduce the import the serving loader performs.

    `src/ml_loader.py` inserts `<workspace>/personal/projects/chefkix/
    knowledge_graph` on sys.path and then imports `hgat_model`. The class that
    resolves there is the class the checkpoint must match.
    """
    candidates = []
    if kg_root:
        candidates.append(kg_root)
    candidates.append(os.path.join(WORKSPACE_ROOT, "personal", "projects", "chefkix", "knowledge_graph"))
    candidates.append(os.path.join(ai_root, "..", "personal", "projects", "chefkix", "knowledge_graph"))

    for candidate in candidates:
        module_path = os.path.join(candidate, "hgat_model.py")
        if os.path.isfile(module_path):
            return {
                "resolved": True,
                "kg_root": os.path.abspath(candidate),
                "module_path": os.path.abspath(module_path),
                "searched": [os.path.abspath(c) for c in candidates],
            }
    return {"resolved": False, "searched": [os.path.abspath(c) for c in candidates]}


def inspect_signal_layout(ai_root: str, kg_root: Optional[str], graph_width: Optional[int]) -> Dict[str, Any]:
    """Compare the builder's documented layout with the gated model's slices."""
    layout: Dict[str, Any] = {"graph_width": graph_width}

    builder_path = os.path.join(kg_root, BUILDER_MODULE) if kg_root else None
    if builder_path and os.path.isfile(builder_path):
        text = open(builder_path, "r", encoding="utf-8", errors="replace").read()
        match = re.search(r"dim_ingredient\s*=\s*(\d+)", text)
        layout["builder_declared_width"] = int(match.group(1)) if match else None
        comment = re.search(r"#\s*The 3-Vector Node combines([^\n]+)", text)
        layout["builder_documented_composition"] = comment.group(1).strip() if comment else None
    else:
        layout["builder_declared_width"] = None

    model_path = os.path.join(ai_root, MODEL_MODULE)
    if os.path.isfile(model_path):
        text = open(model_path, "r", encoding="utf-8", errors="replace").read()
        match = re.search(r"TOTAL_NODE_DIM\s*=\s*(\d+)", text)
        layout["gated_model_declared_width"] = int(match.group(1)) if match else None
        slices = re.findall(r'"(\w+)":\s*\((\d+),\s*(\d+)\)', text)
        layout["gated_model_slices"] = {
            name: [int(start), int(end)] for name, start, end in slices
        }
    else:
        layout["gated_model_declared_width"] = None

    widths = {
        layout.get("graph_width"),
        layout.get("builder_declared_width"),
        layout.get("gated_model_declared_width"),
    }
    layout["widths_agree"] = len({w for w in widths if w is not None}) <= 1
    return layout


def _load_graph(ai_root: str) -> Any:
    import torch
    from torch_geometric.data import HeteroData
    from torch_geometric.data.storage import (
        BaseStorage,
        EdgeStorage,
        GlobalStorage,
        NodeStorage,
    )

    path = os.path.join(ai_root, "models", "substitution_subgraph.pt")
    with torch.serialization.safe_globals(
        [HeteroData, BaseStorage, EdgeStorage, GlobalStorage, NodeStorage]
    ):
        return torch.load(path, map_location="cpu", weights_only=True)


def run_load_chain(ai_root: str, kg_root: Optional[str]) -> Dict[str, Any]:
    """Walk the serving load chain and record where, if anywhere, it breaks."""
    chain: Dict[str, Any] = {"steps": []}

    def record(step: str, ok: bool, **extra: Any) -> None:
        chain["steps"].append({"step": step, "ok": ok, **extra})

    try:
        import torch
    except ImportError as exc:
        record("import_torch", False, error=str(exc))
        chain["loads"] = False
        return chain
    record("import_torch", True, version=torch.__version__)

    try:
        graph = _load_graph(ai_root)
        record(
            "load_graph",
            True,
            node_types=list(graph.node_types),
            edge_types=["|".join(map(str, e)) for e in graph.edge_types],
            feature_width=int(graph["ingredient"].x.shape[1]),
            num_nodes=int(graph["ingredient"].num_nodes),
            num_edges=int(graph[("ingredient", "substitutes", "ingredient")].num_edges),
        )
    except Exception as exc:  # noqa: BLE001
        record("load_graph", False, error=type(exc).__name__)
        chain["loads"] = False
        return chain

    if kg_root and kg_root not in sys.path:
        sys.path.insert(0, kg_root)
    try:
        import hgat_model as serving_module

        record("import_serving_module", True, file=serving_module.__file__)
    except Exception as exc:  # noqa: BLE001
        record("import_serving_module", False, error=type(exc).__name__)
        chain["loads"] = False
        return chain

    try:
        model = serving_module.SubstitutionHGAT(
            hidden_channels=64, out_channels=1, metadata=graph.metadata()
        )
        record("instantiate", True, key_prefixes=sorted({k.split(".")[0] for k in model.state_dict()}))
    except Exception as exc:  # noqa: BLE001
        record("instantiate", False, error=type(exc).__name__)
        chain["loads"] = False
        return chain

    weights_path = os.path.join(ai_root, "models", "hgat_weights.pt")
    state = None
    try:
        state = torch.load(weights_path, map_location="cpu", weights_only=True)
        record("torch_load_weights_only", True, n_tensors=len(state))
        chain["serving_call_compatible"] = True
    except Exception as exc:  # noqa: BLE001
        record("torch_load_weights_only", False, error=type(exc).__name__)
        chain["serving_call_compatible"] = False
        try:
            from torch.nn.parameter import UninitializedBuffer, UninitializedParameter

            with torch.serialization.safe_globals([UninitializedParameter, UninitializedBuffer]):
                state = torch.load(weights_path, map_location="cpu", weights_only=True)
            record("torch_load_allowlisted", True, n_tensors=len(state))
        except Exception as exc2:  # noqa: BLE001
            record("torch_load_allowlisted", False, error=type(exc2).__name__)
            state = None

    if state is None:
        try:
            state = torch.load(weights_path, map_location="cpu", weights_only=False)
            record("torch_load_unsigned", True, n_tensors=len(state))
        except Exception as exc:  # noqa: BLE001
            record("torch_load_unsigned", False, error=type(exc).__name__)
            chain["loads"] = False
            return chain

    try:
        result = model.load_state_dict(state)
        record(
            "load_state_dict",
            True,
            missing=list(result.missing_keys),
            unexpected=list(result.unexpected_keys),
        )
    except Exception as exc:  # noqa: BLE001
        record("load_state_dict", False, error=str(exc)[:400])
        chain["loads"] = False
        return chain

    model.eval()
    try:
        with torch.no_grad():
            embeddings = model(graph.x_dict, graph.edge_index_dict)["ingredient"]
        record("forward", True, embedding_shape=list(embeddings.shape))
    except Exception as exc:  # noqa: BLE001
        record("forward", False, error=type(exc).__name__)
        chain["loads"] = False
        return chain

    chain["loads"] = True
    chain["model"] = model
    chain["graph"] = graph
    chain["embeddings"] = embeddings
    return chain


def measure_degeneracy(chain: Dict[str, Any]) -> Dict[str, Any]:
    """Can the loaded arm tell ingredients apart?

    A link-prediction arm that maps most nodes to one vector cannot rank
    candidates, whatever its loss curve said. The edge-level counts show how
    much of the recorded substitution set the arm can actually order.
    """
    if not chain.get("loads"):
        return {"measured": False}

    import numpy as np
    import torch

    embeddings = chain["embeddings"]
    graph = chain["graph"]
    model = chain["model"]

    rows = embeddings.numpy()
    _unique, inverse, counts = np.unique(rows, axis=0, return_inverse=True, return_counts=True)
    modal_group = int(np.argmax(counts))
    is_modal = inverse == modal_group
    modal_share = float(counts.max() / len(rows))

    edge_index = graph[("ingredient", "substitutes", "ingredient")].edge_index
    sources = edge_index[0].numpy()
    targets = edge_index[1].numpy()
    both_modal = int((is_modal[sources] & is_modal[targets]).sum())
    either_modal = int((is_modal[sources] | is_modal[targets]).sum())

    with torch.no_grad():
        logits = model.predict_substitution(
            embeddings[edge_index[0]], embeddings[edge_index[1]]
        ).squeeze(-1)
    rounded = [round(float(value), 6) for value in logits.tolist()]
    counter = collections.Counter(rounded)

    return {
        "measured": True,
        "n_nodes": int(embeddings.size(0)),
        "n_embedding_groups": int(len(counts)),
        "n_unique_embeddings": int(len(counts)),
        "unique_embedding_fraction": float(len(counts) / embeddings.size(0)),
        "modal_group_size": int(counts.max()),
        "modal_embedding_share": modal_share,
        "nodes_in_any_substitution_edge": int(np.unique(np.concatenate([sources, targets])).size),
        "n_edges": len(rounded),
        "edges_both_endpoints_modal": both_modal,
        "edges_both_endpoints_modal_share": both_modal / len(rounded),
        "edges_either_endpoint_modal": either_modal,
        "edges_either_endpoint_modal_share": either_modal / len(rounded),
        "n_unique_edge_scores": len(counter),
        "modal_edge_score": counter.most_common(1)[0][0],
        "modal_edge_score_share": counter.most_common(1)[0][1] / len(rounded),
        "degenerate": (
            modal_share >= MODAL_EMBEDDING_SHARE_THRESHOLD
            or (len(counts) / embeddings.size(0)) <= DEGENERACY_SAMPLE_UNIQUE_THRESHOLD
        ),
    }


def feature_uniformity(x: Any, seed: int = 0) -> Dict[str, Any]:
    """Distribution-only test: measured data has structure, noise does not.

    Takes a node-feature matrix and reports the statistics that separate a
    Uniform[0,1) pseudo-random sample from real feature blocks. Kept separate
    from the model so it can be tested without loading a checkpoint.
    """
    import numpy as np

    x = np.asarray(x)
    n_rows = x.shape[0]
    column_mean = x.mean(axis=0)
    column_std = x.std(axis=0)
    column_nonzero = (x != 0).mean(axis=0)

    sample = x.ravel()
    if sample.size > 5_000_000:
        step = max(1, sample.size // 5_000_000)
        sample = sample[::step]
    counts, _edges = np.histogram(sample, bins=20, range=(0.0, 1.0))
    expected = counts.sum() / 20.0
    max_bin_deviation = float(np.abs(counts - expected).max() / expected)

    # Tolerances scale with the row count. Comparing a 500-row sample against a
    # fixed 0.02 band would reject genuine Uniform[0,1) data by sampling noise.
    uniform_std = 1.0 / np.sqrt(12.0)
    se_mean = uniform_std / np.sqrt(max(n_rows, 1))
    se_std = uniform_std / np.sqrt(max(2 * n_rows, 1))
    mean_z = float(np.abs(column_mean - 0.5).max() / se_mean) if n_rows else 0.0
    std_z = float(np.abs(column_std - uniform_std).max() / se_std) if n_rows else 0.0

    uniform_like = bool(
        mean_z < 5.0
        and std_z < 5.0
        and bool(np.all(column_nonzero > 0.999))
        and max_bin_deviation < 0.05
    )

    return {
        "n_nodes": int(x.shape[0]),
        "n_features": int(x.shape[1]),
        "column_mean_range": [float(column_mean.min()), float(column_mean.max())],
        "column_std_range": [float(column_std.min()), float(column_std.max())],
        "columns_with_any_zero": int((column_nonzero < 1.0).sum()),
        "histogram_max_relative_deviation": max_bin_deviation,
        "mean_z_score_max": mean_z,
        "std_z_score_max": std_z,
        "uniform_like": uniform_like,
    }


def measure_feature_provenance(chain: Dict[str, Any], seed: int = 20261021) -> Dict[str, Any]:
    """Are the ingredient features measured data or a pseudo-random sample?

    Measured data has structure: sparse chemical fingerprints, bounded nutrition
    values, correlated columns. A uniform pseudo-random sample has none. Two
    checks separate them without knowing the true layout:

    1. Distribution: every column of Uniform[0,1) has mean 0.5, standard
       deviation 1/sqrt(12) = 0.2887, no exact zeros, and a flat histogram.
    2. Feature path: perturbing a node's features must change its embedding.
       If it does not, the arm is not using the features at all.

    Neither check can prove the features are correct. Both can prove they are
    not measured.
    """
    if not chain.get("loads"):
        return {"measured": False}

    import numpy as np
    import torch

    graph = chain["graph"]
    model = chain["model"]
    x = graph["ingredient"].x.numpy()

    result = feature_uniformity(x)

    # Feature path: does the arm's output depend on the input features?
    edge_index = graph[("ingredient", "substitutes", "ingredient")].edge_index
    has_edge = np.zeros(x.shape[0], dtype=bool)
    has_edge[edge_index.numpy().ravel()] = True
    isolated = np.where(~has_edge)[0]
    connected = np.where(has_edge)[0]

    generator = torch.Generator().manual_seed(seed)
    probe = isolated[:5] if isolated.size >= 5 else connected[:5]
    perturbed = graph.clone()
    if probe.size:
        noise = torch.randn(
            int(probe.size), x.shape[1], generator=generator, dtype=torch.float32
        )
        perturbed["ingredient"].x[torch.as_tensor(probe)] = noise

    with torch.no_grad():
        before = model(graph.x_dict, graph.edge_index_dict)["ingredient"].numpy()
        after = model(perturbed.x_dict, perturbed.edge_index_dict)["ingredient"].numpy()

    probe_before = before[probe]
    probe_after = after[probe]
    feature_effect = (
        float(np.abs(probe_after - probe_before).max()) if probe.size else None
    )

    isolated_embeddings = before[isolated]
    isolated_unique = (
        int(len(np.unique(isolated_embeddings, axis=0))) if isolated.size else 0
    )

    result.update(
        {
            "measured": True,
            "nodes_without_any_edge": int(isolated.size),
            "nodes_without_any_edge_share": float(isolated.size / x.shape[0]),
            "isolated_nodes_unique_embeddings": isolated_unique,
            "probe_nodes": [int(index) for index in probe],
            "feature_perturbation_max_embedding_change": feature_effect,
            "embeddings_depend_on_features": bool(
                feature_effect is not None and feature_effect > 0.0
            ),
            "node_attribute_keys": sorted(graph["ingredient"].keys()),
            "has_ingredient_identifiers": bool(
                {"name", "names", "ingredient_id", "ids", "vocab"}
                & set(graph["ingredient"].keys())
            ),
        }
    )
    return result


def check_contracted_graph(ai_root: str) -> Dict[str, Any]:
    present = [
        path for path in CONTRACTED_GRAPH_CANDIDATES if os.path.isfile(os.path.join(ai_root, path))
    ]
    return {"searched": CONTRACTED_GRAPH_CANDIDATES, "found": present, "available": bool(present)}


def check_md_arm_package(workspace_root: str) -> Dict[str, Any]:
    """The recorded GISMo/lookup arm package, if it still exists.

    Its absence does not block the HGAT comparison; the L13 scope decision
    already records it as unavailable and names recovery as the dependency.
    """
    relative = os.path.join("ai", "out", "senath-m-d-arm-outputs-v1")
    candidates = [os.path.join(workspace_root, relative), os.path.join(REPO_ROOT, relative)]
    found = [path for path in candidates if os.path.isdir(path)]
    return {
        "searched": candidates,
        "found": found,
        "available": bool(found),
        "blocks_contracted_comparison": False,
        "note": "GISMo/lookup arm outputs, not the contracted HGAT comparison",
    }


def _git_head(repo: str) -> Optional[str]:
    try:
        return subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
    except Exception:  # noqa: BLE001
        return None


def build_report(ai_root: str, kg_root: Optional[str], workspace_root: Optional[str] = None) -> Dict[str, Any]:
    artifacts = check_artifacts(ai_root)
    serving = resolve_serving_module(ai_root, kg_root)
    chain = run_load_chain(ai_root, serving.get("kg_root"))
    graph_width = None
    for step in chain["steps"]:
        if step["step"] == "load_graph" and step.get("ok"):
            graph_width = step["feature_width"]
    layout = inspect_signal_layout(ai_root, serving.get("kg_root"), graph_width)
    degeneracy = measure_degeneracy(chain)
    provenance = measure_feature_provenance(chain)
    contracted = check_contracted_graph(ai_root)
    md_package = check_md_arm_package(workspace_root or WORKSPACE_ROOT)

    blockers = []
    for artifact in artifacts:
        if not artifact["exists"]:
            blockers.append(f"missing_artifact:{artifact['path']}")
        elif not artifact["hash_matches"]:
            blockers.append(f"hash_drift:{artifact['path']}")
    if not serving.get("resolved"):
        blockers.append("serving_module_unresolved")
    if chain.get("serving_call_compatible") is False:
        blockers.append("weights_only_load_failed:models/hgat_weights.pt")
    if not chain.get("loads"):
        blockers.append("load_chain_failed")
    if not layout["widths_agree"]:
        blockers.append(
            "signal_layout_mismatch:"
            f"graph={layout.get('graph_width')}:"
            f"builder={layout.get('builder_declared_width')}:"
            f"gated_model={layout.get('gated_model_declared_width')}"
        )
    if degeneracy.get("degenerate"):
        blockers.append(
            "embedding_collapse:"
            f"unique={degeneracy['n_unique_embeddings']}/{degeneracy['n_nodes']}:"
            f"modal_share={degeneracy['modal_embedding_share']:.4f}"
        )
    if provenance.get("uniform_like"):
        blockers.append(
            "feature_matrix_is_uniform_noise:"
            f"mean={provenance['column_mean_range'][0]:.4f}..{provenance['column_mean_range'][1]:.4f}:"
            f"std={provenance['column_std_range'][0]:.4f}..{provenance['column_std_range'][1]:.4f}"
        )
    if provenance.get("measured") and not provenance["embeddings_depend_on_features"]:
        blockers.append(
            "features_do_not_reach_embeddings:"
            f"perturbation_change={provenance['feature_perturbation_max_embedding_change']}"
        )
    if provenance.get("measured") and not provenance["has_ingredient_identifiers"]:
        blockers.append("graph_has_no_ingredient_identifiers")
    if not contracted["available"]:
        blockers.append("contracted_multisource_graph_absent")

    return {
        "record_type": "lead_l50_arm_inventory",
        "repo_head": _git_head(REPO_ROOT),
        "ai_service_root": os.path.abspath(ai_root),
        "ai_service_head": _git_head(ai_root),
        "artifacts": artifacts,
        "serving_import": serving,
        "load_chain": {k: v for k, v in chain.items() if k not in ("model", "graph", "embeddings")},
        "signal_layout": layout,
        "degeneracy": degeneracy,
        "feature_provenance": provenance,
        "contracted_graph": contracted,
        "md_arm_package": md_package,
        "blockers": blockers,
        "state": "ARMS_AVAILABLE" if not blockers else "ARMS_UNAVAILABLE",
    }


def resolve_ai_root(explicit: Optional[str]) -> str:
    if explicit:
        return os.path.abspath(explicit)
    env = os.environ.get("CHEFKIX_AI_SERVICE_ROOT")
    if env:
        return os.path.abspath(env)
    return os.path.join(WORKSPACE_ROOT, "chefkix-ai-service")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ai-service-root", help="path to the chefkix-ai-service checkout")
    parser.add_argument("--kg-root", help="path to the knowledge-graph checkout the loader imports")
    parser.add_argument("--workspace-root", help="path to the workspace that owns ai/out")
    parser.add_argument("--json-out", help="write the report to this path")
    args = parser.parse_args(argv)

    report = build_report(
        resolve_ai_root(args.ai_service_root), args.kg_root, args.workspace_root
    )
    payload = json.dumps(report, indent=2, sort_keys=True)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            handle.write(payload + "\n")
    print(payload)
    return 0 if report["state"] == "ARMS_AVAILABLE" else 2


if __name__ == "__main__":
    sys.exit(main())
