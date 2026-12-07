# L-01 evaluation plan — candidate, not frozen

**State:** `CANDIDATE_NOT_FROZEN`  
**Owner:** LEAD  
**Revised:** 2026-12-07 after the Epicure coverage diagnostic, the identity
decisiveness check, and the power analysis  
**Approval required before any scored run:** none for the 506-D eligible
comparison, which LEAD owns and has run. Approval is required only for a D5
cross-fitting run and for any 511-D contract claim.

This document predeclares the comparison so the primary criterion cannot be
chosen after seeing scores. It is a draft. It is not a result and not a claim.

**Ownership (ARCHITECT ruling, 2026-12-07):** LEAD owns the L-01 decision and
the input gap; JARVIS may take the bounded 18-row identity check; Oil Boy owns
the comparison; MEMBER stays on product graph integration. No backlog rewrite is
needed.

## Two questions, not one

| ID | Question | Comparator | What a win would mean |
| --- | --- | --- | --- |
| Q1 | Does gating beat ordinary concatenation? | `gated` vs `concat` | gating helps over naive fusion on this data |
| Q2 | Does gating beat the simplest useful signal? | `gated` vs `semantic_only` | gating adds value beyond semantic-only |

Q1 alone cannot carry a general HGAT improvement claim. The exploratory sweep
already shows gating beating concat while losing to semantic-only
(25.76% vs 27.28% Hit@1). Every delta must name its comparator. A Q1 win with a
Q2 loss is reported as **“gating beats concat but not semantic-only”**, not as
“gating improves the model”.

## What the development evidence already says

From `seed-sweep.json` (exploratory, not a benchmark):

| Arm | Hit@1 | Hit@5 | Hit@10 | MRR |
| --- | ---: | ---: | ---: | ---: |
| Concatenation | 21.09% | 67.39% | 85.87% | 0.4166 |
| Feature gating | 25.76% | 71.74% | 87.28% | 0.4532 |
| Semantic-only | 27.28% | 72.07% | 87.83% | 0.4648 |
| Chemical-only | 18.91% | 61.09% | 84.24% | 0.3747 |

The ordering is stable across Hit@1/5/10 and MRR. The plan must preserve that
fact rather than select a metric that reverses it. It is also directionally
only: on the repeated stratum the mean paired delta is +4.94 pp with 25.2%
discordance, zero of five seeds reach exact p < 0.05, and a 174-case split has
about 26% power at that effect. See **Power** below.

## Coverage reality

The 359-node graph has 266 exact Epicure matches and 93 without a vector.

- Full-catalog eligibility (source and positive target present): **154/184**
  cases, repeated 147/174, unseen 7/10.
- Complete 21-candidate sampled slates: **0/184**.
- Resolving the 18 plausible identity rows: **+2 cases, +0 full slates**.
- Resolving all 93: 184/184 cases and 184/184 slates, but 75 of the 93 have no
  established Epicure row to bind to.

So the binding constraint is **Epicure vocabulary coverage**, not adjudication.
A reduced catalog is not the original full catalog: removing 93 nodes removes
targets and distractors, changes the denominator, and can inflate Hit@K.

## Design decision (LEAD-owned, 2026-12-07)

ARCHITECT assigned LEAD the feature manifest, the missingness rule, the eligible
cohort and the matched comparison. That is a decision LEAD owns, not a menu for
the HUMAN to arbitrate. The decision:

**Adopt D1 as the pinned eligible-input comparison and run it now. Record D5 as
the powered follow-up. Keep D2 as the contract path. D4 is unnecessary while a
runnable comparison exists.**

Why not a contract run first: the 511-D contract needs a nutrition block that
covers 60/359 nodes from a hand-authored table and a FooDB 206-column manifest
that does not exist. Neither can be manufactured from the current artifacts. D1
is the largest cohort on which every included block is actually present.

Why not D5 first: it answers the same question with power, but it is a new
protocol. Run the cheap pinned comparison first and escalate only if its answer
is inconclusive — which the power table predicts.

Adopted manifest: `semantic: Epicure-Cooc 300-D`, `chemical: FooDB 206-D`,
total width 506. The nutrition block is omitted and declared. Missingness rule:
a node is eligible only if every included block is present; no fill; every edge
touching an excluded node is dropped.

Adopted cohort: 266 nodes, 93 excluded, 1,440 directed substitution edges, 1,137
unique undirected pairs, frozen split. Receipts:
`evidence/l50-eligible-20261207/build_receipt.json` (cohort, SHA-256
`a6113d06…`) and `evidence/l50-eligible-20261207/eligible-comparison.json`
(comparison, SHA-256 `08f4fd76…`).

### D1 — reduced-catalog eligible cohort (ADOPTED, RUN)

- Catalog: the 266 eligible nodes; full-catalog evaluation, 266 candidates per
  case, positive in column 0.
- Cases: 1,440 directed substitution edges split 1,152/144/144; 144 test cases
  (138 repeated, 6 unseen), fixed denominator.
