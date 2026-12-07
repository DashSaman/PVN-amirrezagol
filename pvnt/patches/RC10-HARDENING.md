# PVNT next-candidate hardening overlay

Not a new tagged release or commercial approval. Original RC.10 bundle unchanged. Base source commit: `2100376057bcdba54a5d324fa3fd3f2d370b0565`. Apply existing `rc10-wireguard-stdin.patch` and this compressed source diff to the verified extracted tree. Gzip SHA-256 `664f7ab813a9340d7380b4ff09d9102f55497915fd3e92b1e4c40df0231ffa43`; decompressed patch SHA-256 `36ec5c194727afec8f0877a919e70d3d01d13ef71b11a06bce7119b048b4d46a`. Source version constant unchanged; patched outputs must be distinguished by their patch and artifact hashes.

## Completed and tested locally
- End-to-end setup deadline includes TLS negotiation and gateway reply; health probes honor parent cancellation through SOCKS I/O. Tests exercise actual local sockets and cancellation with a configured 30-second timeout, returning within a one-second test bound.
- Opt-in adaptive send request budget is process-wide (32 MiB sum of doubled requested socket limits, not actual allocated memory or a global kernel memory limit). Atomic accounting, release on socket closure, fallback to existing kernel defaults when budget is exhausted. No continuous tuning or new background workers.
- SmartPath offline review rejects stale/future/missing measurement timestamps (5-minute freshness window), mismatched workload IDs, resource regressions even when active path is ineligible, absent verified resource baseline, and oversized reports. Does not autonomously switch routes or measure available bandwidth.
- Integrated previously verified WireGuard lab stdin patch.
- Local Go 1.23.2: 101 passing top-level tests, three fuzz seed suites, seven privileged tests skipped; Go race and vet passed. 161 Python tests across 27 suites passed (long test rerun with adequate timeout). Actual local mTLS integration and shared admission/overflow/stream retention passed. Local amd64 diagnostic build available; no fresh local arm64 result. No production service modified.

## Review and blockers
New code requires a fresh supported-Go reviewed build and scan; do not carry the existing 7/22 RC.10 gate to a modified candidate. Independent CI review branch starts three jobs. SmartPath remains offline; real WAN, throughput, continuous adaptive buffering, UDP batching, bilateral MSS, engine lifecycle, QUIC/MPTCP and session continuity, live browser, security/signatures, rollback and 168-hour real soak remain open. No production deployment or approval.

## Follow-up verification and acceptance-tool fixes

CI run [47941782588](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/47941782588) completed all three jobs successfully for the previous two-overlay snapshot. Independently downloaded receipts: Go 1.27.4, 101 top-level Go tests under race detector plus three fuzz seed suites, 161 Python tests, amd64/arm64 builds and no reported vulnerabilities. Both binary SHA-256 values independently matched: amd64 `22d52eb5ac7bda166d732a4982f61eda7289bd2c3b3f2a39d66943ebef4f584e`, arm64 `f51008ba8f64cb959f2cff83655136210e59fda02ee4b3bbc72a0f57f8b5d222`. Local actual mTLS, country isolation, failover for new connections, scoped central access, audit and admission tests passed. Existing stream is explicitly **not** migrated on hard crash. Build metadata had vcs.modified=true; these are overlay builds, not a clean tagged release.

New third overlay `rc10-soak-performance.patch.gz`: decompressed SHA-256 `81d7a19ed0a5a54bdccc378da015cf84076721eca54f94db5ec34c7c742597d3`. Fixes the recorder resuming catch-up bursts after a slow sample; rejects out-of-window and late-start evidence. Performance gate now also rejects candidate loss >0.1% and host CPU >85%, matching existing SmartPath conservative staging thresholds even if the baseline is equally bad. Four new regression tests, all 17 relevant tests passed locally. No new runtime service. CI now commits the verified overlays in a disposable clone for reproducible clean source metadata and runs a separate live loopback browser/policy rollback test; no fresh CI result yet. Browser is a lab, not a real staging criterion. No production modification, no official signing, no real WAN or 168-hour result.

## Evidence identity hardening

The earlier browser job failed during dependency setup, before UI tests ran: Playwright 1.57.0 does not support Ubuntu 26.04. Only the browser job is pinned to ubuntu-24.04; no product behavior was changed for this issue.

