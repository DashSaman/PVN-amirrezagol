# Project status

Recorded 2026-12-14, at completion of the **RC.14 (`1.0.0-rc.14`)** software delivery cycle. All CI lines are bound to GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505) of 2026-12-14 (**29 of 29 jobs green**); evidence is bound under `evidence/rc14-*` (historical RC.13 and RC.12 records remain preserved under `evidence/rc13-*` and `evidence/rc12-*`).

## Where the project is

PVNetwork Tunnel (PVNT) is a zero-dependency Go controller (`pvnt.local/core`) with an embedded RBAC/audit/telemetry web dashboard, optional Native QUIC transport module (`pvnt.local/pvnt-quic`), central fleet server, read-only observer, kernel routing controller, Python stdlib manager (`pvnt-manager` with 31-item bilingual EN/FA menu, role wizard, Easy Installer `pvnt-install.sh`, gateway pairing & certificate rotation, external engine adapters, SmartPath, SmartBuffer/SmartQueue diagnostics, RFC 2136/Cloudflare/Manual DNS, cert auto-renew, 15-code Telegram alerts, backup/restore/doctor/repair/update/rollback/3-mode uninstall), and X-UI/Xray tooling.

All software deliverables of Brief 4 are implemented, locally verified, and CI-verified (**29/29 green**). Commercial acceptance remains **7 of 22 (blocked)** on non-software requirements: owner offline Ed25519 signing, independent human security review, and dedicated real-staging WAN + 168-hour soak hosts. Production ready: **NO**. No signed GitHub Release is published yet (an unsigned staged RC.14 bundle is prepared for the owner's offline signing key).

| Item | State |
|---|---|
| Branch | `pvnt-review-rc11-hardening` |
| Review commit for CI run | `86e2fbc696973fb16def22b29e8278a7d3fecf51` (plus RC.14 evidence-binding commit) |
| Development source commit | `5e62611305753414354244bb1394245e1e6d16c1` (branch `rc14`) |
| Integrated source revision | `6810cdc21d86ac417a8a90ca547af7327f2be5ea` (tree `e9c58722fb4e057ddceff9bd9e2bbfac173bd168`, "TREES MATCH") |
| Previous RC.13 revision | `e5d17a2acc209eb7b576508d92d5de9383a5a75a` (tree `2608b888…`, CI 48816286163, 27/27) |
| Base bundle | unchanged, SHA-256 `ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9` |
| Reproducible binaries (amd64 / arm64) | `pvnt`: `b99bab5c…` / `756b4910…`; `pvnt-quic`: `c908a183…` / `45cf0145…` — all 4 byte-identical between CI and local clean Linux build |
| CI of `1.0.0-rc.14` | GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505): **29 of 29 jobs green** (`conclusion: success`) |
| Commercial acceptance | **7 of 22 (blocked)** via unmodified `scripts/release-gate.py` ([evidence/rc14-reviewed-gate.json](evidence/rc14-reviewed-gate.json)) |
| Production ready | **no** (requires owner signing + independent human review + 13 real-staging gates + owner sign-off) |

## What RC.14 delivered