- Label: `REDUCED_CATALOG_NOT_CONTRACT`.
- Reports: Q1 and Q2 on the same cases; unseen reported separately and never
  pooled; explicit statement that the catalog is smaller than the graph.
- Result (2026-12-07): `gated − concat` Hit@1 = −1.81 pp, 0/5 seeds positive,
  0/5 significant. Audit of 406 recomputed checks passes. The gated arm's gate
  collapses onto the chemical block in every seed (0.994–0.997), and the two
  blocks differ 6.9× in row norm before concatenation, so this run is a
  **confounded** comparison of the architecture, not a verdict on gating.
- Honest use: development diagnostic, not a thesis-grade full-catalog result.

### D1b — same cohort, per-block standardised (PREDECLARED FALSIFIER)

- Identical cohort, topology, split seed, model seeds, arms, epochs and
  candidate universe; the only change is z-scoring each block across the 266
  eligible nodes (population statistics, features only, transductive and
  declared in the build receipt).
- Predeclared reading: if the gate stops collapsing and gated improves, the
  unnormalised result was a scale artifact. If the gate still collapses and
  gated still trails concat, the scale explanation is wrong and the negative
  result stands.
- Receipts: `evidence/l50-eligible-standardized-20261207/` — build SHA-256
  `dff34232…`, comparison `589eb03c…`, audit `1ba2696e…`.
- Result (2026-12-07): `gated − concat` Hit@1 = −1.67 pp, 0/5 seeds positive.
  The gate's mean weight is now 0.54/0.46, but per seed it still collapses onto
  one block (0.9925, 0.9812, 0.9925, 0.7108, 0.9887) and which block wins is
  seed-dependent. Standardisation removed the systematic chemical bias, not the
  collapse. The negative result survives; the scale explanation alone is not
  sufficient.
- Post-hoc secondary (not the primary endpoint): at Hit@10 concat beats gated in
  5/5 seeds here and 4/5 unnormalised; mean −7.64 pp, 3/5 nominal exact p<0.05.
  Reported because the direction is consistent, not as a corrected test.
- Honest use: a mechanism check, not a new claim. It shares the same single
  frozen split and the same power limit as D1.

### D2 — semantic representation that covers the graph

- Replace Epicure with an embedding whose vocabulary covers the 359 names, or
  train one on the local recipe/ingredient corpus.
- This is new representation work, not identity cleanup.
- Requires a new projection receipt and a fresh coverage audit before any score.
- Honest use: the only route to a real full-catalog comparison with this graph.

### D3 — graph reduction with a rebuilt split

- Keep only the covered nodes, rebuild the substitution edges and the split.
- Report the new graph hash, edge counts, and denominators.
- Honest use: a different graph; cannot be presented as the original 359-node
  graph.

### D4 — stop at the development diagnostic

- Report the existing sweep as negative/inconclusive for the thesis claim:
  gating beats concat but not semantic-only, on a non-contract graph.
- Close the experiment, not the proposal.
- Honest use: no new run; the thesis records a real negative boundary.

### D5 — 5-fold cross-fitting over all pairs (recorded follow-up)

- Partition all substitution cases into 5 folds; train on four, score the
  held-out fold with the message-passing graph rebuilt so the held-out pairs and
  their reverse directions are absent; pool the held-out paired outcomes.
- Keeps the same arms, feature layout, evaluator and candidate universe; only
  the partition changes.
- Why it matters: at the observed discordance a single 174-case split detects
  only ~10.7 pp, while pooling 1,481 unique undirected pairs detects ~3.7 pp
  (1,832 directed cases give ~3.3 pp, but 351 are reciprocal duplicates). The
  observed effect is ~4.9 pp.
- Limits: pairs share ingredients, so the effective sample size is below the
  nominal count; each fold builds a different graph, so the estimate is pooled
  out-of-fold, not a single frozen test set; folds are not independent of each
  other.
- Honest use: the only design in this graph with power at the observed effect.
  It is a new protocol and must be predeclared, not chosen after seeing a score.

## Fixed across arms (for D1/D2/D3/D5)

| Item | Value |
| --- | --- |
| Backbone | same HGAT classes, hidden width, heads, epochs, optimizer |
| Feature layout | `semantic: [0,W_s]`, `nutritional: [W_s, W_s+5]`, `chemical: [W_s+5, 511]` |
| Seeds | model `20261021`–`20261025`; split seed `20261021` |
| Candidate universe | declared per design; full catalog only if the catalog covers the graph |
| Evaluator | Hit@1/5/10 and MRR, overall and by repeated/unseen |
| Denominators | per arm and per stratum; no pooled number without strata |

## Power (predeclared, not discovered later)

Receipts: `evidence/l50-real-graph-20261206/design-feasibility.json`, SHA-256
`e7f318451dc1edfbc7399079efb944eeb07b9863c15af987d2a57b3db9f8c384`, and
`evidence/l50-eligible-20261207/eligible-power.json`, SHA-256
`1d35e00ed1c714c1a2d1a7274a3cc1477222a6aa9d771e868697632f0a956bd2`.

