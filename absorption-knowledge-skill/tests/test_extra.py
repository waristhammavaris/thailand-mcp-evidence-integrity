"""Additional boundary and command-line regression tests."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_audit import fixture
from audit import load, analyze
from knowledge import CatalogIndex, retrieve, inspect_python, version_report


class ExtraTests(unittest.TestCase):
    def test_nonfinite_json(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'bad.json'
            p.write_text('{"patterns": {}, "x": NaN}')
            with self.assertRaises(ValueError):
                load(p)

    def test_naive_timestamp(self):
        d = fixture(); d['generated_at'] = '2026-01-03T00:00:00'
        self.assertEqual(analyze(d)['status'], 'FAIL')

    def test_index_added_removed(self):
        rows = fixture()['patterns']; idx = CatalogIndex(rows)
        other = {'def g():': dict(next(iter(rows.values())), pattern='def g():')}
        self.assertEqual(idx.update(other), {'added': 1, 'removed': 1, 'changed': 0})
        self.assertIsNone(idx.lookup('def f():'))
        self.assertEqual(idx.lookup('def g():')['pattern'], 'def g():')
        result = idx.lookup('def g():'); result['count'] = 999
        self.assertEqual(idx.lookup('def g():')['count'], 3)

    def test_ast_inert(self):
        self.assertFalse(inspect_python('raise RuntimeError("must not execute")')['executed'])

    def test_comparison_added_removed(self):
        a = fixture(); b = copy.deepcopy(a)
        row = b['patterns'].pop('def f():'); row['pattern'] = 'def g():'
        b['patterns']['def g():'] = row
        r = version_report(a, b, 'a'*64, 'b'*64)
        self.assertEqual(r['records'], {'added': 1, 'removed': 1, 'changed': 0, 'unchanged': 0})
        self.assertFalse(r['merged'])

    def test_cli_profile_search(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'sample.json'; p.write_text(json.dumps(fixture()))
            script = Path(__file__).resolve().parents[1] / 'scripts' / 'catalog.py'
            proc = subprocess.run([sys.executable, str(script), str(p), '--query', 'def f'], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            r = json.loads(proc.stdout)
            self.assertEqual(r['audit']['status'], 'PASS')
            self.assertEqual(r['retrieval']['matches'][0]['pattern'], 'def f():')
            self.assertEqual(r['source_required'], ['C23', 'C24', 'C25'])
            self.assertEqual(json.loads(p.read_text()), fixture())

    def test_cli_reject_invalid(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'sample.json'; d = fixture(); d['generated_at'] = 'bad'; p.write_text(json.dumps(d))
            script = Path(__file__).resolve().parents[1] / 'scripts' / 'catalog.py'
            proc = subprocess.run([sys.executable, str(script), str(p)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertNotIn('profile', json.loads(proc.stdout))
