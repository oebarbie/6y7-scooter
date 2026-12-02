"""Capacity-safe genetic search and online A* for benchmark v2 (standard library)."""
from collections import defaultdict
from functools import lru_cache
from heapq import heappop, heappush
import math, random, time
from benchmarks_v2.benchmark import validate_case, evaluate

class Graph:
    def __init__(self, case):
        self.edges={e['id']:e for e in case['edges']}; self.out=defaultdict(list)
        self.period=case['period']; self.closed=frozenset()
        self.xy={n['id']:(n.get('x_km'),n.get('y_km')) for n in case['nodes']}
        for e in self.edges.values(): self.out[e['from']].append(e)
        # Bound coordinate speed by actual edge travel times, not nominal speed.
        self.speed=max((self.euclid(e['from'],e['to'])/self.minutes(e) for e in self.edges.values()),default=0)
        self.cache={}; self.bounds={}; self.coordinates=all(None not in p for p in self.xy.values())
    def euclid(self,a,b):
        p,q=self.xy[a],self.xy[b]
        return math.dist(p,q) if None not in p+q else 0
    def minutes(self,e): return e['travel_minutes'][self.period]
    def close(self,ids): self.closed=self.closed.union(ids); self.cache.clear()
    def lower_bounds(self,target):
        """Reverse free-flow shortest times; valid lower bound even after closures."""
        if target in self.bounds:return self.bounds[target]
        incoming=defaultdict(list)
        for e in self.edges.values():incoming[e['to']].append(e)
        q=[(0.,target)]; best={target:0.}
        while q:
            d,n=heappop(q)
            if d!=best[n]:continue
            for e in incoming[n]:
                v=e['from']; c=d+min(e['travel_minutes'].values())
                if c<best.get(v,math.inf):best[v]=c; heappush(q,(c,v))
        self.bounds[target]=best
        return best
    def path(self,source,target,trace=False):
        key=(source,target)
        if not trace and key in self.cache: return self.cache[key]
        h=(lambda n:self.euclid(n,target)/self.speed) if self.speed and self.coordinates else (lambda n:self.lower_bounds(target).get(n,0.))
        queue=[(h(source),0.,0.,source,())]; best={source:(0.,0.)}; expanded=[]
        while queue:
            _,g,d,n,path=heappop(queue)
            if best[n]!=(g,d): continue
            if trace: expanded.append({'node':n,'g':g,'h':h(n),'f':g+h(n)})
            if n==target:
                result=(path,g,d); self.cache[key]=result
                return (result,expanded) if trace else result
            for e in self.out[n]:
                if e['id'] in self.closed: continue
                v=e['to']; cost=(g+self.minutes(e),d+e['distance_km'])
                if cost<best.get(v,(math.inf,math.inf)):
                    best[v]=cost; heappush(queue,(cost[0]+h(v),*cost,v,path+(e['id'],)))
        return (None,expanded) if trace else None

