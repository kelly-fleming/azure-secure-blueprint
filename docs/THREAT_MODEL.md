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
the sites and Blob private endpoints. Neither subnet separation nor Private Link
supplies application authentication or data-plane authorization.

Contributors can weaken a resource or its assertion; a compromised compiler or
mutable action reference can undermine static checks. Management-plane actors
can alter public access, DNS, endpoint associations, routing or permissions after
deployment independently of source. Templates cannot police those changes.

| Threat | Declared control and purpose | Residual risk |
| --- | --- | --- |
| Public data-plane exposure | Both services set publicNetworkAccess to Disabled; anonymous blob public access and Shared Key are disabled. The sites private endpoint provides the intended inbound path. | Private clients still need the intended DNS and network path. Public access can be changed through the management plane. Declared controls are not evidence of effective isolation. |
| Lateral access from connected systems | Separate app-integration and private-endpoints subnets distinguish outbound delegation from inbound endpoint access. Only integration delegates to Microsoft.Web/serverFarms. | The endpoint subnet is not a complete security boundary. No NSG policy filters lateral traffic; other VNet-connected systems may reach endpoints. Network reachability does not grant data-plane authorization. |
| DNS or endpoint misassociation | The Blob connection targets storageId/blob; the Web connection targets appId/sites. Each endpoint has one matching DNS zone group, and each private DNS zone has a link to the intended VNet with registration disabled. | Wrong service IDs, subnet IDs, zone groups or VNet links could redirect or break the intended path. DNS zone association is not proof of observed resolution, endpoint approval or service identity. No manual A records are declared. |
| Address-space mistakes | Offline example checks require canonical RFC1918 IPv4, subnet containment and nonoverlap, with integration capacity /24 or larger. | Bicep decorators do not enforce CIDR arithmetic. Configurable CIDRs can conflict with an external network or be changed outside the checked example; static checks cannot establish Azure acceptance or future address capacity. |
| Outbound exfiltration | Integration provides an intended private path to the Blob endpoint; storage public ingress remains disabled. | vnetRouteAllEnabled is false. Ordinary internet egress is not forced into the VNet. No firewall, NAT gateway, UDR or egress inspection restricts outbound destinations. Private endpoints do not prevent a compromised workload from exfiltrating to other reachable destinations. |
| Unauthorized storage access | No role assignments (RBAC), credentials or application storage connection are supplied. | A managed identity alone grants no storage permissions. Identity, network access and authorization remain separate. A future workload would need explicit data permissions and its own application security design. |
| Weak transport or administrative access | Storage requires HTTPS and TLS 1.2; Web App requires HTTPS, app/SCM TLS 1.2, disabled FTPS and disabled remote debugging. | No App Service deployment runtime or application is supplied to assess authentication, authorization, patching or actual TLS negotiation. Private SCM DNS and client reachability do not establish successful administrative access. |
| Credential disclosure | No secret inputs, key retrieval or credential outputs are included; Shared Key is disabled. | Static patterns are not a complete secret scanner. Contributors must avoid secrets in source, tags, logs and generated output. No Key Vault is included. |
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

There are no role assignments, Key Vault or monitoring resources, storage
container, application settings, application package or code/artifact deployment.
No authorized app-to-storage transaction is demonstrated. The managed identity
is an identity declaration, and the intended Blob network path does not supply
permissions. No production support or operational recovery design is implied.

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
