# Managed identity and secrets

The Web App uses its system-assigned Microsoft Entra identity. Private endpoints
provide intended network paths. Azure RBAC defines what the identity can read
once it has network reachability.

| Built-in role | Assignment scope | Access granted |
| --- | --- | --- |
| Key Vault Secrets User | The dedicated Key Vault | Read secret contents in this vault. |
| Storage Blob Data Reader | The `app-data` container on the blueprint storage account | Read and list blobs in this container. |

The [authorization module](../infra/modules/identity-access.bicep) takes the Web
App's `principalId` and the names of the deployed resources from module
outputs. It sets `principalType` to `ServicePrincipal` and derives each
assignment name from the resource scope, principal, and role. This makes the
names repeatable for the same identity and targets. The template grants no
write access through these assignments. Separately assigned or inherited roles
can change effective permissions. See [Key Vault roles](https://learn.microsoft.com/en-us/azure/key-vault/general/rbac-guide)
and [Blob data roles](https://learn.microsoft.com/en-us/azure/storage/blobs/assign-azure-role-data-access).

## Key Vault network and recovery settings

The [vault module](../infra/modules/key-vault.bicep) declares a Standard vault
in the deployment tenant. It uses RBAC with an empty legacy access-policy list,
disables public network access, and sets the network ACL to deny by default with
no trusted-service bypass. VM deployment, disk encryption, and ARM template
secret retrieval integrations are disabled. The `vault` private endpoint
uses the shared private-endpoints subnet. Its DNS group associates
`privatelink.vaultcore.azure.net` with the endpoint and the linked VNet. A
client uses the normal `<vault-name>.vault.azure.net` hostname. See
[Networking](NETWORKING.md).

Soft delete retains a deleted vault for 90 days. Purge protection prevents
permanent deletion during that period, so a deleted vault can reserve its
globally unique name until recovery or retention expiry. Recovering a vault
requires reviewing and restoring related role assignments and integrations.
See [Azure Key Vault soft-delete](https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview).

## Secret and data lifecycle

The vault and container start empty in a fresh deployment. A separately
authorized principal can populate secrets or blobs through the service data
planes from a client with the intended private route and DNS. Keep secret
values out of Bicep, parameter files, app settings, outputs, and logs. The
Web App includes neither an application workload nor native Key Vault
references. The template keeps Route All false. Private Key Vault references
for Linux App Service have additional routing requirements. See
[App Service Key Vault references](https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references).

An Azure deployment would require resource creation permissions plus
`Microsoft.Authorization/roleAssignments/write` at the applicable scopes.
When reusing an existing account, confirm that granting read access to any
existing `app-data` contents is intended. Recreating the system-assigned
identity changes its principal ID. An incremental deployment can create the
new grants, and an authorized operator must review the old grants separately.
Offline validation covers the declared role and scope expressions. Effective
authorization and propagation are properties of the target environment. See
[Validation](VALIDATION.md).
