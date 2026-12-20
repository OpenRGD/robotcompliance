# RC-013B.1A — Robot Identity & Configuration Authority Reconciliation

**20 December 2026 · design candidate · no runtime, database or identity admission.**

Based on the adopted [RC-013A.1 product charter](../RC-013A.1/README.md), merge `b03cbb4dcb92c643e60faadacaa2f7e99696d11a`. A.2 IAM qualification remains an independently governed ecosystem lane. This increment defines how Robot Compliance can refer to an existing robot and its configuration without creating a competing operational robot registry. All operational integration and production gates remain HOLD.

## 1. Evidence reviewed

The exact public code and documentation references are recorded in [source-reconciliation.json](source-reconciliation.json). They describe observed repository content, not a deployed service, a verified robot, or accepted cross-component API. Private database/catalog reconciliation was performed in read-only metadata scope; detailed findings and owner requests remain in the private coordination lane. No record values, internal credentials, host endpoints or industrial data are reproduced here.

| Source family | Reuse | Explicit limitation |
| --- | --- | --- |
| OpenRGD source profile | Description model identifier, version, kernel identity, bundle identifier, source-tree digest and declared integrity profile | A blueprint, source description and kernel ID do not identify a unique physical machine. |
| Console imported model | Exact source archive digest, local model reference, import state and provenance | The local model ID is derived from a truncated archive digest. Different ZIP representations may describe identical source trees; full archive digest and canonical tree digest are distinct. |
| Console instance | Registry identifier and its model reference within the originating workspace | IDs such as instance-0001 are local and may recur in another installation or restored workspace. Declared physical kind is not a verified physical connection. |
| Console bindings/inventory | Documentary declarations and passive host metadata, in their original trust class | Not verified HAL mapping, hardware identity or calibration. Do not copy endpoint hints or device identifiers into public material. |
| Console boot report | Non-actuating structural check/grounding report bound to selected model and instance | Not runtime readiness, physical safety or authorization to operate. |
| Existing OpenRGD registry | Owner-authorized source references to existing robot and configuration records, subject to reconciliation | No assumed global uniqueness, organization ownership, immutable snapshot or cross-product permission. |
| Italia Robotica catalogue | Optional catalogue model/manufacturer reference for discovery | Public model metadata is not ownership, instance identity, or a verified as-built configuration. |
| Laboratory and simulation sources | Versioned artifacts and explicitly simulated/experimental observations, once admitted | Lab projects and simulations do not identify a private industrial tenant or the physical counterpart of a digital twin. |

No source-owner release, hosted behavior, signed provenance, physical equivalence or integration availability was established by this review. A future adapter must bind the exact source contract, deployment/installation identity, scope and observation; a Git commit alone is not that binding.

## 2. Minimal logical model

Start with three subject types. Keep identifiers opaque, stable and independent of labels. Do not introduce a new global identity service or generic resource engine.

| Subject | Purpose | Identity and version |
| --- | --- | --- |
| Robot model | The declared engineering design or product type | Stable documentary model reference, optional exact design revision/source references. |
| Robot instance | A declared physical unit, simulated unit, or currently unknown kind | Stable documentary instance reference, explicitly related to a model if known; no serial number required. |
| Configuration revision | A scoped snapshot of the state described or observed for a particular instance | New immutable revision with subject, predecessor where available, observation class, explicit coverage, source commitments and capture context. |

A private documentary workspace refers to these subjects within the authorized organization/project boundary; reuse an existing robot identity where a qualified authority can supply it. Within the first prototype identifiers are synthetic and local to an explicit project fixture. Any eventual reuse across projects is an explicit relationship to a canonical owner-authorized subject, not duplicate global registration or implicit access. The final owner/scope/FK placement must follow A.2 and database governance; no second organization/identity authority is proposed. Public catalogue records may be referenced independently and do not become private resource grants.

A model may have multiple units and model revisions. A single physical robot can change configuration many times. A simulation representing the same design is a separate declared subject, not the physical unit. A firmware or software change creates a new configuration revision when captured; changing a label does not create a new robot. An assembly or machine cell can be represented as a documentary subject when its boundary is explicit; do not infer whole-machine identity from a component model.

## 3. Typed source references (candidate)

Each reference must carry at least a source kind, source authority/namespace, source-local identifier, subject kind, source revision or explicit unknown, and provenance locator or receipt reference. The scope of local identifiers includes the originating installation/workspace and, where needed, an owner-confirmed generation/lineage. Capture receipt time and original reported observation time separately; unknown timestamps and unverified metadata remain unknown/unverified.

Examples, synthetic and not an ABI:

