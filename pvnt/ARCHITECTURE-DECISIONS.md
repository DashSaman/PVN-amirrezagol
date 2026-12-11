# Architecture decisions register

Decisions taken in the RC.12 review cycle (2026-12-08). Each entry states the decision, the alternatives that were rejected and why, and the consequences. Thresholds of the commercial release gate were not changed by any decision.

## ADR-01 The systemd fixture waits for boot instead of relaxing its precondition
- Decision: the fixture waits, within a fixed budget of 120 seconds, while `is-system-running` reports `starting` or `initializing`, and accepts only `running` or `degraded`. Any other state fails at once with the state, failed units and queued jobs in the evidence file.
- Rejected: removing the precondition (a failing check may not be deleted or turned into a skip); treating `starting` as operational (it is not proof of a finished boot); running the job in a container (no real systemd).
- Evidence: on three fresh boots of an isolated Ubuntu 24.04.5 host the state was `starting` for the first 68 to 95 seconds; the first-version check failed there exactly as in CI run 48041465576.
- Consequence: the job timeout is 8 minutes; an unprivileged unit test covers the precondition.

## ADR-02 An idle systemd job is an empty or zero `Job` property
- Decision: `engine-control.state()` treats `Job=` and `Job=0` as idle. A numeric job id and a missing property are still refused.
- Rejected: keeping `0` as the only idle value (it is not what systemd 255 prints, so the guard refused every unit on the target operating system).
- Evidence: captured output of a real idle unit and of a unit with a queued job; the guarded lifecycle then passed on real systemd.
- Consequence: the guarded engine lifecycle is usable on Ubuntu 24.04. Engines with a native lifecycle remain refused.

## ADR-03 A failed accept is scoped to its listener
- Decision: only a closed listener ends an accept loop. Other accept errors are retried after 100 ms and reported at most once per ten seconds per listener.
- Rejected: exiting the process on any accept error (one listener running out of descriptors terminated every route and could restart-loop); counting the failure as a rejected connection (it is not a connection).
- Consequence: a permanently failing listener no longer stops the process. Its failure is visible in the journal. A counter in the status API is backlog item 4 in [KNOWN-ISSUES.md](KNOWN-ISSUES.md).

## ADR-04 Persisted policy state must look like what the controller writes
- Decision: the policy state and its `.previous` snapshot are read only as a regular file with mode 0600, owned by the service account, with a single link and through no symlink. A rejected current file is repaired from a validated previous snapshot; otherwise startup fails.
- Rejected: leaving `os.Open` (it follows symlinks and accepts any permissions, although the state steers path selection in the controller and in the CAP_NET_ADMIN kernel controller); warning only (the controller itself always writes a compliant file, so a non-compliant one is external by definition).
- Consequence: an operator who pre-placed the file with other permissions must correct it before upgrading. Documented in the overlay note.

## ADR-05 A world-accessible TLS key is reported, not refused
- Decision: startup logs a warning naming the key and the fix.
- Rejected: refusing to start (existing deployments with loose key permissions would stop working after an upgrade, which is a production safety risk of its own).
- Consequence: the exposure is visible; enforcement can follow a deprecation notice.

## ADR-06 Build inspection is bound to the hashed artifact bytes
- Decision: `go version -m` runs on a private copy made from the bytes that must reproduce the artifact digest.
- Rejected: re-reading the artifact path and comparing hashes afterwards (an artifact swapped in and out around the read would still pass).
- Consequence: `supported_go_build` describes the same bytes as the artifact identity and as a release signature. No threshold changed.

## ADR-07 The version label is unchanged
- Decision: the `version` constant of the binary stays `1.0.0-rc.10`. The identity of this candidate is the integrated source revision (`69a0fd7e21b3de3395596f4aa6f866b4ba0b375b`) together with the two artifact digests.
- Rejected: bumping the label to show progress (a version name must not be changed for display, and a new RC label is a release decision of the owner that must come with CI evidence).