New overlay rc10-evidence-identity.patch.gz, decompressed SHA-256 a906fd93a9c72d42baf8216a233622e6d3fc5d02ad883a729d894ce48ffb753a, requires clean Git build metadata and the same source revision across reviewed architecture binaries. Paired MTU evidence rejects non-boolean completion flags, non-integer attempt counts and non-finite/non-numeric loss. Local 14 release-gate and 6 paired-MTU tests passed. No actual staging MTU or MSS transaction has been performed. No production modification; fresh CI required.

## CSP-compatible browser and performance comparison

Run 47943168519 installed Playwright on Ubuntu 24.04 but a string-based wait_for_function failed under the actual CSP (unsafe-eval prohibited). Replaced the live browser harness with locator assertions, checks for unchanged CSP, unauthorized write rejection, policy persistence and rollback, desktop/mobile layout. No product CSP or authorization weakening. Local Python compilation passed; local Chromium navigation was blocked by the environment (ERR_BLOCKED_BY_ADMINISTRATOR). The new live browser CI result is not yet known.

The separate acceptance-compare helper now requires absolute candidate packet loss <=0.1% and host CPU <=85% in addition to relative comparisons. Six acceptance-compare and seven performance-gate local tests passed. These are conservative staging thresholds, not verified real WAN performance. No production modification.

## Runtime setup deadlines and dial freshness

Gateway handshake, request and backend dial now share one absolute setup deadline. Failure to set/clear deadlines fails closed. New edge connections prefer fresh healthy paths within the existing cached ranking, retaining stale/degraded paths only as connection-tested fallback after fresh paths. Stale health observations are reported unknown, not healthy; established sessions and kernel routing are untouched. Two new regression tests. Local full race run: 103 top-level Go tests passed, seven privileged tests skipped, three fuzz seed suites passed; vet and real mTLS integration passed, including failover/recovery, country isolation, graceful drain, auth rejection and new connections after gateway crash. Hard-crash existing session migration remains unsupported. Local compiler Go 1.23.2; fresh reviewed build required.

Added optional strict MPTCP integration job: it requests MPTCP on gateway and edge and fails if actual negotiated socket counters are absent or TCP fallback/unknown occurs on either group. Loopback only; not a multipath/subflow/aggregation/session-continuity test. Local kernel exposes no MPTCP sysctl, so the new strict variant is not locally validated. No sysctl or production server changes. All new changes remain review-branch candidates.

## Two-link MPTCP acceptance and lifecycle lock hardening

Run [47944577846](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/47944577846) completed all five jobs successfully. MPTCP actually negotiated on both loopback mTLS route groups; CI also explicitly showed hard-crash new connections use backup while a broken established stream is not migrated. No multi-link or WAN result was claimed.

New overlay rc10-mptcp-engine.patch.gz, raw SHA-256 5868007b0201e74966837dd8b0b0b6fe4cdee3aa9b24b19a32c929a367885fd1. Adds an isolated two-veth MPTCP experiment: require actual two subflows, send random verified payload, disable primary lab link, send new payload on the same socket, restore link and repeat. Local three helper tests passed, namespace execution blocked by local permission. Independent CI job is required; no product TLS-session continuity, aggregation or WAN claim.

Engine lifecycle staging guard now opens the private directory once and uses a directory-relative no-follow lock, rejects hardlinked locks and invalid unit names. Nine local tests passed, including three new negative regressions. No external service started/stopped, no remote T6 or WaterWall deployment or full lifecycle proof. No production modification.

## Device-scoped MPTCP parsing and route MSS experiment

Run 47945926950 failed the two-link test before link interruption: ss showed both intended TCP subflows but appended %mpl2 to the second local IPv4 address, which the parser did not normalize. The new rc10-mptcp-mss.patch normalizes only valid IPv4 address fields and filters the exact synthetic peer port. Four local helper tests passed, including the scoped address regression and unrelated port rejection. This does not yet prove continuity after link interruption.

The same patch extends the existing isolated link lab with bilateral route advmss=1200, actual TCP_MAXSEG readback, TCP/UDP payload verification, route restoration and a fresh connection after rollback. Python compilation passed locally. Privileged execution is reserved for a disposable CI runner; this is not a production firewall MSS clamp or actual WAN transaction. No customer server changes. New CI result pending.

