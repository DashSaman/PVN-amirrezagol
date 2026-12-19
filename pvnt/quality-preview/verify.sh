#!/usr/bin/env bash
# Laboratory only. No package installation, production configuration or live endpoint.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
work=$(mktemp -d)
echo "Isolated checkout and logs: $work"
export GITHUB_WORKSPACE="$root" RUNNER_TEMP="$work"
export GOTOOLCHAIN=local
export GOMAXPROCS=${GOMAXPROCS:-2}
bash "$root/pvnt/ci/reconstruct-reviewed-source.sh" >"$work/reconstruct.log" 2>&1 || { tail -20 "$work/reconstruct.log";exit 1; }
cd "$work/pvnt-source"
test "$(git rev-parse 'HEAD^{tree}')" = e9122aa9de499318b9e467f0d3228ddf001f0e1e
echo "ea0aded9e54aa1ca3bfeb02f7440cd3ec1aae4df5eef752133c2dcd64e232198  $here/core.patch" | sha256sum -c -
git apply --index --check "$here/core.patch"
git apply --index "$here/core.patch"
git diff --cached --check
test "$(git write-tree)" = 055ea9601ffcc7e27835737ee3452751519b41cc
echo "Verified preview source tree"
if [ "${1:-}" = --source-only ];then exit 0;fi
for arch in amd64 arm64;do
  CGO_ENABLED=0 GOOS=linux GOARCH=$arch go build -trimpath -buildvcs=false -ldflags '-s -w' -o "$work/pvnt-linux-$arch" .
done
(cd "$work"; sha256sum pvnt-linux-*)
for package in . quic;do
  (cd "$package"; go test -count=1 ./...; go vet ./...; CGO_ENABLED=1 go test -race -count=1 ./...)
done
go test -run 'Test(IdleRelayWorkers|SilentGateway|GroupedMTLS|QualityDatagrams)' -count=3 -v .
go test -run '^$' -bench 'Benchmark(FourPathOrderStack|GroupedPathOrderStack|QualityRandomRelay)$' -benchmem -count=5 .
