# Contributing to Robot Compliance

This is an independent public working research corpus. Candidate claims are not approved legal guidance, safety assessments or certification. Contributions do not confer editorial approval.

## Research submissions

Use English for canonical records. Open an issue describing the question, legal jurisdiction, temporal scope and relevant primary sources. For new work, open a focused branch and pull request. Cite the exact act or standard edition, provision, source URL, date of access and limitations. Distinguish binding legislation, guidance, standards metadata, engineering proposals, hypotheses and synthetic results.

The original five archives, extracted reading views, catalog and frozen review queue are immutable baseline records. Do not edit them or overwrite existing custody tags. Propose corrections as separately versioned successors with explicit supersession. The current validator protects the frozen baseline; changes to its scope require a separately reviewed migration. Never change a candidate to approved without exact-version review and editorial admission.

## Evidence and review

Provide reproduction commands, environments, fixtures, raw results, assumptions, negative controls and known failure cases. Legal and safety conclusions require competent independent reviewers; declare conflicts and do not count self-review or AI review as independent. Use the existing receipt schema only after the actual review. Public repository disclosure does not authorise the CMS or portal.

## Rights and security

Do not upload protected standards text, confidential reviewer information, personal data, credentials, private product evidence or restricted documents, including in issues, logs and Git history. Verify rights before contributing material. The owner-approved [scoped licensing policy](LICENSE.md) assigns MIT to identified original software and schemas and CC BY 4.0 to identified original documentation. Verify rights, retain third-party notices and update the exact path inventory for new contributions. Public visibility alone grants no additional rights. Disclose concerns without publishing sensitive details.

## Validation

From the repository root, in a Python 3.11+ virtual environment:

```sh
python -m pip install -r requirements-research.txt
python tools/verify_custody.py
python tools/test_custody_negative.py
```

These checks establish custody and reproducibility of the frozen synthetic research only. They are not a legal review or product safety validation. No real robot execution or deployment is authorised.