## ADR-08 Source changes are delivered as verified overlays
- Decision: the fixes are four thematic overlay patches, each checked by the SHA-256 of its uncompressed content and applied in order by `reconstruct-reviewed-source.sh`. The base bundle stays byte-identical (`ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`).
- Rejected: rebuilding the bundle (it would invalidate the published archive identity and every recorded checksum).
- Consequence: the integrated source revision changes with the overlay set; all evidence must be re-bound to the new revision.

## ADR-09 No new runtime capability was enabled
- Decision: this cycle adds no adaptive buffer, qdisc, MSS, UDP batching, QUIC or multipath behaviour and no new dependency.
- Reason: each of those requires an A/B benchmark on real hardware at 300, 600 and 1000 Mbps before it may be enabled, and the project rule is that an unproven capability is not enabled by default. The measured work of this cycle went into defects that were reachable today.
- Consequence: these topics remain in [TASKS.md](TASKS.md) as evaluation items with their required evidence.

# Decisions of the RC.13 release cycle (2026-12-09)

The owner's brief of 2026-12-09 ("Final commercial release execution") asked for an installer, a
life cycle, a release pipeline and the completion of the management plane. The decisions below were
taken by the agent under the brief's rule that reversible, low-risk engineering choices are its own
to make and to record. No threshold of the commercial release gate was changed by any of them.

## ADR-10 The candidate is named 1.0.0-rc.13 (supersedes ADR-07)
- Decision: the `version` constant of the binary is `1.0.0-rc.13`.
- Reason: a signed release needs a name that the binary, the payload manifest and the release manifest share, and the brief requires an installation by an explicit `--version`. ADR-07 refused a label changed for display; this one is changed because a release cannot exist without it. It is the label of a pre-release; a stable version is published only after 22 of 22 gates and the owner's approval.
- Consequence: evidence of earlier candidates does not transfer. Everything in this cycle was established again for the RC.13 source.

## ADR-11 Nothing from a release runs before its signature and digest are checked
- Decision: the bootstrap scripts fetch the release manifest and its detached Ed25519 signature first, compare the public key file with the fingerprint given on the command line, verify the signature over the exact manifest bytes, and only then download the payload named by the manifest and check its size and SHA-256. The manager from the payload then verifies the payload's own signed manifest and the binary digest before anything is installed. The trust anchor is the SHA-256 of the public key file, obtained independently of the download.
- Rejected: `curl | sh` (the brief forbids documenting an unchecked downloaded script); downloading the payload before the manifest is verified (the first design did, and was reordered before any test was written); a "latest" pointer (whoever controls the pointer chooses the version); switching a channel silently.
- Consequence: `--version` is mandatory, a release candidate needs `--channel rc`, downloads are HTTPS only, and the bootstrap needs `sh`, `curl`, `openssl`, `sha256sum` and Python 3.10 or later. A key made for tests or CI authorises no release.

## ADR-12 The manager is a separate program of the standard library, and the controller hands its verbs over
- Decision: `pvnt-manager`, Python standard library only, is installed beside the binary and owns install, update, rollback, backup, restore, doctor, repair, status, logs, configuration sections, the dashboard token, resources, the menu and uninstall. `pvnt <verb>` replaces itself with the manager, so one command name is enough.
- Rejected: putting the life cycle into the controller (it runs as the service user without capabilities, while installing needs root and systemd); an installer framework (a dependency without a need).
- Consequence: a release payload carries `manager/`, and the manager must work from that directory alone — a unit test runs it from a copy that has no `scripts/`, `deploy/` or Go source next to it.

## ADR-13 An uninstall removes only what the journal says PVNT created
- Decision: files, directories, units and the service account are removed when the append-only journal records that PVNT created them; everything else is reported as foreign and kept.
- Evidence: the real installation lab found the opposite twice — `/usr/local/bin`, present before the installation, was removed, and after "keep configuration, reinstall, purge" the service account stayed behind unreported. Both are fixed and the lab asserts them on a host where the directory exists before the installation.
- Consequence: the journal is removed with a full purge. Routes, rules, firewall entries, units and files of other software are never touched, and the network is compared before and after.

## ADR-14 The release store is outside the service state
- Decision: `/var/lib/pvnt-manager` (root, 0700) holds the journal, the backups and the staged releases; `/var/lib/pvnt` is the service user's state directory.
- Reason: systemd hands a `StateDirectory` to the service user on every start, and a service must not own the binaries it is asked to execute next. The lab found the binary and the store owned by `pvnt`.
- Consequence: the layout has one directory more than the list in the brief; it is documented in `manager/README.md`.

