# Commercial acceptance matrix

**RC.13, 2026-12-11:** this repository delivers the source of `1.0.0-rc.13` now (integrated revision `633beb9b303b7dfdb18c8dc4be8f26873f29f157`). The text below still describes RC.12; the commit that binds the RC.13 evidence to its CI run replaces it.

The source of truth is `scripts/release-gate.py` of the reconstructed source. Its thresholds were not changed in this cycle. Recorded 2026-12-08; bound to CI on 2026-12-09.

## Candidate identity

| Field | Value |
|---|---|
| Version label of the binary | `1.0.0-rc.10` (unchanged, see ADR-07) |
| Evidence label | `1.0.0-rc.12-review-69a0fd7e` |
| Integrated source revision | `69a0fd7e21b3de3395596f4aa6f866b4ba0b375b` |
| Source tree | `1c39d1326bd71af663304a0ead089a1ad4777b07` |
| Linux AMD64 SHA-256 | `811769de60a7fe818ba0aa5394644631ca8f58c79fc83cd299aba85953ad9227` |
| Linux ARM64 SHA-256 | `8807d5e61898efd0802e1fb08834353146e085cbaca25fb835ce340ca020ea58` |
| Compiler | Go 1.27.4, `CGO_ENABLED=0`, `-trimpath`, `vcs.modified=false` |
| Module version printed by `go version -m` | `v1.0.0-rc.9-candidate.0.20261208000000-69a0fd7e21b3` (a pseudo-version; the revision it ends with is the candidate) |
| Software bill of materials | [rc12-sbom.md](evidence/rc12-sbom.md): CycloneDX 1.6 for AMD64 and ARM64; lab made, not signed |
| CI run for this revision | [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) at `e16ea4cfd3b76fe559f0fbf74cefe2aa1dd34b18`: 19 of 19 jobs green, every test step run; the reviewed build is byte-identical to the lab build. The failure of run 48041465576 is fixed |
| Gate result | [rc12-reviewed-gate.json](evidence/rc12-reviewed-gate.json): blocked, 7 of 22 on CI evidence ([lab-only run](evidence/rc12-local-gate.json): 6 of 22) |

The verified state is **7 of 22**, bound to this candidate. It supersedes the 7 of 22 of the previous candidate ([rc11-reviewed-gate.json](evidence/rc11-reviewed-gate.json)); evidence cannot be transferred between binaries, because the gate binds it to artifact digests, so it was established again for the RC.12 artifacts.

## Status by gate

Scope is what the gate requires: `local`, `independent_review` or `real_staging`.

