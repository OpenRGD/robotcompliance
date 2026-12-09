# Research charter — RC-RESEARCH-01A

Status: proposed governance baseline for adoption; not external or institutional accreditation. Working language: English for canonical research data; translations are derivative editorial views.

## Mission and research questions

Build a traceable corpus connecting EU robotics product law, technical standards, product context, hazards, economic operators, conformity assessment and evidence across the product lifecycle. Research questions inherited from RC-002A remain authoritative; this charter formalises their execution.

1. Which legal requirements apply, under which temporal, territorial, product and operator conditions?
2. How can individual legal provisions be mapped to candidate engineering evidence without conflating evidence with a legal conclusion?
3. How do autonomy, AI, software updates and hardware changes affect evidence scope and review obligations?
4. Can dependency-aware, role-aware and event-aware evidence routing improve research review processes relative to explicit baselines?

## Scope and exclusions

Initial scope: EU product law and relevant robotics standards metadata; jurisdiction, EEA incorporation, national rules and workplace obligations require separate review. Preserve legal distinctions between binding acts, guidance, standards, proposals and engineering hypotheses. The research does not provide legal opinions, certification, product release authorisation or robot actuation. Do not infer CE conformity from a successful software test, from a component's CE marking, or from the presence of a document. No protected full standards text is admitted without rights and an approved access boundary.

## Methods

- Record source identifier, title, issuer, version, official URL, precise locator, checked date, applicable time, scope and retrieval limitations.
- Extract atomic candidate claims and separate them from interpretation and engineering proposals; preserve counterexamples and uncertainty.
- Maintain stable IDs and append-only changes. Record conflicting interpretations rather than silently overwrite them.
- Use synthetic scenarios before real experiments. Record hypothesis, protocol, comparison baselines, fixtures, assumptions, negative controls, metrics, environment, code version and raw results. Distinguish pilot from independent benchmark and from real-machine safety evaluation.
- Require independent review appropriate to the claim before publication as approved guidance or scientific findings. Candidate working materials may be publicly disclosed only under the separate public research custody policy. For interdisciplinary statements, both legal and qualified engineering review are necessary. The assistant or author who generated a claim is not an independent reviewer.

## Authority and accountability

Repository custodian controls versioning, access and evidence preservation, not legal approval. Research author proposes records; source reviewer verifies source/locator/version; qualified legal and engineering reviewers assess the relevant conclusions; editorial owner approves publication of specific revisions. Assign actual named humans and permissions before relying on these roles. One person may administer custody but cannot count self-review as independent validation. No named reviewer has been appointed or approved by this package.
