# Commercial acceptance matrix

The source of truth is `scripts/release-gate.py` of the reconstructed source. Its thresholds were not changed in this cycle; the gate list has 22 entries and was not changed. Recorded 2026-12-14 for the **RC.14 (`1.0.0-rc.14`)** candidate. The CI lines below are bound to the green run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505) of 2026-12-14 (29 of 29 jobs); the files named `rc14-*` under `evidence/` hold its gate result, job list, evidence files, reconstruction receipt, software bill of materials, QUIC lab result, §34 final commercial lab result, and installation laboratory results. Historical RC.13 and RC.12 records remain preserved under `evidence/rc13-*` and `evidence/rc12-*`.

## Candidate identity

| Field | Value |
|---|---|
| Version label of the binary & manager | `1.0.0-rc.14` (controller `pvnt`, manager `pvnt-manager`, optional module `pvnt-quic`; pre-release RC label; a stable version is published only after 22 of 22 gates and the owner's approval) |
| Delivery | four RC.14 overlays by area (`rc14-a-controller`, `rc14-b-manager-installer`, `rc14-c-tools-labs`, `rc14-d-documents`) applied after the RC.13 overlays on the unchanged base bundle (`ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`) by `ci/reconstruct-reviewed-source.sh`, each checked by the SHA-256 of its uncompressed content; deterministic review commit "Verified RC.10 to RC.14 review overlays", dated 2026-12-12, author "PVNT isolated CI" |
| Development source commit | `5e62611305753414354244bb1394245e1e6d16c1` (branch `rc14`) |
| Integrated source revision | `6810cdc21d86ac417a8a90ca547af7327f2be5ea` |
| Source tree | `e9c58722fb4e057ddceff9bd9e2bbfac173bd168` (proved equal to the development tree by reconstruction: "TREES MATCH", 2026-12-14) |
| Linux AMD64 `pvnt` SHA-256 | `b99bab5cf85068c7980bed1640c9b3010e1e82a64f23b19526255b292e8233c9` (verified byte-identical between GitHub Actions run `49170929505` and local clean Linux build) |
| Linux ARM64 `pvnt` SHA-256 | `756b4910bde9286870eb3f1721428ae05ae38ce1821477fb2f55905a927daa73` (verified byte-identical between GitHub Actions run `49170929505` and local clean Linux build) |
| Linux AMD64 `pvnt-quic` SHA-256 (optional module) | `c908a183b3e49e11831b8281fc6972c7f3bfc8a8ad52b0683f0eb6ac0c70275b` (verified byte-identical between GitHub Actions `quic` job and local clean Linux build) |
| Linux ARM64 `pvnt-quic` SHA-256 (optional module) | `45cf0145ca5050549f04e6a82170a1b8bfaa5b3c643f47bda136bbad91ec6366` (verified byte-identical between GitHub Actions `quic` job and local clean Linux build) |
| Source archive `pvnt-reviewed-source.tar.gz` SHA-256 | `954598798c3db0ca44b3fc0fe0bfa56850151d9a846abacc344c0e0d2432e625` |
| Compiler | Go 1.27.5, `CGO_ENABLED=0`, `-trimpath`, `vcs=git`, `vcs.modified=false`; `govulncheck` v1.11.0 reports 0 vulnerabilities in `pvnt.local/core` and 0 vulnerabilities in `pvnt.local/pvnt-quic` |
| Software bill of materials | CycloneDX 1.6 documents from run `49170929505`: core controller ([rc14-sbom-amd64.cdx.json](evidence/rc14-sbom-amd64.cdx.json), [rc14-sbom-arm64.cdx.json](evidence/rc14-sbom-arm64.cdx.json) — zero third-party Go modules) and combined `pvnt` + `pvnt-quic` ([rc14-sbom-quic-amd64.cdx.json](evidence/rc14-sbom-quic-amd64.cdx.json), [rc14-sbom-quic-arm64.cdx.json](evidence/rc14-sbom-quic-arm64.cdx.json)); details in [evidence/rc14-sbom.md](evidence/rc14-sbom.md) |
| CI run for this revision | GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505) on review commit `86e2fbc696973fb16def22b29e8278a7d3fecf51`, **29 of 29 jobs succeeded**, for integrated revision `6810cdc21d86ac417a8a90ca547af7327f2be5ea` ([evidence/rc14-ci-run.json](evidence/rc14-ci-run.json)) |
| Gate result | the unmodified `scripts/release-gate.py`, run on the evidence of run `49170929505`, returned exit 1 / blocked: **7 of 22** gates with evidence present (`unit_race`, `vet`, `amd64_build`, `arm64_build`, `local_integrity`, `local_chaos`, `supported_go_build`) and **15 missing** (`signed_artifacts`, `security_review`, and the thirteen `real_staging` gates) ([evidence/rc14-reviewed-gate.json](evidence/rc14-reviewed-gate.json); how it was run: [evidence/rc14-reviewed-gate.md](evidence/rc14-reviewed-gate.md)) |

