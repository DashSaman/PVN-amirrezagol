# Known issues

Date of record: 2026-12-08, RC.12 review cycle. Items are ordered by priority. Nothing below is reported as fixed unless a regression test and a result are recorded in [TEST-RESULTS.md](TEST-RESULTS.md).

## Open, software

1. **Panel policy changes leave no durable audit record.** `POST /api/policy` and `/api/policy/rollback` on a controller write one journal line and sixteen in-memory route events that are lost on restart. There is no actor identity and no record of the value that was replaced. Central already requires a durable record for explicit actions. Status: Pending. Proposed design: an owner-only audit file beside the policy state, written before the policy is applied and refused when the write fails, mirroring `centralAudit`. Needs an owner decision on retention and on the failure policy before implementation.

2. **Kernel controller detects but cannot remove foreign content in its reserved ranges.** If another root process adds a route with a better metric or a rule with a lower priority in the reserved table or rule range, the controller reports `route_error`, backs off and leaves quarantine logic intact, but its fail-closed delete is gated behind ownership verification and therefore never runs. Traffic follows the foreign entry until an operator intervenes. Requires root on the host. Status: Accepted for now. Proposed: raise an alert through the existing alerts path when `route_error` is set; not implemented.

3. **Recorder tools crash on an integer too large for a float.** Fixed in `release-gate.py`, `canary-gate.py` and `performance-gate.py`. `soak-record.py`, `quality-history.py` and `central-history.py` still end with a traceback instead of a structured error. The exit code stays non-zero, so the direction is fail-closed. Status: Pending, low.

4. **Accept failures are not counted in the status API.** A retried accept failure is visible in the journal only. Status: Pending, low. Proposed: expose a per-route accept-failure counter in `/status`.

5. **Unbounded reads in local operator tools.** `production-preflight.py` captures the whole routing table before checking its size; `t6-audit.py` and `split-kernel.py` read a configuration file without a size limit. Input is operator supplied and every later check is fail-closed. Status: Accepted, low.

6. **Health probes are answered until the end of kernel-run teardown**, after the route guards of the groups have been removed. A peer monitor can record a group as healthy for the short teardown window. Monitoring only; kernel mode carries no customer payload in the Go process. Reported by review, not reproduced in this cycle. Status: Open, low.

## Open, evidence and environment

7. **MPTCP jobs could not be replicated on the lab host.** The WSL kernel used for this cycle has no MPTCP support, so `mptcp-negotiation`, `mptcp-two-link` and `pvnt-mptcp-mtls` end in TCP fallback or failure there. The GitHub workflow covers them. Status: Blocked on CI for this revision.

8. **The browser job was not replicated locally.** The lab host has no Chromium or Playwright. Status: Blocked on CI for this revision.

9. **ARM64 is cross-compiled only.** The ARM64 binary has never been executed on ARM64 hardware.

10. **The WireGuard path of the native-mark lab depends on the `wireguard` kernel module** of the runner.

11. **`benchmark.py` reads process CPU from a field that was unreliable on the lab host.** The `utime` and `stime` fields of `/proc/<pid>/stat` are derived by the scheduler. In two preliminary idle runs on the lab host they grew in whole-second steps for processes that were doing nothing: 35 to 39 percent of one core for the edge, against 0.3 percent from the per-process CPU clock (`clock_getcpuclockid`, the counter `getrusage` reports), the controller's own figure and the host total. In the recorded run both sources agreed within 1.5 percent. The receipt field `process_cpu_seconds` therefore has no second source on a host with this behaviour. Status: Open, low, lab host only; not reproduced on a production kernel because none was available. Proposed: read the per-process CPU clock in `benchmark.py`, or keep both sources and fail the receipt when they disagree. Not implemented: it would change the candidate and re-open its verification.

12. **One paced loopback point missed its readiness window once.** `benchmark.py` failed with `local route not ready` inside its 10 s readiness window while the lab wall clock stepped six times. The same command passed three re-runs (one of them also during two clock steps) and twelve further start-ups of the same topology became active within 0.052 s. Status: Open, low. The cause is not established. A backward step of the wall clock shortly after the test certificates are issued is a suspected trigger, because `make-pki.sh` issues them valid from the moment of creation; a deployment uses certificates issued in advance.

## Review findings rejected after verification

- **Telegram alerts and an ambient HTTPS proxy.** For an HTTPS target a proxy sees only the CONNECT host; the bot token stays inside TLS. In Iran an ambient proxy is often required to reach Telegram, so forcing a direct connection would break alerts. Not changed.
- **Rule protocol `boot` rejected by the ownership check.** On iproute2 6.1.0 (Ubuntu 24.04) a plain `ip rule add` sets no protocol. Verified in a disposable network namespace. Not a defect on the target operating system.
- **Central serves read-only data without `access_file`.** By design: `centralConfig.validate()` requires a loopback listen address, every route is GET-only, and the mode is documented in `central_access.go`. A stricter explicit opt-in for the anonymous mode is a possible hardening, not a defect.
