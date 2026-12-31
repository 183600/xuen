import heapq, random, statistics, json, math

N_LANES=8
HORIZON=180.0
CHUNK_EXEC=0.8267
NET=0.02
EDGE=0.015
TARGET_CHUNKS=218

def sim(S, C, k=1, mode='sync', seed=0, n_episodes=8, cv=0.0):
    rng=random.Random(seed)
    # event-driven FCFS server pool with C identical servers
    free=[0.0]*C
    queue=[] # (arrival_time, lane, episode, chunk_idx, callback_time?) - simpler per-call simulation
    # We'll simulate each lane sequentially, but cloud queue across lanes needs global event ordering.
    # Use time-stepped event simulation: each lane has next call time; calls queue to servers.
    lanes=[]
    for i in range(N_LANES):
        lanes.append({'next':0.0,'done':0.0,'chunks':0,'calls':0,'wait':0.0,'cloud_lat':[]})
    # priority queue of lane events (time, lane)
    pq=[(0.0,i) for i in range(N_LANES)]
    heapq.heapify(pq)
    servers=[] # list of (free_time, lane, call_arrival)
    while pq:
        t,i=heapq.heappop(pq)
        if t>=HORIZON: continue
        lane=lanes[i]
        if mode=='sync':
            # dispatch cloud call at time t; find earliest free server
            if len(servers)<C:
                start=max(t,0.0)
                free_idx=len(servers); servers.append(0.0)
            else:
                # pick server with earliest free time
                free_idx=min(range(C), key=lambda j:servers[j])
                start=max(t, servers[free_idx])
            service=S*(1+rng.gauss(0,cv)) if cv>0 else S
            service=max(0.05, service)
            done=start+service+NET+EDGE
            servers[free_idx]=start+service
            latency=done-t
            lane['cloud_lat'].append(latency)
            lane['calls']+=1
            lane['wait']+=max(0.0, latency-CHUNK_EXEC)
            lane['chunks']+=1
            next_t=max(t+CHUNK_EXEC, done)
            if next_t<HORIZON:
                heapq.heappush(pq,(next_t,i))
        elif mode=='edge_cache':
            # cloud called every k chunks; between calls edge runs cached chunk
            lane['chunks']+=1
            if lane['chunks']%k==0:
                if len(servers)<C:
                    free_idx=len(servers); servers.append(0.0)
                else:
                    free_idx=min(range(C), key=lambda j:servers[j])
                start=max(t, servers[free_idx])
                service=S*(1+rng.gauss(0,cv)) if cv>0 else S
                service=max(0.05, service)
                servers[free_idx]=start+service
                latency=start+service+NET+EDGE-t
                lane['cloud_lat'].append(latency)
                lane['calls']+=1
            # edge always advances at chunk_exec (asynchronous cloud does not block)
            next_t=t+CHUNK_EXEC
            if next_t<HORIZON:
                heapq.heappush(pq,(next_t,i))
    out={'mode':mode,'S':S,'C':C,'k':k,'cv':cv,
         'mean_chunks':statistics.mean(l['chunks'] for l in lanes),
         'min_chunks':min(l['chunks'] for l in lanes),
         'timeout_frac':sum(1 for l in lanes if l['chunks']<TARGET_CHUNKS)/N_LANES,
         'cloud_qps':sum(l['calls'] for l in lanes)/HORIZON,
         'mean_wait_s':statistics.mean(l['wait'] for l in lanes),
         'p95_cloud_lat':sorted([x for l in lanes for x in l['cloud_lat']] or [0])[int(0.95*max(1,len([x for l in lanes for x in l['cloud_lat']])))-1] if any(l['cloud_lat'] for l in lanes) else 0}
    return out

if __name__=='__main__':
    results=[]
    for S in [0.15,0.35,0.60,0.90,1.20]:
        for C in [1,2,4,8]:
            results.append(sim(S,C,k=1,mode='sync',n_episodes=N_LANES))
    for S in [0.35,0.60,0.90]:
        for C in [1,2,4]:
            for k in [2,4]:
                results.append(sim(S,C,k=k,mode='edge_cache',n_episodes=N_LANES))
    json.dump(results, open('/home/runner/work/xuen/xuen/workspace/exp/unibot_round1/cloud_edge_results.json','w'), indent=2)
    print(f"{'mode':10s} {'S':>5s} {'C':>2s} {'k':>2s} {'chunks':>7s} {'min':>5s} {'timeout':>7s} {'qps':>6s} {'wait':>7s} {'p95lat':>7s}")
    for r in results:
        print(f"{r['mode']:10s} {r['S']:5.2f} {r['C']:2d} {r['k']:2d} {r['mean_chunks']:7.1f} {r['min_chunks']:5d} {r['timeout_frac']:7.2f} {r['cloud_qps']:6.2f} {r['mean_wait_s']:7.2f} {r['p95_cloud_lat']:7.2f}")
