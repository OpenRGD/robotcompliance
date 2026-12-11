# RC-003A.1 — Owner handoff

Non-normative research input; no new parallel implementation tracks. Reconcile current heads with the cited existing work. No changes to normative Core or other repositories are made here.

## RC-HO-01 — Core / Operation (P0)

Extend the existing safety assertion review; reconcile local/global policy and effect authority; preserve spec/mirror/seed alignment. No duplicate evaluator.

Existing: [P05](https://github.com/OpenRGD/openrgd/pull/24), [P01](https://github.com/OpenRGD/openrgd/pull/11), [P02](https://github.com/OpenRGD/openrgd/pull/13), [P10](https://github.com/OpenRGD/openrgd/pull/45).

- RC-GAP-01: Exact source locators, product context and qualified evidence or explicit unknown; do not infer safety from domain maturity.
- RC-GAP-02: Owner resolves local/global semantics; conflicts and missing facts never grant operation.
- RC-GAP-04: Typed record, ALLOW, signature and stale grant cannot by themselves confer execution; local protective behavior remains independent.

## RC-HO-02 — Runtime / Body Adapter / physical safety owner (P0)

Identify actual implementation owner and physical safety responsibility; qualify local protection and risk-derived response before any commissioning.

Existing: [D06](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/docs/reconciliation/RUNTIME_BOUNDARY.md), [D07](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/src/openrgd/commands/run.py), [D08](https://github.com/OpenRGD/openrgd/blob/afe1a831b950a4e6560f0285a0103fc4eaa343b7/tools/validate_runtime_boundary.py), [T01](https://github.com/OpenRGD/rgd-core/tree/60ecef5f73de0419168afb383881bd7f7951130d), [T02](https://github.com/OpenRGD/rgd-runtime/tree/0b01ece66a1451f221222d0712f645647f8b28b9).

- RC-GAP-03: Exact implementation repository, version, roles and independent protective boundary established before commissioning.
- RC-GAP-05: Product-specific risk assessment and independently qualified response/restart behavior; no physical operation from this review.

## RC-HO-03 — CAL / RI / PERIPH / PROP (P1)

Continue the existing owner-native evidence boundary and uncertainty work. Preserve one acquisition owner, no duplicate reader.

Existing: [P05](https://github.com/OpenRGD/openrgd/pull/24), [P09](https://github.com/OpenRGD/openrgd/pull/44), [P21](https://github.com/OpenRGD/rgd-periph/pull/12), [P22](https://github.com/OpenRGD/rgd-reality-ingress/pull/20), [P23](https://github.com/OpenRGD/rgd-reality-ingress/pull/21), [P24](https://github.com/OpenRGD/rgd-calibration/pull/31), [D24](https://github.com/OpenRGD/rgd-proprioception/blob/348f86fd97fa19fd911e0ca4a6bc82079416e16a/docs/PROP-01D5-2A-EVIDENCE-BOUNDARY.md).

- RC-GAP-06: Exact producer, original/normalized binding, units/frame, time, uncertainty, applicable calibration and owner admission distinguished; missing or stale stays unresolved.

## RC-HO-04 — Core-C / EVOL / Chronon and evidence owners (P1)

Reconcile legacy mutation assertions, versioned impact, authority, time and privacy. No new identity or history registry.

Existing: [P02](https://github.com/OpenRGD/openrgd/pull/13), [P03](https://github.com/OpenRGD/openrgd/pull/14), [P04](https://github.com/OpenRGD/openrgd/pull/16), [P06](https://github.com/OpenRGD/openrgd/pull/31), [P07](https://github.com/OpenRGD/openrgd/pull/34), [P11](https://github.com/OpenRGD/openrgd/pull/46), [P13](https://github.com/OpenRGD/openrgd/pull/53), [P14](https://github.com/OpenRGD/openrgd/pull/54), [P15](https://github.com/OpenRGD/openrgd/pull/62), [P16](https://github.com/OpenRGD/openrgd/pull/65), [P20](https://github.com/OpenRGD/rgd-memory/pull/31).

- RC-GAP-07: Separate model, as-built revision, custody and regulatory product events; no automatic evidence transfer or inference that unvisited dependencies are unaffected.
- RC-GAP-08: Source/receipt/knowledge time, history/current authority, access and retention distinguished; integrity alone no permission or proof.

## RC-HO-05 — EXT / Manager / Console / Voice / Visual / WAM (P1)

Keep informational HMI, installation and model evidence separate from protective authority; no coupled service or automatic deployment.

Existing: [P08](https://github.com/OpenRGD/openrgd/pull/36), [P18](https://github.com/OpenRGD/rgd-cognition/pull/22), [P19](https://github.com/OpenRGD/rgd-cognition/pull/25), [P25](https://github.com/OpenRGD/rgd-module-manager/pull/5), [P26](https://github.com/OpenRGD/rgd-console/pull/24), [D26](https://github.com/OpenRGD/rgd-voice/blob/ccfb4a434e60bc97ecdd0777d59f0c84fe0d2bdd/README.md), [D27](https://github.com/OpenRGD/rgd-visual-feedback/blob/b359add664a00ab738d571015a07066964ea30f0/README.md), [D28](https://github.com/OpenRGD/rgd-pulse/blob/bb28e208302cd666952fa28147f2f12f26f500ee/README.md), [D31](https://github.com/OpenRGD/wam.run/blob/9459928f22a25bed919442b4d64af3b307fae6dd/docs/ARCHITECTURE.md).

- RC-GAP-09: Module installation, READY status, display, speech, model evaluation and catalogue publication cannot become operational permission.

First deliverable: classify the unqualified safety declarations in the existing Core content review and reconcile #24, then identify the external runtime/physical authority owner. Return to RC-003B independently; do not make regulatory intelligence a runtime dependency. No successful document review, signature or CI result authorizes robot operation.
