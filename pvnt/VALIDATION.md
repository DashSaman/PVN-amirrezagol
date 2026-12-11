# Validation and acceptance criteria

**RC.13, 2026-12-11:** this repository delivers the source of `1.0.0-rc.13` now (integrated revision `633beb9b303b7dfdb18c8dc4be8f26873f29f157`). The text below still describes RC.12; the commit that binds the RC.13 evidence to its CI run replaces it.

## Archived local evidence

v0.8.0: 31 passing Go tests; privileged namespace test skipped. Go race and vet checks, local TCP/mTLS integration, four paired-MTU tests and three service-inventory tests were recorded. Local integration covered payload integrity, half-close, country isolation, failover/recovery, authenticated runtime policy and certificate/service rejection. Both Linux architectures were built in the archived package. These are historical local reports, not a fresh CI run on this repository.

v0.7.0: recorded local loopback transfer of 512 MiB over four concurrent streams, about 11.075 Gbps, SHA-256 verified. This is not a WAN or shared-vCPU result. Ranking and P95 microbenchmarks and adaptive probe counts showed improvement in their specific workloads.

v0.6.0: history API fixture decreased from 95,702 to 427 bytes for one new sample; this does not represent savings in user traffic.

## Real-node acceptance targets (not achieved claims)

| Metric | Target |
|---|---|
| Controller resident memory | 5–20 MiB in normal operation |
| Idle controller CPU | below 1% of one core, measured consistently |
| Continuous aggregate payload throughput | 300–1000 Mbps where infrastructure permits |
| Additional controller processing latency | under 1 ms where applicable |
| Stability test | 72 hours with bounded memory and no uncontrolled restarts |

Measure bidirectional throughput, concurrent connection churn, p50/p95/p99 RTT, loss, jitter, host and process CPU/RAM, kernel memory, CPU steal, queue drops and recovery behavior. Use comparable workloads and encrypted data planes. Establish baselines, canary deployment, explicit rollback and separate test reports for each architecture and region. No production service should be migrated before validation.

## v0.10.0 local evidence

48 passing Go tests under the race detector; two privileged tests additionally run in a disposable user/network namespace (route test on loopback because dummy devices unavailable; real Netlink event received). Go vet and Linux amd64/arm64 builds passed. Local TCP/mTLS integration includes controlled shutdown drain with an existing stream, failover/recovery and country isolation. 22 Python tests passed (including mocked external-service lifecycle and A/B gate). Agent-to-central local HTTP integration passed; a short idle sample measured 6.746 MiB RSS and 0.120% of one core averaged over two five-second intervals after initial sample. Not a WAN, full controller, or Hetzner load benchmark. MPTCP test used TCP fallback; no aggregation demonstrated. Offline Chromium fixture including rollback UI passed; direct HTTP browser navigation blocked. Telegram transport tested against a mock; no messages to a real chat. No live server was modified.

## v0.16.0-preview.1

52 Go tests under race detector passed; two privileged namespace tests passed separately (loopback only for route test; real Netlink events). 40 Python tests passed. Linux builds, go vet, local TCP/mTLS integration, local agent-central, offline Chromium fixture and verified binary staging passed. Release evidence gate remains blocked (5/19 checks with evidence present). All resource results are local and do not establish WAN/Hetzner performance.

## v0.16.0-preview.2

57 Go tests under race detector, 44 Python tests, two isolated namespace tests, 58,292 fuzz executions, vet, Linux builds, TCP/mTLS integration and offline browser fixture passed. Route namespace test is loopback-only. No real iperf3 run, WAN, supported Go rebuild or security approval. Commercial gate remains blocked: 5/19 evidence present.

## v1.0.0-rc.1-candidate

62 passing top-level Go tests/fuzz seed suites, 3 separate isolated namespace tests, 53 Python tests, 55,706 fuzz executions, vet, both Linux builds, TCP/mTLS crash/recovery and offline UI passed locally. Benchmark native effective lookup 5,937 ns/op vs 1,305,873 ns/op for ip+JSON on isolated loopback. Gate 6/22 evidence present, 16 blocked; Go 1.23.2 unsupported, signed-stage tests used disposable keys only, no live VPS evidence or formal release signature.

## RC.2 candidate

