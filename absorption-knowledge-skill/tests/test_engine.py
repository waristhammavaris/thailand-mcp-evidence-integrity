"""Exercise the executable entry points against temporary catalog fixtures."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_upgrade import sample

ENGINE = Path(__file__).resolve().parents[1] / 'scripts' / 'engine.py'


class EngineTests(unittest.TestCase):
    def run_engine(self, *args):
        return subprocess.run([sys.executable, str(ENGINE), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def test_cli_profile_search_compare_delta(self):
        with tempfile.TemporaryDirectory() as temp:
            a = Path(temp) / 'a.json'
            b = Path(temp) / 'b.json'
            d = sample(); a.write_text(json.dumps(d))
            d['patterns']['def f():']['count'] = 4
            d['statistics']['total_occurrences'] = 4
            b.write_text(json.dumps(d))
            for mode, args, field in [('profile', [a], 'profile'),
                                      ('search', [a, 'def f'], 'retrieval'),
                                      ('compare', [a, b], 'version_report'),
                                      ('index-delta', [a, b], 'index_delta')]:
                with self.subTest(mode=mode):
                    r = self.run_engine(mode, *args)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertIn(field, json.loads(r.stdout))

    def test_cli_rejects_invalid_catalog(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'invalid.json'
            d = sample(); d['generated_at'] = 'invalid'
            p.write_text(json.dumps(d))
            self.assertEqual(self.run_engine('profile', p).returncode, 1)

    def test_ast_does_not_execute(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'source.py'
            p.write_text('raise RuntimeError("do not run")\n')
            r = self.run_engine('python-ast', p)
            self.assertEqual(r.returncode, 0)
            self.assertFalse(json.loads(r.stdout)['executed'])


if __name__ == '__main__':
    unittest.main()
