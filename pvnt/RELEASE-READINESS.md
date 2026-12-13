# Release readiness

Recorded 2026-12-14 for **`1.0.0-rc.14`**. All CI, SBOM, QUIC lab, installation lab, §34 final lab, and 22-gate outputs are bound under `evidence/rc14-*` to GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505) on review commit `86e2fbc696973fb16def22b29e8278a7d3fecf51` (**29 of 29 jobs green**), for integrated source revision `6810cdc21d86ac417a8a90ca547af7327f2be5ea` (development commit `5e62611305753414354244bb1394245e1e6d16c1`, tree `e9c58722fb4e057ddceff9bd9e2bbfac173bd168`).

## Verdict

**Software RC.14 complete & CI 29/29 green — NOT production ready for Stable. Do not merge to `main`, do not publish Stable, do not deploy on customer servers.**

| Question | Answer |
|---|---|
| Commercial acceptance of `1.0.0-rc.14` (`6810cdc2`) | **7 of 22 (blocked)** via unmodified `scripts/release-gate.py` ([evidence/rc14-reviewed-gate.json](evidence/rc14-reviewed-gate.json)) |
| CI verification | GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505): **29 of 29 jobs green** (`conclusion: success`) |
| Reproducible binaries | All 4 binaries (`pvnt` amd64/arm64, `pvnt-quic` amd64/arm64) byte-identical between CI and clean local Linux build (Go 1.27.5) |
| Vulnerability scans (`govulncheck` v1.11.0) | 0 vulnerabilities in `pvnt.local/core`; 0 vulnerabilities affecting `pvnt.local/pvnt-quic` |
| Known critical/high software defects | None known; all 12 findings of the RC.13 automated security review are fixed and regression-tested in RC.14 |
| Independent human security review (Gate 17) | **Not done** — must be performed by an independent human reviewer appointed by the owner |
| Official Ed25519 release signature (Gate 8) | **Not done** — unsigned staged bundle prepared in `rc14-staged/` with exact owner offline signing commands ([PUBLISH.md](PUBLISH.md)) |
| Real staging evidence (13 WAN / soak gates) | **Not done** — requires dedicated non-customer staging hosts, traffic budget, and 168-hour soak |

## What is ready in `1.0.0-rc.14`

- Reconstructible deterministic source (`6810cdc21d86ac417a8a90ca547af7327f2be5ea`, "TREES MATCH") and byte-identical unsigned binaries for Linux `amd64` and `arm64` (`pvnt` + optional `pvnt-quic`), plus CycloneDX 1.6 SBOMs ([evidence/rc14-sbom.md](evidence/rc14-sbom.md)).
- All 29 CI jobs green on GitHub-hosted `ubuntu-22.04`, `ubuntu-24.04`, and `ubuntu-24.04-arm`: `reviewed-build` (race + vet + govulncheck + 9 privileged namespace regressions), `native-arm64`, `installer-lifecycle` (all 3 platforms, 922 manager tests with 0 skips, 49 release tests, 42 bootstrap tests, real systemd installer tests), `python` & `python-310` (49/49 script suites, 0 skips), `browser` (Playwright Chromium), `quic` (41 race tests + 14-experiment lab), `xray-pvnt-udp` (6 + 43 checks with pinned Xray 26.11.9), `xui-integration` (real 3x-ui), `mptcp-*` (3 jobs), `paced-load` (300/600/1000 Mbps loopback mTLS), `queue-cake-comparison`, `buffer-ab`, `paired-mtu-mss`, `signed-switch-lab`, `systemd-lifecycle-fixture`, `native-udp-burst` (wireguard + veth), `shellcheck` (0 findings), `sbom`.
- §34 Final Commercial Lab Scenario (`scripts/final_scenario_lab.py`): **15/15 PASS** against exact `6810cdc2` `pvnt-linux-amd64` ([evidence/rc14-final-scenario-lab.json](evidence/rc14-final-scenario-lab.json)).
- Complete documentation in source and review repo (`README.md`, `CHANGELOG.md`, `RC14-READINESS.md`, `NATIVE-UDP.md`, `QUIC.md`, `MULTIPATH.md`, `SMARTPATH.md`, `SMARTBUFFER-SMARTQUEUE.md`, `ENGINES.md`, `PANEL.md`, `ALERTS.md`, `XUI-INTEGRATION.md`, `RELEASE-PROCEDURE.md`, `ACCEPTANCE-MATRIX.md`, `TEST-RESULTS.md`).

## Required sequence before Stable (`1.0.0`)

1. **Owner offline signing & Pre-release publication**: run the 5 commands in `rc14-staged/OWNER-SIGNING-INSTRUCTIONS.txt` on the offline signing host to sign `v1.0.0-rc.14` (Gate 8).
2. **Independent human security review** of integrated source `6810cdc21d86ac417a8a90ca547af7327f2be5ea` and binaries (Gate 17).
3. **Dedicated real-staging validation** on non-customer Iran + foreign hosts for all 13 `real_staging` gates (browser live, WireGuard TCP/UDP, Xray UDP, WAN failover, session continuity, bilateral MTU/MSS, queue A/B, engine lifecycle, upgrade/rollback, WAN 300/600/1000 Mbps, 168-hour soak).
4. **Re-run unmodified `scripts/release-gate.py`** until 22/22 gates pass (`ready_for_independent_signoff`), then obtain explicit owner approval to publish Stable.
