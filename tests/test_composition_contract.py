"""Exact ARM module graph, identifier and association contracts."""

from copy import deepcopy
from pathlib import Path
import re
import unittest

from arm_inspector import InspectionError, walk_resources
from artifacts import load_artifact, module_template
from identifier_contract import MAIN_OUTPUTS, OUTPUT_OWNERS, MODULE_OUTPUT_PATTERNS, reference_pattern
from test_identity_contract import (
    ASSIGNMENT, CONTAINER, VAULT,
    assert_blob_container_contract, assert_identity_access_contract, assert_key_vault_contract,
    blob_container_fixture, identity_access_fixture, key_vault_fixture,
)
from test_network_contract import assert_network_contract, network_fixture
from test_private_dns_contract import assert_private_dns_contract, private_dns_fixture
from test_private_endpoint_contract import assert_private_endpoint_contract, private_endpoint_fixture

ROOT = Path(__file__).resolve().parents[1]
SINGLE_TYPES = {
    'storage': 'Microsoft.Storage/storageAccounts',
    'plan': 'Microsoft.Web/serverfarms', 'web': 'Microsoft.Web/sites',
}
DEPENDENCIES = {
    'storage': set(), 'plan': set(), 'network': set(), 'dns': {'network'},
    'web': {'plan', 'network'}, 'endpoints': {'network', 'storage', 'web', 'dns'},
    'keyVault': {'network'}, 'blobContainer': {'storage'},
    'identityAccess': {'web', 'keyVault', 'storage', 'blobContainer'},
}
# Expressions supplied directly from the entry-point interface or normalized names.
DIRECT_INPUTS = {
    'storage': {'name': "[variables('storageAccountName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]"},
    'plan': {'name': "[variables('appServicePlanName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]", 'sku': "[parameters('appServicePlanSku')]"},
    'network': {'name': "[variables('vnetName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]", 'vnetAddressPrefix': "[parameters('vnetAddressPrefix')]", 'integrationSubnetPrefix': "[parameters('integrationSubnetPrefix')]", 'privateEndpointSubnetPrefix': "[parameters('privateEndpointSubnetPrefix')]"},
    'dns': {'tags': "[parameters('tags')]"},
    'web': {'name': "[variables('webAppName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]"},
    'endpoints': {'location': "[parameters('location')]", 'tags': "[parameters('tags')]", 'blobEndpointName': "[variables('blobEndpointName')]", 'webEndpointName': "[variables('webEndpointName')]"},
    'keyVault': {'name': "[variables('keyVaultName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]"},
    'blobContainer': {}, 'identityAccess': {},
}
REFERENCE_INPUTS = {
    'storage': {}, 'plan': {}, 'network': {},
    'dns': {'vnetId': ('network', 'vnetId')},
    'web': {'planId': ('plan', 'planId'), 'integrationSubnetId': ('network', 'integrationSubnetId')},
    'endpoints': {
        'privateEndpointSubnetId': ('network', 'privateEndpointSubnetId'),
        'storageId': ('storage', 'storageId'), 'appId': ('web', 'appId'),
        'blobPrivateDnsZoneId': ('dns', 'blobPrivateDnsZoneId'),
        'webPrivateDnsZoneId': ('dns', 'webPrivateDnsZoneId'),
    },
    'keyVault': {'vnetId': ('network', 'vnetId'),
                 'privateEndpointSubnetId': ('network', 'privateEndpointSubnetId')},
    'blobContainer': {'storageName': ('storage', 'storageName')},
    'identityAccess': {
        'principalId': ('web', 'principalId'), 'vaultName': ('keyVault', 'vaultName'),
        'storageName': ('storage', 'storageName'), 'containerName': ('blobContainer', 'containerName'),
    },
}


def require(condition, message):
    if not condition:
        raise InspectionError(message)


