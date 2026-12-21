# RC-013A.8 — Offline Free Workspace Beta v0.7.0

**Release preparation — 2026-12-21 — HOLD for formal admission.** No application source changes. The owner reported a positive hands-on test and requested this release-preparation increment. Do not infer completion of every individual OP-01–11 task or final public-release authorization from that feedback.

## Release notes

RobotCompliance.eu — Compliance by Architecture · Evidence by Design. A free, architecture-neutral local documentary workspace for robot models and instances, configuration revisions, requirement candidates, evidence references, hazards and estimates, mitigations, document references and a configuration-specific technical index. Includes local saves, portable JSON, backup guidance, cooperative single-editor coordination, documentary dashboard and guided navigation.

The workspace remains `rc-portable-workspace-v4`, with backward reading/migration of v1–v3 and the frozen original Navigator/dossier contract. The derived index is `rc-technical-index-v2`. New files can exceed older development readers' smaller limits; use the qualified reader. This is documentary preparation, not verified evidence, certification, physical identity or operating authorization.

## Exact candidate and custody

- Candidate SHA: `a33df32c584acdfba26e4772a1cae1c0c405ef87`
- Consolidated main: `e24fc6253222896377c6b4d8304e6fb3cdb9fad5`
- Identical tree: `02890d1a168571927a68121ab53076a6a53758dc`
- [Candidate CI](https://github.com/OpenRGD/robotcompliance/actions/runs/50865056537): 71 Chromium + 8 cross-runtime + 6 artifact checks PASS, plus existing suites, 8 compatibility model checks and 4 golden historical vectors.
- [Post-merge CI](https://github.com/OpenRGD/robotcompliance/actions/runs/50903331563): both jobs PASS.
- [Original artifact](https://github.com/OpenRGD/robotcompliance/actions/runs/50865056537/artifacts/17465162903): ZIP SHA-256 `8e02b0b0e817565f845aa927442cb5c4b7299e27566a7a34c319f504cd5c54bb`.
- Exact HTML SHA-256: `d9c92afe103aef4bec753e3a9fbc29bffe2f89a1df718b6b170fd4a00fef1779`.

The owner has been provided a separately prepared local distribution candidate (see manifest), containing identical HTML and original START.txt, synthetic example workspace/index, original three CI receipts, release notes, getting-started guide, operator worksheet and SHA256SUMS.txt. The release-preparation ZIP was verified against its file checksums and CRC. It is not a published GitHub Release asset. Preserve the historical original receipt wording and do not reinterpret technical PASS as release admission.

## Getting started

Extract the candidate into a dedicated folder. From its `app/` directory, which contains only the standalone HTML and original instructions, run `py -3 -m http.server 8765 --bind 127.0.0.1` on Windows or `python3 -m http.server 8765 --bind 127.0.0.1` on Linux/macOS. Open http://127.0.0.1:8765/robotcompliance-workspace.html with a current Chromium browser. Keep the same origin and browser profile for local saves. Do not expose the server or serve private directories. Use only synthetic or intentionally non-sensitive local information.

One saved slot per origin. Browser persistence is best effort; explicitly save, export and verify full JSON backups externally. Unsubmitted forms are not included. The technical index is not a full backup or restore file. To restore, preview/confirm into an empty matching local scope. No automatic merge of divergent histories, no carry-forward of evidence to another configuration. Web Locks are cooperative local coordination, not authorization. Maximum canonical export 4 MiB plus structural/register limits. Browser support outside the qualified environments is not claimed.

## Release boundaries and next phase

No accounts, tenant authority, hosted persistence, industrial original uploads, external AI processing, robot actuation or legal/safety approval. Hosted workspace remains NO-GO. Nonblocking refinements belong to v0.7.1; broader schema, provenance, portability and explicit carry-forward work belongs to the B/v0.8 lane, not a rushed v5 migration. A.2/A.3B IAM and persistence admission remain separate. Keep the application frozen until the release decision is recorded in [issue #39](https://github.com/OpenRGD/robotcompliance/issues/39).
