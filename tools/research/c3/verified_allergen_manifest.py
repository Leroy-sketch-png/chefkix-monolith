"""Verify a local L-02 artifact manifest and adapt it to the aggregate scorer.

The adapter hashes referenced bytes and checks exact scope envelopes. It does not
establish rights, label correctness, or clinical validity; those remain declared
by the manifest owner and require independent review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from tools.research.c3.paired_allergen_screening import EvaluationError, evaluate


ARTIFACT_KEYS = {"protocol", "case_frame", "before", "after", "labels"}
EVIDENCE_CLASSES = {"synthetic_not_empirical", "source_bound_unadjudicated", "empirical_adjudicated"}


def _fail(message: str) -> None:
    raise EvaluationError(message)


def _json_bytes(data: bytes, name: str) -> Any:
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        _fail(f"{name} artifact is not valid UTF-8 JSON: {type(exc).__name__}")


def _load_artifact(root: Path, spec: Any, name: str) -> tuple[bytes, str]:
    if not isinstance(spec, dict) or not isinstance(spec.get("path"), str) or not isinstance(spec.get("sha256"), str):
        _fail(f"invalid {name} artifact locator")
    relative = Path(spec["path"])
    if relative.is_absolute():
        _fail(f"{name} artifact path must be relative to manifest directory")
    try:
        path = (root / relative).resolve(strict=True)
    except OSError as exc:
        _fail(f"{name} artifact is unavailable: {type(exc).__name__}")
    try:
        path.relative_to(root)
    except ValueError:
        _fail(f"{name} artifact escapes manifest directory")
    if not path.is_file():
        _fail(f"{name} artifact is not a regular file")
    data = path.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != spec["sha256"]:
        _fail(f"{name} artifact byte hash mismatch")
    return data, actual


def load_manifest(manifest_path: str | Path) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest_file = Path(manifest_path).resolve(strict=True)
    if not manifest_file.is_file():
        _fail("manifest path is not a regular file")
    root = manifest_file.parent.resolve(strict=True)
    manifest = _json_bytes(manifest_file.read_bytes(), "manifest")
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        _fail("unsupported manifest schema")
    evidence_class = manifest.get("evidence_class")
    if not isinstance(evidence_class, str) or evidence_class not in EVIDENCE_CLASSES:
        _fail("evidence_class must distinguish synthetic, source-bound unadjudicated, or empirical adjudicated")
    rights_status = manifest.get("rights_status")
    if evidence_class == "synthetic_not_empirical":
        if rights_status != "not_applicable_synthetic":
            _fail("synthetic evidence must not be declared rights-authorized empirical input")
    elif rights_status != "authorized":
        _fail("source rights are not declared authorized")
    if not isinstance(manifest.get("source_locator"), str) or not manifest["source_locator"].strip():
        _fail("missing source locator")

    specs = manifest.get("artifacts")
    if not isinstance(specs, dict) or not ARTIFACT_KEYS.issubset(specs):
        _fail("manifest must bind protocol, case_frame, before, after, and labels artifacts")
    loaded: dict[str, tuple[bytes, str]] = {}
    for key in sorted(ARTIFACT_KEYS):
        loaded[key] = _load_artifact(root, specs[key], key)

    protocol_bytes, protocol_sha = loaded["protocol"]
    frame_bytes, frame_sha = loaded["case_frame"]
    protocol = _json_bytes(protocol_bytes, "protocol")
    frame = _json_bytes(frame_bytes, "case_frame")
    if not isinstance(protocol, dict) or not isinstance(frame, dict):
        _fail("protocol and case_frame artifacts must be JSON objects")
    case_ids = frame.get("case_ids")
    contexts = frame.get("context_ids")
    if not isinstance(case_ids, list) or not case_ids or not all(isinstance(case_id, str) and case_id for case_id in case_ids):
        _fail("case_frame case_ids must be nonempty strings")
    if len(set(case_ids)) != len(case_ids):
        _fail("case_frame must contain unique case_ids")
    if not isinstance(contexts, dict) or set(contexts) != set(case_ids):
        _fail("case_frame context_ids must exactly cover the fixed case_ids")
    if not all(isinstance(value, str) and value for value in contexts.values()):
        _fail("case_frame contexts must be explicit nonempty identities")

    declared_scope = manifest.get("scope")
    if not isinstance(declared_scope, dict) or declared_scope.get("case_ids") != case_ids:
        _fail("manifest scope case_ids differ from verified case_frame")
    scope = {"protocol_sha256": protocol_sha, "case_frame_sha256": frame_sha, "case_ids": case_ids}
    if declared_scope.get("protocol_sha256") != protocol_sha:
        _fail("manifest scope protocol hash differs from verified protocol bytes")
    if declared_scope.get("case_frame_sha256") != frame_sha:
        _fail("manifest scope frame hash differs from verified frame bytes")

    parsed: dict[str, Any] = {}
    for key in ("before", "after", "labels"):
        envelope = _json_bytes(loaded[key][0], key)
        if not isinstance(envelope, dict) or envelope.get("scope") != scope:
            _fail(f"{key} artifact scope mismatch")
        parsed[key] = envelope

    def records_by_case(arm_key: str) -> dict[str, dict[str, Any]]:
        records = parsed[arm_key].get("records")
        if not isinstance(records, list):
            _fail(f"{arm_key} records must be a list")
        result: dict[str, dict[str, Any]] = {}
        for record in records:
            if not isinstance(record, dict):
                _fail(f"{arm_key} record must be an object")
            case_id = record.get("case_id")
            if not isinstance(case_id, str) or case_id not in contexts or case_id in result:
                _fail(f"{arm_key} has duplicate or out-of-frame case identity")
            if record.get("context_id") != contexts[case_id]:
                _fail(f"{arm_key} record context does not match independent case_frame")
            result[case_id] = record
        return result

    before_records = records_by_case("before")
    after_records = records_by_case("after")
    cases = []
    for case_id in case_ids:
        arms = {}
        for name, records in (("before", before_records), ("after", after_records)):
            record = records.get(case_id)
            if record is None:
                record = {"case_id": case_id, "context_id": contexts[case_id], "status": "missing", "candidate_ids": [], "withheld_candidate_ids": []}
            arms[name] = {key: value for key, value in record.items() if key != "case_id"}
            if "candidate_ids" not in arms[name]:
                _fail(f"{name} record omits candidate_ids; omission is not an empty response")
        cases.append({"case_id": case_id, **arms})

    labels = parsed["labels"].get("labels")
    if not isinstance(labels, list):
        _fail("labels artifact must contain a labels list")
    for label in labels:
        if not isinstance(label, dict) or not isinstance(label.get("case_id"), str) or label.get("case_id") not in contexts:
            _fail("label case identity is outside independent case_frame")
        if label.get("context_id") != contexts[label["case_id"]]:
            _fail("label context does not match independent case_frame")
    adjudication_status = manifest.get("adjudication_status")
    if evidence_class == "empirical_adjudicated":
        adjudication_spec = specs.get("adjudication")
        if adjudication_status != "completed" or adjudication_spec is None:
            _fail("empirical_adjudicated requires a byte-bound adjudication artifact and completed status")
        adjudication_bytes, adjudication_sha = _load_artifact(root, adjudication_spec, "adjudication")
        adjudication = _json_bytes(adjudication_bytes, "adjudication")
        if (
            not isinstance(adjudication, dict)
            or adjudication.get("scope") != scope
            or adjudication.get("status") != "completed"
            or adjudication.get("labels_sha256") != loaded["labels"][1]
        ):
            _fail("adjudication artifact scope/status mismatch")
    else:
        adjudication_sha = None
        expected = "not_applicable_synthetic" if evidence_class == "synthetic_not_empirical" else "not_adjudicated"
        if adjudication_status != expected:
            _fail(f"{evidence_class} requires adjudication_status={expected}")

    document = {
        "provenance": {
            "protocol_sha256": protocol_sha,
            "case_frame_sha256": frame_sha,
            "before_sha256": loaded["before"][1],
            "after_sha256": loaded["after"][1],
            "labels_sha256": loaded["labels"][1],
            "evidence_class": evidence_class,
            "rights_status": rights_status,
            "source_locator": manifest["source_locator"],
        },
        "case_ids": case_ids,
        "cases": cases,
        "labels": labels,
    }
    receipt = {
        "manifest_status": "referenced_bytes_verified",
        "evidence_class": evidence_class,
        "rights_status": rights_status,
        "scientific_or_clinical_validation": "not_performed",
        "verified_artifact_sha256": {key: loaded[key][1] for key in sorted(loaded)},
    }
    if adjudication_sha:
        receipt["verified_artifact_sha256"]["adjudication"] = adjudication_sha
    return document, receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="local L-02 manifest path; output contains aggregates only")
    args = parser.parse_args(argv)
    try:
        document, receipt = load_manifest(args.manifest)
        report = evaluate(document)
    except (EvaluationError, OSError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"manifest_receipt": receipt, "aggregate_report": report}, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
