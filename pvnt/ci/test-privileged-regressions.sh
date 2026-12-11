#!/usr/bin/env bash
# GitHub-hosted disposable runner only. Never run on a traffic VPS.
set -euo pipefail
: "${RUNNER_TEMP:?temporary directory required}"
: "${GITHUB_ACTIONS:?GitHub Actions required}"
test "$GITHUB_ACTIONS" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
src="$RUNNER_TEMP/pvnt-source"
out="$RUNNER_TEMP/review"
work="$(mktemp -d "$RUNNER_TEMP/pvnt-privileged.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
(cd "$src"; go test -race -c -o "$work/regression.test" .)
install -m 755 "$out/pvnt-linux-amd64" "$work/pvnt-linux-amd64"
cd "$work"
names=(
  TestKernelRouteNamespace
  TestNetlinkNamespaceEvent
  TestNativeLookupWrongTableNamespace
  TestNativeMutationNamespace
  TestNativeOwnershipNamespace
  TestStartupOccupiedEchoPreservesRouteNamespace
  TestKernelForeignRouteConflictNamespace
  TestKernelForeignRuleConflictNamespace
)
for name in "${names[@]}"; do
  # Each invocation gets a fresh network namespace, including the routing table.
  # Explicitly verify that the child does not share the parent network namespace.
  parent_ns="$(readlink /proc/self/ns/net)"
  sudo unshare -n -- bash -c '
    set -euo pipefail
    test "$(readlink /proc/self/ns/net)" != "$1"
    export PVNT_ISOLATED_NETNS_TEST=yes
    exec "$2" -test.v -test.count=1 -test.run="^$3$" -test.timeout=30s
  ' bash "$parent_ns" "$work/regression.test" "$name" 2>&1 | tee "$out/privileged-$name.txt"
  grep -Fq -- "--- PASS: $name (" "$out/privileged-$name.txt"
done
name=TestObserverCrossUID
parent_ns="$(readlink /proc/self/ns/net)"
sudo unshare -n -- bash -c '
  set -euo pipefail
  test "$(readlink /proc/self/ns/net)" != "$1"
  ip link set lo up
  export PVNT_OBSERVER_INTEGRATION=yes
  exec "$2" -test.v -test.count=1 -test.run="^$3$" -test.timeout=30s
' bash "$parent_ns" "$work/regression.test" "$name" 2>&1 | tee "$out/privileged-$name.txt"
grep -Fq -- "--- PASS: $name (" "$out/privileged-$name.txt"
printf '%s\n' 'All nine formerly skipped privileged regressions passed in separate network namespaces; observer tested against exact reviewed amd64 binary.' | tee "$out/privileged-summary.txt"
