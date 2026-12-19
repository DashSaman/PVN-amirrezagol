#!/usr/bin/env bash
# Reconstruct the same reviewed source in every disposable CI job.
# No installation, privileged commands or deployment.
set -euo pipefail
: "${GITHUB_WORKSPACE:?checkout path required}"
: "${RUNNER_TEMP:?temporary directory required}"
cd "$GITHUB_WORKSPACE"
test -d "$RUNNER_TEMP"
test ! -e "$RUNNER_TEMP/pvnt-source"
test ! -L "$RUNNER_TEMP/pvnt-source"
# Verify every uncompressed overlay and the browser harness by its Git blob ID.
test "$(git hash-object --no-filters 'pvnt/patches/rc10-wireguard-stdin.patch')" = '8ab8debb25fddcb73a43bf2f2bb9db2a23bf4b5e'
test "$(git hash-object --no-filters 'pvnt/patches/rc10-acceptance-compare.patch')" = 'd295f72771591004233dc14b6c89d6aa075106f3'
test "$(git hash-object --no-filters 'pvnt/tests/browser-test.py')" = '5734cffdaeaca1d74b1413b15109c056efad29a3'
test "$(git hash-object --no-filters 'pvnt/patches/rc10-runtime-freshness.patch')" = '50d01fcef10d07867b21291c8d1bc8faf0f1498b'
test "$(git hash-object --no-filters 'pvnt/patches/rc10-mptcp-required.patch')" = '836b3a098b2e491350c077200fb323889f3f3bcd'
test "$(git hash-object --no-filters 'pvnt/patches/rc10-mptcp-mss.patch')" = '52c96437142724ef0c3fae4b4c7e3b26ac721753'
test "$(git hash-object --no-filters 'pvnt/patches/rc10-pin-canary.patch')" = '6e621b474592480cac04e59a17c69c227b717fff'
echo 'ebb6ac2af33422ee04535d128c8df949babfaa5f59789bfee5359f79c7e290c9  pvnt/source-history.bundle' | sha256sum -c -
git clone -b main pvnt/source-history.bundle "$RUNNER_TEMP/pvnt-source"
test "$(git -C "$RUNNER_TEMP/pvnt-source" rev-parse HEAD)" = '2100376057bcdba54a5d324fa3fd3f2d370b0565'
gzip -dc pvnt/patches/rc10-hardening.patch.gz > "$RUNNER_TEMP/hardening.patch"
echo "36ec5c194727afec8f0877a919e70d3d01d13ef71b11a06bce7119b048b4d46a  $RUNNER_TEMP/hardening.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$GITHUB_WORKSPACE/pvnt/patches/rc10-wireguard-stdin.patch" "$RUNNER_TEMP/hardening.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$GITHUB_WORKSPACE/pvnt/patches/rc10-wireguard-stdin.patch" "$RUNNER_TEMP/hardening.patch"
gzip -dc pvnt/patches/rc10-soak-performance.patch.gz > "$RUNNER_TEMP/soak-performance.patch"
echo "81d7a19ed0a5a54bdccc378da015cf84076721eca54f94db5ec34c7c742597d3  $RUNNER_TEMP/soak-performance.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/soak-performance.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/soak-performance.patch"
gzip -dc pvnt/patches/rc10-evidence-identity.patch.gz > "$RUNNER_TEMP/evidence-identity.patch"
echo "a906fd93a9c72d42baf8216a233622e6d3fc5d02ad883a729d894ce48ffb753a  $RUNNER_TEMP/evidence-identity.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/evidence-identity.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/evidence-identity.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$GITHUB_WORKSPACE/pvnt/patches/rc10-acceptance-compare.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$GITHUB_WORKSPACE/pvnt/patches/rc10-acceptance-compare.patch"
cp "$GITHUB_WORKSPACE/pvnt/tests/browser-test.py" "$RUNNER_TEMP/pvnt-source/scripts/browser-test.py"
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$GITHUB_WORKSPACE/pvnt/patches/rc10-runtime-freshness.patch" "$GITHUB_WORKSPACE/pvnt/patches/rc10-mptcp-required.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$GITHUB_WORKSPACE/pvnt/patches/rc10-runtime-freshness.patch" "$GITHUB_WORKSPACE/pvnt/patches/rc10-mptcp-required.patch"
gzip -dc pvnt/patches/rc10-mptcp-engine.patch.gz > "$RUNNER_TEMP/mptcp-engine.patch"
echo "5868007b0201e74966837dd8b0b0b6fe4cdee3aa9b24b19a32c929a367885fd1  $RUNNER_TEMP/mptcp-engine.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/mptcp-engine.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/mptcp-engine.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$GITHUB_WORKSPACE/pvnt/patches/rc10-mptcp-mss.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$GITHUB_WORKSPACE/pvnt/patches/rc10-mptcp-mss.patch"
gzip -dc pvnt/patches/rc10-mptcp-mtls.patch.gz > "$RUNNER_TEMP/mptcp-mtls.patch"
echo "31a4a89d74dddcad079dc6b4dda701bd97c952b3e635642d2153be9725e01f93  $RUNNER_TEMP/mptcp-mtls.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/mptcp-mtls.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/mptcp-mtls.patch"
gzip -dc pvnt/patches/rc10-adaptive-growth.patch.gz > "$RUNNER_TEMP/adaptive-growth.patch"
echo "67df15973ee5ebf20d3dbd102074019d710b19c2222d33d67093e2fc42b9bdb9  $RUNNER_TEMP/adaptive-growth.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/adaptive-growth.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/adaptive-growth.patch"
gzip -dc pvnt/patches/rc10-kernel-queue.patch.gz > "$RUNNER_TEMP/kernel-queue.patch"
echo "9f388427f90e32dd4bea4bb8fd146c1ee0f648bc6ea9c982c673af1505cfe57a  $RUNNER_TEMP/kernel-queue.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/kernel-queue.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/kernel-queue.patch"
gzip -dc pvnt/patches/rc10-capacity-engine.patch.gz > "$RUNNER_TEMP/capacity-engine.patch"
echo "0ce9eb158cc089b2ccf8b573eb84d3c8bbe5e36dd737a16ae28831df285c3f1b  $RUNNER_TEMP/capacity-engine.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/capacity-engine.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/capacity-engine.patch"
gzip -dc pvnt/patches/rc10-capacity-benchmark.patch.gz > "$RUNNER_TEMP/capacity-benchmark.patch"
echo "05a0adcb070331da653ce566f7b58c871932d55b7f487ff5d62b70c43f5ee3ce  $RUNNER_TEMP/capacity-benchmark.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/capacity-benchmark.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/capacity-benchmark.patch"
gzip -dc pvnt/patches/rc10-buffer-preserve.patch.gz > "$RUNNER_TEMP/buffer-preserve.patch"
echo "a503fbe00b333ae6af04dab1987ec1bf14dfb12f6b07746f37557a790fe6f4d0  $RUNNER_TEMP/buffer-preserve.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/buffer-preserve.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/buffer-preserve.patch"
gzip -dc pvnt/patches/rc10-paced-benchmark.patch.gz > "$RUNNER_TEMP/paced-benchmark.patch"
echo "100be5031aa230f2c42ef13435ee34aff29cd1680c1c313f5edf93b78d2e4059  $RUNNER_TEMP/paced-benchmark.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/paced-benchmark.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/paced-benchmark.patch"
gzip -dc pvnt/patches/rc10-release-journal.patch.gz > "$RUNNER_TEMP/release-journal.patch"
echo "95273e1cf66d06a567ec2ef6a10d9437bbfeec923489ed98a71c686e042c3034  $RUNNER_TEMP/release-journal.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/release-journal.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/release-journal.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$GITHUB_WORKSPACE/pvnt/patches/rc10-pin-canary.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$GITHUB_WORKSPACE/pvnt/patches/rc10-pin-canary.patch"
gzip -dc pvnt/patches/rc10-capacity-advice.patch.gz > "$RUNNER_TEMP/capacity-advice.patch"
echo "e77407b14f1eb26bee74868b55bb3481406a706e4108bf282f4757b652846e08  $RUNNER_TEMP/capacity-advice.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/capacity-advice.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/capacity-advice.patch"
gzip -dc pvnt/patches/rc10-udp-burst.patch.gz > "$RUNNER_TEMP/udp-burst.patch"
echo "763c975cb1a32cd8aa41e7441f87e1491a727b1fc1795ea3b5fc2b9e44afe41e  $RUNNER_TEMP/udp-burst.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/udp-burst.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/udp-burst.patch"
gzip -dc pvnt/patches/rc10-report-strict.patch.gz > "$RUNNER_TEMP/report-strict.patch"
echo "30c040e5a653c546341c13bb8e5cb3e280b1125ab443511099235feb4309077b  $RUNNER_TEMP/report-strict.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/report-strict.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/report-strict.patch"
gzip -dc pvnt/patches/rc11-signature-gate.patch.gz > "$RUNNER_TEMP/signature-gate.patch"
echo "a41f4eb49032e3fa9506c0ed529e9d69b07b39ceea3e38f8187b83dc5029c31a  $RUNNER_TEMP/signature-gate.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/signature-gate.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/signature-gate.patch"
gzip -dc pvnt/patches/rc11-staging-payload.patch.gz > "$RUNNER_TEMP/staging-payload.patch"
echo "9f9419b641bb31ee228e0de68cbb46a5b3f616a7a6248d8e60e186f511885638  $RUNNER_TEMP/staging-payload.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/staging-payload.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/staging-payload.patch"
gzip -dc pvnt/patches/rc11-wan-interval.patch.gz > "$RUNNER_TEMP/wan-interval.patch"
echo "edd408da0f44fdc4b7450852b2a9474e1570b7173483967aee34c4d8d290887d  $RUNNER_TEMP/wan-interval.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/wan-interval.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/wan-interval.patch"
gzip -dc pvnt/patches/rc11-dial-recheck.patch.gz > "$RUNNER_TEMP/dial-recheck.patch"
echo "9365b703ef201d4660a36950d12b21220e212891588e8385a96e532b46bef061  $RUNNER_TEMP/dial-recheck.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/dial-recheck.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/dial-recheck.patch"
gzip -dc pvnt/patches/rc11-relay-buffer.patch.gz > "$RUNNER_TEMP/relay-buffer.patch"
echo "ba2dd3b35e8ca001e605ded3c19dcb25e55102b1905fb2954ae531fea83e63b5  $RUNNER_TEMP/relay-buffer.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/relay-buffer.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/relay-buffer.patch"
gzip -dc pvnt/patches/rc11-queue-udp-evidence.patch.gz > "$RUNNER_TEMP/queue-udp-evidence.patch"
echo "07090eeeb7331eeadfc3d7b9ac2f0b649ea559113425c2c8d00225e76f554cf3  $RUNNER_TEMP/queue-udp-evidence.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/queue-udp-evidence.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/queue-udp-evidence.patch"
gzip -dc pvnt/patches/rc12-engine-lifecycle.patch.gz > "$RUNNER_TEMP/engine-lifecycle.patch"
echo "cbf9da3c2356320b3ee7f9c66a5282a63860201a60233ae9cfd1b20981f231e1  $RUNNER_TEMP/engine-lifecycle.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/engine-lifecycle.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/engine-lifecycle.patch"
gzip -dc pvnt/patches/rc12-data-plane-resilience.patch.gz > "$RUNNER_TEMP/data-plane-resilience.patch"
echo "6f706ff87bbd23f8dd9f7141604002391a26ebb71c7e7bc8f1b55aca2c94a915  $RUNNER_TEMP/data-plane-resilience.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/data-plane-resilience.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/data-plane-resilience.patch"
gzip -dc pvnt/patches/rc12-policy-state-hardening.patch.gz > "$RUNNER_TEMP/policy-state-hardening.patch"
echo "7642eb29b1a52fc0651f986e42a0ecc549a6f47a32990a7b24ee40ffdc7fb29f  $RUNNER_TEMP/policy-state-hardening.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/policy-state-hardening.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/policy-state-hardening.patch"
gzip -dc pvnt/patches/rc12-gate-tooling.patch.gz > "$RUNNER_TEMP/gate-tooling.patch"
echo "bb3ebda8356289eaebc5f369ffa750d24d71db26873d5509278274c7881784ea  $RUNNER_TEMP/gate-tooling.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/gate-tooling.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/gate-tooling.patch"
gzip -dc pvnt/patches/rc13-a-controller.patch.gz > "$RUNNER_TEMP/a-controller.patch"
echo "512bea7d08a40cff78e321df5587593e78204fb2e9cc98bb799d011e7e1f68f1  $RUNNER_TEMP/a-controller.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/a-controller.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/a-controller.patch"
gzip -dc pvnt/patches/rc13-b-manager-installer.patch.gz > "$RUNNER_TEMP/b-manager-installer.patch"
echo "e8e744f0d943b61e91686c3a201f9defa61b2af6988b68c4365ae5bc69626833  $RUNNER_TEMP/b-manager-installer.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/b-manager-installer.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/b-manager-installer.patch"
gzip -dc pvnt/patches/rc13-c-tools-labs.patch.gz > "$RUNNER_TEMP/c-tools-labs.patch"
echo "8affde990caf5729275c6db7770ca8699c745568020dd86f75091596f5e648a1  $RUNNER_TEMP/c-tools-labs.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/c-tools-labs.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/c-tools-labs.patch"
gzip -dc pvnt/patches/rc13-d-documents.patch.gz > "$RUNNER_TEMP/d-documents.patch"
echo "8860999202923615347272b4c5b6aeaf865a5af065a9aa50b34060ecd110f23c  $RUNNER_TEMP/d-documents.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/d-documents.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/d-documents.patch"
gzip -dc pvnt/patches/rc14-a-controller.patch.gz > "$RUNNER_TEMP/rc14-a-controller.patch"
echo "a803e75ca8462cc94c999dc0492946dfa915e6fd4ba389ebe62c595940c9ccac  $RUNNER_TEMP/rc14-a-controller.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/rc14-a-controller.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/rc14-a-controller.patch"
gzip -dc pvnt/patches/rc14-b-manager-installer.patch.gz > "$RUNNER_TEMP/rc14-b-manager-installer.patch"
echo "a3d231225afa2ca79301486d9dee3203d06d9799b70e5ccf9e894b24009681e4  $RUNNER_TEMP/rc14-b-manager-installer.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/rc14-b-manager-installer.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/rc14-b-manager-installer.patch"
gzip -dc pvnt/patches/rc14-c-tools-labs.patch.gz > "$RUNNER_TEMP/rc14-c-tools-labs.patch"
echo "38a80f2f2834a943a112c674575ec46a1dac444f6678bae2ea6bc1e759681911  $RUNNER_TEMP/rc14-c-tools-labs.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/rc14-c-tools-labs.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/rc14-c-tools-labs.patch"
gzip -dc pvnt/patches/rc14-d-documents.patch.gz > "$RUNNER_TEMP/rc14-d-documents.patch"
echo "7885fac40c9be0b1d94ae618811bfc7834d7237ce3b7523b52232aa21d6041db  $RUNNER_TEMP/rc14-d-documents.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/rc14-d-documents.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/rc14-d-documents.patch"
gzip -dc pvnt/patches/rc15-delivery.patch.gz > "$RUNNER_TEMP/rc15-delivery.patch"
echo "6e66abb53328e52d941b62d6e2f836f5c647d2ca2863e4ecb08b1bda87ae419b  $RUNNER_TEMP/rc15-delivery.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --check "$RUNNER_TEMP/rc15-delivery.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply "$RUNNER_TEMP/rc15-delivery.patch"
git -C "$RUNNER_TEMP/pvnt-source" add -A
test "$(git -C "$RUNNER_TEMP/pvnt-source" write-tree)" = 'e9122aa9de499318b9e467f0d3228ddf001f0e1e'
git -C "$RUNNER_TEMP/pvnt-source" diff --cached --check
GIT_AUTHOR_DATE=2026-12-16T00:00:00Z GIT_COMMITTER_DATE=2026-12-16T00:00:00Z git -C "$RUNNER_TEMP/pvnt-source" -c user.name='PVNT isolated CI' -c user.email='pvnt-ci@example.invalid' -c commit.gpgsign=false commit -m 'Verified RC.10 to RC.15 review overlays'
git -C "$RUNNER_TEMP/pvnt-source" rev-parse HEAD
test -z "$(git -C "$RUNNER_TEMP/pvnt-source" status --porcelain)"

