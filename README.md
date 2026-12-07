# Azure Secure Blueprint

[![CI](https://github.com/kelly-fleming/azure-secure-blueprint/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kelly-fleming/azure-secure-blueprint/actions/workflows/ci.yml)

Release: **v0.2.0 - 2026-12-07**.

A fictional, source-only Azure Bicep reference architecture demonstrating modular
infrastructure design, private networking, security tradeoffs, parameter contracts,
and offline static-check automation. No Azure account is needed for local checks.
There is no application workload, deployed-service demonstration, or production
security assurance.

Six reusable modules compose a Linux Basic App Service Plan, managed-identity Web
App, StorageV2 account, VNet with separate integration and endpoint subnets, two
private DNS zones with VNet links, and Blob/sites private endpoints with matching
DNS zone groups. The entry point targets one existing resource group and does
not create the resource group. See [Architecture](docs/ARCHITECTURE.md) and
[Networking](docs/NETWORKING.md) for boundaries and intended traffic directions.

The sites endpoint supplies the intended inbound path. Outbound Web App VNet
integration uses a separate delegated subnet to reach the Blob endpoint. Both
services disable public network access; HTTPS/TLS controls remain fixed, with
Web App FTPS/debugging and storage Shared Key/blob public access disabled.
Route All is false: there is no forced egress inspection or firewall. Private
networking does not supply storage RBAC or application authentication. Managed
identity alone grants no storage permissions. DNS resolution, endpoint approval,
authorized transactions and runtime connectivity are outside static inspection.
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
security. The December 7, 2026 local Docker run used `--network none` and passed
Bicep lint, template and dev parameter compilation, and all 120 tests.
See [Validation](docs/VALIDATION.md) for the checks and their technical limits.

See [Quickstart](docs/QUICKSTART.md) for setup and artifact export,
[Toolchain](docs/TOOLCHAIN.md) for pins, [Validation](docs/VALIDATION.md) for failure
handling and covered contracts, and [Test strategy](docs/TEST_STRATEGY.md) for
fixture and evidence boundaries.

## Source map

- [infra/main.bicep](infra/main.bicep): nine inputs, mandatory six-module graph, twelve nonsecret outputs; see [Parameters](docs/PARAMETERS.md).
- [Module guide](infra/modules/README.md): storage, plan, network, DNS, Web App and endpoints interfaces and resource inventories.
- [params/dev.bicepparam](params/dev.bicepparam): explicit fictional nonsecret inputs, including three private address prefixes.
- `tests/`: source, fresh compiled ARM and independent synthetic assertions for controls, subnet separation, DNS/endpoint associations, routing and offline CIDRs.
- [scripts/check.sh](scripts/check.sh) and [CI](.github/workflows/ci.yml): the same offline check workflow, without Azure credentials or deployment.
- [Layout](docs/REPOSITORY_LAYOUT.md), [Compute](docs/COMPUTE.md), [Storage](docs/STORAGE.md), [Web security](docs/WEB_SECURITY.md), and [Threat model](docs/THREAT_MODEL.md): implementation scope and residual risks.
- [Changelog](CHANGELOG.md): technical changes by version. [Contributing](CONTRIBUTING.md) and [Security policy](SECURITY.md) describe contribution and disclosure boundaries.

Generated output stays local. Keep credentials, private identifiers and local
environment configuration out of source, examples, tags and logs. The template
includes no application package, storage container, credentials, storage role
assignments, monitoring, hybrid access or egress policy. See the [MIT license](LICENSE).
