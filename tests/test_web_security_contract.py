"""Compiled Web App contracts; no ARM expression evaluation or cloud calls."""

import re
from pathlib import Path
import unittest

from arm_inspector import require_resource_entry
from artifacts import load_artifact


ROOT = Path(__file__).resolve().parents[1]


class WebSecurityContractTests(unittest.TestCase):
    def test_web_guide_integration_security_and_links(self):
        path = ROOT / 'docs/WEB_SECURITY.md'
        source = path.read_text(encoding='utf-8')
        text = ' '.join(source.lower().split())
        for concept in ('integrationsubnetid', 'virtualnetworksubnetid',
                        'app-integration', 'private-endpoints', 'microsoft.web/serverfarms',
                        'inbound', 'outbound', 'sites', 'same region', 'scm',
                        'privatelink.azurewebsites.net', 'ftpsstate', 'remotedebuggingenabled',
                        'principalid', 'https', 'tls', '1.2'):
            self.assertIn(concept, text)
        self.assertRegex(text, r'vnetrouteallenabled.{0,40}false')
        self.assertRegex(text, r'public ingress.{0,30}disabled')
        self.assertIn('`app-data` container and dedicated vault', text)
        self.assertIn('native key vault references are outside', text)
        self.assertNotRegex(text, r'no private endpoints|until future private networking')
        targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', source)
        self.assertIn('NETWORKING.md', targets)
        for target in targets:
            if not target.startswith(('https://', 'http://', '#')):
                with self.subTest(target=target):
                    self.assertTrue((path.parent / target.split('#', 1)[0]).is_file())

    def test_compiled_web_security(self):
        owner, app = require_resource_entry(load_artifact(), 'Microsoft.Web/sites')
        self.assertEqual(app['type'], 'Microsoft.Web/sites')
        self.assertEqual(app['apiVersion'], '2024-04-01')
        self.assertEqual(app['kind'], 'app,linux')
        self.assertEqual(app['identity'], {'type': 'SystemAssigned'})
        properties = app['properties']
        self.assertIs(properties['httpsOnly'], True)
        self.assertEqual(properties['publicNetworkAccess'], 'Disabled')
        self.assertEqual(properties['serverFarmId'], "[parameters('planId')]")
        self.assertEqual(owner['parameters']['planId']['type'], 'string')
        self.assertEqual(properties['virtualNetworkSubnetId'], "[parameters('integrationSubnetId')]")
        self.assertIs(properties['vnetRouteAllEnabled'], False)
        subnet_parameter = owner['parameters']['integrationSubnetId']
        self.assertEqual(subnet_parameter['type'], 'string')
        self.assertEqual(subnet_parameter['minLength'], 1)
        self.assertNotIn('defaultValue', subnet_parameter)
        # Outbound integration is configured on the site; inbound access is a
        # separate private endpoint contract, not a sites/networkConfig resource.
        self.assertEqual(len(owner['resources']), 1)
        config = properties['siteConfig']
        self.assertEqual(config['minTlsVersion'], '1.2')
        self.assertEqual(config['scmMinTlsVersion'], '1.2')
        self.assertEqual(config['ftpsState'], 'Disabled')
        self.assertIs(config['remoteDebuggingEnabled'], False)
        # No application settings, publishing credentials, or deployment package.
        self.assertEqual(set(properties), {
            'serverFarmId', 'virtualNetworkSubnetId', 'vnetRouteAllEnabled',
            'httpsOnly', 'publicNetworkAccess', 'siteConfig',
        })
        self.assertEqual(set(config), {'minTlsVersion', 'scmMinTlsVersion', 'ftpsState', 'remoteDebuggingEnabled'})
        outputs = owner['outputs']
        self.assertEqual(set(outputs), {'appId', 'appName', 'principalId'})
        for name, output in outputs.items():
            with self.subTest(output=name):
                self.assertEqual(output['type'], 'string')
        self.assertEqual(outputs['appId']['value'], "[resourceId('Microsoft.Web/sites', parameters('name'))]")
        self.assertEqual(outputs['appName']['value'], "[parameters('name')]")
        self.assertEqual(
            outputs['principalId']['value'],
            "[reference(resourceId('Microsoft.Web/sites', parameters('name')), '2024-04-01', 'full').identity.principalId]",
        )
        self.assertEqual(
            {parameter['type'] for parameter in owner['parameters'].values()},
            {'string', 'object'},
        )

    def test_source_outbound_integration_contract(self):
        source = (ROOT / 'infra/modules/web-app.bicep').read_text(encoding='utf-8')
        self.assertRegex(source, r'@minLength\(1\)\s*param integrationSubnetId string\s*\n')
        self.assertNotRegex(source, r'param integrationSubnetId string\s*=')
        self.assertIn('virtualNetworkSubnetId: integrationSubnetId', source)
        self.assertIn('vnetRouteAllEnabled: false', source)
        self.assertIn("publicNetworkAccess: 'Disabled'", source)
        self.assertNotIn('sites/networkConfig', source)


if __name__ == '__main__':
    unittest.main()
