"""Independent Linux plan contracts against compiled ARM; no cloud calls."""

import re
from pathlib import Path
import unittest

from arm_inspector import require_resource_entry
from artifacts import load_artifact


ROOT = Path(__file__).resolve().parents[1]


class ComputeContractTests(unittest.TestCase):
    def test_compute_guide_network_scope_and_links(self):
        path = ROOT / 'docs/COMPUTE.md'
        source = path.read_text(encoding='utf-8')
        text = ' '.join(source.lower().split())
        for concept in ('linux', 'basic', 'b1', 'b2', 'b3', 'integrationsubnetid',
                        'microsoft.web/serverfarms', 'app-integration', 'private-endpoints',
                        'inbound', 'outbound', 'sites', 'same region', 'scm', 'rbac'):
            self.assertIn(concept, text)
        self.assertRegex(text, r'vnetrouteallenabled.{0,40}false')
        self.assertRegex(text, r'public ingress.{0,30}disabled')
        targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', source)
        self.assertIn('NETWORKING.md', targets)
        for target in targets:
            if not target.startswith(('https://', 'http://', '#')):
                with self.subTest(target=target):
                    self.assertTrue((path.parent / target.split('#', 1)[0]).is_file())

    def test_compiled_linux_plan(self):
        owner, plan = require_resource_entry(load_artifact(), 'Microsoft.Web/serverfarms')
        self.assertEqual(plan['type'], 'Microsoft.Web/serverfarms')
        self.assertEqual(plan['apiVersion'], '2024-04-01')
        self.assertEqual(plan['kind'], 'linux')
        self.assertIs(plan['properties']['reserved'], True)
        self.assertEqual(plan['sku']['name'], "[parameters('sku')]")
        self.assertEqual(plan['sku']['tier'], 'Basic')
        self.assertIs(type(plan['sku']['capacity']), int)
        self.assertEqual(plan['sku']['capacity'], 1)
        sku = owner['parameters']['sku']
        self.assertEqual(sku['type'], 'string')
        self.assertEqual(sku['defaultValue'], 'B1')
        self.assertEqual(set(sku['allowedValues']), {'B1', 'B2', 'B3'})
        outputs = owner['outputs']
        self.assertEqual(set(outputs), {'planId', 'planName'})
        self.assertEqual(outputs['planId']['type'], 'string')
        self.assertEqual(
            outputs['planId']['value'],
            "[resourceId('Microsoft.Web/serverfarms', parameters('name'))]",
        )
        self.assertEqual(outputs['planName']['type'], 'string')
        self.assertEqual(outputs['planName']['value'], "[parameters('name')]")


if __name__ == '__main__':
    unittest.main()
