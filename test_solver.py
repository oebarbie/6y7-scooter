import json,unittest,random
from pathlib import Path
from solver import Graph,Optimizer,solve,simulate
from benchmarks_v2.benchmark import evaluate,RoadGraph
CASES=Path(__file__).parent/'benchmarks_v2'/'cases'
def case(n):return json.loads((CASES/(n+'.json')).read_text())
class SolverTests(unittest.TestCase):
    def test_control_closure(self):
        c=case('edge_closure_detour');r=solve(c)
        self.assertTrue(r['metrics']['complete']);self.assertAlmostEqual(r['metrics']['distance_km'],4.9);self.assertAlmostEqual(r['metrics']['makespan_minutes'],8)
        self.assertTrue(any(x['reason']=='closure' and x['minute']==1 for x in r['trace']))
        for route in r['solution']['routes']:
            for stop in route['stops']:self.assertIn('edge_ids',stop)
        self.assertTrue(evaluate(c,r['solution'])['complete'])
    def test_a_star_matches_reference_time(self):
        for n in ('edge_closure_detour','easy_daytime_s11','medium_morning_s11'):
            c=case(n);g=Graph(c);ref=RoadGraph(c);ids=[n['id'] for n in c['nodes']];closed=frozenset(c['events'][0]['edge_ids']) if c['events'] else frozenset();g.close(closed)
            for a in ids[:4]:
                for b in ids[-4:]:
                    p,q=g.path(a,b),ref.path(a,b,closed)
                    self.assertEqual(p is None,q is None)
                    if p:self.assertAlmostEqual(p[1],q[1])
    def test_genetic_invariants(self):
        o=Optimizer(case('hard_morning_s11'));g=o.greedy();ids=list(range(len(o.jobs)));other=o.mutate(g)
        for _ in range(100):
            child=o.mutate(o.crossover(g,other));self.assertEqual(sorted(j for route in child for j in route),ids);self.assertTrue(all(0<q<=10 for a,b,q in o.jobs));other=child
    def test_replay_preserves_past(self):
        c=case('edge_closure_detour');c['events']=[];r=solve(c);after=dict(c,events=[{'at_minute':1,'edge_ids':['X_D','D_X']}]);sol,met,trace=simulate(after,r['initial_plan']);self.assertTrue(met['complete']);self.assertTrue(any(x['reason']=='closure' for x in trace));self.assertAlmostEqual(met['makespan_minutes'],8)
        for old,new in zip(r['metrics']['routes'],met['routes']):
            self.assertEqual([x for x in old['traversals'] if x['depart_minute']<1],[x for x in new['traversals'] if x['depart_minute']<1])
    def test_all_controls(self):
        for p in sorted(CASES.glob('edge_*.json')):
            with self.subTest(case=p.stem):self.assertTrue(solve(json.loads(p.read_text()))['metrics']['complete'])
if __name__=='__main__':unittest.main()
