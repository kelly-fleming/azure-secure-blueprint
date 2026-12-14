"""Source-layout checks requiring neither Azure nor generated ARM artifacts."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class RepositoryLayoutTests(unittest.TestCase):
    def test_source_directories_exist(self):
        for directory in ("infra", "infra/modules", "params", "tests", "scripts", "docs"):
            with self.subTest(directory=directory):
                self.assertTrue((ROOT / directory).is_dir(), f"Missing source directory: {directory}")

    def test_scaffold_source_files_exist(self):
        for filename in (
            "README.md",
            "LICENSE",
            ".gitignore",
            "infra/main.bicep",
            "params/dev.bicepparam",
            "scripts/check.sh",
            "docs/REPOSITORY_LAYOUT.md",
        ):
            with self.subTest(filename=filename):
                self.assertTrue((ROOT / filename).is_file(), f"Missing source file: {filename}")

    def test_entry_point_targets_existing_resource_group(self):
        source = (ROOT / "infra/main.bicep").read_text(encoding="utf-8")
        self.assertRegex(source, r"(?m)^targetScope\s*=\s*'resourceGroup'\s*$")

    def test_documented_source_files_exist(self):
        for filename in (
            "infra/modules/storage.bicep",
            "infra/modules/app-plan.bicep",
            "infra/modules/web-app.bicep",
            "infra/modules/network.bicep",
            "infra/modules/private-dns.bicep",
            "infra/modules/private-endpoints.bicep",
            "infra/modules/key-vault.bicep",
            "infra/modules/blob-container.bicep",
            "infra/modules/identity-access.bicep",
            "docs/IDENTITY.md",
            "docs/NETWORKING.md",
            "docs/ARCHITECTURE.md",
            "docs/THREAT_MODEL.md",
            "docs/VALIDATION.md",
        ):
            with self.subTest(filename=filename):
                self.assertTrue((ROOT / filename).is_file(), f"Missing documented source file: {filename}")

    def test_layout_describes_current_modules_and_local_links(self):
        path = ROOT / 'docs/REPOSITORY_LAYOUT.md'
        source = path.read_text(encoding='utf-8')
        text = ' '.join(source.lower().split())
        for concept in ('nine', 'nine mandatory modules', 'twelve', 'inline',
                        'dns zone groups', 'source-only', 'no application workload'):
            self.assertIn(concept, text)
        targets = re.findall(r'\[[^\]]+\]\(([^)]+)\)', source)
        for filename in ('storage.bicep', 'app-plan.bicep', 'network.bicep',
                         'private-dns.bicep', 'web-app.bicep', 'private-endpoints.bicep',
                         'key-vault.bicep', 'blob-container.bicep', 'identity-access.bicep'):
            self.assertIn('../infra/modules/' + filename, targets)
        self.assertIn('NETWORKING.md', targets)
        for target in targets:
            if not target.startswith(('https://', 'http://', '#')):
                with self.subTest(target=target):
                    self.assertTrue((path.parent / target.split('#', 1)[0]).is_file())

    def test_dev_parameters_bind_to_authored_entry_point(self):
        source = (ROOT / "params/dev.bicepparam").read_text(encoding="utf-8")
        self.assertRegex(source, r"(?m)^using\s+'\.\./infra/main\.bicep'\s*$")


if __name__ == "__main__":
    unittest.main()
