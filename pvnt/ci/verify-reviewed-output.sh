#!/usr/bin/env bash
# CI-only: independently reconstruct and bind both architecture binaries
# to the exact clean source revision. Does not confer commercial approval.
set -euo pipefail
: "${GITHUB_WORKSPACE:?checkout path required}"
: "${RUNNER_TEMP:?temporary directory required}"
src="$RUNNER_TEMP/pvnt-source"
out="$RUNNER_TEMP/review"
test -d "$src"
test -d "$out"
revision="$(git -C "$src" rev-parse HEAD)"
tree="$(git -C "$src" rev-parse 'HEAD^{tree}')"
test -z "$(git -C "$src" status --porcelain --untracked-files=no)"
second="$(mktemp -d "$RUNNER_TEMP/pvnt-reconstruct.XXXXXXXX")"
(
  export RUNNER_TEMP="$second"
  bash "$GITHUB_WORKSPACE/pvnt/ci/reconstruct-reviewed-source.sh"
)
test "$revision" = "$(git -C "$second/pvnt-source" rev-parse HEAD)"
test "$tree" = "$(git -C "$second/pvnt-source" rev-parse 'HEAD^{tree}')"
declare -A binaries=()
while IFS= read -r -d '' file; do
  info="$(go version -m "$file" 2>/dev/null)" || continue
  grep -Fqx $'\tbuild\tGOOS=linux' <<<"$info" || continue
  arch=""
  for candidate in amd64 arm64; do
    if grep -Fqx $'\tbuild\tGOARCH='"$candidate" <<<"$info"; then arch="$candidate"; fi
  done
  test -n "$arch" || continue
  test -z "${binaries[$arch]:-}"
  grep -Fqx $'\tbuild\tvcs.revision='"$revision" <<<"$info"
  grep -Fqx $'\tbuild\tvcs.modified=false' <<<"$info"
  binaries[$arch]="$file"
done < <(find "$out" -type f -print0)
test "${#binaries[@]}" -eq 2
git -C "$src" archive --format=tar "$revision" | gzip -n > "$out/pvnt-reviewed-source.tar.gz"
git -C "$second/pvnt-source" archive --format=tar "$revision" | gzip -n > "$second/source.tar.gz"
cmp "$out/pvnt-reviewed-source.tar.gz" "$second/source.tar.gz"
{
  printf 'workflow_commit=%s\n' "$(git -C "$GITHUB_WORKSPACE" rev-parse HEAD)"
  printf 'source_revision=%s\nsource_tree=%s\n' "$revision" "$tree"
  printf 'scope=unsigned_review_not_commercial_approval\n'
  for arch in amd64 arm64; do
    digest="$(sha256sum "${binaries[$arch]}")"
    printf 'linux_%s_sha256=%s\n' "$arch" "${digest%% *}"
  done
  digest="$(sha256sum "$out/pvnt-reviewed-source.tar.gz")"
  printf 'source_archive_sha256=%s\n' "${digest%% *}"
} | tee "$out/reconstruction-receipt.txt"
