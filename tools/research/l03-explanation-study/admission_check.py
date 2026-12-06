"""Fail-closed admission check for reviewed L-03 explanation stimuli.

This validates sanitized metadata only. It does not validate source truth,
rights, culinary suitability, or a live product record.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PIN = re.compile(r"^[0-9a-f]{64}$")
ALLOWED_STATES = {"present", "unavailable_verified"}
ALLOWED_SCOPES = {"recorded_compound_presence"}


def admit(record: dict[str, Any], expected: dict[str, Any]) -> tuple[bool, str]:
    for field in ("original", "alternative", "context", "sourceId", "manifestSha256", "scope"):
        if not record.get(field):
            return False, f"missing_{field}"
        if record[field] != expected.get(field):
            return False, f"mismatch_{field}"
    if not PIN.fullmatch(record["manifestSha256"]):
        return False, "invalid_manifest_pin"
    if record["scope"] not in ALLOWED_SCOPES:
        return False, "scope_not_chemical_presence"
    if record.get("provenanceState") not in ALLOWED_STATES:
        return False, "unrecognized_provenance_state"
    if not record.get("evidenceRef"):
        return False, "missing_evidence_reference"
    if record["provenanceState"] == "unavailable_verified" and record.get("unavailableBoundaryVerified") is not True:
        return False, "unavailability_not_verified"
    return True, "admitted_for_desk_stimulus_review"


def main() -> None:
    data = json.loads((ROOT / "admission_fixtures.json").read_text(encoding="utf-8"))
    expected = data["expected"]
    results = []
    for case in data["cases"]:
        ok, reason = admit(case, expected)
        should_admit = case["id"] in {"TEST-ADMIT-CHEMISTRY", "TEST-ADMIT-UNAVAILABLE"}
        assert ok == should_admit, (case["id"], ok, reason)
        expected_reasons = {
            "TEST-REJECT-WRONG-PAIR": "mismatch_alternative",
            "TEST-REJECT-MISSING-PIN": "missing_manifestSha256",
            "TEST-REJECT-WRONG-PIN": "mismatch_manifestSha256",
            "TEST-REJECT-WRONG-SOURCE": "mismatch_sourceId",
            "TEST-REJECT-UNVERIFIED-UNAVAILABLE": "unavailability_not_verified",
            "TEST-REJECT-SCOPE": "mismatch_scope",
        }
        if case["id"] in expected_reasons:
            assert reason == expected_reasons[case["id"]], (case["id"], reason)
        results.append(f"{case['id']}={'ADMIT' if ok else reason}")

    # Technique evidence is explicitly not a chemistry stimulus. A separate
    # desk-only citation can be retained for qualitative review, never pooled.
    technique = dict(data["cases"][0], scope="technique_only", id="TEST-TECHNIQUE-DESK-ONLY")
    ok, reason = admit(technique, expected)
    assert not ok and reason == "mismatch_scope"
    results.append(f"{technique['id']}=SEPARATE_DESK_ONLY_NOT_ADMITTED")

    print("L03_ADMISSION_DRY_RUN_OK " + " ".join(results))


if __name__ == "__main__":
    main()