def assert_outputs(owner, expected, main=False):
    outputs = owner.get('outputs', {})
    require(isinstance(outputs, dict) and set(outputs) == set(expected),
            'outputs: unexpected/missing identifier output; secret-looking outputs are forbidden')
    for name, module in expected.items():
        output = outputs[name]
        pattern = reference_pattern(module, name) if main else MODULE_OUTPUT_PATTERNS[name]
        require(isinstance(output, dict) and set(output) == {'type', 'value'} and
                output.get('type') == 'string' and isinstance(output.get('value'), str) and
                re.fullmatch(pattern, output['value']),
                f'outputs.{name}: unexpected identifier expression or secret value')


def assert_composition_contract(template):
    schema = template.get('$schema', '')
    require(isinstance(schema, str) and schema.endswith('/deploymentTemplate.json#'),
            '$schema: expected resource-group deployment template')
    # Preserve explicit diagnostics for unexpected types before checking ownership.
    allowed = set(SINGLE_TYPES.values()) | {
        'Microsoft.Resources/deployments', 'Microsoft.Network/virtualNetworks',
        'Microsoft.Network/privateDnsZones', 'Microsoft.Network/privateDnsZones/virtualNetworkLinks',
        'Microsoft.Network/privateEndpoints', 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups',
        VAULT, CONTAINER, ASSIGNMENT,
    }
    for resource in walk_resources(template):
        require(resource['type'] in allowed, f"Unexpected resource type {resource['type']}")
        require('resources' not in resource, 'Unexpected child resources outside exact module contracts')
    top = template['resources']
    require(len(top) == len(DEPENDENCIES) and all(r['type'] == 'Microsoft.Resources/deployments' for r in top),
            'Expected exactly nine module deployments')
    modules = {r.get('name'): r for r in top}
    require(set(modules) == set(DEPENDENCIES), 'Unexpected or missing module deployment')
    require(template.get('variables', {}).get('keyVaultName') ==
            "[format('kv{0}{1}{2}', variables('normalizedPrefix'), parameters('environment'), variables('normalizedSuffix'))]",
            'keyVaultName: fixed alphabetic prefix and normalized resource-name components')
    for name, deployment in modules.items():
        require('scope' not in deployment and 'subscriptionId' not in deployment and
                'resourceGroup' not in deployment and 'condition' not in deployment and
                'copy' not in deployment, f'{name}: mandatory existing resource-group deployment')
        properties = deployment['properties']
        require(properties.get('mode') == 'Incremental' and 'templateLink' not in properties,
                f'{name}: expected incremental inline template')
        nested = properties['template']
        parameters = properties.get('parameters', {})
        require(set(parameters) == set(DIRECT_INPUTS[name]) | set(REFERENCE_INPUTS[name]),
                f'{name}: unexpected module parameter contract')
        for parameter, value in DIRECT_INPUTS[name].items():
            require(parameters[parameter] == {'value': value}, f'{name}.{parameter}: direct input expression')
        for parameter, (source, output) in REFERENCE_INPUTS[name].items():
            value = parameters[parameter]
            require(set(value) == {'value'} and isinstance(value['value'], str) and
                    re.fullmatch(reference_pattern(source, output), value['value']),
                    f'{name}.{parameter}: wrong module output reference')
        expected_dependencies = {
            f"[resourceId('Microsoft.Resources/deployments', '{source}')]"
            for source in DEPENDENCIES[name]
        }
        dependencies = deployment.get('dependsOn', [])
        require(len(dependencies) == len(expected_dependencies) and set(dependencies) == expected_dependencies,
                f'{name}: exact acyclic module dependencies')
        if name in SINGLE_TYPES:
            resources = nested['resources']
            require(len(resources) == 1 and resources[0]['type'] == SINGLE_TYPES[name],
                    f'{name}: exact single-resource inventory')
            require(resources[0].get('name') == "[parameters('name')]", f'{name}: resource name reference')
            expected_parameters = set(DIRECT_INPUTS[name]) | set(REFERENCE_INPUTS[name])
            nested_parameters = nested.get('parameters', {})
            require(set(nested_parameters) == expected_parameters,
                    f'{name}: nested parameter inventory')
            for parameter, definition in nested_parameters.items():
                require(definition.get('type') == ('object' if parameter == 'tags' else 'string'),
                        f'{name}.{parameter}: nested parameter type')
            if name == 'web':
                subnet = nested_parameters['integrationSubnetId']
                require(subnet.get('minLength') == 1 and 'defaultValue' not in subnet,
                        'web.integrationSubnetId: required nonempty identifier')
        assert_outputs(nested, {key: value for key, value in OUTPUT_OWNERS.items() if value == name})
    assert_network_contract(module_template(template, 'network'))
    assert_private_dns_contract(module_template(template, 'dns'))
    assert_private_endpoint_contract(module_template(template, 'endpoints'))
    assert_key_vault_contract(module_template(template, 'keyVault'))
    assert_blob_container_contract(module_template(template, 'blobContainer'))
    assert_identity_access_contract(module_template(template, 'identityAccess'))
    assert_outputs(template, MAIN_OUTPUTS, main=True)


