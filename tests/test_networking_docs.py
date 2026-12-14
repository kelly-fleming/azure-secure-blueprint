"""Networking guide topology and local links; no network calls or deployment."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / 'docs/NETWORKING.md'


class NetworkingDocumentationTests(unittest.TestCase):
    def setUp(self):
        self.source = GUIDE.read_text(encoding='utf-8')
        self.text = ' '.join(self.source.lower().split())

    def test_declared_topology_and_default_addresses(self):
        for name in ('app-integration', 'private-endpoints', 'Microsoft.Web/serverFarms',
                     'privateEndpointNetworkPolicies', 'privatelink.blob.core.windows.net',
                     'privatelink.azurewebsites.net', 'privatelink.vaultcore.azure.net',
                     'registrationEnabled', '/29 or larger',
                     'vnetAddressPrefix', 'integrationSubnetPrefix', 'privateEndpointSubnetPrefix',
                     '10.20.0.0/16', '10.20.1.0/24', '10.20.2.0/24'):
            with self.subTest(concept=name):
                self.assertIn(name.lower(), self.text)
        self.assertIn('```mermaid', self.source)
        self.assertRegex(self.text, r'inbound.{0,100}sites')
        self.assertRegex(self.text, r'outbound.{0,100}blob')
        self.assertRegex(self.text, r'managed service.{0,60}outside.{0,30}vnet')
        self.assertRegex(self.text, r'(?:same region|share a region)')
        self.assertIn('azure public cloud', self.text)

    def test_dns_and_authorization_boundaries(self):
        for concept in ('zone group', 'azure-provided dns', 'scm',
                        '.azurewebsites.net', '.blob.core.windows.net',
                        'publicnetworkaccess', 'disabled'):
            with self.subTest(concept=concept):
                self.assertIn(concept, self.text)
        self.assertRegex(self.text, r'network access.{0,60}does not grant.{0,40}authorization')
        self.assertIn('scoped role assignments', self.text)
        self.assertIn('`app-data` blob container', self.text)
        self.assertRegex(self.text, r'no application workload')
        self.assertRegex(self.text, r'without a separate scm endpoint')
        self.assertRegex(self.text, r'bicep decorators do not enforce.{0,40}address arithmetic')

    def test_egress_and_runtime_scope(self):
        self.assertRegex(self.text, r'vnetrouteallenabled.{0,50}false')
        self.assertRegex(self.text, r'no forced egress inspection')
        for concept in ('nat', 'firewall', 'udr', 'hybrid dns', 'private client provisioning'):
            with self.subTest(concept=concept):
                self.assertIn(concept, self.text)
        self.assertIn('source-only', self.text)
        self.assertRegex(self.text, r'does not provide measured connectivity')
        self.assertNotRegex(self.text, r'\b(?:is|are)\s+(?:fully\s+)?production[- ]ready\b')

    def test_local_links_and_behavior_references(self):
        targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', self.source)
        local = [target for target in targets if not target.startswith(('https://', 'http://', '#'))]
        self.assertTrue(local)
        for target in local:
            with self.subTest(target=target):
                self.assertTrue((GUIDE.parent / target.split('#', 1)[0]).is_file(), target)
        for path in ('app-service/overview-private-endpoint',
                     'app-service/overview-vnet-integration',
                     'storage/common/storage-private-endpoints'):
            self.assertIn('https://learn.microsoft.com/en-us/azure/' + path, targets)


if __name__ == '__main__':
    unittest.main()
