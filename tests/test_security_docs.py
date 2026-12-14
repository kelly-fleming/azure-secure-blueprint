"""Security claim and disclosure boundary assertions, never runtime assurance."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


def text(path):
    return ' '.join((ROOT / path).read_text(encoding='utf-8').split()).lower()


class SecurityDocumentationTests(unittest.TestCase):
    def test_storage_blob_network_scope_and_authorization(self):
        source = text('docs/STORAGE.md')
        for concept in ('blob-only', 'private-endpoints', 'dns zone group',
                        'blobprivatednszoneid', 'privatelink.blob.core.windows.net',
                        '.blob.core.windows.net', 'file', 'queue', 'table', 'dfs',
                        'secondary-region', 'application settings', 'credentials',
                        'workload', 'blob container'):
            with self.subTest(concept=concept):
                self.assertIn(concept, source)
        self.assertRegex(source, r'public network access.{0,30}disabled')
        self.assertRegex(source, r'network reachability does not grant.{0,40}authorization')
        self.assertIn('storage blob data reader', source)
        self.assertIn('at container scope', source)
        self.assertNotRegex(source, r'until future private networking|no containers, private endpoints')

    def test_storage_guide_links(self):
        path = ROOT / 'docs/STORAGE.md'
        targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', path.read_text(encoding='utf-8'))
        self.assertIn('NETWORKING.md', targets)
        for target in targets:
            if not target.startswith(('https://', 'http://', '#')):
                with self.subTest(target=target):
                    self.assertTrue((path.parent / target.split('#', 1)[0]).is_file())

    def test_architecture_separates_private_network_paths_from_authorization(self):
        source = text('docs/ARCHITECTURE.md')
        self.assertRegex(source, r'network reachability does not grant.{0,40}authorization')
        self.assertIn('two scoped role assignments', source)
        self.assertIn('secret reads in the dedicated vault', source)
        self.assertIn('publicnetworkaccess', source)
        self.assertIn('disabled', source)
        self.assertRegex(source, r'template design, not measured runtime')
        self.assertNotRegex(source, r'\b(?:is|are)\s+(?:fully\s+)?production[- ]ready\b')

    def test_both_documents_distinguish_intent_from_evidence(self):
        for path in ('SECURITY.md', 'docs/THREAT_MODEL.md'):
            with self.subTest(path=path):
                source = text(path)
                if path == 'SECURITY.md':
                    self.assertIn('nothing has been deployed', source)
                    self.assertIn('not production-ready', source)
                    for concept in ('web app private endpoint', 'blob private endpoint', 'vault private endpoint',
                                    'dns zone groups', 'outbound vnet integration',
                                    'private endpoint approval', 'key vault secrets user',
                                    'storage blob data reader', 'purge protection'):
                        self.assertIn(concept, source)
                    self.assertNotRegex(source, r'no private endpoints|until future networking')
                else:
                    self.assertIn('source-only', source)
                    self.assertRegex(source, r'not observed runtime security')
                    self.assertRegex(source, r'not.{0,100}a deployed application')
                    self.assertRegex(source, r'not.{0,100}production assurance')
                self.assertIn('static configuration', source)
                self.assertIn('runtime security', source)
                self.assertIn('storage blob data reader', source)
                self.assertIn('key vault secrets user', source)
                self.assertNotRegex(source, r'\b(?:is|are)\s+(?:fully\s+)?production[- ]ready\b')

    def test_threat_model_records_gaps_and_compiler_limits(self):
        source = text('docs/THREAT_MODEL.md')
        for phrase in (
            'disables trusted-service bypass', 'purge protection', 'inherited or later assignments',
            'no monitoring', 'no app service deployment runtime',
            'no authorized app-to-storage or app-to-vault transaction',
            'template compilation cannot prove effective policy', 'sku availability',
            'global name uniqueness', 'costs, or real deployment',
            'infrastructure would bill if deployed',
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, source)

    def test_threat_model_network_risks_and_scope(self):
        source = text('docs/THREAT_MODEL.md')
        for concept in ('publicnetworkaccess', 'disabled', 'private clients',
                        'lateral access', 'vnet-connected systems', 'misassociation',
                        'dns zone group', 'registration disabled', 'cidr',
                        'containment', 'nonoverlap', 'management-plane',
                        'vnetrouteallenabled is false', 'exfiltration',
                        'no nsg policy', 'no firewall', 'no dns resolver',
                        'no hybrid access', 'no application workload'):
            with self.subTest(concept=concept):
                self.assertIn(concept, source)
        self.assertRegex(source, r'network reachability does not grant.{0,40}authorization')
        self.assertRegex(source, r'endpoint subnet is not a complete security boundary')
        self.assertRegex(source, r'bicep decorators do not enforce cidr arithmetic')
        self.assertNotRegex(source, r'no private endpoints|until future networking')
        path = ROOT / 'docs/THREAT_MODEL.md'
        targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', path.read_text(encoding='utf-8'))
        self.assertIn('NETWORKING.md', targets)
        for target in targets:
            if not target.startswith(('https://', 'http://', '#')):
                with self.subTest(target=target):
                    self.assertTrue((path.parent / target.split('#', 1)[0]).is_file())

    def test_private_reporting_is_conditional_and_support_not_promised(self):
        source = text('SECURITY.md')
        for phrase in ('private reporting channel', 'if it is unavailable',
                       'do not publish sensitive details', 'no support sla',
                       'no alternate private address or monitored inbox'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, source)
        for link in ('docs/THREAT_MODEL.md', 'docs/ARCHITECTURE.md', 'docs/TEST_STRATEGY.md'):
            self.assertIn(f']({link.lower()})', source)
            self.assertTrue((ROOT / link).is_file())


if __name__ == '__main__':
    unittest.main()
