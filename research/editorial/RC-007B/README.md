# RC-007B — Shared CMS consumer and editorial commissioning

Date: 18 December 2026. **Research preparation, not CMS import or public article release.**

The seven existing RC-005A.1 outline packets are reused, not replaced. This increment adds three substantive English manuscript candidates, RC-P001 (transition), RC-P004 (harmonised standards), RC-P007 (research method), plus a seven-item ordered editorial queue. The four remaining items stay outlines. Titles are inherited; proposed slugs and summaries are editorial working data, not assigned CMS identifiers. The first two manuscripts use limited current primary-source checks of the corrected Machinery Regulation, Decision 2026/2015 and Commission's dated 16/17 December announcement. The new list's expected 31 December OJ publication remains an announcement, not a verified reference. RC-P007 uses exact original synthetic experiment counts and the missing-dependency negative control; no real robot or independent validation. No frozen claim is changed or approved.

## Shared CMS handoff

The existing owner is responsible for registration, domain identity, membership, draft admission, actual content/version creation, save/readback, source attestation, rights and public delivery. Reuse its ordinary post Markdown editing workflow. The proposed site code is robotcompliance and only the canonical domain is proposed as the CMS identity; spelling and thematic aliases remain hosting redirects. This is a content preparation envelope, not an RPC payload or grant. Markdown body uses the existing bounded Markdown format; bibliography entries retain precise locators and unverified status. No actual site/content/version/actor identity or verified_at is generated. Do not copy graph records into independent editable CMS tables. No special scientific path, database migration, new CMS or duplicate editor. No automatic author credit, no media.

Live owner qualification and actual least-privilege site-scoped draft admission remain prerequisites to create/save/readback. Publication and source/rights review are separate. See the existing private database coordination issue for owner-specific implementation and current live findings; private implementation details are not reproduced here. Public portal v0.1 is unchanged; no experimental records or manuscripts are admitted to public delivery.

## Run

```sh
python -m unittest discover -s research/editorial/RC-007B -p 'test_*.py' -v
python research/editorial/RC-007B/commission.py --out rc-editorial
```

The CI exports three Markdown manuscripts and three structured draft preparation packets plus queue.json. Each packet binds the exact outline digest and claim/source locators, has a deterministic digest, and can be verified by regeneration. Selected section associations are editorial review hints, not proof of factual correctness. Unused outline claims are explicit. Source rows remain UNVERIFIED_FOR_CMS and author/rights review pending. Only explicitly admitted content should be transferred using existing authenticated CMS procedures after a real site/version receipt; no write tool in this package. This is working research material in the public research repository, not a public portal publication.
