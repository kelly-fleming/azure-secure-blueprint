"""Freshness and module lookup regressions using disposable filesystem fixtures."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import artifacts
from arm_inspector import InspectionError
from artifacts import load_artifact, load_fresh_artifact, module_template


class ArtifactTests(unittest.TestCase):
    def test_missing_stale_and_unreadable_sources_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / 'main.json'
            source = root / 'main.bicep'
            source.write_text('example', encoding='utf-8')
            with self.assertRaisesRegex(InspectionError, 'generate fresh output'):
                load_fresh_artifact(artifact, [source])
            artifact.write_text('{"resources": []}', encoding='utf-8')
            stamp = artifact.stat().st_mtime_ns
            os.utime(source, ns=(stamp, stamp))
            self.assertEqual(load_fresh_artifact(artifact, [source]), {'resources': []})
            os.utime(source, ns=(stamp + 2_000_000_000, stamp + 2_000_000_000))
            with self.assertRaisesRegex(InspectionError, 'stale relative to'):
                load_fresh_artifact(artifact, [source])
            source.unlink()
            with self.assertRaisesRegex(InspectionError, 'cannot establish artifact freshness'):
                load_fresh_artifact(artifact, [source])

    def test_all_sources_and_dev_parameter_dependency(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(artifacts, 'ROOT', Path(directory)):
            root = Path(directory)
            for folder in ('build', 'infra/modules', 'params'):
                (root / folder).mkdir(parents=True)
            inputs = ('bicepconfig.json', 'infra/main.bicep', 'infra/modules/network.bicep',
                      'params/dev.bicepparam')
            for relative in (*inputs, 'build/main.json', 'build/dev.parameters.json'):
                path = root / relative
                path.write_text('{}', encoding='utf-8')
                os.utime(path, ns=(2_000_000_000, 2_000_000_000))
            for relative in inputs:
                source = root / relative
                os.utime(source, ns=(4_000_000_000, 4_000_000_000))
                with self.subTest(input=relative):
                    with self.assertRaisesRegex(InspectionError, 'stale'):
                        load_artifact('dev.parameters.json')
                    if relative == 'params/dev.bicepparam':
                        self.assertEqual(load_artifact(), {})
                    else:
                        with self.assertRaisesRegex(InspectionError, 'stale'):
                            load_artifact()
                os.utime(source, ns=(2_000_000_000, 2_000_000_000))
            with self.assertRaisesRegex(InspectionError, 'Unsupported compiled artifact'):
                load_artifact('../other.json')

    def test_module_lookup_rejects_missing_duplicate_and_unresolved(self):
        deployment = {'type': 'Microsoft.Resources/deployments', 'name': 'network',
                      'properties': {'template': {'resources': []}}}
        self.assertEqual(module_template({'resources': [deployment]}, 'network'), {'resources': []})
        for resources in ([], [deployment, deployment],
                          [{'type': 'Microsoft.Resources/deployments', 'name': 'network',
                            'properties': {'templateLink': {'uri': 'unused'}}}],
                          [{'type': 'Microsoft.Resources/deployments', 'name': 'network',
                            'properties': {'template': []}}]):
            with self.subTest(resources=resources), self.assertRaises(InspectionError):
                module_template({'resources': resources}, 'network')


if __name__ == '__main__':
    unittest.main()