def composition_fixture():
    """Independent graph and module fixtures; never consume generated ARM."""
    template = {'$schema': 'https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#',
                'variables': {'keyVaultName': "[format('kv{0}{1}{2}', variables('normalizedPrefix'), parameters('environment'), variables('normalizedSuffix'))]"},
                'resources': [], 'outputs': {}}
    nested_templates = {
        'network': network_fixture(), 'dns': private_dns_fixture(),
        'endpoints': private_endpoint_fixture(),
        'keyVault': key_vault_fixture(), 'blobContainer': blob_container_fixture(),
        'identityAccess': identity_access_fixture(),
    }
    for name, kind, id_output, name_output in (
        ('storage', 'Microsoft.Storage/storageAccounts', 'storageId', 'storageName'),
        ('plan', 'Microsoft.Web/serverfarms', 'planId', 'planName'),
        ('web', 'Microsoft.Web/sites', 'appId', 'appName'),
    ):
        outputs = {
            id_output: {'type': 'string', 'value': f"[resourceId('{kind}', parameters('name'))]"},
            name_output: {'type': 'string', 'value': "[parameters('name')]"},
        }
        if name == 'web':
            outputs['principalId'] = {'type': 'string', 'value': "[reference(resourceId('Microsoft.Web/sites', parameters('name')), '2024-04-01', 'full').identity.principalId]"}
        interface = ['name', 'location', 'tags']
        if name == 'plan':
            interface.append('sku')
        if name == 'web':
            interface.extend(['planId', 'integrationSubnetId'])
        parameters = {key: {'type': 'object' if key == 'tags' else 'string'} for key in interface}
        if name == 'web':
            parameters['integrationSubnetId']['minLength'] = 1
        nested_templates[name] = {
            'parameters': parameters,
            'resources': [{'type': kind, 'name': "[parameters('name')]"}], 'outputs': outputs,
        }
    # Explicit graph edges make cross-wiring negative cases independent of the validator.
    edges = {
        'storage': {}, 'plan': {}, 'network': {},
        'dns': {'vnetId': ('network', 'vnetId')},
        'web': {'planId': ('plan', 'planId'), 'integrationSubnetId': ('network', 'integrationSubnetId')},
        'endpoints': {'privateEndpointSubnetId': ('network', 'privateEndpointSubnetId'),
                      'storageId': ('storage', 'storageId'), 'appId': ('web', 'appId'),
                      'blobPrivateDnsZoneId': ('dns', 'blobPrivateDnsZoneId'),
                      'webPrivateDnsZoneId': ('dns', 'webPrivateDnsZoneId')},
        'keyVault': {'vnetId': ('network', 'vnetId'),
                     'privateEndpointSubnetId': ('network', 'privateEndpointSubnetId')},
        'blobContainer': {'storageName': ('storage', 'storageName')},
        'identityAccess': {
            'principalId': ('web', 'principalId'), 'vaultName': ('keyVault', 'vaultName'),
            'storageName': ('storage', 'storageName'), 'containerName': ('blobContainer', 'containerName'),
        },
    }
    direct = {
        'storage': {'name': "[variables('storageAccountName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]"},
        'plan': {'name': "[variables('appServicePlanName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]", 'sku': "[parameters('appServicePlanSku')]"},
        'network': {'name': "[variables('vnetName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]", 'vnetAddressPrefix': "[parameters('vnetAddressPrefix')]", 'integrationSubnetPrefix': "[parameters('integrationSubnetPrefix')]", 'privateEndpointSubnetPrefix': "[parameters('privateEndpointSubnetPrefix')]"},
        'dns': {'tags': "[parameters('tags')]"},
        'web': {'name': "[variables('webAppName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]"},
        'endpoints': {'location': "[parameters('location')]", 'tags': "[parameters('tags')]", 'blobEndpointName': "[variables('blobEndpointName')]", 'webEndpointName': "[variables('webEndpointName')]"},
        'keyVault': {'name': "[variables('keyVaultName')]", 'location': "[parameters('location')]", 'tags': "[parameters('tags')]"},
        'blobContainer': {}, 'identityAccess': {},
    }
    for name in ('storage', 'plan', 'network', 'dns', 'web', 'endpoints', 'keyVault', 'blobContainer', 'identityAccess'):
        parameters = {key: {'value': value} for key, value in direct[name].items()}
        for parameter, (source, output) in edges[name].items():
            parameters[parameter] = {'value': f"[reference(resourceId('Microsoft.Resources/deployments', '{source}'), '2022-09-01').outputs.{output}.value]"}
        template['resources'].append({
            'type': 'Microsoft.Resources/deployments', 'name': name,
            'dependsOn': [f"[resourceId('Microsoft.Resources/deployments', '{source}')]" for source in sorted({edge[0] for edge in edges[name].values()})],
            'properties': {'mode': 'Incremental', 'parameters': parameters, 'template': nested_templates[name]},
        })
        for output in nested_templates[name].get('outputs', {}):
            if name in {'storage', 'plan', 'web', 'network', 'endpoints'}:
                template['outputs'][output] = {'type': 'string', 'value': f"[reference(resourceId('Microsoft.Resources/deployments', '{name}'), '2022-09-01').outputs.{output}.value]"}
    return template


