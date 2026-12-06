# M-D Kaggle installer failure triage — 2026-12-06

## Reported failure

The supplied Kaggle installer log says its pip phase requested `en-core-web-lg==2.2.5`, then reported no matching distribution and stopped micromamba environment creation. No environment creation or GISMo run was started during this check.

## Check within the three repositories

- AI-service dependency definitions checked: `requirements.txt`, `requirements-detector.txt`, `requirements-runtime.txt`, `requirements.lock`, `requirements-runtime.lock`, `pyproject.toml`, Dockerfiles, and `Makefile`. None mentions `en-core-web-lg`, `en_core_web_lg`, or a spaCy model pin.
- AI-service source search found only a generic spaCy `load_model()` hook in `src/services/ner.py`; it does not select or pin this model.
- Searches of monolith and frontend source/config files found no matching model package pin.
- Revisions checked: monolith `996ae2b`, AI service `6209795`, frontend `d8e1ec81`. The AI `.gitignore` local modification was preserved.

## Finding and limits

The failing requirement is not represented in the dependency manifests or source/config files of these three checkouts. The available log excerpt does not identify the Kaggle notebook cell, generated environment file, package index configuration, or exact pip command that emitted the pin. There is therefore no evidence-based in-repository dependency edit to make yet. The exact Kaggle environment-creation cell or generated YAML/requirements file is needed to locate and correct the source of the invalid requirement. No model URL or alternate package source was guessed.

## M-D disposition

This installer failure does not authorize rebuilding the environment or rerunning GISMo. The existing M-D gate still requires recovery of the four owner-held JSONL outputs (or an owner recovery disposition) and a current resource/authorization check before execution. No files were downloaded, no private storage was accessed, no test or reproduction script was run, and no benchmark result was generated.
