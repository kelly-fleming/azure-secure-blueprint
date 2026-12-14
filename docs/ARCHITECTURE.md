# Architecture and trust boundaries

Azure Secure Blueprint is a fictional, source-only reference architecture. Its
Bicep composition describes private network paths and restrictive service
configuration, not a deployed application or production security assurance.
There is no application workload or runtime connectivity measurement.

## Scope and components

The [entry point](../infra/main.bicep) targets an existing resource group
(`targetScope = 'resourceGroup'`). It creates neither the resource group nor
subscription-level resources. The resource group is a management scope, not a
network isolation boundary.

| Module | Resources and responsibility |
| --- | --- |
| [storage](../infra/modules/storage.bicep) | One StorageV2 account with public network access, Shared Key, and blob public access disabled. |
| [plan](../infra/modules/app-plan.bicep) | One Linux Basic App Service Plan, with B1, B2, and B3 template choices. |
| [network](../infra/modules/network.bicep) | One VNet with inline app-integration and private-endpoints subnets. Only integration delegates to Microsoft.Web/serverFarms; endpoint network policies are Disabled. |
| [dns](../infra/modules/private-dns.bicep) | Two private DNS zones, each with a VNet link and registration disabled. |
| [web](../infra/modules/web-app.bicep) | One Linux Web App with system-assigned managed identity, disabled public access, HTTPS/TLS controls, and outbound subnet integration. |
| [endpoints](../infra/modules/private-endpoints.bicep) | Blob and sites private endpoints on the endpoint subnet, each with a matching child DNS zone group. |
| [keyVault](../infra/modules/key-vault.bicep) | Standard vault with RBAC, one vault private endpoint, and a matching DNS zone, VNet link, and DNS zone group. |
| [blobContainer](../infra/modules/blob-container.bicep) | One private `app-data` container in the default Blob service. |
| [identityAccess](../infra/modules/identity-access.bicep) | One read grant on the vault and one read grant on the container for the Web App's managed identity. |

Main composes these nine mandatory modules with shared tags, normalized names,
and a common location for regional resources. DNS zones and links use global
location. Network receives the three address prefixes; DNS receives its VNet ID.
Web receives the plan ID and integration subnet ID. Endpoints receive the storage
ID, app ID, endpoint subnet ID, and both DNS zone IDs. These output references
establish deployment dependencies without a cycle. Key Vault receives the VNet
and endpoint subnet IDs. The container depends on storage. Authorization depends
on the Web App principal, the vault, and the container within the storage account.

Main exports twelve nonsecret identifiers: storage/plan/app names and IDs, the
identity principal ID, VNet and both subnet IDs, and two private endpoint IDs.
DNS zone IDs, the vault name, and the container name remain internal outputs.
Output values resolve during deployment.

## Component and intended request flows

```mermaid
flowchart LR
    client["Private client: outside template scope"]
    subgraph rg["Existing resource group: management scope"]
        plan["Linux Basic plan"]
        app["Web App + managed identity: outside VNet"]
        storage["StorageV2 / app-data"]
        vault["Dedicated Key Vault"]
        subgraph vnet["VNet"]
            subgraph integration["app-integration: delegated subnet"]
                outbound["Outbound integration"]
            end
            subgraph endpoints["private-endpoints: separate subnet"]
                webPE["sites private endpoint"]
                blobPE["blob private endpoint"]
                vaultPE["vault private endpoint"]
            end
        end
        webDNS["privatelink.azurewebsites.net"]
        blobDNS["privatelink.blob.core.windows.net"]
        vaultDNS["privatelink.vaultcore.azure.net"]
    end
    plan -.->|"Hosting association"| app
    client -->|"Intended inbound HTTPS"| webPE
    webPE -->|"Private Link"| app
    app -->|"Intended outbound private request"| outbound
    outbound --> blobPE
    blobPE -->|"Private Link"| storage
    outbound --> vaultPE
    vaultPE -->|"Private Link"| vault
    app -.->|"Blob Data Reader on app-data"| storage
    app -.->|"Key Vault Secrets User"| vault
    webDNS -.->|"VNet link: registration false"| vnet
    blobDNS -.->|"VNet link: registration false"| vnet
    vaultDNS -.->|"VNet link: registration false"| vnet
    webPE -.->|"DNS zone group"| webDNS
    blobPE -.->|"DNS zone group"| blobDNS
    vaultPE -.->|"DNS zone group"| vaultDNS
```

Request arrows describe intended network paths, not successful transactions.
Hosting, DNS associations, and deployment dependencies are configuration
relationships. The managed Web App stays outside the VNet; integration is an
outbound mechanism and the sites endpoint supplies the separate inbound path.
The Web App, storage account, and vault set `publicNetworkAccess` to `Disabled`.

The public-cloud design uses the same region for the VNet and Web App integration.
Azure-provided DNS and linked private zones support normal service hostnames.
Each endpoint's zone group associates it with the correct service zone; no
manual A records are declared. The [networking guide](NETWORKING.md) details
client DNS, app/SCM records, address defaults, and request paths.

## Access and identity boundaries

Network reachability does not grant data-plane authorization. Two scoped role
assignments grant the Web App identity secret reads in the dedicated vault and
blob reads in `app-data`. The vault and container start empty. No runtime
application, application settings, credentials, or data-access operations are
supplied. See [Identity and secrets](IDENTITY.md).

The Web App preserves HTTPS-only access, minimum TLS 1.2 for app and SCM,
disabled FTPS, and disabled remote debugging. Storage retains HTTPS and TLS
restrictions alongside disabled public network, Shared Key, and blob public
access. No secret outputs, account keys, or connection strings are exposed. See
the [Web App security guide](WEB_SECURITY.md) and [storage guide](STORAGE.md).

`vnetRouteAllEnabled` is false: ordinary internet egress is not forced into the
VNet. There is no firewall, NAT gateway, UDR, or NSG policy for traffic inspection
or lateral isolation. Private clients, hybrid DNS, peering, VPN, and ExpressRoute
are outside this template. The endpoint subnet is not a complete trust boundary
against other connected systems.

## Technical and cost limits

Compilation and source assertions inspect static configuration. They cannot
establish Azure provider acceptance, effective isolation, endpoint approval,
DNS resolution, authorization, global name uniqueness, regional SKU availability,
or runtime security. Private connectivity here is a template design, not measured
runtime behavior or production assurance.

The App Service Plan, storage, Key Vault, private endpoints, and DNS are cost-bearing
resources if deployed, including without application traffic. This source-only
reference supplies no measured cost estimate or live deployment results. The
[validation guide](VALIDATION.md) describes the offline checking workflow.
