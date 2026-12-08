# RC-002B.2 — Economic Operator & Conformity Assessment
**Research candidate v0.1 | 2026-12-07 | English canonical data**

Additive research package for Robot Compliance. Working text: consolidated Regulation (EU) 2023/1230 of 27 July 2026 (`02023R1230-20260727`). General application begins 20 January 2027, subject to statutory exceptions, transition and subsequent changes. Authentic OJ acts govern. Not a legal opinion, conformity declaration, assessment of actual equipment, release control or certification service.

## Deliverables
- `operator-register.json/.csv`: 64 role/event research rows covering Articles 10–19, including own-brand and modification boundaries. Paragraph groups are research units, not a purported count of legally independent duties.
- `document-register.json/.csv`: 68 document slots covering Annex IV A/B letters and risk subpoints, Annex V A/B numbered fields, Annex XI assembly information; conditions and negative examples are retained.
- `annex-i-register.json`: 25 principal categories plus 8 explicitly numbered subcategories; navigation labels only, not a replacement for classification against the legal text.
- `module-register.json`: 23 mapping rows covering A, B, C, H, G (Annexes VI–X). B+C is the complete ordinary combined route, not B alone.
- `ehsr-document-crosswalk.json`: one navigation record per existing RC-002B.1 EHSR entry, with context-only definitions and conditional document slots; no assigned applicability or conformity.
- `retention-register.json`: 18 proposed retention classes and event anchors, including prior safety-history references. Distinct from operational deletion rules; no automated deletion.
- `new-claims.json`: RC-C-064 through RC-C-079, 16 candidates; 63 earlier claims preserved by hash/ID. One new research hypothesis H-RC-03. No rewrite of the shared claim schema or source registry.
- `scenario-review-queue.json`: preserved F01–F06 IDs and unresolved role/route questions.
- `navigator.py`, `vectors.py`, `decision-vectors.json`: deterministic research-only role and ordinary-route screen plus evidence-presence guard. Inputs are fictional reviewed propositions or human-supplied evidence references, not verified evidence. No route auto-selection or release authorization. No network, database, actual assessment or signing.
- `source-audit.md`, `research-notes.md`: source audit, legal distinctions, gaps and research protocol.
- `*.psv`, `build.py`, `baseline-lock.json`, `build-summary.json`, `validate.py`, `validation-report.json`, `manifest.sha256.json`: reproducible transformation, tests and custody metadata.

## Reproduction
With Python 3 and jsonschema installed, from this package directory run:

```
python validate.py /path/to/RC-002A-research-foundation.zip /path/to/RC-002B-machinery-research.zip /path/to/RC-002B.1-ehsr-research.zip
```

To regenerate data, run `python build.py` with the same three paths. The original source workbooks preserve row order; do not reorder/reissue IDs after adoption. A new approved baseline revision is needed before changing the lock, reissuing the manifest or adopting a contract. `validate.py` verifies the manifest and structural/decision tests but does not establish legal correctness. `validation-report.json` is the recorded build-time run. Independent legal and qualified safety-engineering review, current standard/notification verification, and integration with the existing CMS remain release gates. No website, repository or Supabase changes were made.
