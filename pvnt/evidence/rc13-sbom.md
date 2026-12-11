# RC.13 software bill of materials

One CycloneDX 1.6 document per build target of the RC.13 candidate, made by the `sbom` job of GitHub Actions run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163): [rc13-sbom-amd64.cdx.json](rc13-sbom-amd64.cdx.json) and [rc13-sbom-arm64.cdx.json](rc13-sbom-arm64.cdx.json). Both are byte copies from the run's artifact `pvnt-sbom`; the digests below are the ones the job printed.

| Target | Binary SHA-256 of the run | SBOM file SHA-256 | Module version printed by `go version -m` |
|---|---|---|---|
| amd64 | `405bab1b2eeab946b907d2b4bac92674d9abdb83e61a07ecd6c0dc0d1af6e5cf` | `e0108938a7256bec8a87c9ba2189c4f5c012c180ee014295f8cfbcac0d8ae1d1` | `v1.0.0-rc.9-candidate.0.20261211000000-e5d17a2acc20` |
| arm64 | `3f422acb1a7e9104774caf072825a86c84dd48b472599b4541d3c56e5d069490` | `cf7a5d6429249a32f8192dd0495ebd5ec9162407479706337c662af1f388f372` | `v1.0.0-rc.9-candidate.0.20261211000000-e5d17a2acc20` |

## What the documents say

- Source: integrated revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a` (tree `2608b8888a02f1f93dcc73e3771263d5fa07ab58`), produced by `ci/reconstruct-reviewed-source.sh` from the base bundle commit `2100376057bcdba54a5d324fa3fd3f2d370b0565` and the registered overlays; the run's receipt is [rc13-ci-evidence/reconstruction-receipt.txt](rc13-ci-evidence/reconstruction-receipt.txt).
- Generator: `cyclonedx-gomod` v1.12.0, run in the reconstructed source with `GOOS=linux`, the target `GOARCH`, `CGO_ENABLED=0` and the standard library included; Go 1.27.5.
- Components: one application, `pvnt.local/core`, and one library, the Go standard library `go1.27.5`. No third-party Go module is part of either binary. `govulncheck` v1.11.0 in the same run printed "No vulnerabilities found." ([rc13-ci-evidence/vulnerability-scan.txt](rc13-ci-evidence/vulnerability-scan.txt)).
- Third-party imports of the Python tools of the same source, found by script (`ast`, standard library and the source's own modules removed):
- `playwright`: `scripts/browser-fixture-test.py`, `scripts/browser-test.py`
Python tools are not SBOM components; the line above is an import inventory, not a dependency list with versions.

## Read the version field with care

The module has no version line in `go.mod`. The `version` of the application is the pseudo-version that Go derives from the nearest tag, `v1.0.0-rc.10-candidate`, at the base commit: `v1.0.0-rc.10-candidate.0.20261207224637-2100376057bc`. It does not name the candidate, here as in the RC.12 documents. The table above gives the module version of the binaries.

## Limits

- Unlike the RC.12 documents, these carry no `pvnt:*` property that names the source revision and the binary hash: the CI job stores the generator's output unchanged. Their binding to the candidate is the run, the receipt and the digests in the table, not a field inside the document.
- They were not validated against the CycloneDX 1.6 schema in this cycle; the RC.12 documents of the same generator version were.
- Made on GitHub's runner from the pushed commit: independent of the author's build host, but not signed and not reviewed by a person.
- No file level inventory and no license texts were requested.
