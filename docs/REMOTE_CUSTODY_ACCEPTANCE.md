# RC-RESEARCH-01B — Remote custody acceptance

Date: 2026-12-09. Status: remote import verified in part; governance commissioning candidate.

## Observations

The owner reported creating the public repository, cloning the public-candidate bundle, pushing main and six annotated custody tags, and checking the remote refs and default branch using Git and GitHub CLI. The exact baseline is b8c0a185f899aa88d165d795f78b6e4d296f44d6. GitHub connector metadata confirmed repository OpenRGD/robotcompliance, public visibility, main as default branch, administrator/push permissions, and accessibility of that commit. README and governance file blob IDs matched the local bundle. The remote tag listing is owner-provided evidence, not a separate connector read of every tag.

The clean local bundle clone contains 105 tracked files, eight commits and six annotated custody tags. Local revalidation returned 84/84 custody checks, 4/4 inherited validators and 6/6 negative tests. 91 claims remain candidates and zero approved. This is not a clean clone from the actual remote, not legal or scientific validation, and not a comprehensive rights/security audit.

| Ref | Peeled commit |
|---|---|
| custody/rc-002a | 2a903bdd58f39db501da587d8b729428f33d6912 |
| custody/rc-002b | e62e81604f855e996e02667adb72206f10e092cb |
| custody/rc-002b.1 | 30be08d10ad6a7562567f8bc67bd302ac9720ac8 |
| custody/rc-002b.2 | d47028d0b92ba1d433d3612e93572124d464bd13 |
| custody/rc-002b.3 | de472aefe608315027605250c31be364af3e61b7 |
| custody/rc-research-01a | 83e273088dc17d7a61ddbd07a5195362706c28ed |

## Remaining acceptance

- Record explicit owner clearance for exact disclosure scope, reachable history, rights and confidentiality; the successful public push is an observed decision to publish, not a complete rights assessment.
- Verify a fresh clone from GitHub and all remote refs.
- Run the proposed read-only CI on the exact PR head; require the check for main only after a successful run.
- Configure main rules to require pull requests and prevent force pushes and deletion. Add actual review requirements once reviewers are appointed; do not count automated or self-review as independent.
- Protect custody tags against alteration and deletion with repository rulesets as supported.
- Verify repository collaborators and Actions permissions; keep secrets and privileged workflows outside the public research workflow.
- Confirm GitHub Pages and deployment automation are disabled; maintain separate portal/CMS admission.
- Establish licensing after rights review; no licence or approved guidance is created by this change.

No CMS, production site, database or robot operation changes are in scope.