class Optimizer:
    """Indirect chromosome: ordered pickup/delivery jobs per truck. Each job <= capacity.
    Decode always unloads before next pickup. Fixed pairings limit search space.
    """
    def __init__(self,case,seed=42):
        self.case=case; self.graph=Graph(case); self.rng=random.Random(seed)
        self.stations={s['id']:s for s in case['stations']}; self.trucks=case['trucks']; self.jobs=[]
        self.deadline=case['deadline_minutes']; self.mat={}
        nodes={s['node_id'] for s in self.stations.values()}|{t['start_node_id'] for t in self.trucks}
        for a in nodes:
            for b in nodes: self.mat[a,b]=self.graph.path(a,b)
    def node(self,s): return self.stations[s]['node_id']
    def cost(self,a,b):
        p=self.mat[a,b]; return (p[1],p[2]) if p else (1e8,1e8)
    def greedy(self):
        balance={s['id']:s['available']-s['target'] for s in self.stations.values()}
        pos=[t['start_node_id'] for t in self.trucks]; times=[0.]*len(pos); routes=[[] for _ in pos]
        for dst in sorted(balance,key=lambda x:(balance[x],x)):
            while balance[dst]<0:
                candidates=[]
                for src in balance:
                    if balance[src]<=0: continue
                    q=min(balance[src],-balance[dst],10); b=self.cost(self.node(src),self.node(dst))
                    for i,p in enumerate(pos):
                        a=self.cost(p,self.node(src)); candidates.append((times[i]+a[0]+b[0],(a[1]+b[1])/q,i,src,q))
                if not candidates: raise ValueError('Unbalanced supply')
                finish,_,i,src,q=min(candidates); routes[i].append(len(self.jobs)); self.jobs.append((src,dst,q))
                times[i]=finish; pos[i]=self.node(dst); balance[src]-=q; balance[dst]+=q
        return routes
    def fitness(self,routes):
        distance=0.; times=[]; violations=0; seen=[]; balance={s['id']:s['available']-s['target'] for s in self.stations.values()}
        for i,route in enumerate(routes):
            pos=self.trucks[i]['start_node_id']; elapsed=0.; load=0
            for j in route:
                seen.append(j); a,b,q=self.jobs[j]; x,y=self.cost(pos,self.node(a)); u,v=self.cost(self.node(a),self.node(b)); elapsed+=x+u; distance+=y+v; pos=self.node(b)
                load+=q; violations+=max(0,load-self.trucks[i]['capacity']); balance[a]-=q; load-=q; balance[b]+=q
            violations+=abs(load); times.append(elapsed)
        violations+=sum(max(0,-v) for v in balance.values())+abs(len(seen)-len(set(seen)))+len(set(range(len(self.jobs)))-set(seen))
        late=max(0,max(times,default=0)-self.deadline)
        return distance+10000*(violations+late)+0.00001*max(times,default=0)
    def mutate(self,r):
        r=[x[:] for x in r]; slots=[(i,j) for i,x in enumerate(r) for j in range(len(x))]
        if not slots:return r
        a,b=self.rng.choice(slots)
        if len(slots)>1 and self.rng.random()<.5:
            c,d=self.rng.choice(slots); r[a][b],r[c][d]=r[c][d],r[a][b]
        else:
            j=r[a].pop(b); c=self.rng.randrange(len(r)); r[c].insert(self.rng.randrange(len(r[c])+1),j)
        return r
    def crossover(self,a,b):
        # Preserve one complete route; fill remaining jobs in parent B order.
        k=self.rng.randrange(len(a)); child=[[] for _ in a]; child[k]=a[k][:]; used=set(child[k])
        for i,r in enumerate(b):
            for j in r:
                if j not in used:
                    dest=i if i!=k else self.rng.choice([z for z in range(len(a)) if z!=k]); child[dest].append(j); used.add(j)
        return child
    def optimize(self,greedy,population=32,generations=80):
        rng=self.rng; pop=[greedy]+[self.mutate(self.mutate(greedy)) for _ in range(population-1)]
        # Fully shuffled feasible job orders diversify the initial population.
        for i in range(population//3):
            r=[[] for _ in greedy]; ids=list(range(len(self.jobs))); rng.shuffle(ids)
            for j in ids:r[rng.randrange(len(r))].append(j)
            pop[-i-1]=r
        history=[]
        for g in range(generations+1):
            ranked=sorted([(self.fitness(r),r) for r in pop],key=lambda x:x[0]); history.append(ranked[0][0])
            if g==generations:break
            next_pop=[r for _,r in ranked[:2]]
            def select():return min(rng.sample(ranked,min(3,len(ranked))),key=lambda x:x[0])[1]
            while len(next_pop)<population:
                a,b=select(),select(); child=self.crossover(a,b) if rng.random()<.85 else [x[:] for x in a]
                if rng.random()<.45:child=self.mutate(child)
                next_pop.append(child)
            pop=next_pop
        return ranked[0][1],history
    def decode(self,routes):
        return {'routes':[{'truck_id':t['id'],'stops':[s for j in r for s in ({'station_id':self.jobs[j][0],'pickup':self.jobs[j][2]},{'station_id':self.jobs[j][1],'drop':self.jobs[j][2]})]} for t,r in zip(self.trucks,routes)]}

def simulate(case,plan):
    """Online discrete-event simulation. Future closures are not passed to A*.
    At a closure, replan from the endpoint of any edge already entered.
    Export actual traversed edge IDs, then independently replay in evaluator.
    """
    graph=Graph(case); stations={s['id']:s for s in case['stations']}; events=[]; trace=[]; seq=0
    states={t['id']:{'node':t['start_node_id'],'stops':[dict(s,edge_ids=[]) for s in next((r['stops'] for r in plan['routes'] if r['truck_id']==t['id']),[])],'i':0,'path':None,'arrival':0.,'load':0,'traversals':[]} for t in case['trucks']}
    queue=[]
    for t in states:heappush(queue,(0.,1,t))
    closures=sorted(case['events'],key=lambda x:x['at_minute'])
    for i,e in enumerate(closures):heappush(queue,(e['at_minute'],0,str(i)))
    def replan(tid,minute,reason):
        st=states[tid]
        if st['i']>=len(st['stops']):return
        target=stations[st['stops'][st['i']]['station_id']]['node_id']; started=time.perf_counter(); result,expanded=graph.path(st['node'],target,True); latency=(time.perf_counter()-started)*1000
        if result is None:raise ValueError(f'No path for {tid} to {target}')
        residual=max(0,st['arrival']-minute)
        for item in expanded:item['g']+=residual; item['f']+=residual
        st['path']=list(result[0]); trace.append({'minute':minute,'truck_id':tid,'reason':reason,'node':st['node'],'target':target,'edge_ids':st['path'][:],'expanded':expanded,'latency_ms':latency,'remaining_on_edge':max(0,st['arrival']-minute)})
    while queue:
        minute,kind,key=heappop(queue)
        if kind==0:
            e=closures[int(key)]; graph.close(e['edge_ids']); events.append(e)
            for tid,st in states.items():
                if st['i']<len(st['stops']) and st['path'] is not None and set(st['path'])&graph.closed:replan(tid,minute,'closure')
            continue
        st=states[key]
        while st['i']<len(st['stops']):
            stop=st['stops'][st['i']]; target=stations[stop['station_id']]['node_id']
            if st['path'] is None:replan(key,minute,'next stop')
            if st['path']:
                eid=st['path'].pop(0); e=graph.edges[eid]; assert eid not in graph.closed and e['from']==st['node']
                arrival=round(minute+graph.minutes(e),10); stop['edge_ids'].append(eid); st['node']=e['to']; st['arrival']=arrival
                heappush(queue,(arrival,1,key)); break
            if st['node']!=target:raise ValueError('Path endpoint mismatch')
            st['i']+=1; st['path']=None
    solution={'routes':[{'truck_id':tid,'stops':st['stops']} for tid,st in states.items()]}
    metrics=evaluate(case,solution)
    return solution,metrics,trace

def solve(case,seed=42,population=32,generations=80):
    """Commit the GA plan BEFORE simulating closures; evaluate Greedy independently."""
    validate_case(case); started=time.perf_counter(); opt=Optimizer(case,seed); greedy=opt.greedy(); baseline=opt.decode(greedy)
    best,hist=opt.optimize(greedy,population,generations)
    # Elitism already retains Greedy. No executed outcome influences selection.
    committed=opt.decode(best); fallback=False
    solution,metrics,trace=simulate(case,committed)
    bsol,bmet,btrace=simulate(case,baseline)
    return {'solution':solution,'metrics':metrics,'initial_plan':committed,'baseline':bmet,'baseline_solution':bsol,'trace':trace,'history':hist,'fallback':fallback,'runtime_ms':(time.perf_counter()-started)*1000,'seed':seed,'population':population,'generations':generations}
