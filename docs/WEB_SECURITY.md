# Isolated Linux Web App contract

`infra/modules/web-app.bicep` defines a resource-group-scoped Linux Web App using
`Microsoft.Web/sites@2024-04-01`. Inputs are `name`, `location`, nonsecret `tags`,
`planId`, and required `integrationSubnetId`. Both resource-ID parameters have
`@minLength(1)` and no default. The caller supplies a compatible Linux App Service
Plan and a delegated integration subnet in the same region as the Web App.
Main composition obtains these IDs from the plan and network modules.
The name must follow the main naming contract; decorators bound it to 2-60
characters. `infra/main.bicep` passes `plan.outputs.planId` and
`network.outputs.integrationSubnetId`, establishing both deployment dependencies.
The retained Linux Basic plan supports the template's integration and private
endpoint design; its SKU choices are described in the [compute guide](COMPUTE.md).

The resource uses `kind: 'app,linux'` with system-assigned managed identity. Fixed
properties require HTTPS, disable public network access, and set main and SCM
minimum TLS to `1.2`. `siteConfig.ftpsState` is `Disabled` and
`siteConfig.remoteDebuggingEnabled` is `false`. These controls are not exposed as
parameters. The chosen API's property contract is documented in Microsoft's
[sites reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.web/2024-04-01/sites).

Platform runtime settings are intentionally minimal: no language stack version,
container image, startup command, app settings, publishing credentials, or package
is configured. No code or artifact deployment and no runtime application are
included. This is an infrastructure shell, not a functioning application or
public website. A future workload must make its own explicit runtime choices.

`properties.virtualNetworkSubnetId` references `integrationSubnetId` as the
single outbound VNet integration mechanism. The `app-integration` subnet is
delegated to `Microsoft.Web/serverFarms`; the Web App remains a managed service
outside the VNet. `properties.vnetRouteAllEnabled` is explicitly `false`: ordinary
internet egress is not forced through the VNet. There is no additional
`sites/networkConfig` resource, DNS override, or application setting for routing.

Inbound private requests use a separate `sites` private endpoint in the
`private-endpoints` subnet, declared by the endpoint module. Public ingress
remains disabled; outbound integration does not itself supply inbound access.
The private DNS zone group associates the endpoint with
`privatelink.azurewebsites.net`, including app and SCM DNS records without a
separate SCM endpoint. Private SCM reachability is a client DNS and network
design consideration, not a claim of exercised SCM access or a deployment
workflow. See the [networking guide](NETWORKING.md) for normal hostnames, DNS
ownership, and traffic paths.

The outbound paths to Blob and Key Vault provide network reachability in the
declared design. The composition grants the app identity read access to the
`app-data` container and dedicated vault through separate RBAC assignments.
An application storage connection and native Key Vault references are outside
this template. See [Identity and secrets](IDENTITY.md).

Only nonsecret `appId`, `appName`, and `principalId` are output. A principal ID is
an identity identifier, not a credential. Its expression is resolved by Azure only
when the Web App identity exists at deployment; source inspection and template
compilation cannot supply or verify an actual principal ID. No runtime references
are treated as verified values by the static assertions.

These settings describe source-only template intent and do not
establish production readiness, effective policy, provider acceptance, or runtime
security. The associated plan is cost-bearing if deployed. Tests in
`tests/test_web_security_contract.py` inspect the nested resource in fresh
`build/main.json` after composition. They require literal values for fixed security
controls, check plan/subnet references, routing, and output wiring structurally,
and fail explicitly when the artifact or Web App is missing. This inspection
does not establish DNS resolution, successful application authentication, SCM
reachability, or an application-to-storage transaction.
