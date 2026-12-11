# Project status

Recorded 2026-12-11, during the RC.13 review cycle. The CI lines are bound to GitHub Actions run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) of 2026-12-11; the evidence is under `evidence/rc13-*`.

## Where the project is

PVNetwork Tunnel is a Go controller with an embedded dashboard, a central fleet server, a read-only observer and a kernel routing controller, delivered as a base source bundle plus verified overlays. RC.13 adds a manager with an installer and a full life cycle, a release pipeline, gateway pairing and laboratories. The project is an engineering candidate under review. It is **not** production ready, and no release is published.

| Item | State |
|---|---|
| Branch | `pvnt-review-rc11-hardening` |
| Remote HEAD at the start of this cycle | `e16ea4cfd3b76fe559f0fbf74cefe2aa1dd34b18` (pushed on 2026-12-09) |
| Integrated source before this cycle | `69a0fd7e21b3de3395596f4aa6f866b4ba0b375b` (tree `1c39d132…`) |
| Integrated source after this cycle | `e5d17a2acc209eb7b576508d92d5de9383a5a75a` (tree `2608b8888a02f1f93dcc73e3771263d5fa07ab58`, proved equal to the development tree: "TREES MATCH") |
| Overlays added | 4 by area: controller and embedded panel, manager and bootstrap scripts, release tooling and laboratories and hardened tools, documents (notes in [patches/](patches/)) |
| Base bundle | unchanged, SHA-256 `ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9` |
| Commercial acceptance | 7 of 22 for the new candidate, bound to GitHub Actions run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) on review commit `acf0b67`, 27 of 27 jobs succeeded, for source revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a` |
| CI of the new revision | GitHub Actions run [48816286163](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48816286163) on review commit `acf0b67`, 27 of 27 jobs succeeded, for source revision `e5d17a2acc209eb7b576508d92d5de9383a5a75a`; 22 job definitions, three of them matrix jobs; a CI job count is not an acceptance gate |
| Local HEAD of this review repository | `acf0b67` plus the commits of the RC.13 evidence binding after it, all pushed. The RC.13 history on the branch is nine commits: `abe1f21`, `ce372e1`, `92f34ef`, `197c352`, `c5aa211`, `f0c87a3`, `0cbbdfe`, `e0920e2`, `acf0b67` |
| Production ready | no |

## What this cycle did

1. Delivered the RC.13 work as four verified overlays by area on the unchanged base bundle, reconstructed with the official script to `e5d17a2a…`, with the deterministic review commit "Verified RC.10 to RC.13 review overlays" (2026-12-11, author "PVNT isolated CI").
2. Added the release pipeline and bootstrap scripts that verify the manifest, the signature and the payload before anything runs (ADR-11), and the manager `pvnt-manager` with install, update with automatic switch-back, rollback, backup, restore, doctor, repair, status, logs, restart, configuration sections, dashboard token, resources, a 20-item bilingual menu and gateway pairing; the controller hands its management verbs to the manager (ADR-12).
3. Added gateway pairing with one-time, expiring, revocable tokens (ADR-17), built-in SOCKS5 egress on the gateway, off by default and on private addresses only (ADR-16), a durable policy audit (ADR-15) and route failure categories.
4. Built the real installation laboratory and ran it with all 57 assertions on five systems (Ubuntu 22.04.5, 24.04.5, 26.04.1, Debian 13, Debian 12), plus the restart scenario on four of them; delivered the X-UI plan/apply/verify/rollback tools with a real 3x-ui panel v3.12.0 laboratory and hardened evidence readers.
5. Found and fixed thirteen defects in the installer, the manager and their tests, among them the systemd start-limit rollback refusal and the uninstall traceback without root that CI found; the complete list is in [TEST-RESULTS.md](TEST-RESULTS.md).
6. Moved the compiler to Go 1.27.5 (1.27.4 carries four published standard-library vulnerabilities); `govulncheck` v1.11.0 reports "No vulnerabilities found." on the integrated revision.
7. Ran an automated security review by one agent (2026-12-11, not an independent human review; gate 17 stays open): no Critical or High finding, two Medium findings, several Low/Information findings; the fixes are in preparation on a branch for RC.14 and are NOT part of RC.13. See [KNOWN-ISSUES.md](KNOWN-ISSUES.md) item 17.
8. Recorded the provenance (ADR-19): the detailed commit history of the cycle was on the development disk that Windows flagged as corrupt on 2026-12-11 (drive E:, `Ntfs` event 98 at 16:22:17); the verified tree of 2026-12-09 was recovered from the staged tree the installation laboratory had run on, fourteen commits of 2026-12-11 were made in a new development repository, and the content is the same tree that passed the laboratory plus those commits, proved by tree identity. The intermediate commit titles of the cycle are lost with that disk.
9. Wrote the decisions ADR-10 to ADR-19 into [ARCHITECTURE-DECISIONS.md](ARCHITECTURE-DECISIONS.md) and updated the status documents.

## RC.12 review findings and their outcome (RC.12 cycle; outcomes updated to the RC.13 dispositions of 2026-12-11)

| Finding | Severity as reported | Outcome |
|---|---|---|
| systemd fixture refuses a boot in progress | CI failure | fixed, T-01 |
| Engine guard refuses every real unit | high (found while running the fixture) | fixed, T-02 |
| A failed accept terminates every route | medium | fixed, T-03 |
| Gateway relay ignores a failed half-close | low | fixed, T-04 |
| Policy state file read without ownership checks | medium | fixed, T-06 |
| Release gate inspects bytes other than the hashed ones | high | fixed, T-08 |
| Oversized integer crashes the gates | low | fixed in the three gates, T-09; the recorders were fixed in RC.13 (`scripts/inputguard.py`, every reader fails closed) |
| `paired-mtu.py` exit status hides the decision | low | fixed, T-10 |
| Harness can wait forever on a hung candidate | low | fixed, T-11 |
| TLS key permissions never looked at | low | startup warning, T-07 |
| Panel policy changes lack a durable audit record | medium | fixed in RC.13: durable audit, 6 tests |
| Kernel controller cannot remove foreign content in its ranges | low | fixed by design in RC.13: reported in `/status`, the doctor and an alert, never removed |
| Unbounded reads in local operator tools | low | fixed in RC.13: `scripts/inputguard.py` |
| Probes answered during kernel-run teardown | suspected | fixed in RC.13: `TestKernelTeardownStopsEchoBeforeGuards` |
| Central without `access_file` is unauthenticated | medium as reported | not a defect: loopback-only, GET-only, documented |
| Telegram token and an ambient proxy | low as reported | not a defect for HTTPS; a direct connection would break alerts where a proxy is required |
| Rule protocol `boot` rejected by the ownership check | suspected | disproved on iproute2 6.1.0 |

## Topology and target

One Iranian gateway, several foreign exits (Germany, Turkey, Finland, USA, extensible), several servers per country, independent routes and an automatic group that selects only among permitted destinations. Example configurations are in the source under `examples/`. Target host: two shared vCPU, 4 GiB RAM, 300 Mbps to 1 Gbps. None of the WAN targets has been measured on real hardware.

## Next executable steps

1. Done on 2026-12-11: the RC.13 evidence is bound to its green CI run and 7 of 22 is recorded in [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md). RC.13 is not changed any more; the open work continues as RC.14 (step 4).
2. Owner: appoint an independent security reviewer and provide the staging hosts; run the real-staging gates in the order given in [RELEASE-READINESS.md](RELEASE-READINESS.md).
3. Owner: sign a release candidate with `scripts/release-sign.py` ([PUBLISH.md](PUBLISH.md)); a release candidate is published as a pre-release with its limits named, and no release is published before that.
4. RC.14 work: native UDP relay, engine provider framework, real X-UI and Xray UDP tests, the security fixes of the automated review, panel roles, QUIC, multipath and SmartPath — in progress for the next candidate, not part of RC.13, not verified.
