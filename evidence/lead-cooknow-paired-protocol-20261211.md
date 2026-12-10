# LEAD — Cook Now fixed-payload paired protocol (2026-12-11)

## Freeze and scope

Frozen before execution at monolith `origin/master` `126447b54946a0530b0fe719419bcb82758d3d52` and AI `origin/main` `662036e3e900a9155b542d0137b25aae0dbfcb54`. Case bytes are in [`lead-cooknow-paired-cases-20261211.json`](lead-cooknow-paired-cases-20261211.json), SHA-256 `7E1C7A57B3D0BF5E0642D011A487B158F7D0611456A02444FF2B7E706F284059`. The source catalog inputs are read-only staging recipe GETs and the already tracked Cook Now source-alignment receipt. Provider responses in this manifest are investigator-authored controlled test payloads, not captured model outputs. No model/provider call, state write, profile edit, recipe save, or participant data is in scope.

This is a purposive, fixed-payload engineering conformance comparison—not a sampled evaluation, culinary-validation study, safety result, or fresh-model comparison. It asks whether the current AI route's Cook Now branch changes the same candidate payload in response to exact current-step and confirmed-pantry fields. It does not test model sensitivity to context because the provider payload is held byte-identical within each pair.

## Arms and frozen criteria

- **Plain:** real `/api/v1/suggest_substitutions` endpoint, pinned AI source, fixed payload, no `current_step`, `recipe_context`, or `confirmed_available`.
- **Cook Now:** same endpoint, same target/reason and same fixed payload; add the source-recorded recipe context, exact current step, and cook-confirmed available names.
- Provider seam: existing free-route helper's HTTP transport is replaced by a deterministic HTTPX `MockTransport`; prompt construction, response parsing, candidate normalization, production grounding and response shaping remain the pinned production code. The shared Gemini path must remain unused.
- **Mechanical retain:** candidate name is in the declared pantry set and its `stepActionSpan` is an exact, trimmed, at-least-two-word substring of the catalog step.
- **Mechanical withhold:** candidate is outside the declared pantry set, lacks a valid exact span, or the response fails. This is not proof that the candidate is wrong.
- **Independent support:** `source-backed` only where the cited ChefKix record itself explicitly names that option for the exact recipe context; otherwise `unknown/not established`. No inference from a step-span match, general culinary convention, compound overlap, or another recipe.
- A recorded fixed empty response is an **abstention**. Invalid/failed responses are **failures**, not abstentions. Unknown culinary suitability is retained as unknown in both arms.

The nine-row slate deliberately includes exact and mismatched step spans, an out-of-pantry candidate, a fixed abstention, a candidate with no grounding span (possible over-withhold, but not counted as a known useful loss), a malformed fixed response, and an existing FE fixture preserved only as a synthetic boundary control. The source-alignment Risotto contexts are reused from the Dec 10 receipt for a new paired endpoint boundary check; that earlier observation is not re-counted as a fresh result. The FE fixture is not asserted to be a verified production catalog record.

**Correction recorded after the run:** an earlier draft called C01 a “source-authored alternative.” That was imprecise; C01 is an existing synthetic FE test fixture, not a verified production catalog record. The frozen case row already marks it synthetic. It contributes no source-backed positive, and the frozen manifest/results are unchanged.

## Frozen sources

- Staging `GET /api/v1/recipes/6afd5f083c6d3b37d144bc71` (Mushroom Risotto), read 2026-12-11; raw response SHA-256 `280CE73EE737346A96A3A6E08FEB1E899956817E3EE55C8FFEAB1CEB968EF7CA`; step 2 exact description: “In same pan with butter and shallots, toast rice until edges turn translucent.” Step 4: “Off heat: fold in butter, parmesan. The risotto should flow like lava when you tap the bowl.”
- Staging `GET /api/v1/recipes/6afd5f083c6d3b37d144bd18` (Banana Bread), read 2026-12-11; raw response SHA-256 `EC70037AB99A5894228B74EE04BD03637E5461D8B8C935AED486AEBF49BCAB00`; the selected step strings and ingredient context are copied into the case JSON. This recipe's butter line and folding step do not themselves establish an alternative.
- Cacio e Pepe in existing FE `tests/e2e/authored-recipe-option.spec.ts` is an authored **test fixture**, not a verified production catalog record; its 200 g “Tonnarelli or spaghetti” line is included only as a synthetic source-preservation sentinel, not an AI-generated substitution.
- `evidence/lead-cooknow-source-alignment-20261210.md`: prior assessment of the exact Risotto source boundary and saved list. No new suitability claim is derived from it.

## Denominators and interpretation

The denominator is the nine frozen case rows, each with one paired request per arm. A malformed fixed response counts as failed in each arm; an empty fixed list counts as abstained in each arm. Report per-case arms and counts for candidates returned, mechanically retained, mechanically withheld, source-supported, source-unknown, failures, and abstentions. “Wrong actions prevented,” “useful advice kept/lost/added,” culinary quality, and user benefit are **not estimable** unless independent recipe-specific evidence adjudicates those candidate actions; do not turn an ungrounded span or unknown into either a true positive or false positive.

## Reproduction

Run `python tools/research/run_cooknow_paired_fixed_payload.py --ai-root <clean-AI-checkout>` from the monolith root, pointing `--ai-root` to a clean checkout at the exact AI SHA above. It invokes the real FastAPI route with the provider HTTP boundary mocked. It must refuse a different AI HEAD or changed case-manifest hash. It emits aggregate counts and the frozen case dispositions; no candidate/provider text beyond the public controlled test payload is emitted.

No FE/browser comparison is claimed by this artifact. Existing replay/browser evidence remains separately labeled in its own receipt and is not used as this benchmark's outcome.
