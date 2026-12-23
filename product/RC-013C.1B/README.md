# RC-013C.1B — Source Owner Admission & Read-only Evidence Binding

**23 December 2026 · documentary binding candidate; source-owner and operational admission HOLD.** Exact C.1A main `d708772b2e73703de39726aabd8d8dd62405d817`; [PR #55](https://github.com/OpenRGD/robotcompliance/pull/55) exact candidate CI 51391957511 3/3 PASS. Preserve the frozen v0.8 specification, C.1A output, v0.7 application and all existing owner contracts. C.2 runtime collection is not enabled.

## 1. Reconcile, do not appoint owners

C.1A [source pins](../RC-013C.1/SOURCE-PINS.json) remain the reference. RI main `4f46a27d2ddb55a24a41a5bc8728d753e1de33aa`, reference schema blob `3d92e074e71593bf6db0a735394c628ea131668d` and actual A04 access code blob `42cf218b38b49083e2201e10fa2f33bba94ed6df`. The current reader has no RobotCompliance-specific purpose. The proposed purpose label robotcompliance is a review proposal, not an accepted value. No fallback to diagnostics/operator_review or another consumer's scope. RI #27/#28/#29 are draft; no automatic adoption of their newer supplied-view profile, no copying their authority objects or historical commitments into an RC grant.

Core main `f658019b4c2a31b56303629ac1ae46762e68553c`: [identity contract status](https://github.com/OpenRGD/openrgd/blob/f658019b4c2a31b56303629ac1ae46762e68553c/contracts/identity/v0.1.0/STATUS.json) explicitly marks candidate, non-normative, accepted=false, authority implementation NOT_PROVIDED. [Identity ABI](https://github.com/OpenRGD/openrgd/blob/f658019b4c2a31b56303629ac1ae46762e68553c/contracts/identity/v0.1.0/README.md) distinguishes physical enrollment, source root, Life, binding/activation and runtime/session. [Embodiment association](https://github.com/OpenRGD/openrgd/blob/f658019b4c2a31b56303629ac1ae46762e68553c/contracts/identity/embodiment-association/v0.1.0/README.md) additionally distinguishes AsBuiltRevision and exact record bytes. [Principal binding](https://github.com/OpenRGD/openrgd/blob/f658019b4c2a31b56303629ac1ae46762e68553c/contracts/identity/principal-binding/v0.1.0/README.md) separates authenticated principals from physical enrollment and roles. No RC mapping turns these claims into proof of identity, current authority or effects.

Actual owner dispositions were not found in the reviewed RI integration thread at this checkpoint. Keep the existing IAM/database lane separate from public editorial access. No new issuer, registry, permission engine, credential, policy grant, schema, runtime service or database operation.

## 2. Exact retained documentary binding

`binding.py` exposes one local `project_bound_reference` entrypoint. It reuses the C.1A adapter and B.1–B.6 reference validators. The caller supplies the original workspace/reference/schema bytes plus independent expected values:

| Retained input | Comparison |
| --- | --- |
| scope | Exact organization and project |
| request | Exact selected instance, configuration revision/digest, workspace snapshot digest |
| selection | Exact B.1 source link ID, RI source and frame labels, generation, observation ID and raw-reference digest |
| source_link | Complete B.1 source link as retained by the recipient, compared to the exact row within the validated selected configuration |
| descriptor_digest | Exact C.1A descriptor pin |

These five fields form a bounded local argument, not a new protocol record, independent registry or authorization receipt. Reject absent/extra fields or any mismatch; no reselect-latest, name/hash deduplication, source/frame inference, generation rollover or inferred remapping. The original C.1A interface remains compatible; its local documentary view now supports an optional exact source link comparison. All C.1B calls require this comparison. The helper returns the existing C.1A result unchanged. No new B.2/B.6/B.5 version, extra passport field, digest profile or ledger. The original input commitments are preserved, not reissued.

A successful comparison is documentary consistency only. Even a perfectly matching set of caller-supplied values is not proof that the source owner supplied or authorized it. Independent source, identity and access authority remain external. C.1B does not fetch/read the source or invoke RI policy functions in its projection path. Do not feed real metadata to the helper merely because it can accept it.

## 3. Owner review gates

| Owner | Return required | Disposition |
| --- | --- | --- |
| RI | exact eligible profile/source commit, explicit dedicated purpose, metadata release and current authorization, legitimate binding, retention/withdrawal and bounded failure outcomes | HOLD |
| Core / canonical identity | exact enrolled instance and configuration/source/frame correlation with immutable source references; distinguish declared documentary mapping and authenticated current authority | HOLD |
| IAM / database | canonical project-scoped recipient/actor and explicitly permitted read-only scope; no duplicate identity or product access model | HOLD |
| Console / Manager | exact documentary instance/configuration and source link semantics before using these inputs in operation | HOLD |

Use owner-specific existing coordination threads and versioned contracts. Request only review/decisions; no live data, credentials, actual access or policy modification. Reference the exact C.1B commit and test outcomes. If any owner changes an interface, explicitly reconcile its accepted pin. The future runtime path must use the actual owner read interface and its current authorization, not a local JSON result or cached pin as permission. A stale/withheld/denied/unknown input cannot be converted into a positive observation or inferred absence. No automatic retries or new retention semantics. The first operational profile is metadata only; payload release, qualified time, signing admission, persistent intake and runtime collection require their own gates. No actuation.

## 4. Local acceptance

Reuse C.1A's actual pinned RI synthetic reference fixture. Test exact independent retained inputs, full source-link equality, unchanged C.1A output, no mutation or promotion, negative scope/revision/source/descriptor/byte mismatch. Separately exercise the actual RI reader on a temporary **empty synthetic** private directory: the proposed purpose is not in its existing allowlist, registration is refused, no channel is granted and no metadata/payload returned. This negative check is not positive access qualification and does not change policy. The owner fixture is synthetic; no production store, identity, robot or data. Frozen-spec custody and v0.7 isolation remain existing CI gates. C.2 remains HOLD until actual owner decisions and their required read-only commissioning.
