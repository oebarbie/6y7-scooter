"""Run the official suite with our explicit-path Greedy and GA. No external dependencies."""
import argparse,csv,json,concurrent.futures,statistics
from pathlib import Path
from solver import solve
ROOT=Path(__file__).parent
CASES=ROOT/'benchmarks_v2'/'cases'
FIELDS=['case_id','difficulty','period','seed','population','generations','complete','unmet_target','distance_km','makespan_minutes','greedy_distance_km','greedy_makespan_minutes','runtime_ms','replans','fallback','error']
def run_one(args):
    p,seed,pop,g=args; case=json.loads(p.read_text()); row={'case_id':case['id'],'difficulty':case['difficulty'],'period':case['period'],'seed':seed,'population':pop,'generations':g}
    try:
        r=solve(case,seed,pop,g); m=r['metrics']; b=r['baseline']; row.update({k:m[k] for k in ('complete','unmet_target','distance_km','makespan_minutes')},greedy_distance_km=b['distance_km'],greedy_makespan_minutes=b['makespan_minutes'],runtime_ms=r['runtime_ms'],replans=sum(x['reason']=='closure' for x in r['trace']),fallback=r['fallback'],error='')
    except Exception as e:row['error']=str(e)
    return row

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--all',action='store_true'); ap.add_argument('--per-group',type=int,default=4); ap.add_argument('--workers',type=int,default=4); ap.add_argument('--generations',type=int,default=80); ap.add_argument('--population',type=int,default=32); ap.add_argument('--seed',type=int,default=42); ap.add_argument('--output',type=Path,default=ROOT/'reports/benchmark.csv'); a=ap.parse_args()
    paths=sorted(CASES.glob('*.json'))
    if not a.all:
        paths=[p for p in paths if p.stem.startswith('edge_')]+[p for d in ('easy','medium','hard') for period in ('morning','daytime','evening','night') for p in sorted(CASES.glob(f'{d}_{period}_*.json'))[:a.per_group]]
    a.output.parent.mkdir(exist_ok=True,parents=True)
    with concurrent.futures.ProcessPoolExecutor(a.workers) as pool, a.output.open('w',newline='') as f:
        w=csv.DictWriter(f,FIELDS); w.writeheader(); rows=[]
        for row in pool.map(run_one,[(p,a.seed,a.population,a.generations) for p in paths],chunksize=2):
            rows.append(row); w.writerow(row); f.flush()
            if len(rows)%50==0:print(f'{len(rows)}/{len(paths)}',flush=True)
    good=[r for r in rows if r.get('complete') is True]; print(f'{len(good)}/{len(rows)} complete; {sum(bool(r.get("error")) for r in rows)} errors')
    for d in ('easy','medium','hard','edge'):
        group=[r for r in good if r['difficulty']==d]
        if group:
            b=sum(r['greedy_distance_km'] for r in group); v=sum(r['distance_km'] for r in group)
            print(d,len(group),round(b,2),round(v,2),round((1-v/b)*100,2) if b else 0, 'mean makespan',round(statistics.mean(r['makespan_minutes'] for r in group),2))
if __name__=='__main__':main()
