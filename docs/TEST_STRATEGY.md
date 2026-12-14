# Static test strategy and evidence limits

The suite uses Python 3.12 standard-library unittest through the offline pipeline
with standalone Bicep 0.37.4. Discovery includes all networking contract files.
See [Validation](VALIDATION.md) for reusable commands and covered contracts.

## Separate evidence sources

Source assertions inspect authored paths, parameter declarations, and documentation.
They cannot establish compiler acceptance or the effective ARM resource graph.
Compiled tests inspect `build/main.json` and `build/dev.parameters.json`, generated
locally by the authored offline check pipeline. Missing artifacts fail with build
advice. All compiled tests use the same loader to reject artifacts older than their
source/configuration
inputs, but timestamps are not provenance. The check pipeline must remove stale
output and compile afresh; no checked-in or synthetic fixture substitutes for the
production artifact in a compiled test.

One resource walker retains each resource's owning template and validates every
inline deployment branch, including branches after a matching resource. Linked
or unresolved deployments fail rather than disappearing from inventories. JSON
parsing rejects duplicate keys and nonstandard numeric constants. Temporary-file
regressions exercise missing and stale artifacts, changed module/configuration
inputs, and the additional dev parameter dependency.

The Bash runner also has isolated execution regressions with stub tools. They
check the enforced compiler version, successful command ordering, stale-output
removal, repository anchoring from a different working directory, paths containing
spaces, and failure propagation at each stage without invoking another test suite.

Synthetic cases in `tests/test_security_regressions.py` never read build artifacts.
They reuse the independent synthetic composition graph and explicitly author the
positive storage and Web App controls. These fixtures are not snapshots of the
implementation. Each negative starts from a fresh baseline, calls the same validator
used by the artifact tests, mutates one control, and requires `InspectionError` to
identify the intended field. A missing unrelated field or other exception must
not count as a successful negative case.

| Mutation | Validator code path | Required failure field |
| --- | --- | --- |
| Storage HTTPS off | `assert_storage_security` | `properties.supportsHttpsTrafficOnly` |
| Storage TLS lowered | `assert_storage_security` | `properties.minimumTlsVersion` |
| Shared Key enabled | `assert_storage_security` | `properties.allowSharedKeyAccess` |
| Blob public access enabled | `assert_storage_security` | `properties.allowBlobPublicAccess` |
| Storage public network enabled | `assert_storage_security` | `properties.publicNetworkAccess` |
| Web HTTPS off | `assert_web_security` | `properties.httpsOnly` |
| Main/SCM TLS lowered | `assert_web_security` | `properties.siteConfig.minTlsVersion` / `scmMinTlsVersion` |
| Web public network enabled | `assert_web_security` | `properties.publicNetworkAccess` |
| Managed identity removed | `assert_web_security` | missing `identity` |
| FTPS enabled | `assert_web_security` | `properties.siteConfig.ftpsState` |
| Remote debugging enabled | `assert_web_security` | `properties.siteConfig.remoteDebuggingEnabled` |
| Wrong integration subnet / Route All enabled | `assert_web_security` | `properties.virtualNetworkSubnetId` / `vnetRouteAllEnabled` |
| Key-returning output | Storage and composition output checks | named output or output inventory |
| Web App secret settings | `assert_web_security` | application settings or connection strings |
| Vault trusted-services bypass or public ingress | `assert_key_vault_contract` | `networkAcls.bypass` or `publicNetworkAccess` |
| Changed role, principal, or assignment scope | `assert_identity_access_contract` | role definition, principal, or scope |

Positive cases require the same validators to accept their independent baselines. Negative coverage does not establish full
coverage of provider behavior, every secret encoding, or every possible regression.

Networking uses independent ARM fixtures in test_network_contract.py,
test_private_dns_contract.py and test_private_endpoint_contract.py. Shared
assertions inspect both these fixtures and the owning modules extracted from
fresh build/main.json. Subnets are inline properties.subnets entries, not
standalone resources. Mutations exercise missing/duplicate subnets, wrong
delegation or endpoint policy, custom DNS, service/subnet cross-wiring, wrong
Blob/sites groups, missing/duplicate zone groups, swapped DNS zones, wrong child
parents/dependencies, manual connections/records and unexpected resources.

Routing checks require the integration subnet reference and explicit Route All
false while preserving disabled public ingress. Composition checks require
exactly nine modules with the intended dependencies,
interfaces and twelve nonsecret main outputs. Cycles, wrong output references,
unexpected child resources, extra role assignments, and secret expressions under
allowed names are negative controls. The DNS zone IDs, vault name, and container
name remain internal to the module graph.

The shared offline address helper checks both main default literals and compiled
dev parameter literals. Independent default and alternate layouts cover valid
RFC1918 IPv4 networks. Negative cases include malformed CIDRs, IPv6, host bits,
public ranges, containment failures, overlapping/equal subnets and insufficient
integration capacity. These example checks do not make Bicep enforce address
arithmetic for arbitrary deployment inputs.

## Expressions and runtime limitations

Bicep compilation can preserve ARM expressions such as parameter references,
module outputs, and runtime `reference()` calls. The inspector does not evaluate
them. Security controls that should be fixed literals fail on unresolved expressions;
known plan and identifier wiring is checked structurally. Identity principal IDs
are unavailable until deployment and are not treated as runtime evidence.

DNS resolution, endpoint approval, effective authorization and runtime reachability
are outside static expression inspection. See [Networking](NETWORKING.md) for the
declared traffic paths and security boundaries.

Static checks do not prove Azure accepted deployment, effective
policy/RBAC, actual network isolation, name uniqueness, SKU availability, pricing,
or production readiness. The reference declares private networking and
resource-scoped RBAC. An application workload and secret values are outside
the template. The suite reports results for the declared contracts.
