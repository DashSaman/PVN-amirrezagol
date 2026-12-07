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
