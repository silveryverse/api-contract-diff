import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

class TestCLI(unittest.TestCase):
    def invoke(self, before, after):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / name for name in ('old.json', 'new.json')]
            for path, operations in zip(paths, (before, after)):
                path.write_text(json.dumps({'openapi': '3.1.0', 'paths': operations}))
            return subprocess.run([sys.executable, str(Path(__file__).with_name('contract_diff.py')), *map(str, paths)],
                                  capture_output=True, text=True)

    def test_breaking(self):
        before = {'/items': {'get': {'responses': {'200': {}}}, 'post': {}}, '/legacy': {'get': {}}}
        after = {'/items': {
            'parameters': [{'in': 'query', 'name': 'limit', 'required': True}],
            'get': {'responses': {'201': {}}},
            'post': {'requestBody': {'required': True}},
        }}
        run = self.invoke(before, after)
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn('GET /legacy: operation removed', run.stdout)
        self.assertIn('GET /items: success response 200 removed', run.stdout)
        self.assertIn('POST /items: request body is now required', run.stdout)
        self.assertIn('GET /items: query parameter limit is now required', run.stdout)

    def test_compatible(self):
        old = {'/': {'get': {'responses': {'200': {}}}}}
        new = {'/': {'get': {'responses': {'2XX': {}}}, 'delete': {}}}
        self.assertEqual(self.invoke(old, new).returncode, 0)

    def test_operation_overrides_path_parameter(self):
        before = {'/': {'get': {}}}
        required = {'in': 'query', 'name': 'q', 'required': True}
        after = {'/': {'parameters': [required], 'get': {'parameters': [{**required, 'required': False}]}}}
        self.assertEqual(self.invoke(before, after).returncode, 0)

    def test_bad_input(self):
        run = self.invoke(None, {})
        self.assertEqual(run.returncode, 2)
        self.assertIn('expected an OpenAPI 3 JSON object', run.stderr)

if __name__ == '__main__':
    unittest.main()