70 passing Go top-level tests under race detector, 62 Python unit tests, four isolated namespace tests, go vet, Linux amd64/arm64 builds, local TCP/mTLS integration, offline UI fixture and 15-second local telemetry smoke test passed. Native mutation tested only on loopback. ARM64 runtime and real VPS not tested. Gate remains blocked: 6/22 local evidence criteria, 16 pending.

## RC.3 local results

79 Go tests/suites under race detector, 71 Python unit tests, 5 namespace tests, 34,032 fuzz executions, vet, two architecture builds, local TCP/mTLS/crash/quota tests, fleet and offline browser fixture passed. 512 MiB local integrity test 9.964 Gbit/s; idle agent 6.832 MiB and 0.04517% of one core over two short sample intervals. Gate blocked 6/22; no real WAN, supported Go rebuild, independent security approval or soak.

## RC.4

79 Go tests under Race Detector, 90 Python unit tests, five isolated namespace tests, vet, Linux builds and local TCP/mTLS integration passed. Actual staging switch and rollback with ephemeral Ed25519 key passed. Offline browser passed; live HTTP blocked. Commercial gate 6/22 evidence present; no operational restart, real-WAN, official signature or production signoff.

## RC.5 local evidence

82 Go tests and three fuzz seed suites under race detector, 98 Python tests, five isolated namespace tests, Go vet, Linux builds and local TCP/mTLS integration passed. Actual separate UID observer with CapEff=0 and controller-only secret denied; local live HTTP and read-only rejection passed. Actual TCP socket buffer readback passed. No live browser, systemd engine transition, production WireGuard or WAN claims. Commercial evidence gate blocked at 6/22.

## RC.6 local evidence

87 Go tests with race detector, three fuzz seed suites, 119 Python tests, six isolated namespace tests, Go vet, local TCP/mTLS, JS syntax and Linux builds passed. Actual isolated occupied-UDP startup preserves unicast route. Local passive preflight blocked on unknown capacity. No actual WireGuard, Xray, netem or iperf3 run; Go upgrade failed DNS. Gate blocked at 6/22. No new UI or end-to-end resource benchmark.

## RC.7 local evidence

87 Go tests with race detector, three fuzz seed suites, 144 Python tests, six isolated namespace tests, vet, JS syntax, Linux builds and local TCP/mTLS integration passed. Actual SIGTERM cleanup with fixture process and established local port detection passed. Four generated offline peer configurations checked. Supported toolchain and scanner unavailable. Commercial evidence gate remains blocked at 6/22.

## RC.8 local evidence

92 Go tests, 144 Python tests, six isolated namespace tests, actual two-agent central access/audit integration, local TCP/mTLS, disposable veth TCP/UDP and MTU/queue rollback, vet and Linux builds passed. Local toolchain old; gate 6/22. RC.7 reviewed Go 1.27.4 artifact distinct. No real WAN, WG, Xray or security signoff.

## RC.9 local evidence

97 Go tests, 150 Python unit tests, six isolated namespace tests, actual shared quota mTLS and central access integrations, local TCP/mTLS, disposable link lab and direct SO_MARK route-guard test passed. Old local toolchain; gate 6/22. RC.8 reviewed Go 1.27.4 artifact distinct. Xray/WG optional test not run locally; no WAN or security approval.

## RC.10 local evidence

98 Go tests, three fuzz seed suites, 155 Python tests, six isolated namespace tests and actual cross-UID observer, local TCP/mTLS and endpoint/central integration, native SO_MARK test, vet and Linux builds passed. Local queue bottleneck blocked: HTB unavailable. RC.9 reviewed build succeeded but its native lab failed and WG skipped. RC.10 old local toolchain; gate 6/22. No WAN or production change.

## RC.10 independent CI evidence (2026-12-07 UTC)

[Run 47938105574](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/47938105574) on review branch at `e0c4f09a455b9b55b5f8d063cb8b2f10b730f12d` verified bundle SHA-256 `ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9` and source commit `2100376057bcdba54a5d324fa3fd3f2d370b0565`. Three of four jobs succeeded; overall run failed. Downloaded evidence independently inspected:

