"""Source-only VNet module and independent CIDR/static contract checks.

Uses Bicep CLI installed by the existing offline check runner. Does not deploy.
"""

from copy import deepcopy
from ipaddress import IPv4Network, ip_network
from pathlib import Path
import json
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
NETWORK_MODULE = ROOT / "infra" / "modules" / "network.bicep"


def validate_example_cidrs(vnet, integration, private_endpoints):
    """Reject unsafe or inconsistent CIDRs independently of Bicep parameter types."""
    try:
        base, outbound, inbound = (
            ip_network(value, strict=True)
            for value in (vnet, integration, private_endpoints)
        )
    except ValueError as error:
        raise AssertionError("CIDR syntax or network alignment is invalid") from error
    rfc1918 = tuple(
        ip_network(block) for block in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    )
    if not all(
        isinstance(net, IPv4Network)
        and any(net.subnet_of(block) for block in rfc1918)
        for net in (base, outbound, inbound)
    ):
        raise AssertionError("Example networks must use RFC1918 IPv4 ranges")
    if not outbound.subnet_of(base) or not inbound.subnet_of(base):
        raise AssertionError("Both subnets must belong to the VNet")
    if outbound.overlaps(inbound):
        raise AssertionError("Integration and private endpoint subnets must not overlap")
    if outbound.prefixlen > 26:
        raise AssertionError("Integration subnet must be at least /26")
    if inbound.prefixlen > 27:
        raise AssertionError("Private endpoint subnet must be at least /27")
    return base, outbound, inbound


def assert_network_contract(resource):
    """A narrow compiled ARM contract, not proof of Azure provider acceptance."""
    if resource.get("type") != "Microsoft.Network/virtualNetworks":
        raise AssertionError("Expected one virtual network resource")
    properties = resource.get("properties")
    if not isinstance(properties, dict):
        raise AssertionError("Virtual network requires properties")
    space = properties.get("addressSpace", {}).get("addressPrefixes")
    if not isinstance(space, list) or len(space) != 1:
        raise AssertionError("Expected exactly one VNet address prefix")
    subnets = properties.get("subnets")
    if not isinstance(subnets, list) or len(subnets) != 2:
        raise AssertionError("Expected distinct integration and endpoint subnets")
    by_name = {s.get("name"): s for s in subnets}
    if set(by_name) != {"app-integration", "private-endpoints"}:
        raise AssertionError("Incorrect subnet roles or duplicate names")
    delegated = by_name["app-integration"]["properties"]
    endpoints = by_name["private-endpoints"]["properties"]
    services = [
        d.get("properties", {}).get("serviceName")
        for d in delegated.get("delegations", [])
    ]
    if services != ["Microsoft.Web/serverFarms"]:
        raise AssertionError("Integration subnet must be delegated to App Service")
    if "delegations" in endpoints:
        raise AssertionError("Private endpoint subnet must not be delegated to App Service")
    if endpoints.get("privateEndpointNetworkPolicies") != "Disabled":
        raise AssertionError("Private endpoint network-policy posture is not explicit")
    if delegated.get("addressPrefix") == endpoints.get("addressPrefix"):
        raise AssertionError("The two subnet address prefixes must differ")


class NetworkModuleTests(unittest.TestCase):
    def test_example_networks_are_distinct_and_private(self):
        validate_example_cidrs("10.42.0.0/16", "10.42.1.0/26", "10.42.2.0/27")

    def test_invalid_example_networks_fail(self):
        cases = [
            ("192.0.2.0/24", "192.0.2.0/26", "192.0.2.64/27"),
            ("10.42.0.0/16", "10.42.1.0/26", "10.42.1.0/27"),
            ("10.42.0.0/16", "10.44.1.0/26", "10.42.2.0/27"),
            ("10.42.0.1/16", "10.42.1.0/26", "10.42.2.0/27"),
            ("10.42.0.0/16", "10.42.1.0/28", "10.42.2.0/27"),
        ]
        for values in cases:
            with self.subTest(values=values), self.assertRaises(AssertionError):
                validate_example_cidrs(*values)

    def test_standalone_network_module_compiles(self):
        completed = subprocess.run(
            ["bicep", "build", str(NETWORK_MODULE), "--stdout"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        template = json.loads(completed.stdout)
        self.assertEqual(len(template["resources"]), 1)
        vnet = template["resources"][0]
        assert_network_contract(vnet)
        self.assertEqual(
            set(template["outputs"]),
            {"virtualNetworkId", "integrationSubnetId", "privateEndpointSubnetId"},
        )

    def test_negative_network_mutations(self):
        valid = {
            "type": "Microsoft.Network/virtualNetworks",
            "properties": {
                "addressSpace": {"addressPrefixes": ["10.42.0.0/16"]},
                "subnets": [
                    {
                        "name": "app-integration",
                        "properties": {
                            "addressPrefix": "10.42.1.0/26",
                            "delegations": [
                                {
                                    "properties": {
                                        "serviceName": "Microsoft.Web/serverFarms"
                                    }
                                }
                            ],
                        },
                    },
                    {
                        "name": "private-endpoints",
                        "properties": {
                            "addressPrefix": "10.42.2.0/27",
                            "privateEndpointNetworkPolicies": "Disabled",
                        },
                    },
                ],
            },
        }
        assert_network_contract(valid)
        for mutation in ("missing delegation", "same subnet", "public endpoint posture"):
            case = deepcopy(valid)
            if mutation == "missing delegation":
                case["properties"]["subnets"][0]["properties"]["delegations"] = []
            elif mutation == "same subnet":
                case["properties"]["subnets"][1]["properties"]["addressPrefix"] = "10.42.1.0/26"
            else:
                case["properties"]["subnets"][1]["properties"]["privateEndpointNetworkPolicies"] = "Enabled"
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                assert_network_contract(case)


if __name__ == "__main__":
    unittest.main()
