# Known issues

Date of record: 2026-12-11. Items 1–14 are the fourteen RC.12 items; the status under each is the RC.13 disposition. Items 15–21 are new in RC.13. Items are ordered by priority. Nothing below is reported as fixed unless a regression test and a result are recorded in [TEST-RESULTS.md](TEST-RESULTS.md).

## Items 1–14 from RC.12, dispositioned for RC.13

1. **Panel policy changes leave no durable audit record.** `POST /api/policy` and `/api/policy/rollback` on a controller wrote one journal line and sixteen in-memory route events that were lost on restart, with no actor identity and no record of the value that was replaced. Status: **Fixed in RC.13** (durable audit: an owner-only, size- and age-bounded audit file written before the change is applied, fail-closed option; 6 tests).

2. **Kernel controller detects but cannot remove foreign content in its reserved ranges.** If another root process adds a route with a better metric or a rule with a lower priority in the reserved table or rule range, the controller reports `route_error`, backs off and leaves quarantine logic intact; traffic follows the foreign entry until an operator intervenes. Requires root on the host. Status: **Fixed by design in RC.13**: the foreign content is reported in `/status`, the doctor and an alert, and never removed (2 tests).

3. **Recorder tools crash on an integer too large for a float.** `soak-record.py`, `quality-history.py` and `central-history.py` ended with a traceback instead of a structured error and accepted duplicate JSON keys. Status: **Fixed** (`scripts/inputguard.py`; every reader fails closed).

4. **Accept failures are not counted in the status API.** A retried accept failure was visible in the journal only. Status: **Fixed** (counted per listener).

5. **Unbounded reads in local operator tools.** `production-preflight.py` captured the whole routing table before checking its size; `t6-audit.py` and `split-kernel.py` read a configuration file without a size limit. Status: **Fixed** (`scripts/inputguard.py`, strict and bounded input).

6. **Health probes are answered until the end of kernel-run teardown**, after the route guards of the groups have been removed; a peer monitor can record a group as healthy for the short teardown window. Reported by review, not reproduced in the RC.12 cycle. Status: **Fixed** (`TestKernelTeardownStopsEchoBeforeGuards`: the echo stops before the guards are removed).

7. **MPTCP jobs could not be replicated on the lab host.** The WSL kernel used for the RC.12 cycle has no MPTCP support, so the three MPTCP jobs end in TCP fallback or failure there. Status: **Closed by CI for RC.12** (the three jobs passed in run 48307954428); unchanged; they remain unverified on the lab host.

8. **The browser job was not replicated locally.** The lab host has no Chromium or Playwright. Status: **Closed by CI for RC.12** (the browser job passed in run 48307954428 on a disposable runner); unchanged.

9. **ARM64 is not a declared platform.** In the RC.12 cycle the ARM64 binary was cross-compiled only. Status for RC.13: CI ran it on GitHub's ARM64 runner (`ubuntu-24.04-arm`, aarch64) in the runs 48809744125, 48815418055 and 48816286163: the controller's Go tests natively, the privileged regressions in network namespaces included (`native-arm64`), and the installation laboratory with all 57 assertions. That is execution evidence on ARM64 hardware for those two paths. The manager still prints `untested (… it is untested, not supported)` for `Ubuntu 24.04 … arm64`, its unit suites and the real systemd installer test are not ARM64-capable, and no other ARM64 system was tested. Open for RC.14

10. **The WireGuard path of the native-mark lab depends on the `wireguard` kernel module** of the runner. Status: **Closed by CI for RC.12** (the WireGuard variant of the lab passed in run 48307954428); unchanged.

11. **`benchmark.py` reads process CPU from a field that was unreliable on the lab host.** The `utime` and `stime` fields of `/proc/<pid>/stat` are derived by the scheduler; in two preliminary RC.12 idle runs they grew in whole-second steps for processes that were doing nothing, against the per-process CPU clock (`clock_getcpuclockid`, the counter `getrusage` reports). Status: **Fixed in RC.12**; the cross-check is in RC.13: `benchmark.py` takes process CPU from the kernel's per-process CPU clock and keeps the tick counters as a cross-check, and a disagreement beyond 5 percent or 0.1 s invalidates the run instead of printing PASS.