## ADR-15 Configuration is changed under the controller's validation, not by a copy of its schema
- Decision: `config edit` opens one section of the installed configuration (endpoints, routes, failover policy) in an editor, merges it into a copy, checks the copy with the controller's own `pvnt check`, installs it atomically after a backup, restarts, and keeps it only when the tunnel is healthy — otherwise the previous configuration is restored.
- Rejected: a form or generator in the manager that describes the configuration format a second time (the controller refuses unknown fields, so a copy can produce what the controller then rejects); editing the file by hand without a check and a revert.
- Consequence: the manager never claims to know the configuration format; an edit that leaves the tunnel unhealthy is undone.

## ADR-16 The built-in egress is off by default and listens on private addresses only
- Decision: the gateway can run a SOCKS5 server in the same binary (`egress_listen`); without the key the behaviour is unchanged. `pvnt check` and startup refuse an unspecified or public listen address, and an edge configuration that sets the key is rejected.
- Rejected: on by default (a new listening socket on every gateway); a public listen (an open proxy).
- Consequence: a new gateway needs no external proxy; the limits (no authentication, TCP CONNECT only, a connection cap) are in `manager/README.md` and the README.

## ADR-17 A pairing token is one-time, expiring and revocable; a private key never travels
- Decision: the edge issues a token for one country slot; the gateway generates its key locally and sends only the public key. The token comes from a file or stdin, is stored as a hash and is redacted from logs.
- Rejected: a `-token` command-line flag (shell history and process lists); copying gateway keys from the edge.
- Consequence: the pairing CA key on the edge can issue gateway certificates and must be protected like a root key. The manager's `gateway add/remove` is tested against a fake panel API and a real handshake; an end-to-end pairing on a real edge is not part of the installation lab.

## ADR-18 The TCP engine options stay opt-in or absent
- Decision: no default changed. Multipath TCP remains an explicit per-configuration option; the TCP buffer size is an explicit option; path selection uses the measured capacity only when an endpoint enables it. PVNT still changes no queue discipline and has no UDP batching and no QUIC data path.
- Reason (same as ADR-09): none of them has an A/B measurement on a real uplink at 300, 600 and 1000 Mbps. The tools that measure — `queue-ab-lab.py`, `udp-burst-lab.py`, and the CI jobs `buffer-ab`, `paced-load` and `queue-cake-comparison` — exist and run in CI; the brief's rule is that without a real benefit the kernel default stays.
- Consequence: these remain evaluation items in [TASKS.md](TASKS.md).

## ADR-19 RC.13 is delivered as four verified overlays by area (continues ADR-08)
- Decision: the source of this cycle is four overlays by area on top of the RC.12 set, applied after the RC.12 overlays by `reconstruct-reviewed-source.sh`, each checked by the SHA-256 of its uncompressed content: `rc13-a-controller.patch.gz` (controller and embedded panel), `rc13-b-manager-installer.patch.gz` (manager and bootstrap scripts), `rc13-c-tools-labs.patch.gz` (release tooling, laboratories, hardened tools), `rc13-d-documents.patch.gz` (documents). The base bundle is unchanged. The deterministic review commit is dated 2026-12-11 and named "Verified RC.10 to RC.13 review overlays".
- Reason for the split by area: the areas can be reviewed and withdrawn one at a time (documents, tools, manager, controller), and each overlay note states what its area changes, tests, bounds and how it is withdrawn.
- Provenance: the detailed commit history of RC.13 lived on the development disk that Windows flagged as corrupt on 2026-12-11. The tree that passed the laboratory on 2026-12-09 was recovered from the staged tree the installation laboratory had run on, and the commits of 2026-12-11 were made in a new development repository. The delivered content is that tree plus those commits; the equality of the development tree and the reconstructed tree is proved by tree identity, and the intermediate commit titles of the cycle are lost with that disk.
- Consequence: the integrated revision changes; all CI evidence of this cycle is bound to it.
