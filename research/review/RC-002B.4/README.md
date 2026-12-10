# RC-002B.4 — Critical Research Review & Editorial Preparation

Date: 2026-12-10. Baseline: `db119500ef7e38b5535839eccf1b3de2822fed8b`. Status: internal critical desk review completed; source gaps and independent specialist review remain open.

## Findings

- All 91 frozen candidates received individual review observations. No original archive, snapshot, source registry, claim index or custody tag is changed.
- **Correction notice: RC-C-005 uses the obsolete date.** OJ L 2026/90364 of 7 May 2026 corrects Article 2(1) of Directive 2024/2853: the relevant EU temporal scope is products placed on the market or put into service after 8 December 2026. The transposition date is a different event. No national-law review has been performed. See [official corrigendum](https://eur-lex.europa.eu/eli/dir/2024/2853/corrigendum/2026-05-07/oj/eng) and the proposed RC-C-092/S22 successor in the review JSON. Do not use RC-C-005 as current guidance. This finding does not automatically supersede or admit any original claim in the frozen corpus.
- The machinery general application date remains 20 January 2027; use corrected Article 54 and distinguish earlier provisions and Article 52 transition.
- AI Act dates in Article 113 concern defined provisions, not all AI obligations. Read Article 2(2) Section B scope with Article 6 and the sectoral amendment of machinery Articles 8, 20(10), 47. Future delegated requirements and standards must not be assumed available.
- Part B Module A needs actual design and construction according to category-specific qualifying references covering all relevant EHSRs; do not equate mere coverage mapping with compliance.
- For substantial changes, keep the Article 17 operator gate distinct from Article 18 and from approved-type/quality-system review. Article 3(16) has cumulative conditions followed by two alternatives; they are not both required.
- The Commission still reports preparation of the first new Machinery Regulation standards list; this review is not an exhaustive OJ search and makes no negative existence assertion. ISO 10218-1/-2:2025 catalogue metadata are published; ISO 13482 edition 2 is still under publication in the retrieved catalogue. ISO 12100 and ISO 3691-4 revisions are in development. No full protected standards or harmonisation status are claimed.

## Coverage

| Desk-review disposition | Count |
|---|---:|
| excerpt_corroborated | 36 |
| clarification_required | 14 |
| exact_locator_pending | 29 |
| interpretation_only | 9 |
| hypothesis_only | 2 |
| factual_correction_required | 1 |
| Total | 91 |

An excerpt-corroborated row has a matching official excerpt for the core assertion, not a full legal review. Clarification rows need revised scope or locators; exact-locator-pending rows retain unresolved retrieval. Interpretation and hypothesis rows are not law. Correction-required flags conflicting authoritative evidence. All 91 rows and the proposed successor remain HOLD. No specialist reviewer or approval receipt has been created. Source retrieval was via official indexed HTML results; direct full-document access was not reliably available, including some EUR-Lex views. No full-text source hash or access timestamp beyond the date is asserted. Do not mistake the frozen source registry's historical dates for current validation.

## Files

- [Review register](critical-review.json): per-claim digest, original locator, evidence and next action; triage of all 21 source IDs; proposed source and claim delta.
- [Editorial plan](editorial-plan.json): seven English working outlines linked to existing claim IDs; no public-portal content or release manifest.

## Reproduction and follow-up

Existing `python tools/verify_custody.py` and negative controls cover frozen baseline integrity. The new review JSON was structurally checked at creation (91 IDs in exact baseline order; all original digests copied from the verified index; all evidence references resolved; all records HOLD; exactly one correction; seven outlines referencing valid IDs). This does not certify substantive accuracy. A later source audit must retrieve missing exact locators and check any new legislation, national implementation, rights, and actual independent human reviews. No CMS, production website, database, deployment, or robot safety decisions are authorised by this milestone.
