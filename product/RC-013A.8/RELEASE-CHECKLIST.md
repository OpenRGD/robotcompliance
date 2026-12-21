# v0.7.0 release admission checklist

**Current disposition: RELEASE_PREPARED_HOLD.** Application candidate remains pinned. Release preparation is not public distribution.

- [x] A.7.1 and A.7.2 technical consolidation.
- [x] Exact candidate and main tree identity checked.
- [x] Candidate and post-merge CI successful.
- [x] Independent offline technical retest accepted; no remaining technical blocker for the declared offline beta scope.
- [x] Owner reports positive hands-on feedback for observed scope.
- [x] Local distribution package prepared; original HTML and receipts preserved; file digests verified.
- [ ] Reconcile actual OP-01–11 coverage, recording browser/version, artifact identity and observed outcomes; unknown outcomes remain not recorded.
- [ ] Explicit owner decision resolving the remaining human acceptance gate and authorizing offline beta publication.
- [ ] Verify no conflicting v0.7.0 tag/release; create a tag at the exact accepted source SHA and publish a prerelease with the admitted package, checksum and release notes.
- [ ] Reconcile issue #39 with the actual admission record and close only after all required gates are satisfied.

The current connector does not expose tag/release creation or release-asset upload. Do not create a branch masquerading as a tag. Use the actual GitHub release interface or an authorized release mechanism after gate closure. No production portal deployment or hosted authorization. Do not publish the confidential independent review reports or unreported task outcomes.

## Human operator evidence

Owner feedback (2026-12-21): hands-on test successful for observed scope. Exact tested artifact hash, browser/version, task-by-task results and timings were not supplied. Refer to the original OP-01–11 walkthrough and the human acceptance worksheet included in the prepared local package. No individual task is assigned a PASS by inference from CI.
