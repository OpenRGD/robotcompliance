# RC-012A.5 — Internal Linking & Ecosystem Topical Authority

Candidate on v0.6.2; production unchanged. 19 December 2026.

## Contextual linking

Existing global navigation already reaches all 14 pages; do not inflate sitewide link counts. Measure main-content edges excluding breadcrumb/header/footer and self links. Add five direct profile links inside the existing homepage application section. Derive reverse catalogue links from the **27 existing edition-to-profile associations** over 14 selected catalogue entries; no new applicability inference, standard edition, legal claim or duplicate data. Add short contextual paths from regulations, monitor, navigator, profiles, humanoid and research pages. Keep existing links and source metadata unchanged. No new routes; 14 canonical HTML pages, JSON-LD, scripts, robots, sitemap and llms.txt remain exactly as before. [Google link guidance](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) favors descriptive, relevant and crawlable anchors; no ranking guarantee.

## Ecosystem scope and handoff

The four external destinations below returned HTTP 200, self-canonical and no observed noindex directive on the Vercel connected read on 19 Dec. No observed Robot Compliance inbound href on those four pages. Use them as relevant complementary resources, not certification or proof of product safety. Do not equate entities or assert affiliation. Cross-site links do not transfer legal or editorial authority.

| RC source | Complementary destination | Context |
|---|---|---|
| /profiles | https://italiarobotica.it/robot | Platform catalogue, Italian |
| /profiles/research-robots | https://italiarobotica.it/lab | Experiments and research workflows, Italian |
| /humanoids | https://openrgd.org/robot-safety-architecture | System-level engineering context |
| /research | https://openrgd.org/architecture | Semantic and physical boundaries |

Central authority remains Italia Robotica shared CMS/SEO and OpenRGD/database. Central repo main observed d2d371dfb4fceb21e62a3476122f8b4c9efd7bf3. No new SEO table, entity, publication or registry. Future owner review: where genuinely helpful, add a reference to RC's application hub from platform catalogue context, to the research robot profile from relevant Lab material, or to the documentary standards/regulatory catalogue from appropriate safety architecture research. These are candidate editorial handoffs only, not requests to create reciprocal links, and no edits were made in other repositories. Preserve the existing About links. BodySchema and SimToReal were not accessible through the public web check in this increment; no new links admitted to them. PR #24 keyword metrics remain pending, but its proposed page ownership is respected (regulations, standards, profiles, navigator). No new article or CMS draft. The root response header hardening observation from v0.6.2 is outside this increment.

## Validation

Tests measure before/after unique contextual edges and minimum click depth from home, exact reference/return link parity, original HTML outside main, semantic graphs and existing assets byte parity, canonical discovery and SEO checks. Browser tests exercise direct homepage profile navigation, exact standards anchor, reverse profile navigation, desktop/mobile layout and no-JS. Local release-shaped artifact only; default noindex preview, reserved rc-public output rejected. Hosted release, actual live link status, Google crawling and ranking acceptance remain separate.

```sh
python3 -m unittest discover -s portal/RC-012A -p 'test_topical_links.py' -v
python3 portal/RC-012A/links_build.py --out rc-links-preview
python3 portal/RC-012A/links_build.py --release-shape --out rc-links-release
```
