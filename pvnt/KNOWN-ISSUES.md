# Known issues

Date of record: 2026-12-14 (updated for RC.14 `1.0.0-rc.14`, CI run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505), 29/29 green). Items 1–14 are the RC.12 items; items 15–21 were opened in RC.13; RC.14 dispositions are recorded under each open item. Nothing is reported fixed without a regression test and CI result in [TEST-RESULTS.md](TEST-RESULTS.md).

## Items 1–14 from RC.12, dispositioned for RC.13

1. **Panel policy changes leave no durable audit record.** `POST /api/policy` and `/api/policy/rollback` on a controller wrote one journal line and sixteen in-memory route events that were lost on restart, with no actor identity and no record of the value that was replaced. Status: **Fixed in RC.13** (durable audit: an owner-only, size- and age-bounded audit file written before the change is applied, fail-closed option; 6 tests).

2. **Kernel controller detects but cannot remove foreign content in its reserved ranges.** If another root process adds a route with a better metric or a rule with a lower priority in the reserved table or rule range, the controller reports `route_error`, backs off and leaves quarantine logic intact; traffic follows the foreign entry until an operator intervenes. Requires root on the host. Status: **Fixed by design in RC.13**: the foreign content is reported in `/status`, the doctor and an alert, and never removed (2 tests).

3. **Recorder tools crash on an integer too large for a float.** `soak-record.py`, `quality-history.py` and `central-history.py` ended with a traceback instead of a structured error and accepted duplicate JSON keys. Status: **Fixed** (`scripts/inputguard.py`; every reader fails closed).

4. **Accept failures are not counted in the status API.** A retried accept failure was visible in the journal only. Status: **Fixed** (counted per listener).

5. **Unbounded reads in local operator tools.** `production-preflight.py` captured the whole routing table before checking its size; `t6-audit.py` and `split-kernel.py` read a configuration file without a size limit. Status: **Fixed** (`scripts/inputguard.py`, strict and bounded input).

6. **Health probes are answered until the end of kernel-run teardown**, after the route guards of the groups have been removed; a peer monitor can record a group as healthy for the short teardown window. Reported by review, not reproduced in the RC.12 cycle. Status: **Fixed** (`TestKernelTeardownStopsEchoBeforeGuards`: the echo stops before the guards are removed).

7. **MPTCP jobs could not be replicated on the lab host.** The WSL kernel used for the RC.12 cycle has no MPTCP support, so the three MPTCP jobs end in TCP fallback or failure there. Status: **Closed by CI for RC.12** (the three jobs passed in run 48307954428); unchanged; they remain unverified on the lab host.

8. **The browser job was not replicated locally.** The lab host has no Chromium or Playwright. Status: **Closed by CI for RC.12** (the browser job passed in run 48307954428 on a disposable runner); unchanged.

9. **ARM64 is not a declared platform.** Status for RC.14: **Fixed in RC.14 (`Q-08`)** — `("ubuntu", "24", "arm64")` is declared in `detect.SUPPORT_TABLE`; CI `native-arm64` and `installer-lifecycle (ubuntu-24.04-arm, arm64-2404)` run the Go race tests, netlink regressions, installation laboratory, 922 manager tests (0 skips), release/bootstrap suites, and real systemd installer tests natively on ARM64 (all green in run `49170929505`). Real-host reboot on ARM64 and non-Ubuntu-24.04 ARM64 distros remain untested.

10. **The WireGuard path of the native-mark lab depends on the `wireguard` kernel module** of the runner. Status: **Closed by CI for RC.12** (the WireGuard variant of the lab passed in run 48307954428); unchanged.

11. **`benchmark.py` reads process CPU from a field that was unreliable on the lab host.** The `utime` and `stime` fields of `/proc/<pid>/stat` are derived by the scheduler; in two preliminary RC.12 idle runs they grew in whole-second steps for processes that were doing nothing, against the per-process CPU clock (`clock_getcpuclockid`, the counter `getrusage` reports). Status: **Fixed in RC.12**; the cross-check is in RC.13: `benchmark.py` takes process CPU from the kernel's per-process CPU clock and keeps the tick counters as a cross-check, and a disagreement beyond 5 percent or 0.1 s invalidates the run instead of printing PASS.

12. **One paced loopback point missed its readiness window once: test certificates dated into the future by a wall clock step.** The host wall clock stepped 9.47 s forward and back while the benchmark issued its test certificates; a certificate signed inside such an excursion is not yet valid for 9.47 s, and the edge does not use a path whose peer certificate is not valid. Shown in a controlled experiment on the lab host in the RC.12 cycle. Status: **Fixed in RC.13** (`make-pki.sh` backdates certificates and verifies each one; readiness waits on the monotonic clock).

13. **The reason a route is down is not visible in `/status`.** While the peer certificate was not yet valid, `/status` showed an empty `active` with no cause and only `pvnt probe` named the error. Status: **Fixed in RC.13** (failure categories — `dns`, `refused`, `timeout`, `tls`, `certificate_expired`, `auth`, `route_unavailable`, `capacity`, `probe`, `internal` — in `/status`, `pvnt probe` and `pvnt check`).

