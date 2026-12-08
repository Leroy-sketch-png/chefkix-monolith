# Lead T395 runtime recheck — 2026-12-08

## Current GPD observation

**VERIFIED, E3 (current-session runtime inspection):** the running monolith has Graph Evidence enabled and configured to read the approved T395 bundle from its active container mount. The provider pins manifest SHA-256 `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1`; Docker reports the mount as read-only.

**VERIFIED, E3 (host and container file hashes):** the host bundle and the files visible inside the running container have matching SHA-256 values:

| File | SHA-256 |
| --- | --- |
| `manifest.json` | `ade85c3312b8d72c851c525d34869e70d759aec144b0d1c2d6d2be6f114c1ef1` |
| `edge_evidence.jsonl` | `0eeaf9bba87d0c03a80a71528a7f176c49c727636c09b83e5920d9e14c93bdec` |
| `edges.jsonl` | `83dab5761ed0746d04c32c6ba6142f77c017208e01e57716dfe02fd15b526275` |
| `nodes.jsonl` | `c6739326cdba0310f33fdfa61cef6771e36d842517a56ba04ac02654c49014ed` |
| `row_errors.jsonl` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

The configured provider path matches the active read-only mount and exact pin. **No staging redeploy is warranted solely to change the mount path.** The active GPD infrastructure checkout was modified and was not changed.

## Member local package and remaining proof

**VERIFIED, E2 (archive integrity):** a credentials-free add-on containing the exact five bundle files plus README/package manifest is available at `D:\code\chefkix\tmp\member-t395-graph-evidence-addon-20261208.zip` (38,870,699 bytes; SHA-256 `859c4eb3abb5ec9f7e84e6b09a23f732fb7e026eeb2e2ce2af04e23b53d15124`). ZIP directory, entry sizes, CRCs, and byte-for-byte readback passed. This is a research-artifact bundle, **not** a MongoDB backup or a full local environment; keep it within approved internal research use.

**OPEN:** no authenticated Graph Evidence API response was tested, so correct mount/configuration does not prove provider registration or serving. The local Docker Engine on Lead's workstation is unavailable, and MEMBER has not yet retrieved or tested the add-on. Do not claim authenticated API success or that MEMBER is fully unblocked until those exact checks pass.