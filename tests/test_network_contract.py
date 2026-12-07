"""Inline VNet contracts; inspect expressions without evaluating ARM or using Azure."""

from copy import deepcopy
from pathlib import Path
import re
import unittest

from arm_inspector import InspectionError
from artifacts import load_artifact, module_template


ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = {
    'name': 'string', 'location': 'string', 'tags': 'object',
    'vnetAddressPrefix': 'string', 'integrationSubnetPrefix': 'string',
    'privateEndpointSubnetPrefix': 'string',
}
OUTPUT_VALUES = {
    'vnetId': "[resourceId('Microsoft.Network/virtualNetworks', parameters('name'))]",
    'integrationSubnetId': "[resourceId('Microsoft.Network/virtualNetworks/subnets', parameters('name'), 'app-integration')]",
    'privateEndpointSubnetId': "[resourceId('Microsoft.Network/virtualNetworks/subnets', parameters('name'), 'private-endpoints')]",
}


def require(condition, message):
    if not condition:
        raise InspectionError(f'network: {message}')


def assert_network_contract(template):
    """Inspect inline subnet properties in the network module template."""
    require(template.get('parameters') == {
        name: {'type': kind} for name, kind in PARAMETERS.items()
    }, 'parameter interface')
    resources = template.get('resources', [])
    require(len(resources) == 1, 'exactly one VNet resource')
    vnet = resources[0]
    require(vnet.get('type') == 'Microsoft.Network/virtualNetworks', 'resource type')
    require(vnet.get('apiVersion') == '2024-05-01', 'API version')
    require(set(vnet) == {'type', 'apiVersion', 'name', 'location', 'tags', 'properties'}, 'resource boundary')
    for key in ('name', 'location', 'tags'):
        require(vnet.get(key) == f"[parameters('{key}')]", f'{key} reference')
    properties = vnet.get('properties', {})
    require(set(properties) == {'addressSpace', 'subnets'}, 'Azure DNS and property boundary')
    require(properties['addressSpace'] == {
        'addressPrefixes': ["[parameters('vnetAddressPrefix')]"]
    }, 'VNet prefix')
    subnets = properties['subnets']
    require(isinstance(subnets, list) and len(subnets) == 2, 'exactly two inline subnets')
    require(all(isinstance(item, dict) and set(item) == {'name', 'properties'} for item in subnets), 'subnet boundary')
    require({item['name'] for item in subnets} == {'app-integration', 'private-endpoints'}, 'distinct subnet names')
    by_name = {item['name']: item['properties'] for item in subnets}
    integration = by_name['app-integration']
    require(set(integration) == {'addressPrefix', 'delegations'}, 'integration properties')
    require(integration['addressPrefix'] == "[parameters('integrationSubnetPrefix')]", 'integration prefix')
    delegations = integration['delegations']
    require(isinstance(delegations, list) and len(delegations) == 1, 'one integration delegation')
    delegation = delegations[0]
    require(set(delegation) == {'name', 'properties'} and isinstance(delegation['name'], str) and bool(delegation['name']), 'delegation boundary')
    require(delegation['properties'] == {'serviceName': 'Microsoft.Web/serverFarms'}, 'Web delegation')
    require(by_name['private-endpoints'] == {
        'addressPrefix': "[parameters('privateEndpointSubnetPrefix')]",
        'privateEndpointNetworkPolicies': 'Disabled',
    }, 'endpoint subnet separation and policies')
    require(template.get('outputs') == {
        name: {'type': 'string', 'value': value} for name, value in OUTPUT_VALUES.items()
    }, 'resource-derived identifier outputs')


def network_fixture():
    """Independent positive input; deliberately not generated from Bicep source."""
    return {
        'parameters': {name: {'type': kind} for name, kind in PARAMETERS.items()},
        'resources': [{
            'type': 'Microsoft.Network/virtualNetworks', 'apiVersion': '2024-05-01',
            'name': "[parameters('name')]", 'location': "[parameters('location')]",
            'tags': "[parameters('tags')]",
            'properties': {
                'addressSpace': {'addressPrefixes': ["[parameters('vnetAddressPrefix')]"]},
                'subnets': [
                    {'name': 'app-integration', 'properties': {
                        'addressPrefix': "[parameters('integrationSubnetPrefix')]",
                        'delegations': [{'name': 'web', 'properties': {'serviceName': 'Microsoft.Web/serverFarms'}}],
                    }},
                    {'name': 'private-endpoints', 'properties': {
                        'addressPrefix': "[parameters('privateEndpointSubnetPrefix')]",
                        'privateEndpointNetworkPolicies': 'Disabled',
                    }},
                ],
            },
        }],
        'outputs': {name: {'type': 'string', 'value': value} for name, value in OUTPUT_VALUES.items()},
    }


