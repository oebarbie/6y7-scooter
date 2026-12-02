"""Small reproducible generation-budget experiment. Not a proof of convergence."""
from pathlib import Path
from solver import solve
import csv,json,statistics
P=Path(__file__).parent
names=['easy_daytime_s11','medium_morning_s11','hard_evening_s11']
rows=[]
for name in names:
    c=json.loads((P/'benchmarks_v2/cases'/f'{name}.json').read_text())
    for gen in (40,80,160):
        for seed in (42,43,44):
            r=solve(c,seed,32,gen);rows.append(dict(case=name,generations=gen,seed=seed,distance_km=r['metrics']['distance_km'],makespan_minutes=r['metrics']['makespan_minutes'],runtime_ms=r['runtime_ms'],complete=r['metrics']['complete'],fallback=r['fallback']))
with (P/'reports/tuning.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for name in names:
    for gen in (40,80,160):
        rs=[x for x in rows if x['case']==name and x['generations']==gen];print(name,gen,'mean km',round(statistics.mean(x['distance_km'] for x in rs),2),'mean ms',round(statistics.mean(x['runtime_ms'] for x in rs),1))
