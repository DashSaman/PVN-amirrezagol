#!/usr/bin/env bash
# Reconstruct the exact unsigned RC.17 preview from the pinned signed RC.16 source.
# This script only reconstructs source, never installs, starts or changes services.
set -euo pipefail
test -n "$GITHUB_WORKSPACE"
test -n "$RUNNER_TEMP"
cd "$GITHUB_WORKSPACE"
bash pvnt/ci/reconstruct-reviewed-source.sh
source_dir="$RUNNER_TEMP/pvnt-source"
test "$(git -C "$source_dir" rev-parse HEAD)" = 'ee1859e59e0c51a2e15fd9e104da6937f0f0fe51'
test "$(git -C "$source_dir" rev-parse 'HEAD^{tree}')" = '08a625a9874e5e5d843ca607f3e06e506e7120c8'
gzip -dc pvnt/patches/rc17-safety.patch.gz > "$RUNNER_TEMP/rc17-safety.patch"
echo "bfedab3198989d4bafc3dc8a8dc30094cb6b721efa108cda650fc43379be8555  $RUNNER_TEMP/rc17-safety.patch" | sha256sum -c -
git -C "$source_dir" apply --index --check "$RUNNER_TEMP/rc17-safety.patch"
git -C "$source_dir" apply --index "$RUNNER_TEMP/rc17-safety.patch"
git -C "$source_dir" diff --cached --check
test "$(git -C "$source_dir" write-tree)" = 'f0e6b227e3e8a2c4820120ad293f58dcf6e17f31'
GIT_AUTHOR_DATE=2026-12-20T02:03:39+03:30 GIT_COMMITTER_DATE=2026-12-20T02:03:39+03:30 \
  git -C "$source_dir" -c user.name='PVNT local validation' -c user.email='pvnt-local@localhost' -c commit.gpgsign=false commit -m 'Add opt-in runtime path preference, adaptive health and measured recovery for local RC17 review'
test "$(git -C "$source_dir" rev-parse HEAD)" = 'eff447db10d0b481393ff82e25d11beb6a5ffdc9'
test -z "$(git -C "$source_dir" status --porcelain)"
printf '%s\n' 'Exact RC.17 preview source reconstructed.'
