# RC-013C.3A — Simulation Evidence Import & Isaac Sim Source Reconciliation

**23 December 2026 · local supplied-report candidate.** RobotCompliance baseline `0b45dd56225752063c636aa1c9d20cbb2c047d16`; C.1B post-merge CI 3/3 PASS. RI, Core, IAM and Console owner returns remain separate; C.2 remains HOLD. No changes to the frozen v0.8 wire contracts, existing C.1 adapters, v0.7 application, source policies, IAM/database or public release.

## 1. Reconcile existing source, not a second simulation engine

The previously produced S2R-01B.5 report declares schema `s2r.workcell.acceptance.v1`, nominal workcell readback, composition and zero-gravity CPU readback, two virtual steps, no motor commands or task execution, physical admission HOLD, calibrated_twin false, zero task trials, no images or physical measurements. Its content was reviewed through an authorized extracted text representation; original file bytes, runner, manifest, complete USD package and actual simulator environment were not retrieved for this milestone. Do not compute a new purported original report commitment from extracted or reserialized text. No original report, private file path, runner digest, numerical payload or local experiment archive is published here.

[SOURCE-PINS.json](SOURCE-PINS.json) identifies the two public source revisions declared by that existing report. Both commit/tree objects and relevant source files were located. CI checks the exact source checkouts and Git blobs:
- OpenRGD foundation `afe1a831b950a4e6560f0285a0103fc4eaa343b7`, existing URDF parser path. Do not execute or reimplement the importer here.
- TheRobotStudio/SO-ARM100 `141aea7bcac2744d92998e30268c413202a56f96`, Simulation/SO101/so101_new_calib.urdf. Compare only link and joint names/counts to the local narrow profile (eight links, seven joints, six non-fixed). No copy of the third-party model or license grant.
- No current dedicated SimToReal owner/export API is inferred from a website, a placeholder repository, or report labels. This is a local lab-report consumer, not a runtime integration. The report itself does not declare the Isaac engine version; do not reconstruct it from filename or memory.

A matching source commit and consistent report do not establish that the specific runtime loaded those exact assets, that the declared gates actually ran, that the report is genuine, or that a physical robot matches the model. C.3B must separately qualify originals, runner, manifest, dependency closure, environment, source ownership and documented mapping if available.

## 2. Bounded original source reader

Use `adapter.py`. Accept the narrow observed S2R-01B.5 PASS_WORKCELL_NOMINAL_READBACK profile, not a new export protocol. Closed root and nested field sets for that profile. Reject unsupported/failed/partial profiles, contradictory claims, wrong source revision, names or dimensions, incompatible time/initial-state scope and non-finite/out-of-domain data. This refusal does not erase failed evidence; a separate later profile must describe it. The importer does not judge a physics threshold, inertia accuracy, engine execution, actual effort or conformity. The fixture uses synthetic numbers, not results from an actual simulator.

Original source JSON differs from the frozen canonical JSON format: allow bounded finite decimal tokens including scientific notation and decimal negative zero; decode UTF-8 strictly, no BOM, duplicate/forbidden keys, invalid Unicode or controls. Max 64 KiB, depth 16, 4096 values, 32 fields/object, 128 items/array, integer safe range, decimal token length <=128 and exponent/adjusted magnitude <=1000. No conversion to binary float or rescaling; do not canonicalize the source into B.2. Preserve exact original bytes separately. Counts and comparisons are reported metadata; optional relative-error summaries remain decimal strings in the local trace. The raw report hash commits the bytes supplied to RC, not any nested referenced file. Never resolve layer names, prim paths, artifact paths or source references; no USD loading, Isaac process, device connection, API lookup or file access derived from report contents.

## 3. Existing B.1 binding and B.6 exchange

Caller supplies explicit original workspace and report bytes plus an independently retained binding:
- scope and exact B.5 request (instance, configuration revision, configuration digest, workspace digest).
- complete existing B.1 source_link row in the selected configuration; target must be that simulated instance, source kind simulator, subject kind simulated_instance, generation explicit, state declared_unverified.
- report_digest (sha256: prefix), report_time_utc, runner_sha256 and manifest_sha256 as reported (bare 64 lowercase hex for runner/manifest).
- independently expected descriptor_digest, for the descriptor returned by descriptor(generation).

This is a local bounded argument, not a new schema/authority, source access permission or evidence of current physical enrollment. Caller must retain correct pins before projection. Do not select by name, automatically create a robot/configuration, infer a physical twin from model ID, or silently change generation. Non-legacy v4 only. Selected instance must be simulated and exact configuration observation_class simulation; declared_instance and physical/reported observation profiles are refused. No current-source or binding authority is established.

| Source | Existing frozen output |
| --- | --- |
| S2R report time_utc lexical label | source.record_id = s2r-01b5- + lowercase label; not trusted clock |
| Existing B.1 scope and exact simulated configuration | B.2 subject, unchanged |
| Existing source link generation | B.6 descriptor generation, local projection producer |
| Report original bytes | B.2 source.raw_commitment, SHA-256 and length |
| Nominal readback report | reported_test, observation.class simulation, collection_state reported_collected, time unknown |
| Runner/manifest hashes, comparison results | Original report and local explanatory trace; not verified artifacts |
| Attestation/artifact | null; no payload transfer or key enrollment |

Reuse B.6 v2 identity formula and one-item batch. Same run label in same retained lineage with different bytes is a conflict when compared with original, not an automatic correction; retain both outside any accepted ledger. No automatic replay handling or new ID from content hash. No durable intake. B.4 local hash match is only the supplied report bytes; signature not supplied, provenance not established. B.5 returns a separate unassociated simulation evidence candidate for the selected simulated configuration; no requirement/mitigation associations, review, freshness, completeness or physical claims are promoted. Preserve complete original workspace/report, descriptor, binding, batch, receipt and passport privately. Local trace is explanatory output, not a new interoperable receipt or authority.

## 4. Local use

Existing research virtualenv plus Node, same as the frozen SDK. With a validated exported non-legacy v4 workspace containing a deliberately selected simulated configuration and the independently retained binding described above:
```sh
python3 product/RC-013C.3A/cli.py --workspace ./workspace.json --report ./original-S2R-01B.5-report.json --binding ./retained-binding.json --out ./private-simulation-projection.json
```
The command reads explicit local files, refuses output overwrite and makes no network or workspace writes. Do not pass an extracted text copy as the historical original; retain the exact raw source file and its independently held digest. The included CI artifact's synthetic binding is an example of the shape, not an authorization or the binding for the historical SO-101 experiment.

## 5. Acceptance

```sh
python3 product/RC-013C.3A/test_import.py --model /path/to/so-arm100-pinned --foundation /path/to/openrgd-pinned --b5 /tmp/rc-b5-fixture --out /tmp/rc-c3a-fixture
```

Actual pinned source blobs, public URDF topology, 21 synthetic tests (including the local CLI and refusal to overwrite) of report scope/shape/numeric domain, exact binding, raw commitment, negative physical/unknown/failure cases, unchanged graph, frozen v0.8 custody and v0.7 isolation. The synthetic report is not an Isaac run; no source execution, historical original import, independent external acceptance or actual operational admission is implied. C.3B original custody and owner-reviewed simulation binding remain separate.
