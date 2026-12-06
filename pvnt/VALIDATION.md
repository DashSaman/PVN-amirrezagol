# Validation and acceptance criteria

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
