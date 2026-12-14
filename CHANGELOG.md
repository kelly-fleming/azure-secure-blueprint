# Changelog

Source-only template changes; no production-readiness claim or runtime assurance.
Managed identity alone grants no storage permissions. Resources incur costs if
deployed. Application workloads, secret values, and measured connectivity are
outside the release scope.

## v0.3.0 - 2026-12-14

- Add a dedicated Standard Key Vault with Azure RBAC, public network access
  disabled, no trusted-service bypass, soft delete, and purge protection.
- Add a Key Vault private endpoint with its matching DNS zone, VNet link, and
  zone group. Reuse the existing endpoint subnet and outbound integration.
- Add the private `app-data` Blob container. Grant the Web App's system-assigned
  identity Key Vault Secrets User on the dedicated vault and Storage Blob Data
  Reader on the container. Use deterministic role assignment names.
- Keep the nine main inputs, twelve nonsecret outputs, and fixed v0.2.0 service
  controls. Add compiled scope, vault, networking, and regression checks.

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

See [Architecture](docs/ARCHITECTURE.md), [Networking](docs/NETWORKING.md),
[Identity and secrets](docs/IDENTITY.md), and [Validation](docs/VALIDATION.md)
for implemented contracts and technical limits.
The existing MIT [license](LICENSE) is retained.
