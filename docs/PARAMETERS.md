# Nonsecret parameters and naming contracts

Azure Secure Blueprint's [entry point](../infra/main.bicep) targets an existing
resource group and composes nine mandatory local modules. This source-only
interface describes configuration; it does not establish deployed resources.

| Parameter | Type and default | Contract |
| --- | --- | --- |
| `environment` | string, `dev` | Only dev is allowed. |
| `location` | string, `resourceGroup().location` | Shared region for regional resources; DNS uses global location. |
| `projectPrefix` | string, `demo` | 2-6 characters; use lowercase ASCII letters/digits. |
| `uniqueSuffix` | string, `sample01` | 6-12 characters; use lowercase ASCII letters/digits and globally unique final names. |
| `appServicePlanSku` | string, `B1` | B1, B2, B3 Linux Basic choices; cost-bearing if deployed. |
| `tags` | object, environment dev and project fictional-blueprint | Shared nonsecret tags; no credentials or private identifiers. |
| `vnetAddressPrefix` | string, `10.20.0.0/16` | VNet address space. |
| `integrationSubnetPrefix` | string, `10.20.1.0/24` | Delegated app-integration subnet. |
| `privateEndpointSubnetPrefix` | string, `10.20.2.0/24` | Separate private-endpoints subnet. |

## Input enforcement and address policy

Actual Bicep decorators constrain environment to dev, SKU to B1/B2/B3, prefix
length to 2-6 and suffix length to 6-12. No Bicep decorator enforces CIDR arithmetic.
The offline Python example checks require canonical RFC1918 IPv4 address spaces,
subnet containment in the VNet, pairwise nonoverlap of the two subnets, an
integration subnet /24 or larger, and an endpoint subnet /29 or larger. These checks
apply to the example and main defaults, not every arbitrary deployment input.
External network overlap, future capacity and Azure acceptance remain separate
considerations. See [Networking](NETWORKING.md) for subnet roles and DNS behavior.

For names, uppercase ASCII letters are lowercased and every unsupported character
is replaced with 0 before composition. Supply lowercase alphanumeric inputs
instead of relying on normalization. Different inputs can normalize to the same
name. Syntactic bounds do not guarantee global uniqueness, name availability,
reserved-word acceptance, regional SKU support or quota.

## Deterministic names

With p and s the normalized prefix and suffix, and environment restricted to dev:

| Resource | Formula | Length from input bounds | Fictional default |
| --- | --- | --- | --- |
| StorageV2 | p + environment + s | 11-21 | demodevsample01 |
| App Service Plan | p-dev-plan-s | 18-28 | demo-dev-plan-sample01 |
| Web App | p-dev-web-s | 17-27 | demo-dev-web-sample01 |
| VNet | p-dev-vnet-s | 18-28 | demo-dev-vnet-sample01 |
| Blob endpoint | p-dev-blob-pe-s | 21-31 | demo-dev-blob-pe-sample01 |
| Web endpoint | p-dev-web-pe-s | 20-30 | demo-dev-web-pe-sample01 |
| Key Vault | kv + p + environment + s | 13-23 | kvdemodevsample01 |
| Vault endpoint | vault name + -pe | 16-26 | kvdemodevsample01-pe |
| Blob container | app-data | 8 | app-data |

Storage names stay within 3-24 lowercase ASCII alphanumerics; plan and Web App
names use the narrower alphanumeric/hyphen subset within their module length
bounds. The vault begins with letters and uses the same normalized alphanumeric
input parts. Storage, Web App, and Key Vault names require global uniqueness.
No private resource identifiers belong in the example.

## Mandatory composition and main outputs

Network receives all three address prefixes. DNS receives network.vnetId; Web
receives plan.planId and network.integrationSubnetId. Endpoints receive
network.privateEndpointSubnetId, storage.storageId, web.appId and both DNS zone
IDs. Key Vault uses the same VNet and endpoint subnet. The container uses the
composed storage account, and the authorization module receives its name, the
vault name, and the Web App principal ID from module outputs. Public network
access is fixed to Disabled for the Web App, storage account, and vault.
See [Identity and secrets](IDENTITY.md).

| Main output | Owning module |
| --- | --- |
| `storageName` | storage |
| `storageId` | storage |
| `planName` | plan |
| `planId` | plan |
| `appName` | web |
| `appId` | web |
| `principalId` | web |
| `vnetId` | network |
| `integrationSubnetId` | network |
| `privateEndpointSubnetId` | network |
| `blobPrivateEndpointId` | endpoints |
| `webPrivateEndpointId` | endpoints |

All twelve outputs are nonsecret strings from their owning module outputs.
principalId identifies the managed identity; it is not a credential. Values
resolve during deployment and are not observed runtime evidence.
blobPrivateDnsZoneId and webPrivateDnsZoneId are internal DNS module outputs,
and vaultName and containerName are internal authorization inputs. The
[module guide](../infra/modules/README.md) lists exact
interfaces and resources. See [Compute](COMPUTE.md), [Storage](STORAGE.md), and
[Web security](WEB_SECURITY.md) for fixed resource controls.

## Fictional dev example

[dev.bicepparam](../params/dev.bicepparam) binds to ../infra/main.bicep and
explicitly assigns all nine parameters. It selects dev, eastus, demo, sample01,
B1, the three CIDR defaults above, and fictional environment/project/purpose tags.
It includes no subscription IDs, tenant addresses, resource IDs or credentials.
The illustrative region is not a placement recommendation. Select suitable
names, region, quota and provider support for any separately authorized deployment;
B1 remains cost-bearing. Source and compiled parameter assertions inspect the
literal interface and offline address policy without evaluating ARM expressions
or establishing runtime reachability. Identifier patterns are not a comprehensive
secret scanner. No passing-check or deployment result is implied by an example.
