# Test results, RC.12 review cycle (2026-12-08)

All results below were produced on one isolated lab host: WSL2 Ubuntu 24.04.5, kernel 6.18.33.2-microsoft-standard-WSL2, 12 logical CPUs, 19 GiB RAM, systemd 255.4-1ubuntu8.18. They are lab results. They are not CI results, not WAN results and not commercial acceptance. Every number comes from a command that was run; nothing is estimated.

Candidate: integrated source revision `69a0fd7e21b3de3395596f4aa6f866b4ba0b375b`, rebuilt with the unchanged procedure of `reconstruct-reviewed-source.sh` after the four RC.12 overlays were registered. Baseline for comparison: the previous integrated revision `db38f2284c0a364f67fd56415b6e3733a0a279f5` (branch `pvnt-review-rc11-hardening` at `b31c911`), verified the same way before any change.

## Build and static checks

| Check | Baseline `db38f22` | Candidate `69a0fd7` | Command |
|---|---|---|---|
| Race suite, top-level PASS | 123 | 127 | `go test -race -v ./...` inside `scripts/build-reviewed.sh` |
| Race suite, subtests PASS | not counted | 30 | same |
| Race suite, FAIL / data races | 0 / 0 | 0 / 0 | same |
| Race suite, skipped (privileged) | 7 | 7 | run separately, see below |
| `go vet ./...` | no output | no output | same |
| `govulncheck ./...` | No vulnerabilities found | No vulnerabilities found | `golang.org/x/vuln/cmd/govulncheck@v1.10.0` |
| Linux AMD64 build | OK | OK, `811769de…` | `CGO_ENABLED=0 -trimpath -ldflags='-s -w'` |
| Linux ARM64 build | OK | OK, `8807d5e6…` | same |
| Python unit suites | 32 pass, 0 fail | 32 pass, 0 fail | every `scripts/test-*.py` except `*-local.py` |
| `go test -race` flake | 1 failure of `TestAuditRotationRestartAndFailClosed` in 4 full runs | 30 consecutive runs pass after the test fix | see KNOWN-ISSUES; the test depended on durable-write latency |
| Software bill of materials | not produced | CycloneDX 1.6 for both targets, valid against the official schema; one library component (the Go standard library), no third-party Go module in either binary | `cyclonedx-gomod v1.12.0 app -json -std`; [rc12-sbom.md](evidence/rc12-sbom.md) |

## Fuzzing (live, race detector enabled)

| Target | Duration | Result |
|---|---|---|
| `FuzzKernelPacketValidation` | 30 s | ok, no new failing input |
| `FuzzNativeLookupParser` | 30 s | ok, no new failing input |
| `FuzzOwnedAttrs` | 30 s | ok, no new failing input |

Short runs: they show the absence of an immediate crasher, not a proof of correctness.

## Privileged regressions (each in a fresh network namespace, root)

| Test | Result |
|---|---|
| `TestKernelRouteNamespace` | PASS |
| `TestNetlinkNamespaceEvent` | PASS |
| `TestNativeLookupWrongTableNamespace` | PASS |
| `TestNativeMutationNamespace` | PASS |
| `TestNativeOwnershipNamespace` | PASS |
| `TestStartupOccupiedEchoPreservesRouteNamespace` | PASS |
| `TestObserverCrossUID` (against the reviewed AMD64 binary) | PASS |

## End-to-end, integration and labs

| Item | Result | Note |
|---|---|---|
| Loopback mTLS integration (`scripts/integration.py`) | PASS, 12 PASS lines | payload integrity, half-close, country isolation, admission limit, drain, failover, recovery, hard crash, certificate rejection |
| Endpoint admission (`test-endpoint-admission-local.py`) | PASS | shared mTLS endpoint quota, no country leakage |
| Central access (`test-central-access-local.py`) | PASS | scoped roles, durable audit across restart |
| Capacity dial advice (`PVNT_REQUIRE_CAPACITY=1`) | PASS, 13 PASS lines | |
| Paired MTU and MSS lab (`link-lab.py --inside`) | PASS | namespaces only; MSS is calculated, not clamped |
| Queue lab unit test | PASS | |
| Spare capacity lab (unit and namespace) | PASS, PASS | |
| UDP burst lab unit test | PASS | |
| Native-mark plan test | PASS | |
| Native echo with pinned Xray 26.11.9 (archive SHA-256 `b651f7e1…`) | PASS | |
| Marked TCP and UDP through the real Xray over veth | PASS | unencrypted veth; not WAN |
| Signed switch lab with two distinct real builds | PASS | baseline `2100376` and candidate; ephemeral Ed25519; recover and rollback verified by digest and execution |
| Reconstruction receipt (`verify-reviewed-output.sh`, unchanged) | rc 0 | second reconstruction byte-identical; both binaries bound to `69a0fd7…`, `vcs.modified=false` |
| Release gate on local evidence | exit 1, blocked, 6 of 22 | [evidence/rc12-local-gate.json](evidence/rc12-local-gate.json) |
| Build inspection binding on the real artifacts | both architectures report revision `69a0fd7…`; a wrong digest is refused | no mocks |
| Benchmark pacing test | OK | |
| Local mTLS benchmark, kernel buffers, 2 streams, 128 MiB | PASS, 8.703 Gbit/s aggregate, SHA-256 verified | loopback; includes the Python generator and checksum |
| Local mTLS benchmark, adaptive buffers, same workload | PASS, 9.374 Gbit/s aggregate, SHA-256 verified | loopback; 0.12 s per run is far too short for an A/B decision |

