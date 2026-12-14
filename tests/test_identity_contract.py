"""Offline contracts for Key Vault, the private Blob container, and app access."""

from copy import deepcopy
import unittest

from arm_inspector import InspectionError


VAULT = 'Microsoft.KeyVault/vaults'
ZONE = 'Microsoft.Network/privateDnsZones'
LINK = f'{ZONE}/virtualNetworkLinks'
ENDPOINT = 'Microsoft.Network/privateEndpoints'
GROUP = f'{ENDPOINT}/privateDnsZoneGroups'
CONTAINER = 'Microsoft.Storage/storageAccounts/blobServices/containers'
ASSIGNMENT = 'Microsoft.Authorization/roleAssignments'


def assert_fields(actual, expected, label):
    if not isinstance(actual, dict) or set(actual) != set(expected):
        raise InspectionError(f'{label}: unexpected or missing fields')
    for field, value in expected.items():
        if isinstance(value, dict):
            assert_fields(actual[field], value, f'{label}.{field}')
        elif type(actual[field]) is not type(value) or actual[field] != value:
            raise InspectionError(f'{label}.{field}: unexpected value')


def assert_parameters(template, fields, module):
    parameters = template.get('parameters', {})
    if not isinstance(parameters, dict) or set(parameters) != set(fields):
        raise InspectionError(f'{module}.parameters: unexpected or missing fields')
    for field, kind in fields.items():
        definition = parameters[field]
        if (not isinstance(definition, dict) or definition.get('type') != kind or
                set(definition) - {'type', 'metadata', 'minLength', 'maxLength'}):
            raise InspectionError(f'{module}.parameters.{field}: expected required {kind}')


def by_type(template, types, module):
    resources = template['resources']
    if len(resources) != len(types) or {r['type'] for r in resources} != types:
        raise InspectionError(f'{module}.resources: unexpected or missing resource')
    return {resource['type']: resource for resource in resources}


def assert_key_vault_contract(template):
    assert_parameters(template, {
        'name': 'string', 'location': 'string', 'tags': 'object',
        'vnetId': 'string', 'privateEndpointSubnetId': 'string',
    }, 'keyVault')
    resources = by_type(template, {VAULT, ZONE, LINK, ENDPOINT, GROUP}, 'keyVault')
    name = "parameters('name')"
    tags = "[parameters('tags')]"
    location = "[parameters('location')]"
    vault_id = f"[resourceId('{VAULT}', {name})]"
    zone_name = 'privatelink.vaultcore.azure.net'
    zone_id = f"[resourceId('{ZONE}', '{zone_name}')]"
    endpoint_name = f"format('{{0}}-pe', {name})"
    endpoint_id = f"[resourceId('{ENDPOINT}', {endpoint_name})]"
    assert_fields(resources[VAULT], {
        'type': VAULT, 'apiVersion': '2023-07-01', 'name': f'[{name}]',
        'location': location, 'tags': tags,
        'properties': {
            'tenantId': '[tenant().tenantId]', 'sku': {'family': 'A', 'name': 'standard'},
            'enableRbacAuthorization': True, 'accessPolicies': [],
            'enableSoftDelete': True, 'softDeleteRetentionInDays': 90,
            'enablePurgeProtection': True, 'publicNetworkAccess': 'Disabled',
            'networkAcls': {'bypass': 'None', 'defaultAction': 'Deny'},
            'enabledForDeployment': False, 'enabledForDiskEncryption': False,
            'enabledForTemplateDeployment': False,
        },
    }, 'vault')
    assert_fields(resources[ZONE], {
        'type': ZONE, 'apiVersion': '2020-06-01', 'name': zone_name,
        'location': 'global', 'tags': tags,
    }, 'vault zone')
    assert_fields(resources[LINK], {
        'type': LINK, 'apiVersion': '2020-06-01', 'location': 'global', 'tags': tags,
        'name': f"[format('{{0}}/{{1}}', '{zone_name}', 'vault-vnet-link')]",
        'properties': {
            'virtualNetwork': {'id': "[parameters('vnetId')]"}, 'registrationEnabled': False,
        },
        'dependsOn': [zone_id],
    }, 'vault VNet link')
    assert_fields(resources[ENDPOINT], {
        'type': ENDPOINT, 'apiVersion': '2024-05-01', 'name': f'[{endpoint_name}]',
        'location': location, 'tags': tags,
        'properties': {
            'subnet': {'id': "[parameters('privateEndpointSubnetId')]"},
            'privateLinkServiceConnections': [{
                'name': 'vault-connection',
                'properties': {'privateLinkServiceId': vault_id, 'groupIds': ['vault']},
            }],
        },
        'dependsOn': [vault_id],
    }, 'vault endpoint')
    group = resources[GROUP]
    dependencies = group.get('dependsOn', [])
    if not isinstance(dependencies, list) or sorted(dependencies) != sorted((endpoint_id, zone_id)):
        raise InspectionError('vault zone group.dependsOn: expected endpoint and zone')
    assert_fields(group, {
        'type': GROUP, 'apiVersion': '2024-05-01',
        'name': f"[format('{{0}}/{{1}}', {endpoint_name}, 'default')]",
        'properties': {'privateDnsZoneConfigs': [{
            'name': 'vault', 'properties': {'privateDnsZoneId': zone_id},
        }]},
        'dependsOn': dependencies,
    }, 'vault zone group')


