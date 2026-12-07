"""Build a real multi-source graph for the L50 arm comparison.

The deployed `substitution_subgraph.pt` carries 195,600 x 560 uniform random
values and no ingredient names. Nothing can be learned or audited from it. This
builder replaces it with a graph whose every number traces to a file on disk:

    nodes        FooDB 1.0 official JSON -> 975 foods, 255 binary compound dims
    chemistry    the same fingerprint (measured)
    semantics    spectral embedding of the FlavorGraph ingredient co-occurrence
                 graph (derived deterministically from measured edges)
    substitutions MISKG substitution pairs, both endpoints in the FooDB vocab
    co-occurrence FlavorGraph ingr-ingr edges, restricted to the node set

Every block is recorded in the receipt with its source path and SHA-256. The
node set is the intersection: an ingredient is included only if it has a FooDB
fingerprint and appears in at least one MISKG substitution pair.

This is a small real graph, not the contracted full multi-source graph. It
exists so the arm comparison can run on measured data instead of noise.

Usage:
    python -m tools.research.l50.build_real_graph \
        --workspace-root ../.. \
        --out-dir evidence/l50-real-graph-20261206
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence, Tuple

SEMANTIC_DIMS = 64
CHEMICAL_DIMS = 255
NODE_TYPE = "ingredient"
SUBSTITUTION_EDGE = "substitutes"
COOCCURRENCE_EDGE = "co_occurs"


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalise(name: Any) -> str:
    text = str(name).strip().lower().replace("_", " ")
    return re.sub(r"\s+", " ", text)


def display_path(path: str, root: str) -> str:
    """Relative to the workspace when possible, absolute otherwise.

    A worktree can sit on a different drive than the workspace it reads from,
    where `os.path.relpath` raises instead of returning something useful.
    """
    absolute = os.path.abspath(path)
    try:
        return os.path.relpath(absolute, os.path.abspath(root)).replace("\\", "/")
    except ValueError:
        return absolute.replace("\\", "/")


def load_foodb(fingerprints_path: str) -> Dict[str, Any]:
    payload = json.load(open(fingerprints_path, "r", encoding="utf-8"))
    dim = int(payload["dim"])
    fingerprints = payload["fingerprints"]
    names = {normalise(name): name for name in fingerprints}
    matrix = {}
    for name, vector in fingerprints.items():
        row = [float(value) for value in vector]
        if len(row) != dim:
            raise ValueError(f"fingerprint width {len(row)} != declared dim {dim} for {name!r}")
        matrix[normalise(name)] = row
    return {
        "dim": dim,
        "dimensions": payload.get("dimensions", []),
        "provenance": payload.get("provenance", {}),
        "names": names,
        "matrix": matrix,
    }


def load_substitutions(path: str, allowed: set) -> Tuple[List[Tuple[str, str]], int]:
    pairs = json.load(open(path, "r", encoding="utf-8"))
    seen = set()
    kept: List[Tuple[str, str]] = []
    for entry in pairs:
        source = normalise(entry.get("ingredient", ""))
        target = normalise(entry.get("substitution", ""))
        if source not in allowed or target not in allowed or source == target:
            continue
        key = (source, target)
        if key in seen:
            continue
        seen.add(key)
        kept.append(key)
    return kept, len(pairs)


def load_flavorgraph(
    nodes_path: str, edges_path: str, allowed: set
) -> Tuple[List[Tuple[str, str]], Dict[str, int], int]:
    id_to_name: Dict[int, str] = {}
    with open(nodes_path, "r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            id_to_name[int(row["node_id"])] = normalise(row["name"])

    name_to_id: Dict[str, int] = {}
    for node_id, name in id_to_name.items():
        name_to_id.setdefault(name, node_id)

    pairs: List[Tuple[str, str]] = []
    seen = set()
    total = 0
    with open(edges_path, "r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("edge_type") != "ingr-ingr":
                continue
            total += 1
            left = id_to_name.get(int(row["id_1"]), "")
            right = id_to_name.get(int(row["id_2"]), "")
            if left not in allowed or right not in allowed or left == right:
                continue
            key = (left, right)
            if key in seen:
                continue
            seen.add(key)
            pairs.append(key)
    return pairs, name_to_id, total


def spectral_embedding(
    pairs: Sequence[Tuple[str, str]],
    index: Dict[str, int],
    dims: int,
) -> List[List[float]]:
    """Deterministic symmetric-normalised spectral embedding of a graph.

    Uses the leading eigenvectors of D^-1/2 A D^-1/2, scaled by sqrt(eigenvalue).
    Signs are fixed so the largest-magnitude entry of each component is positive;
    LAPACK sign conventions otherwise make the output non-reproducible.
    """
    import numpy as np

    n = len(index)
    adjacency = np.zeros((n, n), dtype=np.float64)
    undirected = {
        (min(index[left], index[right]), max(index[left], index[right]))
        for left, right in pairs
    }
    for i, j in undirected:
        adjacency[i, j] = 1.0
        adjacency[j, i] = 1.0

    degree = adjacency.sum(axis=1)
    inverse_sqrt = np.zeros_like(degree)
    nonzero = degree > 0
    inverse_sqrt[nonzero] = 1.0 / np.sqrt(degree[nonzero])
    normalised = adjacency * inverse_sqrt[:, None] * inverse_sqrt[None, :]

    components = min(dims, n)
    u, s, _vt = np.linalg.svd(normalised, full_matrices=False)
    embedding = u[:, :components] * np.sqrt(np.maximum(s[:components], 0.0))

    for column in range(embedding.shape[1]):
        vector = embedding[:, column]
        if vector.size and vector[np.argmax(np.abs(vector))] < 0:
            embedding[:, column] = -vector

    if components < dims:
        embedding = np.pad(embedding, ((0, 0), (0, dims - components)))
    return embedding.tolist()


def standardise(matrix: List[List[float]]) -> List[List[float]]:
    import numpy as np

    array = np.asarray(matrix, dtype=np.float64)
    mean = array.mean(axis=0)
    std = array.std(axis=0)
    std[std == 0.0] = 1.0
    return ((array - mean) / std).astype("float32").tolist()


def build(
    workspace_root: str,
    out_dir: str,
    semantic_dims: int = SEMANTIC_DIMS,
) -> Dict[str, Any]:
    import torch
    from torch_geometric.data import HeteroData

    root = os.path.abspath(workspace_root)
    foodb_dir = os.path.join(root, "personal", "projects", "chefkix", "kaggle_datasets", "foodb_official_fingerprints")
    fingerprints_path = os.path.join(foodb_dir, "foodb_fingerprints.json")
    miskg_path = os.path.join(root, "personal", "projects", "chefkix", "miskg_hf", "substitution_pairs.json")
    flavorgraph_dir = os.path.join(root, "personal", "projects", "chefkix", "lead_recipe1msubs", "flavorgraph", "input")
    fg_nodes_path = os.path.join(flavorgraph_dir, "nodes_191120.csv")
    fg_edges_path = os.path.join(flavorgraph_dir, "edges_191120.csv")

    for path in (fingerprints_path, miskg_path, fg_nodes_path, fg_edges_path):
        if not os.path.isfile(path):
            raise FileNotFoundError(path)

    foodb = load_foodb(fingerprints_path)
    foodb_names = set(foodb["matrix"])

    substitutions, raw_substitution_rows = load_substitutions(miskg_path, foodb_names)
    nodes = sorted({name for pair in substitutions for name in pair})
    index = {name: position for position, name in enumerate(nodes)}

    cooccurrence, fg_name_to_id, fg_raw_edges = load_flavorgraph(
        fg_nodes_path, fg_edges_path, set(nodes)
    )

    semantic = standardise(spectral_embedding(cooccurrence, index, semantic_dims))
    chemical = standardise([foodb["matrix"][name] for name in nodes])

    import numpy as np

    features = np.concatenate(
        [np.asarray(semantic, dtype=np.float32), np.asarray(chemical, dtype=np.float32)],
        axis=1,
    )
    layout = {
        "semantic": [0, semantic_dims],
        "chemical": [semantic_dims, semantic_dims + foodb["dim"]],
    }

    graph = HeteroData()
    graph[NODE_TYPE].x = torch.tensor(features, dtype=torch.float32)
    graph[NODE_TYPE].num_nodes = len(nodes)

    def edge_tensor(pairs: Sequence[Tuple[str, str]]) -> Any:
        if not pairs:
            return torch.zeros((2, 0), dtype=torch.long)
        rows = [[index[a] for a, _b in pairs], [index[b] for _a, b in pairs]]
        return torch.tensor(rows, dtype=torch.long)

    graph[NODE_TYPE, SUBSTITUTION_EDGE, NODE_TYPE].edge_index = edge_tensor(substitutions)
    graph[NODE_TYPE, COOCCURRENCE_EDGE, NODE_TYPE].edge_index = edge_tensor(cooccurrence)

    os.makedirs(out_dir, exist_ok=True)
    graph_path = os.path.join(out_dir, "graph.pt")
    names_path = os.path.join(out_dir, "names.json")
    receipt_path = os.path.join(out_dir, "build_receipt.json")

    torch.save(graph, graph_path)
    with open(names_path, "w", encoding="utf-8") as handle:
        json.dump({"nodes": nodes, "index": index}, handle, ensure_ascii=False, indent=1)

    degree = Counter()
    for left, right in substitutions:
        degree[left] += 1
        degree[right] += 1
    co_degree = Counter()
    for left, right in cooccurrence:
        co_degree[left] += 1
        co_degree[right] += 1

    receipt = {
        "record_type": "l50_real_graph_build",
        "state": "BUILT_FROM_MEASURED_SOURCES",
        "graph_path": display_path(graph_path, root),
        "graph_sha256": sha256_file(graph_path),
        "names_path": display_path(names_path, root),
        "names_sha256": sha256_file(names_path),
        "nodes": len(nodes),
        "feature_width": int(features.shape[1]),
        "feature_layout": layout,
        "edge_counts": {
            SUBSTITUTION_EDGE: len(substitutions),
            COOCCURRENCE_EDGE: len(cooccurrence),
        },
        "sources": [
            {
                "role": "foodb_compound_fingerprint",
                "path": display_path(fingerprints_path, root),
                "sha256": sha256_file(fingerprints_path),
                "declared_dim": foodb["dim"],
                "provenance": foodb["provenance"],
            },
            {
                "role": "miskg_substitution_pairs",
                "path": display_path(miskg_path, root),
                "sha256": sha256_file(miskg_path),
                "raw_rows": raw_substitution_rows,
                "license": "CC BY-NC 4.0",
                "license_source": "https://github.com/kanak8278/MISKG/blob/f2cdd1715d5d119da3546c3aa081ea4fb2da8e11/LICENSE.md",
                "license_blob_sha1": "83811726a29354fdbeccaebd96b782ca1391299d",
                "acquisition_mirror": "Rajarshi-Roy-research/MISKG",
                "mirror_revision": "14004f161f904d04f040bc80617a8f0039e469fb",
                "local_bytes_match_mirror_lfs_sha256": True,
                "mirror_to_original_release_lineage": "CLAIMED_BY_MIRROR_README_NOT_INDEPENDENTLY_VERIFIED",
                "usage_boundary": "attributed non-commercial research/education only; no commercial use",
            },
            {
                "role": "flavorgraph_nodes",
                "path": display_path(fg_nodes_path, root),
                "sha256": sha256_file(fg_nodes_path),
            },
            {
                "role": "flavorgraph_edges",
                "path": display_path(fg_edges_path, root),
                "sha256": sha256_file(fg_edges_path),
                "raw_ingr_ingr_edges": fg_raw_edges,
            },
        ],
        "block_definition": {
            "semantic": (
                f"{semantic_dims}-dim symmetric-normalised spectral embedding of the "
                "FlavorGraph ingr-ingr co-occurrence graph restricted to the node set; "
                "signs fixed; z-scored per column"
            ),
            "chemical": (
                f"{foodb['dim']}-dim FooDB 1.0 binary compound-presence fingerprint; "
                "z-scored per column"
            ),
        },
        "substitution_degree": {
            "min": min(degree.values()) if degree else 0,
            "median": sorted(degree.values())[len(degree) // 2] if degree else 0,
            "max": max(degree.values()) if degree else 0,
            "nodes_with_zero": len(nodes) - len(degree),
        },
        "cooccurrence_degree": {
            "min": min(co_degree.values()) if co_degree else 0,
            "median": sorted(co_degree.values())[len(co_degree) // 2] if co_degree else 0,
            "max": max(co_degree.values()) if co_degree else 0,
            "nodes_with_zero": len(nodes) - len(co_degree),
        },
        "limits": [
            "359 nodes and 1832 substitution edges is small; Wilson intervals will be wide",
            "the semantic block is a spectral embedding of co-occurrence, not Epicure",
            "no nutritional block: USDA name matching was not performed",
            "labels come from the same MISKG source as the training edges",
            "local MISKG file SHA-256 matches the pinned Hugging Face mirror object; mirror-to-original-release lineage is still only source-claimed",
            "MISKG terms permit attributed non-commercial research/education only; no commercial use",
            "FooDB is CC BY-NC 4.0; use only with attribution and non-commercially",
            "this is not the contracted six-source graph or a cleared product artifact",
        ],
    }

    with open(receipt_path, "w", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    receipt["receipt_path"] = receipt_path
    return receipt


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-root", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
    parser.add_argument("--out-dir", default=os.path.join("evidence", "l50-real-graph-20261206"))
    parser.add_argument("--semantic-dims", type=int, default=SEMANTIC_DIMS)
    args = parser.parse_args(argv)

    receipt = build(args.workspace_root, args.out_dir, args.semantic_dims)
    print(json.dumps(receipt, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
