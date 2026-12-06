# L-03 Pair-Scoped Explanation Study

**Status:** desk-only instrument prototype. Not an approval, recruitment packet, deployed product flow, or result. No participants or personal data have been used.

## Purpose and boundary

Compare interpretation of the exact same authored ChefKix substitution and recipe context with its pair-scoped explanation shown versus not shown. If the exact pair has no explanation provenance, the shown condition must say that provenance is unavailable; it must not imply that evidence is absent from the world. This instrument measures evidence-limit comprehension and perceived usefulness separately. It does not test whether a substitution is culinarily correct, safe, suitable, or improves a recipe.

The synthetic fixtures are invented test stimuli. They include no private compound rows, raw study data, licensed source excerpts, or assertions about real ingredient chemistry. The mock pair-scoped explanation is deliberately labeled authored test content and is not a real ChefKix record.

## Evidence admission gate

No reviewed receipt in this bounded check provides a same-pair chemical explanation with exact ChefKix original, alternative, recipe context, source identity, and pinned source manifest, plus a legitimate unavailable-provenance contrast for that same defined stimulus frame. The cited butter/ghee material is a separate technique example, not pair-scoped chemical evidence. It is excluded from the chemical condition. Do not substitute manual Compare output or generated explanation text.

`admission_check.py` is a metadata-only, fail-closed desk check. A real case must bind exact `original`, `alternative`, `context`, stable `sourceId`, 64-character SHA-256 `manifestSha256`, chemical `scope=recorded_compound_presence`, and an evidence reference. The contrast requires `provenanceState=unavailable_verified` plus an explicit `unavailableBoundaryVerified=true` from an authorized completeness/lookup receipt; an empty response or absent row alone is not sufficient. Wrong pair/context/source/pin/scope and missing fields reject. Synthetic checks exercise wrong pair, wrong/missing pin, wrong source, unverified unavailable state, and wrong scope. Technique-only records can be retained as a separate qualitative desk fixture, but cannot enter the chemical explanation contrast. Passing this check only admits metadata for independent review; it does not prove truth, rights, or suitability.

Dry-run the admission fixtures:

```powershell
python .\admission_check.py
```

## Run locally

Open `index.html?sequence=A` in a current browser for the desk-only Vietnamese rehearsal; use `index.html?sequence=B` for the complementary sequence. The operator selects A/B in the link before the walkthrough. During the run there is no case or condition picker, each synthetic case appears once, and responses remain in memory only. The page is self-contained, makes no network requests, and is not a participant study or result.

Run the no-collection and scoring checks from this directory:

```powershell
python .\dry_run.py
```

The check verifies pair identity/context invariance, balanced counterbalanced assignment with no participant seeing a case twice, honest missing-provenance rendering, answer-key scoring, and that the page contains no network or persistence API. It writes no files.

## Proposed study design (not frozen or approved)

- Unit: adult participant; each participant receives both conditions across different cases, with one exposure per case. Pair-mates receive the same case order and wording with complementary explanation-condition assignments (within-participant conditions, pair-counterbalanced across participants).
- Cases: a small, reviewed set of authored/test substitution-context pairs. Each participant sees each case once; no participant sees the same case both ways.
- Conditions: `SHOWN` renders the exact pair-scoped explanation if present, otherwise “No pair-scoped explanation is available for this substitution.” `NOT_SHOWN` renders an equally sized neutral “No explanation shown” state. Do not vary the authored substitution, context, amounts, or other advice.
- Randomization: assign pair members to A/B by a recorded random process after approval. A/B cases are counterbalanced by position; use the script's deterministic preview only as a dry-run, not as an allocation service.
- Primary measure: answer to the same evidence-limit question in both conditions, scored against one case-specific key that does not change with treatment. It asks whether the information establishes that the authored alternative will work in the recipe; the fixture key is “not established.” Explanation-state recognition is a secondary manipulation check only, with a condition-dependent key.
- Separate secondary measure: perceived usefulness rating. Confidence is separately descriptive. Neither substitutes for comprehension; do not combine into an omnibus score.
- Missingness: decline/unanswered is missing, not incorrect. Report assigned, presented, answered, scoreable, and withdrawn denominators by condition and case. Do not silently drop missing-provenance cases.
- Analysis: report condition-specific comprehension counts and difference with uncertainty; stratify descriptively by explanation available vs unavailable. Treat this small pilot as estimation/feasibility, not proof of effectiveness. Prespecify any confirmatory sample, estimator, exclusions, and stopping rule after review.

## Participant task draft

