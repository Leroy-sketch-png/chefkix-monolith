# H4 source-case candidate availability audit — 2026-12-09

## Result

The pinned FooDB source and presence-only profile contain more than enough **candidate** source bindings for H4's twelve distinct cases:

- 690 distinct Food identities have at least one exact, exported Content record whose Food–Compound pair is present in the pinned profile.
- Those candidates include 37,827 distinct Food–Compound pairs and 228,048 distinct exported Content records with nonblank source value, unit, and citation.
- The audit emitted aggregate counts only; it did not select or save participant cases.

This falsifies “the checked source has fewer than twelve structurally linkable candidates.” It does **not** establish twelve validated or permission-cleared H4 cases, and it does not close H4.

## Pinned inputs and method

- Original FooDB archive: `evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip`, SHA-256 `3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c`.
- Presence profile: `evidence/member-foodb-source-20261114/foodb_compounds.json`, SHA-256 `8490cd6adadc5bad0e59f5f4edd8d05020b941b987ca47e38ac0cc80d85a04ac`.
- Profile provenance sidecar SHA-256: `5117b791bd825b5c7c87f4f816342ff4bc65100b74502a8652157a989ed9d208`; it declares 971 indexed food names, 206 named compounds, and 125,992 profile links.
- Raw source-member SHA-256 values were checked: `Food.json` `c8a0bcd193ea37b11f7a2e5ade6306fe27309a4bda2e390924548483ec7c881e`; `Compound.json` `c0ae95bfb179336299fb2d3e54b49336abb86cb01af4aafc65495f6f926de072`; `Content.json` `d0b9b151d54ec5491b53a1b2166d2a3e2d93c111953c82e828778a8c496968ed`.
- Audit code: `tools/research/l49/audit_case_candidate_availability.py`, SHA-256 `B2E32A6B6EF7EFC7F08D0864522E70FACC396004EEA6D6E8031A8485AB253601`.
- Case-loader code: `tools/research/l49/operator_cli.py`, SHA-256 `0DDF4688B3B16B10FA3C58DDFE659B70C1B7C9FEA7BE25C77E2937198F0FF9C6`; participant-flow code: `tools/research/l49/operator_flow.py`, SHA-256 `65056367250304BB76DFB2B9157D633C0D53427960D7CF4CC7D202DDBA653BE8`.
- Runtime: Python `3.10.11`.

The scan accepted only unique numeric source IDs and unambiguous exact Food/Compound names; `Food.export_to_foodb=true`; `Content.source_type=Compound` and `Content.export=1`; an exact profile-pair membership; and nonblank original record value, unit, and citation. It did not infer substitution quality or safety.

Reproduce from the monolith root:

```text
python -m tools.research.l49.audit_case_candidate_availability --archive evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip --profile evidence/member-foodb-source-20261114/foodb_compounds.json --provenance ../chefkix-ai-service/models/foodb_compounds.provenance.json
```

## Still open

LEAD must select and independently review exactly twelve distinct cases, their Vietnamese labels, record values/citations, and the neutral context; the reviewed inventory must then be hash-pinned. Source-use/display clearance and applicable institutional classification/approval, consent, privacy/retention/withdrawal terms, and independent wording review remain prerequisites to participant use. The tool records review declarations but cannot prove those approvals. Protocol v1, the H4 design, scoring key, participant target, and thesis claims are unchanged; no cases were frozen, no participants were recruited, and no H4 result is claimed.