"""Private endpoint associations inspected structurally without ARM evaluation."""

from copy import deepcopy
from pathlib import Path
import re
import unittest

from arm_inspector import InspectionError
from artifacts import load_artifact, module_template


ROOT = Path(__file__).resolve().parents[1]
ENDPOINT_TYPE = 'Microsoft.Network/privateEndpoints'
ZONE_GROUP_TYPE = f'{ENDPOINT_TYPE}/privateDnsZoneGroups'
PARAMETERS = {
    'location': 'string', 'tags': 'object', 'blobEndpointName': 'string',
    'webEndpointName': 'string', 'privateEndpointSubnetId': 'string',
    'storageId': 'string', 'appId': 'string', 'blobPrivateDnsZoneId': 'string',
    'webPrivateDnsZoneId': 'string',
}


def require(condition, message):
    if not condition:
        raise InspectionError(f'private endpoints: {message}')


def assert_private_endpoint_contract(template):
    """Inspect the endpoint module template and exact service/DNS associations."""
    require(template.get('parameters') == {
        name: {'type': kind} for name, kind in PARAMETERS.items()
    }, 'parameter interface')
    resources = template.get('resources', [])
    require(isinstance(resources, list) and len(resources) == 4, 'two endpoints and two zone groups')
    endpoints = [r for r in resources if r.get('type') == ENDPOINT_TYPE]
    groups = [r for r in resources if r.get('type') == ZONE_GROUP_TYPE]
    require(len(endpoints) == len(groups) == 2, 'exact endpoint and zone-group resource types')
    outputs = {}
    for role, service, group_id in (('blob', 'storageId', 'blob'), ('web', 'appId', 'sites')):
        name_parameter = f'{role}EndpointName'
        endpoint_id = f"[resourceId('{ENDPOINT_TYPE}', parameters('{name_parameter}'))]"
        matches = [r for r in endpoints if r.get('name') == f"[parameters('{name_parameter}')]"]
        require(len(matches) == 1, f'exactly one {role} endpoint')
        endpoint = matches[0]
        require(set(endpoint) == {'type', 'apiVersion', 'name', 'location', 'tags', 'properties'}, 'endpoint boundary')
        require(endpoint['apiVersion'] == '2024-05-01', 'endpoint API')
        require(endpoint['location'] == "[parameters('location')]" and endpoint['tags'] == "[parameters('tags')]", 'location/tags references')
        require(endpoint['properties'] == {
            'subnet': {'id': "[parameters('privateEndpointSubnetId')]"},
            'privateLinkServiceConnections': [{
                'name': f'{group_id}-connection',
                'properties': {'privateLinkServiceId': f"[parameters('{service}')]", 'groupIds': [group_id]},
            }],
        }, f'{role} automatic service connection and endpoint subnet')
        group_name = f"[format('{{0}}/{{1}}', parameters('{name_parameter}'), 'default')]"
        matches = [r for r in groups if r.get('name') == group_name]
        require(len(matches) == 1, f'one DNS zone group parented to {role}')
        group = matches[0]
        require(set(group) == {'type', 'apiVersion', 'name', 'properties', 'dependsOn'}, 'zone-group boundary')
        require(group['apiVersion'] == '2024-05-01', 'zone-group API')
        require(group['dependsOn'] == [endpoint_id], f'{role} endpoint parent dependency')
        require(group['properties'] == {'privateDnsZoneConfigs': [{
            'name': group_id,
            'properties': {'privateDnsZoneId': f"[parameters('{role}PrivateDnsZoneId')]"},
        }]}, f'{role} matching DNS zone')
        outputs[f'{role}PrivateEndpointId'] = {'type': 'string', 'value': endpoint_id}
    require(template.get('outputs') == outputs, 'exact resource-derived endpoint outputs')


