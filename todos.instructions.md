# Azure Secure Blueprint v0.2.0 — private networking task instructions

Status: PLANNED. This branch is for code and test implementation, not proof that infrastructure was deployed or that connectivity works.
Source: October 28 release roadmap and current v0.1.0 Bicep modules/tests. Implement one numbered task at a time; one blank line between task blocks, none within. Do not alter main or publish a release from this branch.
Constraints: Source-only, resource-group scope, Azure Bicep 0.37.4 reference compiler, Bash and Python 3.12 standard-library unittest, GitHub Actions offline checks. No Azure subscription, login, CLI auth, what-if, live deployment, secrets, tenant IDs, resource creation, Azure spend or claim of observed access. Keep publicNetworkAccess Disabled for Web App/Storage; do not add a public-facing demo app, Key Vault, RBAC, diagnostics, Application Gateway, database or monitoring in v0.2.0.
Required design: Existing resource group hosts a VNet with two *distinct* non-overlapping subnets: App Service regional integration subnet delegated to Microsoft.Web/serverFarms (outbound); private endpoint subnet for inbound Web App private endpoint and Storage Blob private endpoint. Use a private DNS zone for privatelink.azurewebsites.net and a separate zone for privatelink.blob.core.windows.net, with VNet links and private DNS zone groups. App Service integration and its inbound private endpoint solve different directions; never describe VNet integration as an inbound private endpoint. Storage remains independent; no App-to-Storage RBAC or application code exists. Use literal fictional RFC1918 CIDR examples.
Note: Existing tests/test_composition_contract.py, test_parameter_contract.py, test_repository_layout.py and negative security fixtures encode the exact three-module v0.1.0 composition and six dev parameters. Update the tests intentionally to accommodate *only* the new v0.2.0 resources; preserve checks for unexpected resources, secret outputs and weakening of existing fixed controls.
Operator policy: Coding agents may author code, tests and docs and mark work IMPLEMENTED_UNVERIFIED, but cannot claim that commands ran if not actually executed. Human operator reviews actual CI logs and explicitly approves merge, tag and release.

TASK 001 | Freeze v0.2.0 networking and threat boundaries
Status: IN_PROGRESS
Depends on: None
Files: docs/V0.2.0_NETWORKING.md; docs/ARCHITECTURE.md; docs/THREAT_MODEL.md
Implementation: Specify one resource-group VNet, two subnets with distinct functions, VNet integration outbound, inbound Web App Private Endpoint with sites groupId, Storage Blob Private Endpoint with blob groupId, two private DNS zones and zone groups. Show no public inbound, no app-to-storage permission/RBAC or actual network path verification. Identify regional co-location, DNS dependencies, basic plan compatibility, name constraints and potential spend if deployed.
Tests: Documentation link and threat-boundary checks; do not make runtime security claims.
Acceptance: The architecture graph, CIDRs and trust boundaries are clear, with unsupported v0.3+ services explicitly excluded.

TASK 002 | Validate fictional CIDR and subnet inputs
Status: IN_PROGRESS (independent CIDR tests added; Bicep main/parameter integration pending)
Depends on: 001
Files: infra/main.bicep; params/dev.bicepparam; tests/test_dev_params.py; tests/test_parameters.py
Implementation: Add bounded nonsecret VNet CIDR, integration subnet CIDR and endpoint subnet CIDR parameters with coherent RFC1918 examples (e.g., 10.42.0.0/16; 10.42.1.0/26; 10.42.2.0/27). Source/test checks must detect overlap, non-subnet CIDR, public ranges and malformed inputs using Python ipaddress; document that Bicep type/parameter checks alone cannot prove CIDR relationships at deployment.
Tests: Positive fixture, overlaps, CIDR outside VNet, public ranges, invalid prefixes and supernet cases; preserve existing six-parameter contracts additively.
Acceptance: No unverified example identifiers, credentials or tenant-specific values in source.

