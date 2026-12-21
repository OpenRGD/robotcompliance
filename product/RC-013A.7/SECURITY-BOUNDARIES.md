# RC-013A.7 — Security boundaries and independent review handoff

**Status: internal review + defensive regression candidate; independent review HOLD.**

Reviewed source paths at A.6 baseline: the existing bounded JSON codec and v1–v4 validation/preview chain, local workspace UI, three documentary UI modules, standalone builder and existing Chromium acceptance. Source inspection is bounded and not a comprehensive vulnerability scan.

| Boundary | Internal review and regression focus | Limitation / remaining decision |
| --- | --- | --- |
| Import | Strict UTF-8 bytes, bounded JSON, duplicate decoded/prototype key rejection, exact schema and scope, digest-bound preview | Untrusted files may still contain false claims. Local scope is not IAM. No authenticity or malware inspection of actual document bytes. |
| Integrity | Recompute nested and outer hashes and cross-runtime exact export/index | Entire local file can be replaced/rehashed; no signature, trusted clock or independent history anchor. |
| UI | Text-only rendering of records, no reference fetches, hash-based CSP, no external assets; test existing literal hostile-looking text | This is not proof of absence of XSS or all browser bugs. Meta CSP is not a hosted security header or framing control. |
| Local custody | Single IndexedDB slot, full-slot compare-and-swap, corruption block, explicit replacement confirmation | Browser storage may be cleared or evicted. Same-origin code/browser extensions may access it; not encrypted tenant storage. |
| Draft lifecycle | Whole-workspace replacement clears unfinished forms; cancelled/duplicate imports preserve drafts | Unsubmitted form values are not persisted. No general recovery of unsaved drafts. |
| Release | Reproducible local HTML, noindex and existing public builder exclusion; no runtime/robot/CMS writes | noindex is not access control. No production hosting or real IAM/tenant assurance. |
| Documentary state | Exact typed revision references; derived index and flags, no automatic approval | Offline append order is not a trusted global audit sequence; historical imports are documentary assertions. |

Independent review target: exact final candidate SHA, all local application and model source plus build/CI and generated HTML. Review parser limits and computational cost, source data sinks, CSP and local origin assumptions, import/restore/rollback and CAS under concurrency, prior-version downgrade, dependency and artifact custody. Distinguish verified findings, hypotheses and accepted limitations. Record severity, reproducible synthetic case, proposed remediation and exact retest SHA in an appropriately scoped security channel; do not publish unresolved vulnerability details or real data. Do not run scans against external services or real robots.

A.7 CI is first-party technical evidence only. No independent scan was executed in this increment. External/independent reviewer disposition, owner demo acceptance, authenticated session/RLS, storage of industrial originals and public release remain separate gates. No legal or physical safety qualification.
