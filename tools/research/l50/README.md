# L50: matched arm comparison harness

## Purpose

`BACKLOG_LEAD.md` asks for one comparison: HGAT with feature-adaptive gating
against ordinary concatenation, on the same approved inputs, seeds, split,
candidate universe and evaluator. This package is that comparison harness.

It is now a **measurement harness**, not only preparation. On the declared
eligible cohort it produces a real, reproducible, audited result. Every receipt
still says `claim_eligible: false`, because the cohort is not the contracted
graph, the labels come from one source, and the catalog is 266 of 359 nodes.

## What it refuses

The harness fails closed in six places:

| Refusal | Reason code | Why |
| --- | --- | --- |
| Ingredient feature width is not the width the model class hardcodes | `feature_width_mismatch` | Padding or truncating the input silently changes the architecture, so the arms would no longer be the arms under comparison. |
| Feature matrix contains NaN or infinity | `non_finite_node_features` | Missing features need a declared missingness/cohort policy; the harness refuses to impute or let NaNs turn every score into a silent failure. |
| No `ingredient\|substitutes\|ingredient` edge type | `substitution_edge_missing` | The case cohort is defined by those edges. |
| Fewer than three usable edges, or an empty test split | `too_few_edges`, `empty_test_split` | A comparison with no test case is not a comparison. |
| Full-catalog case×node matrix exceeds the memory guard | `full_catalog_matrix_too_large` | Refuses before allocation rather than risking a silent OOM or switching to sampled negatives. |
| `research.hgat_model` is not importable | `model_module_unavailable` | The arms must be the class the proposal names, not a local reimplementation. |

A failure inside one evaluation case is **not** an exception. It scores zero
and stays in the denominator. `failures` reports how many.

## Predeclared strata

Chosen before scoring, never after:

- `repeated` — the test case's target ingredient appears as a training target.
- `unseen` — the test case's target ingredient never appears in training.

Both are always reported. Neither is dropped. Overall metrics use the full
test case count as the denominator.

## Usage

From this Windows workspace, inventory uses the separate AI-service checkout:

```powershell
python -m tools.research.l50.inventory_arms `
  --ai-service-root "D:\code\chefkix\chefkix-ai-service" `
  --workspace-root "D:\code\chefkix" `
  --json-out evidence/lead-l50-arm-inventory-20261206.json
```

The eligible cohort pipeline is the runnable L-01 deliverable. It refuses to
fill, interpolate or drop silently; the missingness rule is declared in the
receipt.

```powershell
$env:CHEFKIX_AI_SERVICE_SRC = "D:\code\chefkix\chefkix-ai-service\src"
python -m tools.research.l50.build_eligible_graph `
  --graph evidence/l50-real-graph-20261206/graph.pt `
  --names evidence/l50-real-graph-20261206/names.json `
  --semantic-features evidence/l50-real-graph-20261206/epicure-cooc-projection/semantic_features.npy `
  --semantic-present evidence/l50-real-graph-20261206/epicure-cooc-projection/semantic_present.npy `
  --chemical-features evidence/l50-real-graph-20261206/foodb-206-projection/chemical_features.npy `
  --chemical-present evidence/l50-real-graph-20261206/foodb-206-projection/chemical_present.npy `
  --identity-request evidence/l50-real-graph-20261206/epicure-cooc-projection/identity_resolution_request.json `
  --out-dir evidence/l50-eligible-20261207
  # add --standardize-blocks for the D1b falsifier cohort

python -m tools.research.l50.run_eligible_comparison `
  --graph evidence/l50-eligible-20261207/graph.pt `
  --feature-layout evidence/l50-eligible-20261207/build_receipt.json `
  --epochs 30 --candidate-mode full_catalog --ablations `
  --json-out evidence/l50-eligible-20261207/eligible-comparison.json

python -m tools.research.l50.audit_eligible_receipt `
  --comparison evidence/l50-eligible-20261207/eligible-comparison.json `
  --build-receipt evidence/l50-eligible-20261207/build_receipt.json `
  --json-out evidence/l50-eligible-20261207/audit-eligible-comparison.json

python -m tools.research.l50.plan_eligible_power `
  --comparison evidence/l50-eligible-20261207/eligible-comparison.json `
  --build-receipt evidence/l50-eligible-20261207/build_receipt.json `
  --json-out evidence/l50-eligible-20261207/eligible-power.json

python -m tools.research.l50.compare_conditions `
  --unnormalized evidence/l50-eligible-20261207/eligible-comparison.json `
  --standardized evidence/l50-eligible-standardized-20261207/eligible-comparison.json `
  --json-out evidence/l50-eligible-standardized-20261207/condition-comparison.json
```

For a contracted graph once one exists, the generic harness is:

```powershell
$env:CHEFKIX_AI_SERVICE_SRC = "D:\code\chefkix\chefkix-ai-service\src"
python -m tools.research.l50.arm_comparison `
  --graph <approved-graph.pt> `
  --feature-layout <approved-feature-manifest.json> `
  --candidate-mode full_catalog `
  --data-provenance measured `
  --ablations `
  --json-out <receipt.json>
```

Tests:

```bash
CHEFKIX_AI_SERVICE_SRC=../chefkix-ai-service/src python -m pytest tools/research/l50 -q
```

Feature preparation and audit (candidate artifacts only; no score):

```powershell
python -m tools.research.l50.project_usda_5d `
  --source-script D:\code\chefkix\personal\projects\chefkix\kaggle_deploy_sag\chefkix_hgat_sag.py `
  --graph-names evidence/l50-real-graph-20261206/names.json `
  --out-dir evidence/l50-real-graph-20261206/usda-5d-projection

