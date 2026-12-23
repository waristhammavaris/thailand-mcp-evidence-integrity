import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from audit import analyze, load, compare


def fixture():
    row = {'pattern':'def f():','category':'python_function','source_file':'a.py','first_seen':'2026-01-01T00:00:00+00:00','last_seen':'2026-01-02T00:00:00+00:00','count':3,'file_hash':'a'*16}
    return {'version':'2.0-OMNI','generated_at':'2026-01-03T00:00:00+00:00','sealed':False,'seal_time':None,'patterns':{'def f():':row},'statistics':{'total_patterns':1,'total_occurrences':3,'categories':{'python_function':1},'sealed':False,'seal_timestamp':None}}

class AuditTests(unittest.TestCase):
    def test_summary(self):
        r=analyze(fixture()); self.assertEqual(r['status'],'PASS'); self.assertEqual(r['patterns'],1); self.assertEqual(r['occurrences'],3)
    def test_category(self): self.assertEqual(analyze(fixture())['categories'],{'python_function':1})
    def test_sources(self): self.assertEqual(analyze(fixture())['source_names'],1)
    def test_extension(self): self.assertEqual(analyze(fixture())['extensions'],{'.py':1})
    def test_unsealed(self): self.assertFalse(analyze(fixture())['seal']['claimed_sealed']); self.assertFalse(analyze(fixture())['seal']['cryptographically_verified'])
    def test_key_mismatch(self):
        d=fixture(); d['patterns']['def f():']['pattern']='other'; self.assertEqual(analyze(d)['status'],'FAIL')
    def test_count(self):
        d=fixture(); d['patterns']['def f():']['count']=False; self.assertEqual(analyze(d)['status'],'FAIL')
    def test_time(self):
        d=fixture(); d['patterns']['def f():']['first_seen']='2027-01-01T00:00:00+00:00'; self.assertEqual(analyze(d)['status'],'FAIL')
    def test_hash(self):
        d=fixture(); d['patterns']['def f():']['file_hash']='invalid'; self.assertEqual(analyze(d)['status'],'FAIL')
    def test_statistics(self):
        d=fixture(); d['statistics']['total_patterns']=2; self.assertEqual(analyze(d)['status'],'FAIL')
    def test_file(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x.json'; b=json.dumps(fixture()).encode(); p.write_bytes(b); d,h=load(p); self.assertEqual(h,hashlib.sha256(b).hexdigest()); self.assertEqual(d,fixture()); self.assertEqual(p.read_bytes(),b)
    def test_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x.json'; p.write_text('{"x":1,"x":2}'); self.assertRaises(ValueError,load,p)
    def test_diff(self):
        a=fixture(); b=copy.deepcopy(a); b['patterns']['def f():']['count']=4; self.assertEqual(compare(a,b),{'added':0,'removed':0,'changed':1,'unchanged':0})
    def test_inert(self):
        d=fixture(); r=d['patterns'].pop('def f():'); r['pattern']='raise RuntimeError()'; d['patterns'][r['pattern']]=r; self.assertEqual(analyze(d)['status'],'PASS')
    def test_malformed(self):
        d=fixture(); d['patterns']['def f():']=None; self.assertEqual(analyze(d)['status'],'FAIL')
    def test_provenance(self): self.assertEqual(analyze(fixture())['source_hash_lengths'],{'16':1})
if __name__=='__main__': unittest.main()