TASK 003 | Author virtual network and delegated subnet module
Status: IN_PROGRESS (standalone Bicep module compiles; main composition and full tests pending)
Depends on: 002
Files: infra/modules/network.bicep; infra/main.bicep; tests/test_network_contract.py
Implementation: Add one Microsoft.Network/virtualNetworks resource and two subnets. Delegate the integration subnet to Microsoft.Web/serverFarms; keep the private endpoint subnet separate with private endpoint network policy posture stated explicitly. Return only VNet and subnet IDs as nonsecret outputs; preserve resource-group scope, location and tags.
Tests: Fresh compiled ARM asserts exactly one VNet, two subnet roles, CIDRs, delegation, scope, outputs, and rejection of same subnet/reused subnets.
Acceptance: Bicep lint/build/build-params and local contract tests succeed in an operator-run check; no Azure call.

TASK 004 | Integrate Linux Web App with outbound subnet
Status: TODO
Depends on: 003
Files: infra/modules/web-app.bicep; infra/main.bicep; tests/test_web_security_contract.py; tests/test_network_contract.py
Implementation: Pass integration subnet resource ID from VNet module output to App Service using a supported 2024-04-01 Web App VNet integration field or sites/networkConfig resource, selected after checking official API schema. Preserve original plan reference, system-assigned identity, HTTPS/TLS settings, FTPS/debug disabled and publicNetworkAccess Disabled. Document outbound-only semantics and optional route-all limits; no live connectivity claim.
Tests: VNet subnet ID reference, correct dependency, negative mutation drops integration, regression verifies fixed web security.
Acceptance: No integration configured on private endpoint subnet.

TASK 005 | Private DNS zones and VNet links
Status: TODO
Depends on: 003
Files: infra/modules/private-dns.bicep; infra/main.bicep; tests/test_private_dns_contract.py
Implementation: Add privatelink.azurewebsites.net and privatelink.blob.core.windows.net private DNS zones, each linked to the VNet for resolution. Record authoritative Azure DNS naming and DNS topology; do not embed assumed IP addresses, public resolvers or observed DNS answers. Make output identifiers nonsecret only.
Tests: Separate zone names, expected VNet links and registration=false; reject zone swaps, missing links, unexpected zone suffixes.
Acceptance: Private DNS configuration is represented as authored intent, not verified resolution.

TASK 006 | Storage Blob private endpoint
Status: TODO
Depends on: 003,005
Files: infra/modules/private-endpoints.bicep; infra/main.bicep; tests/test_private_endpoint_contract.py
Implementation: Add Storage Blob Private Endpoint targeting storage module resource ID, groupIds=['blob'], associated only with private endpoint subnet, and a privateDnsZoneGroup linking the Blob DNS zone. Keep storage publicNetworkAccess Disabled, allowSharedKeyAccess false, allowBlobPublicAccess false and TLS1_2.
Tests: Target resource ID, groupId, subnet, DNS association, no secrets and independent original storage security controls; negative wrong groupId or public access.
Acceptance: No File/Queue/Table/DFS private endpoint is implied or claimed by the Blob-only example.

TASK 007 | Web App inbound private endpoint
Status: TODO
Depends on: 003,004,005,006
Files: infra/modules/private-endpoints.bicep; infra/main.bicep; tests/test_private_endpoint_contract.py
Implementation: Add Web App Private Endpoint with groupIds=['sites'], target App Service ID, private endpoint subnet and Azure Web App private DNS zone group. Explicitly distinguish private inbound from App Service regional VNet integration outbound. Keep public ingress disabled and no app workload; no web URL availability claims.
Tests: Correct Web App target/zone/group/subnet, no public endpoint opening, negative mutation swapping endpoints or subnets.
Acceptance: Both private endpoints and zone groups are present in compiled ARM, never asserted live.

TASK 008 | Update all compiled composition and output contracts
Status: TODO
Depends on: 003-007
Files: tests/test_composition_contract.py; tests/test_parameter_contract.py; tests/test_composition.py; tests/test_repository_layout.py; tests/test_security_regressions.py
Implementation: Extend the existing strict three-module and six-param v0.1.0 assertions to the exact new v0.2.0 module graph. Do not replace allowlists with accept-any logic or weaken secret-output, unexpected-resource, identity/TLS/storage tests. Update independent positive and mutation fixtures for new composed resources.
Tests: Extra resource rejected, omitted endpoint/zone/delegation fails, unexpected output/role assignment rejected, unchanged legacy controls.
Acceptance: Current validation suite retains previous security coverage while recognizing the added network topology.

