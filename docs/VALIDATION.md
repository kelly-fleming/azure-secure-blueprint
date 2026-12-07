# Offline validation workflow

Azure Secure Blueprint uses local lint, Bicep compilation and Python unittest
assertions to inspect source and compiled-template contracts. No Azure account,
Azure CLI, subscription, credentials or authentication is required. This workflow
performs no deployment or runtime application checks.

On December 7, 2026, the v0.2.0 source passed the local Docker check using
Bicep 0.37.4 and Python 3.12.16. With container networking disabled, the check
completed Bicep lint, template and dev parameter compilation, and all 120 unittest
cases. These results cover the offline contracts described below. Azure deployment
and connectivity remain unverified.

## Tools and supported commands

Install standalone Bicep CLI **0.37.4** on PATH as bicep and Python **3.12 or newer**
on PATH as python. Use Bash (Git Bash is an option on Windows) with standard
dirname, mkdir and rm utilities. The script checks executable availability,
enforces Bicep 0.37.4 and Python's minimum version, and does not install tools.
See [Toolchain](TOOLCHAIN.md) and
[Quickstart](QUICKSTART.md) for setup and the Docker workflow. Rebuild the Docker
image after source edits; the run uses --network none and the same check script.

From the repository root:

```bash
bash scripts/check.sh
```

The script anchors paths to its own repository directory, including when invoked
by absolute path from another working directory. It uses set -Eeuo pipefail and
stops on the first failure with nonzero status. Missing tools or an older Python
produce setup advice. It creates ignored build/ and removes both named generated
artifacts before lint and compilation. Its command sequence is:

```bash
bicep lint infra/main.bicep
bicep build infra/main.bicep --outfile build/main.json
bicep build-params params/dev.bicepparam --outfile build/dev.parameters.json
python -m unittest discover -s tests -v
```

For direct investigation, create build/ and delete both old generated files
before using these commands. Stop on any failure: old or partial output is not
evidence. After correcting the cause, rerun the full script so it clears outputs
and recompiles. Avoid concurrent checks in one checkout because the artifact
paths are shared. Generated build/ files stay local and ignored.

Formatting is intentional source maintenance; CI does not rewrite source.
The check script does not format, install packages, authenticate to Azure, run
what-if, publish modules or deploy resources. CI installs the pinned tools and
invokes the same script with no Azure credentials or secrets. Building the Docker
image needs internet access for tools; the container check run needs none.

## Contract coverage

| Area | Authored assertions |
| --- | --- |
| Resource security | Linux Basic plan SKU/capacity, managed identity, disabled public access, HTTPS/TLS/SCM, disabled FTPS/debugging, Shared Key and blob public access, and default OAuth. |
| Composition | Six exact module inventories, parameter/output ownership and dependencies; twelve nonsecret main outputs and internal DNS outputs. |
| Network | One VNet with two inline subnets, delegated integration, endpoint policy, Azure-provided DNS and rejection of unexpected network resources. |
| Private DNS | Exact zones and child VNet links, global location, disabled registration, parent/name/dependency associations and rejection of manual records. |
| Endpoints | Blob/storage and sites/app associations, endpoint subnet, automatic connections and one matching child DNS zone group per endpoint. |
| Routing | Required integration subnet reference and explicit Route All false; inbound access is a separate endpoint contract. |
| Addresses | Nine fictional dev inputs and main defaults; canonical RFC1918 IPv4, containment, nonoverlap and conservative integration capacity. CIDR arithmetic is an offline example check, not a Bicep decorator. |
| Mutations | Independent positives and single-control negatives for security, cross-wiring, missing/duplicate resources, wrong zones/subnets, unsafe outputs and invalid address layouts. |
| Repository | Local links, documented interfaces, project identity, workflow/source patterns, editor conventions and license boundaries. |

Unittest discovery includes the networking test files without a separate runner.
Compiled entry points require actual fresh build/main.json and dev.parameters.json.
The networking assertions extract their owning nested module; inline subnets are
read directly from properties.subnets. All compiled checks reject missing or stale
artifacts relative to Bicep sources/configuration (and the dev parameter source
for compiled parameters). Timestamps detect staleness, not provenance. Handcrafted
fixtures must never substitute for compiled output. The shared JSON reader rejects
duplicate keys and nonstandard numeric constants. Runner regressions execute the
actual Bash script with disposable stub tools, checking version rejection, stale
output removal, paths with spaces and failure propagation at every stage. See
[Test strategy](TEST_STRATEGY.md) for independent synthetic cases and expressions.

## Technical limits

Static assertions inspect declared controls and known expression shapes. They do
not evaluate ARM expressions or establish Azure acceptance, endpoint approval,
DNS resolution, effective authorization, runtime reachability or production
security. Linked/symbolic templates fail explicitly in the inspector rather than
producing an incomplete inventory. Principal IDs are deployment-time values.

The reference includes private networking but no application workload or storage
RBAC permissions. Resources incur costs if separately deployed. See
[Architecture](ARCHITECTURE.md) and [Networking](NETWORKING.md) for technical scope.
