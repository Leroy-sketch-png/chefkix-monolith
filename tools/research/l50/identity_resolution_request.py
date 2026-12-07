"""Build the exact review packet for the 93 unmatched Epicure nodes.

The graph has 359 ingredient names; 266 match the Epicure vocabulary exactly and
93 do not. This tool does not invent aliases. It exports, for every unmatched
node, the available evidence chain:

    graph name -> MISKG processed ID(s) -> FlavorDB candidate(s) -> Epicure row

and marks each node with an explicit resolution status. The output is the shared
boundary handoff described in `BACKLOG_LEAD.md`: exact original, available
context, and explicit unavailable/ambiguous states.

Usage:
    python -m tools.research.l50.identity_resolution_request \
        --graph-names evidence/l50-real-graph-20261206/names.json \
        --substitution-pairs D:/.../miskg_hf/substitution_pairs.json \
        --flavordb-crosswalk D:/.../miskg_hf/ingredient_to_flavordb.json \
        --epicure-vocab D:/chefkix-inputs/epicure-cooc-03edd311/vocab.json \
        --out evidence/l50-real-graph-20261206/epicure-cooc-projection/identity_resolution_request.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import unicodedata
from collections import defaultdict
from typing import Any, Dict, List, Optional

EXPECTED_SUBSTITUTION_SHA256 = "362b2ef5ae20597a9a326ce8754e2a05e20b806d775b8358a0280e4d1c349a45"
EXPECTED_CROSSWALK_SHA256 = "300946aaf02bddc0b9f4e0c8f4cfbcadc7fb8cd1fd1137a2bc4846e210a702d7"
EXPECTED_GRAPH_NODES = 359
EXPECTED_MATCHED_NODES = 266


def sha256_file(path: str) -> Optional[str]:
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKC", str(value)).strip().casefold()
    value = value.replace("_", " ")
    return re.sub(r"\s+", " ", value)


def _classify(
    processed_ids: List[str],
    crosswalk: Dict[str, Dict[str, Any]],
    epicure_by_name: Dict[str, List[Dict[str, Any]]],
) -> Dict[str, Any]:
    if not processed_ids:
        return {
            "status": "no_miskg_processed_id",
            "flavordb_candidates": [],
            "detail": "the graph name has no processed ID in substitution_pairs.json",
        }

    rows = [crosswalk[pid] for pid in processed_ids if pid in crosswalk]
    if not rows:
        return {
            "status": "processed_id_without_flavordb_row",
            "flavordb_candidates": [],
            "detail": "processed ID(s) exist but none has an ingredient_to_flavordb row",
        }

    distinct = {}
    for row in rows:
        key = (
            str(row.get("flavordb_id")),
            normalize_name(row.get("flavordb", "")),
        )
        entry = distinct.setdefault(
            key,
            {
                "flavordb_id": row.get("flavordb_id"),
                "flavordb_name": row.get("flavordb"),
                "cosine_similarities": [],
                "processed_ingredients": [],
            },
        )
        entry["cosine_similarities"].append(float(row.get("cosine_similarity")))
        entry["processed_ingredients"].append(row.get("ingredient"))

    candidates = sorted(distinct.values(), key=lambda item: (str(item["flavordb_id"]), item["flavordb_name"]))
    for entry in candidates:
        entry["cosine_similarities"] = sorted(set(entry["cosine_similarities"]))
        entry["epicure_rows"] = [
            {"vocabulary_name": match["name"], "row": match["row"]}
            for match in epicure_by_name.get(normalize_name(entry["flavordb_name"]), [])
        ]

    if len(candidates) > 1:
        return {
            "status": "ambiguous_flavordb_mapping",
            "flavordb_candidates": candidates,
            "detail": f"{len(candidates)} distinct FlavorDB candidates for one graph name",
        }

    candidate = candidates[0]
    if not candidate["epicure_rows"]:
        return {
            "status": "flavordb_name_absent_from_epicure_vocab",
            "flavordb_candidates": candidates,
            "detail": "the single FlavorDB candidate has no exact Epicure vocabulary row",
        }
    if len(candidate["epicure_rows"]) > 1:
        return {
            "status": "epicure_vocabulary_collision",
            "flavordb_candidates": candidates,
            "detail": "the FlavorDB name matches more than one Epicure vocabulary entry",
        }
    if all(cosine == 1.0 for cosine in candidate["cosine_similarities"]):
        return {
            "status": "exact_name_and_unit_cosine",
            "flavordb_candidates": candidates,
            "detail": "exact FlavorDB/Epicure name match with cosine 1.0; still requires review",
        }
    return {
        "status": "epicure_name_exact_cosine_below_one",
        "flavordb_candidates": candidates,
        "detail": "the FlavorDB name matches Epicure exactly but the crosswalk cosine is not 1.0",
    }


def build_request(
    graph_names_path: str,
    substitution_pairs_path: str,
    crosswalk_path: str,
    epicure_vocab_path: str,
) -> Dict[str, Any]:
    graph_sha = sha256_file(graph_names_path)
    substitution_sha = sha256_file(substitution_pairs_path)
    crosswalk_sha = sha256_file(crosswalk_path)
    if substitution_sha != EXPECTED_SUBSTITUTION_SHA256:
        raise ValueError(f"unexpected substitution_pairs.json SHA-256: {substitution_sha}")
    if crosswalk_sha != EXPECTED_CROSSWALK_SHA256:
        raise ValueError(f"unexpected ingredient_to_flavordb.json SHA-256: {crosswalk_sha}")

    graph_names = json.load(open(graph_names_path, "r", encoding="utf-8"))["nodes"]
    if len(graph_names) != EXPECTED_GRAPH_NODES:
        raise ValueError(f"expected {EXPECTED_GRAPH_NODES} graph names; got {len(graph_names)}")

    vocab = json.load(open(epicure_vocab_path, "r", encoding="utf-8"))
    epicure_by_name: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for name, row in vocab.items():
        epicure_by_name[normalize_name(name)].append({"name": name, "row": int(row)})

    pairs = json.load(open(substitution_pairs_path, "r", encoding="utf-8"))
    name_to_pids: Dict[str, set] = defaultdict(set)
    for pair in pairs:
        for name_key, pid_key in (
            ("ingredient", "ingredient_processed_id"),
            ("substitution", "substitution_processed_id"),
        ):
            name = pair.get(name_key)
            pid = pair.get(pid_key)
            if name and pid:
                name_to_pids[normalize_name(name)].add(str(pid))

    crosswalk = json.load(open(crosswalk_path, "r", encoding="utf-8"))

    matched = []
    unmatched = []
    for index, name in enumerate(graph_names):
        key = normalize_name(name)
        if len(epicure_by_name.get(key, [])) == 1:
            matched.append(index)
            continue
        classification = _classify(sorted(name_to_pids.get(key, set())), crosswalk, epicure_by_name)
        unmatched.append(
            {
                "graph_node_index": index,
                "graph_name": name,
                "normalized_name": key,
                "miskg_processed_ids": sorted(name_to_pids.get(key, set())),
                **classification,
            }
        )

    if len(matched) != EXPECTED_MATCHED_NODES:
        raise ValueError(
            f"expected {EXPECTED_MATCHED_NODES} exact matches; got {len(matched)}"
        )
    if len(unmatched) != EXPECTED_GRAPH_NODES - EXPECTED_MATCHED_NODES:
        raise ValueError(f"expected 93 unmatched nodes; got {len(unmatched)}")

    status_counts: Dict[str, int] = defaultdict(int)
    for row in unmatched:
        status_counts[row["status"]] += 1

    return {
        "record_type": "l50_epicure_identity_resolution_request",
        "state": "OPEN_HANDOFF_TO_MEMBER_JARVIS_NO_ALIAS_APPLIED",
        "claim_eligible": False,
        "request": {
            "owner": "MEMBER/JARVIS",
            "scope": "resolve or explicitly mark unresolved the 93 graph names that have no exact Epicure vocabulary row",
            "why_blocking": "the 359-node semantic matrix has 93 NaN rows; 0/184 sampled candidate slates are fully covered, so no honest full-catalog comparison exists",
            "not_requested": [
                "do not fuzzy-match by string similarity",
                "do not accept cosine similarity alone as identity",
                "do not zero-fill missing rows",
                "do not silently drop the 93 nodes",
            ],
        },
        "acceptance_rule": [
            "each graph name returns either an Epicure vocabulary row or an explicit unresolved marker",
            "a resolved alias names its evidence: FDC ID, FlavorDB ID, or a dated human adjudication",
            "the reviewer records who adjudicated, when, and which source was used",
            "the returned mapping covers all 93 names, preserving graph_node_index",
            "no row is filled without a stated identity",
        ],
        "inputs": {
            "graph_names_path": os.path.abspath(graph_names_path),
            "graph_names_sha256": graph_sha,
            "substitution_pairs_path": os.path.abspath(substitution_pairs_path),
            "substitution_pairs_sha256": substitution_sha,
            "flavordb_crosswalk_path": os.path.abspath(crosswalk_path),
            "flavordb_crosswalk_sha256": crosswalk_sha,
            "epicure_vocab_path": os.path.abspath(epicure_vocab_path),
            "epicure_vocab_sha256": sha256_file(epicure_vocab_path),
        },
        "counts": {
            "graph_nodes": len(graph_names),
            "exact_epicure_matches": len(matched),
            "unmatched": len(unmatched),
            "unmatched_by_status": dict(sorted(status_counts.items())),
        },
        "unmatched_nodes": unmatched,
        "limits": [
            "this packet contains available context only; it is not an identity mapping",
            "the FlavorDB crosswalk is a candidate bridge from MISKG, not ground truth",
            "the Epicure vocabulary is lexical, so a missing row does not prove the food is absent from the embedding corpus",
            "the nutrition/FDC mapping is a separate MEMBER item and is not included here",
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph-names", required=True)
    parser.add_argument("--substitution-pairs", required=True)
    parser.add_argument("--flavordb-crosswalk", required=True)
    parser.add_argument("--epicure-vocab", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    report = build_request(
        args.graph_names,
        args.substitution_pairs,
        args.flavordb_crosswalk,
        args.epicure_vocab,
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
