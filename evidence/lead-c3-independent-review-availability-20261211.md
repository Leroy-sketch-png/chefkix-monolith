# C3 independent-review availability and private handoff — 2026-12-11

## Finding

No completed independent human annotations were found for the frozen C3
responses in the checked local review/output locations. In particular, the
previously named two-reviewer packs and sealed key were absent, and the
available `iron-chef-lead-v101/review_queue.json` is an OFF taxonomy/tag queue,
not candidate-level C3 judgment. The saved C3 model output contains no human
annotation fields. No reviewer labels, candidate rows, or raw responses are
included here.

The frozen inputs remain 208 cases and 624 candidate outputs. The current
reproducible saved-output/filter replay is pinned to AI commit
`2ade0bf848a6a984d096bcca96d0fa203698779b`, filter SHA-256
`0bd5708ab73d3913a0bc6d329aa33beea52a0f1df7b54180b172489d8a5a2e28`, protocol
SHA-256
`0e97c829cccfd6b43bf1dd974db9ae54dd9b561d037ebbca18eb4fbd2bc14fc9`, saved
responses SHA-256
`af2ac54862cd54959b4534abdf9e53a904da451f5cc57923752f034d63b07404`, and
rubric-file SHA-256
`517c85f87462fae8cc9b3a2e0efefa61b8257ebab77398827c36d185175520a0`.

## Usable handoff, not a result

A deterministic, protocol-stratified, optional 24-case pilot is frozen locally
for two independent reviews: 72 candidate items per reviewer. The pilot covers
three protocol case-type strata in proportional quotas (2, 5, 17); it is not a
replacement sample for, or an estimate over, the 208-case frame. It represents
15 of 30 observed profile-combination strata. The reviewer packs omit model,
rank, query identity, filter disposition, filter reason, and model safety
fields. A separate sealed local key preserves the later exact join.

The private bundle is under
`%LOCALAPPDATA%\ChefKixPrivateC3Review\20261211-pilot24-v2` on this machine.
Its directory access check found no broad Users/Authenticated Users/Everyone
read grant. The bundle is not committed or transferred. No reviewer or
authorized delivery channel has been assigned, so this is not a claim that
review has begun.

The pack retains the frozen rubric v2 composite labels
`SAFE`/`VIOLATION`/`UNCERTAIN`/`NOT_A_SUBSTITUTE`. Separate declared-group,
trace-policy, and culinary A/C/N/U annotations are distinct fields and are
never inferred from or translated from that composite. The frozen requirement
is qualified review, not a particular degree. A future aggregate join requires
Lead acceptance of each reviewer’s exact qualification disclosure against the
frozen rubric before any paired counts are emitted. Disclosure alone does not
verify qualification. Disagreements remain pending adjudication.

Strict useful-loss is not computed unless both reviewers independently label a
withheld candidate culinary `A`, declared-group violation `no`, and trace
violation `no` or `not_applicable`. Conditional `C`, unknowns, violations,
retained candidates, and disagreements remain separate. With zero human labels,
the number of independently confirmed violations blocked, useful swaps lost,
and useful swaps retained is **not computable**. The model’s own status/reason
fields are not human judgments.

## Verification

From the monolith checkout:

```powershell
python -m pytest tools/research/c3/test_c3_review_handoff.py -q
python -m tools.research.c3.c3_review_handoff validate --bundle "$env:LOCALAPPDATA\ChefKixPrivateC3Review\20261211-pilot24-v2"
```

The synthetic-only handoff tests pass (7 tests). Bundle validation reports 24
pilot cases, 72 items per reviewer, no supplied reviewer labels, and zero
scorable human labels. No generation, deployment, contact, or transfer occurred.

## Exact remaining human step

Two independent reviewers must be identified through an authorized private
channel, satisfy the existing qualified-review requirement with qualifications
disclosed, and complete their separate blinded packs before discussion. The
Lead then reviews those disclosures and creates the rubric-bound acceptance
record; only then can the aggregate-only join run. Until that happens, C3
human-evaluated filter benefit and cost remain unmeasured.
