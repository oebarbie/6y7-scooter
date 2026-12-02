# KROKANT. / Smart Scooter Rebalancing
Intro to AI, Innopolis University · Hackathon prototype · December 2026

A local, dependency-free web application for the benchmark v2 scooter-sharing problem. The visual design is a cold urban paper collage: a minimal white explanation panel, dark map, paper-cut vans, a live road-closure overlay, and a compact final comparison.

## Quick start

**Requires Python 3.10+ and a modern browser. No npm, pip, API key, external server or internet connection is needed.**

```bash
python server.py
# Open http://127.0.0.1:8000 in your browser.
```

Windows: double-click `start.bat` (or use `py -3 server.py`). If the first browser tab opens before the server starts, refresh it. Linux/macOS: `./start.sh`. To use another port: `python server.py --port 8080`.

1. Select an official scenario or import an unmodified v2 JSON file. The default control, `edge_closure_detour`, is ideal for the live defense.
2. Optionally adjust seed, population, or generations; click RUN SIMULATION.
3. Watch Greedy, Genetic Search, A* and fleet execution. During execution, click **Block road**, then click an open road. Pause/speed controls are optional. A new closure creates a custom scenario, not an official benchmark result.
4. Export the solution JSON and metrics from the results screen. The route sheet lists each stop, pickup/drop count, load, arrival and actual roads. The metrics JSON includes individual traversals and real search traces.

## CLI and verification

```bash
python cli.py benchmarks_v2/cases/edge_closure_detour.json --output solution.json --metrics metrics.json
python benchmarks_v2/benchmark.py evaluate benchmarks_v2/cases/edge_closure_detour.json solution.json
python -m unittest -v test_solver
python -m unittest discover -s benchmarks_v2 -p 'test_*.py' -v
python run_benchmarks.py --all --output reports/benchmark_all.csv
python tune.py
```

`benchmark.py` is the original evaluator by the benchmark authors, preserved without algorithm changes. `run_benchmarks.py` defaults to a stratified subset (first four lexicographic cases in each difficulty/period plus all nine controls); `--all` runs all 1,000. `--workers 1` is available for machines with limited CPU. The bundled original archive includes the manifest, original cases, evaluator, references and baseline results. Both comparison configurations submit explicit `edge_ids`, even when empty. No hidden evaluator routing is used. A run's output must be exactly `{ "routes": [...] }`; the metrics file is separate.

## Methodology and course links

- **Greedy:** calculate each station's surplus `available - target`. Visit deficit stations in descending deficit order. Consider every available surplus and van, choose the minimum estimated finish time, then distance per scooter as a tie-breaker. Assign an indivisible pickup-delivery job of up to ten scooters; update supply, demand and projected van position. This is a separate implementation of the published baseline rule, using our A* rather than the evaluator's router. Its aggregate distance can differ from the published automatic-routing baseline (15/1,000 cases), hence the explicit-path comparison.
- **Genetic Algorithm (Weeks 9–10):** indirect chromosome: one ordered list of job IDs per van. Each job is a `(source, destination, quantity)` triple. The decoder expands each into pickup then drop; vans start and end empty, and each load is <= 10. All IDs appear exactly once. The GA changes job allocation and visit order; it does not change the original source/destination pairings or quantities. This is a deliberate simplification. Capacity, stock conservation, duplicate/missing job IDs, final load and unmet demand are checked in fitness and independently by the evaluator. Charging is automatic in official scenarios, so no artificial charging penalty is added.
- **Fitness:** minimize `D + 10000*(P + L) + 0.00001*T`, where D is estimated total km on fastest paths, P is violation count, L is makespan lateness (minutes), T is estimated makespan. A* computes a cached pairwise cost matrix on the initially open network. The penalty is a heuristic; the official evaluator enforces hard constraints. Elitism retains two best individuals. Tournament size 3 (moderate selection pressure for population 32); crossover 0.85, mutation 0.45. Crossover preserves one parent's entire route, then inserts remaining IDs in the second parent's order without duplication. Swap and relocate mutations operate on whole jobs to preserve feasibility. One-third of initial population is shuffled independently. Defaults: 32 individuals, 80 generations, seed 42. A fixed generation budget bounds runtime; no convergence/global-optimum guarantee.
- **A* (Week 6):** `f(n)=g(n)+h(n)` where g is current period travel time. With coordinates, `h=Euclidean distance / max observed coordinate speed` (upper bound inferred from all edges). Without coordinates, h is the reverse shortest-time lower bound using the minimum travel weight of every edge across periods. Distance breaks equal travel-time costs. Closed edges are skipped. The matrix/cache is rebuilt when graph state changes. Traffic weights are read verbatim from the selected period, not fabricated or multiplied a second time.
- **Online simulation:** the optimizer does not see future closures; a priority queue delivers events in chronological order, before new edge entries at the same time. Vans drive concurrently. A van already on a closing edge may finish it. If the remaining route intersects a closure, A* recomputes from the current node or end of the edge in progress, with the remaining traversal time included in the visual g/f values. Completed traversals and stop operations are not erased. The demo displays the actual expanded nodes and computation latency. The user-injected closure endpoint replays the same committed plan with the new event at the current simulated time; earlier traversals remain identical. This is deterministic event replay, not a persistent streaming backend. If the graph becomes disconnected and a route cannot be completed, the custom event is rejected with a clear error; automatic global reassignment of outstanding jobs is not implemented. Official scenarios preserve connectivity.
- **Selection:** the GA commits to its best initially estimated plan before closure events are revealed. Greedy is retained through elitism during planning; the final plan is not selected using future execution results. Both methods execute with the same online A* and are independently evaluated.

