# RC-012A.3 — Semantic entities and structured data

Candidate on v0.6, 19 December 2026. A single static adapter reads the existing public HTML, catalogue, profiles and monitor projections. It does not create an editable knowledge graph, database schema, CMS tenant or second SEO authority. The Italia Robotica repository already documents a shared `seo` schema; future shared CMS/SEO owner admission must reconcile these public identifiers rather than create duplicate entities. Existing production build remains unchanged.

## Entity contract

- Stable project IDs: `https://robotcompliance.eu/#organization` (independent research initiative, not a registered-company or certification claim) and `https://robotcompliance.eu/#website`. Full definitions on home and About, identical references across the site.
- Each of 14 canonical pages has `#webpage`, metadata derived from its actual H1, description and canonical. 13 BreadcrumbLists (home omitted), 4 CollectionPages with ordered lists: profiles (5), standards (14), regulations (8), monitor (9).
- Five robot application topics use each profile canonical plus `#topic`; the humanoid research page refers to the same humanoid topic. Profile topics are descriptive, not legal categories.
- Catalogue lists describe documentary entries, keeping publisher lifecycle labels, observed dates and original links. Monitor entries are documentary observations, including pending announcements, never schema Event or fabricated publication dates.
- About adds visible links to Italia Robotica and the OpenRGD standard repository and expresses them via relatedLink. GitHub research repository and the existing Paky atlas reference are contextual links. No sameAs, corporate ownership, parentOrganization, founder/author, certification, review/rating, or legal-entity identifiers inferred. No unapproved research corpus data.

## Validation

Google recommends JSON-LD and requires representation of visible page content, with no misleading affiliations: [general policies](https://developers.google.com/search/docs/appearance/structured-data/sd-policies), [organization](https://developers.google.com/search/docs/appearance/structured-data/organization), [breadcrumb](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb). Schema.org terms describe entities, not ranking or AI citation guarantees.

Run the existing profiles build and the semantic adapter in disposable directories. Default candidate remains noindex/no sitemap; release-shaped local artifact is used for SEO parity tests but the reserved rc-public output is rejected until release admission. Tests verify canonical IDs, graph closure, ordered lists, source link parity, HTML-safe JSON, visible baseline parity, no internal data, browser navigation/script compatibility and existing offline SEO guard (JSON-LD absence should be zero on the semantic output). External Google Rich Results Test and URL Inspection, human review and production deployment remain separate. No runtime network, CSP relaxation, new services or verification tokens.

```sh
python3 -m unittest discover -s portal/RC-012A -p 'test_semantic.py' -v
python3 portal/RC-012A/build.py --out rc-semantic-preview
python3 portal/RC-012A/build.py --release-shape --out rc-semantic-release
```

## RC-012A.3A — Public semantic release v0.6.1

The explicit `--release` entrypoint is the only production build for this increment. Default preview remains noindex with no sitemap. Full minimal Organization and WebSite definitions now appear consistently on all 14 pages with the same stable IDs; both humanoid pages define the same descriptive topic locally. Reference closure is checked per page and across pages, with consistent overlapping definitions. This is repeated static representation, not duplicated master records. Google does not require Organization markup on every page; the consistent minimal definitions are for self-contained graphs. Keep existing HTML (except the documented About links), scripts, CSP, routes, sitemap, robots, database, DNS and monitor unchanged. The 404 remains noindex and unmarked. Existing CI validates both historical builds and this exact release; hosted preview and canonical postflight are required. Google URL Inspection reflects Google's last crawled version, not a live rich-results validation; external Rich Results Test and shared SEO owner reconciliation remain separate.