1. **Easy Installer, 31-Item Bilingual Menu, Role Wizard & 3-Mode Uninstall**: `pvnt-install.sh` (manifest/Ed25519/SHA-256 verified before execution), role-based wizard (`Iran Edge`, `Foreign Gateway`, `Central Management`, `Test / Laboratory`), 31-item EN/FA menu with pending invitations screen & cert rotation, safe 3-mode uninstall, `doctor` repair mapping, OpenVPN + VPN tunnel interface (`tun`/`tap`/`wg`/`awg`/`tailscale`) detection.
2. **Native UDP Relay, Adaptive UDP Batching & Xray/X-UI UDP**: SOCKS5 UDP ASSOCIATE + 15-point brief coverage (`NATIVE-UDP.md`), adaptive `recvmmsg`/`sendmmsg` batching (+52% burst throughput at 64 in-flight, 0 added latency at 1 in-flight), CI `xray-pvnt-udp` (43 checks with pinned Xray 26.11.9, VLESS/REALITY/Vision/UDP-443), and read-only `xui-plan.py` UDP/Vision readiness checks.
3. **Optional Native QUIC Module (`pvnt-quic`) & Atomic Manager Refresh**: separate zero-impact Go module (`quic/`, `quic-go` v0.66.0, 0 `govulncheck` vulns), signed `module_sha256` packaging + CycloneDX 1.6 SBOMs, `pvnt quic` lifecycle & menu, atomic `pvnt` + `pvnt-quic` + `/usr/local/lib/pvnt` update/rollback (`Q-24`), and 29th CI job `quic` (14-experiment lab green).
4. **Multipath, SmartPath, SmartBuffer/SmartQueue & Bilateral MTU/MSS**: per-route `best-path`/`active-standby`/`active-active` + weights (`MULTIPATH.md`, CI `mptcp-*` green + honest session-continuity evaluation), 9-mode SmartPath engine with hysteresis/cooldown & atomic `cfgchange` apply/undo (`SMARTPATH.md`), 300/600/1000 Mbps synthetic HTB queue A/B (`fq_codel`/`fq` pacing cut p95 RTT 63–75% vs `pfifo`, CI `queue-cake-comparison` green, `SMARTBUFFER-SMARTQUEUE.md`), and 2-phase bilateral MTU/MSS applier with automatic side-A rollback (`scripts/paired-mtu-apply.py`).
5. **External Engines Lifecycle Framework**: pinned-checksum adapters, hardened systemd units, and two-netns lab verification for **Hysteria2 v2.14.0**, **TUIC v2.2.0**, **WaterWall v1.6.3**, **PaQet v1.0.0-alpha.21**, **AmneziaWG `amneziawg-go` v3.1.20261116**, and **strongSwan IPsec/IKEv2 5.9.5** alongside **WireGuard** and **Xray**; honest Blocked dispositions for **T6**, **PXCloud-Tunnel**, and **XVAI** (`ENGINES.md`).
6. **Web Panel RBAC/Audit/Traffic/Engines & Telegram 15-Code Monitoring**: centralized `viewer`/`operator`/`admin` RBAC + `0600` `O_NOFOLLOW` `panel_tokens_file`, complete durable fsynced audit (`policy_set`, `policy_rollback`, `pairing_create`, `pairing_revoke`, `pairing_rotate`, `gateway_drain`), lock-free `/api/traffic` (`1s`/`5s`/`60s` rates), `/api/engines`, `/api/smartpath`, Playwright `browser` CI green (`PANEL.md`); 15 standardized Telegram alert codes across controller + manager, `0600` credential store, token redaction, dedup/cooldown/rate-limit, wizard (`ALERTS.md`).
7. **DNS, PKI, Security Fixes & §34 Final Lab**: `RFC2136Provider` (`nsupdate`+`dig`) alongside Manual & Cloudflare, cert auto-renew daily systemd timer + `CERT_RENEWAL_FAILED` alert hook, gateway cert rotation (`POST /api/pairing/rotate`), all 12 RC.13 automated security review findings fixed and regression-tested, Ubuntu 24.04 ARM64 officially declared in `detect.SUPPORT_TABLE`, `pvnt-manager version` aligned to `1.0.0-rc.14`, and §34 Final Commercial Lab (`scripts/final_scenario_lab.py`) **15/15 PASS** on the exact `6810cdc2` binary.

## Next executable steps (owner / external)

1. **Owner offline signing**: sign and pack the staged unsigned `1.0.0-rc.14` bundle (`rc14-staged/OWNER-SIGNING-INSTRUCTIONS.txt`) using the offline Ed25519 key and publish GitHub Pre-release tag `v1.0.0-rc.14`.
2. **Independent human security review**: appoint an independent reviewer for source revision `6810cdc21d86ac417a8a90ca547af7327f2be5ea` and binaries (Gate 17).
3. **Real staging & 168-hour soak**: run the 13 `real_staging` gates on dedicated non-customer Iran + foreign staging servers (Gates 9–16, 18–22) with owner authorization and traffic budget.
4. **Stable promotion**: only after **22 of 22** gates pass with real evidence and explicit owner sign-off.