## Real systemd fixture

| Run | System state at start | Wait | Result |
|---|---|---|---|
| Settled host | `running` | 0.005 s | full lifecycle PASS, exit 0 |
| Fresh boot 1 | `starting` | 95.135 s | full lifecycle PASS, exit 0 |
| Fresh boot 2 | `starting` | 74.592 s | full lifecycle PASS, exit 0 |
| Fresh boot 3 | `starting` | 68.384 s | full lifecycle PASS, exit 0 |
| Candidate `69a0fd7` on the settled host | `degraded` | 0.006 s | full lifecycle PASS, exit 0 |

In every run the seven transitions were: start `applied_verified`, repeated start `no_change`, restart `applied_verified`, stop `applied_verified`, start with a deliberately wrong echo `failed_rolled_back`, recovery start `applied_verified`, stop `applied_verified`. No fixture unit or temporary directory was left behind. The unprivileged unit test of the precondition passes 7 of 7.

The first version of the fixture was executed against the same real systemd before the fix on the settled host and failed inside the engine guard with "service job pending or unknown; refuse", which is how the engine lifecycle defect was found. Its boot check was not re-executed on a fresh boot; the sampled `starting` state of those boots is a state that the first-version check does not accept.

## Not reproduced on this host

| CI job | Why | State |
|---|---|---|
| `mptcp-negotiation`, `mptcp-two-link`, `pvnt-mptcp-mtls` | the WSL kernel has no MPTCP support (`/proc/sys/net/mptcp` absent, module `tcp_mptcp` not found); the connection falls back to TCP | not verified here; CI covers it |
| `queue-cake-comparison` | `sch_cake` is not built into this kernel (`Specified qdisc not found`) | not verified here; CI covers it |
| `native-udp-burst (wireguard)` | `wg` is not installed on this host | not verified here; CI covers it |
| `browser` | no Chromium or Playwright on this host | not verified here; CI covers it |
| `buffer-ab`, `paced-load` (300, 600, 1000 Mbps) | the CI jobs were not run for this revision. The same benchmark command was run on the lab host with 30 s per point instead of the 10 s of the job, see Resource results | lab run done; CI pending |
| `adaptive-send` intervention | the adaptive send did not act on any paced loopback stream (`adaptive_send_applied: 0`) | not observable on loopback; needs real links |

## Resource results (lab, loopback)

Measured on the official AMD64 binary `811769de…` with the project's own tools. Raw values and method: [evidence/rc12-resource-baseline.json](evidence/rc12-resource-baseline.json). The CPU of a process is read from its per-process CPU clock, which is the counter `getrusage` reports. The path is sender, edge (one mTLS record layer), gateway, sink, all on one host. Nothing in this section is WAN evidence, a soak or a capacity claim.

### Idle: ten controller processes for ten minutes

One edge with four country groups and nine gateways, one probe per second. 61 samples over 600 s.

| Process | CPU, percent of one core | RSS p50 | RSS peak | Threads |
|---|---|---|---|---|
| Edge | 0.37 | 16.1 MiB | 16.7 MiB | 17 |
| Gateway, each of the nine | 0.03 | 13.1 to 13.5 MiB | 14.3 MiB at most | 8 to 13 |

- RSS was not flat in the window: each gateway went from about 11.0 MiB to about 13.6 MiB and the edge from 15.6 MiB to 16.6 MiB in ten minutes. Ten minutes cannot separate a bounded history buffer from a leak. A longer observation was started after this record; its result is recorded separately once it exists.
- The controller's own telemetry agrees: CPU p50 0.33, p95 0.53, max 0.58 percent of one core; RSS p50 16.1, max 16.9 MiB. The host was 0.49 percent busy across twelve CPUs, with no steal.
- Peak RSS of all ten processes together: 140 MiB.
- The official recorder wrote all 121 rows and still returned `telemetry_complete: false` with coverage 0.926: nine rows carried a wall timestamp earlier than the row before them, because the host wall clock stepped backwards (see the host notes below). The recorder refused to call such a capture complete. That is the right behaviour on an unreliable clock. The process epoch did not change.