TASK 009 | Extend offline security regression tests
Status: TODO
Depends on: 008
Files: tests/test_network_security_regressions.py; tests/arm_inspector.py; tests/test_security_docs.py
Implementation: Inspect freshly generated ARM trees using existing fail-closed inspector; reject malformed/linked/unsupported template shapes. Add distinct negative cases for subnet overlap, missing delegation, inappropriate endpoint network policies, missing DNS group/links, incorrect group IDs, accidental public network access, cross-resource wiring and secret-looking outputs. Tests must not evaluate ARM expressions as though they are runtime values.
Tests: Deterministic independent positive fixtures plus one mutation per control, with expected failures.
Acceptance: No fake evidence of actual isolation, DNS resolution, provider acceptance or Azure RBAC.

TASK 010 | Toolchain and GitHub Actions
Status: TODO
Depends on: 008,009
Files: scripts/check.sh; .github/workflows/ci.yml; docs/TOOLCHAIN.md; Dockerfile; tests/test_ci_workflow.py
Implementation: Keep bash check script running Bicep lint/build/build-params and Python unittest on clean generated artifacts, including new modules. Confirm pinned Bicep 0.37.4 supports selected non-preview API versions; update toolchain only if actually required, documenting version and regenerate provenance. Prefer reviewed SHA-pinned actions and checksum verification for Bicep download as an independent hardening improvement if feasible; coordinate exact workflow tests, never bypass failures.
Tests: All new resource assertions run offline under Docker and Actions without Azure credentials or deployment.
Acceptance: Failures stop CI and are not suppressed.

TASK 011 | Update architecture guide, constraints and README
Status: TODO
Depends on: 001-010
Files: README.md; docs/ARCHITECTURE.md; docs/V0.2.0_NETWORKING.md; docs/QUICKSTART.md; docs/VALIDATION.md; docs/THREAT_MODEL.md; docs/WEB_SECURITY.md; docs/STORAGE.md; SECURITY.md
Implementation: Provide a textual network/data-flow diagram showing delegated subnet, separate PE subnet, Blob/Web App private DNS, and missing RBAC/runtime app. Highlight that subnet address planning, DNS propagation, Azure provider policy/SKU compatibility, private endpoint approval, and actual reachability are unverified. Keep no-deployment path prominent.
Tests: All documentation links valid; forbidden claims of running public/private endpoints rejected.
Acceptance: New reader understands why Web App and storage remain unusable without auth/application connectivity.

TASK 012 | Prepare v0.2.0 changelog and release metadata
Status: TODO
Depends on: 010,011
Files: CHANGELOG.md; README.md; docs/VALIDATION.md
Implementation: Document networking features, tests and accurately known limitations for version 0.2.0. No tag or release until independently tested. Do not invent deployment dates, traffic, network logs, provider acceptance, cost estimates or operational guarantees.
Tests: Cross-file version, security and link consistency.
Acceptance: Repo is release-candidate source only and CI-verified once human runs checks.

TASK 013 | HUMAN ONLY — final verification and publishing
Status: HUMAN_ONLY
Depends on: 001-012 IMPLEMENTED_UNVERIFIED
Files: GitHub PR and release UI; generated local build/ artifacts
Operator actions: Review history and diff for sensitive data; run standalone Bicep 0.37.4 lint/build/build-params, Python 3.12 unittests and Docker no-network checks. Inspect nested ARM resources and negative mutations for exactly intended VNet, subnets, private endpoints, DNS associations and outputs. Push PR, verify checks green for PR SHA, squash merge and verify main CI; only then tag tested main commit v0.2.0 and publish human-reviewed release notes.
Pass conditions: No live Azure call or secret, original security controls preserved, explicit scope limits; v0.1.0 release remains immutable.
Failure handling: Repair actual source/tests and rerun, never weaken assertions or mark external connectivity verified without independent Azure deployment authorization.
