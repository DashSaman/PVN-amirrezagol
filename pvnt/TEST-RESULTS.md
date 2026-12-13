# Test results, RC.14 (`1.0.0-rc.14`) review cycle (2026-12-14)

All results below are bound to the `1.0.0-rc.14` candidate: development commit `5e62611305753414354244bb1394245e1e6d16c1`, integrated deterministic review revision `6810cdc21d86ac417a8a90ca547af7327f2be5ea`, source tree `e9c58722fb4e057ddceff9bd9e2bbfac173bd168` ("TREES MATCH"), review commit `86e2fbc696973fb16def22b29e8278a7d3fecf51`, GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505) (**29 of 29 jobs green**). They are lab and CI results — **not** real WAN measurements, **not** 168-hour soak results, and **not** commercial Stable approval.

## Build, reproducibility and static checks (RC.14)

| Check | Result | Evidence |
|---|---|---|
| `gofmt` + `go vet ./...` (`pvnt.local/core` & `quic/`) | 0 findings, exit 0 | CI `reviewed-build`, `quic` & local lab |
| `go test -race -count=1` (`pvnt.local/core`) | PASS, 0 races (`ok 78.4s` local; CI `reviewed-build` + native `native-arm64`) | [evidence/rc14-ci-evidence/race.txt](evidence/rc14-ci-evidence/race.txt) |
| `go test -race -count=1` (`pvnt.local/pvnt-quic`) | PASS, 0 races (`ok 27.9s` local; CI `quic`) | CI run `49170929505` (`pvnt-quic-evidence`) |
| `govulncheck` v1.11.0 (Go 1.27.5) | `pvnt.local/core`: **No vulnerabilities found.** `pvnt.local/pvnt-quic`: **0 vulnerabilities affecting code.** | [vulnerability-scan.txt](evidence/rc14-ci-evidence/vulnerability-scan.txt), [quic-govulncheck.txt](evidence/rc14-ci-evidence/quic-govulncheck.txt) |
| Reproducible Linux binaries (`amd64` + `arm64`, Go 1.27.5, `CGO_ENABLED=0`, `-trimpath`, `vcs.modified=false`) | **ALL 4 BYTE-IDENTICAL** between GitHub Actions `49170929505` and local Linux build: `pvnt-linux-amd64` `b99bab5c…`, `pvnt-linux-arm64` `756b4910…`, `pvnt-quic-linux-amd64` `c908a183…`, `pvnt-quic-linux-arm64` `45cf0145…` | [reconstruction-receipt.txt](evidence/rc14-ci-evidence/reconstruction-receipt.txt), [rc14-sbom.md](evidence/rc14-sbom.md) |
| Privileged namespace regressions (9 tests + cross-UID observer) | **9/9 PASS** in separate network namespaces (amd64 + native ARM64) | [privileged-summary.txt](evidence/rc14-ci-evidence/privileged-summary.txt) |
| Manager unit tests (`manager/tests`) | **922/922 PASS (0 skipped)** as non-root on Ubuntu 22.04 (Python 3.10), Ubuntu 24.04 amd64 (Python 3.12), Ubuntu 24.04 arm64 (Python 3.12); 922 PASS (1 root-only skip) as root | CI `installer-lifecycle` (3 legs) & `python-310` |
| Python script suites (`scripts/test-*.py`) | **49/49 PASS (0 failed, 0 skipped)** on Python 3.10 & 3.12 | CI `python` & `python-310` |
| Real systemd installer & bootstrap labs (`install_lab.py`, `test-installer.py`, `test-release.py`, `test-bootstrap.py`) | **PASS** on `ubuntu-22.04` amd64, `ubuntu-24.04` amd64, `ubuntu-24.04-arm` arm64 (0 skipped) | [rc14-install-lab-amd64-2204.json](evidence/rc14-install-lab-amd64-2204.json), [rc14-install-lab-amd64-2404.json](evidence/rc14-install-lab-amd64-2404.json), [rc14-install-lab-arm64-2404.json](evidence/rc14-install-lab-arm64-2404.json) |
| ShellCheck + generated bootstrap check | **0 findings** on all tree scripts + generated 367-line Easy Installer (`installer/generate.py --check` exit 0) | CI `shellcheck` & local lab |
| Live Browser UI (`browser` Playwright Chromium) | **PASS** (RBAC, audit, live `/api/traffic`, `/api/engines`, `/api/smartpath`) | CI `browser` job |
| §34 Final Commercial Lab Scenario (`scripts/final_scenario_lab.py`) | **VERDICT: PASS (15/15 checks)** on exact `6810cdc2` binary (`b99bab5c…`) | [rc14-final-scenario-lab.json](evidence/rc14-final-scenario-lab.json) |
| Unmodified 22-gate commercial audit (`scripts/release-gate.py`) | **7 of 22 evidence present, 15 blocked** (exit 1; no threshold changed) | [rc14-reviewed-gate.json](evidence/rc14-reviewed-gate.json), [rc14-reviewed-gate.md](evidence/rc14-reviewed-gate.md) |

