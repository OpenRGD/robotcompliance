# RC-002B.1 — Research notes and acceptance boundaries

## 1. Scope before evidence

Art. 8 and Annex III Part B connect applicable requirements to the relevant product, risk assessment and design. Part B points 2–5 and section 1.1.1 require an explicit distinction between complete machinery/related products and partly completed machinery. Screen all six chapters. Safety integration under 1.1.2 is not optional, including for partly completed machinery; complete-product marking and instruction duties have their specific scope. For partly completed machinery, do not transfer complete-product duties wholesale; preserve relevant obligations and incorporation dependencies. A heading or definition is not a standalone pass criterion.

The proposed records use `APPLICABLE`, `NOT_APPLICABLE`, `UNDETERMINED` and `INTEGRATION_DEPENDENT` as **review workflow states**. A human reviewer must establish product and legal scope, evidence and rationale; the example workflow function in validate.py only checks completeness of those inputs, not truth. A missing fact remains undetermined. Separate applicability, collected evidence, validation outcome, and product-level legal conclusion. All shipped records are candidates and all product verdicts are not assessed.

## 2. Research priorities for autonomous robots

| Research track | Annex III anchor | Proposed research artifact | Important counterexample |
|---|---|---|---|
| Safety integration and lifecycle | B.1; 1.1.2 | Lifecycle hazard graph and change boundaries | Risk assessment only covers normal operation |
| Human-facing intent | 1.1.6(f–g); 1.3.7; 1.7.1 | Planned-action and executed-action comparison, comprehension review | Clear notification is late or inconsistent with actual action |
| Integrity and identity | 1.1.9 | Installed safety-critical software/data manifest, hardware/software intervention record | Source branch identity is not installed identity |
| Safety control | 1.2.1 | Safety-function inventory, fault assumptions, task/movement boundary, correction authority | Learned behavior is allowed to change safety boundaries unchecked |
| Energy/network loss | 1.2.6; 1.3.9; 1.6.3 | Fault-state and residual-energy analysis | Stop command issued but robot or held load falls |
| Safe human interaction | 1.3.7; 1.4 | Separate coexistence and collaboration hazard scenarios | Absence of deliberate contact treated as absence of risk |
| Autonomous supervision | 3.2.4; 3.3 | View/alert completeness, limited command policy, local safety ownership | Unrestricted teleoperation mislabeled as supervision |
| Mobile travel | 3.3.3; 3.4.1; 3.5.1 | Travel envelope, braking risk, obstacle/perimeter review and docking | Nominal navigation success treated as travel safety |
| Load handling | 4.1.1; 4.1.2.1, .3, .6; 6.1.2 | Product function and configuration-specific load/risk analysis | Low load automatically excludes lifting/person-lifting duties |

No numerical force, torque, speed or distance limits for humanoids are derived from these requirements alone. Those require risk assessment, applicable technical standards and qualified validation. No real-world fault injection or mechanical testing is authorized by this package; use simulation or a separately approved isolated rig and safety protocol.

## 3. Retention and audit scope (existing claims RC-C-040, RC-C-042 retained)

| Anchor | Scope/clock | Boundaries |
|---|---|---|
| 1.1.9 | Identifies critical software/data and gathers intervention evidence, including relevant connection hardware | Do not impose a new universal retention period based on this section alone. |
| 1.2.1 first group (f) | Specified tracing log enabled for five years after the relevant post-market/service safety-software upload | Legal purpose and reasoned competent-authority request; do not extend to all robot activity. |
| 1.2.1 second group (b) | Specified safety-decision data retained one year after collection for qualifying self-evolving autonomous equipment and software-based safety systems | Not a universal decision or conversation recording mandate; preserve privacy, access and purpose limitations. |
| Article 10(3), 11(3) | At least ten years for relevant technical documentation and declarations, under respective statutory events | Separate record class and clock; not a blanket retention period for telemetry. |

A research evidence model should capture requirement version/locator, product/configuration identity, intended use and hazard, responsible role, actual safety function, proposed control, evidence ID, methodology, observation time, collection/upload time where relevant, retention purpose, reviewer, result and uncertainty. This is a conceptual crosswalk, not a new database contract. It may be reconciled later with OpenRGD Core, EVOL, Cognition and Chronograf; no claim that these projects meet any legal requirement.

## 4. Mobility and lifting boundary tests

- 3.2.4 is conditional on relevance to autonomous mobile machinery. The function is limited to the specified orders and constrained by visibility and operational protection; where applicable it must prevent operation when inactive. The local safety duties in 3.3 remain distinct from remote supervision. A heartbeat or web session is not enough to prove active or sufficient supervision.
- 3.3.3 disapplies 1.2.4 to the travelling function; this must not be extended to manipulation or other functions without a legal basis. The perimeter/detection alternatives depend on risk assessment. No general exemption from stopping duties follows.
- 4.1.1(a) screens lifting operations by actual unit-load movement involving level change and associated risk. Classification is not determined by the words gripper or humanoid. Thresholds in 4.2.2 relate to a specific loading-control provision, not the whole chapter. 6.1.2 is a special rule for lifting persons. These are review questions, not legal verdicts for F01–F06.

## 5. H-RC-02 — Action-intelligibility and divergence

Hypothesis: a versioned link between communicated planned action and actual action might improve detection of safety-relevant intent mismatch compared with an interface-presence checklist. This complements H-RC-01 (change-aware evidence), without replacing it. The law does not prescribe this architecture or establish a quantitative criterion.

Pre-registration proposal: use simulated traces with blinded synthetic reviewer labels. Compare a baseline presence-only checklist against a plan–notification–execution trace crosswalk on matched cases. Include no-notice, late-notice, stale-plan, conflicting-action, changed-plan-with-correct-notice, and valid no-movement cases. Measure missed mismatches, false alerts, reviewer agreement, reproducibility and missing evidence separately. Predefine ground truth and acceptance metrics before data collection. No actual human safety trial without appropriate ethical and qualified engineering review. Current status: hypothesis only, no empirical results.

## 6. Acceptance before editorial release

1. Independent authentic-source comparison of all numbered headings, direct paragraphs, lettered subparagraphs, conditions and exceptions, including amendments and a bilingual check for disputed wording.
2. Legal reviewer resolves applicability questions (including special legislation, partly completed classification, mobility and lifting), records reasons and dissent.
3. Qualified safety engineer reviews proposed evidence sufficiency and test safety. Standards/OJ coverage is a separate RC-003 workstream.
4. Review whether claims and mappings should be admitted to shared CMS; do not invent a parallel workflow.
5. Keep all entries as candidates until review and editorial release gates. Do not equate public publication with conformity assessment.
