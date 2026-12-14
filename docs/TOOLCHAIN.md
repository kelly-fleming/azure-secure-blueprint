# Toolchain and resource API policy

## Standalone compiler reference

The initial pinned standalone Bicep CLI version is **0.37.4** (release tag
`v0.37.4`). This is a reproducibility reference, not a claim that it is the latest
release. An operator can obtain the platform-appropriate standalone executable
from the [official release](https://github.com/Azure/bicep/releases/tag/v0.37.4)
and place it on PATH as `bicep`. Review release provenance and download integrity
before installation. The Docker runner installs this version during image build.

Azure CLI, Azure account authentication, and a subscription are not required for
the intended local lint/build workflow. Python 3.12 with standard-library unittest
is the test-suite reference; no third-party Python packages are required. The
check runner rejects other Bicep versions before compilation. See
[Validation](VALIDATION.md) for completed local checks and technical limits.

## Lint policy

The root `bicepconfig.json` enables `analyzers.core.enabled`. It applies to Bicep
sources below the repository root, including the entry point and local modules.
Rules not listed retain the selected compiler's defaults. The structure and rule
IDs follow Microsoft's [linter configuration reference](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/bicep-config-linter).

| Published rule | Level | Reason |
| --- | --- | --- |
| `no-hardcoded-env-urls` | error | Keep cloud environment endpoints derived from the environment rather than embedding cloud-specific hosts. |
| `no-unused-params` | error | Keep the public parameter contract connected to template behavior. |
| `secure-secrets-in-params` | error | Reject parameters the analyzer identifies as possible unprotected secrets; this release should have no secret inputs. |
| `outputs-should-not-contain-secrets` | error | Reject possible secret exposure through deployment outputs, including secure parameter values and key-returning functions. |

An error-level diagnostic is intended to fail compilation rather than remain an
advisory warning. See the published rules for
[secret parameters](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/linter-rule-secure-secrets-in-parameters)
and [secret outputs](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/linter-rule-outputs-should-not-contain-secrets).
These are heuristic checks, not proof that source or outputs contain no secrets.
All four are configured published rule IDs; local lint/build accepted the
configuration with the pinned executable. Do not silently
disable a rule to accommodate an unexpected diagnostic or compiler mismatch.
The exact public-cloud Private Link names for Blob and Key Vault have documented
declaration-level exceptions to `no-hardcoded-env-urls`. The rule stays at error
level for the rest of the source.

## Stable resource API choices

These are explicit non-preview API versions for the local modules, chosen
to keep the example's contracts fixed rather than follow a moving latest version.
The linked Microsoft resource references document their resource-group scope and
property contracts; they do not establish successful deployment in any region.

| Resource type | API version | Rationale and reference |
| --- | --- | --- |
| `Microsoft.Web/serverfarms` | `2024-04-01` | Stable plan contract with Linux `reserved` and SKU/capacity properties; [reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.web/2024-04-01/serverfarms). |
| `Microsoft.Web/sites` | `2024-04-01` | Same Web API generation, with identity, plan reference, HTTPS, public network access, and main/SCM TLS controls; [reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.web/2024-04-01/sites). |
| `Microsoft.Storage/storageAccounts` | `2023-05-01` | Stable StorageV2 contract with HTTPS, TLS, public/blob access, shared-key, and default OAuth properties; [reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.storage/2023-05-01/storageaccounts). |
| `Microsoft.Network/virtualNetworks` | `2024-05-01` | VNet and inline subnet contract; see the [module inventories](../infra/modules/README.md). |
| `Microsoft.Network/privateDnsZones` and child `virtualNetworkLinks` | `2020-06-01` | Private zones and disabled-registration links; see [Networking](NETWORKING.md). |
| `Microsoft.Network/privateEndpoints` and child `privateDnsZoneGroups` | `2024-05-01` | Endpoint and matching zone-group associations; see [Networking](NETWORKING.md). |
| `Microsoft.KeyVault/vaults` | `2023-07-01` | Standard vault, network ACLs, RBAC, and recovery controls. [Vault resource reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.keyvault/2023-07-01/vaults) |
| `Microsoft.Storage/storageAccounts/blobServices/containers` | `2023-05-01` | Private Blob container using the same API generation as storage. [Container resource reference](https://learn.microsoft.com/en-us/azure/templates/microsoft.storage/2023-05-01/storageaccounts/blobservices/containers) |
| `Microsoft.Authorization/roleAssignments` and `roleDefinitions` | `2022-04-01` | Resource-scoped role assignments and built-in role references. [Azure RBAC reference](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/scenarios-rbac) |

These versions are used by the local modules composed from the entry point.
Local compilation completed without diagnostics. Provider acceptance, policy,
and regional availability depend on the target Azure environment.

## Operator-controlled updates

To change the compiler pin, review the official release notes and supported rule
IDs, then update this reference and any subsequently authored script or CI version
pins together in one change. Obtain the new standalone executable independently.
When execution is authorized, record the actual CLI version and lint/build/test
results in the operator verification record; do not infer compatibility from JSON
configuration tests alone. Investigate diagnostics before accepting the update.

To change a resource API, review its provider change log and property reference,
update this table and the corresponding module declaration together, and adjust
affected contract assertions for intentional changes. Keep non-preview versions
unless a separately documented requirement justifies otherwise. Run the full check script with the selected toolchain before accepting the
change. Deployment compatibility depends on the target Azure environment.
