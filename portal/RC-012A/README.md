# RC-012A.1 — Technical SEO & indexing baseline

Baseline: v0.6, main c703d5f00a2b46e70ba9e7450d6b1a77085f32e8, 19 December 2026.

Hosted documentary checks: 14/14 canonical pages served with one H1, title, description, self-referencing canonical and index,follow; robots.txt links the 14-URL sitemap. No JSON-LD observed on the 14 pages. This is eligibility and metadata evidence, not proof of Google indexing or ranking. Existing CI on main succeeded. No live HTTP status/redirect-chain audit is asserted by this check.

## Domain property inventory

Create six Google Search Console Domain properties (DNS verification; www is included). Only robotcompliance.eu is the content host.

| Domain | Permanent redirect policy |
|---|---|
| robotcompliance.eu | Canonical host; www preserves path |
| roboticcompliance.eu | Canonical host, preserve path |
| roboticscompliance.eu | Canonical host, preserve path |
| humanoidcompliance.eu | /humanoids |
| robotregulation.eu | /regulations |
| robotstandards.eu | /standards |

DNS authority: registrar-servers.com (Namecheap), not Vercel. Add only the verification records issued by Google to the appropriate DNS zones, preserving all existing records. No separate sitemap for redirect-only aliases; submit https://robotcompliance.eu/sitemap.xml on the canonical property. Property creation/verification and sitemap submission are owner actions; this repository contains no verification tokens or account identifiers. The initial technical baseline does not attest those actions.

## Reproducible guard

`python3 portal/RC-012A/audit.py rc-profiles-release --out rc-seo-evidence/report.json`

CI runs against the exact release output, checking sitemap coverage, unique titles/descriptions, language, H1, canonical, robots, internal destinations and fragments, reachability, 404 exclusion and configured redirect policy. Missing JSON-LD is advisory until semantic entities are implemented. Keep the existing public build, monitor, CMS, DNS and Vercel settings unchanged.

## Next

1. Verify six domain properties and submit the canonical sitemap; bind only the canonical project in OpenSEO.
2. Research English-language query clusters by actual market, with measured search demand and overlap.
3. Add source-grounded structured data and strengthen contextual links; review GEO discovery without claims of AI citation guarantees.
4. Read Search Console once data is available; distinguish verified properties, sitemap acceptance and indexed pages.

## Structured data

See [RC-012A.3 — semantic entities](SEMANTIC-ENTITIES.md). Candidate only; shared SEO owner reconciliation and production admission remain separate.

## GEO discovery

See [RC-012A.4 — GEO & AI Discovery](GEO-DISCOVERY.md). Candidate only, with source-bound public text index, existing crawler preference parity and an explicit measurement baseline.

## Topical authority

See [RC-012A.5 — Internal linking and ecosystem authority](TOPICAL-AUTHORITY.md). Static presentation candidate and owner handoff; no independent entity registry or publication changes.