12. **One paced loopback point missed its readiness window once: test certificates dated into the future by a wall clock step.** The host wall clock stepped 9.47 s forward and back while the benchmark issued its test certificates; a certificate signed inside such an excursion is not yet valid for 9.47 s, and the edge does not use a path whose peer certificate is not valid. Shown in a controlled experiment on the lab host in the RC.12 cycle. Status: **Fixed in RC.13** (`make-pki.sh` backdates certificates and verifies each one; readiness waits on the monotonic clock).

13. **The reason a route is down is not visible in `/status`.** While the peer certificate was not yet valid, `/status` showed an empty `active` with no cause and only `pvnt probe` named the error. Status: **Fixed in RC.13** (failure categories — `dns`, `refused`, `timeout`, `tls`, `certificate_expired`, `auth`, `route_unavailable`, `capacity`, `probe`, `internal` — in `/status`, `pvnt probe` and `pvnt check`).

14. **Idle memory has been observed for 55 minutes only.** Gateway memory was flat from minute 5 to minute 55 in the RC.12 observation; edge memory rose while its fixed ring of 360 metric samples filled, then levelled; the Go heap goal stayed at 4 MiB. Nothing indicates a leak. The 168-hour soak gate covers the question and has not been run. Status: **Open**; covered by gate 22. The numbers were not re-measured for RC.13 (the laboratory host's kernel logged a fault of an unrelated process thousands of times per second on 2026-12-11).

## Items 15–21, new in RC.13

15. **UDP does not pass through the userspace tunnel.** The tunnel carries TCP streams only; the SOCKS5 server behind it accepts CONNECT only; UDP passes through the kernel WireGuard path. A native UDP relay is work in progress for RC.14; it is not part of RC.13 and not verified.

16. **The dashboard has one shared token, no roles and no traffic statistics.** Panel roles are in progress for the next candidate; not part of RC.13, not verified.

17. **The twelve findings of the automated security review (2026-12-11).** The review was automated, by one agent — NOT an independent human review, so gate 17 stays open. No Critical or High finding. Two Medium: the gateway's built-in SOCKS5 egress (off by default) has no destination policy (it reaches the gateway's own loopback services and link-local addresses), and `pvnt-manager gateway add` writes the pairing token through a symlink that the `pvnt` service account can plant. Several Low/Information: prerelease versions compared as strings; the undo of a failed fresh install removes a state directory wholesale; an older signed payload installs without a downgrade confirmation; `curl --max-filesize` not enforced for chunked responses; editor environment variables under sudo; a ledger evidence root; `alerts.env` permissions; a self-comparison; `http://` accepted for the release index. Fixes are in preparation on a branch for RC.14; they are NOT part of RC.13. Until then: keep `egress_listen` unset or bound to loopback of a trusted host, and run `gateway add` only on a host where the `pvnt` account is trusted.

18. **`pvnt-manager version` prints `13.0.0`.** A misleading label of the manager package (the binary label is `1.0.0-rc.13`); fixed on the RC.14 branch.

19. **Pairing end to end on a real edge is not in the lab.** The manager side is tested against a fake panel API and a real handshake with the binary; a complete pairing on a real edge and gateway is not part of the installation laboratory.

20. **"XVAI" and T6 are not identified.**

21. **The detailed commit history of RC.13 is lost with the development disk.** Windows flagged the disk (drive E:, `Ntfs` event 98 at 16:22:17) as corrupt on 2026-12-11; the verified tree of 2026-12-09 was recovered from the staged tree the installation laboratory had run on, fourteen commits of 2026-12-11 were made in a new development repository, and the content is the same tree that passed the laboratory plus those commits, proved by tree identity ("TREES MATCH"). The intermediate commit titles of the cycle are lost with that disk (ADR-19).

## Review findings rejected after verification (RC.12)

- **Telegram alerts and an ambient HTTPS proxy.** For an HTTPS target a proxy sees only the CONNECT host; the bot token stays inside TLS. In Iran an ambient proxy is often required to reach Telegram, so forcing a direct connection would break alerts. Not changed.
- **Rule protocol `boot` rejected by the ownership check.** On iproute2 6.1.0 (Ubuntu 24.04) a plain `ip rule add` sets no protocol. Verified in a disposable network namespace. Not a defect on the target operating system.
- **Central serves read-only data without `access_file`.** By design: `centralConfig.validate()` requires a loopback listen address, every route is GET-only, and the mode is documented in `central_access.go`. A stricter explicit opt-in for the anonymous mode is a possible hardening, not a defect.
