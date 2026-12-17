# RC-005A.1 — Semantic Query & Shared CMS Contract

**Candidate / offline / review only.** Graph release `cd9e46c878eacc77dace7cabfe97715d50af7d49`; exact graph SHA-256 `1f144296049ebf4a0cdd3f1befaab3e4656aa76eabbfb1217165de5b37296169`; source snapshot 2026-12-17. This increment reuses RC-005A as-is. No second graph, database, CMS, identity system, public gateway or legal decision engine.

## Consumer contract

[request.schema.json](request.schema.json) is a closed request ABI. Three operations:
- **search:** exact ID or deterministic all-token label matching, optional declared kind, explicit offset and limit (1–50). Not semantic embeddings, natural-language legal reasoning, current-law search or exhaustive discovery. No match means no recorded match.
- **inspect:** explicit RC-005A mode and node ID, bounded page of edges with root and every endpoint, exact provenance (source file, JSON pointer, Git blob and SHA-256). No unconstrained traversal or graph inference. Total counts describe this query, not applicability.
- **prepare_outline:** one of the seven existing RC-P001–007 IDs; returns an outline-only editorial preparation packet conforming to [outline-packet.schema.json](outline-packet.schema.json). No article body, CMS actor, site/content/version ID, permission or publish request.

All requests require the exact graph digest. Regenerate the graph from original pinned inputs on startup; refuse drift rather than serve an incompatible snapshot. Requests bounded to 8 KiB, packets to 512 KiB, responses to 2 MiB. Pagination is meaningful only on the exact immutable graph. Derived outputs are deterministic. No network or arbitrary external input source, external URL fetch, executable query language or write action. Structured response envelope contains version, graph and source baseline, authority and limitations, with root/edges/nodes or search items. The outline has its own closed schema and digest. Unknown fields, operations, scopes and malformed input are rejected. There is deliberately no public-delivery operation or generic publish adapter. A digest is not identity or authorization.

A source locator is not verified legal interpretation. A claim remains a candidate; the obsolete date in RC-C-005 is not returned as a usable quotation, and RC-C-092 is still a proposed successor. The original source remains preserved. All 15 OJ row observations remain under the Machinery Directive. No inferred MR coverage. Evidence requests and scenario risks remain uncollected or fictional. No source was re-researched in this milestone.

## Shared CMS reuse

The packet is a **consumer-side preparation envelope**, not a new CMS schema, import RPC or admitted CMS contract. The target domain is a logical proposed destination, not a registered site identity or authorization. The existing shared CMS owner must map it to its reviewed site/content/source/version procedures and existing authenticated editing surface. Do not copy graph nodes or claims into editable CMS tables or infer verified sources from research observations. The packet supplies title, language, research angle, open questions, exact candidate claims and source/locator bibliography. Source rows are explicitly unverified for CMS; no verification timestamp. Use separate owner-approved mapping and source review. No rights/attribution approval follows from preparation.

Before any actual draft: establish canonical site identity/domain and alias scope, independent site membership and draft admission, approved existing post/draft and source-attestation semantics, exact current version and concurrency controls, actual authenticated actor and isolation tests. No publication, indexing, catalog entity-type expansion, site registration or direct DB access requested by this increment. Existing shared CMS delivery remains sole authority for public editorial content. Research queries are offline/private-consumer candidates; public serving of even research responses requires a separate reviewed delivery scope. Review-only owner handoff is separate from the public consumer contract; no private owner implementation is reproduced here.

## Reproduce

Use the repository's existing Python 3.11+ research dependencies (`requirements-research.txt`, including jsonschema).

```sh
python -m unittest discover -s research/knowledge/RC-005A.1 -p 'test_*.py' -v
python research/knowledge/RC-005A.1/semantic.py execute research/knowledge/RC-005A.1/example-request.json
python research/knowledge/RC-005A.1/semantic.py export-outlines --out-dir rc-outlines
python research/knowledge/RC-005A.1/semantic.py verify-packet rc-outlines/RC-P001.json
```

The example is a bounded standard lookup. Generated packets are temporary CI artifacts, not a new canonical copy. Verification rederives the exact packet, not only its self-reported digest. Existing research CI tests query pagination, endpoint closure, exact provenance, stale snapshots, unsupported publication, cross-site injection, tamper and false attestation, and all seven outline packets. No actual CMS, authenticated consumer, browser, migration or deployment test has been executed by this contract. No production or runtime change.
