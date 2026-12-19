# RC-010A — Regulatory Monitor Public Integration

Public-facing **v0.5 preview candidate**, based on the v0.4 dossier. Adds /monitor to the shared navigation and contextual links from regulations, standards and research. A selected regulatory calendar, earlier documentary updates and filterable timeline (topic, event type, search) remain readable without JavaScript. No server API, CMS, new database, extra monitor, browser storage or external runtime fetch. Production command is unchanged.

## Evidence boundary

The nine selected events were checked against the official Commission announcement/index, CENELEC issuer update, corrected Machinery Regulation Article 54, Decision 2026/2015 Articles 1–3, Cyber Resilience Act Article 71 and Product Liability Directive Articles 21–22 on 19 December 2026. The review is documentary and non-exhaustive, not independent specialist approval. The latter directive date is a Member State transposition deadline, not evidence that each country completed transposition. AI Act remains a monitored source; no new AI calendar date is admitted in this increment. Sources and locators are in reviewed-events.json. Expected OJ publication 31 December is tied to the existing RC-003B.1 observation and RC-004A event watch; no act ID or MR row has been verified. Calendar grouping is as of the explicit review date, never updated merely by passing time.

The first technical status receipt is based on the actual [scheduled monitor run 50298511069](https://github.com/OpenRGD/robotcompliance/actions/runs/50298511069) (console summary emitted 18 Dec at 12:48:31 UTC): 3/10 sources observed, 7 access errors, partial access. The workflow itself succeeded; it is not evidence that all sources were checked successfully or that the legal material was unchanged. Artifact 17226453425 was identified, but its full report archive was not decoded in this increment. The historical source configuration and monitor code were reconciled to the run head. Public labels and links are projected from the existing 10-source config; no raw feed text, review queue, internal claim IDs, errors or candidate references are transferred. Source availability is not legal-source review.

## Updating the public view

The existing RC-004A workflow now additionally produces a bounded public-status-candidate.json from its existing report, in the same temporary artifact. No extra HTTP requests or schedule. Existing state/report files and total-outage semantics remain. Candidate projection is best-effort: a projection failure is visible in the workflow log and does not prevent retention of the original state/report or change baseline selection. The candidate is always PENDING_REVIEW; it is not automatically consumed by the public build. Review the exact run identity, source config, report and technical counts; create a versioned reviewed receipt (run-receipt.json) only after that review. The build accepts only TECHNICAL_LOG_REVIEW and rejects inconsistent counts, source order, watch status and unreviewed candidates. Review timeline facts separately, preserving original act identity, date, sources and limitations. The pipeline is deliberately not automatic publication. A real MR act requires RC-003B.1 intake and a successor review, not a calendar-based state change. No source availability, authority, product assessment or CMS state is promoted.

## Acceptance

```sh
python3 -m unittest discover -s portal/RC-010A -p 'test_*.py' -v
python3 portal/RC-009B/build.py --out rc-dossier-preview
python3 portal/RC-010A/build.py --out rc-monitor-preview
python3 portal/RC-010A/accept.py rc-monitor-preview --baseline rc-dossier-preview --evidence rc-monitor-evidence
```

All existing CI regressions are retained. The candidate is noindex, no sitemap, reserved production output rejected. New route, main navigation, canonical, filters, source status, links back to existing catalogue, mobile and no-JS behavior are tested. No production deployment or automatic legal updates; separate RC-010A.1 hosted release acceptance.

## RC-010A.1 — Public Regulatory Monitor v0.5 release candidate

Explicit `--release` builds eight canonical public pages, adding only `/monitor`, its isolated script, shared navigation links and contextual links from regulations, standards and research. The offline preview remains noindex without a sitemap. The previous Navigator and catalogue JS bundles must be byte-identical; the release adds exactly one sitemap URL. The public timeline and source status remain dated reviewed documentary data, not a live feed. The previous receipt is explicitly dated 18 December; new candidate observations remain PENDING_REVIEW. The monitor workflow preserves the original state/report and emits a bounded technical candidate in the same artifact without additional network requests. No automatic editorial publication, legal or operational determination. Existing Vercel routes, noncanonical noindex, DNS and protection unchanged. Exact CI and hosted checks before public cutover; retain v0.4 for rollback. The full source report archive and independent legal/specialist review remain outside this release.
