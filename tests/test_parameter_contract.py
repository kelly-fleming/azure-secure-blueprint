"""Generated dev parameter boundaries, independent of source-string assertions."""

from copy import deepcopy
import re
import unittest

from arm_inspector import InspectionError, require_literal
from address_contract import ADDRESS_PARAMETERS, assert_address_contract
from artifacts import load_artifact


EXPECTED = {'environment', 'location', 'projectPrefix', 'uniqueSuffix', 'appServicePlanSku', 'tags', *ADDRESS_PARAMETERS}


def assert_parameter_contract(document):
    if set(document) != {'$schema', 'contentVersion', 'parameters'}:
        raise InspectionError('parameter document: unexpected top-level fields')
    schema = document['$schema']
    if not isinstance(schema, str) or not schema.endswith('/deploymentParameters.json#'):
        raise InspectionError('$schema: expected ARM deployment parameters')
    parameters = document['parameters']
    if not isinstance(parameters, dict) or set(parameters) != EXPECTED:
        raise InspectionError('parameters: expected only the nine nonsecret configuration fields')
    values = {}
    for name, parameter in parameters.items():
        if not isinstance(parameter, dict) or set(parameter) != {'value'}:
            raise InspectionError(f'parameters.{name}: only literal value is allowed; secret references/types are forbidden')
        values[name] = require_literal(parameter['value'], f'parameters.{name}')
    for name in EXPECTED - {'tags'}:
        if not isinstance(values[name], str):
            raise InspectionError(f'parameters.{name}: expected string')
    if values['environment'] != 'dev' or values['appServicePlanSku'] not in ('B1', 'B2', 'B3'):
        raise InspectionError('parameters: only dev and supported Basic SKU values are allowed')
    for name, pattern in (
        ('projectPrefix', r'[a-z0-9]{2,6}'), ('uniqueSuffix', r'[a-z0-9]{6,12}'),
        ('location', r'[a-z][a-z0-9]{1,39}'),
    ):
        if not re.fullmatch(pattern, values[name]):
            raise InspectionError(f'parameters.{name}: invalid configuration syntax')
    tags = values['tags']
    if not isinstance(tags, dict) or set(tags) != {'environment', 'project', 'purpose'}:
        raise InspectionError('parameters.tags: only fictional environment/project/purpose tags are allowed')
    if tags != {'environment': 'dev', 'project': 'fictional-blueprint', 'purpose': 'source-example'}:
        raise InspectionError('parameters.tags: expected fictional example tags without private identifiers')
    def inspect(value, path):
        if isinstance(value, dict):
            for key, child in value.items():
                inspect(child, f'{path}.{key}')
        elif isinstance(value, str) and re.search(
            r'(?i)/subscriptions/|/resourcegroups/|\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b|'
            r'\.onmicrosoft\.com|accountkey\s*=|sharedaccesssignature\s*=|[?&]sig=|-----BEGIN', value
        ):
            raise InspectionError(f'{path}: identifier or secret material is forbidden')
    inspect(values, 'parameters')
    assert_address_contract(values)


def parameter_fixture():
    return {
        '$schema': 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#',
        'contentVersion': '1.0.0.0',
        'parameters': {name: {'value': value} for name, value in {
            'environment': 'dev', 'location': 'eastus', 'projectPrefix': 'demo',
            'uniqueSuffix': 'sample01', 'appServicePlanSku': 'B1',
            'vnetAddressPrefix': '10.20.0.0/16', 'integrationSubnetPrefix': '10.20.1.0/24',
            'privateEndpointSubnetPrefix': '10.20.2.0/24',
            'tags': {'environment': 'dev', 'project': 'fictional-blueprint', 'purpose': 'source-example'},
        }.items()},
    }


class CompiledParameterBoundaryTests(unittest.TestCase):
    def test_generated_dev_parameters(self):
        assert_parameter_contract(load_artifact('dev.parameters.json'))


