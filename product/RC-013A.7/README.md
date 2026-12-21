# RC-013A.7 — Integrated Workspace & Portability Acceptance

**Offline release-candidate qualification, 21 December 2026.** A.6 adopted on main `07a00e1f6ce6114a6ff88a54adda16c339abf446`. Exact PR #37 CI 50777787352: 20/20 A.6 model scenarios, 46/46 integrated Chromium checks and public-output isolation. The A.7 candidate has no new product registry, wire version, legal claims or hosting changes. Keep `rc-portable-workspace-v4` unchanged; no v5. The baseline PASS does not attest this candidate.

## Acceptance scope

- Existing ten-section browser application and all existing identity/configuration/requirements/evidence/risk/document suites.
- Whole-workspace replacement hardening: no actions before local state initialization; clear unfinished forms and pending selections on actual restore or explicit project replacement; keep forms unchanged on cancel or duplicate. A reload explicitly warns about unsaved records and unfinished forms. Replacing the saved slot after a new empty workspace requires confirmation even if the scope codes match. Existing full-slot IndexedDB CAS remains authoritative.
- Keyboard navigation, single visible section and populated desktop/mobile viewport checks across all ten sections.
- Chromium saves exact synthetic v4 JSON and the matching technical index; Node uses the actual existing libraries to independently validate and reproduce both bytes, check nested commitments, reconstruct exact v1–v3 projections, exercise migration and reject destructive or unsupported imports. This is not a test of authentic old binaries or independently implemented external adapters.
- Deterministic standalone HTML/instructions rebuild, CSP script/style digest matching, no external assets, noinline handlers, noindex and unique navigation/DOM IDs. Check exact HTML hash against browser/cross-runtime receipts. Existing public output scan remains unchanged.

## Reproduce

Use the existing pinned CI browser requirements. Build the candidate and the unchanged public release outside the repository:

```sh
python3 product/RC-013A.3A/build.py --out /tmp/rc-a7-demo
python3 portal/RC-012A/links_build.py --release --out /tmp/rc-a7-public
python3 product/RC-013A.3A/browser_acceptance.py --demo /tmp/rc-a7-demo/robotcompliance-workspace.html --out /tmp/rc-a7-evidence --public-output /tmp/rc-a7-public
node product/RC-013A.7/cross_runtime.cjs /tmp/rc-a7-evidence
python3 product/RC-013A.7/artifact_acceptance.py --demo-dir /tmp/rc-a7-demo --evidence /tmp/rc-a7-evidence
```

All inputs to this receipt are synthetic. CI artifact `rc-013a3a-offline-workspace` includes standalone HTML, START.txt, screenshots, synthetic browser workspace/index and browser, cross-runtime and candidate custody receipts. Verify exact successful workflow and SHA; do not infer PASS from a draft PR. No production artifact admission or automated public release.

## Operator and independent review

See [operator walkthrough](OPERATOR-ACCEPTANCE.md) and [security boundaries](SECURITY-BOUNDARIES.md). Source inspection and defensive regression controls are first-party technical qualification, **not an independent security audit**. No actual independent reviewer, security scan or operator acceptance has been completed by this change. A.8 offline beta candidate admission requires exact technical acceptance and owner decision after the operator walkthrough and independent review. The broader authenticated Free Workspace Beta remains blocked by A.2/A.3B authority, real tenant isolation and storage/privacy qualification. No actual industrial data or safety/conformity decision in the offline candidate.
