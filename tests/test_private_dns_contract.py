"""Private DNS association contracts without ARM evaluation or cloud calls."""

from copy import deepcopy
from pathlib import Path
import re
import unittest

from arm_inspector import InspectionError
from artifacts import load_artifact, module_template


ROOT = Path(__file__).resolve().parents[1]
ZONE_TYPE = 'Microsoft.Network/privateDnsZones'
LINK_TYPE = f'{ZONE_TYPE}/virtualNetworkLinks'
API = '2020-06-01'
ZONES = {
    'privatelink.blob.core.windows.net': ('blob-vnet-link', 'blobPrivateDnsZoneId'),
    'privatelink.azurewebsites.net': ('web-vnet-link', 'webPrivateDnsZoneId'),
}


def require(condition, message):
    if not condition:
        raise InspectionError(f'private DNS: {message}')


def zone_id(zone):
    return f"[resourceId('{ZONE_TYPE}', '{zone}')]"


def link_names(zone, link):
    # Bicep child declarations flatten to a fully qualified ARM type and name.
    # Accept only these two equivalent literal forms, never arbitrary children.
    return {f'{zone}/{link}', f"[format('{{0}}/{{1}}', '{zone}', '{link}')]"}


def assert_private_dns_contract(template):
    """Inspect the DNS module template and exact flattened child resources."""
    parameters = template.get('parameters', {})
    require(set(parameters) == {'vnetId', 'tags'}, 'parameter inventory')
    require(parameters['vnetId'].get('type') == 'string' and
            'defaultValue' not in parameters['vnetId'], 'required VNet identifier')
    require(parameters['tags'] == {'type': 'object'}, 'tags parameter')
    resources = template.get('resources', [])
    require(isinstance(resources, list) and len(resources) == 4, 'two zones and two links')
    zones = [r for r in resources if r.get('type') == ZONE_TYPE]
    links = [r for r in resources if r.get('type') == LINK_TYPE]
    require(len(zones) == len(links) == 2, 'exact zone/link types; no manual records')
    require({r.get('name') for r in zones} == set(ZONES), 'exact distinct service zones')
    for resource in resources:
        require(resource.get('apiVersion') == API, 'API version')
        require(resource.get('location') == 'global', 'global location')
        require(resource.get('tags') == "[parameters('tags')]", 'tags reference')
    for zone in zones:
        require(set(zone) == {'type', 'apiVersion', 'name', 'location', 'tags'}, 'zone resource boundary')
    for zone, (link, _) in ZONES.items():
        matches = [r for r in links if r.get('name') in link_names(zone, link)]
        require(len(matches) == 1, f'one intended child link for {zone}')
        child = matches[0]
        require(set(child) == {'type', 'apiVersion', 'name', 'location', 'tags', 'properties', 'dependsOn'}, 'link resource boundary')
        require(child['dependsOn'] == [zone_id(zone)], 'resource-derived parent dependency')
        require(child['properties'] == {
            'virtualNetwork': {'id': "[parameters('vnetId')]"},
            'registrationEnabled': False,
        } and child['properties']['registrationEnabled'] is False,
                'intended VNet and disabled registration')
    require(template.get('outputs') == {
        output: {'type': 'string', 'value': zone_id(zone)}
        for zone, (_, output) in ZONES.items()
    }, 'exact resource-derived zone outputs')


def private_dns_fixture():
    """Independent literal ARM example, not a compiled Bicep snapshot."""
    return {
        'parameters': {'vnetId': {'type': 'string'}, 'tags': {'type': 'object'}},
        'resources': [
            {'type': 'Microsoft.Network/privateDnsZones', 'apiVersion': '2020-06-01',
             'name': 'privatelink.blob.core.windows.net', 'location': 'global',
             'tags': "[parameters('tags')]"},
            {'type': 'Microsoft.Network/privateDnsZones', 'apiVersion': '2020-06-01',
             'name': 'privatelink.azurewebsites.net', 'location': 'global',
             'tags': "[parameters('tags')]"},
            {'type': 'Microsoft.Network/privateDnsZones/virtualNetworkLinks',
             'apiVersion': '2020-06-01',
             'name': "[format('{0}/{1}', 'privatelink.blob.core.windows.net', 'blob-vnet-link')]",
             'location': 'global', 'tags': "[parameters('tags')]",
             'properties': {'virtualNetwork': {'id': "[parameters('vnetId')]"}, 'registrationEnabled': False},
             'dependsOn': ["[resourceId('Microsoft.Network/privateDnsZones', 'privatelink.blob.core.windows.net')]"]},
            {'type': 'Microsoft.Network/privateDnsZones/virtualNetworkLinks',
             'apiVersion': '2020-06-01',
             'name': "[format('{0}/{1}', 'privatelink.azurewebsites.net', 'web-vnet-link')]",
             'location': 'global', 'tags': "[parameters('tags')]",
             'properties': {'virtualNetwork': {'id': "[parameters('vnetId')]"}, 'registrationEnabled': False},
             'dependsOn': ["[resourceId('Microsoft.Network/privateDnsZones', 'privatelink.azurewebsites.net')]"]},
        ],
        'outputs': {
            'blobPrivateDnsZoneId': {'type': 'string', 'value': "[resourceId('Microsoft.Network/privateDnsZones', 'privatelink.blob.core.windows.net')]"},
            'webPrivateDnsZoneId': {'type': 'string', 'value': "[resourceId('Microsoft.Network/privateDnsZones', 'privatelink.azurewebsites.net')]"},
        },
    }


