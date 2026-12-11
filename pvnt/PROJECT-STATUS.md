# Project status

**RC.13, 2026-12-11:** this repository delivers the source of `1.0.0-rc.13` now (integrated revision `633beb9b303b7dfdb18c8dc4be8f26873f29f157`). The text below still describes RC.12; the commit that binds the RC.13 evidence to its CI run replaces it.

Recorded 2026-12-09, after the RC.12 review cycle and its CI run.

## Where the project is

PVNetwork Tunnel is a Go controller with an embedded dashboard, a central fleet server, a read-only observer and a kernel routing controller, delivered as a base source bundle plus verified overlays. The project is an engineering candidate under review. It is **not** production ready.

| Item | State |
|---|---|
| Branch | `pvnt-review-rc11-hardening` |
| Remote HEAD at the start of this cycle | `b31c9112794aee0387d260e076e1095a72a8c35a` |
| Integrated source before this cycle | `db38f2284c0a364f67fd56415b6e3733a0a279f5` |
| Integrated source after this cycle | `69a0fd7e21b3de3395596f4aa6f866b4ba0b375b` |
| Overlays added | 4: engine lifecycle, data plane resilience, policy state hardening, gate tooling |
| Base bundle | unchanged, SHA-256 `ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9` |
| Commercial acceptance | 7 of 22 for the new candidate, bound to CI run [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) |
| CI of the new revision | [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428): 19 of 19 jobs green; the reviewed build is byte-identical to the lab build |
| Local and remote HEAD | `e16ea4cfd3b76fe559f0fbf74cefe2aa1dd34b18`, pushed on 2026-12-09 |
| Production ready | no |

## What this cycle did

1. Diagnosed the failing CI job `systemd-lifecycle-fixture`. Root cause: a job can start before the runner has finished booting, and `is-system-running` then reports `starting`, which the fixture refused. Reproduced on a real systemd.
2. Found and fixed a product defect behind it: the engine lifecycle guard refused every unit on Ubuntu 24.04 because it expected `Job=0` where systemd prints an empty value.
3. Ran four parallel read-only reviews (data plane, path selection and routing policy, management plane security, release tooling) over the whole source. Fifteen review findings plus two defects from the CI diagnosis: eight fixed as defects, two improved, four open or accepted, three rejected or disproved after verification.
4. Delivered the fixes as four verified overlays with regression tests, reconstructed the candidate with the official script and re-ran every check that the lab host can run.
5. Ran the unmodified release gate on the new candidate and recorded the real result.
6. Wrote the status documents the project did not have: task backlog, acceptance matrix, test results, architecture decisions, known issues, release readiness.
7. Measured the resource baseline of the official binary in the lab: 45 minutes idle with all routes up, then paced loopback at 300, 600 and 1000 Mbps. Idle, the edge used 1.11 percent of one core with 18.8 MiB peak RSS and each gateway 0.13 percent with 15.1 MiB at most. Under load, edge and gateway together used 14, 28 and 43 percent of one core at those rates and stayed below 16 MiB each. Loopback only: it says nothing about WAN capacity.
8. Produced a software bill of materials for both targets (CycloneDX 1.6, validated): no third-party Go module is in either binary.

## Review findings and their outcome

| Finding | Severity as reported | Outcome |
|---|---|---|
| systemd fixture refuses a boot in progress | CI failure | fixed, T-01 |
| Engine guard refuses every real unit | high (found while running the fixture) | fixed, T-02 |
| A failed accept terminates every route | medium | fixed, T-03 |
| Gateway relay ignores a failed half-close | low | fixed, T-04 |
| Policy state file read without ownership checks | medium | fixed, T-06 |
| Release gate inspects bytes other than the hashed ones | high | fixed, T-08 |
| Oversized integer crashes the gates | low | fixed in the three gates, T-09; recorders open |
| `paired-mtu.py` exit status hides the decision | low | fixed, T-10 |
| Harness can wait forever on a hung candidate | low | fixed, T-11 |
| TLS key permissions never looked at | low | startup warning, T-07 |
| Panel policy changes lack a durable audit record | medium | open, design decision needed |
| Kernel controller cannot remove foreign content in its ranges | low | accepted; alert proposed |
| Unbounded reads in local operator tools | low | accepted |
| Probes answered during kernel-run teardown | suspected | open, not reproduced |
| Central without `access_file` is unauthenticated | medium as reported | not a defect: loopback-only, GET-only, documented |
| Telegram token and an ambient proxy | low as reported | not a defect for HTTPS; a direct connection would break alerts where a proxy is required |
| Rule protocol `boot` rejected by the ownership check | suspected | disproved on iproute2 6.1.0 |

## Topology and target

One Iranian gateway, several foreign exits (Germany, Turkey, Finland, USA, extensible), several servers per country, independent routes and an automatic group that selects only among permitted destinations. Example configurations are in the source under `examples/`. Target host: two shared vCPU, 4 GiB RAM, 300 Mbps to 1 Gbps. None of the WAN targets has been measured on real hardware.

## Next executable steps

1. Owner: appoint an independent security reviewer and provide the staging hosts.
2. Run the real-staging gates in the order given in [RELEASE-READINESS.md](RELEASE-READINESS.md).
3. RC.13 cycle: close the open software issues in [KNOWN-ISSUES.md](KNOWN-ISSUES.md) and build the installer and manager.
