# PVNetwork Tunnel (PVNT)

**Engineering preview — latest archived version: v0.16.0-preview.1.**

Independent project documentation, separate from the existing PVNetwork client. This directory contains public documentation and a downloadable Git source history bundle. Original ZIP archives and binaries are separately retained. Bundle refs are not GitHub Release or tag refs.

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

- [Architecture and requirements](ARCHITECTURE.md)
- [Validation and acceptance](VALIDATION.md)
- [Research and optimization roadmap](ROADMAP.md)
- [Archive checksums](SHA256SUMS)

All hashes refer to separately retained ZIP files, not downloadable assets in this repository. No server credentials, private keys, live addresses or private deployment configurations are published here.

## Source publication status

The owner authorized public source publication. [Download the Git source history bundle](source-history.bundle) containing all 11 archived version tags (v0.1–v0.10 and v0.16.0-preview.1). After downloading the raw bundle file, clone with `git clone source-history.bundle pvnt-source`, inspect `git tag`, and checkout the desired tag. SHA-256: `c588163a820c4138652a2b02adbf55d1e6c5259102edc3cb22ba5a13ad4b1993`. Separate ZIP archives and compiled binaries have not been uploaded. The original source history is contained in this bundle, not imported as this repository's branch history or tags. No production signoff.
