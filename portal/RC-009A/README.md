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
