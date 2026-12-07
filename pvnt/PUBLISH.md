# PVNT full source and archive publication

Owner authorization for public publication has been obtained. Source history and all eight ZIP packages are ready in the separately supplied PVNT-Publication-Kit.zip. At the time of this document, the files have not yet been imported into this repository.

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