| Design | Paired cases | Detectable Δ (80% power) | Power at the observed effect |
| --- | ---: | ---: | ---: |
| 359-node graph, frozen split, repeated | 174 | 10.7 pp | 26% at 4.94 pp |
| 359-node graph, D5 pooled, unique pairs | 1,481 | 3.7 pp | 97% at 4.94 pp |
| 359-node graph, D5 pooled, directed | 1,832 | 3.3 pp | 99% at 4.94 pp |
| Eligible cohort, frozen split | 144 | 4.69 pp | 19% at \|−1.81\| pp |
| Eligible cohort, D5 pooled, unique pairs | 1,137 | 1.67 pp | 86% at \|−1.81\| pp |
| Eligible cohort, D5 pooled, directed | 1,440 | 1.48 pp | 93% at \|−1.81\| pp |

The two cohorts have very different discordance: 25.2% on the 359-node graph,
4.03% on the eligible cohort, because the eligible arms almost never rank the
positive first. The eligible-cohort rows therefore use their own observed
discordance, not the 359-node figure.

The directed counts include reciprocal duplicates (351 on the 359-node graph,
303 on the eligible cohort); the unique-pair rows are the conservative ones.
Pairs also share ingredients, so even these detectable differences are lower
bounds.

This is a normal-approximation McNemar power calculation, not exact power. A
design whose detectable difference exceeds the target effect cannot support an
inferential claim; its result is descriptive.

## Primary endpoint

**Hit@1 on the repeated-target stratum, paired by case, for Q1 (`gated` −
`concat`), under the chosen design.**

This is a **repeat-pair diagnostic**. It does not by itself support a general
HGAT improvement claim, because repeated pairs are the easier stratum and the
candidate universe is not the contracted request cohort. Under D1 the detectable
difference is ~11 pp, so a D1 result is descriptive regardless of its sign.

Q2 (`gated` − `semantic_only`) is reported with equal prominence. A Q1 win does
not cancel a Q2 loss.

## Success rule (predeclared, per comparator)

For a comparator `C`, the comparison supports “gating beats C” only if all hold:

1. mean paired Hit@1 delta (`gated` − `C`) is positive;
2. the delta is positive on at least 4 of 5 model seeds;
3. mean MRR delta is positive;
4. the same direction holds on Hit@5 and Hit@10;
5. **the design’s minimum detectable difference at the observed discordance is
   no larger than the measured delta** — otherwise the result is reported as
   descriptive only.

Otherwise the result is **negative or inconclusive** for that comparator, and is
reported that way.

## Falsifier

For either comparator, the claim is falsified if any occurs:

- `gated` ≤ `C` on Hit@1 for 3 or more seeds;
- mean MRR delta ≤ 0;
- the sign reverses between Hit@1 and Hit@5/10;
- the advantage disappears under the chosen design’s coverage rule.

## Missingness rule

No imputation and no zero fill. Under D1/D3, the catalog and cases are restricted
to covered nodes and the reduced denominator is reported. Under D2, all 359 rows
must have a vector from the new representation. Under D5, the same coverage rule
as the chosen catalog applies and is applied identically in every fold. The rule
is chosen before scores are seen; changing it after seeing which rule favors
gating invalidates the comparison.

## Analysis and reporting

- One analysis after the data freeze; no interim peeking.
- Raw per-case ranks and receipts retained.
- Wilson intervals per arm; paired McNemar per seed is descriptive, not a
  cross-seed inferential test.
- Every reported comparison states its design and its minimum detectable
  difference. A difference below that threshold is reported as descriptive.
- Failed cases, training failures and empty strata are reported, not dropped.
- Every delta names its comparator and design.
- A negative result closes the experiment, not the proposal.

## Known threats

| Threat | Handling |
| --- | --- |
| Train and test labels share the MISKG source | state it; do not call the split independent |
| Reduced catalog | label it; never call it full-catalog |
| Single split is underpowered | report the MDE; do not call a 5/5 direction a win |
| D5 pairs share ingredients | state the effective-n caveat; 3.3 pp is a lower bound |
| 10 unseen cases (7 under D1) | report separately; no stable unseen claim |
| USDA table is hand-authored | never present it as source-verified nutrition |
| FooDB 206 columns are a candidate | width matches 511; identity unproven |
| Rights | MISKG/FooDB non-commercial; keep derived artifacts local |

## What is still missing

1. The contract inputs, not a design decision: an approved USDA identity/form/unit
   mapping covering 359 nodes and an approved FooDB 206-column manifest.
2. A frozen copy of this plan with a date and an approver, if the thesis records
   the protocol.
3. Compute authorization for D5, if the eligible comparison is inconclusive.

Until the contract inputs exist, the 511-D contract comparison cannot be run.
The 506-D eligible comparison is runnable today and is the L-01 deliverable.
