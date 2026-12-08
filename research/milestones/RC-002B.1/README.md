# RC-002B.1 — Essential Health & Safety Requirements Deep Mapping
**Research candidate v0.1 | 2026-12-07 | English canonical data**

Additive package for Robot Compliance, grounded in Annex III of Regulation (EU) 2023/1230, working consolidated version `02023R1230-20260727`. It is not a legal opinion, certification, assessment of actual machinery or an operational safety controller. The general date of application is 20 January 2027, subject to statutory exceptions and transition rules (Arts. 52–54). The authentic OJ acts control; the consolidation is a documentation aid.

## Deliverables
- `ehsr-register.json` and `ehsr-register.csv`: 164 section/definition/principle-level entries + 79 selected deeper mappings; every entry contains a source locator, a research scope question, proposed evidence and an explicit negative/gap case. Definitions are classified separately from requirements.
- `annex-iii-inventory.json`: 202 manually transcribed navigation nodes including structural headings (38), mapped entries (164) and all six chapters. Heading nodes are not additional operative requirements. Parts A/B and definitions are included; not all lettered paragraphs are decomposed. Exact independent completeness comparison remains pending.
- `new-claims.json`: 15 candidate claims RC-C-049 through RC-C-063 (14 legal facts and one hypothesis); previous claims RC-C-001–048 are retained, not re-issued. `research-claim.schema.json` is byte-identical to RC-002B.
- `scenario-review-queue.json`: focus mappings for the six existing fictional scenarios, no final applicability or conformity judgments.
- `research-notes.md`: priority distinctions, technical evidence model and hypothesis H-RC-02.
- `source-audit.md`: source provenance and retrieval limitations.
- `section-workbook.psv`, `critical-workbook.psv`, `build.py`: human-curated source inputs and reproducible transformation.
- `baseline-lock.json`, `sources.json`, `manifest.sha256.json`: prior package fingerprints, preserved source registry and package integrity.
- `workflow-vectors.json`, `validate.py`, `validation-report.json`: reproducible structural and workflow guard tests (not tests on robots, or legal determinations).

## Reproduction
With Python 3 and jsonschema installed, run:

```
python validate.py /path/to/RC-002A-research-foundation.zip /path/to/RC-002B-machinery-research.zip
```

To regenerate data from the human-curated workbooks, use `python build.py` with the same two paths. This preserves current ordering and assigned IDs; do not reorder/reissue IDs after adoption. Re-run validation and update the manifest only for a new explicit package revision. Neither this package nor its schema has been adopted by a database or shared CMS. Independent legal and qualified safety-engineering review remain release gates. No standards have been asserted as harmonised and no tests have been executed on actual machines.
