# RC-012A.4 — GEO & AI Discovery

Status: candidate on v0.6.1 (19 December 2026). Existing production entrypoint and shared CMS/SEO owner unchanged.

## Shared policy reconciliation

The existing institutional WAM discovery policy is the reference: [Italia Robotica discovery-policy.mjs at 9c84dc2](https://github.com/italiarobotica/italiarobotica/blob/9c84dc299320e9aa2a52cf40b8066649ba873c7a/lib/site/discovery-policy.mjs), [WAM-DISCOVERY-01C](https://github.com/italiarobotica/italiarobotica/blob/9c84dc299320e9aa2a52cf40b8066649ba873c7a/docs/operations/WAM-DISCOVERY-01C.md). Search/retrieval tokens are reconciled to blob e51c4ad75f67e2293aa821de403fee1a422b2636. RC has no private API/auth routes; its public wildcard Allow is preserved exactly. The explicit group repeats the existing rule; no training preference, new exclusion, WAF, permission or rights change. Preview retains Disallow: / and no sitemap. No cross-site runtime dependency. If the baseline changes, require owner reconciliation rather than silently override it.

Current provider references reviewed 19 Dec: [OpenAI crawlers](https://developers.openai.com/api/docs/bots), [Google AI controls](https://developers.google.com/search/docs/fundamentals/gen-ai-controls), [Google-Extended](https://developers.google.com/crawling/docs/google-extended), [Claude crawlers](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler), [Perplexity crawlers](https://docs.perplexity.ai/docs/resources/perplexity-crawlers). User-directed fetchers and automated search crawlers differ; robots rules do not guarantee fetch access, inclusion, or citations. Search Console's generative AI controls are separate and were not changed or inspected.

## Public discovery and citation

The static llms.txt is a compact optional navigational projection of the 14 actual public canonical pages: title from H1, description from current metadata, URL from canonical, release inventory reconciled to sitemap. No llms-full.txt, duplicate article corpus, private CMS data, new semantic IDs, author claims or copied standards text. The research page adds visible citation guidance covering act/version/edition, documentary dates, source provenance and self-reported preparation. Other HTML, JSON-LD, scripts and sitemap are byte-identical to semantic v0.6.1. Existing About references to Italia Robotica/OpenRGD remain unchanged.

[llms.txt is a proposal](https://llmstxt.org/), not a permission signal or ranking mechanism. [Google's AI search guidance](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) states it does not use llms.txt for ranking or visibility. Primary work remains useful original, source-grounded content and accessible HTML. Do not publish a second article system, fabricate citations, or use prompt injection in page text.

## Measurement

Google Search Console, connected canonical property: page reports for 19 Nov–16 Dec 2026 (web overall and generative AI) each returned zero rows. No paid OpenSEO research, tracker, or external AI prompt runs were made. geo-measurement.json records this baseline and 12 unexecuted measurement prompts. Measure provider-specific references separately from visibility in ordinary search. [Bing AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/) is an additional future source for actual citations, not a connected data source in this increment. Bing property admission and Google AI settings confirmation remain owner tasks if needed.

## Release boundary

No new deployment or production config change. Candidate default is noindex, no sitemap, Disallow: /. A local release-shaped output is only a qualification artifact; reserved rc-public output remains rejected. Hosted release must add a narrowly scoped /llms.txt response header Content-Type: text/plain; charset=utf-8 and X-Robots-Tag: noindex, follow, preserving the existing noncanonical noindex/nofollow boundary and protected previews. Keep llms.txt outside sitemap, no new CMS or database. Verify actual headers and canonical host routing after release. No claim of provider crawler requests or citation gains until observed.

```sh
python3 -m unittest discover -s portal/RC-012A -p 'test_geo.py' -v
python3 portal/RC-012A/geo_build.py --out rc-geo-preview
python3 portal/RC-012A/geo_build.py --release-shape --out rc-geo-release
```

## RC-012A.4A — Public GEO release v0.6.2

The explicit `--release` entrypoint generates the production artifact; default preview retains noindex HTML, no sitemap and Disallow: /. The only added Vercel rule is host-scoped to canonical `/llms.txt`, setting `text/plain; charset=utf-8` and `X-Robots-Tag: noindex, follow`. Existing noncanonical `noindex, nofollow`, permanent redirects, deployment protection and security headers remain unchanged. The text index stays out of the sitemap; no full-text duplication. Prior semantic release remains independently reproducible and is the rollback baseline. Exact CI checks the release, original semantic page/asset parity, effective crawler rules, header configuration and SEO guard. Hosted response body checks and actual HTTP header evidence are separate from configuration validation. Provider crawler observations, citations, Google AI reports and Bing enrollment remain separate; no claim that publication grants discovery or ranking.
