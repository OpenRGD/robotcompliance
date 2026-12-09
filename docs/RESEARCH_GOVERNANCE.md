# Governance and publication boundary

## Canonicality and source records

Git is the proposed durable record of research. The five historical ZIPs are immutable originals, with verified SHA-256 digests. Their extracted trees are byte-identical, read-only views. The catalog points to existing source/claim schema files. Inherited IDs S01–S21 and RC-C-001–091 are not reissued. A hash proves byte equality relative to the imported baseline; it does not establish source authenticity, legal correctness, authorship, a qualified timestamp or independent review. The earlier source audits disclose retrieval limitations. Store official URLs, precise provisions and version metadata; capture authentic OJ identifiers and lawful source evidence in later review. Never invent retrieval timestamps or source snapshots. A consolidated text is a working aid, not a substitute for authentic acts and amendments. Recheck temporal applicability and subsequent legal changes during review. Standard metadata is not proof of harmonisation or a full-text licence.

## Review lifecycle

The imported corpus is frozen at candidate. Review decisions are append-only receipts keyed by claim ID, exact content digest, source version/locator and reviewer identity; original bytes remain unchanged. The review queue indexes the original claims and specifies review lanes; it is not an alternative editable legal corpus. For every claim, confirm source access, precise citation, applicability, limitations, and whether the kind is correct. If the source is missing, contradictory, inaccessible or out of date, hold rather than infer. Correct claims through a versioned successor with explicit supersession; keep historic records. Research hypotheses and experiments must never be published as established legal obligations.

| State | Meaning |
|---|---|
| candidate / HOLD | not approved; source or review may be incomplete |
| reviewed | review performed; can still contain open findings |
| approved for specified editorial scope | all required human reviews and editorial admission recorded for exact digest |
| rejected | documented rejection; preserve history |
| superseded | successor exists; preserve historical version and reason |

Evidence for a legal claim requires a competent legal review; claims with engineering or safety implications require qualified safety engineering review in addition. Standards metadata and guidance need source verification, temporal and editorial review; any derived applicability or harmonisation statement additionally requires legal/technical review. Experimental claims need method and result review with independence appropriate to the scientific claim. All portal content and claims presented as approved findings need editorial approval. Public disclosure of explicitly labelled candidate research for scrutiny requires a separate owner and rights clearance, described in PUBLIC_RESEARCH_CUSTODY.md; it never changes the review or editorial state. Missing review or disagreement remains HOLD. No automated role or test outcome may change this state.

## Review receipt proposal

Use `research/review/receipt.schema.json` as a proposed interchange envelope, not a deployed CMS contract. Record review outcome (hold, corrections requested, accepted, rejected), named reviewer, role, independence declaration, source evidence and decision rationale, date, exact claim digest and review commit. Review receipts alone are not publish authorisations. An eventual publication manifest must reference the accepted exact revisions, reviewers, approved scope, source dates, and responsible editorial sign-off; unresolved findings block admission. This milestone deliberately creates no approval receipts or publication manifest.

## Change control

Create a branch and PR per milestone. PR includes scope, reason, lineage, source changes, validation command/results, limitations, rights review, review decisions and non-goals. No force pushes, historical baseline edits, hidden overwrites or reusing identifiers for different claims. Separate custody tags from release tags. Require human approvals where supported; never simulate independent human approval. Set main branch protections in GitHub once the remote exists; actual enforcement remains pending. Keep research tooling non-actuating, offline and separate from any production deployment.

## Publication architecture

GitHub: source-controlled research and evidence; shared CMS: editorial workflow and approved projections after schema reconciliation; public portal: approved versions only. Research drafts must not leak via web build artifacts, APIs, public file storage or search. No CMS, database, Vercel, DNS or automatic pipeline change is part of this milestone. Before any public GitHub disclosure verify copyright, licences, privacy, security and owner approval for the exact revision and reachable history. Before editorial publication, also verify source currency, independent legal/engineering review and a human editorial admission decision. Revoke/supersede affected projections when source changes; retain historical versions and reason. No independent review completed and zero claims approved as part of this import.
