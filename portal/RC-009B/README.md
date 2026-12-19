# RC-009B — Documentation & Evidence Toolkit

Public-facing offline v0.4 **preview candidate** built on the existing v0.3 Navigator. The existing checklist opens one local dossier with six registers: technical documentation, risk assessment, standards references, software/configuration, evidence checklist and change history.

A shared bounded entry model carries title, reference, revision, date, collection status, optional review-topic link and notes. Entries capture the exact self-declared Navigator context. After declarations change, existing entries are retained and visibly flagged for context review. An explicit edit action can rebind an entry to current declarations. Collection statuses and marks are self-reported; no automatic risk rating, verification, legal classification, conformity verdict, technical-file completeness or operation approval. Change history is a user-entered register, not a tamper-proof audit trail. Original documents are neither uploaded nor embedded: this increment stores metadata and references only.

Save a versioned dossier JSON, download a complete human-readable TXT report or print all registers. Restore validates the closed schema, bounds, contexts, task links and unique IDs. Existing v0.3 workspace JSON can be imported with original answers and marks and an empty dossier. The v0.3 build retains the original format and UI; v0.4 export is a new wrapper. No reverse import into v0.3. Up to 100 entries and 512 KiB serialized dossier; no persistence after reload unless the user saves a file. Restore replaces the current session. Reset and removal require explicit confirmation when entries are present. No account, storage, network calls, database, CMS, file attachments or external scripts. User-entered text is rendered as text, not markup.

The toolkit is an optional extension loaded by a separate builder, sharing the existing Navigator UI lifecycle, checklist model and export code. Vercel production command, immutable research and previous releases remain unchanged. The v0.4 preview is noindex, no sitemap, and reserved production output is rejected. Existing CI is reused for unit and browser tests and original Navigator regressions. Hosted/public release and specialist/user review remain separate.

```sh
node portal/RC-009B/test_dossier.cjs
python3 portal/RC-009A/build.py --out rc-navigator-beta
python3 portal/RC-009B/build.py --out rc-dossier-preview
python3 portal/RC-009B/accept.py rc-dossier-preview --baseline rc-navigator-beta --evidence rc-dossier-evidence
```

## RC-009B.1 — Public Toolkit v0.4 release candidate

Explicit `--release` builds the same seven canonical public pages with the local dossier enabled, visible v0.4 label, updated Navigator SEO and data-handling text. The offline preview remains noindex without a sitemap. All files other than Navigator HTML, its bundle and About must match v0.3 byte-for-byte; the preview and release script bundles must match. Restore of a valid file over an existing dossier requires confirmation; cancelling or invalid input preserves the current session. No data leaves the browser through the toolkit, and no document attachment, independent verification, authenticated audit history or legal assessment is introduced. Existing Vercel routes, noncanonical noindex and preview protection remain unchanged. Public cutover requires exact CI and hosted source checks; retain v0.3 deployment for rollback. Original Navigator workspace files remain importable; new dossier files are not reverse-compatible with v0.3. No new database or CMS admission.
