"""Solve any benchmark case and export strict v2 solution JSON."""
import argparse,json
from pathlib import Path
from solver import solve

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('case',type=Path);p.add_argument('--output',type=Path,default=Path('solution.json'));p.add_argument('--metrics',type=Path);p.add_argument('--seed',type=int,default=42);p.add_argument('--population',type=int,default=32);p.add_argument('--generations',type=int,default=80);a=p.parse_args()
    r=solve(json.loads(a.case.read_text(encoding='utf-8-sig')),a.seed,max(4,a.population),max(1,a.generations));a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_text(json.dumps(r['solution'],indent=2),encoding='utf-8')
    if a.metrics:a.metrics.parent.mkdir(exist_ok=True,parents=True);a.metrics.write_text(json.dumps(r,indent=2),encoding='utf-8')
    m=r['metrics'];print(f"Complete: {m['complete']} | {m['distance_km']:.2f} km | {m['makespan_minutes']:.2f} min | {m['unmet_target']} unmet")
if __name__=='__main__':main()
