# Storage module security contract

`infra/modules/storage.bicep` is an independently authored resource-group module
for one `Microsoft.Storage/storageAccounts@2023-05-01` resource. It accepts `name`,
`location`, and nonsecret `tags`. The caller must supply a globally unique name
using 3-24 lowercase ASCII letters/digits; length decorators enforce bounds, while
the main parameter contract normalizes name characters. Name availability and
provider acceptance remain operator checks.

The module defines StorageV2 with Standard_LRS and fixes these properties rather
than exposing access-control overrides:

| Property | Value | Intended restriction |
| --- | --- | --- |
| `supportsHttpsTrafficOnly` | `true` | Require HTTPS for supported storage requests. |
| `minimumTlsVersion` | `TLS1_2` | Require TLS 1.2 or newer. |
| `allowBlobPublicAccess` | `false` | Block anonymous blob public access. |
| `allowSharedKeyAccess` | `false` | Disable Shared Key authorization. |
| `defaultToOAuthAuthentication` | `true` | Prefer OAuth in the portal; this grants no permissions. |
| `publicNetworkAccess` | `Disabled` | Disable public network access. |

The selected API documents these properties in the Microsoft
[storage account reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.storage/2023-05-01/storageaccounts).
Encryption at rest uses Azure-managed keys by default; this module relies on that
platform default and does not configure customer-managed keys or Key Vault.

## Blob private network path

The account module remains one resource. Main composition passes its `storageId`
to the separate endpoint module, which declares one Blob private endpoint using
`groupIds: ['blob']`. That endpoint uses the `private-endpoints` subnet, separate
from the Web App's delegated outbound integration subnet. Its child DNS zone group
references `blobPrivateDnsZoneId`, the ID of `privatelink.blob.core.windows.net`.
The DNS module links that zone to the VNet with registration disabled; the zone
group lets the endpoint service manage records without hand-authored A records.

Clients use the normal Blob hostname, `<account-name>.blob.core.windows.net`,
rather than a private IP or a privatelink hostname. Azure-provided DNS with the
linked private zone supports resolution through the service's Private Link alias.
Public network access remains Disabled; creating the endpoint does not relax
Shared Key or anonymous blob public access restrictions. The intended Web App
outbound path uses its integration subnet to reach the Blob endpoint. See the
[networking guide](NETWORKING.md) for DNS ownership and both request directions.

This is Blob-only scope. File, Queue, Table, DFS, and secondary-region endpoints
are outside this template. A Blob endpoint does not provide private access for
those other storage services.

## Authorization and workload scope

Network reachability does not grant data-plane authorization. No storage RBAC
role assignments, Blob container, application settings, credentials, or workload
are supplied. An App Service managed identity alone grants no storage permissions;
the Web App's identity is an identity declaration, not a storage role assignment.
There is no configured application storage connection or demonstrated data-access
transaction. Storage identity/data authorization remains separate from the
declared private network path.

Outputs are only `storageId` and `storageName`, both nonsecret resource identifiers.
The module never retrieves account keys, connection strings, or SAS tokens.
An output expression is configuration, not proof that a resource has been deployed.

`infra/main.bicep` calls this module independently of
the plan and Web App. The compiled contract tests in
`tests/test_storage_contract.py` inspect nested storage resources in a freshly
generated `build/main.json` from the composed entry point. A missing artifact or absent
storage resource fails explicitly. These tests reject expressions in fixed security
properties rather than pretending to evaluate ARM expressions. This source-only
configuration does not establish DNS resolution, endpoint approval, effective
authorization, runtime security, or deployment compatibility. Storage and private
networking resources are cost-bearing if deployed.