python -m tools.research.l50.audit_usda_table_provenance `
  --source-script D:\code\chefkix\personal\projects\chefkix\kaggle_deploy_sag\chefkix_hgat_sag.py `
  --fdc-dir D:\code\chefkix\personal\projects\chefkix\usda_fdc\source\sr_legacy_2018_04\FoodData_Central_sr_legacy_food_csv_2018-04 `
  --out evidence/l50-real-graph-20261206/usda-5d-projection/provenance_audit.json

python -m tools.research.l50.identity_resolution_request `
  --graph-names evidence/l50-real-graph-20261206/names.json `
  --substitution-pairs D:\code\chefkix\personal\projects\chefkix\miskg_hf\substitution_pairs.json `
  --flavordb-crosswalk D:\code\chefkix\personal\projects\chefkix\miskg_hf\ingredient_to_flavordb.json `
  --epicure-vocab D:\chefkix-inputs\epicure-cooc-03edd311\vocab.json `
  --out evidence/l50-real-graph-20261206/epicure-cooc-projection/identity_resolution_request.json

python -m tools.research.l50.identity_decisiveness `
  --graph evidence/l50-real-graph-20261206/graph.pt `
  --build-receipt evidence/l50-real-graph-20261206/build_receipt.json `
  --names evidence/l50-real-graph-20261206/names.json `
  --semantic-present evidence/l50-real-graph-20261206/epicure-cooc-projection/semantic_present.npy `
  --identity-request evidence/l50-real-graph-20261206/epicure-cooc-projection/identity_resolution_request.json `
  --out evidence/l50-real-graph-20261206/identity-decisiveness.json

python -m tools.research.l50.design_feasibility `
  --sweep evidence/l50-real-graph-20261206/seed-sweep.json `
  --coverage evidence/l50-real-graph-20261206/feature-coverage.json `
  --decisiveness evidence/l50-real-graph-20261206/identity-decisiveness.json `
  --graph evidence/l50-real-graph-20261206/graph.pt `
  --build-receipt evidence/l50-real-graph-20261206/build_receipt.json `
  --out evidence/l50-real-graph-20261206/design-feasibility.json