class CompiledCompositionContractTests(unittest.TestCase):
    def test_generated_resource_boundaries(self):
        assert_composition_contract(load_artifact())


class SourceScopeTests(unittest.TestCase):
    def test_main_targets_resource_group(self):
        source = (ROOT / 'infra/main.bicep').read_text(encoding='utf-8')
        self.assertRegex(source, r"(?m)^targetScope\s*=\s*'resourceGroup'\s*$")
        self.assertEqual(dict(re.findall(r"(?m)^module (\w+) '([^']+)'", source)), {
            'storage': './modules/storage.bicep', 'plan': './modules/app-plan.bicep',
            'network': './modules/network.bicep', 'dns': './modules/private-dns.bicep',
            'web': './modules/web-app.bicep', 'endpoints': './modules/private-endpoints.bicep',
            'keyVault': './modules/key-vault.bicep', 'blobContainer': './modules/blob-container.bicep',
            'identityAccess': './modules/identity-access.bicep',
        })
        for module, edges in REFERENCE_INPUTS.items():
            body = source.split(f'module {module} ', 1)[1].split('\n}', 1)[0]
            for parameter, (owner, output) in edges.items():
                self.assertIn(f'{parameter}: {owner}.outputs.{output}', body)
        self.assertEqual(dict(re.findall(r'(?m)^output (\w+) string = (.+)$', source)),
                         {name: f'{owner}.outputs.{name}' for name, owner in MAIN_OUTPUTS.items()})


