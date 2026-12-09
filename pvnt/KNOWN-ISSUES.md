# Known issues

Date of record: 2026-12-09; the RC.12 items are updated with CI run 48307954428. Items are ordered by priority. Nothing below is reported as fixed unless a regression test and a result are recorded in [TEST-RESULTS.md](TEST-RESULTS.md).

## Open, software

1. **Panel policy changes leave no durable audit record.** `POST /api/policy` and `/api/policy/rollback` on a controller write one journal line and sixteen in-memory route events that are lost on restart. There is no actor identity and no record of the value that was replaced. Central already requires a durable record for explicit actions. Status: Pending. Proposed design: an owner-only audit file beside the policy state, written before the policy is applied and refused when the write fails, mirroring `centralAudit`. Needs an owner decision on retention and on the failure policy before implementation.

2. **Kernel controller detects but cannot remove foreign content in its reserved ranges.** If another root process adds a route with a better metric or a rule with a lower priority in the reserved table or rule range, the controller reports `route_error`, backs off and leaves quarantine logic intact, but its fail-closed delete is gated behind ownership verification and therefore never runs. Traffic follows the foreign entry until an operator intervenes. Requires root on the host. Status: Accepted for now. Proposed: raise an alert through the existing alerts path when `route_error` is set; not implemented.

3. **Recorder tools crash on an integer too large for a float.** Fixed in `release-gate.py`, `canary-gate.py` and `performance-gate.py`. `soak-record.py`, `quality-history.py` and `central-history.py` still end with a traceback instead of a structured error. The exit code stays non-zero, so the direction is fail-closed. Status: Pending, low.

4. **Accept failures are not counted in the status API.** A retried accept failure is visible in the journal only. Status: Pending, low. Proposed: expose a per-route accept-failure counter in `/status`.

5. **Unbounded reads in local operator tools.** `production-preflight.py` captures the whole routing table before checking its size; `t6-audit.py` and `split-kernel.py` read a configuration file without a size limit. Input is operator supplied and every later check is fail-closed. Status: Accepted, low.

6. **Health probes are answered until the end of kernel-run teardown**, after the route guards of the groups have been removed. A peer monitor can record a group as healthy for the short teardown window. Monitoring only; kernel mode carries no customer payload in the Go process. Reported by review, not reproduced in this cycle. Status: Open, low.

## Open, evidence and environment

7. **MPTCP jobs could not be replicated on the lab host.** The WSL kernel used for this cycle has no MPTCP support, so `mptcp-negotiation`, `mptcp-two-link` and `pvnt-mptcp-mtls` end in TCP fallback or failure there. The GitHub workflow covers them. Status: Closed for RC.12 by CI: the three jobs passed in run 48307954428. They remain unverified on the lab host.

8. **The browser job was not replicated locally.** The lab host has no Chromium or Playwright. Status: Closed for RC.12 by CI: the browser job passed in run 48307954428 on a disposable runner.

9. **ARM64 is cross-compiled only.** The ARM64 binary has never been executed on ARM64 hardware.

10. **The WireGuard path of the native-mark lab depends on the `wireguard` kernel module** of the runner. Status: Closed for RC.12 by CI: the WireGuard variant of the lab passed in run 48307954428.

11. **`benchmark.py` reads process CPU from a field that was unreliable on the lab host.** The `utime` and `stime` fields of `/proc/<pid>/stat` are derived by the scheduler. In two preliminary idle runs on the lab host they grew in whole-second steps for processes that were doing nothing: 35 to 39 percent of one core for the edge, against 0.3 percent from the per-process CPU clock (`clock_getcpuclockid`, the counter `getrusage` reports), the controller's own figure and the host total. In the recorded run both sources agreed within 1.5 percent. The receipt field `process_cpu_seconds` therefore has no second source on a host with this behaviour. Status: Open, low, lab host only; not reproduced on a production kernel because none was available. Proposed: read the per-process CPU clock in `benchmark.py`, or keep both sources and fail the receipt when they disagree. Not implemented: it would change the candidate and re-open its verification.

12. **One paced loopback point missed its readiness window once: test certificates dated into the future by a wall clock step.** `benchmark.py` issues its test certificates when it starts and waits 10 s for the route. The host wall clock stepped 9.47 s forward and back within the first quarter second of that run, while the certificates were being issued. A certificate signed inside such an excursion is not yet valid for 9.47 s, and the edge will not use a path whose peer certificate is not valid. Shown in a controlled experiment on the lab host: with the gateway certificate dated 12 s ahead, `pvnt probe` reports `x509: certificate has expired or is not yet valid` and the route became active 16 s after start, outside the 10 s window of the benchmark. The same command passed three re-runs. Whether the certificate of the failed attempt was signed inside the excursion cannot be shown after the fact. Status: Open for the test tooling, low. A deployment is not affected, because it uses certificates issued in advance; `make-pki.sh` cannot backdate a certificate with OpenSSL 3.0, so a host with a stepping clock can produce this failure, and a CI runner has a stable clock.

13. **The reason a route is down is not visible in `/status`.** While the peer certificate was not yet valid, `/status` showed an empty `active` with no cause and `pvnt check` answered `configuration and TLS files OK`; only `pvnt probe` named the error. An operator who does not run `pvnt probe` cannot tell a certificate problem from an unreachable gateway. Status: Pending, low. Proposed: expose the last probe failure category per path in `/status`.

14. **Idle memory has been observed for 55 minutes only.** Gateway memory was flat from minute 5 to minute 55. Edge memory rose for about 40 minutes while its fixed ring of 360 metric samples filled, then levelled; the Go heap goal stayed at 4 MiB in every collection of a diagnostic run. Nothing indicates a leak, and a retention below about 0.2 KiB per connection would not have been visible in five minutes of short connections. The 168-hour soak gate covers the question and has not been run. Status: Open, covered by gate 22.

## Review findings rejected after verification

- **Telegram alerts and an ambient HTTPS proxy.** For an HTTPS target a proxy sees only the CONNECT host; the bot token stays inside TLS. In Iran an ambient proxy is often required to reach Telegram, so forcing a direct connection would break alerts. Not changed.
- **Rule protocol `boot` rejected by the ownership check.** On iproute2 6.1.0 (Ubuntu 24.04) a plain `ip rule add` sets no protocol. Verified in a disposable network namespace. Not a defect on the target operating system.
- **Central serves read-only data without `access_file`.** By design: `centralConfig.validate()` requires a loopback listen address, every route is GET-only, and the mode is documented in `central_access.go`. A stricter explicit opt-in for the anonymous mode is a possible hardening, not a defect.
