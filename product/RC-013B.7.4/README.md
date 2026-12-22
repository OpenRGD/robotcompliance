# RC-013B.7.4 — Independent Producer & Consumer Retest

**Retest candidate; independent execution NOT_EXECUTED.** Exact B.7.3 main `921a8912d011403bcf256d427b6a4318573702da`, tree `ab061b95b3f6f718839097df7a63859388353613`. B.7.2 reconciled sources and B.7.3 documentation/licenses remain unchanged. No final freeze, release, actual source/key authority, hosted use, real robot or legal qualification.

Two phase-separated documentation-only challenges. P has fresh producer input data, original v1 genesis/attestation and test-only keys; no consumer context/workspace/policy/expected pins or sealed new descriptor/batch. C has a distinct synthetic source and pinned non-legacy v4 workspace, explicit verification inputs and positive/negative cases; no reference producer implementation, private key or expected output. Both include the exact licensed B.7.3 document/schema pack; checksum every file. The separate first-party rehearsal is for owner-side comparison only. Do not give C or reference results to P before its outputs are fixed; do not give reference results or source to C before its outputs are fixed. Separation is a review protocol, not an access-control boundary for someone with public repository access.

- Phase P: v1 continuation across descriptor versions, v2 reclassification, v2 correction, reported vs transferred size, original byte commitments, separate key streams.
- Phase C: actual complete v2 receipt and passport reproduction on non-legacy v4, including historical dependencies, withdrawal, current/unlinked requirements, index, separate provenance dimensions and explicit negative inputs.
- After each phase record independent source hash, input hashes, output hashes, environment and reproducible commands. The owner-side compare tool validates exact P output, exact C computed results and disposition for negative inputs without executing third-party code. Independently inspect source and rerun in a controlled environment before claiming independence. No copied/rehashed reference output qualifies as independent.
- Return a private report classifying old findings CLOSED/PARTIAL/OPEN/DEFERRED/NOT TESTED with concrete evidence; note new findings and distinguish spec, implementation, and declared limits. Separate producer and consumer PASS/CONDITIONAL/FAIL/NOT TESTED and freeze GO/CONDITIONAL/NO-GO. A.8 remains separate. Only a separate owner decision after actual acceptance can admit B.7.5.

Run with prior B.5 and B.7.3 CI outputs (existing research environment):
```sh
python3 product/RC-013B.7.4/retest.py prepare --b5 /tmp/rc-b5-fixture --spec /tmp/rc-b73-specification --out /tmp/rc-b74
python3 product/RC-013B.7.4/retest.py compare --prepared /tmp/rc-b74 --producer /path/to/producer-output --consumer /path/to/consumer-output
```
The prepare command creates producer/, consumer/, owner-reference/ and a first-party receipt. The owner-reference directory includes expected outputs for controlled comparison. It is never included in either challenge package. All outputs synthetic. The compare command checks exact files and reports local comparison only, not provenance of independent authorship. No code or functional contract changes.
