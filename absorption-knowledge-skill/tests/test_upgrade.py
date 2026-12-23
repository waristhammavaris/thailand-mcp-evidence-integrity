"""Regression cases for catalog validation and local analysis."""
import copy
import unittest
from test_audit import fixture, analyze


def sample():
    data = fixture()
    data['generated_at'] = '2026-01-03T00:00:00+00:00'
    return data


class ValidationTests(unittest.TestCase):
    def test_sealed_requires_time(self):
        d = sample()
        d['sealed'] = d['statistics']['sealed'] = True
        self.assertEqual(analyze(d)['status'], 'FAIL')

    def test_boolean_statistics(self):
        d = sample()
        d['statistics']['total_patterns'] = True
        self.assertEqual(analyze(d)['status'], 'FAIL')

    def test_invalid_generated_at(self):
        d = sample()
        d['generated_at'] = 'invalid'
        self.assertEqual(analyze(d)['status'], 'FAIL')

    def test_nested_statistics_type(self):
        d = sample()
        d['statistics']['categories']['python_function'] = True
        self.assertEqual(analyze(d)['status'], 'FAIL')

    def test_valid_seal_metadata(self):
        d = sample()
        d['sealed'] = d['statistics']['sealed'] = True
        d['seal_time'] = d['statistics']['seal_timestamp'] = d['generated_at']
        r = analyze(d)
        self.assertEqual(r['status'], 'PASS')
        self.assertFalse(r['seal']['cryptographically_verified'])

    def test_missing_generated_at(self):
        d = sample()
        del d['generated_at']
        self.assertEqual(analyze(d)['status'], 'FAIL')


class UpgradeTests(unittest.TestCase):
    def test_profile(self):
        from knowledge import profile
        p = profile(sample()['patterns'])
        self.assertEqual(p['cross_tab'], {'.py': {'python_function': 1}})
        self.assertEqual(p['frequency']['repeated'], 1)
        self.assertEqual(p['source_hash_groups']['distinct_hash_labels'], 1)
        self.assertEqual(p['record_types']['declarations'], 1)
        self.assertEqual(p['category_outside_native_extension'], {})

    def test_profile_provenance(self):
        from knowledge import profile
        rows = sample()['patterns']; row = dict(next(iter(rows.values())))
        row.update(pattern='other', category='js_function', file_hash='b'*16)
        rows['other'] = row
        p = profile(rows)
        self.assertEqual(p['source_hash_groups']['names_with_multiple_hash_labels'], 1)
        self.assertEqual(p['category_outside_native_extension'], {'js': 1})

    def test_search(self):
        from knowledge import search
        self.assertEqual(search(sample()['patterns'], 'DEF F')[0]['pattern'], 'def f():')
        self.assertEqual(search(sample()['patterns'], 'missing'), [])
        with self.assertRaises(ValueError):
            search(sample()['patterns'], '')

    def test_lexical_groups(self):
        from knowledge import lexical_groups
        rows = sample()['patterns']; row = dict(next(iter(rows.values())))
        row['pattern'] = 'def  f():'; rows[row['pattern']] = row
        self.assertEqual(lexical_groups(rows)['groups'], 1)
        self.assertEqual(len(rows), 2)

    def test_ast(self):
        from knowledge import inspect_python
        r = inspect_python('def f(x: int) -> int:\n    return x\n')
        self.assertEqual(r['functions'], 1)
        self.assertEqual(r['classes'], 0)
        self.assertEqual(inspect_python('def f(:')['status'], 'SYNTAX_ERROR')

    def test_language(self):
        from knowledge import language_hint
        self.assertEqual(language_hint('x.rs'), 'Rust')
        self.assertEqual(language_hint('x.md'), 'Markdown')
        self.assertEqual(language_hint('x.abc'), 'Unclassified')

    def test_retrieval(self):
        from knowledge import retrieve
        r = retrieve(sample()['patterns'], 'def f')
        self.assertEqual(r['method'], 'literal catalog retrieval')
        self.assertEqual(r['matches'][0]['source_file'], 'a.py')

    def test_discovery(self):
        from knowledge import discover
        rows = sample()['patterns']; row = dict(next(iter(rows.values())))
        row['pattern'] = 'def test_summary():'; rows[row['pattern']] = row
        r = discover(rows)
        self.assertGreaterEqual(r['testing'], 1)

    def test_index_delta(self):
        from knowledge import CatalogIndex
        rows = sample()['patterns']; idx = CatalogIndex(rows)
        other = copy.deepcopy(rows); other['def f():']['count'] = 4
        idx.update(other)
        self.assertEqual(idx.lookup('def f():')['count'], 4)
        self.assertEqual(rows['def f():']['count'], 3)
        idx.update({}); self.assertIsNone(idx.lookup('def f():'))

    def test_conflicts(self):
        from knowledge import conflict_summary
        rows = sample()['patterns']; row = dict(next(iter(rows.values())))
        row.update(pattern='def  f():', category='code_comment')
        rows[row['pattern']] = row
        self.assertEqual(conflict_summary(rows)['lexical_groups_with_multiple_categories'], 1)

    def test_version(self):
        from knowledge import version_report
        a = sample(); b = copy.deepcopy(a); b['version'] = 'next'
        r = version_report(a, b, 'a'*64, 'b'*64)
        self.assertEqual(r['before']['version'], '2.0-OMNI')
        self.assertEqual(r['after']['version'], 'next')
        self.assertEqual(r['records']['unchanged'], 1)


if __name__ == '__main__':
    unittest.main()
