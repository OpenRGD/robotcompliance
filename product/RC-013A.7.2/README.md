# RC-013A.7.2 — Operator Experience & Concurrency

Offline candidate on main `9ba95fc288f50fdebc89203b6ce3e8c81b18048e`; A.7.1 technical baseline CI 50851410206 PASS. No workspace wire-format, domain-model, hosted authority, storage service, production builder or regulatory decision change.

## Local coordination

A cooperating tab requests an exclusive, origin-wide Web Lock before loading the saved slot. Because the product has one saved slot per origin and browser profile, the lock is not project-specific. If occupied, a new tab is read-only: it can browse, compare, export its own snapshot and explicitly reload the saved slot. No automatic promotion or snapshot replacement; close the editing tab and reload the reader to obtain fresh editing access. Page exit releases the lock, and a restored page-cache document is read-only until reloaded. If Web Locks is absent, use the existing transactional IndexedDB CAS with an explicit one-tab advisory; if a supported lock request fails, fail closed to read-only. This is cooperative local coordination, not authorization or protection against unrelated same-origin code, old builds, different profiles or computers.

The CAS still compares the complete saved-slot baseline in the actual transaction. A successful save emits a fixed BroadcastChannel notice with no workspace data; the receiver re-reads IndexedDB and reports a changed slot without replacing local state. Focus also checks the slot. Neither notification nor lock establishes authenticity. Export requests in reader mode remain session-local and do not write the advisory receipt. No automatic merge or divergent-history reconciliation; export unsaved work before reload and preserve both copies.

## Operator UI

Eight documentary counts, suggested next area and ten-area navigation. Review queue reports registered candidates, explicit review states and historical links, not completeness or conformity. Risk assessment has four subpanels; Technical file has two, returning to the index after a document save. Unsubmitted form entries remain across ordinary subnavigation and trigger a leave warning; whole-workspace replacement clears them. Exports contain submitted records only. Scope-mismatch guidance shows declared safe scope codes, requires deliberate creation of an empty matching workspace and a fresh import. No inferred ownership or automatic scope remap. File names include bounded scope identifiers, UTC timestamp and snapshot-digest prefix; exact scope remains in JSON. Common validation errors are presented in plain language. No new translations or artifact storage.

## Acceptance

Reuse the existing Chromium and cross-runtime/package suites. Primary browser tests use actual Web Locks and IndexedDB; a separate context with Web Locks absent retains the original real transactional CAS test. Also test API rejection, read-only export, notification, explicit reload and takeover, dashboard/subpanel navigation, scope hints and export naming. Browser behavior outside tested environments, genuine human operator acceptance and independent retest remain unqualified. The A.7.1 model/compatibility suites remain unchanged. Release v0.7 is HOLD; no hosted or legal admission.
