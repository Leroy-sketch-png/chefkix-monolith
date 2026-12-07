# Identity check — 93 unmatched Epicure nodes

**Owner of L-01:** LEAD (Oil Boy)  
**Bounded identity check:** not dispatched. The 18 rows are not decisive, so
there is no reason to pull JARVIS or MEMBER into them.  
**Not a MEMBER task.** MEMBER owns product-graph provenance and source
integration. Pulling MEMBER onto these 93 rows would trade product work for a
research cleanup that the evidence below shows is mostly not decisive.

**Ownership (ARCHITECT, 2026-12-07):** Oil Boy owns L-01 end to end — feature
manifest, missingness rule, eligible cohort, matched comparison. JARVIS and
ARCHITECT stay out of `tools/research/l50/`. MEMBER keeps the product graph and
USDA identity mapping; Oil Boy specifies what the model needs from USDA but does
not open a second mapping effort.

**Decision taken by LEAD:** the 93 excluded nodes are handled by a declared
cohort rule, not by an identity backlog. A node is eligible only if both included
blocks are present; the 93 are excluded from the catalog, and every edge touching
them is dropped. The 266-node eligible graph is built and the matched comparison
runs on it. See `EVALUATION_PLAN_CANDIDATE.md` and the receipt
`evidence/l50-eligible-20261207/build_receipt.json`.

**State:** coverage diagnostic complete; no alias applied; eligible comparison
runs on the 266-node cohort

## What the numbers now say

Receipt:
`evidence/l50-real-graph-20261206/identity-decisiveness.json`

| Scenario | Cases with source+positive | Full sampled slates |
| --- | ---: | ---: |
| Current 266 covered nodes | 154/184 (repeated 147/174, unseen 7/10) | 0/184 |
| Resolve all 18 plausible rows | 156/184 (repeated 149/174, unseen 7/10) | 0/184 |
| Resolve all 93 | 184/184 | 184/184 |

The 18 rows that have a candidate Epicure name are **not decisive**:

- only `processed cheese` and `cherimoya` add one eligible case each;
- the other 16 add **zero** eligible cases and **zero** full slates;
- even binding all 18 leaves the sampled diagnostic at 0/184 full slates.

The 75 rows without an established Epicure name are where the coverage is, but
they are mostly absent from the Epicure vocabulary itself. That is not an
adjudication gap; it is a vocabulary-coverage gap. No amount of review can bind
a row that does not exist.

## Why this changed the request

The earlier packet treated the 93 as an identity-resolution backlog. The
decisiveness check shows the correct framing:

1. **Binding the 18 is cheap but buys almost nothing.** It recovers 2 cases and
   no complete sampled slate.
2. **The 75 are the real gap, and most cannot be bound to Epicure at all.**
   Examples of decisive-but-absent names: green onion, cooking oil, triticale,
   red/yellow/orange/green bell pepper, angelica, pepper, popcorn, potato chip,
   white bread, meatball.
3. **A reduced catalog is not the original full catalog.** Dropping the 93 nodes
   removes both possible targets and distractors. Any run on a 266-node catalog
   must be labeled `REDUCED_CATALOG_NOT_CONTRACT`, with its own denominator.

## If a binding is ever wanted

The exact, bounded job on the 18 `epicure_name_exact_cosine_below_one` rows is:

- report which can be bound with source evidence (FDC ID, FlavorDB ID, or dated
  human adjudication);
- report how many eligible cases that recovers per stratum;
- do **not** chase the 75 absent rows;
- do **not** propose zero-fill, fuzzy match, or silent drop.

Ceiling from the current evidence: +2 cases, +0 complete slates on the 359-node
catalog. That is not enough to justify an owner handoff now.

## What LEAD did instead

Built the eligible cohort under a declared rule and ran the matched comparison:

- 266 nodes eligible, 93 excluded, no fill;
- 1,440 directed substitution edges, 1,137 unique undirected pairs;
- 506-D features: Epicure-Cooc 300 + FooDB 206; nutrition omitted and declared;
- receipt: `evidence/l50-eligible-20261207/build_receipt.json`;
- comparison: `evidence/l50-eligible-20261207/eligible-comparison.json`.

The 266-node cohort is labeled `REDUCED_CATALOG_NOT_CONTRACT`; it is not the
original full catalog and does not support a 511-D contract claim.

## What the run found

- `gated − concat` Hit@1 = **−1.81 pp**, 0/5 seeds positive, 0/5 significant.
- The gated arm's gate collapses onto the chemical block in all five seeds
  (0.994–0.997); the two blocks differ 6.9× in row norm before concatenation.
- So the comparison is confounded, not a verdict on gating. The falsifier is the
  same graph with per-block z-scoring, predeclared as D1b.
- D1b ran: gate no longer systematically chemical (mean 0.54/0.46) but still
  collapses per seed, and `gated − concat` stays negative (−1.67 pp, 0/5 seeds
  positive). The negative result survives standardisation.
- Full numbers, the 406-check audits and the power table are in `README.md`.

## Inputs

| Input | SHA-256 |
| --- | --- |
| `substitution_pairs.json` | `362b2ef5ae20597a9a326ce8754e2a05e20b806d775b8358a0280e4d1c349a45` |
| `ingredient_to_flavordb.json` | `300946aaf02bddc0b9f4e0c8f4cfbcadc7fb8cd1fd1137a2bc4846e210a702d7` |
| identity request | `69e8a71eccbe823ca886658e7f66008e8b6cb01409b88a502c89bec1bd29a0cd` |
| decisiveness receipt | see file; hash recorded in README |

## Visibility note

This artifact stays local (untracked). It is LEAD's evidence, not a delegation.
If the study protocol is ever published, the same evidence must be shared with
the receipt hashes above.
