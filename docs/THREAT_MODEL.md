# Threat model and security boundaries

Azure Secure Blueprint is a fictional, source-only reference architecture. This
model describes static configuration and residual risks, not observed runtime
security, a deployed application, or production assurance. It contains no
application workload or customer data. See the [architecture](ARCHITECTURE.md)
and [networking guide](NETWORKING.md) for resource ownership and intended paths.

## Actors and trust boundaries

Internet clients, intended private clients, other VNet-connected systems,
contributors, and operators with management-plane permissions have different
access paths. A resource group is a management scope, not a network boundary.
The managed Web App is outside the VNet; its delegated app-integration subnet
supports outbound private requests. The separate private-endpoints subnet hosts
the sites, Blob, and Key Vault private endpoints. Application authentication
and data-plane authorization require their own controls.

Contributors can weaken a resource or its assertion; a compromised compiler or
mutable action reference can undermine static checks. Management-plane actors
can alter public access, DNS, endpoint associations, routing or permissions after
deployment independently of source. Templates cannot police those changes.

| Threat | Declared control and purpose | Residual risk |
| --- | --- | --- |
| Public data-plane exposure | Web App, Storage, and Key Vault set publicNetworkAccess to Disabled. Storage disables anonymous blob public access and Shared Key. The vault disables trusted-service bypass. | Private clients still need the intended DNS and network path. Public access can be changed through the management plane. |
| Lateral access from connected systems | Separate app-integration and private-endpoints subnets distinguish outbound delegation from inbound endpoint access. Only integration delegates to Microsoft.Web/serverFarms. | The endpoint subnet is not a complete security boundary. No NSG policy filters lateral traffic; other VNet-connected systems may reach endpoints. Network reachability does not grant data-plane authorization. |
| DNS or endpoint misassociation | The connections use the storage account's blob group, the Web App's sites group, and Key Vault's vault group. Each endpoint has one matching DNS zone group and each zone has a VNet link with registration disabled. | Wrong service IDs, subnet IDs, zone groups, or VNet links could redirect or break the intended path. DNS resolution, endpoint approval, and service identity require live verification. |
| Address-space mistakes | Offline example checks require canonical RFC1918 IPv4, subnet containment, nonoverlap, and enough addresses for three private endpoints. | Bicep decorators do not enforce CIDR arithmetic. Configurable CIDRs can conflict with an external network or be changed outside the checked example; static checks cannot establish Azure acceptance or future address capacity. |
| Outbound exfiltration | Integration provides an intended private path to the Blob endpoint; storage public ingress remains disabled. | vnetRouteAllEnabled is false. Ordinary internet egress is not forced into the VNet. No firewall, NAT gateway, UDR or egress inspection restricts outbound destinations. Private endpoints do not prevent a compromised workload from exfiltrating to other reachable destinations. |
| Unauthorized data access | The system-assigned identity receives Storage Blob Data Reader on one container and Key Vault Secrets User on the dedicated vault. | Inherited or later assignments can widen effective access. A compromised workload could use the defined grants to read the vault's secrets and container contents. |
| Weak transport or administrative access | Storage requires HTTPS and TLS 1.2; Web App requires HTTPS, app/SCM TLS 1.2, disabled FTPS and disabled remote debugging. | No App Service deployment runtime or application is supplied to assess authentication, authorization, patching or actual TLS negotiation. Private SCM DNS and client reachability do not establish successful administrative access. |
| Credential disclosure | The vault starts empty. The template has no secret inputs, secret retrieval, application settings, or credential outputs. | Populate the vault through an authorized private data-plane path. Avoid secret values in source, tags, logs, and generated output. |
| Vault deletion | Soft delete and purge protection retain deleted vaults for 90 days. | Recovery requires appropriate operator permissions and review of restored access. The deleted vault can continue to reserve its name. |
| Management-plane drift and incidents | Source and compiled ARM assertions describe fixed controls and resource associations. | No monitoring, alerting, audit-log integration, drift detection or incident-response automation is provisioned. An operator can change resources independently of source. |
| Tool or dependency compromise | Local modules and restricted CI permissions reduce dependency and access scope. | Static checks cannot establish compiler integrity or tool trust. Mutable action references and operator tools remain trust dependencies. |
| Accidental spend or unsuitable placement | The supported checking workflow has no deployment command. | Infrastructure would bill if deployed, even without traffic. Region, quota, SKU availability and pricing need environment-specific assessment. |

## Reference scope and exclusions

This small reference architecture makes service, subnet and DNS associations
explicit without selecting an organization's traffic policy or connectivity
infrastructure. No NSG policy or egress inspection is included because permitted
sources and destinations depend on the consuming environment. This exclusion
leaves lateral access and outbound exfiltration risks; it is not an isolation
claim. There is no hybrid access, VPN, ExpressRoute or peering configuration.
No DNS resolver or hybrid DNS forwarding is included: the declared design uses
Azure-provided DNS and VNet-linked private zones, without provisioning private
clients or an on-premises name-resolution path.

The template includes no monitoring, application settings, native Key Vault
references, or code/artifact deployment. No authorized app-to-storage or
app-to-vault transaction is demonstrated. See [Identity and secrets](IDENTITY.md)
for permission and recovery boundaries.

## Evidence limits

Template compilation cannot prove effective policy, SKU availability, global name
uniqueness, costs, or real deployment. It cannot establish DNS resolution,
provider acceptance, endpoint approval, effective RBAC, actual TLS negotiation,
or runtime reachability. Generated principal IDs remain deployment-time values,
not observed evidence. Source and synthetic assertions do not replace the fresh
compiled artifact; compiled assertions do not replace runtime assessment.
See [Test strategy](TEST_STRATEGY.md) and [Validation](VALIDATION.md) for static
coverage and evidence boundaries.

Report suspected vulnerabilities according to the [security policy](../SECURITY.md).
This model records configured intent and residual risks, not a security certification.
