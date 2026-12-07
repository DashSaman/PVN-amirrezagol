# Research and roadmap

Public projects reviewed for architectural ideas: [FRP](https://github.com/fatedier/frp), [Rathole](https://github.com/rathole-org/rathole), [Headscale](https://github.com/juanfont/headscale), [Tailscale](https://github.com/tailscale/tailscale), [NetBird](https://github.com/netbirdio/netbird), [Xray-core](https://github.com/XTLS/Xray-core), [sing-box](https://github.com/SagerNet/sing-box), [QUIC-Go](https://github.com/quic-go/quic-go), [Chisel](https://github.com/jpillora/chisel), [ZeroTier](https://github.com/zerotier/ZeroTierOne) and [cloudflared](https://github.com/cloudflare/cloudflared). References are research links, not claims that their code has been incorporated. Review upstream licenses before any reuse.

## Priorities

1. Verify native kernel data-plane behavior and complete real-node TCP/UDP integration tests.
2. Evaluate queue management and resource overhead under sustained load; retain existing settings unless measured improvement and rollback are established.
3. Validate safe lifecycle and explicit capabilities for external engines. Complete browser testing and durable operational monitoring.
4. Evaluate coordinated MTU/MSS changes using verified evidence from both ends; current paired-MTU utility only recommends values.
5. Research connection preservation and aggregate capacity. Multiple logical tunnels do not guarantee physical diversity. MPTCP applies to compatible TCP endpoints, not arbitrary UDP. Native QUIC and single-flow aggregation are unfinished research candidates, not required runtime dependencies.
6. Run a 72-hour canary on representative hardware before production acceptance.

Performance, stability, and low resource use are higher priorities than adding protocols or increasing version numbers. Any change must have measurable benefits and documented limitations.

## v0.10.0 progress and remaining gates

Implemented bounded Netlink-assisted route audit, validated previous-policy recovery, standalone read-only agent, bounded graceful TCP shutdown, opt-in Telegram warnings and optional native MPTCP negotiation checks. Local standalone service control and A/B acceptance gate are available for staging only. Complete remote engine lifecycle (including T6), coordinated live MTU/MSS/qdisc changes, full WireGuard/Xray UDP verification, actual multi-subflow bandwidth aggregation, independent QUIC and 72/168-hour real-node testing remain unverified or unfinished. The Go module proxy was unreachable for QUIC dependency acquisition. No automatic production network tuning is enabled.

## Integrated v0.16.0-preview.1

Telemetry profiles, reusable UDP probe HMAC, partial quality score, admission rejection telemetry, read-only AutoTune capability inventory, repeated A/B gate and verified binary staging implemented. This does not close all milestones. Commercial readiness is blocked on actual encrypted data-plane and Xray UDP, live browser, real-node lifecycle, paired MTU/MSS and qdisc A/B, WAN throughput and recovery, hard-failure session continuity, independent security review and 168h soak. QUIC dependency inaccessible. No automatic live network tuning.

## v0.16.0-preview.2

Persistent authenticated probe sessions, unlocked route I/O with pending verification, PSI/conntrack diagnostics, fuzzing and continuous TCP staging runner implemented. Next: native Netlink route I/O and scoped privilege separation, safe startup isolation, additional chaos tests, supported Go and vulnerability checks, signing, production evidence. No automatic live network changes.

## v1.0.0-rc.1-candidate

Native effective-route lookup, cooperative ownership locks, optional offline per-group configuration, signature-verifying staging and lightweight NOC filters are implemented and locally tested. Candidate approval remains blocked; full privilege separation, native enumeration/mutation, real network and upgrade tests, supported build and independent security/signatures remain mandatory. No production changes.

## RC.2 candidate

Opt-in native route mutation and startup quarantine, stricter ownership, non-executing binary staging, artifact-bound evidence declarations, logical topology and lightweight soak recorder implemented. Do not deploy before supported toolchain, security review, official signatures and staging validation. Native enumeration, process privilege separation, real queue/MTU and WAN tests, engine lifecycle, fleet RBAC/audit and optional QUIC/multipath remain open.

## RC.3

Native ownership enumeration, observer recovery, staggered probes, optional independent keys and device verification, per-route TCP quotas, fleet and bounded central observation history, offline SmartPath implemented. Remaining priorities: supported Go and independent security/signoff, isolated real WireGuard/Xray tests, privilege separation, direct forwarding, capacity and queue A/B, live paired changes and long soak. No global automatic tuning.

## RC.4

Signed staging transaction and recovery, central bounded persistent health history and repeated matched performance gate implemented. Operational restart/rollback, official signing, supported toolchain and real network evidence still pending. No new forwarding-engine changes.

## RC.5 progress

Optional headless controller and separate unprivileged read-only observer, guarded standalone staging engine lifecycle and bounded outbound TCP buffer A/B knob implemented. Remaining: actual deployment and privilege tests with real kernel forwarding, direct Xray native data path, live bilateral and capacity-aware control, coordinated MTU/MSS and queue evidence, full engine lifecycle, optional transport modules, independent security and real-node validation. No live optimization applied.

## RC.6 progress

Passive conflict and headroom inventory, prepare-before-guard startup, optional partial quarantine recovery, guarded low-rate test runner, offline canary and reciprocal fresh MTU report validation implemented. No active tests on loaded customer servers. Do not treat unknown capacity or a passive preflight as deployment approval. All remaining real-node, transport and commercial gates stay open.

## RC.7 progress

Bounded passive shadow review, actual-config resource coverage, reciprocal offline peer checks, improved test-process shutdown, and supported compiler metadata gate implemented. Production remains blocked; no additional data-plane feature activated or approved.

## RC.8 progress

Scoped read-only central RBAC and bounded audit, reduced edge probe scheduling overhead, disposable veth MTU/queue and rollback lab implemented. Native direct forwarding and real network optimization/acceptance remain open.

## RC.9 progress

Process-local shared endpoint admission, optional per-flow measured RTT send sizing, offline native-mark direct-Xray plan and disposable marked-socket test implemented. No live bandwidth-aware switching or direct Xray production approval.

## RC.10 progress

Accurate edge probe completion timestamps and stale-selection rejection, native lab timeout isolation, matched synthetic queue A/B harness. Remaining network and commercial gates stay open.