The verified state is **7 of 22**, freshly bound to the exact `1.0.0-rc.14` (`6810cdc2`) artifacts (superseding RC.13's [rc13-reviewed-gate.json](evidence/rc13-reviewed-gate.json); evidence never transfers across binaries). Production ready: **NO**. No official signed release is published yet (an unsigned staged RC.14 bundle is prepared for the owner's offline Ed25519 signing machine).

## Status by gate

Scope is what the gate requires: `local`, `independent_review` or `real_staging`.

| # | Gate | Required scope | Status | Implementation | Missing evidence | Remaining blocker |
|---|---|---|---|---|---|---|
| 1 | `unit_race` | local | **Present** for RC.14 (CI) | `scripts/build-reviewed.sh` + `quic/` `-race` | none | none |
| 2 | `vet` | local | **Present** for RC.14 (CI) | `scripts/build-reviewed.sh` + `quic/` `go vet` | none | none |
| 3 | `amd64_build` | local | **Present** for RC.14 (CI) | `scripts/build-reviewed.sh` | none | none |
| 4 | `arm64_build` | local | **Present** for RC.14 (CI) | `scripts/build-reviewed.sh`; native execution on `ubuntu-24.04-arm` (`native-arm64` + `installer-lifecycle`: install lab, 922 manager tests, release/bootstrap suites, real systemd installer tests all green with 0 skips; Ubuntu 24.04 ARM64 declared in `detect.SUPPORT_TABLE`) | none | none for build/CI lab; real-host reboot on ARM64 not exercised |
| 5 | `local_integrity` | local | **Present** for RC.14 (CI) | `scripts/integration.py` + `scripts/multipath_lab.py` | none | none |
| 6 | `local_chaos` | local | **Present** for RC.14 (CI) | `scripts/integration.py` + `scripts/final_scenario_lab.py` | none | none |
| 7 | `supported_go_build` | independent review | **Present** for RC.14 (independent CI build) | gate inspects the hashed bytes of both artifacts (`Go 1.27.5`, `CGO_ENABLED=0`, `vcs=git`, `vcs.modified=false`) | none | compiler evidence only; not gate 17 human security review |
| 8 | `signed_artifacts` | independent review | Missing (OPEN) | `scripts/release-sign.py` + `scripts/release-build.py` (supports `pvnt` + `pvnt-quic` `module_sha256` + Easy Installer `pvnt-install.sh`) | detached Ed25519 signature made with the owner's offline key | owner offline signing key; a lab or CI key authorizes nothing |
| 9 | `browser_live` | real staging | Missing (OPEN) | `scripts/browser-test.py` + `scripts/browser-fixture-test.py`; CI `browser` job (Playwright Chromium, RBAC/traffic/engines/smartpath) passed in run `49170929505` | run against a real staging node | dedicated staging host |
| 10 | `wireguard_tcp_udp` | real staging | Missing (OPEN) | `scripts/native-mark-lab.py --wireguard`; CI `native-udp-burst (wireguard)` passed in run `49170929505` | run on real WireGuard paths between real peers | dedicated staging hosts |
| 11 | `xray_udp` | real staging | Missing (OPEN) | native UDP relay + UDP batching (`recvmmsg`/`sendmmsg`) + CI `xray-pvnt-udp` (43 checks with pinned Xray 26.11.9, VLESS/REALITY/Vision/UDP-443) & `xui-integration` (real 3x-ui) passed in run `49170929505` | run on real Iran-to-foreign WAN path | dedicated staging hosts |
| 12 | `wan_failover` | real staging | Missing (OPEN) | multipath (`best-path`, `active-standby`, `active-active`), SmartPath (9 modes), `scripts/multipath_lab.py` & `scripts/final_scenario_lab.py` passed | recorded failover and failback on real WAN topology with timings | dedicated staging hosts |
| 13 | `session_continuity` | real staging | Missing (OPEN) | evaluated in `MULTIPATH.md` (with CI MPTCP jobs `mptcp-two-link`, `pvnt-mptcp-mtls`, `mptcp-negotiation` green in run `49170929505`); no mid-stream migration promised across gateway failure | recorded full gateway failure on real links and resulting session state | dedicated staging hosts; architectural limitation documented honestly |
| 14 | `mtu_mss_pair` | real staging | Missing (OPEN) | `scripts/paired-mtu.py` + `scripts/paired-mtu-apply.py` (bilateral 2-phase apply + automatic side-A rollback verified in two-netns lab and CI `paired-mtu-mss`) | coordinated bilateral change with rollback on real WAN peers | dedicated staging hosts |
| 15 | `queue_ab` | real staging | Missing (OPEN) | `scripts/queue-ab-lab.py` (300/600/1000 Mbps synthetic HTB A/B `pfifo` vs `fq`/`fq_codel`/`cake` + CI `queue-cake-comparison` passed in run `49170929505`) | A/B at 300, 600 and 1000 Mbps on real uplink hardware | dedicated staging hosts |
| 16 | `engine_lifecycle` | real staging | Missing (OPEN) | `manager/pvntmgr/engines/` (WireGuard, AmneziaWG, Xray, Hysteria2, TUIC, WaterWall, PaQet, strongSwan IPsec/IKEv2; two-netns verified; T6/PXCloud-Tunnel/XVAI honestly Blocked) + CI `systemd-lifecycle-fixture` & real systemd installer tests passed | start, stop, restart, reload, health, upgrade, rollback of actual engines on real staging | dedicated staging hosts with engines installed |
| 17 | `security_review` | independent review | Missing (OPEN) | all 12 findings of RC.13 automated review fixed and tested in RC.14 + static/race/govulncheck clean on `6810cdc2`; cannot be self-signed by author | independent human security review of final source `6810cdc2` and binaries | independent human reviewer appointed by owner |
| 18 | `upgrade_rollback` | real staging | Missing (OPEN) | `pvnt update` / `rollback` / automatic switch-back (atomic `pvnt` + `pvnt-quic` + `/usr/local/lib/pvnt`) verified across all 3 `installer-lifecycle` CI runners and `signed-switch-lab` | operational upgrade and rollback on a real staging node | dedicated staging host |
| 19 | `wan_300` | real staging | Missing (OPEN) | `scripts/acceptance-long.py`, `staging-payload.py`; CI paced loopback `298.90 Mbps` (RSS 13.5/13.3 MiB) passed | ≥ 3600 s at ≥ 285 Mbps with verified integrity on real WAN | dedicated staging hosts & traffic budget |
| 20 | `wan_600` | real staging | Missing (OPEN) | same; CI paced loopback `595.18 Mbps` (RSS 13.6/13.4 MiB) passed | ≥ 7200 s at ≥ 570 Mbps with verified integrity on real WAN | dedicated staging hosts & traffic budget |
| 21 | `wan_1000` | real staging | Missing (OPEN) | same; CI paced loopback `988.73 Mbps` (RSS 13.4/13.2 MiB) passed | ≥ 86400 s at ≥ 950 Mbps with verified integrity (~10.8 TB) on real WAN | dedicated staging hosts, traffic budget & owner cost approval |
| 22 | `soak_168h` | real staging | Missing (OPEN) | `scripts/soak-record.py`, `soak-sample.sh` | 604800 s (168 h) with ≥ 0.99 coverage, 0 unplanned restarts, verified integrity | 168 hours on dedicated staging; no shorter run counts |

## What every real-staging gate needs

One Iranian gateway and foreign exit servers in the target countries, dedicated to testing and carrying no customer traffic, installed with the owner-signed `1.0.0-rc.14` candidate, plus owner authorization. A gate may only be declared with scope `real_staging` after the run; loopback and namespace results never count. A run on a customer production server is strictly forbidden.
