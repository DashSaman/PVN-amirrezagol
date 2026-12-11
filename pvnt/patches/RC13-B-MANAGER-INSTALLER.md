# RC.13 overlay B — the manager and the bootstrap scripts

`rc13-b-manager-installer.patch.gz`: 63 paths, all new, +11011 lines. It applies after overlay A.

## What it adds

- **`pvnt-manager`** (`manager/pvnt-manager`, package `manager/pvntmgr`, 25 modules): the standard
  library only, Python 3.10 or later. Commands: `install` (edge and gateway), `uninstall`
  (`--keep-config` is the default; `--full-purge --yes-i-am-sure`), `update` (health check, automatic
  switch-back), `rollback`, `backup`, `restore`, `doctor`, `repair`, `status`, `logs`, `restart`,
  `menu` (20 items, English and Persian, each backed by a manager command), `gateway add|list|remove`,
  `config show|edit` (one section in an editor, checked by the controller's own `pvnt check`,
  undone when the tunnel is not healthy afterwards), `panel status|rotate-token`, `resources`,
  `version`. Thin POSIX sh wrappers (`install.sh` … `status.sh`) exec the manager.
- **Bootstrap scripts** (`installer/bootstrap.sh` and the generated `install.sh`, `update.sh`,
  `uninstall.sh`; `installer/generate.py --check` proves they are equal to their core): the release
  manifest and its detached Ed25519 signature are fetched first, the public key file is compared
  with the fingerprint given on the command line, the signature is verified over the exact bytes,
  and only then is the payload downloaded, its size and SHA-256 checked, and the manager from the
  payload started. Nothing downloaded runs before that.
- **Layout**: `/etc/pvnt/` (configuration), `/var/lib/pvnt/` (state of the service user),
  `/var/lib/pvnt-manager/` (root 0700: journal, backups, staged releases), `/var/log/pvnt/`,
  `/usr/local/bin/pvnt`, `/usr/local/lib/pvnt/`. The unit runs as the service user `pvnt` with
  systemd hardening, `LimitNOFILE=131072`, `GOMEMLIMIT=256MiB`, `GOMAXPROCS=2`.
- **Safety properties**: idempotent install, dry run, non-interactive operation, an append-only
  journal, rollback of a failed install or update, no change to SSH, firewall or the main routing
  table, refusal on conflicts, and an uninstall that removes only what the journal says PVNT
  created (routes, rules, units and files of other software are never touched; the network is
  compared before and after). Before every start or restart of its unit the manager resets
  systemd's start counter: a rollback right after a release that crashed at start is not refused
  with "attempted too often" (the installation laboratory met exactly that on Debian 12).

## Tests (2026-12-11)

Manager unit tests: 132 passed on Python 3.10.12 (as root, under `umask 077`, and without root on a host with a root-only `sshd_config.d` file) and 127 on 3.12.3;
`test-installer.py`: 3 passed on a host with real systemd, 2 of them skipped without it; the real
systemd life cycle includes a rollback right after four restarts, which fill the start limit (five
starts are allowed in ten seconds; the sixth is refused). A test reads the package and refuses a
`systemctl restart` outside the one helper that resets the counter first: the first form of that
fix (commit 3c9b3be) reset the counter on one path only and the laboratory on Debian 12 still
refused the rollback. `test_wrappers.py` runs its commands with a private prefix and asserts that
the real layout did not change (the earlier form wrote a real backup archive into the host as
root).

Real installation lab (`scripts/install_lab.py`, overlay C) on the RC.13 source: all 57 assertions
on Ubuntu 22.04.5, 24.04.5, 26.04.1, Debian 13 and Debian 12, and the restart scenario (4 + 19
assertions) on Ubuntu 22.04, 24.04, Debian 12 and 13. On 2026-12-11: Debian 12 (both scenarios) on
the final source, and the restart scenario on Debian 13 on the tree of 2026-12-09; the other
systems through the CI job `installer-lifecycle`.

## Resource bounds

The manager has no daemon and no background process: it runs when a command is invoked and exits.
It writes nothing outside the layout above. It adds no dependency: no database, no container, no
package beyond what the bootstrap needs (`sh`, `curl`, `openssl`, `sha256sum`, Python 3.10).

## Limits

`config edit` is an editor for one section, not a form. The dashboard token is one shared token.
The support table names five systems on amd64; arm64 stays "untested" in RC.13. The installation laboratory passed on GitHub's ARM64 runner in CI, but the manager's unit suites and the real systemd installer test are not ARM64-capable, so the table gets no arm64 row before RC.14.

## How to go back

`pvnt uninstall` removes the application and keeps the configuration; the full purge removes
everything the journal recorded. On the source level: remove overlay B with the three others
(order D, C, B, A) to reproduce the RC.12 tree.
