# RC-007A — Public Portal Architecture & Visual Identity

Candidate portal foundation, based on main e68b0fe497c492348eea23b691c5c2827542492f. One canonical domain, five primary navigation areas, one shared visual identity. No release or CMS admission in this milestone.

## Architecture

- Routes: home, Regulations, Standards, Humanoids, Research, Navigator; About in footer, 404 and robots policy. English, responsive, system typography, deep navy / teal / neutral paper, independent wordmark, no external asset dependencies or institutional seal.
- Existing Vercel project remains the intended deployment owner. Its 12 personal hostnames were read back as verified. Preserve the previous host-routing intent: www and spelling aliases preserve paths; humanoid/regulation/standards aliases land at their respective sections. The shell config expresses those 11 permanent host redirects. This is a candidate config, not an observed deployed redirect acceptance.
- Two derived builds from one generator: **shell** (informational pages only, no raw candidate claims or executable Navigator; release candidate noindex) and **preview** (offline/internal browser artifact, dated corpus metrics, outline titles and full research Navigator). Preview has no deployment config. Noindex is not access control. Do not publish the preview until a separately reviewed delivery boundary.
- The Navigator reuses the exact RC-006A data projection, plan engine and UI; portal mode adds context suggestions, backward step editing and a declared-answer summary, without making legal classifications. Suggestions only set a fictional context; all actual product/lifecycle answers stay unknown. No user data collection, storage or outbound calls in the tested journeys.
- Shared CMS contract remains RC-005A.1; site code robotcompliance is proposed, not adopted. Public shell does not import content, add an auth provider, infer CMS approval or make direct DB calls. Existing CMS owner review and publication admission remain separate. Research corpus remains canonical in GitHub; no duplicate knowledge graph or CMS.
- All pages noindex/nofollow; no sitemap or public index submission, no analytics. Public editorial status remains HOLD. No changes to Vercel, DNS, Supabase or other repositories. No fresh legal assessment.

## Reproduce

Use the repository's existing research and browser dependencies:
```sh
python portal/RC-007A/build.py --out rc-portal
python portal/RC-007A/browser_acceptance.py rc-portal --out rc-portal-evidence
```

Open the extracted preview/index.html directly, or serve the preview directory over local HTTP. The shell is separately generated and includes candidate Vercel config; it is not deployed by this workflow. Artifacts contain generated pages, hash manifest and real browser screenshots/report. Browser tests exercise all routes, mobile fit, internal links, site navigation, suggested and invalid contexts, preserved answers and local export. Browser emulation is not a physical mobile device, independent accessibility certification, legal assessment or production acceptance. No authenticated CMS test.

Next: RC-007A.1 — Existing Project Protected Preview & Hosted Acceptance, with exact Vercel target, no change to production domains and no uncontrolled publication. Then owner-scoped CMS adoption and public admission.
