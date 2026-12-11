# Release readiness

**RC.13, 2026-12-11:** this repository delivers the source of `1.0.0-rc.13` now (integrated revision `633beb9b303b7dfdb18c8dc4be8f26873f29f157`). The text below still describes RC.12; the commit that binds the RC.13 evidence to its CI run replaces it.

Recorded 2026-12-09, after the RC.12 review cycle and its CI run.

## Verdict

**Not production ready. Do not merge to `main`, do not publish a stable release, do not install on a customer server.**

| Question | Answer |
|---|---|
| Commercial acceptance of the new candidate (`69a0fd7…`) | 7 of 22, bound to CI run [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) |
| Best verified state of the project | 7 of 22, bound to this candidate |
| Known critical defects in the new candidate | none known after this cycle |
| CI of the new revision | 19 of 19 jobs green; the reviewed build is byte-identical to the lab build |
| Independent security review | not done |
| Official release signature | not done |
| Real staging evidence (WAN, engines, queues, MTU, upgrade, soak) | none |

## What is ready

- Four verified overlay patches with regression tests, registered in the official reconstruction script and reconstructible to one deterministic source revision.
- A candidate whose local checks are all green on the lab host: race, vet, vulnerability scan, both builds, Python suites, loopback integration, seven privileged namespace regressions, fuzzing without crasher, the real systemd lifecycle.
- A lab resource baseline of the official binary, idle and under paced loopback load ([TEST-RESULTS.md](TEST-RESULTS.md), Resource results). It is loopback evidence and says nothing about WAN capacity.
- A software bill of materials per target, validated against the CycloneDX schema ([rc12-sbom.md](evidence/rc12-sbom.md)). It is not signed, and CI does not regenerate it yet.
- Documentation of state: [ACCEPTANCE-MATRIX.md](ACCEPTANCE-MATRIX.md), [TEST-RESULTS.md](TEST-RESULTS.md), [TASKS.md](TASKS.md), [KNOWN-ISSUES.md](KNOWN-ISSUES.md), [ARCHITECTURE-DECISIONS.md](ARCHITECTURE-DECISIONS.md).

## What must happen before the verdict can change, in order

1. **Push and green CI: done on 2026-12-09.** Run [48307954428](https://github.com/DashSaman/PVN-amirrezagol/actions/runs/48307954428) shows 19 of 19 jobs, including the repaired `systemd-lifecycle-fixture`. The gate on its evidence returns 7 of 22.
2. **Independent security review** of the final source and binaries by a reviewer who is not the author.
3. **Real staging evidence** for the thirteen `real_staging` gates on dedicated hosts: browser, WireGuard and Xray UDP, WAN failover, session continuity, paired MTU and MSS, queue A/B, engine lifecycle, upgrade and rollback, 300, 600 and 1000 Mbps, then the 168-hour soak. Each needs owner authorization and a traffic budget.
4. **Signing** with the owner's Ed25519 key kept outside the repository, verified against a public key whose fingerprint comes from a separate channel. A CI test signature is never a release signature.
5. **Owner sign-off** on the final acceptance report. The gate returns `ready_for_independent_signoff` at most; it never publishes, installs or approves on its own.

## Upgrade notes for the candidate

- A policy state file that was not written by the controller must be made owner-only (mode 0600, service account) before upgrading, or the controller refuses to load it (ADR-04).
- A TLS private key readable by group or others now produces a startup warning (ADR-05); the service still starts.
- `paired-mtu.py` returns exit code 1 for "investigate loss" and for a legacy-only review; automation that relied on exit code 0 must be updated.
- No configuration format changed. No new dependency, service or kernel setting was added.

## Rollback

Reverting to the previous candidate means removing the four RC.12 overlays from the reconstruction script; the base bundle is unchanged (`ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9`), so the previous integrated revision `db38f228…` and its binaries can be rebuilt at any time.
