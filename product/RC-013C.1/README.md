# RC-013C.1 — OpenRGD Native Adapter Contract

**23 December 2026 · local supplied-metadata candidate · live/source-owner admission HOLD.** Exact RobotCompliance Experimental Specification v0.8.0 baseline `2897ed99c309262004337c5edcc2d7d17ce3c45a`. No modification of frozen B.1–B.7.5 contracts, v0.7 application, public output, IAM/database or robot systems. C.1 establishes the consumer contract and a bounded executable projection; C.2 is actual runtime evidence collection only after explicit owner acceptance.

## One native adapter, same exchange contract

OpenRGD has distinct owners. Core canonical repository is OpenRGD/openrgd (rgd-core is a placeholder), not a new identity registry here. Reality Ingress owns original observations and access/retention. Console/Manager own their respective documentary configuration/runtime views and package lifecycle. Registry owns publication. Chronograf owns qualified time; WAM owns decision/action evidence; BodySchema/SimToReal own their own research/configuration/test semantics. RobotCompliance owns only documentary normalization, B.2/B.6 verification and B.5 projection. No transfer of effect authority. The native adapter is a consumer, never a competing source of truth.

[SOURCE-PINS.json](SOURCE-PINS.json) pins exact RI main `4f46a27d2ddb55a24a41a5bc8728d753e1de33aa`, the existing reference schema/producer and access boundaries. Core identity and Console pin pattern are reviewed at exact source commits. RI #27/#28/#29 supplied-view work remains candidate: do not automatically adopt that new profile or use its commitment as an authorization token. Later verticals require their own owner contracts; they are not yet qualified. Source pins are compatibility/custody inputs, not authority or permission to read. Do not copy upstream schemas or source into the frozen specification.

## First local profile: already supplied IMU metadata

The first executable profile accepts only exact bytes of an explicitly supplied RI `ri.consumer-observation-ref.v0.1-candidate` JSON reference, origin unknown, integrity not_verified, modality imu and owner generic sensor-sample media type. Reuse the actual pinned upstream JSON Schema, strict B.2 reader and v4/B.1 validators. No direct EvidenceStore, filesystem path resolver, live subscriber, sensor, payload, camera/audio, automatic discovery or access API. All source authority, robot binding, history and actuation flags remain false. Require unknown source time and absent Chronograf anchor. Limit reference 16 KiB, safe JSON integers up to 2^53-1 (RI can represent u64; wider integers are not admitted by this profile and must never be rounded). This is narrower than the owner contract by design. No physical verification from modality, local hash, robot name, source ID or reported counters.

`adapter.py` exposes `descriptor(generation)` and `project_reference(workspace_raw, scope, request, selection, raw_reference, owner_schema_bytes, expected_descriptor_digest=...)`. The receiving caller independently retains exact workspace/config/descriptor/reference pins. The existing B.5 request provides instance_id, configuration_revision_id, configuration_digest and workspace_digest. Selection is a closed local parameter object (not a wire schema or identity store): source_link_id, source_id, reference_frame_id, generation, observation_id, reference_digest. The existing B.1 exact selected configuration must contain the selected instance link (Console or OpenRGD, declared_unverified, subject_kind instance). The supplied source/frame must equal the actual metadata. This is an explicit documentary correlation; RI source_id is not a robot instance ID. Selection is not a proof of permission, enrollment, current generation or binding. Owner trust/purpose checks are separate. Non-legacy v4, declared physical instance and declared/reported configuration only; simulation is C.3. No auto-select latest. Stricter reader limits may refuse a larger otherwise valid v4.

## Mapping

| Input | Existing B contract output |
| --- | --- |
| Exact selected B.1 revision and scope | B.2 subject and scope, unchanged |
| RI observation_id | B.2 source.record_id, not a new robot identity |
| Caller-pinned generation and fixed local normalizer version | B.6 descriptor; producer is RC projection adapter, not authenticated RI runtime |
| Exact supplied reference bytes | B.2 source.raw_commitment (SHA-256 and length); B.4 compares those bytes only |
| RI declared payload SHA-256 / length | Remain in original reference and separate local trace, never raw-reference digest or verified artifact |
| RI monotonic receipt tick, sequence, clock label | Preserved in original reference only; B.2 time unknown; no UTC or ordering inference |
| Reference metadata | document_reference, assertion, collection_state unknown; notes name exact B.1 link |
| Artifact | null; descriptor artifact_bytes false, no payload transfer |
| Authority | unsigned_only; B.4/B.6 policy/ordering/review remain unqualified |

Reuse SDK v2 identity formula and batch (one item, one descriptor, original v0.8 formats). The reference profile has one genesis per observation ID, record_revision reference-v1. Same raw reference + selection/context/descriptor yields same bytes. Changed bytes for the same retained identity are a divergent record, not an automatically accepted revision. Do not switch generation or context to hide conflict; owner-qualified continuity/replay belongs to C.2. No global deduplication or persistence. Original metadata bytes stay separate and private; the local trace records declared payload commitment and selection for explanation, not a new authoritative receipt. Preserve original inputs and existing exchange receipt alongside the private passport. B.5 supplemental entry stays unassociated; requirement, hazard and documentation graph unchanged. No conformity or verified acquisition claim.

## Owner gates before C.2

RI owner must qualify the exact supplied-view/read profile, explicit RobotCompliance documentary purpose and consent, retention/withdrawal and actual source-instance mapping. Current A04 purpose allowlist does not include RobotCompliance; do not disguise this consumer as diagnostics/operator_review or reuse another consumer's grant. No automatic widening of allowlist, no payload release. Core/identity and IAM/database owners must define actual caller/project/source authority and exact enrollment/binding. Separate current-authority, signing/key policy and transport review; no self-admission, shared credential, durable fence or historical grant inferred. Chronograf remains separate. See [OWNER-HANDOFF.md](OWNER-HANDOFF.md). No live integration until documented decisions and independent acceptance.

## Reproduce

After generating the synthetic B.5 fixture (per its README), use an exact clean RI checkout at the pinned commit and the existing research virtualenv:
```sh
python3 product/RC-013C.1/test_native.py --owner /path/to/ri-pinned --b5 /tmp/rc-b5-fixture --out /tmp/rc-c1-fixture
```
CI checks owner checkout/tree/blob pins, calls actual upstream synthetic sample validation and reference projection, then exercises the adapter, frozen B.2/B.4/B.6/B.5, deterministic mapping and negative scope/reference/profile/authority/size cases. The original source data is synthetic and no actual storage/device is opened. No new wire versions; source-level qualification only. Independent owner review and runtime transport remain HOLD.