## Performance & laboratory baselines (RC.14 — loopback / synthetic netns ONLY, never WAN)

| Test (scope: isolated loopback / netns) | Measured Result (`1.0.0-rc.14`, run `49170929505` or two-netns lab) |
|---|---|
| Paced loopback mTLS — 300 Mbps (4 flows, SHA-256 verified) | **298.90 Mbps**, edge peak RSS **13.5 MiB**, gateway peak RSS **13.3 MiB**, CPU 1.44s / 10s |
| Paced loopback mTLS — 600 Mbps (4 flows, SHA-256 verified) | **595.18 Mbps**, edge peak RSS **13.6 MiB**, gateway peak RSS **13.4 MiB**, CPU 1.26s / 10s |
| Paced loopback mTLS — 1000 Mbps (4 flows, SHA-256 verified) | **988.73 Mbps**, edge peak RSS **13.4 MiB**, gateway peak RSS **13.2 MiB**, CPU 1.89s / 10s |
| Native UDP batching (`recvmmsg`/`sendmmsg`, 1200 B loopback) | 1 in-flight: 17,430 → **18,320 dgram/s** (0 added latency); 64 in-flight: 28,172 → **42,880 dgram/s** (+52%), allocs 14 → 3, CPU 1.20 → 0.74s |
| Native QUIC (`pvnt-quic`, CI `quic` 14-experiment lab) | **14/14 PASS**; 1 stream **1728.6 Mbps** (206.1 MiB/s each way); loopback latency p50 **2.445 ms** / p95 **2.835 ms** / p99 **3.163 ms** ([rc14-quic-lab.json](evidence/rc14-quic-lab.json)) |
| Multipath lab (`scripts/multipath_lab.py`, CI amd64 & ARM64) | **52/52 PASS**; best-path 12.05 MiB/s vs active-active **24.18 MiB/s** (2.01× across 2×12 MiB/s links); failover 3–4 ms |
| SmartQueue synthetic HTB A/B (`scripts/queue-ab-lab.py`, 300/600/1000 Mbps) | `fq_codel` / `fq` pacing cut loaded p95 RTT **63–75%** vs `pfifo` (300M: 5.54→1.98 ms, 600M: 3.53→1.06 ms, 1000M: 2.89→0.72 ms), 0% loss; CI `queue-cake-comparison` PASS |
| Xray 26.11.9 + PVNT UDP (`xray-pvnt-udp`) & 3x-ui (`xui-integration`) | **PASS** (6 + 43 checks incl. VLESS/REALITY/Vision/UDP-443; real 3x-ui plan/apply/verify/traffic/rollback PASS) |
| External engines two-netns veth lab (`scripts/engine_lab.py --netns`, `ENGINES.md`) | Hysteria2 v2.14.0 (**185 Mbps**, 18.0/16.1 MiB), TUIC v2.2.0 (**167 Mbps**, 16.3/11.2 MiB), WaterWall v1.6.3 (**189 Mbps**, 22.1/22.0 MiB), PaQet v1.0.0-alpha.21 (**121 Mbps**, 27.8/19.8 MiB), AmneziaWG `amneziawg-go` v3.1.20261116 (**530 Mbps**, 6.6 MiB), strongSwan IPsec/IKEv2 5.9.5 (**370 Mbps**, ~10.4 MiB) |

