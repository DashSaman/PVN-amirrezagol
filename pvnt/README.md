# PVNetwork Tunnel (PVNT)

**Engineering preview.** Current review candidate: `1.0.0-rc.14` (CI 29/29 green on run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505); commercial gate 7/22 blocked on owner signing, independent human review, and real WAN staging; not production ready; no signed release is published yet). Latest archived version in the table below: v1.0.0-rc.10-candidate (approval blocked).

Independent project documentation, separate from the existing PVNetwork client. This directory contains public documentation and a downloadable Git source history bundle. Original ZIP archives and binaries are separately retained. Bundle refs are not GitHub Release or tag refs.

## Current candidate (RC.14 — `1.0.0-rc.14`)

The candidate is delivered as four RC.14 overlays by area (`rc14-a-controller`, `rc14-b-manager-installer`, `rc14-c-tools-labs`, `rc14-d-documents`) applied after the RC.13 overlays on the unchanged base bundle (`ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`) by `ci/reconstruct-reviewed-source.sh`. The integrated source revision is `6810cdc21d86ac417a8a90ca547af7327f2be5ea` (development commit `5e62611305753414354244bb1394245e1e6d16c1`), source tree `e9c58722fb4e057ddceff9bd9e2bbfac173bd168` ("TREES MATCH", 2026-12-14). All four Linux binaries (`pvnt-linux-amd64`, `pvnt-linux-arm64`, `pvnt-quic-linux-amd64`, `pvnt-quic-linux-arm64`) are verified byte-identical between GitHub Actions run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505) (29 of 29 jobs green) and local clean Linux builds.

RC.14 adds on top of RC.13: Easy Installer (`pvnt-install.sh`) + 31-item bilingual (FA/EN) menu + role-based wizard + 3-mode uninstall; Native UDP relay + adaptive `recvmmsg`/`sendmmsg` UDP batching; optional Native QUIC module (`pvnt-quic`, `quic-go` v0.66.0) with signed `module_sha256` packaging and atomic manager refresh/rollback; Multipath (`best-path`, `active-standby`, `active-active`, weighted) + SmartPath (9 modes, hysteresis/cooldown, atomic apply/undo) + SmartBuffer/SmartQueue A/B lab; External Engine lifecycle adapters (WireGuard, AmneziaWG `amneziawg-go`, Xray, Hysteria2, TUIC, WaterWall, PaQet, strongSwan IPsec/IKEv2; honest Blocked dispositions for T6, PXCloud-Tunnel, XVAI); Web Panel three-role RBAC (`viewer`/`operator`/`admin`), complete durable audit (policy, pairing, cert rotation, drain), lock-free `/api/traffic` (`1s`/`5s`/`60s` rates), `/api/engines`, `/api/smartpath`; 15-code Telegram alert catalogue & wizard; bilateral MTU/MSS applier with automatic side-A rollback; X-UI/Xray UDP & Vision readiness checks; OpenVPN/VPN interface detection; RFC 2136 Dynamic DNS (`nsupdate`+`dig`); cert auto-renew systemd timer + renewal failure alert; gateway cert rotation (`POST /api/pairing/rotate`); all 12 RC.13 automated security review fixes; and §34 Final Commercial Lab Scenario (15/15 PASS).

Open limits: verified commercial acceptance is **7 of 22** (blocked on owner offline Ed25519 signing, independent human security review, and the 13 real-staging WAN / 168-hour soak gates). An unsigned staged RC.14 bundle is prepared for the owner's offline signing machine; no signed release is published yet.

## Goal

Minimize CPU and RAM overhead while maintaining high throughput, low latency, low jitter and reliable recovery. The target environment is Linux VPS nodes with two shared vCPUs and 4 GiB RAM. Target aggregate continuous traffic: 300–1000 Mbps, subject to network and host capacity.

## نسخه فارسی

هدف PVNT یک کنترل‌کننده سبک برای شبکه چندمقصدی است. انتقال داده تا حد ممکن به هسته لینوکس سپرده می‌شود؛ پنل و پایش نباید گلوگاه انتقال باشند. نسخه‌ها آزمایشی‌اند و ظرفیت یک گیگابیت پایدار روی VPS واقعی هنوز تأیید نشده است. حفظ مسیر سالم، جداسازی مقصدها و جلوگیری از تغییر مکرر مسیر از اصول پروژه هستند.

## Version archive