### Measured results (seed 42, population 32, 80 generations)

| Difficulty | Cases | Greedy mean km | Selected mean km | Distance reduction | Greedy mean min | Selected mean min |
|---|---:|---:|---:|---:|---:|---:|
| Easy | 331 | 18.39 | 15.90 | 13.52% | 24.99 | 23.71 |
| Medium | 330 | 71.80 | 58.91 | 17.96% | 61.83 | 58.35 |
| Hard | 330 | 216.46 | 182.91 | 15.50% | 112.10 | 119.51 |
| Controls | 9 | 2.96 | 2.96 | 0.00% | 5.33 | 5.33 |

All 1,000 complete; no evaluator errors. Total distance 101,241.45 km -> 85,090.22 km (15.95% less), 957 strictly improved, 29 tied within 1e-6 km, 14 worsened. Mean makespan 65.71 -> 66.59 minutes. 102 actual online closure replans. These are aggregate metrics across independent test scenarios, not a single city's daily operating figures. `reports/benchmark_all.csv` contains the exact rows; `reports/tuning.csv` records the separate three-case/three-seed budget experiment. In the tuning sample, 40 vs 80 vs 160 generations gave hard-case mean distance 203.03 / 189.74 / 182.22 km; medium 59.64 / 58.48 / 57.69; easy 13.97 for all. 80 is a latency-quality compromise, not a proven saturation point. Timings depend on the machine.

### Extra functionality and limitations

Implemented: visual lightbulb after successful replanning; real-time user-injected closures; fuel cost estimate `9 L/100 km × 65 RUB/L = 5.85 RUB/km`; convergence plot and explicit route export. Fuel is a scenario-level estimate. The benchmark supplies no charging prices, rental income, daily sequence of linked scenarios, demand history, stadium event model or road condition data. Full-day costs/revenue, holidays, event demand and pothole penalties are not implemented in the official comparison. Do not invent these figures. Each scenario is a single weekday time slot, with a deadline before the next period; running the four periods as one continuous day is future work. The UI can display any official period independently.

Remaining limitations: no global optimum guarantee; fixed Greedy job pairings restrict consolidation and search space; GA hyperparameter sensitivity and stochastic outcomes; snapshot time costs and planning/replay separation; no global reassignment for disconnected roads; fastest-time path may be longer in km; no brute-force baseline at full scale. To improve: unit-flow chromosome or split pickups, global online reoptimization for unstarted jobs, incremental A*, multi-objective optimization, traffic/demand forecasts. Use exact brute force only for tiny feasible instances if required.

## Repository structure

- `solver.py`: Graph/A*, Greedy, genetic search, online event simulation, evaluator verification.
- `server.py`, `cli.py`, `start.bat`, `start.sh`: local server and CLI entry points.
- `web/`: HTML, CSS, JS and image assets (no external dependencies).
- `benchmarks_v2/`: original shared benchmark dataset and evaluator, credit to the benchmark team.
- `run_benchmarks.py`, `tune.py`, `test_solver.py`: reproducible experiments and tests.
- `reports/`: actual metrics, sample JSON, UI screenshots, demo video, test records.
- `defense/`: presentation draft and five-speaker script. Replace placeholders with actual team members, contribution details and GitLab URL before submission. The original course requires `TeamName.PDF` uploaded to Moodle and a GitLab link (private before deadline, public afterwards). The PDF is a static export; use the local site or accompanying MP4 for live demo.

This prototype uses the shared benchmark as supplied. Generated van/city artwork is adapted from the team's requested visual reference, not a real map. No external API or LLM is required at runtime. Review and understand the implementation before presenting it; the course permits LLM assistance but expects understanding of the submitted code.