---

# Test results, RC.13 review cycle (2026-12-11 — historical)

All results below were produced in the isolated laboratory: Ubuntu 22.04.5 in an isolated WSL distribution, Python 3.10.12, Go 1.27.5, root, tests under `umask 077` like the reviewed build. Individual runs name their own host where it differs. They are lab results. They are not CI results, not WAN results and not commercial acceptance. Every number comes from a command that was run; nothing is estimated.

Candidate: integrated source revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a`, source tree `2608b8888a02f1f93dcc73e3771263d5fa07ab58`, delivered as four overlays by area on the unchanged base bundle. The tree is proved equal to the development tree by a reconstruction in the laboratory ("TREES MATCH", 2026-12-11); the final source commit of the development repository is `6de1ad32e0f849f275c12faf00c4cd2785c08a78`. Baseline for comparison: the RC.12 integrated revision `69a0fd7e21b3de3395596f4aa6f866b4ba0b375b` (tree `1c39d1326bd71af663304a0ead089a1ad4777b07`), whose record is kept as labelled RC.12 history at the end of this file and in [VALIDATION.md](VALIDATION.md).

## Build and static checks

| Check | Result | Command |
|---|---|---|
| `gofmt` | nothing to format | `scripts/build-reviewed.sh` |
| `go vet ./...` | ok | same |
| `go test -race` | ok | same |
| `go test` | 200 pass, 0 fail, 9 skip | `go test ./...`; the nine need their own network namespace and run in CI (`test-privileged-regressions.sh`) |
| `govulncheck ./...` | "No vulnerabilities found." | `govulncheck` v1.11.0 on Go 1.27.5, integrated revision `e5d17a2a` |
| Linux AMD64 build | OK, SHA-256 `405bab1b2eeab946b907d2b4bac92674d9abdb83e61a07ecd6c0dc0d1af6e5cf` | laboratory reviewed build of the integrated revision, 2026-12-11; `CGO_ENABLED=0 -trimpath` |
| Linux ARM64 build | OK, SHA-256 `3f422acb1a7e9104774caf072825a86c84dd48b472599b4541d3c56e5d069490` | same, cross-compiled |
| Module version (`go version -m`) | `v1.0.0-rc.9-candidate.0.20261211000000-e5d17a2acc20` | Go derives it from the commit date and revision; the version label of the binary is `1.0.0-rc.13` |
| Python suites | 40 passed, 0 failed | every `scripts/test-*.py` except the opt-in `*-local.py`; on Python 3.10.12 (root) and on 3.12.3 (2026-12-09) |
| Manager unit tests | 132 passed | Python 3.10.12, root, `umask 077`, on the final commit; the same 132 without root, on a host with a root-only file in `/etc/ssh/sshd_config.d`; 127 passed on 3.12.3 on 2026-12-11, before the last five tests were added |
| Manager installer tests | 3 passed, 2 skipped | `manager/test-installer.py` on a host with real systemd: Ubuntu 24.04.5 on 2026-12-09, and Debian 12 on 2026-12-11 on the code of the final commit, including a rollback right after four restarts filled the start limit; the 2 privileged tests are skipped without real systemd |
| ShellCheck 0.11.0 (severity warning and above) | no finding | 15 scripts of `scripts/`, `deploy/`, `manager/`, `installer/` |
| Generated bootstrap scripts | equal to their core | `installer/generate.py --check` |

The compiler moved from Go 1.27.4 to 1.27.5 in this cycle: 1.27.4 carries four published standard-library vulnerabilities (GO-2026-7052, GO-2026-7051, GO-2026-7049, GO-2026-7038) that 1.27.5 fixes; found locally on 2026-12-11. CI takes `1.27.x` with `check-latest`, and the reviewed-build job installs `govulncheck` v1.11.0, the version the laboratory used.

## Privileged regressions

Nine tests were skipped in the plain run because each needs a network namespace of its own; CI runs them in `test-privileged-regressions.sh`. The list contains the two foreign route and rule cases added in this cycle. Their CI result for this revision: all nine passed in separate network namespaces, in the `reviewed-build` job of run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) ([evidence/rc13-ci-evidence/privileged-summary.txt](evidence/rc13-ci-evidence/privileged-summary.txt)).

## Real installation laboratory

`scripts/install_lab.py` runs 57 assertions from a signed release over the real bootstrap scripts to a clean host, plus a restart scenario with 4 + 19 assertions.

| Host | Python, systemd | Date | Result |
|---|---|---|---|
| Ubuntu 22.04.5 | 3.10.12, 249 | 2026-12-09 | all 57 assertions; restart scenario also passed |
| Ubuntu 24.04.5 | 3.12.3, 255 | 2026-12-09 | all 57 assertions; restart scenario also passed |
| Ubuntu 26.04.1 | 3.14.4, 259 | 2026-12-09 | all 57 assertions |
| Debian 13 | 3.13.5, 257 | 2026-12-09 | all 57 assertions; restart scenario passed 2026-12-11 on the tree of 2026-12-09 |
| Debian 12 "bookworm" | 3.11.2, 252 | 2026-12-11 | all 57 assertions on the code of the final commit, on a host built from the official archive with `Debootstrap`, where `/usr/local/bin` existed before the installation; the restart scenario (4 + 19 assertions) passed too |

- On Debian 12 on 2026-12-09 the directory `/usr/local/bin` had been missing, so the assertion "an uninstall keeps it" was vacuous in that run; the 2026-12-11 host was built so that the directory existed before the installation.
- The two runs of 2026-12-11 before the complete fix failed at the rollback (start-limit defect, see the defects below).
- The final source differs from the tree of 2026-12-09 in the manager's start-counter reset, four test files, the evidence text of the support table and documents.
- These runs are on loopback addresses in isolated distributions: evidence for the installer and the life cycle, never for a wide-area network.

The installation laboratory of the final source on Ubuntu 22.04 and 24.04 on amd64, and every Python suite on Python 3.10, come from CI (`installer-lifecycle`, `python-310`): run 48816286163: all 57 assertions on both amd64 runners (Ubuntu 22.04.5 with Python 3.10.12; Ubuntu 24.04.5 with Python 3.12.3), every Python suite on Python 3.10, and on both runners the manager suites (132 tests), the release and bootstrap suites (39 and 19 tests) and the real systemd installer tests (3). The restart scenario of the laboratory is run on the laboratory host only. ARM64: the binary was cross-compiled; the CI job `installer-lifecycle` runs the installation laboratory on GitHub's `ubuntu-24.04-arm` runner: all 57 assertions passed with the real arm64 binary in the runs [48809744125](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48809744125), [48815418055](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48815418055) and [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) (Ubuntu 24.04.5), while the manager still prints `untested (ubuntu 24.04 on arm64 has no real installer test yet; it is untested, not supported)` for that platform, because its support table has no arm64 row in RC.13 ([evidence/rc13-install-lab-arm64-2404.json](evidence/rc13-install-lab-arm64-2404.json)).

## X-UI integration

X-UI plan/apply/verify/rollback (`scripts/xui-plan.py`, `scripts/xui-apply.py`) was checked against a real 3x-ui panel v3.12.0 in CI (`xui-integration`): PASS in run 48816286163: plan, dry run, apply, verify, live traffic through PVNT, rollback and cleanup on the isolated GitHub runner. This is a panel integration result, not the `xray_udp` wide-area gate.

## CI build and run for this revision

- CI build of GitHub Actions for the same revision: byte-identical to the laboratory reviewed build: amd64 `405bab1b2eeab946b907d2b4bac92674d9abdb83e61a07ecd6c0dc0d1af6e5cf`, arm64 `3f422acb1a7e9104774caf072825a86c84dd48b472599b4541d3c56e5d069490`, the values of the run's `SHA256SUMS` and reconstruction receipt ([evidence/rc13-ci-evidence/reconstruction-receipt.txt](evidence/rc13-ci-evidence/reconstruction-receipt.txt))
- CI run for this revision: GitHub Actions run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) on review commit `acf0b67`, 27 of 27 jobs succeeded, for source revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a`
- Software bill of materials: two CycloneDX 1.6 documents from the `sbom` job of run 48816286163 (`cyclonedx-gomod` v1.12.0, Go 1.27.5); besides the application each lists only the Go standard library `go1.27.5`, no third-party module. The `version` field of the application is the pseudo-version of the nearest tag and does not name the candidate ([evidence/rc13-sbom.md](evidence/rc13-sbom.md))
- Gate result: the unmodified `scripts/release-gate.py`, run on the evidence of run 48816286163, returned exit 1 / blocked: 7 of 22 gates with evidence present (`unit_race`, `vet`, `amd64_build`, `arm64_build`, `local_integrity`, `local_chaos`, `supported_go_build`) and 15 missing (`signed_artifacts`, `security_review` and the thirteen real-staging gates) ([evidence/rc13-reviewed-gate.json](evidence/rc13-reviewed-gate.json); how it was run: [evidence/rc13-reviewed-gate.md](evidence/rc13-reviewed-gate.md)); the verified state is 7 of 22. A CI job count is not an acceptance gate.
- Three runs before it failed, each for a cause that was then found and fixed: [48805150443](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48805150443) (review commit `197c352`, 22 of 27 jobs), [48809744125](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48809744125) (`f0c87a3`, 24 of 27) and [48815418055](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48815418055) (`e0920e2`, 26 of 27). The first two ran on earlier snapshots of the RC.13 overlays, the third on the final overlays with an earlier workflow. The causes: one product defect (the manager stopped with `PermissionError` on an `sshd_config.d` file it may not read), two defects of the product's own tests (the bad-signature case of the bootstrap suite changed nothing once in sixteen runs; the X-UI laboratory required an unauthenticated GitHub API lookup, which was rate-limited) and three defects of the review repository (the lifecycle job wrote its evidence into a directory it never created; the signed-switch laboratory expected the version label `1.0.0-rc.10`; two steps ran amd64-only suites on the ARM64 runner). No test was removed: both steps run on the two amd64 runners. The details are in [evidence/rc13-reviewed-gate.md](evidence/rc13-reviewed-gate.md).

