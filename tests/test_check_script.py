"""Check the runner's source and execute isolated failure paths with stub tools."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CheckScriptTests(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / 'scripts/check.sh').read_text(encoding='utf-8')

    def test_fail_fast_and_repository_anchor(self):
        self.assertTrue(self.source.startswith('#!/usr/bin/env bash\nset -Eeuo pipefail\n'))
        self.assertIn('"${BASH_SOURCE[0]}"', self.source)
        self.assertIn('dirname --', self.source)
        self.assertIn('cd -- "$repo_root"', self.source)
        self.assertIn("trap 'status=$?;", self.source)
        self.assertIn('exit "$status"', self.source)

    def test_tool_preflight_has_setup_advice(self):
        for text in ('command -v bicep', 'command -v python', 'sys.version_info >= (3, 12)',
                     'Install standalone Bicep CLI', 'Install Python 3.12', 'exit 1'):
            with self.subTest(text=text):
                self.assertIn(text, self.source)

    def test_exact_order_and_stale_artifact_removal(self):
        commands = (
            'mkdir -p -- build',
            'rm -f -- build/main.json build/dev.parameters.json',
            'bicep lint infra/main.bicep',
            'bicep build infra/main.bicep --outfile build/main.json',
            'bicep build-params params/dev.bicepparam --outfile build/dev.parameters.json',
            'python -m unittest discover -s tests -v',
        )
        lines = self.source.splitlines()
        positions = [lines.index(command) for command in commands]
        self.assertEqual(positions, sorted(positions))
        for command in commands:
            self.assertEqual(lines.count(command), 1)

    def test_no_cloud_operations_or_failure_suppression(self):
        self.assertNotRegex(self.source, r'(?im)^\s*(?:az|curl|wget)\b')
        self.assertNotRegex(self.source, r'(?i)\bbicep\s+(?:publish|format)\b|\bwhat-if\b|\baz\s+(?:login|deployment)\b')
        self.assertNotRegex(self.source, r'\|\|\s*(?:true|:)\b|continue-on-error')
        self.assertNotIn('unittest.main', self.source)


class CheckScriptExecutionTests(unittest.TestCase):
    def run_script(self, failure='', version='0.37.4'):
        """Run the actual script in a disposable checkout; never recurse into unittest."""
        with tempfile.TemporaryDirectory(prefix='blueprint runner ') as directory:
            root = Path(directory)
            for folder in ('scripts', 'bin', 'build', 'elsewhere'):
                (root / folder).mkdir()
            shutil.copyfile(ROOT / 'scripts/check.sh', root / 'scripts/check.sh')
            for name in ('main.json', 'dev.parameters.json'):
                (root / 'build' / name).write_text('stale', encoding='utf-8')
            stub = '''#!/usr/bin/env bash
set -eu
tool="${0##*/}"
stage="$tool:$1"
printf '%s\\n' "$stage" >> "$CHECK_CALLS"
if [[ "$stage" == "$CHECK_FAIL" ]]; then exit 17; fi
if [[ "$stage" == 'bicep:--version' ]]; then
  printf 'Bicep CLI version %s (fixture)\\n' "$CHECK_VERSION"
fi
if [[ "$stage" == 'bicep:build' || "$stage" == 'bicep:build-params' ]]; then
  [[ ! -e build/main.json || "$(cat build/main.json)" != stale ]]
  [[ ! -e build/dev.parameters.json ]]
  printf '{}\\n' > "${@: -1}"
fi
'''
            for name in ('bicep', 'python'):
                tool = root / 'bin' / name
                tool.write_text(stub, encoding='utf-8', newline='\n')
                tool.chmod(0o755)
            calls = root / 'calls.log'
            environment = dict(os.environ, PATH=str(root / 'bin') + os.pathsep + os.environ['PATH'],
                               CHECK_CALLS=str(calls), CHECK_FAIL=failure, CHECK_VERSION=version)
            result = subprocess.run(['bash', str(root / 'scripts/check.sh')], cwd=root / 'elsewhere',
                                    env=environment, capture_output=True, text=True, timeout=15)
            return result, calls.read_text(encoding='utf-8').splitlines()

    def test_success_clears_stale_outputs_and_anchors_paths(self):
        result, calls = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ['bicep:--version', 'python:-c', 'bicep:lint',
                                 'bicep:build', 'bicep:build-params', 'python:-m'])

    def test_each_failure_stops_later_stages(self):
        stages = ['bicep:--version', 'python:-c', 'bicep:lint',
                  'bicep:build', 'bicep:build-params', 'python:-m']
        for index, stage in enumerate(stages):
            with self.subTest(stage=stage):
                result, calls = self.run_script(failure=stage)
                self.assertEqual(result.returncode, 1 if stage == 'python:-c' else 17, result.stderr)
                self.assertEqual(calls, stages[:index + 1])

    def test_wrong_compiler_is_rejected_before_builds(self):
        for version in ('0.37.40', '0.37.3', '0.38.0'):
            with self.subTest(version=version):
                result, calls = self.run_script(version=version)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('0.37.4 is required', result.stderr)
                self.assertEqual(calls, ['bicep:--version'])


if __name__ == '__main__':
    unittest.main()
