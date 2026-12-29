# PVNetwork Tunnel (PVNT)

**[Signed pre-release v1.0.0-rc.16](https://github.com/DashSaman/PVN-amirrezagol/releases/tag/v1.0.0-rc.16)** · [Linux installer](https://github.com/DashSaman/PVN-amirrezagol/releases/download/v1.0.0-rc.16/pvnt-install.sh) · [راهنمای نصب فارسی](QUICKSTART-FA.md) · [Verify the release key](RELEASE-KEY.md)

RC.16 reports TCP latency separately from tunnel setup time and can group links by physical server for failover. Established sessions can still drop if a link fails. Commercial acceptance is pending. The archive below ends at RC.10.

Independent project documentation, separate from the existing PVNetwork client. This directory contains public documentation and a downloadable Git source history bundle. Original ZIP archives and binaries are separately retained. Bundle refs are not GitHub Release or tag refs.

## Linux management console

**[نصب تک‌خطی پنل رایگان پیوی نتورک](easy-panel/portable/README-FA.md)** · [English setup](easy-panel/portable/) · [مقایسهٔ ۵۵ پروژه](easy-panel/ECOSYSTEM-FA.md) · [امکانات هاشم Pro](easy-panel/HASHEM-FA.md)

```bash
curl -q -fsSL https://raw.githubusercontent.com/DashSaman/PVN-amirrezagol/main/pvnt/easy-panel/portable/install.sh | sudo bash
```

این پنل Community پیش‌نمایش مستقل است و به‌صورت پیش‌فرض فقط روی میزبان مدیریت در دسترس است. از SSH برای باز کردن پنل استفاده کنید. هستهٔ امضاشدهٔ RC.16 بدون تغییر باقی می‌ماند.

[راهنمای فارسی فهرست تونل‌ها و انتخاب مسیر](easy-panel/README.md) · [Read-only inventory and wizard integration](easy-panel/). This optional Linux v1 console update is separate from signed core releases.

## Goal

Minimize CPU and RAM overhead while maintaining high throughput, low latency, low jitter and reliable recovery. The target environment is Linux VPS nodes with two shared vCPUs and 4 GiB RAM. Target aggregate continuous traffic: 300–1000 Mbps, subject to network and host capacity.

## نسخه فارسی

[راهنمای گام‌به‌گام نصب و استفاده از PVNetwork Tunnel](QUICKSTART-FA.md)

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

All hashes refer to separately retained ZIP files, not downloadable assets in this repository. No server credentials, private keys, live addresses or private deployment configurations are published here.

## Source publication status

[Download the Git source history bundle](source-history.bundle) containing all 22 archived version tags. Download the raw file and run `git clone -b main source-history.bundle pvnt-source`, then inspect `git tag` and checkout the desired tag. SHA-256: `ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`. ZIP archives and compiled binaries remain separate. Bundle refs are not independent GitHub Releases or tags. RC.10 is a controlled staging candidate; no production signoff.
