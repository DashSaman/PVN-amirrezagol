# PV Network · Linux panel

This is a free preview. The [Persian guide](README.md) includes setup, operations, route choice and limitations. The [measurement log](measurements.json) contains individual lab runs.

## Start privately

Use a fresh x86_64 Linux management host with systemd 249+, cgroup v2, Python 3.10+ and glibc 2.34+. Review [the bootstrap](install.sh) and [installer](src/__main__.py). From a private interactive SSH session, run the following command and choose the initial admin password at the terminal prompts.

```bash
curl -q -fsSL https://raw.githubusercontent.com/DashSaman/PVN-amirrezagol/lab/pvnetwork-standalone/install.sh | sudo bash
```

Run `ssh -N -L 127.0.0.1:32128:127.0.0.1:32128 USER@SERVER` on your workstation. Visit [the local panel](http://127.0.0.1:32128/) as `admin`. Keep HTTP private. An existing installation from a different build blocks an automatic overwrite. The installer checks the bundle hash and authenticates the separately signed RC.16 core. This preview has no separate release signature.

The management host owns local inputs. Ordinary SOCKS5 routing applies to new TCP connections. A protected input must be created before the connection starts. It needs two independently reachable paths to the same fixed TCP service and mutually authenticated endpoints. The default keeps a second connection ready. Sending on both paths is optional and may nearly double traffic. The controller and service endpoint must survive. DNS steering alone cannot preserve a live TCP connection. Temporary runtime inputs do not survive a panel restart.

Use `pvnetwork protect mesh --help` for the controller, service and independent hop profiles. Keep private profiles separate. Optional transport adapters use independently installed executables identified by `pvnetwork engine pins`. Current profile identifiers are `tls`, `reverse`, and `fixed`. Regenerate launch commands in the panel for this CLI version. Executables are not included. Retain the original licenses and notices, including the [font license](src/Setup/OFL.txt).

## Build and verify

```bash
python3 -I -B build.py
python3 -I -B build.py --check
bash -n install.sh
bash -n src/pvnetwork
```

The build packages only allowlisted source files. Keep the signed manifest and signature byte-for-byte unchanged. Rebuilding with a different compression library can change the archive hash. Review and pin the resulting installer and bundle together.

## Disposable lab only

Use a dedicated Linux VM with loopback and no user tunnels. The examples below assume the same build is installed and the shell is in the source root. The namespace tests use temporary interfaces. Run them with local administrator privileges exclusively in the lab.

```bash
sudo unshare -n -- bash -ec 'ip link set lo up; python3 -I -B tests/test_transit.py src'
sudo unshare -n -- bash -ec 'ip link set lo up; python3 -I -B tests/test_runtime.py /opt/pvnetwork-panel'
sudo unshare -n -- python3 -I -B tests/test_mesh.py /opt/pvnetwork-panel
sudo unshare -n -- python3 -I -B tests/test_mesh.py /opt/pvnetwork-panel --mirror
python3 -B tests/test_selection.py panel.zip
```

The last command needs Playwright and its headless browser. Other unit cases use an unpacked lab root with verified core, dependencies and an empty approved inventory. The optional load harness checks the installed hashes and copies only runtime dependencies into a temporary test namespace. It needs root access, iproute2, util-linux and over 1 GiB free in shared memory. Start with idle sampling. The hour and crowd-hour modes generate heavy traffic and are intended only for a dedicated lab.

```bash
sudo python3 -I -B tests/benchmark_linux.py idle /tmp/pvn-idle.json --disposable-lab
```
