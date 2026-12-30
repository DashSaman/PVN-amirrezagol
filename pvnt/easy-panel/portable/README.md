# PV Network Community · Linux panel

[راهنمای فارسی و منوی لینوکس](README-FA.md) · [55 projects](../ECOSYSTEM-FA.md) · [68 more repositories with stars](../STARS-FA.md) · [Hashem and Pro coverage, Persian](../HASHEM-FA.md)

**[Load and resource measurements in Persian](../LOAD-FA.md)** · [Machine-readable results](../examples/load-results.json) · [21 additional projects](../PERF-PROJECTS-FA.md)

Use the on-demand five-second CPU sample in the operations dialog. It covers the panel process. The budget and throttling count come from its systemd cgroup where available. Protected inputs show upload and download payloads separately. Counters do not include TLS overhead or duplicate copies. One shared event loop handles the active protected sessions and shuts down when idle. TLS ALPN enables larger records only when both peers agree. At most three active senders per process may grow from 16 to 128 outstanding records. When three or more streams share the event loop, the window drains back to 16 without discarding pending records. Six simultaneous protected sessions per controller remain the hard limit.

**Offline lab only.** The optional `benchmark_linux.py` runner uses administrator privileges, temporary network namespaces and a clean copy of the matching public installation. Use a disposable Linux VM with systemd, cgroup v2, iproute2 with netem, util-linux and at least 1 GiB free in /dev/shm. Run `sudo python3 -I -B benchmark_linux.py baseline /tmp/new-result.json --disposable-lab` from the portable directory. The default 40 ms per direction simulates 80 ms added RTT. The other modes are `idle`, `mirror`, `crowd`, `hour` and `crowd-hour`. Use a new report name each time. The `hour` mode transfers 162 GB inside the VM on one TCP connection. `crowd-hour` sends 12 GB and verifies the 12 GB echo per client, 144 GB in total across six clients. It alternates 30 and 50 MB/s aggregate targets every minute for 30 cycles. The two failure simulations only affect interfaces in newly created network namespaces. Never schedule these on a shared production host.

Install **one management console** and provision a dedicated connection between Linux servers from the browser. The console is a free preview. The current web interface is in Persian. The shell menu includes English action labels.

## Two independent ingress and relay pairs

Use **موتورها و رله‌ها** under the input list for a command builder. The mesh controller and the fixed-service agent terminate the stream outside the two replaceable paths. Keep them on independent hosts. A path loss can cause a pause. Loss of either termination point can end the session.

Three optional adapters generate fixed-purpose configuration pairs for operator-supplied [pinned executables](engine-pins.json). FRP and Backhaul can use an existing private GRE interface. The SSH option needs a pinned host and a separate forwarding account. The Xray pair only targets one private service. Provisioning is explicit. No old service is imported, restarted or removed.

See [measured limits, setup and Telegram commands in Persian](../DUAL-RELAY-FA.md) and [the lab receipt](../examples/ha-results.json).

## Single-relay TCP inputs · earlier experiment

Use **حفظ نشست باز هنگام قطع تونل** for a new fixed-service TCP input. Two authenticated paths to the same relay keep one backend connection. The optional mirrored mode sends every record twice and can double bandwidth. Only sessions opened through this input are protected. A lost controller, relay, application or extended outage can still end the stream. Anonymous local access requires a dedicated, trusted host. The relay uses a separate identity and a fixed loopback destination. No public listener or redirect is enabled automatically.

See the [setup, scope and measurements](../CONTINUITY-FA.md), [lab results](../examples/continuity-results.json) and [input screenshot](../examples/protected-1440.png). Run `pvnetwork protect benchmark` on a disposable Linux host to measure both modes without external traffic. The feature needs a relay pair and two real routes for use outside this test. Names on forwarded TCP ports are operator-provided.

## One-line setup

Use an interactive SSH terminal on a dedicated management host. Read [install.sh](install.sh) and [deploy.py](deploy.py) before running them with administrator privileges.

```sh
curl -q -fsSL https://raw.githubusercontent.com/DashSaman/PVN-amirrezagol/lab/low-overhead-panel/pvnt/easy-panel/portable/install.sh | sudo bash
```

Choose a unique 12–128 character password for `admin`. There is no default password. On the local computer, replace the placeholders and keep this connection open while using the browser.

```sh
ssh -N -L 127.0.0.1:32128:127.0.0.1:32128 USER@SERVER
```