def private_endpoint_fixture():
    """Independent synthetic ARM inputs, not sourced from the Bicep module."""
    resources = []
    # Explicit rows keep expected service, subresource, and DNS bindings independent.
    for name, service, subresource, zone in (
        ('blobEndpointName', 'storageId', 'blob', 'blobPrivateDnsZoneId'),
        ('webEndpointName', 'appId', 'sites', 'webPrivateDnsZoneId'),
    ):
        resources.extend([
            {'type': 'Microsoft.Network/privateEndpoints', 'apiVersion': '2024-05-01',
             'name': f"[parameters('{name}')]", 'location': "[parameters('location')]",
             'tags': "[parameters('tags')]", 'properties': {
                 'subnet': {'id': "[parameters('privateEndpointSubnetId')]"},
                 'privateLinkServiceConnections': [{
                     'name': f'{subresource}-connection',
                     'properties': {'privateLinkServiceId': f"[parameters('{service}')]", 'groupIds': [subresource]},
                 }],
             }},
            {'type': 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups', 'apiVersion': '2024-05-01',
             'name': f"[format('{{0}}/{{1}}', parameters('{name}'), 'default')]",
             'properties': {'privateDnsZoneConfigs': [{
                 'name': subresource, 'properties': {'privateDnsZoneId': f"[parameters('{zone}')]"},
             }]},
             'dependsOn': [f"[resourceId('Microsoft.Network/privateEndpoints', parameters('{name}'))]"]},
        ])
    return {
        'parameters': {name: {'type': 'object' if name == 'tags' else 'string'} for name in (
            'location', 'tags', 'blobEndpointName', 'webEndpointName', 'privateEndpointSubnetId',
            'storageId', 'appId', 'blobPrivateDnsZoneId', 'webPrivateDnsZoneId',
        )},
        'resources': resources,
        'outputs': {
            'blobPrivateEndpointId': {'type': 'string', 'value': "[resourceId('Microsoft.Network/privateEndpoints', parameters('blobEndpointName'))]"},
            'webPrivateEndpointId': {'type': 'string', 'value': "[resourceId('Microsoft.Network/privateEndpoints', parameters('webEndpointName'))]"},
        },
    }


