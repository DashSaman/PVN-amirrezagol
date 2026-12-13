# RC.14 software bill of materials

CycloneDX 1.6 documents for the `1.0.0-rc.14` candidate from GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505):

1. Core controller (`pvnt.local/core`, `sbom` job via `cyclonedx-gomod` v1.12.0, Go 1.27.5):
   - [rc14-sbom-amd64.cdx.json](rc14-sbom-amd64.cdx.json)
   - [rc14-sbom-arm64.cdx.json](rc14-sbom-arm64.cdx.json)
2. Combined release SBOM (`pvnt` + optional `pvnt-quic` module, `quic` job via `scripts/release-sbom.py`, Go 1.27.5):
   - [rc14-sbom-quic-amd64.cdx.json](rc14-sbom-quic-amd64.cdx.json)
   - [rc14-sbom-quic-arm64.cdx.json](rc14-sbom-quic-arm64.cdx.json)

| Target | Core `pvnt` SHA-256 | Core SBOM SHA-256 | Optional `pvnt-quic` SHA-256 | Combined SBOM SHA-256 |
|---|---|---|---|---|
| `linux-amd64` | `b99bab5cf85068c7980bed1640c9b3010e1e82a64f23b19526255b292e8233c9` | `b28a64b7dda219e68d810ff5c037e116cad6fa18be16706d33a65dca80267315` | `c908a183b3e49e11831b8281fc6972c7f3bfc8a8ad52b0683f0eb6ac0c70275b` | `26722123f05b81b59d3a5d7de6b75d6020785364ff7678011b16fa868811ab9f` |
| `linux-arm64` | `756b4910bde9286870eb3f1721428ae05ae38ce1821477fb2f55905a927daa73` | `3059009d6f8ca20a7bc12cf1358f369982dbd28dd0790a38ca73242376366ff2` | `45cf0145ca5050549f04e6a82170a1b8bfaa5b3c643f47bda136bbad91ec6366` | `de815b1dec0fd792403b3097ba63190bd549cc7b372e5166e1c3f4ac9609f35c` |

## What the documents say

- **Source**: integrated revision `6810cdc21d86ac417a8a90ca547af7327f2be5ea` (tree `e9c58722fb4e057ddceff9bd9e2bbfac173bd168`, development commit `5e62611305753414354244bb1394245e1e6d16c1`), produced by `ci/reconstruct-reviewed-source.sh`.
- **Core controller (`pvnt.local/core`)**: **zero third-party Go modules** — only `pvnt.local/core` and the Go 1.27.5 standard library. `govulncheck` v1.11.0 reported `No vulnerabilities found.` ([rc14-ci-evidence/vulnerability-scan.txt](rc14-ci-evidence/vulnerability-scan.txt)).
- **Optional QUIC module (`pvnt.local/pvnt-quic`, separate Go module in `quic/`)**: `github.com/quic-go/quic-go v0.66.0` (MIT), `golang.org/x/crypto v0.54.0` (BSD-3-Clause), `golang.org/x/net v0.56.0` (BSD-3-Clause), `golang.org/x/sys v0.47.0` (BSD-3-Clause). `govulncheck` v1.11.0 reported `No vulnerabilities found. Your code is affected by 0 vulnerabilities.` ([rc14-ci-evidence/quic-govulncheck.txt](rc14-ci-evidence/quic-govulncheck.txt)).
- **Manager (`manager/pvntmgr`)**: pure Python standard library (zero third-party runtime dependencies). Optional test-only dependency: `playwright` (used only by `scripts/browser-fixture-test.py` and `scripts/browser-test.py`).
- Produced independently on GitHub Actions runners from pushed review commit `86e2fbc696973fb16def22b29e8278a7d3fecf51`; not signed by the owner's offline key and not a human security review.