### Under load: paced loopback, 30 s per point

Controller CPU is edge plus gateway. Every point below met its rate target and verified the payload checksum.

| Mode | Requested | Streams | Payload | Controller CPU | Percent of one core | CPU per MiB | Edge peak RSS | Gateway peak RSS |
|---|---|---|---|---|---|---|---|---|
| kernel | 300 Mbps | 4 | 297.8 Mbps | 4.22 s | 14.0 | 3.94 ms | 15.0 MiB | 13.9 MiB |
| adaptive | 300 Mbps | 4 | 298.1 Mbps | 4.25 s | 14.1 | 3.96 ms | 14.5 MiB | 13.8 MiB |
| kernel | 600 Mbps | 4 | 593.6 Mbps | 8.40 s | 27.7 | 3.91 ms | 14.2 MiB | 13.8 MiB |
| adaptive | 600 Mbps | 4 | 593.7 Mbps | 8.25 s | 27.2 | 3.85 ms | 14.3 MiB | 13.9 MiB |
| kernel | 1000 Mbps | 4 | 985.7 Mbps | 13.05 s | 42.9 | 3.65 ms | 14.4 MiB | 14.1 MiB |
| adaptive | 1000 Mbps | 4 | 985.9 Mbps | 13.15 s | 43.2 | 3.68 ms | 14.6 MiB | 13.8 MiB |
| kernel | 300 Mbps | 16 | 299.4 Mbps | 3.36 s | 11.2 | 3.13 ms | 14.7 MiB | 15.1 MiB |
| adaptive | 300 Mbps | 16 | 299.4 Mbps | 3.50 to 3.52 s | 11.7 | 3.27 ms | 15.3 MiB at most | 15.1 MiB at most |

- Edge and gateway take equal shares (at 1000 Mbps, 4 streams: edge 6.45 s, gateway 6.59 s).
- An independent tick counter agreed with the receipt field `process_cpu_seconds` within 1.5 percent on the seven paced points of the main run.
- Host: 2.4 to 6.9 percent busy across twelve CPUs, including the Python generator and its checksums; no steal. Host TCP socket memory stayed at or below 4.2 MiB.
- Unpaced short run, 2 streams of 128 MiB, 0.19 s: kernel 10.80 Gbit/s, adaptive 11.21 Gbit/s.
- Reading: the two Go processes together need 3.1 to 4.0 CPU milliseconds per MiB of payload, which is 14, 28 and 43 percent of one core at 300, 600 and 1000 Mbps on this desktop CPU. A shared VPS core is slower, and the kernel work of a real NIC is not included, so these numbers are a floor for the Go processes only.

### Failures and limits of this measurement

- The adaptive 300 Mbps 16-stream point **failed once** in the main run: `RuntimeError: local route not ready` inside the 10 s readiness window of the benchmark, while the host wall clock stepped six times. Three re-runs of the unchanged command passed (299.4 Mbps over 30.06 s), and twelve further start-ups of the same topology became active within 0.052 s. The cause is not established; the association with the clock steps is temporal only (KNOWN-ISSUES item 12).
- In the three 4-stream adaptive points the receipt shows `adaptive_send_applied: 0, adaptive_send_skipped: 4`. The adaptive send did not act on loopback, so the two buffer modes are not distinguishable here and the table above is not an A/B result. E-01 stays blocked on real staging.
- The `utime` and `stime` fields of `/proc/<pid>/stat`, which `benchmark.py` reads, were seen in two preliminary runs to grow in whole-second steps for idle processes: 35 to 39 percent of one core for the edge, against 0.3 percent from the tick counter, the controller's own `getrusage` figure and the host total. In the recorded run both sources agreed. Read any CPU number from this host with the tick counter beside it (KNOWN-ISSUES item 11).
- Not measured: throughput on a WAN link, latency, jitter, loss, CPU steal on a shared VPS, memory growth over days.

### Host notes

- The wall clock of the lab host stepped 91 times during the fifteen-minute run, mostly 9.5 s forward and back within a quarter of a second. Two time authorities apply to it: the Windows host clock that WSL applies, and `systemd-timesyncd`. Monotonic time is unaffected: over 120 s it advanced within 0.04 percent of the Windows host clock. The wall clock and the host clock advanced by the same amount over the whole run (903.925 s against 903.926 s).