class CompositionBoundaryMutationTests(unittest.TestCase):
    def test_positive_fixture(self):
        assert_composition_contract(composition_fixture())

    def test_extra_role_assignment_is_rejected(self):
        template = composition_fixture()
        template['resources'][0]['properties']['template']['resources'].append(
            {'type': 'Microsoft.Authorization/roleAssignments', 'name': 'extra-role'})
        with self.assertRaisesRegex(InspectionError, 'storage: exact single-resource inventory'):
            assert_composition_contract(template)

    def test_secret_output_is_rejected(self):
        for module in (None, *DEPENDENCIES):
            for allowed in ((False,) if module == 'identityAccess' else (False, True)):
                with self.subTest(module=module, allowed_name=allowed):
                    template = composition_fixture()
                    owner = template if module is None else module_template(template, module)
                    outputs = owner.setdefault('outputs', {})
                    name = next(iter(outputs)) if allowed else 'accountKey'
                    outputs[name] = {'type': 'string', 'value': "[listKeys('fixture', '2023-05-01').keys[0].value]"}
                    with self.assertRaisesRegex(InspectionError, 'outputs'):
                        assert_composition_contract(template)

    def test_identity_access_waits_for_the_expected_principal_and_targets(self):
        for field, incorrect in (
            ('principalId', 'appId'), ('vaultName', 'storageName'),
            ('storageName', 'vaultName'), ('containerName', 'storageName'),
        ):
            template = composition_fixture()
            access = next(r for r in template['resources'] if r['name'] == 'identityAccess')
            params = access['properties']['parameters']
            if incorrect == 'appId':
                params[field]['value'] = params[field]['value'].replace('.principalId.', '.appId.')
            else:
                params[field] = params[incorrect]
            with self.subTest(field=field), self.assertRaisesRegex(
                InspectionError, rf'identityAccess\.{field}: wrong module output reference',
            ):
                assert_composition_contract(template)

        template = composition_fixture()
        access = next(r for r in template['resources'] if r['name'] == 'identityAccess')
        access['dependsOn'].remove("[resourceId('Microsoft.Resources/deployments', 'blobContainer')]")
        with self.assertRaisesRegex(InspectionError, 'identityAccess: exact acyclic module dependencies'):
            assert_composition_contract(template)

    def test_graph_mutations(self):
        def reject(label, change):
            template = deepcopy(composition_fixture())
            modules = {r['name']: r for r in template['resources']}
            change(template, modules)
            with self.subTest(case=label), self.assertRaises(InspectionError):
                assert_composition_contract(template)
        reject('cycle', lambda t, m: m['network'].__setitem__('dependsOn', ["[resourceId('Microsoft.Resources/deployments', 'endpoints')]" ]))
        reject('missing dependency', lambda t, m: m['web']['dependsOn'].pop())
        reject('wrong reference', lambda t, m: m['web']['properties']['parameters']['integrationSubnetId'].__setitem__('value', "[reference(resourceId('Microsoft.Resources/deployments', 'network'), '2022-09-01').outputs.privateEndpointSubnetId.value]"))
        reject('wrong DNS zone', lambda t, m: m['endpoints']['properties']['parameters']['blobPrivateDnsZoneId'].__setitem__('value', m['endpoints']['properties']['parameters']['webPrivateDnsZoneId']['value']))
        reject('extra child', lambda t, m: m['web']['properties']['template']['resources'][0].__setitem__('resources', [{'type': 'Microsoft.Web/sites'}]))
        reject('wrong owner', lambda t, m: m['plan']['properties']['template']['resources'].append(deepcopy(m['network']['properties']['template']['resources'][0])))
        reject('extra main output', lambda t, m: t['outputs'].__setitem__('blobPrivateDnsZoneId', {'type': 'string', 'value': 'extra'}))
        reject('extra module', lambda t, m: t['resources'].append(deepcopy(m['network'])))
        reject('wrong scope', lambda t, m: m['web'].__setitem__('resourceGroup', 'another-group'))
        reject('conditional network', lambda t, m: m['network'].__setitem__('condition', False))
        reject('wrong direct input', lambda t, m: m['network']['properties']['parameters']['name'].__setitem__('value', "[variables('webAppName')]"))
        reject('missing caller input', lambda t, m: m['web']['properties']['parameters'].pop('integrationSubnetId'))
        reject('wrong resource name', lambda t, m: m['web']['properties']['template']['resources'][0].__setitem__('name', 'unrelated'))


if __name__ == '__main__':
    unittest.main()
