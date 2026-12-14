# Security policy

This is a fictional, source-only Azure Bicep example. Nothing has been deployed.
It is not production-ready. The security controls described here are static
configuration. There is no runtime application or customer data in this
repository. See [Validation](docs/VALIDATION.md) for completed offline checks.

## Reporting a vulnerability

If this repository's Security tab offers **Report a vulnerability**, use that
private reporting channel. If it is unavailable, use a private
maintainer contact only when one is explicitly published by the maintainer.
No alternate private address or monitored inbox is established by this repository.

If neither private route is available, do not publish sensitive details in an
issue or pull request. A public request for a private reporting route may describe
the need for contact without including exploit details, credentials, account
identifiers, logs containing secrets, or customer data. Do not include real secrets
in a reproduction. Once a private channel is available, describe the affected
source path, relevant revision, expected versus observed behavior, and a minimal
nonsecret reproduction. Do not deploy or probe Azure resources to demonstrate an
issue without separate authorization from their owner.

There is no support SLA, guaranteed response time, supported-version maintenance
window, or commitment to provide a fix. Disclosure handling and contact preferences
remain subject to maintainer review; no service availability is promised.

## Scope and limitations

The template disables public network access for the Web App, storage account,
and Key Vault. It declares the inbound Web App private endpoint, Blob private
endpoint, and vault private endpoint in a dedicated subnet, with corresponding
private DNS zones and DNS zone groups. The Web App uses a separate delegated
subnet for outbound VNet integration. See
[Networking](docs/NETWORKING.md).

Azure RBAC grants the Web App identity Key Vault Secrets User on its dedicated
vault and Storage Blob Data Reader on the `app-data` container. The vault uses
soft delete, purge protection, and no trusted-service bypass. Application
workloads, secret values, and monitoring are outside the template's scope. See
[Identity and secrets](docs/IDENTITY.md).

Azure deployment acceptance, private endpoint approval, DNS resolution,
effective authorization, runtime reachability, and runtime security require
validation in the target environment. Resources incur costs if deployed. See
the [Threat model](docs/THREAT_MODEL.md), [Architecture](docs/ARCHITECTURE.md),
and [Test strategy](docs/TEST_STRATEGY.md).
