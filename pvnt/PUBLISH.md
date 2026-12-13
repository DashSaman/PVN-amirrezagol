# PVNT full source and archive publication

Owner authorization for public publication has been obtained. Source history and all eight ZIP packages are ready in the separately supplied PVNT-Publication-Kit.zip. At the time of this document, the files have not yet been imported into this repository.

## Release signing (RC.14 — `1.0.0-rc.14`)

No signed release is published yet. An unsigned staged RC.14 bundle (containing byte-identical `pvnt-linux-amd64`, `pvnt-linux-arm64`, `pvnt-quic-linux-amd64`, `pvnt-quic-linux-arm64`, `pvnt-reviewed-source.tar.gz`, CycloneDX 1.6 SBOMs, `release-work/stage/`, `SHA256SUMS.unsigned`, and `OWNER-SIGNING-INSTRUCTIONS.txt`) is prepared for the owner's offline signing machine holding the Ed25519 key:

```sh
python3 scripts/release-sign.py payload --stage release-work/stage --version 1.0.0-rc.14 --key /secure/offline/pvnt-release.key
python3 scripts/release-build.py pack --out release-work --version 1.0.0-rc.14 --source-rev 6810cdc21d86ac417a8a90ca547af7327f2be5ea --git /path/to/reconstructed-source --sbom-amd64 sbom/sbom-linux-amd64.json --sbom-arm64 sbom/sbom-linux-arm64.json --changelog /path/to/reconstructed-source/CHANGELOG.md --release-url https://github.com/DashSaman/PVN-amirrezagol/releases/download/v1.0.0-rc.14 --channel rc --pubkey /secure/offline/pvnt-release.pub
python3 scripts/release-sign.py release --dir release-work/release --key /secure/offline/pvnt-release.key
python3 scripts/release-build.py verify --dir release-work/release --pubkey /secure/offline/pvnt-release.pub --version 1.0.0-rc.14
```

The full sequence (stage, payload, pack, release, verify) is in the source's `RELEASE-PROCEDURE.md`. A release candidate is published as a pre-release (`v1.0.0-rc.14`) with its limits named. A stable release is published only after 22 of 22 gates and explicit owner approval. A laboratory or CI key authorises nothing.

## Import

Extract the publication kit on a device with Bash, Git, Python 3 and sha256sum. Authenticate Git to GitHub using your existing credential helper. With GitHub CLI, use `gh auth login` and `gh auth setup-git`. Set your own Git author identity if necessary. Do not send access tokens through chat or embed them in scripts.

From the extracted kit directory:

```sh
bash publish.sh --dry-run
bash publish.sh --publish
```

The kit verifies all original archive checksums, clones the destination main branch into a temporary directory, imports the original source history as an additional parent, and places the exact latest source tree under `pvnt/source/`. The original ZIPs, bundle and checksums are copied into `pvnt/releases/`. It pushes main and eight namespaced tags atomically, without force. Existing paths outside `pvnt/` remain untouched. Existing source/archive directories or conflicting namespaced tags cause an abort. GitHub rules or concurrent updates can also safely reject the push.

The import was tested against a local bare Git repository, including exact source-tree identity, archive checksums, tag creation and preservation of an unrelated root file. This is not a successful live GitHub import. Native GitHub Release objects are not created by this import; archive files are tracked in the repository instead.

## Expected history

| Tag after import | Original tag object | Original source commit |
|---|---|---|
| pvnt/v0.1.0 | `21628c641975b2e13f64bd51c31e615904ae8e34` | `fda8014089d529221b8255165737afa57a5ced4e` |
| pvnt/v0.2.0 | `aee85fe468c99e55931f35ebfa685d0010311787` | `c41597933f22ce3a837f47b917ee7658b3400d72` |
| pvnt/v0.3.0 | `ea5b36167fbee28049d8a832b829fe31a7445e6b` | `23d4c6cd5cd6818af4771e5d324c2eebc1057fa3` |
| pvnt/v0.4.0 | `eec40d9b306223ae2c74c0c9367502138a68fbb1` | `b3f6557b27b1628efeb427de67d75197ce67bb87` |
| pvnt/v0.5.0 | `438a73ed5304ed4fca9890d9019dd36ee9dc0c9d` | `e2de43c8266a66e8953d6951474b6a6593f21b1c` |
| pvnt/v0.6.0 | `164b9616c808dfe61334c252a3a13a9b11add8bb` | `fd8c9eec841e158c5c952841eb66836e57f96403` |
| pvnt/v0.7.0 | `8cbed92cb09e5ce21944ac498f7ab0787b0ec8db` | `a42a0c8b667a4ca240042ace0b3c99b41c3d1cc5` |
| pvnt/v0.8.0 | `011f9800044531ababd8cb32ebe2ad0d92d3e205` | `831a4a8dd03b53cbae0decaa041c00c9f0a6f3ab` |

Original bundle SHA-256: `d2b68c5f340e5339e338b744da1c4a47ae90a9d63c27903da291729d26d8e34e`.

Latest original source-tree object: `c7123ebe27fad433c915bcd5eb4f8d06bc0df49a`.

See [original archive hashes](SHA256SUMS). All versions are engineering previews; do not treat this publication as production acceptance.

## Review repository history

The review branch `pvnt-review-rc11-hardening` carries eleven commits since the RC.12 evidence binding (`d327a12`). Two extend CI for this cycle: `18e5b86` (add ShellCheck, native ARM64 and SBOM jobs) and `740a553` (run the netlink regression natively on ARM64 too). Nine carry RC.13: `abe1f21` (add the four RC.13 overlays and their notes), `ce372e1` (register the RC.13 overlays in the reconstruction script; add the job definitions `xui-integration`, `installer-lifecycle` and `python-310`), `92f34ef` (record the decisions ADR-10 to ADR-19 of the RC.13 cycle), `197c352` (mark the status documents as RC.12 until the RC.13 evidence is bound), `c5aa211` (RC.13 overlays of the frozen source; CI found a defect in the manager), `f0c87a3` (create the evidence directory before the laboratory; the switch lab reads the versions), `0cbbdfe` (RC.13 overlays of the re-frozen source; two defects of the tests themselves), `e0920e2` (the manager suites step runs on the amd64 runners only) and `acf0b67` (the real systemd installer test step runs on the amd64 runners only). The commits that bind the RC.13 evidence follow them. These commits are part of the history this document describes; they are pushed, and the workflow run of `acf0b67` is the green run the evidence is bound to.
