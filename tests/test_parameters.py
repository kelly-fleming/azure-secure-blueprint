"""Parameter source contracts and future compiled ARM checks, without Azure."""

from pathlib import Path
import re
import unittest

from artifacts import load_artifact
from address_contract import ADDRESS_PARAMETERS, assert_address_contract

ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = {
    'environment', 'location', 'projectPrefix', 'uniqueSuffix',
    'appServicePlanSku', 'tags',
    'vnetAddressPrefix', 'integrationSubnetPrefix', 'privateEndpointSubnetPrefix',
}


class ParameterSourceTests(unittest.TestCase):
    def test_documented_main_interfaces(self):
        source = (ROOT / 'docs/PARAMETERS.md').read_text(encoding='utf-8')
        parameter_rows = re.findall(r'^\| `(\w+)` \| (?:string|object),', source, re.M)
        self.assertEqual(set(parameter_rows), PARAMETERS)
        self.assertEqual(len(parameter_rows), 9)
        expected_outputs = {
            'storageName': 'storage', 'storageId': 'storage', 'planName': 'plan',
            'planId': 'plan', 'appName': 'web', 'appId': 'web', 'principalId': 'web',
            'vnetId': 'network', 'integrationSubnetId': 'network', 'privateEndpointSubnetId': 'network',
            'blobPrivateEndpointId': 'endpoints', 'webPrivateEndpointId': 'endpoints',
        }
        rows = re.findall(r'^\| `(\w+)` \| (storage|plan|web|network|endpoints) \|$', source, re.M)
        self.assertEqual(dict(rows), expected_outputs)
        self.assertEqual(len(rows), 12)
        main = (ROOT / 'infra/main.bicep').read_text(encoding='utf-8')
        self.assertEqual(dict(re.findall(r'^output (\w+) string = (\w+)\.outputs\.\w+$', main, re.M)), expected_outputs)
        text = ' '.join(source.lower().split())
        for concept in ('offline python', 'rfc1918', 'containment', 'nonoverlap', '/24 or larger',
                        'no bicep decorator enforces cidr arithmetic', 'normalize to the same name',
                        'global uniqueness', 'internal dns module outputs', 'nonsecret'):
            self.assertIn(concept, text)

    def test_documented_module_interfaces_match_source(self):
        guide = (ROOT / 'infra/modules/README.md').read_text(encoding='utf-8')
        expected = {
            'storage.bicep': ({'name', 'location', 'tags'}, {'storageId', 'storageName'}),
            'app-plan.bicep': ({'name', 'location', 'tags', 'sku'}, {'planId', 'planName'}),
            'network.bicep': ({'name', 'location', 'tags', 'vnetAddressPrefix', 'integrationSubnetPrefix', 'privateEndpointSubnetPrefix'}, {'vnetId', 'integrationSubnetId', 'privateEndpointSubnetId'}),
            'private-dns.bicep': ({'vnetId', 'tags'}, {'blobPrivateDnsZoneId', 'webPrivateDnsZoneId'}),
            'web-app.bicep': ({'name', 'location', 'tags', 'planId', 'integrationSubnetId'}, {'appId', 'appName', 'principalId'}),
            'private-endpoints.bicep': ({'location', 'tags', 'blobEndpointName', 'webEndpointName', 'privateEndpointSubnetId', 'storageId', 'appId', 'blobPrivateDnsZoneId', 'webPrivateDnsZoneId'}, {'blobPrivateEndpointId', 'webPrivateEndpointId'}),
            'key-vault.bicep': ({'name', 'location', 'tags', 'vnetId', 'privateEndpointSubnetId'}, {'vaultName'}),
            'blob-container.bicep': ({'storageName'}, {'containerName'}),
            'identity-access.bicep': ({'principalId', 'vaultName', 'storageName', 'containerName'}, set()),
        }
        interface_section = guide.split('## Resource inventories', 1)[0]
        rows = re.findall(r'^\| ([\w-]+\.bicep) \| ([^|]+) \| ([^|]+) \|$', interface_section, re.M)
        self.assertEqual({row[0] for row in rows}, set(expected))
        self.assertEqual(len(rows), len(expected))
        for filename, parameters, outputs in rows:
            with self.subTest(module=filename):
                documented = ({value.strip() for value in parameters.split(',')},
                              set() if outputs.strip() == 'None' else
                              {value.strip() for value in outputs.split(',')})
                self.assertEqual(documented, expected[filename])
                module = (ROOT / 'infra/modules' / filename).read_text(encoding='utf-8')
                self.assertEqual(set(re.findall(r'^param (\w+) ', module, re.M)), documented[0])
                self.assertEqual(set(re.findall(r'^output (\w+) string =', module, re.M)), documented[1])
                for resource_type in re.findall(r"^resource \w+ '([^']+)'", module, re.M):
                    self.assertIn(resource_type, guide)

    def test_documented_zone_group_location_and_tags_boundary(self):
        guide = ' '.join((ROOT / 'infra/modules/README.md').read_text(encoding='utf-8').lower().split())
        self.assertRegex(guide, r'child dns zone groups declare neither location nor tags')
        for filename, count in (('private-endpoints.bicep', 2), ('key-vault.bicep', 1)):
            source = (ROOT / 'infra/modules' / filename).read_text(encoding='utf-8')
            groups = re.findall(r"(?ms)^resource \w+ 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@[^']+' = \{(.*?)^\}", source)
            self.assertEqual(len(groups), count)
            for group in groups:
                self.assertNotRegex(group, r'(?m)^\s*(?:location|tags):')

    def test_interface_guide_local_links(self):
        for relative in ('docs/PARAMETERS.md', 'infra/modules/README.md'):
            path = ROOT / relative
            source = path.read_text(encoding='utf-8')
            targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', source)
            self.assertTrue(any(target.endswith('NETWORKING.md') for target in targets))
            for target in targets:
                if not target.startswith(('https://', 'http://', '#')):
                    with self.subTest(guide=relative, target=target):
                        self.assertTrue((path.parent / target.split('#', 1)[0]).is_file())

    def test_interface_and_defaults(self):
        source = (ROOT / 'infra/main.bicep').read_text(encoding='utf-8')
        self.assertEqual(set(re.findall(r'^param (\w+) ', source, re.M)), PARAMETERS)
        for declaration in (
            "param environment string = 'dev'",
            'param location string = resourceGroup().location',
            "param projectPrefix string = 'demo'",
            "param uniqueSuffix string = 'sample01'",
            "param appServicePlanSku string = 'B1'",
            'param tags object = {',
            "param vnetAddressPrefix string = '10.20.0.0/16'",
            "param integrationSubnetPrefix string = '10.20.1.0/24'",
            "param privateEndpointSubnetPrefix string = '10.20.2.0/24'",
        ):
            with self.subTest(declaration=declaration):
                self.assertIn(declaration, source)
        self.assertNotIn('@secure()', source)

    def test_main_default_address_policy(self):
        source = (ROOT / 'infra/main.bicep').read_text(encoding='utf-8')
        defaults = dict(re.findall(r"(?m)^param (\w+) string = '([^']+)'$", source))
        assert_address_contract(defaults)

    def test_name_wiring_and_normalization(self):
        source = (ROOT / 'infra/main.bicep').read_text(encoding='utf-8')
        for parameter, variable in (
            ('projectPrefix', 'normalizedPrefix'), ('uniqueSuffix', 'normalizedSuffix'),
        ):
            line = next(line for line in source.splitlines() if line.startswith(f'var {variable} ='))
            self.assertIn(f'length({parameter})', line)
            self.assertIn(f'toLower(substring({parameter}, i, 1))', line)
            self.assertIn(" : '0'", line)
        self.assertIn("var storageAccountName = '${normalizedPrefix}${environment}${normalizedSuffix}'", source)
        self.assertIn("var appServicePlanName = '${normalizedPrefix}-${environment}-plan-${normalizedSuffix}'", source)
        self.assertIn("var webAppName = '${normalizedPrefix}-${environment}-web-${normalizedSuffix}'", source)
        self.assertIn("var keyVaultName = 'kv${normalizedPrefix}${environment}${normalizedSuffix}'", source)
        for variable, role in (('vnetName', 'vnet'), ('blobEndpointName', 'blob-pe'), ('webEndpointName', 'web-pe')):
            self.assertIn("var " + variable + " = '${normalizedPrefix}-${environment}-" + role + "-${normalizedSuffix}'", source)

    def test_independent_name_bound_fixtures(self):
        for prefix, suffix in (('ab', '123456'), ('abcdef', '123456789012'), ('123456', '123456789012'),
                               ('demo', 'sample01')):
            with self.subTest(prefix=prefix, suffix=suffix):
                storage = f'{prefix}dev{suffix}'
                self.assertRegex(storage, r'^[a-z0-9]{3,24}$')
                self.assertRegex(f'kv{storage}', r'^[a-z][a-z0-9]{2,23}$')
                for name in (f'{prefix}-dev-plan-{suffix}', f'{prefix}-dev-web-{suffix}'):
                    self.assertLessEqual(len(name), 60)
                    self.assertRegex(name, r'^[a-z0-9][a-z0-9-]*[a-z0-9]$')
        self.assertEqual('demo' + 'dev' + 'sample01', 'demodevsample01')


