# Task backlog

Updated 2026-12-11. Status values: Pending, In Progress, Implemented, Tested, Verified, Failed, Blocked, Completed. A task is **Implemented** when the code exists, **Tested** when its own regression test and the surrounding suites pass on the working host, and **Verified** only when the CI workflow of the pushed revision is green. The twelve rows of the RC.12 cycle are Verified: revision `e16ea4c` was pushed on 2026-12-09 and its workflow run [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) is green, 19 of 19 jobs. The RC.13 work (rows T-13 to T-23 and the completed P rows) is **Verified** by the same rule: review commit `acf0b67` was pushed on 2026-12-11 and its workflow run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) is green, 27 of 27 jobs, for source revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a`; the evidence is bound under `evidence/rc13-*` ([TEST-RESULTS.md](TEST-RESULTS.md)). Where a row names a laboratory that CI does not repeat (the restart scenario of the installation laboratory, the laboratory hosts beyond the CI runners), that laboratory stays the evidence of the row.

## RC.14 work queue (persistent; updated 2026-12-12)

This queue survives an interrupted session: every task of the RC.14 cycle is here with its state, so nothing is lost when the context ends. Each valid fix is committed and pushed; a row is **Completed** only when the CI run of the pushed revision is green. Status values are those of this document. The RC.13 preview commit `b0630e6` (integration source `725c1ef`) ran as [48977924752](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48977924752): 20 of 28 jobs, 8 failed; the rows Q-01 to Q-07 are its failures and their causes. The preview commit `e0cf477` (integration source `62d542f`) ran as [48991681561](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48991681561): 23 of 28 jobs, 5 failed, with two causes (rows Q-20 and Q-21).

| ID | Task | Status | Cause, evidence and next step |
|---|---|---|---|
| Q-01 | CI back to a real 28 of 28 on the RC.14 source | In Progress | run 48991681561 proves Q-02 to Q-07 on CI: `reviewed-build`, `native-arm64` and `python` are green. Five jobs stayed red for two causes, Q-20 and Q-21, both fixed on the integration branch (source `0efda0a`); this row closes only when the CI run of the pushed revision is green. Nothing was fixed by skipping or weakening a test |
| Q-02 | Egress dials only the first address of a name (regression of the security fix) | Implemented, Tested | RC.13 dialled the name and fell back across its addresses; the first RC.14 source dialled the first address only. `TestEgressConnectLoopback/domain` failed on both runners with reply 5 ("localhost" resolving with ::1 first). Fixed in `501be99`: every validated address is dialled in order with an equal share of the time; `TestEgressDialResolvedFallsBack` pins both orders |
| Q-03 | `TestEgressAllowPrivateFlag`, the positive half | Implemented, Tested | it depended on the network's answer to `10.255.1.2:9`; on both runners the dial ran into the deadline and the client saw EOF. Fixed in `501be99`: the test watches the dial itself through a seam set before the server runs; the property is unchanged |
| Q-04 | Bootstrap download cap | Implemented, Tested | under `set -e` a failing curl ended the subshell before the status file was written, and the curl of ubuntu-26.04 enforces `--max-filesize` itself (exit 63). Fixed in `9789654`; the test names both guards and every refusal test requires the status file; 23 tests |
| Q-05 | X-UI laboratory snapshot | Implemented, Tested | a same-size rewrite inside one timestamp tick was invisible to a size+mtime record. Fixed in `70f1259`: files up to 1 MiB carry their digest; the new test fails without it and passes with it |
| Q-06 | Laboratories against the egress destination policy | Implemented, Tested | `scripts/install_lab.py` and the two X-UI laboratories sent traffic to a loopback echo through the built-in egress. Fixed in `62d542f`: the echo on a private address of the host, the gateways with `egress_allow_private`, and the installer option `--egress-allow-private`; the same commit repairs `install --socks`, which was refused every time. Run again with binaries built from the RC.14 tree: the installation laboratory on Debian 12 passed 47 of 47 checks, the real 3x-ui panel laboratory 25 of 25 (request 200 through the panel, counters moving). A local PASS of 2026-12-11 used RC.13 binaries and is withdrawn |
| Q-07 | `reviewed-build` | Implemented, Tested | the artifact of the failed run (`pvnt-hardening-unsigned-review`, `race.txt`) shows no data race and the same two egress tests as Q-02 and Q-03; vet and build were never reached. Same fix, `501be99` |
| Q-08 | ARM64 support row | Pending | only after the manager suites and the real systemd installer tests are green on the ARM64 runner (they run there since `b0630e6`) |
| Q-09 | Multipath modes per route (best-path, active-standby, active-active) | Implemented, under review | branch `rc14-multipath`: `5850453`, `532bf13` (21 new tests pass, vet clean); `multipath.go` read in full. Still owed: the cost of its stream wrappers on the default path measured (`BenchmarkRelayStream`, before and after), the laboratory of a real capacity aggregation and of a cut and recovered link, `MULTIPATH.md`, README, CHANGELOG, examples, and the evaluation of session continuity. Integrate after that |
| Q-10 | UDP relay against the fifteen items of the brief | Implemented in part | branch `rc14-udp2`: `96442a0` (tests for the items no test covered); `40661ee` is an unfinished laboratory test (work in progress) |
| Q-11 | UDP batching | Not Started | benchmark first: prove where the time goes, baseline with several runs, keep a change only on a gain of at least 15 percent |
| Q-12 | Native QUIC as an optional module | Work in progress | branch `rc14-quic`: `f5bce53` holds eleven files, never built or verified; separate module, the controller unchanged |
| Q-13 | Panel: access by role, complete audit, real traffic statistics, engines in the dashboard | Not Started | task description in the session scratch (`agent-task-panel.md`) |
| Q-14 | SmartPath: a decision among paths and engines that explains itself | Not Started | task description in the session scratch (`agent-task-smartpath.md`) |
| Q-15 | Engines: real evidence for Hysteria2 and TUIC; adapters for AmneziaWG and WaterWall; IPsec/IKEv2; dispositions for T6, PaQet and PXCloud-Tunnel; `ENGINES.md` true | Not Started | task description in the session scratch (`agent-task-engines.md`) |
| Q-16 | Session continuity | Not Started | no promise without evidence; evaluated with Q-09; MPTCP cannot be measured on the development host (its kernel has no MPTCP) |
| Q-17 | SmartBuffer and SmartQueue | Not Started | status with evidence; the kernel default stays unless a benchmark shows a gain. First measurement to take: the buffered reader of a tunnel stream is 256 bytes (`connectContext`, the size of its greeting line), so the download direction of every relay is written in pieces of at most 256 bytes; `BenchmarkRelayStream` (written with Q-09) compares 256 bytes, 4 KiB and 32 KiB before anything changes |
| Q-18 | Version `1.0.0-rc.14`: label, changelog, README, decisions, evidence binding, the gate on the same candidate | Pending | after Q-01 |
| Q-19 | Housekeeping of the development host: test user, sshd include, worktrees, laboratory distros, WSL interoperability; the changes to the host disclosed | Pending | at the end |
| Q-20 | Manager suites under a user other than root (three `installer-lifecycle` jobs and `python-310`) | Implemented, Tested | the engine suite of RC.14 had only ever run on a root shell. As the runner user `test_real_mode_without_root_is_refused` failed — a rehearsal under `--root PREFIX` needs no root by the convention of every manager verb — and `test_token_file_refuses_foreign_owned_pairing_dir` was skipped, which the step forbids. Fixed in `6d6e7a2`: the identity is injected and the first step that could write is a sentinel; the ownership check is exercised with a directory of the root account. 230 tests, none skipped, as root and as an unprivileged user; the real systemd installer tests as root: 3 tests, none skipped. No product code changed |
| Q-21 | X-UI flow against the GitHub API rate limit (`xui-integration`) | Implemented, Tested | the real panel answers `server/getXrayVersion` by asking `api.github.com`, and the shared address of a CI runner was without budget for it; the flow read that verb through the helper that asserts success, so the laboratory ended before the first inbound. Fixed in `0efda0a`: both laboratories classify the answer the same way — a version, or that one identified external refusal recorded as what it is; anything else fails. `scripts/test-xui-version-read.py` runs one table through both classifiers. The flow of CI ran on the fixed tree: PASS (request 200 through the panel, counters `[0, 0, 0]` to `[1, 97, 1359]`). The rate-limit path is proven by its unit tests with the answer from the CI log; it could not be reproduced end to end on the development host |

**Blockers that are not software work** (kept apart, never reported as passed): the owner's signing key; real staging hosts and a traffic budget; an independent security review; the identity of XVAI and of T6; the 168-hour soak and the wide-area tests. Fifteen of the twenty-two commercial gates depend on them.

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
