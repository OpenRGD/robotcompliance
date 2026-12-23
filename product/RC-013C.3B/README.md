# RC-013C.3B — Original Simulation Evidence Custody

**Local custody preparation only; historical original import HOLD.** C.3A #57 merged at `08d66ed53f9d2387fd21c4236d9bc024081031c2`, post-merge CI 51416733135 3/3 PASS. C.2 remains separately HOLD. The historical nominal readback report content is available as extracted text, but its original bytes and the local Workcell/nominal/import bundles were not retrieved. Do not generate a purported historical original hash or passport from extracted text. No private source data is committed.

## Recover the existing experiment, not a new experiment

`custody.py` is a Python 3.11+ standard-library-only read-only collector and inspector. The operator explicitly supplies the directory containing the original report, the three existing experiment directory names (base import, nominal, Workcell), and optional original ZIP filenames. It does not execute accept.py, verify.py, Isaac, USD, a robot, or any file in the bundle. It does not follow report paths. It captures the selected trees and exact original bytes into a new ZIP, with a SHA-256 per file. Refuses overwrite, symlinks/reparse/special files, unsupported names and excessive files/size. Max 1024 regular files, 256 MiB per file, 512 MiB total, report 64 KiB. Intended for static local experiment folders under operator control, not a hostile concurrent filesystem or secure archival service. Do not include unrelated/private credentials in selected folders. Output remains private.

Example (replace placeholders with exact existing folder/file names, including extension):
```powershell
py -3 -I -S -B .\custody.py capture --root "$HOME\Downloads" --report ORIGINAL-REPORT.json --base-dir BASE-IMPORT --nominal-dir NOMINAL --workcell-dir WORKCELL --archive WORKCELL.zip --archive NOMINAL.zip --out "$HOME\Downloads\RC-013C3B-originals.zip"
```

Optional `--expected-report-sha256` is an independently retained earlier report SHA-256 (bare lowercase hex), never a hash invented from an extracted representation. The archive index records the observed bytes and whether a previous pin was supplied. Missing selected directories/archives are recorded; a report is required. Match the report-declared runner and manifest SHA-256 against actual captured files, and check presence of the reported composed layer names against the inventory, without resolving those references. An archive is captured as opaque bytes, not unpacked or interpreted. Only matching member bytes and presence are established, not authenticity, complete composition, manifest dependency closure or simulator execution. The manifest's real historical structure must be reviewed separately when available; do not invent it or count a file list as a verified dependency graph.

Inspect the returned archive privately:
```sh
python3 custody.py inspect --archive RC-013C3B-originals.zip
```
The inspector checks member names, size limits, exact inventory, hashes, reported runner/manifest matches and the report/layer summary again. It never trusts a previous report pin from the index; supply it separately when available. It does not extract files. ZIP SHA-256 is an observed receipt, not a signature or permission. Preserve original bytes and the separate independently retained pins.

## Gate to first experimental passport

After actual originals arrive: reconcile the report, exact original runner and manifest, manifest-declared dependency bytes and all composed layers; preserve missing/mismatch explicitly. If a historical hash does not exist, record observed custody rather than invent prior authentication. Qualify an explicit owner-retained B.1 simulated-instance/configuration/source link for the actual experiment, not the C.3A fixture. Then reuse C.3A `project_report` / `cli.py` with exact original report bytes and pinned binding. Retain the report, binding, workspace, descriptor, batch, receipt, passport and custody bundle privately. No automatic creation of identity, physical linkage, review, persistence or authority. Keep reference model, simulation and physical robot distinct.

The first original-experiment passport remains HOLD until these real inputs are present. CI here uses only synthetic bytes to test collection and inspection; it is not an original experiment or an Isaac rerun. No changes to frozen B contracts, C.3A, database/IAM, public portal or robot.
