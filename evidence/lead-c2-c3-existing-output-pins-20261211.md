# LEAD: existing C2 and C3 output pins (2026-12-11)

This is an inventory and reuse decision, not a score, transfer grant, or new run. It applies the [frozen campaign protocol](../tools/research/c2/research/protocols/IRON-CHEF-PROTOCOL-v1.md), section 4. C2 and C3 use different case frames. No participant records, model outputs, or target labels are reproduced here.

## C2: matched recommendation measurement

The [top-20 output receipt](lead-md-lookup-top20-preparation-20261021.json) records the prepared GISMo and lookup arms. These are the candidate files to recover and verify, not files in the shared checkout. They were not located in the checked local inventory on Dec 11. A recorded content hash does not establish present access or reuse rights.

| Existing candidate output | Cases | Recorded SHA-256 |
| --- | ---: | --- |
| `gismo_val.jsonl` | 10,729 | `f02112f72a601d62e120493457abca514de434182c849655e83a92e15e808489` |
| `gismo_test.jsonl` | 10,747 | `7725170f37a3f51493caf2dc63165d3a252529bf26ac5b23ee1b1a20a24b0b4d` |
| `lookup_val.jsonl` | 10,729 | `8f351df7c5c6b88c86713e3c391e6267edb01f137789d64ae6f79a192755d536` |
| `lookup_test.jsonl` | 10,747 | `c7769063bdd97dd93b2b9a41b2b2a7082f6ab06fa1cb6ecaf355ffc1eb7ec139` |

- GISMo is the released-checkpoint top-20 prefix of verified top-50 pools. Lookup is train-frequency top-20 with explicit graph-ID tie order, not a verified reproduction of historical tie behavior. If recovered and permitted, verify full byte pins, split/order and artifact manifests, then join to the exact case IDs and retain failed/missing attempts. The recorded test split is exposed, not a blind new test.
- The original M-D package `senath-m-d-arm-outputs-v1` (and its byte-identical replay) records manifest SHA-256 `605c863d1cdefcc2190cd247d6cb2ff1fdaedd0b239ff45062c54b35b0b5f4a7`. The historical segment-10 checkout is absent; the original producer commit is retained in Git, but the four JSONLs are not in its tree. A bounded exact-filename search of the workspace, attached worktrees and local research data roots, plus an entry-name check of the Oct 29 WSL backup, found no copy. Recovery from an owner-held original package remains possible; do not regenerate or rescore it as a substitute for byte recovery.
- The [saved T51 two-arm comparison](https://github.com/Leroy-sketch-png/chefkix-workspace/blob/ce3d0613ddb25c03b5866f749a6159c6b4e30953/ai/campaigns/iron-chef-outcome-push-20261021/tasks/T51-c2-c3-c5-results.md#full-exposed-test-gismolookup-diagnostic-2026-10-21) is usable now as reported aggregate evidence. On the same 10,747 exposed test cases, GISMo Hit@1/5/10 was 2,224 / 4,690 / 5,821 (20.69% / 43.64% / 54.16%); lookup was 2,047 / 4,469 / 5,408 (19.05% / 41.58% / 50.32%). Both had 20 candidates per case, zero recorded failures and zero unmatched IDs. The T51 record binds the same output hashes above and the local result JSON hash `ed17cd13d8c05b85c555bc379dc3a79a0044dbcec0a1b00ea3b4b7a9dda72d31`. The underlying result JSON was not recovered or independently rescored here. This is a matched two-arm descriptive result, not an independent test, API arm comparison, or C2 acceptance.
- [L44](lead-l44-validation-benchmark-results-20261021.md) has an existing 200-case validation diagnostic: GISMo top-50 plus Senath likelihood reranking vs Senath top-20 generation. Raw-output file SHA-256 `75024e51d73b7379fdcb006af9308306f72d24ea8ad4e6b2efd48e75ddfdea96`; output manifest `2bc2e500c2cc244d5683ed0a5a593f0dd40b8400344fb00fbe50d6f98959b9ea`. Cite the saved diagnostic as reported. Neither arm substitutes for bare GISMo, lookup, or GPT in the C2 headline comparison.
- [T208 v3](lead-c2-c3-reconciliation-20261026.md) is a request package, not provider results: 10,499 serialized requests plus 248 preparation failures in 10,747 test cases. Request SHA-256 `7c54ea1b0995263a3e67ad5210454d1c4363604a69b1f238c4a4f471e1e3175`. No existing output receipt was found for the required same-case `gpt-4o-2024-08-06` top-20 arm. Do not dispatch, transfer, substitute another cohort, or score missing outputs as model misses.

**Disposition:** the saved T51 matched two-arm aggregate and separate L44 diagnostic are available to cite; raw baseline files and the GPT arm are not available for a C2 headline comparison. For file recovery, locate the preserved five-file M-D package or all four raw files at the pins above. For the C2 headline, an exact GPT output/attempt manifest bound to the same permitted case frame is still missing from the checked record.

## C3: matched allergen-filter evaluation

| Existing artifact | Observation on Dec 11 | SHA-256 |
| --- | --- | --- |
| `allergen_benchmark_protocol_v2.json` | Local file hash matched the frozen 208-case/13-group frame | `0e97c829cccfd6b43bf1dd974db9ae54dd9b561d037ebbca18eb4fbd2bc14fc9` |
| `allergen_benchmark_v2_raw_responses.json` | Local file hash matched the archived R20 raw-file pin. [Methods receipt](iron-chef-lead-member-handoff-20261105/chapters/08-allergen-methods.md) records 208/208 Mistral cells, zero execution errors. | `af2ac54862cd54959b4534abdf9e53a904da451f5cc57923752f034d63b07404` |

The raw-file hash is a byte hash, not the historical sealed-run logical hash. The recorded arm is `mistral-small-2603`. This check did not inspect cases, prompts, candidate texts, or reviewer files. Preserve the raw arm as-is at its pin. Any scoring needs a permitted, source-bound same-case pre/post and independent-label join; no verified matched GPT-4o/Gemini outputs or independent labels were found in the checked record. Keep the older 115-query pilot, the separate 8-case/24-candidate diagnostic, and the recall and policy sentinels outside this denominator. None measures comparative benefit, useful advice lost, or safety.

**Disposition:** one recoverable, byte-verified raw arm; none of the missing arms or judgments can be supplied by C2. Keep the comparative result open. No new calls, old-cohort reruns, data export, or participant action.
