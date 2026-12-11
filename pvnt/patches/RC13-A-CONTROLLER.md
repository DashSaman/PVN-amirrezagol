# RC.13 overlay A — the controller and its embedded panel

`rc13-a-controller.patch.gz`: 33 paths (17 added), +6768/−89 lines. It applies to the RC.12
integrated tree (`1c39d1326bd71af663304a0ead089a1ad4777b07`) and is applied first of the four
RC.13 overlays (A, B, C, D).

## What it changes

- **Management verbs are handed over to the manager.** `pvnt doctor|repair|status|logs|update|
  rollback|backup|restore|menu|gateway|uninstall|restart|config|panel|resources` replaces itself
  with `pvnt-manager` (`mgmt.go`); the controller keeps `run|check|probe|pair|health|alerts|
  observer|agent|central|kernel-*`.
- **Gateway pairing** (`pairing.go`, `pairing_api.go`): `pvnt pair init` creates a pairing CA and
  a pinned pairing listener; a gateway obtains its certificate with `pvnt pair` from a token that
  is single-use, expiring (60–3600 s), revocable and stored only as a hash; the gateway generates
  its private key locally and only its public key travels. Panel endpoints `/api/pairing`,
  `/api/pairing/create`, `/api/pairing/revoke`. Requests are rate-limited (10 per minute per
  address); the token is read from a file or stdin and is redacted from logs.
- **Built-in SOCKS5 egress on the gateway** (`egress.go`): `egress_listen` and
  `egress_max_connections` (default 1024). Off by default; the listen address must be loopback,
  private or ULA; CONNECT only; an edge configuration that sets it is rejected.
- **Durable policy audit** (`policy_audit.go`, `policy_recovery.go`): every panel policy change
  is written to an owner-only, size- and age-bounded audit file and flushed before it is applied;
  a failing write refuses the change when `policy_audit_fail_closed` is set (default true).
  `/api/policy/backup` and `/api/policy/rollback`.
- **Failure visibility** (`probe_error.go`, `routing.go`, `kernel.go`): every probe failure
  carries a category (`dns`, `refused`, `timeout`, `tls`, `certificate_expired`, `auth`,
  `route_unavailable`, `capacity`, `probe`, `internal`) in `/status`, `pvnt probe` and
  `pvnt check`; accept failures are counted per listener instead of ending the accept loop; in
  kernel mode the health echo stops before the route guards are removed during teardown.
- **Resources**: `/api/metrics` reports process resources; `resource_profile`, `live_counters`.
- **Panel** (`web/`): small changes for the policy audit and the dashboard token (11 lines); the
  panel has no pairing view — pairing is done with the manager or the API. `RC13-READINESS.md` in
  overlay D lists what the dashboard does not have (one shared token, no roles).
- The version label of the binary is `1.0.0-rc.13`.

## Tests (on the RC.13 tree, 2026-12-11, Go 1.27.5, tests run under `umask 077` as the reviewed build does)

`gofmt` and `go vet` clean; `go test -race` ok; `go test`: 200 pass, 0 fail, 9 skip. The nine
skipped tests need a network namespace of their own and run in CI
(`test-privileged-regressions.sh`). Pairing has 22 tests, the egress server 11, the policy audit
6, the foreign route/rule cases 2; `TestKernelTeardownStopsEchoBeforeGuards` covers the teardown
order. Three fuzz targets exist (`FuzzOwnedAttrs`, `FuzzNativeLookupParser`,
`FuzzKernelPacketValidation`). One audit test depended on the umask of the process (it created a
"wide permissions" file with a creation mode); it makes the file wide with `chmod` now.

## Resource bounds and what is not enabled

No new goroutine, listener or timer exists unless its configuration key is set. The pairing
listener, the egress server and the audit file are opt-in. No data-plane default changed: kernel
WireGuard or TCP with mutual TLS, as in RC.12.

## Limits

The pairing CA key on the edge can issue gateway certificates and must be protected like a root
key. A complete pairing on a real edge and gateway is not part of the installation lab (the manager
side is tested against a fake panel API and a real handshake with the binary). The dashboard has no
roles and no traffic statistics.

## How to go back

Remove the four RC.13 overlays from `ci/reconstruct-reviewed-source.sh` in the order D, C, B, A:
the RC.12 tree is reproduced exactly (verified by tree identity). A binary built from RC.12 reads
none of the new keys.
