# M-D saved-output availability check — 2026-12-06

## Scope

- Checked only the three authorized application repositories: monolith `996ae2b`, AI service `6209795`, and FE `d8e1ec81`.
- Read the shared metadata receipt `evidence/lead-md-arm-output-package-20261021.json` and checked for the prescribed `ai/out/senath-m-d-arm-outputs-v1` directory and exact four JSONL filenames in each repository.
- No owner-held private workspace, labels, case rows, recipe data, source inputs, GPU account, or external storage was accessed. No output was generated and no Kaggle environment was started.

## Shared receipt facts

The existing receipt identifies state `LOCAL_M_D_ARM_OUTPUTS_PACKAGED_NOT_BENCHMARK`, a manifest SHA-256 of `605c863d1cdefcc2190cd247d6cb2ff1fdaedd0b239ff45062c54b35b0b5f4a7`, validation/test denominators of 10,729/10,747, and 20 candidates per case per arm. It names these outputs and pins:

| Output | SHA-256 recorded by the existing receipt |
| --- | --- |
| `arm_outputs/gismo_val.jsonl` | `f02112f72a601d62e120493457abca514de434182c849655e83a92e15e808489` |
| `arm_outputs/gismo_test.jsonl` | `7725170f37a3f51493caf2dc63165d3a252529bf26ac5b23ee1b1a20a24b0b4d` |
| `arm_outputs/lookup_val.jsonl` | `8f351df7c5c6b88c86713e3c391e6267edb01f137789d64ae6f79a192755d536` |
| `arm_outputs/lookup_test.jsonl` | `c7769063bdd97dd93b2b9a41b2b2a7082f6ab06fa1cb6ecaf355ffc1eb7ec139` |

The receipt's own limitations say this is deterministic source-only packaging, not inference or a benchmark; rights remain unknown, no labels or quality metrics were produced, and M-D/L44 remain open.

## Availability result

- The prescribed output directory is absent in all three checked repos.
- None of the four exact JSONL filenames was found in any of the three repo file inventories.
- Therefore the saved-output receipt is available here, but the exact owner-held output files are not available within the authorized checkout scope. This does not prove they are absent from the owner-held private workspace.

## Disposition

M-D remains `CHƯA XÁC MINH`. The next input is the authorized private locator and exact saved files (or an owner disposition that they cannot be recovered), so their manifest, hashes, cohorts, denominators, identity, filter/top-20, and missing-arm status can be reconciled. Do not regenerate yet. The earlier Kaggle dependency error is not a reason to rerun before the exact saved-output check and current resource/authorization check; the Lead board records the former 40 GPU-hour authorization as expired.
