# PVNetwork Tunnel (PVNT)

**Engineering preview — latest archived version: v0.10.0.**

Independent project documentation, separate from the existing PVNetwork client. This directory contains public documentation only; the proprietary source snapshots, binaries and reconstructed Git bundle are maintained separately. This publication is not a GitHub Release or a publication of the original Git tags.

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

- [Architecture and requirements](ARCHITECTURE.md)
- [Validation and acceptance](VALIDATION.md)
- [Research and optimization roadmap](ROADMAP.md)
- [Archive checksums](SHA256SUMS)

All hashes refer to separately retained ZIP files, not downloadable assets in this repository. No server credentials, private keys, live addresses or private deployment configurations are published here.

## Source publication status

Public source publication has been authorized by the owner. The reconstructed source bundle now contains v0.1–v0.10 with ten local Git tags. ZIP archives are separately retained. The repository currently contains documentation only; the source and archive upload is still pending. See [publication instructions](PUBLISH.md) and [original Git object manifest](SOURCE-HISTORY.json).
