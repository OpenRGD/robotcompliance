# RC-013C.3B.3 — Existing lab workspace binding

**Local documentary reuse only.** Continue the existing C.3B custody and B.1–B.6 reference implementation; do not register a second physical robot, create a second lab project/database or install another runtime. The two experimental acceptance targets are existing SO-101 and Paky-01. Their exact local registry records and model/configuration revisions must be retained, not guessed from names or catalogue entries.

## SO-101 public reference case

See [SO101-REFERENCE-CASE.md](SO101-REFERENCE-CASE.md) for prior art, model/vendor distinction, regulatory scope questions and the reusable documentary review. No private instance data or product approval.

## Reuse sources

- Existing Console source contract at the reviewed RC `9fddcfd5437645d09728981fbabc518bcce4c169`: GET status, robots, robot by ID and its attached model. A local Console instance ID is only scoped to its originating installation. Source SHA-256 commits the uploaded archive, not the canonical Core source tree, physical enrollment, or current runtime configuration.
- SO-101 historical S2R-01B.5 Workcell: use C.3A and C.3B original report custody. Preserve original nominal/diagnostic/candidate files and explicit limitations. Do not copy private evidence into Git or use a CI fixture as the experimental robot.
- Paky-01: use the existing as-built and laboratory owner records and actual retained reports, not a substituted upstream model or another sensor reader. Native RI collection remains separately gated. No assumed calibration or real-world equivalence.
- The canonical lab and IAM records remain their owners' responsibility; a local documentary scope is not a tenant authorization.

## Capture existing physical source references

`capture_console.py` reads only the existing loopback Console documentary GET endpoints on an explicitly selected lab port (8088 or 8188). No proxy/redirect, network discovery, credentials, POST, device or telemetry access. The caller selects an exact existing ID or exact name within that installation; reject ambiguous/no match. Preserve the exact selected robot/model response bytes privately and compare repeated reads. If a local RGD archive is explicitly provided, compare its full SHA-256 with the attached model's digest and retain its exact bytes. Unattached models remain explicit, never automatically imported. Repeated reads are a consistency check, not an atomic registry snapshot or identity proof.

```sh
python3 capture_console.py --port 8188 --robot-name SO-101 --profile /path/to/existing-model.zip --out so101-console-private.zip
python3 capture_console.py --port 8088 --robot-name Paky-01 --out paky01-console-private.zip
```

Use the actually running port and exact existing display name or explicit ID. No startup or registry mutation if the service/model is absent. Treat resulting ZIPs as private.

## Stage simulation inside an existing B.1/v4 workspace

`stage_simulation.cjs` requires the existing validated v4 workspace and caller-retained exact scope and snapshot digest, existing model ID, existing physical instance ID and full existing B.1 instance link. Do not infer identity equivalence from similar names or hashes. The caller explicitly selects the existing shared model and a stable documentary simulation subject/link/revision ID. Reuse an existing compatible simulation subject, or add only the documentary simulated subject to the same workspace (never register another physical robot or an operational identity). One original Workcell experiment link; source generation must be explicitly retained.

Selection JSON fields: scope, workspace_digest, model_id, physical_instance_id, physical_link, simulation_instance_id, simulation_link_id, generation, experiment_id (S2R-01B.5-workcell), revision_id, pins (report, runner, manifest, workcell, custody: independently retained prefixed SHA-256). Pins must come from the actual original bytes/private custody receipt, not a CI fixture; their equality to file bytes must be checked by the caller before staging. This helper is a documentary mapping, not a file custody verifier or owner grant. It uses actual frozen B.1 constructors and v4 assembly, appends an exact simulation revision, preserves all existing model/physical identities, configuration history, selections and documentary ledgers, refuses conflicts. No in-place overwrite. Coverage not collected except explicit partial context. Output has workspace, request and exact source_link; use C.3A descriptor and original-report validation with that request/link to generate the private simulation passport. Do not promote shared model selection into physical equivalence. A separate simulation subject's passport cannot substitute for the physical instance passport.

```sh
node stage_simulation.cjs existing-workspace.json retained-selection.json staged-binding.json
```

No new wire profiles. Qualification uses existing synthetic v4 fixture and read-only capture tests. Actual host capture, existing B.1 scope/links, independently retained source-to-model mapping and private original import are separate experimental acceptance inputs; no final passport or source authority inferred by tests. No changes to the frozen B specification, application, database, IAM or runtime.