class PrivateEndpointContractTests(unittest.TestCase):
    def test_fresh_compiled_private_endpoints(self):
        assert_private_endpoint_contract(module_template(load_artifact(), 'endpoints'))

    def test_source_contract(self):
        source = (ROOT / 'infra/modules/private-endpoints.bicep').read_text(encoding='utf-8')
        self.assertRegex(source, r"(?m)^targetScope = 'resourceGroup'$")
        self.assertEqual(dict(re.findall(r'(?m)^param (\w+) (\w+)$', source)), PARAMETERS)
        declarations = re.findall(r"(?ms)^resource (\w+) '([^']+)' = \{(.*?)^\}", source)
        self.assertEqual({symbol for symbol, _, _ in declarations},
                         {'blobEndpoint', 'webEndpoint', 'blobZoneGroup', 'webZoneGroup'})
        self.assertEqual(len(declarations), 4)
        for symbol, resource_type, body in declarations:
            role = 'blob' if symbol.startswith('blob') else 'web'
            subresource = 'blob' if role == 'blob' else 'sites'
            if symbol.endswith('Endpoint'):
                self.assertEqual(resource_type, f'{ENDPOINT_TYPE}@2024-05-01')
                self.assertIn(f'name: {role}EndpointName', body)
                self.assertIn('location: location', body)
                self.assertIn('tags: tags', body)
                self.assertRegex(body, r'subnet:\s*\{\s*id: privateEndpointSubnetId\s*\}')
                self.assertIn('privateLinkServiceConnections:', body)
                self.assertIn(f"name: '{subresource}-connection'", body)
                self.assertIn('privateLinkServiceId: ' + ('storageId' if role == 'blob' else 'appId'), body)
                self.assertRegex(body, rf"groupIds:\s*\[\s*'{subresource}'\s*\]")
            else:
                self.assertEqual(resource_type, f'{ZONE_GROUP_TYPE}@2024-05-01')
                self.assertIn(f'parent: {role}Endpoint', body)
                self.assertIn("name: 'default'", body)
                self.assertIn('privateDnsZoneConfigs:', body)
                self.assertIn(f'privateDnsZoneId: {role}PrivateDnsZoneId', body)
        self.assertEqual(re.findall(r'(?m)^output (\w+) string = (.+)$', source), [
            ('blobPrivateEndpointId', 'blobEndpoint.id'), ('webPrivateEndpointId', 'webEndpoint.id'),
        ])
        for forbidden in ('manualPrivateLinkServiceConnections', 'privateIPAddress', 'customNetworkInterfaceName', 'ipConfigurations'):
            self.assertNotIn(forbidden, source)

    def test_independent_positive_fixture(self):
        assert_private_endpoint_contract(private_endpoint_fixture())

    def test_association_mutations(self):
        def reject(label, change):
            template = deepcopy(private_endpoint_fixture())
            change(template)
            with self.subTest(mutation=label), self.assertRaises(InspectionError):
                assert_private_endpoint_contract(template)

        for index, wrong_service, wrong_group, wrong_zone in (
            (0, 'appId', 'sites', 'webPrivateDnsZoneId'),
            (2, 'storageId', 'blob', 'blobPrivateDnsZoneId'),
        ):
            reject(f'wrong service {index}', lambda t, i=index, p=wrong_service: t['resources'][i]['properties']['privateLinkServiceConnections'][0]['properties'].__setitem__('privateLinkServiceId', f"[parameters('{p}')]"))
            reject(f'wrong subresource {index}', lambda t, i=index, g=wrong_group: t['resources'][i]['properties']['privateLinkServiceConnections'][0]['properties'].__setitem__('groupIds', [g]))
            reject(f'integration subnet {index}', lambda t, i=index: t['resources'][i]['properties']['subnet'].__setitem__('id', "[parameters('integrationSubnetId')]"))
            reject(f'wrong zone {index}', lambda t, i=index+1, p=wrong_zone: t['resources'][i]['properties']['privateDnsZoneConfigs'][0]['properties'].__setitem__('privateDnsZoneId', f"[parameters('{p}')]"))
            reject(f'manual connection {index}', lambda t, i=index: t['resources'][i]['properties'].__setitem__('manualPrivateLinkServiceConnections', t['resources'][i]['properties'].pop('privateLinkServiceConnections')))
            reject(f'duplicate zone config {index}', lambda t, i=index+1: t['resources'][i]['properties']['privateDnsZoneConfigs'].append(deepcopy(t['resources'][i]['properties']['privateDnsZoneConfigs'][0])))
        reject('missing zone group', lambda t: t['resources'].pop())
        reject('duplicate zone group', lambda t: t['resources'].__setitem__(3, deepcopy(t['resources'][1])))
        reject('wrong endpoint parent name', lambda t: t['resources'][1].__setitem__('name', t['resources'][3]['name']))
        reject('wrong endpoint dependency', lambda t: t['resources'][1].__setitem__('dependsOn', t['resources'][3]['dependsOn']))
        reject('extra endpoint', lambda t: t['resources'].append(deepcopy(t['resources'][0])))
        reject('wrong endpoint output', lambda t: t['outputs']['blobPrivateEndpointId'].__setitem__('value', t['outputs']['webPrivateEndpointId']['value']))
        reject('manual IP', lambda t: t['resources'][0]['properties'].__setitem__('ipConfigurations', [{'privateIPAddress': '10.20.2.5'}]))
        reject('manual NIC', lambda t: t['resources'].append({'type': 'Microsoft.Network/networkInterfaces'}))
        reject('manual record', lambda t: t['resources'][1].__setitem__('resources', [{'type': 'Microsoft.Network/privateDnsZones/A'}]))


if __name__ == '__main__':
    unittest.main()