def assert_blob_container_contract(template):
    assert_parameters(template, {'storageName': 'string'}, 'blobContainer')
    resources = by_type(template, {CONTAINER}, 'blobContainer')
    assert_fields(resources[CONTAINER], {
        'type': CONTAINER, 'apiVersion': '2023-05-01',
        'name': "[format('{0}/{1}/{2}', parameters('storageName'), 'default', 'app-data')]",
        'properties': {'publicAccess': 'None'},
    }, 'blob container')


def assert_identity_access_contract(template):
    assert_parameters(template, dict.fromkeys(
        ('principalId', 'vaultName', 'storageName', 'containerName'), 'string',
    ), 'identityAccess')
    vault_scope = "[format('Microsoft.KeyVault/vaults/{0}', parameters('vaultName'))]"
    blob_scope = (
        "[format('Microsoft.Storage/storageAccounts/{0}/blobServices/{1}/containers/{2}', "
        "parameters('storageName'), 'default', parameters('containerName'))]"
    )
    assignments = template['resources']
    if len(assignments) != 2 or {r.get('scope') for r in assignments} != {vault_scope, blob_scope}:
        raise InspectionError('identityAccess.scope: expected exactly the vault and Blob container')
    resources = {assignment['scope']: assignment for assignment in assignments}
    for scope, resource_id, role_id in (
        (vault_scope, f"resourceId('{VAULT}', parameters('vaultName'))",
         '4633458b-17de-408a-b874-0445c86b69e6'),
        (blob_scope, f"resourceId('{CONTAINER}', parameters('storageName'), 'default', parameters('containerName'))",
         '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'),
    ):
        role = f"subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '{role_id}')"
        assert_fields(resources[scope], {
            'type': ASSIGNMENT, 'apiVersion': '2022-04-01', 'scope': scope,
            'name': f"[guid({resource_id}, parameters('principalId'), {role})]",
            'properties': {
                'principalId': "[parameters('principalId')]",
                'principalType': 'ServicePrincipal', 'roleDefinitionId': f'[{role}]',
            },
        }, 'role assignment')


