"""Regression tests for the independently authored, offline routing corpus."""
from pathlib import Path
import importlib.util
import json
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('routing_corpus', ROOT / 'scripts' / 'routing_corpus.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class RoutingCorpusTests(unittest.TestCase):
    def test_positive_and_neutral_targets(self):
        rows = {'catalog_id': 'all', 'queries': [
            {'query_id': 'a1', 'text': 'Run a test', 'kind': 'implicit', 'expected_skill': 'alpha', 'acceptable_skills': ['foundation']},
            {'query_id': 'a2', 'text': 'A different test', 'kind': 'contextual', 'expected_skill': 'alpha'},
            {'query_id': 'b1', 'text': 'Choose carefully', 'kind': 'implicit', 'expected_skill': 'foundation'},
            {'query_id': 'b2', 'text': 'Review alternatives', 'kind': 'contextual', 'expected_skill': 'foundation'},
            {'query_id': 'n1', 'text': 'Tell a joke', 'kind': 'out_of_scope', 'expected_skill': None, 'acceptable_skills': ['foundation']}]}
        self.assertEqual(MODULE.validate(rows, {'alpha', 'foundation'}), {'alpha': 2, 'foundation': 2})
        for change in ({'query_id':'a2'}, {'expected_skill':'missing'}, {'acceptable_skills':['alpha']}, {'text':'alpha do it'}):
            with self.subTest(change=change):
                bad=json.loads(json.dumps(rows)); bad['queries'][0].update(change)
                with self.assertRaises(ValueError): MODULE.validate(bad, {'alpha','foundation'})
        bad=json.loads(json.dumps(rows));bad['queries'].pop(1)
        with self.assertRaises(ValueError): MODULE.validate(bad, {'alpha','foundation'})

    def test_catalog_discovery_and_duplicate_text(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'one').mkdir();(root/'one'/'SKILL.md').write_text('---\nname: one\ndescription: Sample\n---\n',encoding='utf-8');(root/'empty').mkdir()
            self.assertEqual(MODULE.skill_names(root), {'one'})
        rows={'catalog_id':'all','queries':[{'query_id':'x','text':'same text','kind':'implicit','expected_skill':'one'}, {'query_id':'y','text':'same text','kind':'implicit','expected_skill':'one'}, {'query_id':'n','text':'unrelated','kind':'out_of_scope','expected_skill':None}]}
        with self.assertRaises(ValueError): MODULE.validate(rows, {'one'})

    def test_real_catalog_coverage(self):
        if not (ROOT/'skills').is_dir():
            self.skipTest('Canonical source tree not present in isolated test fixture')
        rows=json.loads((ROOT/'tests'/'fixtures'/'skill-routing-queries.json').read_text(encoding='utf-8'))
        coverage=MODULE.validate(rows,MODULE.skill_names(ROOT/'skills'))
        self.assertGreaterEqual(min(coverage.values()), 2)

if __name__=='__main__': unittest.main()