Open [the console](http://127.0.0.1:32128/). The server binds to loopback only. No router changes or public HTTP port are required.

![First run on desktop](../examples/community-1440.png)

## First connection

1. Choose **ساخت تونل** for a pair, or **ساخت کلاستر خروجی** for two to four same-country gateways. Select saved host metadata or enter the IPv4 address, SSH account and port for each machine.
2. Check the SSH fingerprints against a trusted console before entering credentials. Each endpoint needs a distinct Linux machine with systemd, Python, curl, ss and root or passwordless sudo. The ingress needs OpenSSL. Gateway addresses must exist on their hosts.
3. Review the proposed ports, country, capacity and ownership before applying. Only newly managed units are eligible. No SSH password is saved. The separate multi-ingress controller needs to be outside the failure domain of the servers it protects.
4. Use **ورودی‌های مستقل** to assign a primary and same-country backups to a new local TCP SOCKS5 CONNECT listener. A new connection can use a surviving route. Existing sessions can still drop if their peer fails. There is no automatic production cutover.

### Multi-path inputs

In **تونل‌ها**, use **افزودن تونل به فهرست** to enroll each active, verified plan with explicit consent to retain its SSH session. Select up to eight same-country targets on a new loopback input. Choose priority, smoothed probe latency, least connections, per-customer affinity or round robin. Optional limits cover new admissions by expiry, total bytes and concurrency. The speed cap is per direction per connection. Soft limits and input state live in memory. All programs on the same host may reach the local SOCKS5 listener. Use a dedicated trusted host.

The Linux splice fast path applies to eligible local TCP socket pairs. Protected streams, SSH channels and rate-limited connections use ordinary copying. Under **سلامت و رویدادها**, the isolated test drops each of two temporary mTLS paths in turn and separately verifies deduplication after a lost acknowledgment. It does not enable migration on live tunnels. See the [experiment and limits](../LANES-FA.md) and [fixture screenshot](../examples/lanes-1440.png).

## Operate

Run `pvnetwork`, `pvnetwork status`, `pvnetwork access` or `pvnetwork guide`. Use `sudo pvnetwork mfa enable` in a private terminal to pair an authenticator with a six-digit TOTP, and `sudo pvnetwork mfa disable` for explicit local root recovery. Use `sudo pvnetwork backup` to export encrypted plans and `sudo pvnetwork verify FILE` to check the backup. Protect the passphrase separately. No live restore, central billing, third-party engine installation or public web gateway is included.

Run `sudo pvnetwork alerts enable` only if you explicitly want outbound aggregate failure and recovery counts sent to your Telegram chat. Settings are sealed locally. Use `sudo pvnetwork alerts disable` to remove them. Separate opt-in management uses `sudo pvnetwork bot enable` in a private terminal. Enroll numeric private-chat administrators and viewers. Use `/start`, `/inputs`, `/doctor` and `/alerts`. Only the initiating administrator can confirm a pending change. Use `sudo pvnetwork bot disable` to revoke access. Telegram processes commands and responses, so keep secrets out of chat. No real bot account or internet delivery was used during testing.

## Trust and runtime

- Tested in a disposable Ubuntu 24.04 x86_64 systemd environment. Requires glibc 2.34+, Python 3.10+, cgroup v2 and systemd 249+. The bootstrap needs curl, CA roots and HTTPS access to GitHub and Python package hosting. Missing Python system dependencies can be installed from apt without a planned upgrade or removal. Paramiko and PyNaCl wheels are pinned by SHA-256 and unpacked into the application directory.
- The panel ZIP checksum is pinned in the bootstrap. This bootstrap and ZIP do not have a separate release signature. The original signed RC.16 core is downloaded from its existing release. The pinned release key, signature and binary digest are checked before activation. No private deployment connector or Studio license grant is included.
- Configuration lives in `/opt/pvnetwork-panel` and systemd manages `/var/lib/pvnetwork-panel`. The service uses a dynamic account, 20% of one CPU as a ceiling, a 160 MiB memory high watermark and a 256 MiB hard limit. Avoid placing the controller on a saturated data plane.
- Rerunning the same installer validates the existing bundle and service. It refuses to overwrite an older or changed installation. A port collision must be resolved separately. Old Xray services, routes, firewall rules and existing listeners are outside the installer’s scope.
- `edition.py` defines server-side product capabilities. It does not enroll a paid account or stop established connections. Commercial entitlements and billing are future integrations.
- `panel.zip` contains inspectable Python, JavaScript and CSS sources, the OFL font and its notice, and public RC.16 verification metadata. `package.py` builds this distribution from an approved original Linux archive. The private legacy archive is not required for **installation**. The prebuilt ZIP can be inspected with `unzip -l panel.zip`. Keep its file list restricted. Owner-specific bootstrap files, host lists, deployment receipts and credentials must remain private.
- To run the included unit checks on a **disposable installed test host**, use `python3 -I -B test_community.py /opt/pvnetwork-panel`. Tests exercise local temporary plans and never provision a server. Real WAN acceptance and independent multi-datacenter failover remain unverified.

[Mobile first run](../examples/community-390.png)
