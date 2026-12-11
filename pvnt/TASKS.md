# Task backlog

Updated 2026-12-11. Status values: Pending, In Progress, Implemented, Tested, Verified, Failed, Blocked, Completed. A task is **Implemented** when the code exists, **Tested** when its own regression test and the surrounding suites pass on the working host, and **Verified** only when the CI workflow of the pushed revision is green. The twelve rows of the RC.12 cycle are Verified: revision `e16ea4c` was pushed on 2026-12-09 and its workflow run [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) is green, 19 of 19 jobs. The RC.13 work (rows T-13 to T-23 and the completed P rows) is **Verified** by the same rule: review commit `acf0b67` was pushed on 2026-12-11 and its workflow run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) is green, 27 of 27 jobs, for source revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a`; the evidence is bound under `evidence/rc13-*` ([TEST-RESULTS.md](TEST-RESULTS.md)). Where a row names a laboratory that CI does not repeat (the restart scenario of the installation laboratory, the laboratory hosts beyond the CI runners), that laboratory stays the evidence of the row.

## Completed work of the RC.13 cycle (2026-12-11)

| ID | Task | Status | Regression evidence | Overlay |
|---|---|---|---|---|
| T-13 | First-time installer and uninstaller, update with automatic switch-back, rollback, backup and restore as `pvnt-manager`, with bootstrap scripts that verify the manifest, the signature and the payload before anything runs | Tested | 132 manager unit tests (Python 3.10.12, root, `umask 077`; the same without root on a host with a root-only `sshd_config.d` file); `manager/test-installer.py` 3 passed on real systemd, including a rollback right after four restarts filled the start limit; `scripts/test-bootstrap.py` (19 tests); all 57 installation-laboratory assertions on five systems | rc13-b-manager-installer |
| T-14 | Release pipeline: `release-build.py` and `release-sign.py`; a release is a directory of signed files with manifest and detached Ed25519 signature | Tested | `scripts/test-release.py` (39 tests), `scripts/test-bootstrap.py` (19 tests) | rc13-c-tools-labs |
| T-15 | Manager commands: doctor, repair, status, logs, restart, configuration sections, dashboard token, resources, a 20-item bilingual menu; the controller hands its management verbs to the manager | Tested | manager unit tests; `installer/generate.py --check` | rc13-a-controller, rc13-b-manager-installer |
| T-16 | Gateway pairing with one-time, expiring, revocable tokens | Tested | 22 pairing tests | rc13-a-controller |
| T-17 | Built-in SOCKS5 egress on the gateway, off by default, private addresses only | Tested | 11 egress tests | rc13-a-controller |
| T-18 | Durable policy audit: written before the change is applied, fail-closed option | Tested | 6 policy audit tests | rc13-a-controller |
| T-19 | Route failure categories in `/status`, `pvnt probe` and `pvnt check`; accept failures counted per listener; the teardown echo stops before the route guards are removed | Tested | two foreign route and rule cases (privileged, in CI); `TestKernelTeardownStopsEchoBeforeGuards` | rc13-a-controller |
| T-20 | Real installation laboratory (`scripts/install_lab.py`): 57 assertions plus a restart scenario with 4 + 19 assertions | Tested | all 57 assertions on Ubuntu 22.04.5, 24.04.5, 26.04.1, Debian 13 and Debian 12; restart scenario on Ubuntu 22.04, 24.04, Debian 12 and Debian 13 | rc13-c-tools-labs |
| T-21 | X-UI plan/apply/verify/rollback tools and a real 3x-ui panel laboratory | Tested | `scripts/xui-*.py`; real 3x-ui panel v3.12.0 in CI (`xui-integration`): PASS in run 48816286163: plan, dry run, apply, verify, live traffic through PVNT, rollback and cleanup on the isolated GitHub runner | rc13-c-tools-labs |
| T-22 | Hardened evidence readers (`scripts/inputguard.py`); benchmark process CPU from the per-process CPU clock with a tick-counter cross-check; `make-pki.sh` backdating and verification; `clockstep.py` | Tested | 40 Python suites passed on 3.10.12 (root) and on 3.12.3 | rc13-c-tools-labs |
| T-23 | Toolchain moved to Go 1.27.5 (1.27.4 carries four published standard-library vulnerabilities that 1.27.5 fixes) | Tested | `govulncheck` v1.11.0 on the integrated revision: "No vulnerabilities found." | none (toolchain) |

## Completed work of the RC.12 cycle (history, Verified by run 48307954428)

| ID | Task | Status | Regression evidence | Overlay |
|---|---|---|---|---|
| T-01 | systemd fixture waits (bounded) for the runner to finish booting and prints diagnostics on failure | Verified | `pvnt/tests/test-systemd-lifecycle-fixture.py` (7 tests); full lifecycle passed on three fresh boots of a real systemd | CI files |
| T-02 | Engine lifecycle guard accepts the idle `Job` representation of real systemd | Verified | `scripts/test-engine-control.py` (10 tests, captured systemctl output); lifecycle passed on systemd 255 | rc12-engine-lifecycle |
| T-03 | A failed accept no longer terminates the data plane | Verified | `TestServeSurvivesAcceptFailure` | rc12-data-plane-resilience |
| T-04 | Gateway relay aborts both directions on a failed half-close | Verified | gateway case of `TestRelayHalfCloseFailureUnblocksOtherDirection` | rc12-data-plane-resilience |
| T-05 | Audit rate-cap test no longer depends on durable-write latency | Verified | 30 repeated runs of `TestAuditRotationRestartAndFailClosed` | rc12-data-plane-resilience |
| T-06 | Persisted policy state is read only as a private regular file | Verified | `TestPolicyStateRejectsWidePermsAndSymlink`, `TestPolicyStateSymlinkRepairedFromPrevious` | rc12-policy-state-hardening |
| T-07 | A TLS key accessible by other users is reported at startup | Verified | `TestPrivateKeyPermissionWarning` | rc12-policy-state-hardening |
| T-08 | Release gate build inspection is bound to the hashed artifact bytes | Verified | `scripts/test-release-gate.py` (20 tests) and a run against the real artifacts | rc12-gate-tooling |
| T-09 | An integer too large for a float is invalid evidence, not a crash | Verified | tests in `test-release-gate.py`, `test-canary-gate.py`, `test-performance-gate.py` | rc12-gate-tooling |
| T-10 | `paired-mtu.py` exit status follows its decision | Verified | `test_exit_code_follows_decision` | rc12-gate-tooling |
| T-11 | Integration harness bounds its waits on the candidate | Verified | harness run on the candidate (12 PASS lines) | rc12-gate-tooling |
| T-12 | Resource baseline of the official binary in the lab: ten minutes idle, paced loopback at 300, 600 and 1000 Mbps | Verified | [evidence/rc12-resource-baseline.json](evidence/rc12-resource-baseline.json); loopback only, not WAN evidence | none (measurement) |

## Resolved blocker

- **B-01 Push and CI: resolved on 2026-12-09.** The machine does have a credential: Git Credential Manager holds the owner's GitHub credential, set in the system git configuration, which the earlier report had missed. The six commits were pushed to the development branch over HTTPS straight to github.com, never through the third-party mirror that `origin` points to. The run is green and the gate on its evidence returns 7 of 22. Nothing was force pushed and `main` was not touched.

## Pending software work

| ID | Team | Task | Status | Note |
|---|---|---|---|---|
| P-01 | 01 | Bind the RC.12 evidence to the CI artifacts after the push; update `ACCEPTANCE-MATRIX.md` | Completed | [evidence/rc12-reviewed-gate.json](evidence/rc12-reviewed-gate.json): 7 of 22 on CI evidence |
| P-02 | 09 | Durable audit record for panel policy changes, with actor and replaced value | Completed | fixed in RC.13: durable audit, 6 tests; T-18 |
| P-03 | 02 | Expose a per-route accept-failure counter in `/status` | Completed | fixed in RC.13: counted per listener; T-19 |
| P-04 | 03 | Alert when `route_error` reports foreign content in a reserved range | Completed | fixed by design in RC.13: reported in `/status`, the doctor and an alert, never removed (2 tests) |
| P-05 | 10 | Structured error instead of a traceback in the three recorder tools | Completed | fixed in RC.13: `scripts/inputguard.py`, every reader fails closed; T-22 |
| P-06 | 02 | Close health echo before route guards are removed in kernel-run teardown, or document the window | Completed | fixed in RC.13: `TestKernelTeardownStopsEchoBeforeGuards`; T-19 |
| P-07 | 01 | First-time installer and uninstaller | Completed | delivered in RC.13 as `pvnt-manager` with install, uninstall, update with automatic switch-back and rollback; T-13 |
| P-08 | 10 | Software bill of materials for each candidate | Implemented | two CycloneDX 1.6 documents from the `sbom` job of run 48816286163 (`cyclonedx-gomod` v1.12.0, Go 1.27.5); besides the application each lists only the Go standard library `go1.27.5`, no third-party module. The `version` field of the application is the pseudo-version of the nearest tag and does not name the candidate ([evidence/rc13-sbom.md](evidence/rc13-sbom.md)) |
| P-09 | 09 | Review the alert catalogue against the required list (server down, tunnel down, recovery, CPU, RAM, latency, loss, capacity, upgrade failure, rollback result) | Pending | |
| P-10 | 07 | Engine matrix: license, maintenance, resource use and lifecycle coverage per external engine | Pending | |
| P-11 | 07 | Real X-UI and Xray UDP tests; XVAI outbound and routing-group integration | In Progress | real X-UI/Xray UDP tests are in progress for the next candidate, not part of RC.13, not verified; "XVAI" and T6 are not identified (KNOWN-ISSUES item 20) |
| P-12 | 08 | Coordinated bilateral MTU and MSS change with rollback of the first side when the second fails | Pending | current utility recommends only |
| P-13 | 10 | Read process CPU in `benchmark.py` from the per-process CPU clock, or keep both sources and fail the receipt when they disagree | Completed | delivered in RC.13: the per-process CPU clock with the tick counters as a cross-check, which invalidates the run on disagreement; T-22 |
| P-14 | 10 | Explain the single missed readiness window of the paced loopback benchmark | Completed | test certificate dated into the future by a wall clock step; shown by a controlled experiment on the lab host, KNOWN-ISSUES item 12; the RC.13 `make-pki.sh` backdates and verifies |
| P-15 | 02 | Expose the last probe failure category per path in `/status` | Completed | delivered in RC.13: failure categories in `/status`, `pvnt probe` and `pvnt check`; T-19 |
| P-16 | 01 | Bind the RC.13 evidence to its CI run; fill the CI, SBOM, gate, ARM64, X-UI and laboratory lines in the status documents | Completed | run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) green, 27 of 27 jobs, on review commit `acf0b67`; [evidence/rc13-reviewed-gate.json](evidence/rc13-reviewed-gate.json): 7 of 22 on CI evidence |
| P-17 | 06 | Native UDP relay so that UDP passes through the userspace tunnel | In Progress | in progress for the next candidate, not part of RC.13, not verified; UDP does not pass through the userspace tunnel in RC.13 |
| P-18 | 07 | Engine provider framework | In Progress | in progress for the next candidate, not part of RC.13, not verified |
| P-19 | 09 | Security fixes of the automated review (twelve findings, KNOWN-ISSUES item 17) | In Progress | fixes in preparation on the RC.14 branch; not part of RC.13 |
| P-20 | 03 | Panel roles and traffic statistics for the dashboard | In Progress | in progress for the next candidate, not part of RC.13, not verified; the dashboard has one shared token, no roles and no traffic statistics |
| P-21 | 06 | QUIC data plane | In Progress | in progress for the next candidate, not part of RC.13, not verified |
| P-22 | 06 | Multipath (MPTCP) | In Progress | in progress for the next candidate, not part of RC.13, not verified |
| P-23 | 06 | SmartPath | In Progress | in progress for the next candidate, not part of RC.13, not verified |

## Evaluation items that may not be enabled without a benchmark

| ID | Team | Item | Required evidence | Status |
|---|---|---|---|---|
| E-01 | 04 | Adaptive TCP buffers versus kernel default | A/B at 300, 600 and 1000 Mbps on real hardware with throughput, P50/P95/P99, CPU, RSS and socket memory | Blocked on real staging |
| E-02 | 05 | FQ-CoDel or CAKE versus the default queue | same A/B under load; the 20 Mbps namespace result is not transferable | Blocked on real staging |
| E-03 | 06 | Userspace UDP batching (`sendmmsg`/`recvmmsg`) | proof that the kernel path is the bottleneck first, then a latency and CPU benchmark | Pending; UDP does not pass through the userspace tunnel in RC.13 (P-17) |
| E-04 | 06 | QUIC data plane | isolated proof of concept with license, CPU and RAM review; never a mandatory dependency | In Progress for the next candidate; not part of RC.13, not verified |
| E-05 | 06 | MPTCP aggregate capacity and subflow count | two real links on MPTCP-capable hosts; TCP fallback detection | In Progress for the next candidate; not part of RC.13, not verified |
| E-06 | 06 | Session continuity across a full gateway failure | not promised; the limitation is recorded in the README of the source | Documented limitation |

## Blocked on real staging, the owner or an independent reviewer

See [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md) for the per-gate status and the exact blocker of each of the thirteen real-staging gates, the independent security review and the release signature. The verified state of RC.13 is 7 of 22.
