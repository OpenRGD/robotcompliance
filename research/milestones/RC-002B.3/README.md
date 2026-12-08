# RC-002B.3 — AI & Substantial Modification Research
Research candidate v0.1 | 2026-12-07 | English canonical data

Additive package for robotcompliance.eu. It preserves all earlier source IDs and claim schema. The working law baseline is consolidated 2023/1230 and 2024/1689 of 27 July 2026; authentic OJ acts govern. It is not legal advice, machinery certification, a real robot assessment or a release authorization.

## Contents
- `legal-register.psv`, `new-claims.json`: 12 incremental candidate claims RC-C-080–091; prior legal claims are referenced rather than overwritten.
- `scenarios.psv`, `change-scenarios.json`: 12 change review cases linked to F01–F06 and existing EHSR/document/operator/module records.
- `change_screen.py`: tri-state research-only screens for MR Art 3(16), AI Act Art 6(1), AI Act Art 3(23) / 43(4) (only when separately reviewed as directly applicable), and certificate/QMS review. Art 17/18 operator responsibility remains owned by B.2 navigator; no duplicated role engine. No deployment function.
- `graph-fixture.json`, `graph-vectors.json`, `experiment-results.json`: invented dependency graph, 10 labeled cases, comparison against direct-edge-only and full review baselines; deliberate missing-edge counterexample. H-RC-01 pilot, not real validation.
- `research-notes.md`, `source-audit.md`: legal and scientific boundaries, proposed change record and review workflow.
- `baseline-lock.json`, `sources.json`, `research-claim.schema.json`, `build.py`, `validate.py`, `validation-report.json`, `manifest.sha256.json`: reproducibility and custody.

## Reproduction
Python 3 + jsonschema. Supply the directory containing the four earlier ZIP archives:
```
python validate.py /path/to/baselines
```
To regenerate JSON outputs using the locked baselines: `python build.py /path/to/baselines`. This refuses differing baseline hashes. The lock itself is a build-time record; a different corpus requires an approved revision. `manifest.sha256.json` covers package files except itself. The recorded validation report is generated before the manifest; normal validation verifies it too.

No new source IDs, external service, repository, CMS, deployment, robot execution or database mutation. Independent legal and qualified safety-engineering review, verified OJ snapshots, standards coverage, and an external experimental benchmark remain open.