## Resource baseline: not re-measured for RC.13

The resource numbers of RC.12 (edge idle CPU 1.11 percent of one core, gateway 0.12–0.14 percent, edge RSS 18.8 MiB peak, gateway 15.1 MiB at most, 297.8/593.6/985.7 Mbps loopback, 3,004 short connections without an error) were NOT re-measured for RC.13 on the laboratory host: on 2026-12-11 that host's kernel logged a fault of an unrelated process thousands of times per second, and timing measurements would not have been valid. They stay what they are: loopback evidence for RC.12 (RC.12 history below; [evidence/rc12-resource-baseline.json](evidence/rc12-resource-baseline.json) and [evidence/rc12-idle-observation.json](evidence/rc12-idle-observation.json)).

## Defects found and fixed in this cycle

Found by the real installation laboratory, the reviewed build and CI, each with a regression test:

1. `pvnt rollback` went to the release whose update had just failed its health check (a failed release is marked and never offered again).
2. A restrictive umask made the configuration directory unreadable for the service.
3. The staged releases and the binary were owned by the service user (root-owned now, in a store outside the service state: `/var/lib/pvnt-manager`).
4. A full purge left Python bytecode caches, and after "keep configuration, reinstall, purge" it left the service user.
5. An uninstall removed `/usr/local/bin`, a directory that existed before PVNT.
6. `pvnt uninstall` and `pvnt restart` did not reach the manager.
7. The pairing items of the menu passed `--root` where the command line rejects it.
8. (2026-12-11, found by running every suite on Python 3.10 as root) the wrapper test of the manager ran its commands against the real layout of the host and compared two random backup names.
9. (2026-12-11, found by the reviewed build before the push) a test of the policy audit depended on the umask; under the reviewed build's `umask 077` it failed — CI would have been red.
10. (2026-12-11, found by the laboratory on Debian 12) a rollback right after a failed update was refused by systemd's start limit ("start of the service was attempted too often"). The first fix reset the start counter on one path only and the laboratory refused the rollback again; the complete fix is one helper (`util.restart_unit`) for every start and restart of the unit — update, automatic switch-back, rollback, `pvnt restart`, configuration edits, dashboard token rotation — and a test that refuses a direct restart anywhere else. The real systemd life cycle test fills the start limit with four restarts after an update and rolls back.
11. (2026-12-11, found by the `python-310` job of CI on the first push of the candidate) the network snapshot of an uninstall read every file of `/etc/ssh/sshd_config.d` without a guard; without root, on a host with a root-only file there (cloud images ship one), `pvnt-manager uninstall` ended in a traceback. The includes are read like the main configuration file now, and their ports stay unknown for that user. The manager suites then ran without root on a host with such a file: 132 passed.