- Unsigned review artifact 16110594807: Go 1.27.4, race/vet, amd64/arm64 builds, local integration, scoped central access, shared endpoint admission and Python suites; govulncheck reported No vulnerabilities found. Both binary SHA-256 hashes independently recomputed and matched the receipt (amd64 `aa1967429165f3893f5e1a5150e71839fb2d508142a4ea82ba1db0face4fa05a`, arm64 `a962e86886647bde651184b2a23f27f2f41f37e5e83234b0e261750c97f31e13`). Not signed, not independent human security approval, not ARM64 runtime evidence.
- Native veth artifact 16113066387: actual Xray 26.11.9 local SOCKS-to-freedom marked TCP/UDP, country selection, unchanged unmarked main routing, no main fallback on marked route loss, empty-table guard, recovery and IPv6 unreachable rules passed. Unencrypted veth only; not WAN or WireGuard.
- Queue artifact 16111213801: three alternating 20 Mbps HTB A/B pairs, medians PFIFO vs FQ-CoDel P95 39.843 vs 1.923 ms, P99 41.007 vs 3.044 ms, payload 19.139 vs 19.126 Mbps, UDP probe loss 0% each; all six TCP integrity checks passed. Synthetic veth experiment, not evidence for live queue mutation or universal performance improvement. The receipt expressly says qualified_for_production=false.
- WireGuard artifact 16112462943: failed during first `wg set` before end-to-end traffic. Original lab captured but did not print subprocess stderr; root cause remains unconfirmed. Review-branch commit `35f1f434572ba96635702e0732a94219c932af77` adds explicit stderr, isolated standalone WireGuard configuration preflight, and verified source export. No production service was changed; no new run result is claimed here.

The published local commercial gate remains 6/22; the CI evidence must be formally mapped to complete gate criteria without treating partial or synthetic tests as commercial approval. No customer deployment, WAN validation, 168-hour soak, official signing or independent security approval has occurred.

## RC.10 WireGuard harness repair and acceptance recheck (2026-12-07 UTC)

[Review run 47939421737](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/47939421737) at review-branch commit `5ca85d05e05c8a52afdd688bfd497b3dc1fca693`: all six jobs succeeded. Earlier diagnostic run 47938903623 showed `fopen: Permission denied` even for standalone wg key-file configuration. The reviewed lab-only patch [rc10-wireguard-stdin.patch](patches/rc10-wireguard-stdin.patch) passes ephemeral private keys via stdin instead of temporary files; no security policy was disabled. Includes a regression test that checks key transport and peer namespace arguments. The original source bundle remains byte-for-byte unchanged; apply the patch only to the verified extracted RC.10 source.

- WireGuard artifact 16112373908 independently inspected: standalone configuration passed, actual handshake and bidirectional encrypted counters on both paths, Xray TCP/UDP marked outbound over WireGuard, route-loss no-main-fallback, other path and recovery, unchanged unmarked routing, empty table guard and IPv6 unreachable rules passed. Synthetic isolated network namespaces; no WAN or customer data.
- Paired-link artifact 16112423797 independently inspected: forced second-peer rejection and rollback, both peers MTU 1380 with DF boundary, TCP/UDP integrity, fq/fq_codel/cake application and restoration passed; IPv4 MSS 1340 calculated only, not clamped. No live bilateral transaction or production queue change.
- The original unmodified RC.10 reviewed binary artifact 16110594807 was independently inspected with go version -m; Go 1.27.4, both architectures, source revision 2100376057bcdba54a5d324fa3fd3f2d370b0565, vcs.modified=false, hashes match. Re-executed the original release-gate.py with those exact binaries and CI receipts: **7/22 evidence present, 15 blocked**, status blocked. Separate from archived local 6/22 and from the patched lab run; compiler evidence does not confer security approval. [Gate output](evidence/rc10-reviewed-gate.json). The synthetic WireGuard/Xray/queue/MTU results do not meet the real staging criterion. No gate was weakened.
- Local live Chromium navigation attempt failed with ERR_BLOCKED_BY_ADMINISTRATOR at loopback; browser gate remains open. No customer server or production service modified.

## RC.12 review cycle (2026-12-08)

[Run 48041465576](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48041465576) at `b31c9112794aee0387d260e076e1095a72a8c35a` passed 18 of 19 jobs; `systemd-lifecycle-fixture` failed with `RuntimeError: systemd not operational`. Root cause: the job started before the runner had finished booting, so `is-system-running` still reported `starting`. Running the fixture on a real systemd then exposed a product defect: the engine lifecycle guard refused every unit because systemd 255 prints an idle job as an empty value. Four read-only reviews of the whole source followed. The fixes are four verified overlays; the candidate was rebuilt with the unchanged reconstruction procedure and every check the lab host can run was repeated. Full numbers are in [TEST-RESULTS.md](TEST-RESULTS.md), the per-gate state in [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md).

