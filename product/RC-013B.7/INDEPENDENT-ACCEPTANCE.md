# B.7 — Independent acceptance report contract

Status: NOT EXECUTED. Separate the producer implementation phase (documentation-only inputs) from the consumer/review phase (reference implementation may now be examined).

Return privately:
1. Baseline commit/tree, challenge pack SHA-256 and exact specification/input hashes.
2. Independent producer language, toolchain and dependency versions, source code and source hash, clean build/run instructions, statement of which materials were used, output hashes of descriptor.json and batch.json fixed before the reference consumer is run.
3. Consumer execution on those exact outputs, exact candidate commit and receipt/hash, including three signed records, two lineages, artifact/byte checks, explicit sequence order, unchanged local requirement inventory and unassociated passport records. If unable to run, mark NOT TESTED and provide outputs for owner-side reproduction.
4. Specification review of B.1–B.6: canonicalization and Unicode, IDs and context binding, source-record and attestation replay, closed schema and resource bounds, digest domains, signed claims versus authority, stale policy/keys, historical configuration and explicit derivation, private metadata, compatibility and disclosed limits. Distinguish specification ambiguity, implementation defect and limitation. Do not assume previous tests prove correctness.
5. Every finding: ID, severity, affected contract/file, observed evidence or hypothesis, synthetic reproduction, impact, proposed narrow remediation and retest criterion. No production testing or disclosure of unresolved vulnerabilities.
6. Separate dispositions:
   - Documentation-only producer interoperability: PASS / CONDITIONAL PASS / FAIL / NOT TESTED.
   - Experimental specification freeze: GO / CONDITIONAL GO / NO-GO.
   - Hosted or real source admission: NOT QUALIFIED (outside this gate).
   - Explicit remaining release blockers and limits.
No claim of legal compliance or human/industrial qualification. No commits, merge, deployments, database or robot changes. Preserve independent outputs before viewing reference outputs. The owner-side consumer receipt alone cannot establish independence.