class ParameterBoundaryMutationTests(unittest.TestCase):
    def test_positive_fixture(self):
        assert_parameter_contract(parameter_fixture())

    def test_independent_alternate_layout_and_basic_skus(self):
        for sku in ('B1', 'B2', 'B3'):
            document = parameter_fixture()
            for name, value in {
                'vnetAddressPrefix': '172.20.0.0/16', 'integrationSubnetPrefix': '172.20.4.0/23',
                'privateEndpointSubnetPrefix': '172.20.8.0/29', 'appServicePlanSku': sku,
            }.items():
                document['parameters'][name]['value'] = value
            with self.subTest(sku=sku):
                assert_parameter_contract(document)

    def test_missing_parameter_is_rejected(self):
        for name in EXPECTED:
            document = parameter_fixture()
            del document['parameters'][name]
            with self.subTest(parameter=name), self.assertRaisesRegex(InspectionError, 'nine'):
                assert_parameter_contract(document)

    def test_address_mutations_are_rejected(self):
        cases = (
            ('malformed', {'integrationSubnetPrefix': 'not-a-cidr'}),
            ('IPv6', {'vnetAddressPrefix': 'fd00::/48'}),
            ('host bits', {'integrationSubnetPrefix': '10.20.1.1/24'}),
            ('public VNet', {'vnetAddressPrefix': '8.0.0.0/8'}),
            ('public subnet', {'privateEndpointSubnetPrefix': '8.8.8.0/24'}),
            ('reserved space', {'vnetAddressPrefix': '127.0.0.0/8'}),
            ('outside VNet', {'privateEndpointSubnetPrefix': '10.21.2.0/24'}),
            ('integration outside VNet', {'integrationSubnetPrefix': '192.168.1.0/24'}),
            ('overlap', {'integrationSubnetPrefix': '10.20.0.0/22'}),
            ('equal', {'privateEndpointSubnetPrefix': '10.20.1.0/24'}),
            ('capacity', {'integrationSubnetPrefix': '10.20.1.0/25'}),
            ('netmask notation', {'integrationSubnetPrefix': '10.20.1.0/255.255.255.0'}),
        )
        for label, changes in cases:
            document = parameter_fixture()
            for name, value in changes.items():
                document['parameters'][name]['value'] = value
            with self.subTest(case=label), self.assertRaises(InspectionError):
                assert_parameter_contract(document)

    def test_network_expressions_and_secret_references_are_rejected(self):
        for name in ADDRESS_PARAMETERS:
            for value in ({'value': "[parameters('network')]"},
                          {'reference': {'keyVault': {'id': 'forbidden'}}}):
                document = parameter_fixture()
                document['parameters'][name] = value
                with self.subTest(parameter=name, value=value), self.assertRaises(InspectionError):
                    assert_parameter_contract(document)

    def test_endpoint_subnet_must_have_capacity_for_three_endpoints(self):
        document = parameter_fixture()
        document['parameters']['privateEndpointSubnetPrefix']['value'] = '10.20.2.0/30'
        with self.assertRaisesRegex(InspectionError, 'privateEndpointSubnetPrefix: three private endpoints'):
            assert_parameter_contract(document)

    def test_secret_parameter_and_reference_are_rejected(self):
        for change in ('extra', 'reference', 'expression'):
            with self.subTest(change=change):
                document = deepcopy(parameter_fixture())
                if change == 'extra':
                    document['parameters']['password'] = {'value': 'forbidden-example'}
                elif change == 'reference':
                    document['parameters']['uniqueSuffix'] = {'reference': {'keyVault': {'id': 'forbidden'}}}
                else:
                    document['parameters']['uniqueSuffix']['value'] = "[parameters('secret')]"
                with self.assertRaises(InspectionError):
                    assert_parameter_contract(document)

    def test_real_identifier_shape_is_rejected(self):
        document = parameter_fixture()
        document['parameters']['uniqueSuffix']['value'] = '12345678-1234-1234-1234-123456789abc'
        with self.assertRaisesRegex(InspectionError, 'uniqueSuffix'):
            assert_parameter_contract(document)


if __name__ == '__main__':
    unittest.main()
