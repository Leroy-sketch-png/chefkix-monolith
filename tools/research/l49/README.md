# L49 / H4 Counterbalance Schedule, Scoring, and Estimator

This package implements and verifies the mathematical counterbalance design and statistical estimators specified in `BACKLOG_LEAD.md` L49 and `evidence/iron-chef-lead-member-handoff-20261105/l49-h4-measurement-instrument-v1-20261108.md`.

## Implemented Invariants

1. **Cohort Specification:** Fixed target $N = 24$ randomized adult participants arranged in 12 counterbalance pairs ($j = 0 \dots 11$).
2. **Case Ordering:** In pair $j$, position $i \in \{0 \dots 11\}$ presents case $k = (i + j) \bmod 12$. No participant sees any case twice.
3. **Condition Assignment:** Member A sees `DISPLAYED` iff $(i + 2j) \bmod 12 < 6$; Member B sees `WITHHELD`.
4. **Exact Orthogonal Balancing:**
   - Each participant evaluates exactly 6 `DISPLAYED` and 6 `WITHHELD` cases.
   - Each case is presented to 12 participants `DISPLAYED` and 12 participants `WITHHELD`.
   - At each serial position $i \in \{0 \dots 11\}$, exactly 12 participants see `DISPLAYED` and 12 see `WITHHELD`.
   - In each pair, for every case, exactly one member sees `DISPLAYED` and the other `WITHHELD`.
   - Each case-position pair $(k, i)$ occurs exactly twice across the entire cohort.
5. **Scoring Key & Codes:**
   - Displayed key: `PRESENCE_ONLY` (Option 1) $\to 1$, all others $0$.
   - Withheld key: `UNKNOWN_NOT_SHOWN` (Option 8) $\to 1$, all others $0$.
   - Unanswered / declined / unavailable responses are missing ($M$), never imputed as incorrect.
6. **Full-Assigned Cohort Missingness Bounds ($N = 24$):**
   $$L[p] = \frac{c[p, s]}{6} - \frac{c[p, w] + m[p, w]}{6}$$
   $$U[p] = \frac{c[p, s] + m[p, s]}{6} - \frac{c[p, w]}{6}$$
7. **Harmful Overreading & Misread Contradiction Detection:**
   - Common overread: Options 3–7 (`SUITABILITY`, `SENSORY_OR_FUNCTION_EQUIVALENCE`, `NUTRITION_BENEFIT`, `ALLERGEN_STATUS`, `SAFETY`) in either condition.
   - Withheld extra overread: Options 1 (`PRESENCE_ONLY`) and 2 (`ABSENCE`).
   - Displayed contradiction: Option 2 (`ABSENCE`) is a misread/contradiction, not an overread.
   - Exact one-sided 95% binomial upper bound for zero observed events.
8. **Planned Floor:** Requires $\ge 20$ complete participants; shortfalls fail closed as `BELOW_FLOOR_INCONCLUSIVE`.
   `ESTIMATE_AVAILABLE` means only that an estimate was computed. Report the point estimate, interval, missingness, and observed over-reading separately; neither the status nor zero observed overreads proves a benefit or safety.

## Execution

```bash
python -m unittest discover -s tools/research/l49 -p "test_*.py" -v
```

## Local operator

The 2026-12-09 [source availability audit](../../../evidence/lead-h4-source-case-candidate-audit-20261209.md) found 690 structurally eligible Food identities. This establishes candidate availability only—not the twelve reviewed H4 cases, source-use clearance, study approval, or participant readiness. Reproduce the aggregate count from the monolith root with:

```text
python -m tools.research.l49.audit_case_candidate_availability --archive evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip --profile evidence/member-foodb-source-20261114/foodb_compounds.json --provenance ../chefkix-ai-service/models/foodb_compounds.provenance.json
```

From the monolith root, run the following with the reviewed H4 source-case inventory, its exact SHA-256, the original FooDB archive, the frozen schedule seed and SHA-256, and an existing private response directory. Keep the inventory and ledger outside Git. A successful run prints a localhost browser URL for the first coded participant; the `p` query selects the operator-assigned code.

```text
python -m tools.research.l49.operator_cli serve --inventory <file> --inventory-sha256 <sha256> --source-archive <foodb_2020_04_07_json.zip> --profile <foodb_compounds.json> --profile-provenance <foodb_compounds.provenance.json> --seed <seed> --schedule-sha256 <sha256> --ledger <private-directory>/responses.jsonl
```

The versioned inventory must bind 12 distinct food profiles to the pinned 971-profile artifact, exact FooDB food/compound identities, and exported `Content` records; it includes the exact record value/citation, reviewed participant labels, and the frozen neutral context. The loader rechecks the source archive, all three raw JSON member hashes, the profile and provenance-sidecar hashes, profile membership, and each record's ID/link/export fields. Each case must carry a cleared review status, reviewer, timestamp, and private review reference; these are recorded attestations, not automatic proof of rights or ethics approval. The profile remains presence-only: the form shows only the exact source record fields/citation and makes no substitution, suitability, nutrition, allergen, or safety inference. Do not use the derived `graph_product_v4` output as a participant artifact: its manifest restricts that output to private local use with no publicity or redistribution. Use only a newly reviewed inventory derived from the original FooDB source under its CC BY-NC 4.0 terms with attribution.

Stop with Ctrl+C. Use the same arguments with `score` in place of `serve` to reload the ledger and print aggregate scoring output. Do not run this against a real participant until the exact stimuli, translations, consent and data-handling workflow are cleared. Use a separate disposable ledger for scripted checks; never merge it into study data.

`h4_service` also requires `--source-archive`, `--profile`, and `--profile-provenance`. For an internal preview, run it with the same inventory hashes plus `--state-dir <private-directory> --mode preview`; it binds to loopback only:

```text
python -m tools.research.l49.h4_service --inventory <file> --inventory-sha256 <sha256> --source-archive <foodb_2020_04_07_json.zip> --profile <foodb_compounds.json> --profile-provenance <foodb_compounds.provenance.json> --seed <seed> --schedule-sha256 <sha256> --state-dir <private-directory> --mode preview
```

`--mode enrollment` remains disabled unless `H4_ENABLE_ENROLLMENT=true` and a complete, hash-matched enrollment config is supplied; this switch is not institutional approval.

## Standalone session

Offline participant issuance is intentionally disabled: the static file does not implement the approved consent and withdrawal workflow. The standalone renderer/importer remains for automated contract tests only; `operator_cli issue` refuses rather than allowing an offline page to bypass enrollment gates. Do not distribute standalone pages or import their responses as H4 participant data.

Only the guarded, loopback `h4_service` enrollment path supports the implemented consent, eligibility, and withdrawal-code flow. Public hosting, approved data storage, institutional/source-use clearance, and the final frozen case manifest remain separate gates.

For a hosted participant withdrawal, pause the enrollment service before editing its ledger. Run `withdraw --ledger <study-ledger> --enrollment-config <private-config>` with the same pinned inventory, source archive, and schedule flags. The command prompts privately for the withdrawal code and checks the configured deadline. It removes that slot's saved answers from the ledger, leaves the assigned slot missing, and does not allocate that slot again. Restart from the same ledger; do not restore old copies that contain the withdrawn responses.