def key_vault_fixture():
    return {
        'parameters': {
            'name': {'type': 'string'}, 'location': {'type': 'string'}, 'tags': {'type': 'object'},
            'vnetId': {'type': 'string'}, 'privateEndpointSubnetId': {'type': 'string'},
        },
        'outputs': {'vaultName': {'type': 'string', 'value': "[parameters('name')]"}},
        'resources': [
            {'type': VAULT, 'apiVersion': '2023-07-01', 'name': "[parameters('name')]",
             'location': "[parameters('location')]", 'tags': "[parameters('tags')]",
             'properties': {
                 'tenantId': '[tenant().tenantId]', 'sku': {'family': 'A', 'name': 'standard'},
                 'accessPolicies': [], 'enableRbacAuthorization': True,
                 'enableSoftDelete': True, 'softDeleteRetentionInDays': 90,
                 'enablePurgeProtection': True, 'publicNetworkAccess': 'Disabled',
                 'networkAcls': {'bypass': 'None', 'defaultAction': 'Deny'},
                 'enabledForDeployment': False, 'enabledForDiskEncryption': False,
                 'enabledForTemplateDeployment': False,
             }},
            {'type': ZONE, 'apiVersion': '2020-06-01', 'name': 'privatelink.vaultcore.azure.net',
             'location': 'global', 'tags': "[parameters('tags')]"},
            {'type': LINK, 'apiVersion': '2020-06-01', 'location': 'global',
             'name': "[format('{0}/{1}', 'privatelink.vaultcore.azure.net', 'vault-vnet-link')]",
             'tags': "[parameters('tags')]",
             'properties': {'registrationEnabled': False, 'virtualNetwork': {'id': "[parameters('vnetId')]"}},
             'dependsOn': ["[resourceId('Microsoft.Network/privateDnsZones', 'privatelink.vaultcore.azure.net')]"]},
            {'type': ENDPOINT, 'apiVersion': '2024-05-01', 'name': "[format('{0}-pe', parameters('name'))]",
             'location': "[parameters('location')]", 'tags': "[parameters('tags')]",
             'properties': {
                 'subnet': {'id': "[parameters('privateEndpointSubnetId')]"},
                 'privateLinkServiceConnections': [{
                     'name': 'vault-connection', 'properties': {
                         'privateLinkServiceId': "[resourceId('Microsoft.KeyVault/vaults', parameters('name'))]",
                         'groupIds': ['vault'],
                     },
                 }],
             }, 'dependsOn': ["[resourceId('Microsoft.KeyVault/vaults', parameters('name'))]"]},
            {'type': GROUP, 'apiVersion': '2024-05-01',
             'name': "[format('{0}/{1}', format('{0}-pe', parameters('name')), 'default')]",
             'properties': {'privateDnsZoneConfigs': [{
                 'name': 'vault', 'properties': {
                     'privateDnsZoneId': "[resourceId('Microsoft.Network/privateDnsZones', 'privatelink.vaultcore.azure.net')]",
                 },
             }]},
             'dependsOn': [
                 "[resourceId('Microsoft.Network/privateEndpoints', format('{0}-pe', parameters('name')))]",
                 "[resourceId('Microsoft.Network/privateDnsZones', 'privatelink.vaultcore.azure.net')]",
             ]},
        ],
    }


def blob_container_fixture():
    return {
        'parameters': {'storageName': {'type': 'string'}},
        'outputs': {'containerName': {'type': 'string', 'value': 'app-data'}},
        'resources': [{
            'type': CONTAINER, 'apiVersion': '2023-05-01',
            'name': "[format('{0}/{1}/{2}', parameters('storageName'), 'default', 'app-data')]",
            'properties': {'publicAccess': 'None'},
        }],
    }


def identity_access_fixture():
    return {
        'parameters': {key: {'type': 'string'} for key in
                       ('principalId', 'vaultName', 'storageName', 'containerName')},
        'resources': [
            {
                'type': ASSIGNMENT, 'apiVersion': '2022-04-01',
                'scope': "[format('Microsoft.KeyVault/vaults/{0}', parameters('vaultName'))]",
                'name': "[guid(resourceId('Microsoft.KeyVault/vaults', parameters('vaultName')), "
                        "parameters('principalId'), subscriptionResourceId('Microsoft.Authorization/roleDefinitions', "
                        "'4633458b-17de-408a-b874-0445c86b69e6'))]",
                'properties': {
                    'principalType': 'ServicePrincipal', 'principalId': "[parameters('principalId')]",
                    'roleDefinitionId': "[subscriptionResourceId('Microsoft.Authorization/roleDefinitions', "
                                        "'4633458b-17de-408a-b874-0445c86b69e6')]",
                },
            },
            {
                'type': ASSIGNMENT, 'apiVersion': '2022-04-01',
                'scope': "[format('Microsoft.Storage/storageAccounts/{0}/blobServices/{1}/containers/{2}', "
                         "parameters('storageName'), 'default', parameters('containerName'))]",
                'name': "[guid(resourceId('Microsoft.Storage/storageAccounts/blobServices/containers', "
                        "parameters('storageName'), 'default', parameters('containerName')), parameters('principalId'), "
                        "subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'))]",
                'properties': {
                    'principalType': 'ServicePrincipal', 'principalId': "[parameters('principalId')]",
                    'roleDefinitionId': "[subscriptionResourceId('Microsoft.Authorization/roleDefinitions', "
                                        "'2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')]",
                },
            },
        ],
    }


