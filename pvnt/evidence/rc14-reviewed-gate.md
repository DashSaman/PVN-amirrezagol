# RC.14 acceptance status on CI evidence

The unmodified `scripts/release-gate.py` returned exit 1 / blocked (**7/22**) against the independent build of GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505): workflow commit `86e2fbc696973fb16def22b29e8278a7d3fecf51`, **29 of 29 jobs succeeded**. The result is [rc14-reviewed-gate.json](rc14-reviewed-gate.json); the job list is [rc14-ci-run.json](rc14-ci-run.json).

Candidate: integrated source revision `6810cdc21d86ac417a8a90ca547af7327f2be5ea` (development commit `5e62611305753414354244bb1394245e1e6d16c1`, tree `e9c58722fb4e057ddceff9bd9e2bbfac173bd168`), Go 1.27.5, module version `v1.0.0-rc.9-candidate.0.20261212000000-6810cdc21d86`, version label of the controller and manager `1.0.0-rc.14`, optional QUIC module `pvnt-quic 1.0.0-rc.14 (quic-go v0.66.0)`.

Artifact SHA-256 (verified byte-for-byte identical between GitHub Actions run `49170929505` and local clean Linux reconstruction of `6810cdc21d86ac417a8a90ca547af7327f2be5ea`):

- `pvnt-linux-amd64`: `b99bab5cf85068c7980bed1640c9b3010e1e82a64f23b19526255b292e8233c9`
- `pvnt-linux-arm64`: `756b4910bde9286870eb3f1721428ae05ae38ce1821477fb2f55905a927daa73`
- `pvnt-quic-linux-amd64` (optional module): `c908a183b3e49e11831b8281fc6972c7f3bfc8a8ad52b0683f0eb6ac0c70275b`
- `pvnt-quic-linux-arm64` (optional module): `45cf0145ca5050549f04e6a82170a1b8bfaa5b3c643f47bda136bbad91ec6366`
- `pvnt-reviewed-source.tar.gz`: `954598798c3db0ca44b3fc0fe0bfa56850151d9a846abacc344c0e0d2432e625`

The run's own reconstruction receipt is [rc14-ci-evidence/reconstruction-receipt.txt](rc14-ci-evidence/reconstruction-receipt.txt).

Evidence present (7): `unit_race`, `vet`, `amd64_build`, `arm64_build`, `local_integrity` and `local_chaos` from the files the `reviewed-build` and `integration` jobs published ([rc14-ci-evidence/](rc14-ci-evidence/), hashes in [rc14-ci-evidence-manifest.json](rc14-ci-evidence-manifest.json)): the full Go race suite, empty `go vet` output, both cross-arch builds, loopback integration + multipath lab, and all nine privileged regressions passed in separate network namespaces. And `supported_go_build` with scope `independent_review`, because the binaries were built by GitHub Actions from the pushed commit and inspected via `go version -m` against their exact hashed bytes (`Go 1.27.5`, `CGO_ENABLED=0`, `vcs=git`, `vcs.modified=false`, `vcs.revision=6810cdc21d86ac417a8a90ca547af7327f2be5ea`). That scope is compiler evidence; it is not a human security review.

Blocked (15): `signed_artifacts`, `security_review`, and the thirteen `real_staging` gates (`browser_live`, `wireguard_tcp_udp`, `xray_udp`, `wan_failover`, `session_continuity`, `mtu_mss_pair`, `queue_ab`, `engine_lifecycle`, `upgrade_rollback`, `wan_300`, `wan_600`, `wan_1000`, `soak_168h`). No threshold was changed. No customer server or production service was modified.

## How the gate was run, and what is not a byte copy

- Executed unmodified `scripts/release-gate.py` from reconstructed source `6810cdc21d86ac417a8a90ca547af7327f2be5ea` on the artifacts downloaded from GitHub Actions run `49170929505` with Go 1.27.5 in `PATH`.
- The evidence manifest ([rc14-ci-evidence-manifest.json](rc14-ci-evidence-manifest.json)) binds every evidence file's SHA-256 and both binary digests. The two binaries are retained in the owner's staged unsigned release bundle (`rc14-staged/`, never committed into git); their digests match `rc14-ci-evidence/SHA256SUMS` and `reconstruction-receipt.txt`.
- `vet-result.txt` holds one factual sentence recording that `reviewed-build`'s `vet.txt` was 0 bytes with exit status 0, because `release-gate.py` requires non-empty evidence files.

A CI job count (29 of 29) is not an acceptance gate. The verified commercial state is **7 of 22 (blocked)**. Not satisfied by this file: an independent human security review, an official Ed25519 release signature made with the owner's offline key, and every real-staging / wide-area / 168-hour soak gate.
