# Source layout

[infra/main.bicep](../infra/main.bicep) is the resource-group entry point for nine
nonsecret inputs, nine mandatory modules, and twelve nonsecret outputs.

| Source | Responsibility |
| --- | --- |
| [storage.bicep](../infra/modules/storage.bicep) | Restrictive StorageV2 account. |
| [app-plan.bicep](../infra/modules/app-plan.bicep) | Linux Basic compute. |
| [network.bicep](../infra/modules/network.bicep) | VNet and two inline subnets. |
| [private-dns.bicep](../infra/modules/private-dns.bicep) | Blob/Web zones and VNet links. |
| [web-app.bicep](../infra/modules/web-app.bicep) | Linux Web App, identity, fixed controls and outbound integration. |
| [private-endpoints.bicep](../infra/modules/private-endpoints.bicep) | Blob/sites endpoints and matching child DNS zone groups. |
| [key-vault.bicep](../infra/modules/key-vault.bicep) | Dedicated Key Vault, private endpoint, DNS zone, VNet link, and zone group. |
| [blob-container.bicep](../infra/modules/blob-container.bicep) | Private `app-data` container in the blueprint storage account. |
| [identity-access.bicep](../infra/modules/identity-access.bicep) | Scoped read roles for the Web App identity. |

The [module guide](../infra/modules/README.md) documents exact interfaces and
dependency direction; the local modules do not depend on downloaded or generated
modules. [Networking](NETWORKING.md) explains intended traffic and DNS behavior.
[Identity and secrets](IDENTITY.md) documents permissions.

[params/dev.bicepparam](../params/dev.bicepparam) binds explicitly to main using
fictional nonsecret configuration. Authored Bicep and parameter files remain
trackable. [Parameters](PARAMETERS.md) distinguishes decorators from offline
address arithmetic checks.

`tests/` contains standard-library unittest source assertions, compiled ARM
contracts and independent synthetic regressions. Network subnets are inline
properties; DNS links and endpoint zone groups are child resource associations.
Shared address and identifier helpers support their callers without cloud access.
[scripts/check.sh](../scripts/check.sh) provides preflight, stale-output removal,
lint, compilation and discovery. [Dockerfile](../Dockerfile) packages the tools;
[CI](../.github/workflows/ci.yml) runs the same script without deployment or Azure
credentials. See [Validation](VALIDATION.md) and [Test strategy](TEST_STRATEGY.md).

`docs/` holds architecture, networking, resource/security/interface guides and
workflow instructions. [CHANGELOG.md](../CHANGELOG.md) records technical scope.
The repository is a source-only reference, with no application workload or
runtime connectivity measurement.

`build/`, `.bicep/`, Python caches, `.venv/`, local environment files, credential
files, Terraform state, private PEM/PFX files and Azure profile directories are
ignored local artifacts. Generated output is not needed to establish source
layout and must not be committed. Trackable file extensions do not permit secrets.
