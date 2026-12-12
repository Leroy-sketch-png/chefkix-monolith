# M-01 local runtime checkpoint — 2026-12-12

**Status: OPEN.** The code-level identity/evidence path is healthy under focused regression tests, and the local AI service now reports its configured model correctly. No new substitution generation request was sent. The required real, unchanged Cook Now proposal has not yet been observed on the current defaults.

## Revisions and runtime

- FE default: `main@65451f856b017b8769b9f395b0053af05e9b9cc5`.
- Monolith checkout before this report: `master@568d2a2`; it contains the required identity/evidence code at `e82e635`. The tracked application-source diff after `e82e635` is empty.
- AI-service default after push: `main@522e216`, including lead commits `c4b6313` and `03f3b80` plus the health metadata fix in `522e216`.
- The local AI container was rebuilt from that checkout and is healthy at image `sha256:647a1a04b8e2f7e4fcb044d65cbaa5462b0f76a863753618f64a7da7bb783a20`. `/health` now reports configured model `gemini-2.5-flash`, multi-provider mode, and one available provider. MongoDB, Typesense, and PostgreSQL remained running; only the AI service was recreated.
- Runtime configuration has no dedicated free-only substitution route enabled: `SUBSTITUTION_OPENROUTER_FREE_ONLY=false`; dedicated and shared OpenRouter keys are unset; the Google provider key is configured. No secret values were read into this report. A free allowance for that Google project cannot be verified from the container.

## Fix made

The AI health response model had a hard-coded fallback of `gemini-2.0-flash-exp`; both `/` and `/health` omitted the deployed setting, so the public health payload reported the wrong model while inference settings were `gemini-2.5-flash`. The fallback is now required at response construction and both handlers supply `settings.gemini_model`. This is operational metadata only; proposal generation behavior was not changed.

## Verification

- AI service: `pytest tests/test_health.py tests/test_substitution_free_route.py -q --no-cov` — **53 passed**, 2 dependency warnings. `black --check` passed for the three changed files.
- FE `main@65451f8`: three focused Jest suites — **95 passed**; `tsc --noEmit` passed.
- Monolith focused Java graph/identity/auth tests: **34 run, 0 failures, 0 errors, 3 skipped**. The opt-in real pinned FooDB artifact test for Butter `667` → Coconut oil `973` and unresolved Vegetable oil control passed separately: **1 passed, 0 skipped**.
- The FE Playwright walkthrough could not launch because this environment has no Playwright Chromium executable. All six selected desktop/mobile cases stopped at `browserType.launch`; no UI assertion ran. This is a missing runner binary, not a detected application assertion failure.
- The prior 2026-12-11 real Cook Now result proposed Coconut oil and displayed the exact graph pair, but used AI image source `662036e`, so it remains historical diagnostic evidence and does not close the current-default gate.

## Remaining M-01 gate

Run one unforced real Cook Now proposal on FE `65451f8`, monolith identity/evidence `e82e635`, and AI service `522e216`; record the unchanged provider proposal, exact mapped IDs, provenance, and visible same-proposal evidence. Do not force a candidate or claim suitability/safety. An unmatched/ambiguous branch remains unobserved unless it naturally occurs.

The current runtime has no dedicated free-only route, and the Google project's tier/remaining free quota is not visible to MEMBER. Do not issue the generation request until that quota is verified; no paid request is authorized. M-01 remains open meanwhile.
