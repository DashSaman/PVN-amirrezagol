# RC.13 overlay D — documents

`rc13-d-documents.patch.gz`: 7 paths (6 added), +954/−104 lines. It applies last.

## What it adds

- `README.md` (rewritten): what the candidate is, how it is installed from a signed release, the
  commands, what the installer changes on a host, operator notes, the tools and their hardening,
  supported platforms, limits, a Persian summary and the table of earlier versions.
- `CHANGELOG.md` (Keep a Changelog style): `1.0.0-rc.13` — Added, Changed, Fixed, Security, and
  "Not enabled by default".
- `HISTORY.md`: the notes of the versions before RC.13, moved verbatim out of the README.
- `RELEASE-PROCEDURE.md`: what is signed, how a release is built and checked, how a user verifies
  before running, update/rollback/uninstall, how to reproduce a build.
- `ENGINES.md`: the status of every external engine with its evidence, the rules the installer and
  the manager follow, facts for a future integration, limits and unknowns.
- `XUI-INTEGRATION.md`: plan/apply/verify/rollback for X-UI panels, verified versions, security
  notes, the real-panel verification, limits.
- `RC13-READINESS.md`: what this candidate did with which evidence and what is still open — the
  single place that states the limits of the candidate (no published release, commercial
  acceptance incomplete, ARM64 untested, no RBAC in the dashboard, UDP not carried by the userspace
  tunnel, and so on).

## Statements this overlay deliberately does not make

No engine is called supported that was not run. No loopback measurement is presented as a
wide-area result. A few minutes of stability is not presented as the 168-hour soak. Multipath, the
TCP buffer size and capacity-based path selection are described as opt-in; the tree contains no
queue-discipline change, no UDP batching and no QUIC data path, and the documents say so.

## How to go back

Remove overlay D first, then C, B, A, to reproduce the RC.12 tree.
