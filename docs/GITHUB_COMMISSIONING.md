# GitHub custody commissioning

Proposed remote: `OpenRGD/robotcompliance` (private). The connected GitHub account exposes repositories and commit/PR actions, but no repository creation action was found; no authorised Git CLI session is available in this environment. No existing dedicated repository was found in the accessible inventories checked. Do not upload unpublished research into an unrelated or public repository as a fallback.

Create a **private empty** repository using GitHub, without a README, licence or .gitignore. Grant the GitHub integration access to that repository. Do not enable GitHub Pages or connect a deployment pipeline to the entire research tree. If a repository already exists, inspect its exact HEAD, visibility and contents before importing; do not force push.

Import the supplied Git bundle using Git on a workstation authenticated to the intended GitHub account:

```sh
git clone robotcompliance-research-custody.bundle robotcompliance
cd robotcompliance
git remote set-url origin https://github.com/OpenRGD/robotcompliance.git
git push -u origin main
git push origin --tags
```

The bundle contains local import commits and annotated custody tags, not signed attestations. Verify remote HEAD and the custody tags after push. Run `python tools/verify_custody.py` from a clean clone. Protect main against force pushes/deletion; require PR review and checks when available under the plan. Set up human reviewer identities and access, no public pages/deployment, secret scanning if available, and periodic encrypted/offsite backup as appropriate. Do not enforce an unfulfillable reviewer requirement without a real reviewer; no self-approval as independent review. Branch protection and visibility cannot be claimed PASS until inspected on GitHub.

GitHub commissioning acceptance: private target verified; expected HEAD and all custody tags present; clone verifies archives and original validators; access and review settings reviewed; no automatic public projection; remote URL/commit recorded in milestone acceptance. Only then mark remote custody complete. Public editorial release is a separate gate.
