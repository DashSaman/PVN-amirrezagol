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
| `buffer-ab`, `paced-load` (300, 600, 1000 Mbps) | not run; only a short loopback benchmark was taken | pending |

## Resource results

| Metric | Result |
|---|---|
| Controller RSS under load | not measured in this cycle |
| CPU under load, CPU steal | not measured in this cycle |
| Throughput at 300, 600 and 1000 Mbps | not measured; needs real staging |
| P50, P95 and P99 latency, jitter, loss | not measured; needs real staging |
| Idle memory of the controller | not measured in this cycle |
