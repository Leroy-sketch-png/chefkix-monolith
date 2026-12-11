# L-01 replacement-slate diagnostic result — 2026-12-11

## Freeze and scope

The original five-case freeze remains unchanged at [`lead-l01-cook-centered-freeze-20261211.md`](lead-l01-cook-centered-freeze-20261211.md): only 1/5 had exact locked-feature coverage. This is a separate, post-freeze diagnostic slate, frozen before any replacement-slate ranks in [`lead-l01-cook-centered-replacement-slate-20261211.json`](lead-l01-cook-centered-replacement-slate-20261211.json), SHA-256 `be54d172d3d26c7f3acbcbbb7c721cb2b5523a65d5405ffee5d103261e1f9103`.

The replacement slate contains two authored, source-defined multi-option cases (romaine/lettuce salad; melon cooler) and one reused egg-white/meringue contraindication control. Each case has a fixed pantry candidate set and source labels frozen independently of model ranks. Exact-form feature coverage was 11/11 distinct food IDs. The eight replacement query/candidate pairs were absent from the prior pair-membership manifest and both locked split partitions. The negative control is reused, not a new cooking scenario. The ingredient-pair model itself has no recipe-step input; these sources define an external candidate-label rubric, not context adaptation by the model.

Sources: [Kean Miller 2008 cookbook, Mandarin Orange Salad (p. 32)](https://www.keanmiller.com/docs/2008_kean_miller_cookbook.pdf#page=32) and [Dartmouth, Ideas for Nutritious Snacks, Melon Cooler (p. 1)](https://www.dartmouth.edu/dcccc/docs/healthy_snack_ideas.pdf#page=1). The negative-control basis is pinned in the original freeze and its cited [King Arthur meringue guidance](https://www.kingarthurbaking.com/blog/2018/03/19/meringue-rules).

## Fit and evaluation

The frozen runner and feature inputs were reused; the nine checkpoints (three arms × seeds 31, 67, 101) were newly fit from only the original locked strict training partition: 245 directed labels / 185 unordered groups. Those labels were previously exposed through the earlier five-fold scored-pair manifest, so this is **not independent/fresh training**. The locked dev/test partitions were excluded, and no old scores or ranks were read. All eight replacement pairs were excluded in both directions from training positives and full-softmax negative candidates. The feature universe remains transductive. The original freeze's representable pairs were also masked; two original holdout pairs had no endpoint coverage in this locked train frame and therefore could not occur in its candidate universe.

The newly fit checkpoints were written to owner-restricted local storage, then reloaded with `weights_only=True` before ranking the replacement slate only. Candidate-level ranks and checkpoint files remain local and are not included in Git. Aggregate output SHA-256: `16315a4160095f24d1f19e66dcd3cde5fadd90f88d80d005ab76bdbf81a960e4`; export-manifest SHA-256: `c2eeb9ccbb5e8eb10a198420039ee4df1688eff346091b01d10e90b543de65ea`.

## Aggregate result

Across the two positive cases and the reused negative control, 3 cases × 3 seeds yielded:

- Gating vs concat: 0 wins, 0 losses, 6 ties, 3 unpaired-unknown comparisons.
- In the lettuce case, all three arms ranked a source-supported pantry option first in all three seeds.
- In the melon case, gating and semantic-only ranked an unknown option first in all three seeds; concat ranked a source-supported option first once and an unknown option twice.
- In the contraindication control, all three arms forced a contraindicated option to rank first in all three seeds. These are forced rankings, not observed model abstentions.

The paired comparison has no gating wins and no gating losses; unknown labels were not scored as wrong or as wins. This tiny purposive diagnostic does not establish general ranking quality, recipe suitability, cooking success, safety, or an HGAT advantage. In particular, the control shows the ranker can still place a contradicted candidate first, and the model does not abstain.

## Reproduction and verification

From this checkout, after placing the exact hash-pinned input files in an owner-restricted directory and providing a new empty owner-restricted output directory outside every repository/worktree:

```powershell
python -m pytest tools/research/l01/test_train_score_replacement_slate.py tools/research/l01/test_train_only_artifact_export.py -q
python -m tools.research.l01.train_score_replacement_slate --inputs <PINNED_INPUT_DIR> --output <EMPTY_PRIVATE_OUTPUT_DIR>
```

The run used Python 3.10.11, Torch 2.9.0+cpu, NumPy 2.2.6. Focused verification: 18 passed; `py_compile` and `git diff --check` passed. The exact frozen replacement-slate, runner, locked manifest, feature-frame, earlier pair-manifest, and original holdout denylist hashes are enforced by the executable. No model/provider call, deployment, old-cohort scoring, or BB-01/H4/M-02 work was performed.
