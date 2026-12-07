# Local Bicep modules

All six modules target resourceGroup scope and are composed mandatorily by
[main.bicep](../main.bicep) for an existing resource group. Parameter types are
string except tags (object); every output is a nonsecret string. Parameters are
required unless a default is stated below. No module retrieves keys or credentials.

| Module file | Parameters | Outputs |
| --- | --- | --- |
| storage.bicep | name, location, tags | storageId, storageName |
| app-plan.bicep | name, location, tags, sku | planId, planName |
| network.bicep | name, location, tags, vnetAddressPrefix, integrationSubnetPrefix, privateEndpointSubnetPrefix | vnetId, integrationSubnetId, privateEndpointSubnetId |
| private-dns.bicep | vnetId, tags | blobPrivateDnsZoneId, webPrivateDnsZoneId |
| web-app.bicep | name, location, tags, planId, integrationSubnetId | appId, appName, principalId |
| private-endpoints.bicep | location, tags, blobEndpointName, webEndpointName, privateEndpointSubnetId, storageId, appId, blobPrivateDnsZoneId, webPrivateDnsZoneId | blobPrivateEndpointId, webPrivateEndpointId |

## Resource inventories and fixed responsibilities

| Module file | Exact resource inventory and API |
| --- | --- |
| storage.bicep | One Microsoft.Storage/storageAccounts@2023-05-01, StorageV2/Standard_LRS; HTTPS/TLS restrictions and public network, Shared Key and blob public access disabled. |
| app-plan.bicep | One Microsoft.Web/serverfarms@2024-04-01, Linux Basic, one worker. |
| network.bicep | One Microsoft.Network/virtualNetworks@2024-05-01 with exactly two inline subnets; no separately managed subnet resources. |
| private-dns.bicep | Two Microsoft.Network/privateDnsZones@2020-06-01 and two child Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01. |
| web-app.bicep | One Microsoft.Web/sites@2024-04-01, app,linux with SystemAssigned identity, HTTPS/TLS controls, disabled public access/FTPS/debugging and outbound subnet integration. |
| private-endpoints.bicep | Two Microsoft.Network/privateEndpoints@2024-05-01 and two child Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01. |

Storage name length is 3-24, plan name length 1-60, and Web App name length 2-60,
using Bicep minLength/maxLength decorators. Plan sku defaults to B1 with allowed
values B1/B2/B3; tier is Basic and capacity is one. Both Web App planId and
integrationSubnetId have minLength(1). No other module parameter has a default.
Main normalizes prefix/suffix characters before naming; normalization can collide
and does not establish availability or uniqueness. See [Parameters](../../docs/PARAMETERS.md).

Network maps vnetAddressPrefix to the VNet and the other two prefixes to
app-integration and private-endpoints. Only app-integration delegates to
Microsoft.Web/serverFarms. The endpoint subnet has no delegation and disables
privateEndpointNetworkPolicies; Azure-provided DNS remains in place. vnetId is
the VNet ID; both subnet IDs derive from that VNet and the fixed subnet names.

DNS declares exactly privatelink.blob.core.windows.net and
privatelink.azurewebsites.net, both global. Each has one global child link to
vnetId with registrationEnabled false. Link names are blob-vnet-link and
web-vnet-link. Zone outputs reference their respective zone resources. There are
no manual A records or public DNS zones.

Web assigns planId to serverFarmId and integrationSubnetId to
virtualNetworkSubnetId. vnetRouteAllEnabled is false; there is no second
sites/networkConfig integration resource. Outputs identify the app and its
managed identity; they confer no storage authorization.

Endpoints use blobEndpointName and webEndpointName for two automatic
privateLinkServiceConnections: storageId with groupIds ['blob'], and appId with
groupIds ['sites']. Both use privateEndpointSubnetId. Each has a child zone group
named default with one matching zone config: blobPrivateDnsZoneId for Blob and
webPrivateDnsZoneId for sites. Resource parents infer child dependencies.
No manual connections, fixed IPs, NIC declarations or additional subresources
are included. Endpoint outputs are the respective endpoint resource IDs.

## Caller wiring and dependency direction

| Main module | Inputs derived from module outputs |
| --- | --- |
| storage | None; name/location/tags come from main. |
| plan | None; name/location/tags/sku come from main. |
| network | None; name/location/tags/prefixes come from main. |
| dns | vnetId = network.outputs.vnetId |
| web | planId = plan.outputs.planId; integrationSubnetId = network.outputs.integrationSubnetId |
| endpoints | privateEndpointSubnetId = network.outputs.privateEndpointSubnetId; storageId = storage.outputs.storageId; appId = web.outputs.appId; blobPrivateDnsZoneId = dns.outputs.blobPrivateDnsZoneId; webPrivateDnsZoneId = dns.outputs.webPrivateDnsZoneId |

DNS depends only on network, avoiding an app/endpoint cycle. Main exposes twelve
outputs; blobPrivateDnsZoneId and webPrivateDnsZoneId remain internal to the graph.
Storage, plan, VNet, Web App and private endpoints use main's location and tags.
DNS zones and VNet links use global location and receive tags. Child DNS zone
groups declare neither location nor tags; their parent is the corresponding
private endpoint.
No workload, application credentials or RBAC assignments are supplied.

See [Networking](../../docs/NETWORKING.md), [Compute](../../docs/COMPUTE.md),
[Storage](../../docs/STORAGE.md), and [Web security](../../docs/WEB_SECURITY.md)
for traffic, DNS, identity and security boundaries. These interfaces describe
source configuration, not measured deployment or runtime behavior.