12. (2026-12-11, found by the `python-310` job of CI on the second run) the bad-signature case of the bootstrap suite changed one character of the fixture revision to a fixed value; when the fixture commit's hash began with that value (once in sixteen runs) nothing changed and the script rightly succeeded. The replacement differs from the original now and the test asserts that the manifest changed (1 failure in 25 runs before, 0 in 25 after).
13. (2026-12-11, found by the `xui-integration` job of CI on the second run) the X-UI laboratory required the panel's own Xray version lookup, which asks the GitHub API without a token and was rate-limited on the runner. The core version is read from the Xray binary the panel runs; the panel's lookup is recorded, not required. The real 3x-ui v3.12.0 laboratory passed with the change on the laboratory host.

Three defects of the CI runs were in the review repository, not in the product, and are recorded with the run: the `installer-lifecycle` job wrote its evidence into a directory it never created (the laboratory itself had passed on all three runners), the signed-switch laboratory expected the version label `1.0.0-rc.10`, and the manager suites step ran on the ARM64 runner, where those suites were never established (it runs on the amd64 runners now; the ARM64 runner keeps the installation laboratory and the real systemd life cycle).

## RC.12 history (2026-12-08/09)

The RC.12 review cycle was measured on a different lab host (WSL2 Ubuntu 24.04.5): race suite 127 top-level PASS with 0 FAIL and 0 data race, seven privileged regressions in fresh network namespaces, vet without output, `govulncheck` without findings, 32 Python suites, three fuzz targets 30 s each under the race detector without a crasher, the loopback mTLS integration and the other loopback labs, the real systemd fixture, and the resource baseline quoted above. Its CI run bound 7 of 22 gates to the RC.12 artifacts. The full numbers are in [evidence/rc12-reviewed-gate.json](evidence/rc12-reviewed-gate.json), [evidence/rc12-local-gate.json](evidence/rc12-local-gate.json), [evidence/rc12-resource-baseline.json](evidence/rc12-resource-baseline.json), [evidence/rc12-idle-observation.json](evidence/rc12-idle-observation.json), the RC.12 section of [VALIDATION.md](VALIDATION.md) and the git history of this file. Those numbers describe the RC.12 binary; they are not RC.13 results.
