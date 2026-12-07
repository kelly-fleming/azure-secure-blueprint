# Changelog

Source-only template changes; no production-readiness claim or runtime assurance.
Managed identity alone grants no storage permissions. Resources incur costs if
deployed. No workload, storage RBAC or measured connectivity is supplied.

## v0.2.0 - 2026-12-07

- Add a VNet with separate delegated App Service integration and private endpoint
  subnets, Azure-provided DNS, and configurable fictional address prefixes.
- Add Blob and Web private DNS zones with VNet links, automatic Blob/sites private
  endpoints, and matching child DNS zone groups.
- Wire six mandatory modules, outbound Web App integration with Route All false,
  nine main parameters and twelve nonsecret outputs; retain disabled public ingress.
- Add exact resource/association, offline CIDR and independent mutation contracts,
  plus networking, interface, security and offline workflow documentation.
- Keep storage authorization, application workloads, monitoring, hybrid access and
  forced egress inspection outside the template. Static configuration does not
  establish Azure acceptance, DNS resolution, endpoint approval or runtime access.

## v0.1.0 - 2026-10-28

- Introduce resource-group modules for Linux Basic App Service Plan, Linux Web App
  with managed identity, and independent StorageV2 account.
- Define restrictive HTTPS/TLS/public-access/Shared Key/FTPS/debugging controls,
  bounded naming and fictional nonsecret dev parameters.
- Add the Bash/Bicep/Python static-check workflow, compiled ARM inspection,
  independent security fixtures, nondeploying CI and Docker check runner.

See [Architecture](docs/ARCHITECTURE.md), [Networking](docs/NETWORKING.md), and
[Validation](docs/VALIDATION.md) for implemented contracts and technical limits.
The existing MIT [license](LICENSE) is retained.
