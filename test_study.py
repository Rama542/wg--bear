import csv
import json
import tempfile
import unittest
from pathlib import Path
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import study
from tools.refresh import github

class Methods(unittest.TestCase):
    def test_missing_and_zero(self):
        self.assertIsNone(study.avg([-1,None]))
        self.assertEqual(study.avg([-1,0,None,4]),2)
        self.assertIsNone(study.pct(0,0))

    def test_paths_cycles_repeats(self):
        edges=[(0,1),(0,2),(1,3),(2,3),(2,3),(3,0),(3,4),(9,10)]
        self.assertEqual(study.distance(0,edges),{1:1,2:1,3:2,4:3})

    def test_scope_isolation(self):
        self.assertEqual(study.distance(0,[(0,1)]),{1:1})
        self.assertEqual(study.distance(0,[(1,2)]),{})

    def test_eligibility_and_union(self):
        scores=[7,6.99,5,4.99,None]
        versions=[(None,False)]*3+[(None,True),(None,False)]
        rows=[(0,{2:1,3:2,4:2}),(1,{3:1})]
        d=study.summarize('all',rows,versions,scores)
        self.assertEqual((d['eligible'],d['with_low'],d['with_osv'],d['with_either'],d['transitive_only']),(1,1,1,1,1))
        self.assertEqual(study.summarize('all',rows,versions,scores,depth=1)['with_either'],0)

    def test_weighting(self):
        cards=[dict(checks={'A':2}),dict(checks={'A':5}),dict(checks={'A':-1}),None]
        by_pkg,by_repo=study.check_rates('test',[0,0,1,2,3],cards)
        self.assertEqual((by_pkg['rate_pct'],by_repo['rate_pct']),(66.67,50))
        self.assertEqual(by_repo['unknown'],2)

    def test_platform_is_a_filter(self):
        rows=[{'name':'a','version':'1','os':['darwin'],'cpu':['arm64'],'optional':True},
              {'name':'a','version':'2','os':['linux']},{'name':'b','version':'1','dev':True}]
        self.assertEqual(study.groups(rows,'macOS arm64'),{'a':{'1'}})
        self.assertEqual(study.groups(rows,'Exclude dev and optional'),{'a':{'2'}})

    def test_source_names(self):
        self.assertEqual(github('git+https://github.com/vercel/next.js.git'),'vercel/next.js')
        self.assertEqual(github('git@github.com:TestOrg/Repo.git'),'TestOrg/Repo')
        self.assertIsNone(github('https://example.org/no/mapping'))

class Snapshot(unittest.TestCase):
    def test_input_integrity(self):
        study.verify()

    def test_lockfiles_and_sboms(self):
        personal,_=study.project_analysis(study.read(study.BASE/'data/projects.json'))
        self.assertEqual([r['syft_dependency_versions'] for r in personal['projects']],[115,149])
        self.assertEqual([(r['shared_names'],r['shared_version'],r['compiler_names']) for r in personal['scopes']],
                         [(39,19,8),(24,10,8),(17,10,1),(16,10,0)])
        self.assertEqual([r['scored_repos'] for r in personal['scopes']],[24,12,12,12])

    def test_reference_totals(self):
        x=study.read(study.BASE/'data/reference.json')
        self.assertEqual(len(x['versions']),1473)
        self.assertEqual(sum(r is not None for r,_ in x['versions']),1335)
        d,_,samples=study.cross_analysis(x)
        self.assertEqual(len(samples),108)
        self.assertEqual(d['coverage'][-1]['dependency_versions'],1363)
        self.assertEqual(d['sharing'][-1]['shared_versions'],193)
        self.assertEqual([r['with_either'] for r in d['results']],[5,8,3,16])
        for row in samples:
            self.assertEqual(row['with_either'],row['with_low']+row['with_osv']-row['with_both'])
            self.assertLessEqual(row['with_either']+row['unresolved_only'],row['has_dependencies'])

    def test_links_and_counts(self):
        with (study.BASE/'data/contributions.csv').open(encoding='utf8') as handle:
            rows=list(csv.DictReader(handle))
        self.assertEqual(len({r['url'] for r in rows}),27)
        self.assertEqual(Counter(r['state'] for r in rows),{'merged':22,'open':5})

    def test_exact_replay(self):
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(StringIO()):
            study.run(study.BASE/'data/projects.json',Path(temp))
            for file in Path(temp).iterdir():
                self.assertEqual(file.read_bytes(),(study.BASE/'results'/file.name).read_bytes())

if __name__=='__main__':
    unittest.main()
