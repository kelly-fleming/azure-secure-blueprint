# Private networking

Azure Secure Blueprint is a source-only networking reference for Azure public
cloud. The resource-group template composes a VNet, two separate subnets, private
endpoints for Blob, Web App, and Key Vault, and their private DNS associations.
It declares intended network paths. It does not provide measured connectivity
or runtime assurance.

## Subnets and address inputs

| Main parameter | Fictional default | Purpose |
| --- | --- | --- |
| `vnetAddressPrefix` | `10.20.0.0/16` | VNet address space |
| `integrationSubnetPrefix` | `10.20.1.0/24` | `app-integration` subnet |
| `privateEndpointSubnetPrefix` | `10.20.2.0/24` | `private-endpoints` subnet |

The VNet owns exactly two inline subnets. Only `app-integration` delegates to
`Microsoft.Web/serverFarms`. The `private-endpoints` subnet has no delegation
and explicitly sets `privateEndpointNetworkPolicies` to `Disabled`.

The offline example checks require canonical RFC1918 IPv4 networks, subnet
containment within the VNet, nonoverlapping subnets, an integration subnet of
/24 or larger, and an endpoint subnet of /29 or larger. A /29 subnet has
three addresses available after Azure reserves five. Use a larger subnet if
you need spare addresses or additional endpoints. See the
[Azure Virtual Network FAQ](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-faq).

Bicep decorators do not enforce CIDR address arithmetic. See the
[parameter guide](PARAMETERS.md) for the entry-point inputs and naming conventions.

## Two distinct traffic paths

The Web App is a managed service outside the VNet boundary. This template uses
the same region for the VNet, App Service plan, Web App, and private endpoints;
regional VNet integration requires the VNet and app to share a region.

```mermaid
flowchart LR
    client["Private client: external to this template"]
    app["Web App: managed service outside VNet"]
    storage["Storage account: Blob service"]
    subgraph vnet["VNet"]
        subgraph integration["app-integration: delegated subnet"]
            outbound["Outbound VNet integration"]
        end
        subgraph endpoints["private-endpoints: separate subnet"]
            webPE["Web App endpoint: sites"]
            blobPE["Storage endpoint: blob"]
            vaultPE["Key Vault endpoint: vault"]
        end
    end
    client -->|"Inbound HTTPS via private network"| webPE
    webPE -->|"Private Link"| app
    app -->|"Outbound private destination"| outbound
    outbound --> blobPE
    blobPE -->|"Private Link"| storage
    outbound --> vaultPE
    vaultPE -->|"Private Link"| vault["Dedicated Key Vault"]
    dns["Blob, Web, and Vault private DNS zones"] -.->|"VNet links: registration disabled"| vnet
    webPE -.->|"Zone group"| dns
    blobPE -.->|"Zone group"| dns
    vaultPE -.->|"Zone group"| dns
```

Inbound client requests use the `sites` private endpoint targeting the Web App.
Outbound application requests to Blob use the delegated integration subnet and
the storage account's `blob` private endpoint. The intended outbound Key Vault
path uses the `vault` endpoint in the same endpoint subnet. VNet integration
handles outbound access. The sites endpoint handles inbound access. See
[App Service VNet integration overview](https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration).

All three services explicitly set `publicNetworkAccess` to `Disabled`. Private
endpoints alone are not the public-access restriction. Private clients need a
network path to the endpoint subnet and the intended DNS resolution; this
template does not provision a client or a hybrid access path.

## DNS ownership and normal service names

The DNS module declares `privatelink.blob.core.windows.net` and
`privatelink.azurewebsites.net`. The vault module declares
`privatelink.vaultcore.azure.net`. Each zone has one VNet link with
`registrationEnabled: false`, referencing the same VNet ID. Azure-provided DNS
remains in place; the template adds no custom DNS server settings.

Each private endpoint has one child DNS zone group referencing its matching
zone. The endpoint service manages DNS records through that association; the
template contains no hand-authored A records or hardcoded private IPs. The Web
App zone group covers app and SCM DNS records without a separate SCM endpoint.
Private SCM access still depends on client DNS and network reachability; no
deployment workflow or exercised SCM access is implied. Microsoft documents
the inbound endpoint and app/SCM DNS behavior in
[App Service private endpoints](https://learn.microsoft.com/en-us/azure/app-service/overview-private-endpoint).

Clients use the normal service hostnames, such as
`<app-name>.azurewebsites.net`, `<account-name>.blob.core.windows.net`, and
`<vault-name>.vault.azure.net`, so DNS
can follow the service's Private Link alias to a private address through the
linked zones. Do not substitute an IP address or a privatelink hostname as the
application URL. The storage endpoint targets only Blob; File, Queue, Table,
DFS, and secondary-region endpoints are outside this template. Microsoft explains
normal storage hostname use and separate service endpoints in
[Azure Storage private endpoints](https://learn.microsoft.com/en-us/azure/storage/common/storage-private-endpoints).

## Authorization and egress boundaries

Network access does not grant data-plane authorization. Scoped role assignments
grant the Web App identity read access to the dedicated vault and the
`app-data` Blob container. There is no application workload, application
settings, native Key Vault reference, or provisioned secret. Shared Key and blob
public access remain disabled. See [Identity and secrets](IDENTITY.md),
[Storage](STORAGE.md), and [Web security](WEB_SECURITY.md).

`vnetRouteAllEnabled` is explicitly `false` (Route All is false). Private
destinations use integration, while ordinary outbound internet traffic is not
forced through the VNet. There is no forced egress inspection, NAT gateway,
firewall, UDR, or NSG policy. The endpoint subnet is not a complete security
boundary against other VNet-connected systems. Hybrid DNS, a DNS resolver,
VPN/ExpressRoute, peering, and private client provisioning are outside this
template. The design describes configured network intent, not observed DNS
resolution, endpoint approval, successful authorization, or runtime reachability.

The implementation is in the [network module](../infra/modules/network.bicep),
[DNS module](../infra/modules/private-dns.bicep),
[endpoint module](../infra/modules/private-endpoints.bicep),
[vault module](../infra/modules/key-vault.bicep), and
[main composition](../infra/main.bicep).
