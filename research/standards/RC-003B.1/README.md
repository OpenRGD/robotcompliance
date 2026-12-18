# RC-003B.1 — Official Journal Intake & Standards Catalogue Expansion

19 December 2026. **Prepared / AWAIT_AUTHENTIC_OJ.** The Commission reports adoption on 16 December, announcement on 17 December, and expected OJ publication on 31 December. The preliminary PDF link was observed but the download could not be retrieved in this session. No authentic final act, identifier, annex or row has been obtained. See [observation.json](observation.json) and the existing [intake plan](../RC-003B/MR_OJ_INTAKE.md).

## Use the existing workflow

The existing RC-004A daily monitor watches EUR-Lex and the Commission machinery MR index, including RC-WATCH-MR-OJ-01. It supplies discovery signals only. No second monitor, new database, API, CMS or deployment. The existing public catalogue v0.2 and immutable graph inputs remain unchanged.

### Intake on actual publication

1. Obtain the authentic act and complete annexes from EUR-Lex; record exact act number, CELEX, ELI, actual publication date, and any effective date from the operative text. Retain the original bytes and SHA-256 in lawful source custody. The source contract identifies a declared source; it does not authenticate a local file or prove completeness.
2. Save official English HTML in UTF-8. Run the scanner to inventory actual table/row/cell positions and hashes. If only PDF, non-tabular or merged/nested annex layout is available, qualify a format-specific extraction adapter against the authentic source. Do not silently flatten merged cells or fabricate rows.
3. Create a mapping JSON with `schema: rc-oj-intake-v1`, source fields and one map per actual annex table. Indices are 1-based. Set `expected_rows` to the observed table row count; identify reference, number, restriction and coverage columns; set optional columns to null if absent. Record every skipped row and reason explicitly. The mapped reference is the whole cell; mixed titles, unusual reference syntax and complex sets are retained for review, not parsed into presumed editions.
4. Produce the candidate and derived internal catalogue. Match against 15 selected MD reference observations by exact whitespace-normalised text, preserving earlier editions and partial sets separately. Screen all 34 original editions plus EN 50742. A difference from this limited baseline is not proof of an addition or omission from the full MD/MR lists. Unknown restriction/coverage stays unknown. No effective dates inherited.
5. Check every annex and row count against the authentic document (including non-table clauses, restrictions, footnotes, amendments and withdrawals), source/rights and specialist review. Only then create a new versioned, explicitly reviewed public projection for the existing Standards Explorer. No automatic publication or graph repin.

### Commands

```sh
python3 research/standards/RC-003B.1/intake.py scan official.html --out inventory.json
python3 research/standards/RC-003B.1/intake.py intake official.html mapping.json --out rc-mr-candidate
python3 research/standards/RC-003B.1/intake.py search rc-mr-candidate/catalogue.json --query "10218" --limit 50
python3 -m unittest discover -s research/standards/RC-003B.1 -p 'test_*.py' -v
```

Source kind: OJ_ACT requires an exact English implementing-decision ELI and matching CELEX, publication no later than observation. PRELIMINARY requires Commission download provenance and null act/publication dates (strip tracking query from origin record; hash actual downloaded bytes). SYNTHETIC is restricted to example.invalid. All three are HOLD, and none authorises actual operation, publication or legal conclusions. See [mapping.example.json](mapping.example.json) for the shape; values are synthetic, replace with actual data only after retrieval. The hash is a content commitment, not authority. Outputs are local, created exclusively and never consumed by public build or CMS.

CI tests baseline integrity, table/row commitments, exact vs older/partial references, chronology and identity, missing/different layout, ambiguous references, duplicate sets, review states, and a deterministic 800-row synthetic workload with bounded search. Real MR ingestion, authentic-document extraction and the full legal comparison remain NOT RUN. The 800 synthetic rows are not standards or a preview of the announced list.