| Source kind | Namespace | Local ID | Subject kind |
| --- | --- | --- | --- |
| manual | fixture-project-A | unit-1 | instance |
| console | fixture-console-A / generation-1 | instance-0001 | instance |
| console | fixture-console-A / generation-1 | rgd-0123456789abcdef0123 | model artifact |
| catalog | fixture-catalog | model-1 | model |
| simulator | fixture-simulator-A / run-1 | entity-1 | simulated instance |

Source claims are stored as scoped references, not interpreted as globally unique identities. A source kind or namespace in client input is not proof of authority. Do not accept guessed identifiers, arbitrary endpoint fetches, or direct operational lookups as authorization. Linking an existing unit requires explicit owner-authorized selection and qualified source scope, with an inspectable association receipt. Multiple source links may describe the same documentary subject only after an authorized reconciliation decision. Never merge by matching name, manufacturer, serial, digest, kernel ID or catalogue entry alone. Matching identifiers with conflicting scope or lineage remain separate or quarantined for review.

Use direct source references, not automatic bidirectional synchronization; link revocation or source unavailability must stop fresh access and mark the reference unavailable/stale as appropriate. Prior lawful documentary snapshots follow the approved retention policy and are not an ongoing source-access grant.

## 4. Configuration authority and immutable revisions

Separate these scopes rather than storing one overloaded checksum:

| Commitment | What it commits | What it does not commit |
| --- | --- | --- |
| Source archive SHA-256 | Exact original archive bytes | Canonical unpacked tree or installed runtime |
| OpenRGD source-tree root | Canonical selected spec source files under the named hashing profile | External implementation code, deployed binaries, signatures, local workspaces, real machine |
| Configuration snapshot digest (future RC candidate) | Exact versioned documentary snapshot under a defined canonical serialization | Truth, completeness, or physical implementation |
| Build/artifact digest | Exact named software/firmware/build artifact | Whether that artifact is installed on a particular robot |
| Observation receipt | Observation scope and source commitment under its admitted contract | Authority or coverage outside that observation |

Record the digest type/profile, algorithm, scope and exact value separately. Preserve unknown digest as null/not available; never replace it with a fabricated value. The canonical RC snapshot encoding and conformance rules belong to B.1C/B.2, not this milestone.

Minimum candidate coverage categories: hardware/embodiment, software/runtime, firmware, configuration parameters, bindings/calibration, and context/source references. Each has a known/partial/unknown/not-collected state, not an automatic verified state. Distinguish declared design, declared instance configuration, observed instance configuration, and simulation; if observations disagree with declarations, retain both source records and open review, without overwriting the earlier record. "Current" is an explicit selected documentary revision, not an assertion that it matches a running robot. Avoid flattening independent versions into a single global version number.

Existing source revision IDs can be referenced; do not mutate source configurations or duplicate their live storage. Until a producer proves immutable scope and read authority, capture only reviewed bounded metadata or a qualified artifact receipt. Historical revisions cannot be edited in place. Supersession, correction, missing predecessor, change/re-review and rollback semantics must be tested in B.1C. A reference to a historical configuration remains historical when a newer revision is created.

## 5. Authority boundaries

| Owner | Owns decisions about |
| --- | --- |
| Shared IAM/database owner | Identity, organization/project authorization, data placement, grants, revocation and migration |
| OpenRGD source/Console owner | Native profile, local robot/adapter identities, source revision/observation semantics |
| Catalogue/editorial owner | Public catalogue records and public delivery |
| Robot Compliance | Documentary subjects, scoped references and dossier projections within admitted authority |
| Qualified reviewer | Applicability, evidence review and technical decisions within the assigned scope |

Robot Compliance is read-only relative to native source systems in this roadmap. It must not grant control authority, provision a robot, rewrite configurations, command a device, promote an unverified declaration, or infer legal conformity. A documentary link is neither robot access nor a partner delegation. IAM remains external; synthetic local scopes do not implement tenant security.

## 6. Next implementation boundary

B.1B introduces a small closed, versioned offline identity model for models, instances and source references, with synthetic fixtures and executable negative tests. B.1C adds immutable configuration revisions and distinct digest scopes; B.1D adds portable import/export and replay/collision handling; B.1E accepts the model and its regression evidence. A.3A can then consume these contracts in the local Workspace prototype.

See [acceptance-cases.json](acceptance-cases.json) for the candidate test matrix. They are test requirements, **not executed product tests**. Before private persistence or live native linkage require qualified A.2 authorization, database owner admission and source-owner contract review. No IAM implementation, migration, external repository change, source runtime read, or production feature release is part of B.1A. Existing public portal and all 91 frozen research claims remain unchanged/HOLD.
