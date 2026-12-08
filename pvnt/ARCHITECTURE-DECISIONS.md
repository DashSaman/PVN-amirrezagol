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