class PrivateDnsContractTests(unittest.TestCase):
    def test_fresh_compiled_private_dns(self):
        assert_private_dns_contract(module_template(load_artifact(), 'dns'))

    def test_source_contract(self):
        source = (ROOT / 'infra/modules/private-dns.bicep').read_text(encoding='utf-8')
        self.assertRegex(source, r"(?m)^targetScope = 'resourceGroup'$")
        self.assertEqual(dict(re.findall(r'(?m)^param (\w+) (\w+)$', source)),
                         {'vnetId': 'string', 'tags': 'object'})
        declarations = re.findall(r"(?ms)^resource (\w+) '([^']+)' = \{(.*?)^\}", source)
        self.assertEqual(len(declarations), 4)
        for symbol, resource_type, body in declarations:
            self.assertIn("location: 'global'", body)
            self.assertIn('tags: tags', body)
            if symbol in ('blobZone', 'webZone'):
                self.assertEqual(resource_type, f'{ZONE_TYPE}@{API}')
                zone = 'privatelink.blob.core.windows.net' if symbol == 'blobZone' else 'privatelink.azurewebsites.net'
                self.assertIn(f"name: '{zone}'", body)
            else:
                self.assertIn(symbol, ('blobLink', 'webLink'))
                self.assertEqual(resource_type, f'{LINK_TYPE}@{API}')
                role = 'blob' if symbol == 'blobLink' else 'web'
                self.assertIn(f'parent: {role}Zone', body)
                self.assertIn(f"name: '{role}-vnet-link'", body)
                self.assertRegex(body, r'virtualNetwork:\s*\{\s*id: vnetId\s*\}')
                self.assertIn('registrationEnabled: false', body)
        self.assertEqual(re.findall(r'(?m)^output (\w+) string = (.+)$', source), [
            ('blobPrivateDnsZoneId', 'blobZone.id'), ('webPrivateDnsZoneId', 'webZone.id'),
        ])

    def test_independent_positive_fixtures(self):
        template = private_dns_fixture()
        assert_private_dns_contract(template)
        template['resources'][2]['name'] = 'privatelink.blob.core.windows.net/blob-vnet-link'
        template['resources'][3]['name'] = 'privatelink.azurewebsites.net/web-vnet-link'
        assert_private_dns_contract(template)

    def test_mutations(self):
        def reject(label, change):
            template = deepcopy(private_dns_fixture())
            change(template)
            with self.subTest(mutation=label), self.assertRaises(InspectionError):
                assert_private_dns_contract(template)

        reject('missing link', lambda t: t['resources'].pop())
        reject('duplicate zone', lambda t: t['resources'].__setitem__(1, deepcopy(t['resources'][0])))
        reject('wrong zone', lambda t: t['resources'][0].__setitem__('name', 'privatelink.file.core.windows.net'))
        reject('wrong parent name', lambda t: t['resources'][2].__setitem__('name', 'privatelink.azurewebsites.net/blob-vnet-link'))
        reject('wrong parent dependency', lambda t: t['resources'][2].__setitem__('dependsOn', t['resources'][3]['dependsOn']))
        reject('duplicate link', lambda t: t['resources'].__setitem__(3, deepcopy(t['resources'][2])))
        for index in range(4):
            reject(f'non-global {index}', lambda t, i=index: t['resources'][i].__setitem__('location', 'eastus'))
            reject(f'wrong API {index}', lambda t, i=index: t['resources'][i].__setitem__('apiVersion', '2024-05-01'))
        for index in (2, 3):
            reject(f'wrong VNet {index}', lambda t, i=index: t['resources'][i]['properties']['virtualNetwork'].__setitem__('id', "[parameters('otherVnetId')]"))
            reject(f'registration {index}', lambda t, i=index: t['resources'][i]['properties'].__setitem__('registrationEnabled', True))
            reject(f'missing registration {index}', lambda t, i=index: t['resources'][i]['properties'].pop('registrationEnabled'))
        for kind in ('Microsoft.Network/privateDnsZones/A', 'Microsoft.Network/dnsZones', 'Microsoft.Network/dnsResolvers'):
            reject(kind, lambda t, resource_type=kind: t['resources'].append({'type': resource_type}))
        reject('manual nested record', lambda t: t['resources'][0].__setitem__('resources', [{'type': 'A', 'name': 'manual'}]))
        reject('record replaces link', lambda t: t['resources'][2].__setitem__('type', 'Microsoft.Network/privateDnsZones/A'))
        reject('crossed output', lambda t: t['outputs']['blobPrivateDnsZoneId'].__setitem__('value', t['outputs']['webPrivateDnsZoneId']['value']))
        reject('extra output', lambda t: t['outputs'].__setitem__('extra', {'type': 'string', 'value': 'extra'}))


if __name__ == '__main__':
    unittest.main()
