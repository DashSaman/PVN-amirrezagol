# RC.13 overlay C — release tooling, laboratories and hardened tools

`rc13-c-tools-labs.patch.gz`: 57 paths (18 added), +4431/−216 lines. It applies after overlay B.

## What it adds

- **Release pipeline** (`scripts/release-build.py`, `scripts/release-sign.py`): a release is a
  directory of signed files — two binary archives, the source archive, the three bootstrap
  scripts, two CycloneDX SBOMs, the changelog, `SHA256SUMS`, `release-manifest.json` and its
  detached Ed25519 signature. `release-build.py` stages, packs reproducibly and verifies;
  `release-sign.py` is run by the owner on a machine that holds the key; the private key is never
  in a repository or in CI. Formats `pvnt-release-v1` and `pvnt-release-artifacts-v1`.
- **Tests of that pipeline**: `scripts/test-release.py` (39 tests) and `scripts/test-bootstrap.py`
  (19 tests) run the real scripts and commands against a local HTTPS server, including every
  refusal path (wrong key, bad signature, wrong size, wrong digest, non-HTTPS, "latest").
- **Installation lab** (`scripts/install_lab.py`): on a disposable host, 57 assertions from a signed
  release over the real bootstrap scripts to a clean host, and a restart scenario with 4 + 19
  assertions. It refuses hosts that are not disposable.
- **X-UI tools**: `scripts/xui-plan.py` (offline plan), `scripts/xui-apply.py`
  (`show|apply|verify|rollback`, dry run by default, backup before every change) and
  `scripts/xui_lab.py` (a real panel in an isolated lab).
- **Hardened readers** (`scripts/inputguard.py`): strict and bounded input for every evidence and
  configuration reader. Fixes: `soak-record.py`, `quality-history.py` and `central-history.py` ended
  in a traceback on an integer too large for a float and accepted duplicate JSON keys;
  `production-preflight.py`, `t6-audit.py` and `split-kernel.py` read input without a size limit;
  four tools used `hashlib.file_digest` (Python 3.11) and failed on Python 3.10; ten scripts had
  lost their executable bit.
- **Measurement**: `benchmark.py` takes process CPU from the kernel's per-process CPU clock and
  keeps the tick counters as a cross-check (a disagreement beyond 5 percent or 0.1 s makes the run
  invalid instead of printing PASS); `scripts/clockstep.py`; `scripts/make-pki.sh` backdates
  certificates by one hour, verifies each one and fails clearly after one retry.
- **Workflow of the source repository** (`.github/workflows/ci.yml`): one portable job.

## Tests (2026-12-11)

The 40 suites `scripts/test-*.py` (without the opt-in `*-local.py`) passed on Python 3.10.12 as
root and on 3.12.3. ShellCheck 0.11.0 (severity warning and above): no finding in `scripts/`,
`deploy/`, `manager/`, `installer/`. `installer/generate.py --check`: the generated scripts equal
their core.

## Resource bounds

The release tools and laboratories run only when invoked, on loopback addresses, and clean up
what they created. They add no dependency beyond Python 3.10, `openssl`, `curl` and Go (to build
the binary under test).

## Limits

Loopback evidence only: nothing in this overlay is a statement about a wide-area network. The
laboratories need a disposable host; a laboratory key authorises no release.

## How to go back

Remove overlay C with the others (order D, C, B, A) to reproduce the RC.12 tree. No runtime
configuration of the controller depends on this overlay.
