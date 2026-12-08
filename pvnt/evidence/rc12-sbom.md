# RC.12 software bill of materials

One CycloneDX 1.6 document per build target of the RC.12 candidate: [rc12-sbom-amd64.cdx.json](rc12-sbom-amd64.cdx.json) and [rc12-sbom-arm64.cdx.json](rc12-sbom-arm64.cdx.json).

| Target | Official binary SHA-256 | SBOM file SHA-256 | Module version printed by `go version -m` |
|---|---|---|---|
| amd64 | `811769de60a7fe818ba0aa5394644631ca8f58c79fc83cd299aba85953ad9227` | `5f1ea189a20a364de56b1f1a9744ee44b5ebd529296fefa1d913cb073cf64749` | `v1.0.0-rc.9-candidate.0.20261208000000-69a0fd7e21b3` |
| arm64 | `8807d5e61898efd0802e1fb08834353146e085cbaca25fb835ce340ca020ea58` | `c32b5310219d22dbe71ef516fb21a15529c181b92de5e441e0ea3a1f1d206120` | `v1.0.0-rc.9-candidate.0.20261208000000-69a0fd7e21b3` |

## What the documents say

- Source: integrated revision `69a0fd7e21b3de3395596f4aa6f866b4ba0b375b` (tree `1c39d1326bd71af663304a0ead089a1ad4777b07`), produced by `ci/reconstruct-reviewed-source.sh` from the base bundle commit `2100376057bcdba54a5d324fa3fd3f2d370b0565` and the registered overlays.
- Components: one application, `pvnt.local/core`, and one library, the Go standard library of go1.27.4. No third-party Go module is part of either binary.
- Python tools under `scripts/`: third-party imports `playwright` (browser-fixture-test.py, browser-test.py). They are not SBOM components; this line is an import inventory made by script.

## How they were made

- Generator: `cyclonedx-gomod` v1.12.0 (module sum `h1:OuFUYNhnjpju7RNArOVPPchFPWNobGfhrHODDPKcgZs=`; SHA-256 of the generator binary `82a86af5c9996ee0b08ad3ff4c94df0cf276ae0fb845272af93e58d527ae4e7b`), run in the reconstructed source with the build constraints of the official build (`GOOS=linux`, the target `GOARCH`, `CGO_ENABLED=0`) and the standard library included.
- Added afterwards as `metadata.properties`, because the generator cannot know them: the source revision and tree, the SHA-256 of the official binary, the module version that `go version -m` prints for that binary, and the scope.
- Validation: both documents validate against the official CycloneDX 1.6 schema with `jsonschema` 4.10.3. Schema files came from the CycloneDX specification repository at tag `1.6.2` (latest errata of 1.6): `bom-1.6.schema.json` `3e92dddbc30cf7f6a02b80f0942b1a4cfd4fb1c26f1dfc4310afa9d613cafb93`, `spdx.schema.json` `baa9d3bd1ed57b6751b0887edead6b5063ff53ff7429cf85d476c6c94af0166e`, `jsf-0.82.schema.json` `8bae002c25e723db7ee1f26afde680ae1a2b1a8f6b4b4b0fd65dc3becb090aae`.

## Read the version field with care

The module has no version line in `go.mod`. The `version` of the main component is therefore the pseudo-version that Go derives from the nearest tag, `v1.0.0-rc.10-candidate` at the base commit. It does not name the candidate. The properties `pvnt:source_revision`, `pvnt:artifact_sha256` and `pvnt:binary_mod_version` do.

## Limits

Generated on the author's lab host: not an independent review and not signed. No file level inventory and no license texts were requested. The documents describe the source module; the binding to a binary is the hash property, which a reader must compare with the binary in hand. CI has no step that regenerates them yet.
