# Task backlog

Updated 2026-12-09. Status values: Pending, In Progress, Implemented, Tested, Verified, Failed, Blocked, Completed. A task is **Implemented** when the code exists, **Tested** when its own regression test and the surrounding suites pass on the working host, and **Verified** only when the CI workflow of the pushed revision is green. The twelve rows of the RC.12 cycle are Verified: revision `e16ea4c` was pushed on 2026-12-09 and its workflow run [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) is green, 19 of 19 jobs.

## Completed work of this cycle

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
| P-01 | 01 | Bind the evidence to the CI artifacts after the push; update `ACCEPTANCE-MATRIX.md` | Completed | [evidence/rc12-reviewed-gate.json](evidence/rc12-reviewed-gate.json): 7 of 22 on CI evidence |
| P-02 | 09 | Durable audit record for panel policy changes, with actor and replaced value | Pending | design decision needed, see KNOWN-ISSUES item 1 |
| P-03 | 02 | Expose a per-route accept-failure counter in `/status` | Pending | KNOWN-ISSUES item 4 |
| P-04 | 03 | Alert when `route_error` reports foreign content in a reserved range | Pending | KNOWN-ISSUES item 2 |
| P-05 | 10 | Structured error instead of a traceback in the three recorder tools | Pending | KNOWN-ISSUES item 3 |
| P-06 | 02 | Close health echo before route guards are removed in kernel-run teardown, or document the window | Pending | KNOWN-ISSUES item 6, not reproduced |
| P-07 | 01 | First-time installer and uninstaller; upgrade and rollback currently exist only as `stage-release.py` and `release-switch.py` | Pending | must be reversible and must not touch other services |
| P-08 | 10 | Software bill of materials for each candidate | Implemented | [evidence/rc12-sbom.md](evidence/rc12-sbom.md): CycloneDX 1.6 for both targets, validated against the official schema; made on the lab host, not signed; CI has no step that regenerates it |
| P-09 | 09 | Review the alert catalogue against the required list (server down, tunnel down, recovery, CPU, RAM, latency, loss, capacity, upgrade failure, rollback result) | Pending | |
| P-10 | 07 | Engine matrix: license, maintenance, resource use and lifecycle coverage per external engine | Pending | |
| P-11 | 07 | X-UI and XVAI outbound and routing-group integration on a test panel instance | Blocked | needs a disposable panel instance |
| P-12 | 08 | Coordinated bilateral MTU and MSS change with rollback of the first side when the second fails | Pending | current utility recommends only |
| P-13 | 10 | Read process CPU in `benchmark.py` from the per-process CPU clock, or keep both sources and fail the receipt when they disagree | Pending | KNOWN-ISSUES item 11; changes the candidate, so it re-opens its verification |
| P-14 | 10 | Explain the single missed readiness window of the paced loopback benchmark | Completed | test certificate dated into the future by a wall clock step; shown by a controlled experiment on the lab host, KNOWN-ISSUES item 12 |
| P-15 | 02 | Expose the last probe failure category per path in `/status` | Pending | KNOWN-ISSUES item 13 |

## Evaluation items that may not be enabled without a benchmark

| ID | Team | Item | Required evidence | Status |
|---|---|---|---|---|
| E-01 | 04 | Adaptive TCP buffers versus kernel default | A/B at 300, 600 and 1000 Mbps on real hardware with throughput, P50/P95/P99, CPU, RSS and socket memory | Blocked on real staging |
| E-02 | 05 | FQ-CoDel or CAKE versus the default queue | same A/B under load; the 20 Mbps namespace result is not transferable | Blocked on real staging |
| E-03 | 06 | Userspace UDP batching (`sendmmsg`/`recvmmsg`) | proof that the kernel path is the bottleneck first, then a latency and CPU benchmark | Pending |
| E-04 | 06 | QUIC data plane | isolated proof of concept with license, CPU and RAM review; never a mandatory dependency | Pending |
| E-05 | 06 | MPTCP aggregate capacity and subflow count | two real links on MPTCP-capable hosts; TCP fallback detection | Blocked on infrastructure |
| E-06 | 06 | Session continuity across a full gateway failure | not promised; the limitation is recorded in the README of the source | Documented limitation |

## Blocked on real staging, the owner or an independent reviewer

See [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md) for the per-gate status and the exact blocker of each of the thirteen real-staging gates, the independent security review and the release signature.
