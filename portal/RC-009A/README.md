# RC-009A — Compliance Navigator Public Beta

Public-facing **preview candidate** built on v0.2. The beta guides a visitor through seven self-declared questions in three steps, then a grouped preparation checklist. Unknown answers are allowed. Review topics reuse the exact selection function extracted from RC-006A; existing research plan, graph and scenario outputs remain intact. The public model uses a closed 19-topic map of newly worded preparation questions, with links only to existing informational routes. It excludes all internal claims, scenario risk/requirement mappings, legal screens, standards-to-product associations and normative interpretations. The beta does not select conformity procedures, determine product classification or assess safety; a qualified reviewer determines applicable requirements.

Local checkmarks represent investigation activity. Changing any declaration clears them. Save/restore is explicit local JSON, bounded and validated against the current model, with no imported text or authority; TXT export, print, reset and no-JS fallback. No cookies, account, persistent browser storage, uploads, analytics or remote requests. Source links are user-initiated navigations.

Build reuses the existing Sirio shell and RC-008A preview; only navigator, privacy copy and its isolated script change. Noindex, no sitemap, reserved production directory rejected. Vercel production command unchanged; current public v0.2 remains live. CI compares the actual public topic selection against the existing private engine across 1,890 combinations, tests file validation/export and exercises desktop/mobile Chromium. A separate exact hosted preview and public release decision remains necessary; no specialist review or legal authority inferred.

```sh
python3 portal/RC-008A/build.py --out rc-catalogue-preview
python3 portal/RC-009A/build.py --out rc-navigator-beta
python3 portal/RC-009A/accept.py rc-navigator-beta --baseline rc-catalogue-preview --evidence rc-beta-evidence
node portal/RC-009A/test_public.cjs rc-nav/navigator-data.json
```

## RC-009A.1 — Public Beta v0.3 release candidate

Explicit `--release` builds the same seven canonical public pages with the bounded Navigator enabled, a visible beta label, updated Navigator SEO metadata and privacy copy. The noindex offline preview is retained. The v0.2 catalogue builder is reused without modification; tests compare all output files except Navigator/About and the one additional JS bundle byte-for-byte against the corresponding v0.2 build. Preview/release bundles must be byte-identical. Print expands declarations and restores screen state. The Vercel build command switches to this explicit release only; existing routing, security headers, noncanonical noindex and preview protection remain unchanged. Actual research graph, claims, internal screens and operational authority remain excluded. No new database, CMS admission, external service or legal assessment. Before public cutover, require exact CI and hosted source checks; preserve prior deployment for rollback. Browser tests do not establish human UX, accessibility or specialist approval.
