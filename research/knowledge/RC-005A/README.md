# RC-005A — European Robot Compliance Knowledge Graph

Status: research candidate; editorial HOLD. Historical source snapshot: 17 December 2026. Parent commit `e9de1264316d0428659343c296b35dc6afe0d710`. This milestone creates a deterministic, typed property graph, not a normative ontology release, legal reasoning engine or production database.

## Canonicality

[inputs.json](inputs.json) pins 29 exact files in the existing corpus, review, standards, architecture and monitoring registers. The builder checks Git blob identities and computes SHA-256 commitments. Existing record IDs are preserved (including RC-C-001–091, RC-STD-001–034, F01–F06 and CH-01–12). RC-C-092/S22 and RC-STD-035 are separate proposed candidates, not admissions. Grouping and locator IDs are deterministic hashes in explicit namespaces; edges carry predicate, epistemic class, source input and exact JSON pointer. Grouping is by exact declared string within its own namespace, not semantic equivalence. Generated JSON is a disposable read-only projection, not a second editable corpus. No new schema migration or service.

## Semantic boundaries

- Legislation, working source versions, source locators, claim and internal review are separate. The article/annex inventory is navigation, not a complete legal extraction. Locator strings retain exact supplied wording; no implicit equivalence between parent articles, subclauses or editions.
- EHSR mappings, operator duties, documents, retention rules, categories and modules are candidate links. Complete machinery and partly completed machinery routes may be alternatives. A link or missing edge never determines applicability, legal sufficiency or operator responsibility.
- Risk labels belong to individual fictional scenarios. The synthetic dependency fixture is isolated from other nodes: its functions and evidence are not deployed safety functions, physical measurements or approved engineering evidence. Evidence requests are explicitly NOT_COLLECTED.
- Standard family, edition, publisher expectation, national adoption, OJ row, exact EN reference set and legal act are distinct. All 15 OJ observations concern the Directive 2006/42/EC snapshot; earlier/partial references remain labelled, zero MR citations asserted. No inferred clause coverage, actual legal effect or product presumption.
- Architecture relations are thematic research proposals with open owner gaps, not evidence of implementation. Monitor relations are review-impact hints, not a complete dependency graph. An announced OJ date remains a watch event, not publication. No network access, runtime dependency or automatic CMS admission.

## Query and export

From repository root, using Python 3.11+ standard library:

```sh
python research/knowledge/RC-005A/graph.py stats
python research/knowledge/RC-005A/graph.py query standard RC-STD-035
python research/knowledge/RC-005A/graph.py query standard RC-STD-009
python research/knowledge/RC-005A/graph.py query requirement RC-EHSR-024
python research/knowledge/RC-005A/graph.py query scenario F03
python research/knowledge/RC-005A/graph.py query scenario CH-03
python research/knowledge/RC-005A/graph.py query claim RC-C-005
python research/knowledge/RC-005A/graph.py query impact RC-MON-02
python research/knowledge/RC-005A/graph.py export --out rc-kg.json
python research/knowledge/RC-005A/graph.py verify rc-kg.json
python -m unittest discover -s research/knowledge/RC-005A -p 'test_*.py' -v
```

All query results contain explicit edges, original provenance, graph digest and HOLD scope. Named queries permit only enumerated one/two-hop paths; neighbors is one hop. No automatic transitive legal or safety inference. Unrecognized IDs or wrong query kind fail closed. Export verification regenerates exact bytes, not just a self-reported digest. Existing research CI produces a temporary graph artifact; source inputs remain canonical.

## Next architecture step

RC-005A.1 can reconcile this offline projection with the shared CMS owner through a read-only import contract and separate editorial projections. RC-006A may consume the graph via explicit navigation queries, retaining unresolved conditions rather than automatically deciding conformity. A future graph database or vector/search index is a derived optional implementation, not a replacement for versioned source custody. No Supabase, Vercel, OpenRGD or runtime changes are made here. No fresh legal source verification or independent specialist review performed.