class NetworkContractTests(unittest.TestCase):
    def test_fresh_compiled_network(self):
        assert_network_contract(module_template(load_artifact(), 'network'))

    def test_source_interface_and_inline_inventory(self):
        source = (ROOT / 'infra/modules/network.bicep').read_text(encoding='utf-8')
        self.assertRegex(source, r"(?m)^targetScope = 'resourceGroup'$")
        self.assertEqual(dict(re.findall(r'(?m)^param (\w+) (\w+)$', source)), PARAMETERS)
        self.assertEqual(re.findall(r"(?m)^resource \w+ '([^']+)'", source),
                         ['Microsoft.Network/virtualNetworks@2024-05-01'])
        self.assertEqual(re.findall(r"name: '(app-integration|private-endpoints)'", source),
                         ['app-integration', 'private-endpoints'])
        self.assertEqual(source.count("serviceName: 'Microsoft.Web/serverFarms'"), 1)
        self.assertIn("privateEndpointNetworkPolicies: 'Disabled'", source)
        integration_source, endpoint_source = source.split("name: 'app-integration'", 1)[1].split("name: 'private-endpoints'", 1)
        endpoint_source = endpoint_source.split('output vnetId', 1)[0]
        self.assertIn('addressPrefix: integrationSubnetPrefix', integration_source)
        self.assertIn("serviceName: 'Microsoft.Web/serverFarms'", integration_source)
        self.assertIn('addressPrefix: privateEndpointSubnetPrefix', endpoint_source)
        self.assertIn("privateEndpointNetworkPolicies: 'Disabled'", endpoint_source)
        self.assertNotIn('delegations:', endpoint_source)
        self.assertRegex(source, r'addressPrefixes:\s*\[\s*vnetAddressPrefix\s*\]')
        for expression in ('addressPrefix: integrationSubnetPrefix',
                           'addressPrefix: privateEndpointSubnetPrefix', 'vnetAddressPrefix'):
            self.assertIn(expression, source)
        self.assertEqual(re.findall(r'(?m)^output (\w+) string = (.+)$', source), [
            ('vnetId', 'vnet.id'),
            ('integrationSubnetId', "resourceId('Microsoft.Network/virtualNetworks/subnets', vnet.name, 'app-integration')"),
            ('privateEndpointSubnetId', "resourceId('Microsoft.Network/virtualNetworks/subnets', vnet.name, 'private-endpoints')"),
        ])
        for forbidden in ('dhcpOptions', 'dnsServers', 'serviceEndpoints', 'networkSecurityGroup',
                          'routeTable', 'natGateway'):
            self.assertNotIn(forbidden, source)

    def test_independent_positive_fixture(self):
        assert_network_contract(network_fixture())

    def test_contract_mutations(self):
        fixture = network_fixture()
        vnet = fixture['resources'][0]
        subnets = vnet['properties']['subnets']
        mutations = []

        def changed(label, change):
            candidate = deepcopy(fixture)
            change(candidate)
            mutations.append((label, candidate))

        changed('missing subnet', lambda t: t['resources'][0]['properties']['subnets'].pop())
        changed('duplicate subnet', lambda t: t['resources'][0]['properties']['subnets'].__setitem__(1, deepcopy(subnets[0])))
        changed('wrong delegation', lambda t: t['resources'][0]['properties']['subnets'][0]['properties']['delegations'][0]['properties'].__setitem__('serviceName', 'Microsoft.ContainerInstance/containerGroups'))
        changed('endpoint delegation', lambda t: t['resources'][0]['properties']['subnets'][1]['properties'].__setitem__('delegations', deepcopy(subnets[0]['properties']['delegations'])))
        changed('endpoint policies', lambda t: t['resources'][0]['properties']['subnets'][1]['properties'].__setitem__('privateEndpointNetworkPolicies', 'Enabled'))
        changed('custom DNS', lambda t: t['resources'][0]['properties'].__setitem__('dhcpOptions', {'dnsServers': ['10.20.0.4']}))
        changed('wrong prefix', lambda t: t['resources'][0]['properties']['subnets'][1]['properties'].__setitem__('addressPrefix', "[parameters('integrationSubnetPrefix')]"))
        changed('wrong output', lambda t: t['outputs']['integrationSubnetId'].__setitem__('value', OUTPUT_VALUES['privateEndpointSubnetId']))
        for resource_type in ('subnets', 'networkSecurityGroups', 'routeTables', 'publicIPAddresses', 'natGateways', 'virtualNetworkPeerings'):
            changed(resource_type, lambda t, kind=resource_type: t['resources'].append({'type': f'Microsoft.Network/{kind}'}))
        for label, candidate in mutations:
            with self.subTest(mutation=label), self.assertRaises(InspectionError):
                assert_network_contract(candidate)


if __name__ == '__main__':
    unittest.main()