| Version | Focus | Local reconstructed commit (short) |
|---|---|---|
| [v0.1.0](versions/v0.1.0.md) | Initial TCP core | fda8014 |
| [v0.2.0](versions/v0.2.0.md) | Independent destination groups | c415979 |
| [v0.3.0](versions/v0.3.0.md) | Embedded management dashboard | 23d4c6c |
| [v0.4.0](versions/v0.4.0.md) | Kernel-first controller | b3f6557 |
| [v0.5.0](versions/v0.5.0.md) | Recovery and quality diagnostics | e2de43c |
| [v0.6.0](versions/v0.6.0.md) | Dashboard efficiency | fd8c9ee |
| [v0.7.0](versions/v0.7.0.md) | Adaptive monitoring | a42a0c8 |
| [v0.8.0](versions/v0.8.0.md) | Read-only diagnostics and archive readiness | 831a4a8 |
| [v0.9.0](versions/v0.9.0.md) | UltraLite NOC, read-only Doctor and bounded retry backoff | 2398e35 |
| [v0.10.0](versions/v0.10.0.md) | Netlink, policy recovery, read-only agent, optional MPTCP and alerts | 64d8841 |
| [v0.16.0-preview.1](versions/v0.16.0-preview.1.md) | Partial integrated pre-commercial preview, telemetry profiles and evidence gate | 690c1d6 |
| [v0.16.0-preview.2](versions/v0.16.0-preview.2.md) | Persistent probes, bounded diagnostics and long-run staging | 788a8cb |
| [v1.0.0-rc.1-candidate](versions/v1.0.0-rc.1-candidate.md) | Native route lookup, cooperative locks, signed staging and NOC filters | 2de4674 |
| [v1.0.0-rc.2-candidate](versions/v1.0.0-rc.2-candidate.md) | Optional native route mutation, quarantine, safe staging, topology and soak recorder | 1fcc52a |
| [v1.0.0-rc.3-candidate](versions/v1.0.0-rc.3-candidate.md) | Native ownership, independent probe keys, route quotas, fleet and heatmap | d90ec08 |
| [v1.0.0-rc.4-candidate](versions/v1.0.0-rc.4-candidate.md) | Signed staging transactions, bounded central history, performance comparison gate | 5343c64 |
| [v1.0.0-rc.5-candidate](versions/v1.0.0-rc.5-candidate.md) | Read-only isolated observer, guarded engine staging, TCP buffer A/B knob | 10de169 |
| [v1.0.0-rc.6-candidate](versions/v1.0.0-rc.6-candidate.md) | Passive preflight, safe startup preparation and guarded canary | 3b43252 |
| [v1.0.0-rc.7-candidate](versions/v1.0.0-rc.7-candidate.md) | Shadow review, reciprocal inventory, bounded test termination, compiler gate | 7152364 |
| [v1.0.0-rc.8-candidate](versions/v1.0.0-rc.8-candidate.md) | Scoped central access, bounded probes, isolated link lab | 90c3440 |
| [v1.0.0-rc.9-candidate](versions/v1.0.0-rc.9-candidate.md) | Shared endpoint admission, TCP send sizing and native-mark lab | c6007e4 |
| [v1.0.0-rc.10-candidate](versions/v1.0.0-rc.10-candidate.md) | Probe freshness, lab recovery and isolated queue comparison | 2100376 |

- [Architecture and requirements](ARCHITECTURE.md)
- [Validation and acceptance](VALIDATION.md)
- [Research and optimization roadmap](ROADMAP.md)
- [Archive checksums](SHA256SUMS)
- Current state (2026-12-14, RC.14 `1.0.0-rc.14` review cycle): [project status](PROJECT-STATUS.md), [acceptance matrix](ACCEPTANCE-MATRIX.md), [test results](TEST-RESULTS.md), [task backlog](TASKS.md), [known issues](KNOWN-ISSUES.md), [architecture decisions](ARCHITECTURE-DECISIONS.md), [release readiness](RELEASE-READINESS.md)

All hashes refer to separately retained ZIP files, not downloadable assets in this repository. No server credentials, private keys, live addresses or private deployment configurations are published here.

## Source publication status

[Download the Git source history bundle](source-history.bundle) containing all 22 archived version tags. Download the raw file and run `git clone -b main source-history.bundle pvnt-source`, then inspect `git tag` and checkout the desired tag. SHA-256: `ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`. ZIP archives and compiled binaries remain separate. Bundle refs are not independent GitHub Releases or tags. The reviewed source of RC.14 (`1.0.0-rc.14`) is reconstructed from this bundle by `ci/reconstruct-reviewed-source.sh` to the integrated revision `6810cdc21d86ac417a8a90ca547af7327f2be5ea` (CI run [49170929505](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/49170929505), 29/29 green). RC.14 is a controlled staging candidate (7/22 gates); no production signoff, and no signed GitHub Release is published yet.
