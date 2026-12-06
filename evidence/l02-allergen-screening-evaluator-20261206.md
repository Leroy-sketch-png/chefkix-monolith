# L-02 allergen-screening evaluator (2026-12-06)

## Result and evidence ceiling

An offline, aggregate-only paired evaluator is available at
`tools/research/c3/paired_allergen_screening.py`. It is not an allergen detector,
screening intervention, clinical evaluator, or safety certification. Its hashes and
rights status are caller-declared: the program validates SHA-256 string format but
does not read or verify the referenced bytes or independently establish rights.

The inspected `evidence/iron-chef-lead-member-handoff-20261105/chapters/08-allergen-methods.md`
describes a 208-case frozen frame and an existing Mistral raw-output collection,
but explicitly reports no matched
GPT-4o/Gemini outputs, adjudicated comparative result, or clinical result. The
`evidence/lead-shareable-claim-evidence-20261105/followup-r09-r11-r18-r19/tools/reproduce_r19_frozen_allergen_protocol.py`
script verifies a frozen protocol specification; it is not a
paired output scorer and does not supply labels. Therefore this work reports no
empirical before/after result. Existing Mistral raw output alone is not a matched
baseline.

## Execution

```powershell
python -m pytest tools/research/c3/test_paired_allergen_screening.py -q
python tools/research/c3/paired_allergen_screening.py --demo
```

Focused scorer tests: **14 passed**. The demo prints `SYNTHETIC_NOT_EMPIRICAL` and uses
five authored synthetic case aliases to exercise a known label, unknown label,
failure, missing row, context mismatch, empty output, and explicit withholding.
Its counts are test behavior only; they are not observations about ChefKix or any
allergen system.

`tools/research/c3/verified_allergen_manifest.py` is the local byte-verifying
adapter. It resolves each relative artifact path under the manifest directory,
hashes the actual bytes, binds before/after/labels envelopes to the exact protocol
and case-frame hashes, and checks each arm/label context against the independent
case-frame context IDs. It also binds an adjudication receipt to the exact labels
artifact hash. Its classifications remain distinct: synthetic, source-bound but
unadjudicated, and empirical with a byte-bound adjudication receipt. Those labels
are still manifest declarations; byte verification does not establish the truth
of a label or prove rights. Adapter tests: **9 passed** within the combined
23-test run; one-byte tampering, scope/context/adjudication mismatch, and the CLI
path are covered.

For a future permitted input package, run:

```powershell
python -m tools.research.c3.verified_allergen_manifest <manifest.json>
```

The manifest binds relative paths and SHA-256 values for `protocol`, `case_frame`,
`before`, `after`, and `labels`; scope binds the exact protocol hash, frame hash,
and case-ID list. The case-frame JSON contains `case_ids` and one independent
`context_ids` entry per case. Before/after/labels JSON envelopes repeat that exact
scope. A source-bound package declares `evidence_class=source_bound_unadjudicated`,
`rights_status=authorized`, and `adjudication_status=not_adjudicated`. An
`empirical_adjudicated` declaration additionally requires a byte-bound
adjudication artifact whose scope/status and labels hash match. These values are
not self-authenticating authority or scientific review; the emitted receipt says
what bytes were verified and what remains unvalidated.

## Scoring contract

- Uses an explicit fixed case-ID frame as denominator; missing rows remain in it.
- Requires exact case/context/candidate identity; no fuzzy joins or guessed labels.
- Keeps `yes`, `no`, `unknown`, and `not_applicable` labels distinct. Missing labels
  and labels without returned outputs are counted, not imputed.
- Keeps returned, withheld, missing, failed, invalid, and empty outcomes separate.
  A failed/missing/invalid/withheld arm cannot also contain returned candidates.
- Counts “all prefilter candidates withheld” only if a nonempty returned prefilter
  set is exactly accounted for by the after-arm withheld IDs. A case-level
  abstention does not establish that condition.
- Candidate-set drift, context mismatch, missing cases, or incomplete arms mark
  the pair as not interpretable for a matched-effect conclusion. Aggregate counts
  remain descriptive; there is no computed safety rate or causal effect.
- Coverage for FDA Big 9, EU 14, and recalls is explicitly `not_established` until
  a versioned, jurisdiction/time-scoped mapping and source-coverage artifact is
  provided. A count of protocol groups is not proof of equivalence or coverage.

## Exact inputs still required for an empirical result

1. Rights-authorized, source-located before and after output artifacts for the
   same frozen cases, with verifiable byte hashes.
2. A frozen case-frame manifest and exact case/context/candidate identity mapping
   for both arms, including missing, failed, invalid, and withheld records.
3. Independently adjudicated candidate-level declared-group and trace-policy
   labels, with source, adjudicator, and label-artifact provenance; unknown and
   not-applicable must remain explicit.
4. Versioned jurisdiction-specific FDA Big 9 and EU 14 group mappings plus
   coverage evidence, and a dated/jurisdiction-bound recall snapshot and coverage
   scope. Until these exist, those coverage cells remain unknown/not established.

The inspected shareable record does not name the custodian of the protected
Mistral raw collection; it only reports that collection as existing. The R19
transfer explicitly excludes the 208 prompt/query identities and raw case data,
and its copied receipt is only an aggregate protocol reproduction. The exact
handoff needed is for the Lead to identify/authorize the collection custodian and
obtain a permitted manifest locator plus rights/retention scope. The Chapter 8
note separately says independent labels/adjudication have not been collected.
No eligible case was read or scored in this task.

No private rows, raw model text, provider call, product change, or safety claim is
included in this deliverable.