14. **Idle memory has been observed for 55 minutes only.** Gateway memory was flat from minute 5 to minute 55 in the RC.12 observation; edge memory rose while its fixed ring of 360 metric samples filled, then levelled; the Go heap goal stayed at 4 MiB. Nothing indicates a leak. The 168-hour soak gate covers the question and has not been run. Status: **Open**; covered by gate 22. The numbers were not re-measured for RC.13 (the laboratory host's kernel logged a fault of an unrelated process thousands of times per second on 2026-12-11).

## Items 15–21 from RC.13, dispositioned for RC.14 (2026-12-14)

15. **UDP does not pass through the userspace tunnel.** Status: **Fixed in RC.14 (`Q-10`, `Q-11`)** — Native SOCKS5 UDP ASSOCIATE relay + adaptive `recvmmsg`/`sendmmsg` batching implemented, race-tested, and verified with pinned Xray 26.11.9 (`xray-pvnt-udp`: 6 + 43 checks PASS in run `49170929505`, `NATIVE-UDP.md`). Wide-area UDP remains covered by real-staging gate 11 (`xray_udp`).

16. **The dashboard has one shared token, no roles and no traffic statistics.** Status: **Fixed in RC.14 (`Q-13`)** — Centralized three-role RBAC (`viewer`, `operator`, `admin`, default deny) with optional `0600` `O_NOFOLLOW` `panel_tokens_file`, complete durable audit (`policy_set`, `policy_rollback`, `pairing_create`, `pairing_revoke`, `pairing_rotate`, `gateway_drain`), lock-free `/api/traffic` (`1s`/`5s`/`60s` rates), `/api/engines`, `/api/smartpath`, Playwright `browser` job green in run `49170929505` (`PANEL.md`).

17. **The twelve findings of the automated security review (2026-12-11).** Status: **All 12 software findings fixed and regression-tested in RC.14** (egress destination policy blocking loopback/link-local/private by default with explicit opt-in, `O_NOFOLLOW` symlink-safe pairing token handling, SemVer prerelease comparison, journal-scoped install undo, downgrade confirmation, chunked download cap, sudo editor sanitization, ledger root validation, `0600` env files, HTTPS-only release index). **Gate 17 (`security_review`) remains OPEN** because an independent human security review of final source `6810cdc2` and binaries is still required.

18. **`pvnt-manager version` prints `13.0.0`.** Status: **Fixed in RC.14 (`f2977b9` in `5e62611`)** — `manager/pvntmgr/__init__.py` sets `__version__ = "1.0.0-rc.14"`, matching `pvnt version` (`1.0.0-rc.14`) and `pvnt-quic version` (`pvnt-quic 1.0.0-rc.14`).

19. **Pairing end to end on a real edge is not in the lab.** Status: **Fixed in RC.14 (`B4-28`)** — `scripts/final_scenario_lab.py` exercises fresh signed edge install, TLS 1.3 pairing of 3 gateways across 2 countries, TCP+UDP traffic, `SIGKILL` failover/failback, RBAC panel, and bilingual menu (**15/15 PASS** against `6810cdc2`, [evidence/rc14-final-scenario-lab.json](evidence/rc14-final-scenario-lab.json)), alongside `wizard` laboratory mode and `installer-lifecycle` CI runs. Loopback lab only, not real WAN staging.

20. **"XVAI", T6 and PXCloud-Tunnel external engine status.** Status: **Open / Blocked (non-software)** — No verifiable canonical upstream repository or verified license/release exists for `T6` or `XVAI`; `PXCloud-Tunnel` fails clean-build/maintenance criteria. All three are honestly marked **Blocked** in `ENGINES.md` and never offered as installable engines.

21. **The detailed commit history of RC.13 is lost with the development disk (E:).** Status: **Historical provenance fact (ADR-19)** — E: drive was never touched in RC.14; all RC.14 commits have full linear history on `rc14` (`5e62611`) and deterministic CI reconstruction (`6810cdc2`).

## Review findings rejected after verification (RC.12)

- **Telegram alerts and an ambient HTTPS proxy.** For an HTTPS target a proxy sees only the CONNECT host; the bot token stays inside TLS. In Iran an ambient proxy is often required to reach Telegram, so forcing a direct connection would break alerts. Not changed.
- **Rule protocol `boot` rejected by the ownership check.** On iproute2 6.1.0 (Ubuntu 24.04) a plain `ip rule add` sets no protocol. Verified in a disposable network namespace. Not a defect on the target operating system.
- **Central serves read-only data without `access_file`.** By design: `centralConfig.validate()` requires a loopback listen address, every route is GET-only, and the mode is documented in `central_access.go`. A stricter explicit opt-in for the anonymous mode is a possible hardening, not a defect.