- Candidate: integrated source revision `69a0fd7e21b3de3395596f4aa6f866b4ba0b375b`; Linux AMD64 `811769de60a7fe818ba0aa5394644631ca8f58c79fc83cd299aba85953ad9227`, Linux ARM64 `8807d5e61898efd0802e1fb08834353146e085cbaca25fb835ce340ca020ea58`; Go 1.27.4, `vcs.modified=false`; second reconstruction byte-identical.
- Lab host (WSL Ubuntu 24.04.5), not CI: race suite 127 top-level PASS, 0 FAIL, 0 data race; seven privileged regressions passed in fresh network namespaces; vet without output; govulncheck without findings; 32 Python suites passed; three fuzz targets ran 30 s each under the race detector without a crasher; loopback mTLS integration, endpoint admission, central access, capacity advice, paired MTU and MSS lab, queue and spare-capacity lab tests, the marked TCP and UDP path through the pinned Xray over veth, and the signed switch lab with two distinct real builds passed.
- Real systemd fixture: the full guarded lifecycle passed at the end of three fresh boots (state `starting` for the first 68 to 95 seconds) and on the settled host.
- Resource baseline of the official AMD64 binary on the lab host, loopback only. Idle with all routes up for 45 minutes: the edge used 1.11 percent of one core and peaked at 18.8 MiB RSS, each of nine gateways 0.12 to 0.14 percent and at most 15.1 MiB; gateway memory was flat from minute 5 to minute 55, edge memory rose with a falling slope while its thirty-minute sample ring filled. Paced mTLS at 300, 600 and 1000 Mbps cost the edge and the gateway together 14, 28 and 43 percent of one core (3.1 to 4.0 CPU milliseconds per MiB), with at most 15.3 MiB RSS per process. The two buffer modes are not distinguishable on loopback. One paced point failed once and passed three re-runs; a controlled experiment traced it to test certificates dated into the future by a wall clock step. Not WAN evidence, not a soak. [Resource evidence](evidence/rc12-resource-baseline.json), [idle observation](evidence/rc12-idle-observation.json), details in [TEST-RESULTS.md](TEST-RESULTS.md).
- Software bill of materials: one CycloneDX 1.6 document per target, generated with `cyclonedx-gomod v1.12.0` in the reconstructed source with the build constraints of the official build and validated against the official schema. One library component (the Go standard library of go1.27.4); neither official binary contains a third-party Go module. The Python tools import `playwright` in the two browser scripts and nothing else beyond the standard library. Made on the lab host: not signed, and CI has no step that regenerates it. [SBOM note](evidence/rc12-sbom.md).
- Not reproducible on the lab host and not verified in this cycle: the three MPTCP jobs (kernel without MPTCP), the CAKE queue comparison (qdisc not built in), the WireGuard path of the native-mark lab (no `wg`), the browser job, and the paced-load and buffer A/B CI jobs (the paced benchmark command itself was run on the lab host, see the previous point).
- The unmodified release gate returned blocked, **6 of 22**, on the local evidence of the new candidate; `supported_go_build` is refused because a build on the author's own host is not an independent review. The 15 unmet commercial gates are unchanged. [Gate output](evidence/rc12-local-gate.json). No threshold was changed. No customer server or production service was modified.
- 2026-12-09: the six commits were pushed to `pvnt-review-rc11-hardening` (HEAD `e16ea4cfd3b76fe559f0fbf74cefe2aa1dd34b18`). [Run 48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) passed 19 of 19 jobs with every test step run, including the repaired systemd fixture, the browser job, the WireGuard variant, the CAKE comparison, the paced loads and the three MPTCP jobs. The reviewed build of CI is byte-identical to the lab build. The unmodified gate on its evidence returned blocked, **7 of 22**: the six local criteria from the CI receipts and `supported_go_build` from the independent build, which is compiler evidence and not the security review. The other 15 are unchanged. [Gate output](evidence/rc12-reviewed-gate.json).
