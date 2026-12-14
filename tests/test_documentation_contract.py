"""Documentation boundaries; these assertions do not establish runtime security."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


def normalized_document(relative_path):
    return " ".join((ROOT / relative_path).read_text(encoding="utf-8").split()).lower()


class DocumentationContractTests(unittest.TestCase):
    def test_architecture_declares_no_deployment_and_no_production_assurance(self):
        architecture = normalized_document("docs/ARCHITECTURE.md")
        self.assertIn('source-only', architecture)
        self.assertRegex(architecture, r'not a deployed application|no (?:live )?deployment results')
        self.assertRegex(architecture, r'not.{0,100}production.{0,30}assurance')
        # Catch affirmative readiness claims even if a disclaimer is also present.
        self.assertNotRegex(
            architecture,
            r"\b(?:is|are)\s+(?:fully\s+)?production[- ]ready\b",
        )

    def test_networking_and_identity_limits_are_explicit(self):
        architecture = normalized_document("docs/ARCHITECTURE.md")
        for concept in ('app-integration', 'private-endpoints', 'outbound', 'inbound',
                        'private endpoint', 'dns zone group', 'vnet link'):
            self.assertIn(concept, architecture)
        self.assertNotRegex(architecture, r'endpoints remain inaccessible until private networking is implemented|no private endpoints')
        self.assertIn("two scoped role assignments", architecture)
        self.assertIn("blob reads in `app-data`", architecture)
        self.assertIn("secret reads in the dedicated vault", architecture)
        self.assertIn("no runtime application", architecture)

    def test_scope_diagram_and_cost_caveat_are_present(self):
        architecture = normalized_document("docs/ARCHITECTURE.md")
        self.assertIn("targetscope = 'resourcegroup'", architecture)
        self.assertIn('```mermaid', architecture)
        self.assertIn('privatelink.azurewebsites.net', architecture)
        self.assertIn('privatelink.blob.core.windows.net', architecture)
        self.assertIn('privatelink.vaultcore.azure.net', architecture)
        self.assertRegex(architecture, r'network reachability does not grant.{0,40}authorization')
        self.assertIn("cost-bearing resources if deployed", architecture)

    def test_architecture_local_links(self):
        path = ROOT / 'docs/ARCHITECTURE.md'
        source = path.read_text(encoding='utf-8')
        targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', source)
        self.assertIn('NETWORKING.md', targets)
        for target in targets:
            if not target.startswith(('https://', 'http://', '#')):
                with self.subTest(target=target):
                    self.assertTrue((path.parent / target.split('#', 1)[0]).is_file())

if __name__ == "__main__":
    unittest.main()