| # | Gate | Required scope | Status | Implementation | Missing evidence | Remaining blocker |
|---|---|---|---|---|---|---|
| 1 | `unit_race` | local | **Present** for RC.12 (CI) | `scripts/build-reviewed.sh` | none | none |
| 2 | `vet` | local | **Present** for RC.12 (CI) | `scripts/build-reviewed.sh` | none | none |
| 3 | `amd64_build` | local | **Present** for RC.12 (CI) | `scripts/build-reviewed.sh` | none | none |
| 4 | `arm64_build` | local | **Present** for RC.12 (CI) | `scripts/build-reviewed.sh` | none | the binary has never been executed on ARM64 hardware |
| 5 | `local_integrity` | local | **Present** for RC.12 (CI) | `scripts/integration.py` | none | none |
| 6 | `local_chaos` | local | **Present** for RC.12 (CI) | `scripts/integration.py` | none | none |
| 7 | `supported_go_build` | independent review | **Present** for RC.12 (independent build) | gate inspects the hashed bytes of both artifacts | none | none for this criterion; it is compiler evidence, not the security review of gate 17 |
| 8 | `signed_artifacts` | independent review | Missing | `scripts/sign-release.py`, gate verification with an external public key and fingerprint | a detached Ed25519 signature made with the owner's key, which must stay outside the repository | owner key and independent verification |
| 9 | `browser_live` | real staging | Missing | `scripts/browser-test.py`; CI job `browser` on a disposable runner | a run against a real staging node | real staging host |
| 10 | `wireguard_tcp_udp` | real staging | Missing | `scripts/native-mark-lab.py --wireguard`; CI matrix job | a run on real WireGuard paths between real peers | real staging hosts; not replicable on the lab host (no `wg`) |
| 11 | `xray_udp` | real staging | Missing | same lab over veth with the pinned Xray 26.11.9 (passed on the lab host) | a run on the real Iran to foreign path | real staging hosts |
| 12 | `wan_failover` | real staging | Missing | mechanism verified in loopback integration and namespace labs | a recorded failover and failback on the real topology with timings | real staging hosts |
| 13 | `session_continuity` | real staging | Missing | loopback integration records "broken existing stream not migrated"; no migration is promised | a recorded full gateway failure on real links and the resulting session state | real staging hosts; architectural limitation is recorded, not solved |
| 14 | `mtu_mss_pair` | real staging | Missing | `scripts/link-lab.py` (passed on the lab host), `scripts/paired-mtu.py` | a coordinated bilateral change with rollback on real peers | real staging hosts |
| 15 | `queue_ab` | real staging | Missing | `scripts/queue-ab-lab.py` | an A/B at 300, 600 and 1000 Mbps on the real uplink | real staging hosts; CAKE is unavailable on the lab host |
| 16 | `engine_lifecycle` | real staging | Missing | `scripts/engine-guard.py`, `scripts/engine-control.py`, CI systemd fixture; functional on real systemd since this cycle | start, stop, restart, reload, health check, upgrade and rollback of the actual engines on staging | real staging hosts with the engines installed |
| 17 | `security_review` | independent review | Missing | none; cannot be produced by the author | a review by an independent human reviewer of the final source and binaries | independent reviewer appointed by the owner |
| 18 | `upgrade_rollback` | real staging | Missing | `scripts/stage-release.py`, `signed-stage.py`, `release-switch.py`, CI signed-switch lab (passed on the lab host with two distinct real builds) | an operational upgrade and rollback on a real node with the production service | real staging host |
| 19 | `wan_300` | real staging | Missing | `scripts/acceptance-long.py`, `staging-payload.py` | at least 3600 s at 285 Mbps or more with verified integrity | real staging hosts and traffic budget |
| 20 | `wan_600` | real staging | Missing | same | at least 7200 s at 570 Mbps or more with verified integrity | real staging hosts and traffic budget |
| 21 | `wan_1000` | real staging | Missing | same | at least 86400 s at 950 Mbps or more with verified integrity (about 10.8 TB) | real staging hosts, traffic budget and owner authorization of the cost |
| 22 | `soak_168h` | real staging | Missing | `scripts/soak-record.py`, `soak-sample.sh` | 604800 s with coverage of 0.99 or more, zero unplanned restarts and verified integrity | 168 hours on dedicated staging; no shorter run counts |

## What every real-staging gate needs

One Iranian gateway and foreign exit servers in the target countries, dedicated to testing and carrying no customer traffic, installed with the signed candidate, plus owner authorization. A gate may only be declared with scope `real_staging` after the run; loopback and namespace results never count. A run on a customer production server is forbidden without explicit permission.

## What this cycle changed in the matrix

- No gate was removed, relaxed or declared passed.
- Seven defects that could have produced false evidence or blocked a gate forever were fixed: the engine lifecycle guard (gate 16 could never have run on Ubuntu 24.04), the release gate build inspection (gate 7 could have described the wrong bytes), the release gate crash on an oversized number (a crash was indistinguishable from a structured blocked result), the `paired-mtu.py` exit status (gate 14 automation could not tell a candidate from "investigate loss"), and two data-plane stability defects reachable under connection pressure (a failed accept terminated every route; a failed gateway half-close retained a stream).
- The candidate identity changed, so all evidence must be re-bound to `69a0fd7…` by a CI run.
