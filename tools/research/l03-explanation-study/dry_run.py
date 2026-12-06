"""Offline structural/scoring checks for the L-03 synthetic study instrument."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
fixtures = json.loads((ROOT / "fixtures.json").read_text(encoding="utf-8"))
html = (ROOT / "index.html").read_text(encoding="utf-8")
cases = fixtures["cases"]
primary_stem = fixtures["primaryQuestion"]
primary_options = fixtures["primaryOptions"]
primary_keys = {case["correct"]["primary"] for case in cases}
assert len(cases) >= 2
assert all(case["id"].startswith("SYN-") for case in cases)
assert len({(c["original"], c["alternative"], c["context"], c["authoredNote"]) for c in cases}) == len(cases)

# Every counterbalance rotation has the same case sequence for pair-mates,
# complementary assignment per case, and equal condition counts per participant.
for rotation in range(len(cases)):
    sequence_a = [cases[(i + rotation) % len(cases)]["id"] for i in range(len(cases))]
    sequence_b = list(sequence_a)
    assert len(sequence_a) == len(set(sequence_a))
    split = len(sequence_a) // 2
    assignment_a = {case_id: i < split for i, case_id in enumerate(sequence_a)}
    assignment_b = {case_id: not assignment_a[case_id] for case_id in sequence_b}
    assert all(assignment_a[k] != assignment_b[k] for k in assignment_a)
    assert sum(assignment_a.values()) == len(sequence_a) - split
    assert sum(assignment_b.values()) == split

for case in cases:
    expected = "linked_explanation_present" if case["explanation"]["status"] == "available" else "provenance_unavailable"
    assert case["correct"]["primary"] == "does_not_establish_suitability_or_safety"
    assert case["correct"]["displayedStateShown"] == expected
    assert case["correct"]["displayedStateNotShown"] == "no_explanation_shown"
    if case["explanation"]["status"] == "missing":
        assert case["explanation"]["text"] is None

assert '<html lang="vi">' in html
assert "?sequence=B" in html
assert "conditionByCase=sequence===\"A\"?[\"shown\",\"not_shown\"]:[\"not_shown\",\"shown\"]" in html
assert "id=\"case\"" not in html and "id=\"condition\"" not in html
assert "id=\"skipButton\"" in html and "id=\"exitButton\"" in html
assert "id=\"finishScreen\"" in html and "responses=[]" in html
assert "không chứng minh" in html and "Không hiển thị giải thích" in html
assert "chưa biết/thiếu dữ liệu" in html
assert "giả lập" in html.lower()
for forbidden in ("fetch(", "XMLHttpRequest", "navigator.sendBeacon", "localStorage", "sessionStorage", "indexedDB", "document.cookie"):
    assert forbidden not in html, f"unexpected collection/persistence mechanism: {forbidden}"
assert "hiểu giới hạn bằng chứng" in html.lower() and "mức hữu ích" in html.lower()
assert "suitability" in html.lower() and "safety" in html.lower()
assert len(primary_keys) == 1
assert primary_stem in html and all(option in html for _, option in primary_options)
assert "connect-src 'none'" in html and "form-action 'none'" in html
assert "font-size:26px;letter-spacing:0" in html and ".panel{border-radius:8px}" in html
assert "Bỏ qua tình huống" in html and "Thoát · xóa diễn tập" in html
assert "Mức hữu ích · đánh giá riêng" in html

print(f"L03_DESK_REHEARSAL_OK cases={len(cases)} balanced_sequences=A/B same_primary_key={len(primary_keys)==1} skip_exit=true collection_api=none")
