# M-A replacement scope proposal receipt — 2026-12-06

## Run and repository boundary

- Workspace: `chefkix-monolith` only.
- Monolith revision used: `996ae2b` (`origin/master` at check time).
- Scope: inspect the active Lead/Member boards, the December 6 M-A/B/C progress report, the existing Lead nutrient-source decision, and Git tree metadata for `vincent/artifacts/USDA/`.
- Data handling: no USDA ZIP or JSON content was opened, parsed, extracted, queried, hashed, or modified for this receipt. No nutrient-row values, raw rows, or dataset-derived outputs were produced.

## Repository metadata observed

`git ls-tree -l HEAD vincent/artifacts/USDA/` reported the following tracked entries:

| Path | Bytes | Git blob object ID |
| --- | ---: | --- |
| `vincent/artifacts/USDA/FoodData_Central_foundation_food_json_2026-10-29.zip` | 696,866 | `f4f6c7563d7ddcb792562dea8641a4470730c0e0` |
| `vincent/artifacts/USDA/FoodData_Central_foundation_food_json_2026-10-29.json` | 9,349,340 | `57553d1afc14a3a86864882c286c419189913357` |
| `vincent/artifacts/USDA/.gitattributes` | 26 | `8f9f21400d35c674cb1c1d886968f4bad44460a8` |

Git blob object IDs are not SHA-256 file checksums. No checksum was calculated from the USDA file bytes.

## Result

- Created [`member-ma-usda-replacement-scope-proposal-20261206.md`](member-ma-usda-replacement-scope-proposal-20261206.md).
- Proposal is documentation-only and is submitted for Lead scope review.
- It preserves the disclosure that the prior full-document parse exceeded the approved metadata-only boundary.
- It requests a decision before any further dataset-level inspection and claims no source admission or scientific acceptance.

## Verification

- Checked proposal path and internal links against the current repository paths.
- Checked the three file names, byte sizes, and Git blob IDs against the command output above.
- Re-read the active Member M-A row and Lead M-A decision: the proposal matches the authorized next task, while Lead review remains pending.
- SHA-256 of the proposal file: `47828c42baa5d3b3e7deb1e103655263e9e9ee1e4b059e7f6e504f22f37055ea`.

## Next action

Lead reviews the proposal and either accepts the documentation-only scope or provides a separately bounded written method if payload-level metadata is still required. Member performs no USDA dataset processing while that review is pending.
