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

From the monolith root, run the following with the reviewed local inventory, its exact SHA-256, the frozen schedule seed and SHA-256, and an existing private response directory. Keep the inventory and ledger outside Git. A successful run prints a localhost browser URL for the first coded participant; the `p` query selects the operator-assigned code.

```text
python -m tools.research.l49.operator_cli serve --inventory <file> --inventory-sha256 <sha256> --seed <seed> --schedule-sha256 <sha256> --ledger <private-directory>/responses.jsonl
```

Stop with Ctrl+C. Use the same arguments with `score` in place of `serve` to reload the ledger and print aggregate scoring output. Do not run this against a real participant until the exact stimuli, translations, consent and data-handling workflow are cleared. Use a separate disposable ledger for scripted checks; never merge it into study data.

## Standalone session

Use the same inventory and schedule flags with these actions instead of `serve`:

- `issue --participant P01 --out <private-directory>/P01.html`: create one file for the assigned code. It contains that code's twelve cases, with withheld records omitted from the file itself. Open in a browser. No connection or login is needed.
- `import --return-file <private-directory>/H4-P01-answers.json --ledger <private-directory>/responses.jsonl`: import the downloaded response file. Import only with the operator server stopped, and run one import at a time. Assignments and order are checked before replacing the ledger. Duplicate returns are rejected.
- `score --ledger <private-directory>/responses.jsonl`: score the imported responses with the same schedule.

Answers stay in the open page until downloaded at completion or after Stop. Closing or reloading before download loses those answers. The download contains coded responses, not the case content. The file validates assignment and answer format; it does not prove who operated the browser or prevent editing by the recipient. Distribute only the assigned file after display and return channels are cleared. Never post the issued files or response ledger publicly.

For a hosted participant withdrawal, pause the enrollment service before editing its ledger. Run `withdraw --ledger <study-ledger> --enrollment-config <private-config>` with the same pinned inventory and schedule flags. The command prompts privately for the withdrawal code and checks the configured deadline. It removes that slot's saved answers from the ledger, leaves the assigned slot missing, and does not allocate that slot again. Restart from the same ledger; do not restore old copies that contain the withdrawn responses.