## Raw two-link and bilateral route MSS receipts; actual product continuity experiment

Run 47946376935: the two-link raw MPTCP and paired route MTU/MSS jobs passed. The former verified both subflows and random payload before primary interruption, after interruption on the same socket, and after restoration. The latter measured TCP_MAXSEG 1328 -> 1188 -> 1328 with rollback and TCP/UDP integrity. These are isolated synthetic links; not WAN, not gateway process migration or a firewall clamp.

New overlay rc10-mptcp-mtls.patch.gz, raw SHA-256 31a4a89d74dddcad079dc6b4dda701bd97c952b3e635642d2153be9725e01f93. Adds a product-level experiment using freshly issued local PKI, actual PVNT edge and gateway, single configured endpoint and actual mTLS application payload across the two veth links. Checks exactly one opened application stream, one live connection, one negotiated MPTCP socket and no fallback/failure; uses the same application socket across link loss. Local Python compilation and five helper tests passed, including counter rejection; actual local mTLS smoke passed without MPTCP. Privileged product experiment is a new CI job, not yet validated. No production modification; no new persistent runtime services.

## Traffic-driven optional send-buffer growth

Run 47947069806: actual PVNT Edge/Gateway mTLS application payload preserved over the same connection after primary MPTCP link interruption in a disposable two-link experiment. Both subflows observed, actual negotiation verified; post-interruption transfer took 0.661 s (not a general failover-time measurement). This is not gateway process migration or WAN acceptance.

New overlay rc10-adaptive-growth.patch.gz, raw SHA-256 67df15973ee5ebf20d3dbd102074019d710b19c2222d33d67093e2fc42b9bdb9. Optional endpoint adaptive_send_recheck=true requires configured adaptive_send_mbps and adaptive_send_max_kib. Default false. After a successful initial buffer request, a single existing relay writer can grow the request based on TCP_INFO smoothed RTT, with at least 1 MiB written and at least five seconds between sampling, >=25% growth and >=32 KiB doubled-request increment, existing per-endpoint cap and shared 32 MiB sum of doubled requested socket limits. No shrink, no new goroutines/timers, no global sysctl, no change to default data plane. Failed growth releases the extra reservation; connection close releases final reservation. Telemetry adaptive_send_grown. This is target-rate-based growth, not measured available bandwidth, and cannot restore kernel autotuning on an already modified socket. It is not a demonstrated performance improvement. Wrapper overhead and possible latency/CPU regressions require matched staging A/B before enabling. Existing MPTCP incompatibility maintained.

Three new local Go tests: option validation, cadence/budget/failure/no shrink, actual TCP socket option growth and payload half-close with injected RTT. Local full race suite and vet passed, and real mTLS admission test with option enabled passed. 113 named tests discovered (not a claim all executed; privileged tests may skip). Local Go 1.23.2 diagnostic only; fresh reviewed CI required. No production modification.

## Kernel probe freshness and matched CAKE queue comparison

New overlay rc10-kernel-queue.patch.gz, raw SHA-256 9f388427f90e32dd4bea4bb8fd146c1ee0f648bc6ea9c982c673af1505cfe57a. Kernel route controller now retains per-probe completion timestamps instead of falsely refreshing early results at end of a delayed round, and uses the existing capped freshness rule (min(3*interval,30 seconds)). Old samples cannot qualify for a new path selection. Existing down/recovery thresholds remain; no additional probes, new workers, or customer data-plane change. Longer standby cadence can legitimately be marked unknown between measurements. Seven targeted Go tests, full local race suite, and vet passed.

Queue lab now optionally compares FQ-CoDel versus CAKE under the same isolated HTB 20 Mbps setup with three alternating matched pairs. All six workload runs must have valid payload integrity. Per-pair synthetic recommendation rejects throughput regression >5%, loss >0.1% or >0.01 percentage-point increase, and material P95/P99 regression. It reports rejection rather than claiming production readiness. Four local Python tests passed, including actual loopback payload and negative comparison cases. CAKE network execution is not locally validated; new independent CI job required. No claim about CPU/RSS/disk, real WAN, capacity-aware automatic routing or userspace UDP batching. No customer server modification.
