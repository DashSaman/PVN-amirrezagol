# PVNetwork Tunnel (PVNT)

**Engineering preview.** Current review candidate: `1.0.0-rc.13` (approval blocked, not production ready, no release is published). Latest archived version in the table below: v1.0.0-rc.10-candidate (approval blocked).

Independent project documentation, separate from the existing PVNetwork client. This directory contains public documentation and a downloadable Git source history bundle. Original ZIP archives and binaries are separately retained. Bundle refs are not GitHub Release or tag refs.

## Current candidate (RC.13)

The candidate is delivered as four overlays by area — the controller and its embedded panel, the manager and the bootstrap scripts, release tooling and laboratories and hardened tools, documents — applied after the RC.12 overlays on the unchanged base bundle (`ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`) by `ci/reconstruct-reviewed-source.sh`. The integrated source revision is `e5d17a2acc209eb7b576508d92d5de9383a5a75a`, the source tree `2608b8888a02f1f93dcc73e3771263d5fa07ab58`, proved equal to the development tree by tree identity ("TREES MATCH", 2026-12-11). The version label of the binary is `1.0.0-rc.13` (ADR-10: a release cannot exist without a name; a stable version is published only after 22 of 22 gates and the owner's approval). The overlay notes are in [patches/](patches/): [RC13-A-CONTROLLER.md](patches/RC13-A-CONTROLLER.md), [RC13-B-MANAGER-INSTALLER.md](patches/RC13-B-MANAGER-INSTALLER.md), [RC13-C-TOOLS-LABS.md](patches/RC13-C-TOOLS-LABS.md), [RC13-D-DOCUMENTS.md](patches/RC13-D-DOCUMENTS.md).

RC.13 adds: a release pipeline and bootstrap scripts that verify before anything runs; the manager `pvnt-manager` with install, update with automatic switch-back, rollback, backup, restore, doctor, repair, status, logs, restart, configuration sections, dashboard token, resources, a 20-item bilingual menu and gateway pairing; one-time, expiring, revocable pairing tokens; built-in SOCKS5 egress on the gateway, off by default; a durable policy audit; route failure categories; the real installation laboratory; X-UI plan/apply/verify/rollback with a real 3x-ui panel laboratory; hardened evidence readers.

Open limits: the verified acceptance state is 7 of 22; UDP does not pass through the userspace tunnel (the tunnel carries TCP streams only; UDP passes through the kernel WireGuard path); the dashboard has one shared token, no roles and no traffic statistics; an automated security review by one agent (not an independent human review) found two Medium findings whose fixes are on the RC.14 branch. No release is published.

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
- Current state (2026-12-11, RC.13 review cycle): [project status](PROJECT-STATUS.md), [acceptance matrix](ACCEPTANCE-MATRIX.md), [test results](TEST-RESULTS.md), [task backlog](TASKS.md), [known issues](KNOWN-ISSUES.md), [architecture decisions](ARCHITECTURE-DECISIONS.md), [release readiness](RELEASE-READINESS.md)

All hashes refer to separately retained ZIP files, not downloadable assets in this repository. No server credentials, private keys, live addresses or private deployment configurations are published here.

## Source publication status

[Download the Git source history bundle](source-history.bundle) containing all 22 archived version tags. Download the raw file and run `git clone -b main source-history.bundle pvnt-source`, then inspect `git tag` and checkout the desired tag. SHA-256: `ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`. ZIP archives and compiled binaries remain separate. Bundle refs are not independent GitHub Releases or tags. The reviewed source of RC.13 is reconstructed from this bundle by `ci/reconstruct-reviewed-source.sh` to the integrated revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a`. RC.13 is a controlled staging candidate; no production signoff, and no release is published.
