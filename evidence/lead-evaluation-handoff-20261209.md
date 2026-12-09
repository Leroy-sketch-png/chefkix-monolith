# LEAD evaluation handoff, 9 December 2026

## Ranking

See the [shared aggregate comparison](https://github.com/Leroy-sketch-png/chefkix-monolith/blob/cc669591e6682890a5925de34a7488b7df42e890/evidence/l01-eligible-comparison-lead-review.md). The two **five-fold** receipts use the same graph (8ae6e7a9...) with different partition seeds (20261021 and 20261208). The offline fold audit reported zero exact or reverse train/test pair overlaps across 1,440 directed cases / 1,137 unordered pairs in each run. Each direction of a pair was assigned to the same fold. The target-seen/target-unseen strata therefore subdivide held-out pairs; they are not repeated/unseen pairs. Do not transfer that no-overlap finding to the original single-split experiments.

**Single-split correction:** Offline replay of the original and standardized graph bytes (8ae6e7a9... and 296c7753..., seed 20261021) found 0/144 exact training/test duplicates but 50/144 test cases with the reverse direction in supervised training (34.7%) in each run. Removing held-out edges for message passing did not remove those supervised labels. The message-passing graph itself had zero exact or reverse test overlaps. Do not use those single-split metrics as a novel-pair result. The audit does not quantify how much the overlap affected the metrics.

## Allergen comparison

The eight-case pilot accounts for 24 candidates before the filter, 10 kept and 14 withheld. The protected template has zero nonblank labels on either axis. It is not the reviewers' separate return copies. There is no verified reconciled return in this handoff. Two independent reviewers assess declared-constraint conflict and explicit trace-policy conflict separately; the custodian reconciles by blind token. Missing responses are not negative judgments. Until a return is available, no before/after violation reduction or efficacy percentage can be reported. No additional generation is required for these cases.

## Explanation study

Aggregate-only inspection of the two separate enrollment state directories: v1 has one session event and no answer events; v2 has no ledger events. Neither yields a scoreable case or participant. No private identifiers or answers exported. Do not infer why someone did not answer.

The adopted L49 instrument (monolith, evidence/iron-chef-lead-member-handoff-20261105/l49-h4-measurement-instrument-v1-20261108.md, primary scoring and secondary ratings) measures interpretation of the displayed record. It asks perceived usefulness and confidence separately. Its N=24 design requires at least 20 complete participants, each with 12 scoreable primary answers. Missing observations are not errors. A prototype, this enrollment count, or a synthetic scorer replay cannot establish comprehension, usefulness, or better cooking decisions. No rationale here to pool instrument versions, amend the protocol, or send invitations.