class CompiledParameterTests(unittest.TestCase):
    def test_compiled_interface(self):
        template = load_artifact()
        parameters = template['parameters']
        self.assertEqual(set(parameters), PARAMETERS)
        self.assertEqual(parameters['environment']['allowedValues'], ['dev'])
        self.assertEqual(parameters['environment']['defaultValue'], 'dev')
        self.assertEqual(parameters['appServicePlanSku']['defaultValue'], 'B1')
        assert_address_contract({name: parameters[name]['defaultValue'] for name in ADDRESS_PARAMETERS})
        for name, prefix in (('vnetAddressPrefix', '10.20.0.0/16'),
                             ('integrationSubnetPrefix', '10.20.1.0/24'),
                             ('privateEndpointSubnetPrefix', '10.20.2.0/24')):
            self.assertEqual(parameters[name]['type'], 'string')
            self.assertEqual(parameters[name]['defaultValue'], prefix)
            self.assertTrue(parameters[name]['metadata']['description'])
        for name, minimum, maximum in (('projectPrefix', 2, 6), ('uniqueSuffix', 6, 12)):
            with self.subTest(name=name):
                self.assertEqual(parameters[name]['minLength'], minimum)
                self.assertEqual(parameters[name]['maxLength'], maximum)
        for name, parameter in parameters.items():
            with self.subTest(name=name):
                self.assertIn(parameter['type'], ('string', 'object'))
        for name in ('storageName', 'planName', 'appName'):
            self.assertEqual(template['outputs'][name]['type'], 'string')
        # ARM expressions are intentionally not evaluated by this source suite.


if __name__ == '__main__':
    unittest.main()
