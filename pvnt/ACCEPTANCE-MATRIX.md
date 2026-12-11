# Commercial acceptance matrix

The source of truth is `scripts/release-gate.py` of the reconstructed source. Its thresholds were not changed in this cycle; the gate list has 22 entries and was not changed. Recorded 2026-12-11 for the RC.13 candidate. The CI lines below are bound to the green run of 2026-12-11; the files named `rc13-*` under `evidence/` hold its gate result, job list, evidence files, reconstruction receipt, software bill of materials, installation laboratory results and result texts.

## Candidate identity

| Field | Value |
|---|---|
| Version label of the binary | `1.0.0-rc.13` (ADR-10 supersedes ADR-07: a release cannot exist without a name; it is a pre-release label; a stable version is published only after 22 of 22 gates and the owner's approval) |
| Delivery | four overlays by area on the unchanged base bundle (`ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`), applied after the RC.12 overlays by `ci/reconstruct-reviewed-source.sh`, each checked by the SHA-256 of its uncompressed content; deterministic review commit "Verified RC.10 to RC.13 review overlays", dated 2026-12-11, author "PVNT isolated CI"; notes in [patches/RC13-A-CONTROLLER.md](patches/RC13-A-CONTROLLER.md), [RC13-B-MANAGER-INSTALLER.md](patches/RC13-B-MANAGER-INSTALLER.md), [RC13-C-TOOLS-LABS.md](patches/RC13-C-TOOLS-LABS.md), [RC13-D-DOCUMENTS.md](patches/RC13-D-DOCUMENTS.md) |
| Integrated source revision | `e5d17a2acc209eb7b576508d92d5de9383a5a75a` |
| Source tree | `2608b8888a02f1f93dcc73e3771263d5fa07ab58` (proved equal to the development tree by a reconstruction in the laboratory on 2026-12-11: "TREES MATCH") |
| Linux AMD64 SHA-256 (laboratory reviewed build, 2026-12-11) | `405bab1b2eeab946b907d2b4bac92674d9abdb83e61a07ecd6c0dc0d1af6e5cf` |
| Linux ARM64 SHA-256 (laboratory reviewed build, 2026-12-11) | `3f422acb1a7e9104774caf072825a86c84dd48b472599b4541d3c56e5d069490` |
| Compiler | Go 1.27.5, `CGO_ENABLED=0`, `-trimpath` (1.27.4 carries four published standard-library vulnerabilities that 1.27.5 fixes) |
| Module version printed by `go version -m` | `v1.0.0-rc.9-candidate.0.20261211000000-e5d17a2acc20` (Go derives it from the commit date and revision; the version label of the binary is `1.0.0-rc.13`) |
| Software bill of materials | two CycloneDX 1.6 documents from the `sbom` job of run 48816286163 (`cyclonedx-gomod` v1.12.0, Go 1.27.5); besides the application each lists only the Go standard library `go1.27.5`, no third-party module. The `version` field of the application is the pseudo-version of the nearest tag and does not name the candidate ([evidence/rc13-sbom.md](evidence/rc13-sbom.md)) |
| CI build of GitHub Actions for the same revision | byte-identical to the laboratory reviewed build: amd64 `405bab1b2eeab946b907d2b4bac92674d9abdb83e61a07ecd6c0dc0d1af6e5cf`, arm64 `3f422acb1a7e9104774caf072825a86c84dd48b472599b4541d3c56e5d069490`, the values of the run's `SHA256SUMS` and reconstruction receipt ([evidence/rc13-ci-evidence/reconstruction-receipt.txt](evidence/rc13-ci-evidence/reconstruction-receipt.txt)) |
| CI run for this revision | GitHub Actions run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) on review commit `acf0b67`, 27 of 27 jobs succeeded, for source revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a` |
| Gate result | the unmodified `scripts/release-gate.py`, run on the evidence of run 48816286163, returned exit 1 / blocked: 7 of 22 gates with evidence present (`unit_race`, `vet`, `amd64_build`, `arm64_build`, `local_integrity`, `local_chaos`, `supported_go_build`) and 15 missing (`signed_artifacts`, `security_review` and the thirteen real-staging gates) ([evidence/rc13-reviewed-gate.json](evidence/rc13-reviewed-gate.json); how it was run: [evidence/rc13-reviewed-gate.md](evidence/rc13-reviewed-gate.md)) |

Provenance, stated plainly: the detailed commit history of RC.13 lived on the development disk that Windows flagged as corrupt on 2026-12-11 (drive E:, `Ntfs` event 98 at 16:22:17). The verified tree of 2026-12-09 was recovered from the staged tree the installation laboratory had run on, and fourteen commits of 2026-12-11 were made in a new development repository (from the recovered tree to the final source `6de1ad32e0f849f275c12faf00c4cd2785c08a78`). The content is the same tree that passed the laboratory on 2026-12-09 plus those commits; equality is proved by tree identity; the intermediate commit titles of the cycle are lost with that disk (ADR-19).

The verified state is **7 of 22**, bound to this candidate. It supersedes the 7 of 22 of the previous candidate ([rc12-reviewed-gate.json](evidence/rc12-reviewed-gate.json)); evidence cannot be transferred between binaries, because the gate binds it to artifact digests, so it is established again for the RC.13 artifacts. Production ready: **NO**. No release is published.

## Status by gate

Scope is what the gate requires: `local`, `independent_review` or `real_staging`.

| # | Gate | Required scope | Status | Implementation | Missing evidence | Remaining blocker |
|---|---|---|---|---|---|---|
| 1 | `unit_race` | local | **Present** for RC.13 (CI) | `scripts/build-reviewed.sh` | none | none |
| 2 | `vet` | local | **Present** for RC.13 (CI) | `scripts/build-reviewed.sh` | none | none |
| 3 | `amd64_build` | local | **Present** for RC.13 (CI) | `scripts/build-reviewed.sh` | none | none |
| 4 | `arm64_build` | local | **Present** for RC.13 (CI) | `scripts/build-reviewed.sh` | none | the binary is cross-compiled; execution evidence comes from the `installer-lifecycle` job on GitHub's `ubuntu-24.04-arm` runner: all 57 assertions passed with the real arm64 binary in the runs [48809744125](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48809744125), [48815418055](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48815418055) and [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) (Ubuntu 24.04.5), while the manager still prints `untested (ubuntu 24.04 on arm64 has no real installer test yet; it is untested, not supported)` for that platform, because its support table has no arm64 row in RC.13 ([evidence/rc13-install-lab-arm64-2404.json](evidence/rc13-install-lab-arm64-2404.json)) |
| 5 | `local_integrity` | local | **Present** for RC.13 (CI) | `scripts/integration.py` | none | none |
| 6 | `local_chaos` | local | **Present** for RC.13 (CI) | `scripts/integration.py` | none | none |
| 7 | `supported_go_build` | independent review | **Present** for RC.13 (independent build) | gate inspects the hashed bytes of both artifacts | none | none for this criterion; it is compiler evidence, not the security review of gate 17 |
| 8 | `signed_artifacts` | independent review | Missing (OPEN) | `scripts/release-sign.py`, run by the owner on a machine that holds the key; gate verification with an external public key and fingerprint | a detached Ed25519 signature made with the owner's key, which must stay outside the repository | owner key and independent verification; a laboratory or CI key authorises nothing |
| 9 | `browser_live` | real staging | Missing (OPEN) | `scripts/browser-test.py`; CI job `browser` on a disposable runner | a run against a real staging node | real staging host |
| 10 | `wireguard_tcp_udp` | real staging | Missing (OPEN) | `scripts/native-mark-lab.py --wireguard`; CI matrix job | a run on real WireGuard paths between real peers | real staging hosts |
| 11 | `xray_udp` | real staging | Missing (OPEN) | same lab over veth with the pinned Xray 26.11.9 (passed on the lab host) | a run on the real Iran to foreign path | real staging hosts; UDP does not pass through the userspace tunnel in RC.13, and the real X-UI/Xray UDP tests are in progress for the next candidate, not part of RC.13 |
| 12 | `wan_failover` | real staging | Missing (OPEN) | mechanism verified in loopback integration and namespace labs | a recorded failover and failback on the real topology with timings | real staging hosts |
| 13 | `session_continuity` | real staging | Missing (OPEN) | loopback integration records "broken existing stream not migrated"; no migration is promised | a recorded full gateway failure on real links and the resulting session state | real staging hosts; architectural limitation is recorded, not solved |
| 14 | `mtu_mss_pair` | real staging | Missing (OPEN) | `scripts/link-lab.py` (passed on the lab host), `scripts/paired-mtu.py` | a coordinated bilateral change with rollback on real peers | real staging hosts |
| 15 | `queue_ab` | real staging | Missing (OPEN) | `scripts/queue-ab-lab.py` | an A/B at 300, 600 and 1000 Mbps on the real uplink | real staging hosts |
| 16 | `engine_lifecycle` | real staging | Missing (OPEN) | `scripts/engine-guard.py`, `scripts/engine-control.py`, CI systemd fixture; the manager's real systemd life cycle tests passed, including a rollback right after four restarts filled the start limit | start, stop, restart, reload, health check, upgrade and rollback of the actual engines on staging | real staging hosts with the engines installed |
| 17 | `security_review` | independent review | Missing (OPEN) | none; cannot be produced by the author | a review by an independent human reviewer of the final source and binaries | independent reviewer appointed by the owner; the automated review of 2026-12-11 by one agent is not this review |
| 18 | `upgrade_rollback` | real staging | Missing (OPEN) | `scripts/stage-release.py`, `signed-stage.py`, `release-switch.py`, CI signed-switch lab; the manager adds update with automatic switch-back, rollback and a real systemd life cycle test | an operational upgrade and rollback on a real node with the production service | real staging host |
| 19 | `wan_300` | real staging | Missing (OPEN) | `scripts/acceptance-long.py`, `staging-payload.py` | at least 3600 s at 285 Mbps or more with verified integrity | real staging hosts and traffic budget |
| 20 | `wan_600` | real staging | Missing (OPEN) | same | at least 7200 s at 570 Mbps or more with verified integrity | real staging hosts and traffic budget |
| 21 | `wan_1000` | real staging | Missing (OPEN) | same | at least 86400 s at 950 Mbps or more with verified integrity (about 10.8 TB) | real staging hosts, traffic budget and owner authorization of the cost |
| 22 | `soak_168h` | real staging | Missing (OPEN) | `scripts/soak-record.py`, `soak-sample.sh` | 604800 s with coverage of 0.99 or more, zero unplanned restarts and verified integrity | 168 hours on dedicated staging; no shorter run counts; idle memory has been observed for 55 minutes only |

## What every real-staging gate needs

One Iranian gateway and foreign exit servers in the target countries, dedicated to testing and carrying no customer traffic, installed with the signed candidate, plus owner authorization. A gate may only be declared with scope `real_staging` after the run; loopback and namespace results never count. A run on a customer production server is forbidden without explicit permission.

## What this cycle changed in the matrix

- No gate was removed, relaxed, raised, lowered or redefined, and none was declared passed. The seven local/independent-build gates come from CI; `signed_artifacts` needs the owner's key; the thirteen `real_staging` gates need dedicated hosts, a traffic budget and owner authorization; `security_review` needs an independent human reviewer; `soak_168h` needs its 168 hours.
- The candidate identity changed, so all evidence must be re-bound to `e5d17a2a…` by a CI run. A CI job count (22 definitions, 27 jobs in a run) is not an acceptance gate.
- RC.13 added the release pipeline and bootstrap scripts that verify before anything runs, the manager (`pvnt-manager`) with the installation and life-cycle commands and a 20-item bilingual menu, gateway pairing with one-time tokens, built-in SOCKS5 egress on the gateway (off by default), a durable policy audit, route failure categories, the real installation laboratory and the X-UI plan/apply/verify/rollback tools (see the RC13-A…D overlay notes).
- Thirteen defects that the real installation laboratory, the reviewed build and CI found in this cycle were fixed (eleven in the product and its installer tests, two in the tests themselves), among them a rollback to a release whose update had just failed its health check, a restrictive umask, service-user ownership of staged releases, an uninstall that removed `/usr/local/bin`, a rollback refused by systemd's start limit, and an uninstall that ended in a traceback without root on a host with a root-only `sshd_config.d` file; the complete list is in [TEST-RESULTS.md](TEST-RESULTS.md).
- An automated security review by one agent on 2026-12-11 (not an independent human review; gate 17 stays open) found no Critical or High finding, two Medium findings and several Low/Information findings; the fixes are in preparation on a branch for RC.14 and are NOT part of RC.13.
- The resource baseline was not re-measured for RC.13; the numbers of RC.12 stay what they are: loopback evidence for RC.12 ([TEST-RESULTS.md](TEST-RESULTS.md)).
