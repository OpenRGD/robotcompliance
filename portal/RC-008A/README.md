# RC-008A — Public Standards Explorer & Regulatory Catalogue

18 December 2026 · public-facing candidate; no production cutover.

This is a focused successor preview of the existing Sirio-derived public foundation. The existing `/standards` and `/regulations` routes gain a responsive documentary catalogue, native search and filters (topic, lifecycle, MD evidence), publisher links, dated EU reference disclosures and direct legislative source links. All records remain visible without JavaScript. No server API, CMS admission, accounts, tracking, cookies, external runtime requests, paid standards text, automated applicability or product decision.

## Corpus and source boundary

Selection: 14 individually rechecked publisher identifiers (11 published editions, 2 projects, 1 European issuer announcement); eight exact/partial MD reference observations and three separately labelled earlier editions. The two pinned inputs are the existing graph's standards registry and OJ evidence, not a second editable dataset. Only an explicit field projection is rendered; no research claim, scope interpretation, unreviewed full text, architecture mapping or authority state is transferred. Source checks on 18 Dec used selected official publisher metadata and indexed official-document excerpts, not a complete legal or standards audit. For ISO 13482 edition 2, the publisher currently reports under publication; EN 50742:2026 is an issuer announcement, not a verified MR citation. The consolidated MD snapshot is dated 7 September 2026; earlier/partial references remain separate. The 31 December MR date is an announced expectation; zero individual MR references are admitted. Review authentic OJ and rights before any public release. The other registry records remain research-only.

Selection data is in `selection.json`; `projection.py` rejects source blob drift and mismatched reference/edition/act/snapshot. Future authentic MR intake belongs to RC-003B.1, followed by an explicit new documentary projection. No date-based automatic activation.

## Build and acceptance

```sh
python3 -m unittest discover -s portal/RC-008A -p 'test_*.py' -v
python3 portal/RC-008A/build.py --out rc-catalogue-preview
python3 portal/RC-007A.2/build.py --out rc-public
python3 portal/RC-008A/accept.py rc-catalogue-preview --production rc-public --evidence rc-catalogue-evidence
```

Existing research and browser CI are reused. The candidate output is noindex, has no sitemap and cannot target the reserved production output directory. The Vercel build, redirects, existing public foundation, graph, frozen corpus and Navigator are unchanged. No hosted candidate, main merge, publication, CMS write or production authorization is asserted by this increment. A separate exact release decision must admit the documentary metadata and configure the public build; no research/editorial HOLD is lifted.

## RC-008A.1 — Release candidate v0.2 (18 December 2026)

Owner requested the hosted preview and public catalogue release. The v0.2 build is explicit (`--release`); the offline preview still has noindex and no sitemap. Release output retains seven canonical routes, the existing redirects and noncanonical-host noindex header, and the same catalogue interaction. The release scope is documentary metadata and original source links only. It does not admit the frozen research claims, Navigator or CMS. Public facts are designations, independently written short topic labels, dated source observations and selected historical reference locators, not standards text or advice.

Source spot-check: ISO 12100:2010 actual catalogue URL is https://www.iso.org/standard/51528.html (from the publisher revision page); corrected at projection only, no frozen input change. Publisher catalogue views and indexed excerpts can be cached or vary by locale: the displayed lifecycle observation uses the original source record date (11 or 17 December), not an assertion of live status. ISO 13482 edition 2 is still under publication according to recent publisher index. Selected references checked against EUR-Lex indexed dated consolidation, including rows 223/223a/224/224a, 66/66a, 189a, 419, 76 and 96; direct consolidated text access hit an anti-bot interstitial, so no complete live legal audit. Decision 2026/2015 Article 2 repeals 2023/1586 from 20 January 2027; authentic acts control. Commission index confirms announced 31 December publication of MR list; no MR row admitted. No specialist/legal or rights opinion claimed; factual metadata and direct links only.

Exact preview and release outputs are tested separately, with the original v0.1 build still exercised. Production cutover requires exact CI and hosted checks; retain previous production deployment for rollback. Vercel authentication remains enabled for previews. No automatic date-triggered updates or new service.