```

Tests that need the real model class skip when the sibling checkout is not
reachable; the guard, split, strata, candidate-universe and feature-uniformity
tests always run.

## Current state of the arms (2026-12-06)

`python -m tools.research.l50.inventory_arms` reports `ARMS_UNAVAILABLE` with
seven blockers, each reproducible from bytes on disk. The receipt is
`evidence/lead-l50-arm-inventory-20261206.json`.

Three distinct artifacts are involved, and conflating them is the trap:

| Artifact | Architecture | Width | State |
| --- | --- | --- | --- |
| `models/hgat_weights.pt` (deployed) | HANConv (`ingredient_lin`, `recipe_lin`, `han1`, `han2`, `edge_predictor`) | lazy, 560 | loads and forwards, but see below |
| `src/research/hgat_model.py` (comparison arms) | HGTConv (`input_proj`, `conv1`, `conv2`, `scorer`) | hardcoded 511 | no trained checkpoint |
| `models/substitution_subgraph.pt` (graph) | 195,600 ingredients, 7,247 substitution edges, 191,814 isolated nodes | 560 | single source, no recipe nodes, no ingredient names |

### The blockers, in the order they actually block

1. `feature_matrix_is_uniform_noise` — **the decisive one.** The ingredient
   feature matrix is 195,600 × 560 float32 values with, per column, mean in
   `[0.49793, 0.50231]`, standard deviation in `[0.28777, 0.28968]`, no exact
   zeros, and a 20-bin histogram within 0.41% of flat. Uniform[0,1) has mean
   0.5 and standard deviation 1/√12 = 0.28868. Every column is the same
   distribution, so no column carries a distinct signal. The only
   feature-producing code in the knowledge-graph checkout,
   `download_features.py`, is a stub: all three loaders are documented as
   mocks and return `np.random.rand(n)`. No `processed_data/` directory exists
   anywhere in the workspace.
2. `graph_has_no_ingredient_identifiers` — the graph stores only `x` and
   `edge_index`. There is no name, id or vocabulary array, so a node index
   cannot be mapped back to a food. The artifact cannot be inspected by hand.
3. `features_do_not_reach_embeddings` — perturbing the features of isolated
   nodes with N(0,1) noise changes their embedding by exactly `0.0`. The
   class has no residual path from input to output, so a node with no incident
   edges receives an empty aggregation and its embedding is the layer bias,
   independent of its features.
4. `embedding_collapse:unique=1145/195600:modal_share=0.9886` — a consequence
   of 3: 191,814 nodes (98.06%) have no edge at all and share one embedding.
   Only 3,786 ingredients can be scored. Zero recorded edges have both
   endpoints in the modal group.
5. `signal_layout_mismatch:graph=560:builder=560:gated_model=511` — moot
   until 1 is fixed, but recorded: `build_heterodata.py` documents Epicure 300
   + FooDB 256 + USDA 4; `download_features.py` stacks USDA 4 + FooDB 256 +
   Epicure 300; `src/research/hgat_model.py` slices 300 + 5 + 206. Three
   orders, three widths, no data that could arbitrate between them.
6. `weights_only_load_failed` — `src/ml_loader.py` calls
   `torch.load(..., weights_only=True)`. The checkpoint stores a lazy
   `recipe_lin.weight`, so that exact call raises `UnpicklingError`. With
   `safe_globals([UninitializedParameter, UninitializedBuffer])` the same call
   succeeds, `load_state_dict` reports no missing or unexpected keys, and the
   forward pass runs. A one-line serving fix, not a missing model.
7. `contracted_multisource_graph_absent` — no single artifact declares the
   proposal's multi-source graph, so both arms have no shared candidate
   universe to be compared on.

The production loader hides 6: `MLLoader.load_hgat_model()` catches the
exception and returns `(None, None)`, so the graph route reports
"unavailable" rather than a load failure.

## What would make this a benchmark

In this order. Only the first is upstream of everything else:

1. Build the ingredient features from real sources (USDA FDC, FooDB, and
   whichever semantic embedding the contract names). Until a column has a
   measured distribution, no layout, width or gating comparison means
   anything.
2. Keep ingredient identifiers in the graph artifact so nodes can be audited.
3. Give the arm a path from features to output for nodes without edges, or
   restrict the evaluation cohort to nodes that have edges and say so.
4. Freeze the signal layout to match the features that were actually built.
5. Load the deployed checkpoint through the serving path (allowlist the lazy
   parameter classes).
6. One serialized multi-source graph that both arms share.
7. An approved case cohort with labels independent of the edges used for
   training, frozen before test scoring.

Until then the harness runs, refuses, and says why. That refusal is the
deliverable.

## Local-input exploratory run (2026-12-06)

To unblock the comparison code without opening the official Recipe1MSubs test
partition, a small graph was built from the local development-source intersection.
This does not mean every source's rights were verified or cleared:

| Role | Source | Use |
| --- | --- | --- |
| Substitution labels | Local MISKG `substitution_pairs.json` (80,044 source rows; SHA-256 `362b2f…`) | 1,832 deduplicated directed pairs whose endpoints both have a FooDB fingerprint |
| Chemical block | Official FooDB 1.0 fingerprint artifact (975 foods × 255 binary compound-presence dimensions; SHA-256 `e4940b…`) | 255-dimensional measured compound-presence vector |
| Semantic block | FlavorGraph 2019 ingredient co-occurrence edges (SHA-256 `8e1e03…`) | 64-dimensional deterministic spectral embedding over the 359-node intersection |

The resulting graph has 359 named ingredient nodes, 1,832 substitution edges,
1,126 directed co-occurrence records and 319 features per ingredient. The graph
and names artifacts were independently rebuilt twice and matched byte-for-byte:

- Graph SHA-256: `5ac1deed3ac1ae1241fbd832d4c7558ab8ccc097145d8127873c8563da9709e9`
- Name-map SHA-256: `d5ad64273eb9f487b07ba463672223c999a5f721cf8666d65c7ed161fb898d6c`

The split is a random edge holdout from this local MISKG-derived graph, **not**
the official Recipe1MSubs validation or test split. In the fixed split there
are 1,465 train, 183 validation and 184 held-out edges; the message-passing
substitution graph contains only 1,349 train edges after removing every
validation/held-out pair and its reverse direction. Thus the held-out
substitution labels are not visible through that relation. The unseen stratum
has only 10 held-out cases; the other 174 are repeated. The official
Recipe1MSubs test labels were not loaded by these runs.

Five model-initialization seeds (`20261021`–`20261025`) used exactly the same
graph, edge split and 21-candidate sampled-negative universe per case. The
full seed-sweep receipt was independently rerun and matched byte-for-byte
(SHA-256 `02885f8fc5515ac02424ee2526feda9ac838b14542937958ca8f654d6067d934`).
Results (Hit@1; **development diagnostic only**):

| Arm | Mean | Across-seed SD | Range |
| --- | ---: | ---: | ---: |
| Concatenation | 21.09% | 3.63 pp | 17.39–25.54% |
| Feature gating | 25.76% | 2.09 pp | 23.37–28.26% |
| Semantic-only concatenation | 27.28% | 1.78 pp | 25.54–29.35% |
| Chemical-only concatenation | 18.91% | 2.19 pp | 16.85–21.20% |

**Naming caution:** “semantic-only” in this table means only the 64-D FlavorGraph
ingredient-ingredient spectral block from the earlier exploratory graph. It is
not Epicure-Core or Epicure-Cooc; their projected features were not used in the
five-seed sweep.

Paired differences are directional, and the design is too small to resolve them.
Gating beat concatenation on all five seeds by a mean 4.94 percentage points on
the repeated stratum, but it beat semantic-only on just one of five seeds (mean
−1.61 pp). Learned mean gates also varied by seed: semantic weight ranged from
0.0 to 1.0. The strongest reading is **not** “gating wins”; it is that the
chemical block does not improve this diagnostic and the gated model usually
approaches the semantic-only arm by suppressing chemistry.

Exact two-sided McNemar on the repeated stratum, per seed (Hit@1):

| Seed | Gated-only hits | Concat-only hits | Δ Hit@1 | Discordance | Exact p |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20261021 | 29 | 20 | +5.17 pp | 0.282 | 0.253 |
| 20261022 | 30 | 18 | +6.90 pp | 0.276 | 0.111 |
| 20261023 | 22 | 14 | +4.60 pp | 0.207 | 0.243 |
| 20261024 | 25 | 14 | +6.32 pp | 0.224 | 0.108 |
| 20261025 | 25 | 22 | +1.72 pp | 0.270 | 0.771 |

**Zero of five seeds reach p < 0.05, and that is a property of the sample size,
not of the effect direction.** At the observed 25.2% discordance, a single
174-case repeated split has 80% power only for differences of about **10.7 pp**
or larger; at the observed 4.94 pp it has about **26%** power. Every single-split
design in this graph — 174, 154 or 147 paired cases — sits in the same 11–13 pp
detectable range. The result is therefore reported as a direction with no
inferential claim. Receipt:
`evidence/l50-real-graph-20261206/design-feasibility.json`, SHA-256
`e7f318451dc1edfbc7399079efb944eeb07b9863c15af987d2a57b3db9f8c384`.

The one design that clears the bar is cross-fitting: pooling out-of-fold paired
predictions over the graph's substitution cases lowers the detectable difference
to about **3.7 pp** (1,481 unique undirected pairs) and gives about **97%** power
at the observed delta. Counting all 1,832 directed cases gives 3.3 pp and 99%,
but 351 of those are reciprocal duplicates, so the unique-pair figure is the
conservative one. That is a **proposal** (`D5` in the candidate plan), not a run.
Pairs still share ingredients, so the effective sample size is below nominal and
3.7 pp remains a lower bound.

A derived view of the same per-case ranks adds Hit@5, Hit@10 and MRR without
retraining: `evidence/l50-real-graph-20261206/seed-sweep-summary.json`, SHA-256
`fbc6d54521ea77f88378b82bb1c5cbaa246e25a4bcedb5eb43e57f8125f47ac9`. It is a
view of the existing sweep, not new evidence.

| Arm | Hit@1 | Hit@5 | Hit@10 | MRR |
| --- | ---: | ---: | ---: | ---: |
| Concatenation | 21.09% | 67.39% | 85.87% | 0.4166 |
| Feature gating | 25.76% | 71.74% | 87.28% | 0.4532 |
| Semantic-only | 27.28% | 72.07% | 87.83% | 0.4648 |
| Chemical-only | 18.91% | 61.09% | 84.24% | 0.3747 |

Gating also beats concatenation on Hit@5 (+4.35 pp), Hit@10 (+1.41 pp) and MRR
(+0.0367), and still trails semantic-only on all four cuts (−0.33 pp, −0.54 pp,
−0.0115). The ordering does not depend on the metric choice. Power, however,
does depend on design: see below.

### Design choice after the coverage and power checks

Two checks closed the two open branches:

1. **Identity resolution is not decisive.** Receipt
   `evidence/l50-real-graph-20261206/identity-decisiveness.json`, SHA-256
   `681d237cb5d932877678258271d974c60612a4d5e2b0284b24b3986a8f125b9f`.
   Resolving all 18 plausible rows adds **2 eligible cases and 0 complete
   sampled slates**. Resolving all 93 is the only way to 184/184, but 75 of the
   93 have no established Epicure row to bind to — that is a vocabulary gap, not
   an adjudication gap. Chasing the 18 is a bounded JARVIS job with a ceiling of
   +2 cases; chasing the 75 is not a research task at all.
2. **The single split cannot resolve the effect it targets.** At 174 paired
   repeated cases and 25.2% discordance, the minimum detectable difference is
   10.7 pp; the measured gated-minus-concat delta is 4.94 pp.

ARCHITECT's ownership ruling (2026-12-07) is that **LEAD owns the L-01 decision
and the input gap**, JARVIS may take the bounded 18-row identity check, Oil Boy
owns the comparison, and **MEMBER stays on product graph integration** — the
Epicure binding is not MEMBER's deliverable. No backlog rewrite is needed.

### Decision and first runnable comparison (2026-12-07)

ARCHITECT ruled that **LEAD owns the L-01 decision**, the feature manifest, the
missingness rule, the eligible cohort and the matched comparison. Presenting
D1/D2/D4/D5 as a menu for the HUMAN was the wrong move. The decision is LEAD's
and it is taken:

- **Adopt the two-block eligible cohort and run it now.** `Epicure-Cooc 300-D +
  FooDB 206-D = 506-D`; nutrition omitted and declared. A node is eligible only
  when every included block is present; no fill; every edge touching an excluded
  node is dropped.
- **D5 cross-fitting is the recorded follow-up**, not the first run: it adds
  power but measures whatever inputs it is given.
- **D2 remains the route to the contracted full catalog.** D4 is unnecessary
  while a runnable comparison exists.

Cohort receipt `evidence/l50-eligible-20261207/build_receipt.json` (SHA-256
`a6113d068f767dd92128237ef3a1376352d97bc90597c807531548f668b2eb74`): 266
eligible nodes, 93 excluded, 1,440 directed substitution cases, 1,137 unique
undirected pairs, graph SHA-256 `8ae6e7a9…`.

#### What the first run measured

`evidence/l50-eligible-20261207/eligible-comparison.json` (SHA-256
`08f4fd76a1ffd8e2a7db689e01e57748ebbf1bdcbf3b43932e1c3a8cc8f1c349`): 5 model
seeds, one frozen split (1,152 train / 144 validation / 144 test; 138 repeated,
6 unseen), full-catalog candidate universe (266 candidates per case).

| Arm | Hit@1 | Hit@5 | Hit@10 | MRR | final train loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| concat | 2.92% | 10.56% | 22.08% | 0.0927 | 1.979 |
| gated | 1.11% | 10.14% | 18.06% | 0.0751 | 1.107 |
| semantic_only | 1.94% | 9.86% | 18.19% | 0.0786 | 1.051 |
| chemical_only | 1.53% | 10.42% | 16.94% | 0.0733 | 2.099 |

`gated − concat` on Hit@1 = **−1.81 pp**; 0/5 seeds positive, 0/5 seeds
significant. Chance Hit@1 is 0.38% and chance Hit@10 is 3.8%, so every arm
learns something; top-1 stays weak.

A 406-check audit recomputes every published number from the stored per-case
ranks: `audit-eligible-comparison.json` (SHA-256 `859c8992…`), 0 failures.

#### Why the gated arm lost, as far as this receipt can show

1. **The gate collapses onto the chemical block in every seed.** Mean chemical
   weight per seed: 0.9960, 0.9959, 0.9942, 0.9962, 0.9973 — semantic gets
   0.3–0.6%. "Gated" is not a balanced fusion here; it is a chemical-dominant
   model.
2. **The two blocks are not on the same scale before concatenation.** Chemical
   row L2 norm 11.59 vs semantic 1.69; mean per-column SD 0.43 vs 0.09. The
   cohort build applies no normalisation.
3. **Lower training loss, worse test score.** gated and semantic_only fit
   training much harder (1.11 / 1.05) than concat (1.98) and score lower on
   test. Initial loss is ln(21) = 3.04.

So the honest reading is narrower than "gating does not help": on unnormalised
blocks the gate selects the high-variance block and the fusion loses to plain
concatenation. That is a confounded comparison of the architecture. The
falsifier ran on 2026-12-07: the same graph with per-block z-scoring.

#### Falsifier result: per-block standardisation (D1b)

Receipts `evidence/l50-eligible-standardized-20261207/`: build SHA-256
`dff34232…`, comparison SHA-256 `589eb03c…`, audit SHA-256 `1ba2696e…`. Same
cohort, topology, split seed, model seeds, arms, epochs and candidate universe;
the only change is z-scoring each block over the 266 eligible nodes.

| Arm | Hit@1 | Hit@5 | Hit@10 | MRR | final train loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| concat | 3.47% | 13.06% | 25.97% | 0.1029 | 1.520 |
| gated | 1.81% | 8.89% | 18.33% | 0.0751 | 1.634 |
| semantic_only | 1.67% | 9.44% | 19.86% | 0.0795 | 1.091 |
| chemical_only | 1.25% | 8.19% | 14.86% | 0.0678 | 2.018 |

`gated − concat` on Hit@1 is **−1.67 pp**, still 0/5 seeds positive. concat
improved on every cut (Hit@10 22.08% → 25.97%). gated moved unevenly: Hit@1
1.11% → 1.81%, Hit@10 18.06% → 18.33%, but Hit@5 10.14% → 8.89% and MRR
0.0751 → 0.0751. Standardisation helped concat more than it helped gated.

The gate no longer favours the chemical block systematically — mean weights
0.5406 / 0.4594 — but it **still collapses per seed**: 0.9925, 0.9812, 0.9925,
0.7108, 0.9887 on a single block, and which block wins now depends on the seed
(three semantic-dominant, one chemical-dominant, one mixed). Standardisation
removed the *bias*, not the *collapse*.

**Secondary, post-hoc, not the predeclared primary endpoint:** at Hit@10 concat
beats gated in 5/5 seeds here (and 4/5 on the unnormalised inputs), a −7.64 pp
mean delta with 3/5 nominal exact McNemar p < 0.05. This is post-hoc and
uncorrected across 3 cut-offs × 5 seeds × 2 conditions; it is reported because
the direction is consistent, not because a nominal p-value is a test.

**Verdict:** scale was a real confounder and is now removed. The negative result
survives. "Gating adds no benefit in this pinned configuration" is supported;
"gating is worse in general" is not.

#### Evaluation-design sensitivity (2×2: feature set × candidate width)

`evidence/l50-real-graph-20261206/seed-sweep-fullcatalog.json` runs the exact
same 359-node spectral 319-D graph, 5 seeds, and 184 test cases as the 21-way
development sweep, changing only `candidate_mode` to `full_catalog` (359
candidates per case):

| Graph / Features | Evaluator | `gated` Hit@1 | `concat` Hit@1 | `semantic_only` | `chemical_only` | `gated − concat` (seeds > 0) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 359 / spectral 319-D | 21-way sampled | 25.76% | 21.09% | — | — | +4.67 pp (5/5) |
| 359 / spectral 319-D | 359-way full catalog | 1.30% | 2.28% | 2.07% | 1.63% | −0.98 pp (1/5) |
| 266 / Epicure 506-D (unnorm) | 266-way full catalog | 1.11% | 2.92% | 1.94% | 1.53% | −1.81 pp (0/5) |
| 266 / Epicure 506-D (z-scored) | 266-way full catalog | 1.81% | 3.47% | 1.67% | 1.25% | −1.67 pp (0/5) |

In the 359-node full-catalog run, `gated` reaches 9.78% Hit@5 / 20.11% Hit@10
(MRR 0.0754) vs `concat` 8.37% / 16.30% (MRR 0.0722) and `semantic_only`
10.87% / 22.07% (MRR 0.0859). At the primary Hit@1 endpoint under the
full-catalog evaluator, `gated` never outperforms `concat` on either feature set.

The mechanism is visible in the gate definition itself: the gate is a softmax
over bilinear scores `q · k_block / temperature`, where `q` is a projection of
the full 506-D vector and `temperature` is a learned scalar. Nothing in the
objective rewards using both blocks, so the low-loss equilibrium is to commit to
one block per node. Scaling decides *which* block dominates when the input
norm is left free; the seed decides it when the norm is equalised.

#### Power on this cohort

`eligible-power.json` (SHA-256
`1d35e00ed1c714c1a2d1a7274a3cc1477222a6aa9d771e868697632f0a956bd2`), planning
arithmetic from the observed 144-case split (discordance 4.03%, delta −1.81 pp):

| Design | n | Detectable Δ | Power at the observed delta |
| --- | ---: | ---: | ---: |
| frozen single split | 144 | 4.69 pp | 19% |
| D5 cross-fitting, directed cases | 1,440 | 1.48 pp | 93% |
| D5 cross-fitting, unique pairs | 1,137 | 1.67 pp | 86% |

The eligible cohort's discordance (4.0%) is far below the 359-node graph's
(25.2%) because both arms almost never put the positive first. A powered design
here would measure a near-zero difference precisely — a reason to fix the
inputs first, not to spend the power yet.

### Evidence boundary and rights

This is reproducible local measurement (E2) only within the stated development
graph and sampled-negative evaluator. Its absolute Hit@K is not comparable to
the official full-catalog Recipe1MSubs metrics or the frozen protocol. The
labels come from MISKG, the candidate set is sampled rather than the contracted
request cohort, the unseen denominator is 10, and the graph is not the six-source
contract graph. The official MISKG repository declares CC BY-NC 4.0 and explicitly permits
attributed non-commercial research/education. The local payload SHA-256 matches
the `substitution_pairs.json` LFS object in Hugging Face `Rajarshi-Roy-research/MISKG`
revision `14004f161f904d04f040bc80617a8f0039e469fb`. Its mirror README attributes
that dataset to the original MISKG GitHub project; the mirror-to-original-release
payload identity is still only source-claimed. Commercial use is prohibited; keep derived outputs local for this run and cite
the creators/license. FooDB is also CC BY-NC 4.0, and the native package's own
publication/redistribution boundary is narrower. Keep these receipts and derived artifacts local; do
not redistribute or present them as contract acceptance.

The official Recipe1MSubs payload audit separately records the exact payload
rights and underlying comment rights as unresolved. No Recipe1MSubs model
training or official validation/test scoring was performed here. The next
contract-grade run therefore still depends on explicit source/use authorization,
a contract-aligned graph and cohort, the full candidate universe, and an
independent eligible evaluation. This run advances the comparison harness and
exposes the actual signal behavior; **it does not establish a win**.

Receipts:

- `evidence/l50-real-graph-20261206/build_receipt.json`
- `evidence/l50-real-graph-20261206/comparison_receipt.json`
- `evidence/l50-real-graph-20261206/seed-sweep.json`
- `evidence/lead-l50-arm-inventory-20261206.json`

## Next eligible comparison: exact missing input package

Current evidence says: stop resweeping this one split. The next useful result
must preserve three arms—ordinary concatenation, feature gating, and
semantic-only—and move to a contract-aligned, rights-cleared development
cohort. The fixed local inventory shows why no such run can be made from
current files:

| Needed input | Current local state | Minimum artifact to unblock |
| --- | --- | --- |
| Semantic ingredient features | Two pinned Epicure 300-D siblings are downloaded: `core` (blended FlavorDB compound + ingredient co-occurrence walks) and `cooc` (recipe-context NPMI walks only). Each matches 266/359 graph names; 93 remain missing. | Freeze which representation the model contract means. Keep the 93 unmatched rows explicit; do not zero-fill or silently drop them. |
| Nutritional features | The only local table is a 119-row hand-authored literal documented as `[calories, fat, carbs, protein, fiber]` per 100 g with scale `[1000,100,100,100,60]`; it matches 60/359 graph nodes, has no FDC IDs or per-row source, and its historical lookup returns zeros for absent names. A value-fingerprint audit recovered 20/119 likely FDC sources, but 3 rows match multiple foods and 70 have no exact lexical candidate. | A member-owned FDC mapping with ingredient/form identity, FDC ID, nutrient IDs, values/units per 100 g, missingness, and source/transform hashes. No hand-entered values, no zero fill. |
| Chemical features | Candidate projection built: all 206 native compound IDs match IDs in the official 255-D fingerprint artifact; raw binary features now exist as 359×206. This is a set-ID match, not proof this is the model's original feature map. | Review the candidate column map against the model/data contract before scoring; do not treat width equality as authority. |
| Shared node identity | The deployed 195,600-node graph stores only features/edges; the development graph's names map is local and narrow. | One row-indexed ID map covering every feature and edge artifact; preserve raw and normalized names and ambiguous/unmatched states. |
| Evaluation cohort | Current run uses 1,832 MISKG pairs and sampled negatives; local SHA matches the pinned HF mirror object at `14004f16…`, and the official MISKG license permits attributed non-commercial research. Mirror-to-original release lineage remains source-claimed; Recipe1MSubs payload/comment and derived-model rights remain unresolved. | A source-pinned development cohort with train/validation labels, exact split provenance and held-out edges excluded from message passing; stay within attributed non-commercial terms. |
| Frozen feature contract | Current sources disagree: model 511 = 300+5+206; stub/builder path is 560, with the builder's documented order disagreeing with its stub's order. | One signed feature manifest binding block order, widths, transformations, source hashes and missingness; model and graph must match it exactly. |

### Candidate feature artifacts (not yet a complete model input)

- Epicure-Core blended projection: `evidence/l50-real-graph-20261206/epicure-projection/projection_receipt.json`, SHA-256 `8a282b8a9db4e022c5e007beb2ab39089c283398a90140e48f3fd2dd6e45af03`. It includes FlavorDB compound-walk signal as well as ingredient co-occurrence.
- Epicure-Cooc context-only projection: `evidence/l50-real-graph-20261206/epicure-cooc-projection/projection_receipt.json`, SHA-256 `22b1882d1934086b53abf1ccaebd514ec2ade4cdccc00ffea2817d6dc22706f6`. It uses ingredient-ingredient NPMI recipe-context walks only; it is the cleaner chemistry-distinct baseline candidate.
- Both map 266/359 rows; the same 93 remain NaN. No model used either projection.
- FooDB chemical candidate: `evidence/l50-real-graph-20261206/foodb-206-projection/projection_receipt.json`, SHA-256 `b0d4998551f79343e2fc290ae4ccbb35508928cac1f2a00f1614cf2d77b5b4a8`. It has 359/359 fingerprint rows and 206 ID-matched columns, but the model-column selection still needs confirmation.
- USDA nutrition candidate: `evidence/l50-real-graph-20261206/usda-5d-projection/projection_receipt.json`, SHA-256 `1af18164e8b7a3b2268a18fc5d5e84dcf4b9d1e298a0ad6420a23c73683b73cc`. It projects a 119-row **hand-authored** table onto 60/359 graph nodes; the remaining 299 are NaN with a false mask. The table has no FDC IDs, no per-row source, and no verified per-100 g basis. The historical lookup returned zeros for absent names; this projection does not.
- No complete nutrition contract exists yet; therefore no model input matrix is complete and no score run is appropriate.

Handoff and plan:

- [HANDOFF_EPICURE_93.md](HANDOFF_EPICURE_93.md) is the reviewable request for the 93 unmatched Epicure nodes. It names the exact evidence per node, the acceptance rule, and the return schema.
- [EVALUATION_PLAN_CANDIDATE.md](EVALUATION_PLAN_CANDIDATE.md) predeclares the primary endpoint, success rule, falsifier and missingness options for the comparison. It is `CANDIDATE_NOT_FROZEN` and is not a result.

### Feature missingness on the existing development holdout

Before any case/candidate exclusion, the no-score coverage audit retained the same
184 local held-out pairs, 21 candidates per pair, and 174 repeated / 10 unseen
strata. Receipt `evidence/l50-real-graph-20261206/feature-coverage.json` has
SHA-256 `a81ef3a62c76b7c0fa1acbec839d88d2ee925d54e4cbfc8a6a6f425c02fef3ea`.

Epicure semantic coverage (266/359 nodes present):

| Stratum | Cases | Source missing | Positive target missing | Source or target missing | Full 21-candidate slates with all Epicure vectors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeated | 174 | 17 | 13 | 27 | 0 |
| Unseen | 10 | 1 | 2 | 3 | 0 |

USDA hand-authored nutrition coverage (60/359 nodes present):

| Stratum | Cases | Source missing | Positive target missing | Source or target missing | Full 21-candidate slates with all nutrition vectors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeated | 174 | 105 | 89 | 133 | 0 |
| Unseen | 10 | 7 | 10 | 10 | 0 |

Across all 184 slates, **987/3,864 candidate slots** lack an Epicure vector and
**3,206/3,864** lack a nutrition vector; every slate has at least one missing
vector in each block. The candidate FooDB 206-D projection has rows for all
184×21 slots, but its column map is not yet accepted as the model's chemical
block. This is not a cohort change or score. It shows that silently excluding
unmatched nodes would alter coverage, including 3/10 unseen cases with a missing
Epicure source or positive target; inventing zeros would be worse. The nutrition
table is thinner still: only 41/184 cases have both source and positive target
present, and all 10 unseen positive targets are absent.

### USDA hand-table provenance audit (2026-12-06)

The 119 hand rows were checked against FoodData Central SR Legacy 2018-04 by an
exact five-value fingerprint: same first-comma name (or full description), then
energy ±1 kcal and each macro ±0.05 g. Receipt
`evidence/l50-real-graph-20261206/usda-5d-projection/provenance_audit.json`,
SHA-256 `2e45838d2c5a1cfca6c1ff96b1318e90d7e93905934b10dfceef2cf760917551`.

| Result | Rows |
| --- | ---: |
| Exactly one FDC value match | 20 |
| More than one FDC value match | 3 |
| Name candidate but no value match | 26 |
| No exact lexical name candidate | 70 |

This is **inferred provenance, not identity mapping**. `egg` matches
`Egg, whole, cooked, hard-boiled` exactly, which shows how a generic hand name
collapses preparation and form. `butter`, `milk`, and `rice` each match more than
one FDC food. Most names (`olive oil`, `flour`, `onion`, `tomato`, …) have no
exact lexical candidate because FDC descriptions are inverted and more specific.
No row is assigned, filled, or promoted here; the audit is input for the
member-owned FDC mapping, not a substitute for it.

### Epicure-Core blended projection (2026-12-06)

Downloaded only the released model files at the pinned Hugging Face revision
(`embeddings.safetensors`, `vocab.json`, `config.json`, `LICENSE`, `README.md`).
The upstream tree manifest is locally cached; its LFS SHA-256 / Git blob SHA-1
values match the downloaded bytes. The embedding is 1,790 × 300 float32, all
finite; no remote code or raw recipe corpus was executed or downloaded. The
released embedding is marked CC BY 4.0; retain attribution.

The local projection is at
`evidence/l50-real-graph-20261206/epicure-projection/`:

| Artifact | SHA-256 | Scope |
| --- | --- | --- |
| `projection_receipt.json` | `8a282b8a9db4e022c5e007beb2ab39089c283398a90140e48f3fd2dd6e45af03` | Pinned source, tree verification, graph/name hashes, transform and limits |
| `semantic_features.npy` | `49732b0426df7cb2f8fbc90c324804fc5d0b2861351145f7c54618036a684f5c` | Shape 359×300; 266 mapped rows; 93 rows remain NaN |
| `semantic_present.npy` | `32d85f88c7fd68942e8d6569c2238ab612cd8bad81e0ace818c64c0d09335773` | Boolean presence mask; 266 true / 93 false |
| `epicure_row_by_graph_node.npy` | `dccf5fccbc73072a53ebf587f2721b210b945e1b281c45baf67d96abef247e5f` | Exact graph-node-to-vocabulary-row mapping; `-1` for missing |

Matching was one-to-one after NFKC, strip, casefold, underscore-to-space and
whitespace collapse; **no fuzzy aliases**, no zero fill, and no score run. This
is lexical identity projection, not proof of culinary equivalence.

A separate local crosswalk screen used MISKG's `ingredient_to_flavordb.json` on
the 93 unmatched graph names:

- 82/93 had a unique processed-ID-to-FlavorDB row; 10 had a processed ID but no
  FlavorDB row; 1 graph name had no processed ID.
- Only 18 of the 82 FlavorDB names matched the Epicure vocabulary after the same
  exact normalization; all 18 carried non-unit cosine scores, so none is
  accepted as exact identity.
- The remaining 64 FlavorDB names were absent from the Epicure vocabulary.

Inputs: `substitution_pairs.json` SHA-256
`362b2ef5ae20597a9a326ce8754e2a05e20b806d775b8358a0280e4d1c349a45` and
`ingredient_to_flavordb.json` SHA-256
`300946aaf02bddc0b9f4e0c8f4cfbcadc7fb8cd1fd1137a2bc4846e210a702d7`. This is a
candidate-alias screen only; **no alias was applied**, so the projection still
has 93 missing vectors. They make the full 359-node matrix unusable as model
input until a missingness strategy and cohort are approved. This is a blended
300-D block that already includes compound-walk signal; it is **not
chemistry-free** and does not solve USDA identity/units or the 255→206 FooDB
selection.

The reviewable handoff for those 93 nodes is
`evidence/l50-real-graph-20261206/epicure-cooc-projection/identity_resolution_request.json`,
SHA-256 `69e8a71eccbe823ca886658e7f66008e8b6cb01409b88a502c89bec1bd29a0cd`.
Each node carries its graph index, normalized name, MISKG processed ID(s),
FlavorDB candidate(s), Epicure row where exact, and one of four explicit
statuses:

| Status | Nodes | Meaning |
| --- | ---: | --- |
| `epicure_name_exact_cosine_below_one` | 18 | FlavorDB name equals Epicure vocabulary, but crosswalk cosine ≠ 1.0 |
| `flavordb_name_absent_from_epicure_vocab` | 64 | FlavorDB candidate exists; no exact Epicure row |
| `processed_id_without_flavordb_row` | 10 | MISKG processed ID exists; no FlavorDB crosswalk row |
| `no_miskg_processed_id` | 1 | No MISKG processed ID at all |

The handoff states its own acceptance rule: all 93 names must return either an
Epicure row or an explicit `unresolved` marker, with FDC ID, FlavorDB ID, or a
dated human adjudication as evidence. No fuzzy match, no cosine-only accept, no
zero fill, no silent drop.

The coverage diagnostic then asked whether those rows are decisive. Receipt
`evidence/l50-real-graph-20261206/identity-decisiveness.json`, SHA-256
`681d237cb5d932877678258271d974c60612a4d5e2b0284b24b3986a8f125b9f`:

| Scenario | Cases with source+positive | Full 21-candidate slates |
| --- | ---: | ---: |
| Current 266 covered nodes | 154/184 (repeated 147/174, unseen 7/10) | 0/184 |
| Resolve all 18 plausible rows | 156/184 (repeated 149/174, unseen 7/10) | 0/184 |
| Resolve all 93 | 184/184 | 184/184 |

Only `processed cheese` and `cherimoya` recover one eligible case each; the other
16 plausible rows recover nothing. The 75 rows without an established Epicure
name are where the coverage is, but most are absent from the Epicure vocabulary
itself. **The binding constraint is vocabulary coverage, not adjudication.** A
266-node catalog is not the original full catalog: removing 93 nodes removes both
targets and distractors, changes the denominator, and can inflate Hit@K. See
[HANDOFF_EPICURE_93.md](HANDOFF_EPICURE_93.md) and
[EVALUATION_PLAN_CANDIDATE.md](EVALUATION_PLAN_CANDIDATE.md).

### Epicure-Cooc context-only alternative (2026-12-06)

Also downloaded and tree-verified `Kaikaku/epicure-cooc` at
`03edd311adde6e39a2eb6f9f3fa78f7396be6b53`. Its model card describes a 300-D
embedding trained on ingredient-ingredient NPMI recipe-context walks only, with
no chemistry signal; its vocabulary and 266/359 lexical overlap match Core.
Projection receipt SHA-256:
`22b1882d1934086b53abf1ccaebd514ec2ade4cdccc00ffea2817d6dc22706f6`.
This is the stronger candidate if the contract intends a recipe-context-only
branch beside the separate FooDB block. It is not yet a selected input; no
scores were run with either Epicure sibling.

The five-seed development sweep above used neither Epicure sibling: it used a
64-D spectral embedding of the FlavorGraph ingredient-ingredient relation plus
the FooDB block. Keep those metrics separate from any future Epicure-Cooc/Core
comparison.

For a clean local re-fetch of Core, use the same pinned command:

```powershell
hf download Kaikaku/epicure-core `
  embeddings.safetensors vocab.json config.json LICENSE README.md `
  --revision d31ebb5af8e92bbaf5cb67381d5006d4ea8368b7 `
  --local-dir D:\chefkix-inputs\epicure-core-d31ebb5
```

Cooc re-fetch:

```powershell
hf download Kaikaku/epicure-cooc `
  embeddings.safetensors vocab.json config.json LICENSE README.md `
  --revision 03edd311adde6e39a2eb6f9f3fa78f7396be6b53 `
  --local-dir D:\chefkix-inputs\epicure-cooc-03edd311
```

A usable comparison package can be placed at a local path; it need not be pasted into chat,
committed, uploaded, or accompanied by a GPU/API key. Keep official test labels
out of this development package. Until the source/use confirmation and the
identity-keyed feature manifest exist, further score runs would repeat an
unqualified diagnostic rather than advance Lead's eligible-comparison gate.