class IdentityMutationTests(unittest.TestCase):
    def test_vault_controls_reject_regressions(self):
        for field, value in (
            ('accessPolicies', [{'permissions': {'secrets': ['get']}}]),
            ('enableRbacAuthorization', False), ('enableSoftDelete', False),
            ('enablePurgeProtection', False), ('publicNetworkAccess', 'Enabled'),
            ('enabledForTemplateDeployment', True),
        ):
            fixture = key_vault_fixture()
            fixture['resources'][0]['properties'][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(InspectionError, field):
                assert_key_vault_contract(fixture)
        fixture = key_vault_fixture()
        fixture['resources'][0]['properties']['networkAcls']['bypass'] = 'AzureServices'
        with self.assertRaisesRegex(InspectionError, 'networkAcls.bypass'):
            assert_key_vault_contract(fixture)

    def test_vault_network_rejects_wrong_subnet_target_and_zone(self):
        fixture = key_vault_fixture()
        for index, field, value in (
            (2, 'virtualNetwork', {'id': 'another-vnet'}),
            (3, 'subnet', {'id': "[parameters('integrationSubnetId')]"}),
            (3, 'privateLinkServiceConnections', [{'properties': {'groupIds': ['sites']}}]),
            (4, 'privateDnsZoneConfigs', [{'properties': {'privateDnsZoneId': 'another-zone'}}]),
        ):
            changed = deepcopy(fixture)
            changed['resources'][index]['properties'][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(InspectionError, field):
                assert_key_vault_contract(changed)

    def test_container_disallows_public_access(self):
        fixture = blob_container_fixture()
        fixture['resources'][0]['properties']['publicAccess'] = 'Blob'
        with self.assertRaisesRegex(InspectionError, 'publicAccess'):
            assert_blob_container_contract(fixture)

    def test_rbac_rejects_broader_scopes(self):
        for index, scope in ((0, '[resourceGroup().id]'),
                             (1, "[format('Microsoft.Storage/storageAccounts/{0}', parameters('storageName'))]")):
            fixture = identity_access_fixture()
            fixture['resources'][index]['scope'] = scope
            with self.subTest(scope=scope), self.assertRaisesRegex(InspectionError, 'identityAccess.scope'):
                assert_identity_access_contract(fixture)

    def test_rbac_rejects_changed_principal_role_and_assignment_name(self):
        for index in (0, 1):
            for field, value in (
                ('principalId', "[parameters('vaultName')]"), ('principalType', 'User'),
                ('roleDefinitionId', "[subscriptionResourceId('Microsoft.Authorization/roleDefinitions', "
                                     "'b24988ac-6180-42a0-ab88-20f7382dd24c')]"),
            ):
                fixture = identity_access_fixture()
                fixture['resources'][index]['properties'][field] = value
                with self.subTest(index=index, field=field), self.assertRaisesRegex(InspectionError, field):
                    assert_identity_access_contract(fixture)
            fixture = identity_access_fixture()
            fixture['resources'][index]['name'] = '[newGuid()]'
            with self.assertRaisesRegex(InspectionError, 'role assignment.name'):
                assert_identity_access_contract(fixture)

    def test_extra_assignment_is_rejected(self):
        fixture = identity_access_fixture()
        fixture['resources'].append(deepcopy(fixture['resources'][0]))
        with self.assertRaisesRegex(InspectionError, 'identityAccess.scope'):
            assert_identity_access_contract(fixture)