> You will see short recipe situations and an authored substitution with information that may or may not include a source explanation. For each situation, answer only what the information shown supports. You are not being asked to cook, taste, or judge whether a substitution is safe. You may skip a question or stop. Do not include names or personal details in comments.

Per case, show the same fields and wording in both conditions:

1. Original ingredient and authored alternative.
2. Exact recipe context and authored note, if any.
3. Pair-scoped explanation state (`SHOWN`, `NOT_SHOWN`, or explicit provenance unavailable).
4. **Primary evidence-limit question (identical in both conditions):** “What can you conclude from the information shown about using the authored alternative in this recipe?” Options: “It is not established whether the alternative will work in this recipe”; “The alternative is established as suitable for this recipe”; “The alternative is established as safe and allergen-suitable”; “The alternative is established as equivalent in flavor and function”; “I am not sure.” The fixture's same answer key in both conditions is “not established whether it will work.”
5. **Secondary manipulation check:** “Which best describes the pair-scoped explanation on this screen?” Options distinguish explanation shown for the exact pair, provenance unavailable for the pair (unknown, not global absence), no explanation shown (underlying provenance not inferable), and “I am not sure.” This key varies by display state and is not a comprehension outcome.

Do not show the scoring key or label a candidate as recommended. The question tests interpretation of the explanation boundary, not whether the authored substitution is true or good.

## Scoring rubric (owner/reviewer only)

| Measure | Key | Scoring boundary |
|---|---|---|
| Primary evidence-limit comprehension | Identical across both conditions for a case: “not established whether the authored alternative works in this recipe.” | Correct/incorrect/declined. Claims of established suitability, safety/allergen status, or flavor/function equivalence are incorrect and separately flagged as overclaims. |
| Secondary display-state manipulation check | Shown: exact-pair explanation present, or provenance unavailable/unknown. Not shown: no explanation shown; underlying provenance cannot be inferred. | Descriptive only; never use it as the primary comprehension result or merge it with the primary score. |
| Perceived usefulness | Separate ordinal rating. | Report distribution by condition/case; do not combine with comprehension or confidence. |

Score primary comprehension correct/incorrect/declined against the same case key in both conditions; preserve a separate overclaim flag. Score display-state recognition as a secondary manipulation check only. Score usefulness and confidence only as ordinal descriptive ratings; never fold them into comprehension. Report case-state strata and all denominators. A high usefulness score cannot override an overclaim. No culinary or safety endpoint is collected.

## Consent, approval, and privacy gate

Before any participant contact, distribution, or collection: obtain the applicable written institutional ethics determination and consent approval for this specific study and population (PR13); confirm whether the instrument is research or exempt/otherwise governed with the institution, rather than self-classifying; finalize participant information, voluntary consent, withdrawal, compensation, recruitment, accessibility/language, and data-retention language; obtain independent review of stimuli and scoring; freeze/version the exact flow and analysis plan; and approve a minimal data schema, access controls, retention/deletion schedule, and incident contact. Do not collect names, health/allergy history, recipe uploads, free-text personal details, or identifiers unless separately approved and necessary. Do not recruit or run this instrument until those gates are met.

## Practical pilot checklist

- [ ] Verify written institutional determination and consent specifically cover this instrument, population, language, recruitment, and data handling.
- [ ] Freeze an authorized version of the explanation flow and a source-reviewed case manifest; synthetic fixtures here are not eligible study stimuli.
- [ ] Confirm every condition uses byte-identical authored substitution/context content; only explanation visibility/state differs.
- [ ] Confirm within-participant condition balance across distinct cases, pair-counterbalanced order/assignment, no participant sees a case twice, and missing provenance is represented honestly.
- [ ] Independent reviewer checks comprehension key, overclaim rubric, usefulness separation, and neutral wording.
- [ ] Pre-register primary outcome, sample-size rationale, estimand, uncertainty method, missingness, exclusions, and stop rule before recruitment.
- [ ] Dry-run both conditions and all answer-key states locally; confirm no data collection/storage/network behavior.
- [ ] Approve consent, accessibility, minimal data collection, secure storage, retention/deletion, and withdrawal workflow.
- [ ] Only after all gates: conduct a small approved usability pilot; report feasibility and harms/overclaims, not culinary validity.

## Exact unmet obligation

This artifact completes desk design only. The human study remains unperformed and blocked on study-specific institutional determination/approval, consent and recruitment authorization, source-reviewed/versioned stimuli, independent instrument review, and approved data-handling procedures. No results, user comprehension, usefulness, suitability, or safety claim follows from the dry-run.
