# RC-013A.3A — Offline Compliance Workspace & Application Shell

**Offline functional candidate, 20 December 2026.** Based on adopted integrated model B.1E, main `b86986b1e58dd10fbebc69f2561457afb8680350`, [PR #33](https://github.com/OpenRGD/robotcompliance/pull/33), CI 50675551968: 17 integrated cases in both Node and Chromium, same digest, and public output isolation. This increment adds the UI only; it does not replace any identity/configuration/portability model.

## Application

Six persistent navigation sections: Overview, Robot models, Robots & sources, Configurations, Documents & import, Project settings. Add and rename models/instances, choose physical/simulated/unknown kind, add declared scoped source references, append and inspect six-category configuration revisions, compare two revisions of the same instance and select an explicit documentary revision. Import native same-scope compatible workspace or archive original Navigator/dossier JSON after visible preview/cancel/confirm. View the original documentary content as plain text and download original decoded legacy JSON. Export complete workspace JSON at any time.

The first version uses English, consistent with the public portal; capture date display DD/MM/YYYY with UTC indicated. Forms use the existing validated library APIs; no new model, source lookup, trust promotion, external endpoints, approval, physical execution, or risk/conformity judgment. Configuration entries and optional typed external digests are manually declared; no automatic device discovery or source verification.

## Local custody

One explicit local project, one saved slot per browser origin and profile. Save is explicit, never automatically uploads or overwrites. IndexedDB readwrite transaction compares the full previously read slot against the current slot before replacement, so a stale tab cannot silently overwrite a newer save. Export unsaved work before reloading. A corrupt stored slot is not deleted or overwritten; writes are blocked while an invalid slot is observed. Creating a fresh local workspace requires acknowledgment; replacing another saved scope requires an additional confirmation. Explicit Save, Reload and Export keep local persistence distinct from portable restore. Browser storage may be unavailable, cleared or evicted: export backups. No sensitive industrial data should be used in this candidate, no account, IAM, RLS or secure cross-tenant storage implied.

File import checks byte length before reading, strict UTF-8 decoding, explicit rejection of BOM and bounded existing raw JSON parser. Preview is invalidated on file or workspace mutation; confirmation revalidates exact base/input/result. Divergent history and scope changes remain blocked. Use an empty local project with the exact source scope for restore. Exports are plaintext.

## Run

Build to a fresh directory outside the repository:

```sh
python product/RC-013A.3A/build.py --out /tmp/rc-a3a-demo
cd /tmp/rc-a3a-demo
python -m http.server 8765 --bind 127.0.0.1
```

Open http://127.0.0.1:8765/robotcompliance-workspace.html. Windows: `py -3` in place of `python`. Use a stable loopback origin for reliable IndexedDB and secure Web Crypto. The generated HTML contains the exact existing libraries, CSS and trusted public Navigator model; hash-based CSP, no external scripts/fonts/requests, noindex, no public builder integration. Do not copy the candidate into the live public site. The CI artifact contains the standalone HTML and START.txt. The real Chromium test exercises that artifact on a fulfilled secure loopback origin, desktop/mobile, real IndexedDB persistence and stale-tab conflict, export/restore, legacy compatibility, invalid files, safe plain-text display, and existing production-output exclusion. Screenshots and receipt are separate CI evidence; not hosted UI acceptance.

## Acceptance

Require exact CI PASS, artifact readback and owner demo review before extending to A.3B. Browser testing does not establish real IAM/RLS, actual robot/source identity, legal review, production readiness, browser storage durability or cross-browser compatibility. No new deployment, database, CMS, runtime, robot or production configuration changes.

## Current candidate acceptance

The shell now contains ten sections through A.6. See [A.7 integrated workspace acceptance](../RC-013A.7/README.md) for whole-workspace replacement safeguards, current candidate custody, operator walkthrough and remaining release gates. The historical A.3A acceptance above is not a current release decision.
