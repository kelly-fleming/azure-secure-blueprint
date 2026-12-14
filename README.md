# Azure Secure Blueprint

[![CI](https://github.com/kelly-fleming/azure-secure-blueprint/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kelly-fleming/azure-secure-blueprint/actions/workflows/ci.yml)

**v0.3.0 · Identity and secrets management**

A fictional, source-only Azure Bicep reference architecture demonstrating modular
infrastructure design, private networking, security tradeoffs, parameter contracts,
and offline static-check automation. No Azure account is needed for local checks.
There is no application workload, deployed-service demonstration, or production
security assurance.

Nine reusable modules compose a Linux Basic App Service Plan, managed-identity
Web App, StorageV2 account with one private Blob container, and a dedicated Key
Vault. The entry point targets one existing resource group. The VNet has separate
integration and endpoint subnets, with private endpoints and DNS for the Web App,
Blob, and Key Vault. See [Architecture](docs/ARCHITECTURE.md) and
[Networking](docs/NETWORKING.md).

The Web App's system-assigned managed identity receives Key Vault Secrets User on
the dedicated vault and Storage Blob Data Reader on the `app-data` container.
The template provisions an empty vault and container. Secret values, application
settings, and workload code are outside its scope. See [Identity and secrets](docs/IDENTITY.md).

Public network access is disabled for the Web App, storage account, and vault.
HTTPS/TLS settings, disabled Web App FTPS/debugging, and disabled Storage Shared
Key/blob public access are retained. Route All is false. DNS resolution, endpoint
approval, effective permissions, and runtime connectivity require live validation.
Resources incur costs if deployed.

## Offline workflow

Use standalone Bicep CLI **0.37.4**, Python **3.12 or newer** as python, and Bash.
From the repository root:

```bash
bash scripts/check.sh
```

Alternatively, use the Docker check image:

```bash
docker build -t azure-secure-blueprint-checks:local .
docker run --rm --network none azure-secure-blueprint-checks:local
```

Rebuild after source edits. The runner lints and compiles templates/parameters,
then discovers standard-library unittest cases, including independent security
and networking mutations. It writes generated ARM JSON into ignored `build/`
and performs no Azure login, what-if or deployment. Static assertions inspect
resource/association expressions without evaluating ARM or establishing runtime
security. The v0.3.0 source passed Bicep lint, template and dev parameter
compilation, and all 129 tests in Docker with `--network none`. These checks
verify the source-only release.
See [Validation](docs/VALIDATION.md) for the checks and their technical limits.

See [Quickstart](docs/QUICKSTART.md) for setup and artifact export,
[Toolchain](docs/TOOLCHAIN.md) for pins, [Validation](docs/VALIDATION.md) for failure
handling and covered contracts, and [Test strategy](docs/TEST_STRATEGY.md) for
fixture and evidence boundaries.

## Source map

- [infra/main.bicep](infra/main.bicep) composes nine modules with nine inputs and twelve nonsecret outputs. See [Parameters](docs/PARAMETERS.md).
- [Module guide](infra/modules/README.md) documents module interfaces and resource inventories.
- [params/dev.bicepparam](params/dev.bicepparam): explicit fictional nonsecret inputs, including three private address prefixes.
- `tests/`: source, fresh compiled ARM and independent synthetic assertions for controls, subnet separation, DNS/endpoint associations, routing and offline CIDRs.
- [scripts/check.sh](scripts/check.sh) and [CI](.github/workflows/ci.yml): the same offline check workflow, without Azure credentials or deployment.
- [Layout](docs/REPOSITORY_LAYOUT.md), [Compute](docs/COMPUTE.md), [Storage](docs/STORAGE.md), [Web security](docs/WEB_SECURITY.md), and [Threat model](docs/THREAT_MODEL.md): implementation scope and residual risks.
- [Changelog](CHANGELOG.md): technical changes by version. [Contributing](CONTRIBUTING.md) and [Security policy](SECURITY.md) describe contribution and disclosure boundaries.

Generated output stays local. Keep credentials, private identifiers and local
environment configuration out of source, examples, tags and logs. Application
deployment, monitoring, hybrid access, and egress inspection are outside this
reference. See the [MIT license](LICENSE).