# Keep the verified RC.15 source commit as the parent of the quality update.
gzip -dc pvnt/patches/rc16-quality.patch.gz > "$RUNNER_TEMP/rc16-quality.patch"
echo "6ee10ba911a9c272a497cda3c3ad0108b2d1d866790f90de8ee4a62aae3cf9a1  $RUNNER_TEMP/rc16-quality.patch" | sha256sum -c -
git -C "$RUNNER_TEMP/pvnt-source" apply --index --check "$RUNNER_TEMP/rc16-quality.patch"
git -C "$RUNNER_TEMP/pvnt-source" apply --index "$RUNNER_TEMP/rc16-quality.patch"
git -C "$RUNNER_TEMP/pvnt-source" diff --cached --check
test "$(git -C "$RUNNER_TEMP/pvnt-source" write-tree)" = '08a625a9874e5e5d843ca607f3e06e506e7120c8'
GIT_AUTHOR_DATE=2026-12-19T00:00:00Z GIT_COMMITTER_DATE=2026-12-19T00:00:00Z git -C "$RUNNER_TEMP/pvnt-source" -c user.name='PVNT isolated CI' -c user.email='pvnt-ci@example.invalid' -c commit.gpgsign=false commit -m 'Verified RC.16 link quality and failover'
git -C "$RUNNER_TEMP/pvnt-source" rev-parse HEAD
test -z "$(git -C "$RUNNER_TEMP/pvnt-source" status --porcelain)"
