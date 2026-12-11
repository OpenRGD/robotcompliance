# RC-003A — Technical Standards Registry

Baseline: e33b4a6bc8f604f5c65ad5a00f3d16fa065bbb18. Catalogue observation date: 2026-12-11. Status: public research candidate; editorial HOLD.

## Registry and lifecycle

34 selected records: 24 published documents (including technical specifications/reports and consolidated IEC editions), 10 unpublished draft or under-publication projects. This is a targeted registry, not a comprehensive standard collection. `standards-registry.json` is the authoritative new research delta for this milestone. Historical source IDs S12–S16 are linked where available; RC-C-007/008 and the prior review remain unchanged.

ISO/IEC catalogue metadata and original short scope summaries only. Published, under development and under publication describe publisher status. No purchased standard, full text, clause-level conformity assessment, verified EN adoption, OJ legal effect or product applicability is asserted. For example, ISO 13482 ed. 2 is still under publication; ISO/CD 25785-1 and ISO/CD 26264-1 are draft projects. For ISO/FDIS 13849-2 catalogue views vary between FDIS and earlier DIS stage; the FDIS view is recorded with uncertainty. Stage changes are new observations, not silent replacements.

Future data model:
- Stable family and edition identity; immutable catalogue observation with date, issuer, URL and lifecycle state.
- EN adoption as a separate entity (edition, national publication, amendment identity).
- OJ citation per legal act, exact EN reference, decision and date, applicable/withdrawal dates, restrictions and covered requirements; distinguish Commission informational index from authoritative OJ act.
- Product applicability review per intended use, environment, operator role, configuration and time.
- Candidate engineering mapping and evidence reference; separate legal review and editorial release.

RC-003B will populate EN/OJ links only from verified authority. Do not infer harmonisation from publication, draft stage, ISO/EN similarity or the Commission's preparation note. Keep the prior 91 claims and the RC-002B.4 correction unchanged.

## Research outputs

- [Registry](standards-registry.json)
- [Architecture alignment](architecture-alignment.json): 12 candidate decisions and six scenario screens. All are non-actuating proposals; no new runtime service.
- [Architecture research handoff](ARCHITECTURE_HANDOFF.md)
- [Validator](validate.py): standard-library, offline checks and negative controls; not legal or engineering validation.

## Source and rights boundary

Official public ISO/IEC catalogue URLs are supplied for each record, plus the TC 299 committee watch. No standards text, proprietary tables, numerical safety thresholds or access credentials are reproduced. Full authorised document review and specialist review remain pending. No licence, legal approval, safety approval, CMS admission or operational release is implied. Source verification covers the catalogue records observed in this session, not a comprehensive amendment, EN adoption, OJ or national-law audit.

Run `python research/standards/RC-003A/validate.py` from the repository. The frozen-corpus CI remains authoritative for previous milestones.
