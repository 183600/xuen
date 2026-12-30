import random, math, time, statistics as st
from collections import defaultdict, deque

DIRS = [(0,-1),(1,0),(0,1),(-1,0)]

def make_grid(seed, W=10, H=10, wall_p=0.18):
    rng = random.Random(seed)
    while True:
        walls = [[1 if rng.random() < wall_p else 0 for _ in range(W)] for _ in range(H)]
        for x in range(W):
            walls[0][x] = walls[H-1][x] = 1
        for y in range(H):
            walls[y][0] = walls[y][W-1] = 1
        free = [(x,y) for y in range(H) for x in range(W) if walls[y][x]==0]
        if len(free) < 40: continue
        s = rng.choice(free)
        q=deque([s]); seen={s}
        while q:
            x,y=q.popleft()
            for dx,dy in DIRS:
                nx,ny=x+dx,y+dy
                if 0<=nx<W and 0<=ny<H and walls[ny][nx]==0 and (nx,ny) not in seen:
                    seen.add((nx,ny)); q.append((nx,ny))
        if len(seen) >= 0.85*len(free):
            return walls, seen

def bfs_dist(walls, goal, W, H):
    dist={goal:0}; q=deque([goal])
    while q:
        x,y=q.popleft()
        for dx,dy in DIRS:
            nx,ny=x+dx,y+dy
            if 0<=nx<W and 0<=ny<H and walls[ny][nx]==0 and (nx,ny) not in dist:
                dist[(nx,ny)]=dist[(x,y)]+1; q.append((nx,ny))
    return dist

def ctx_key(walls, s, goal, W, H):
    x,y = s; gx,gy = goal
    dx,dy = gx-x, gy-y
    w = 0
    for i,(ddx,ddy) in enumerate(DIRS):
        nx,ny = x+ddx, y+ddy
        if not (0<=nx<W and 0<=ny<H) or walls[ny][nx]:
            w |= (1<<i)
    # local 1-step + diagonal coarse signature for perceptual alias resolution
    return (dx, dy, w)

class Env:
    def __init__(self, walls, free, W, H, rng, goals):
        self.walls=walls; self.free=list(free); self.W=W; self.H=H; self.rng=rng
        self.goals=list(goals); self.reset()
    def reset(self):
        self.goal = self.rng.choice(self.goals)
        self.start = self.rng.choice(self.free)
        while self.goal == self.start:
            self.start = self.rng.choice(self.free)
        self.pos = self.start
        self.dist = bfs_dist(self.walls, self.goal, self.W, self.H)
        self.t = 0
        self.horizon = max(20, 3*self.dist.get(self.start, 20))
        return self.pos, self.goal
    def step(self, a):
        x,y = self.pos; dx,dy = DIRS[a]
        nx,ny = x+dx,y+dy
        if 0<=nx<self.W and 0<=ny<self.H and self.walls[ny][nx]==0:
            self.pos=(nx,ny)
        self.t += 1
        if self.pos == self.goal:
            return self.pos, 1.0, True
        if self.t >= self.horizon:
            return self.pos, 0.0, True
        return self.pos, -0.01, False

def epsilon(ep, n_eps, e0=0.3, e1=0.02):
    frac = min(1.0, ep/max(1, n_eps*0.7))
    return e0 + (e1-e0)*frac

class FlatAgent:
    def __init__(self, gamma=0.95, alpha=0.25):
        self.Q=defaultdict(float); self.gamma=gamma; self.alpha=alpha
        self.n_opts=0; self.mem=0; self.opt_uses=0; self.opt_steps=0; self.decisions=0
    def act(self, s, goal, key, eps, rng):
        self.decisions += 1
        if rng.random()<eps: return ('p', rng.randrange(4))
        return ('p', max(range(4), key=lambda i: self.Q[(s,goal,i)]))
    def update_primitive(self, s, goal, a, r, ns, done):
        target = r if done else r + self.gamma*max(self.Q[(ns,goal,b)] for b in range(4))
        self.Q[(s,goal,a)] += self.alpha*(target-self.Q[(s,goal,a)])
    def after_episode(self, ep, traj, ok, goal, walls, W, H):
        pass

class MemoryAgent:
    def __init__(self, grow=True, L=4, promote=4, cap=800, gamma=0.95, alpha=0.25,
                 mem_weight=0.15, forget_age=160, max_opts_per_key=4):
        self.grow=grow; self.L=L; self.promote=promote; self.cap=cap
        self.gamma=gamma; self.alpha=alpha; self.mem_weight=mem_weight
        self.forget_age=forget_age; self.max_opts_per_key=max_opts_per_key
        self.Q=defaultdict(float); self.Qopt={}
        self.opt_stats={}; self.opt_keys={}; self.mem={}
        self.mem_prior={}
        self.total_opt_uses=0; self.opt_steps=0; self.decisions=0
    def act(self, s, goal, key, eps, rng):
        self.decisions += 1
        cands=[('p', a) for a in range(4)]
        if self.grow:
            for acts in self.opt_keys.get(key, ()):
                cands.append(('o', acts))
        if rng.random()<eps:
            return rng.choice(cands)
        best_val=-1e9; chosen=cands[0]
        for c in cands:
            if c[0]=='p':
                v=self.Q[(s,goal,c[1])]
                if not self.grow:
                    pr=self.mem_prior.get((key,c[1]))
                    if pr and pr[0]>=2:
                        v=(1-self.mem_weight)*v + self.mem_weight*(pr[1]/pr[0])
            else:
                acts=c[1]
                st=self.opt_stats.get((key,acts))
                if st and st[0]>0:
                    v=st[1]/st[0] + 0.15*math.sqrt(math.log(self.total_opt_uses+2)/(st[0]+1))
                else:
                    v=0.5
                qo=self.Qopt.get((s,goal,key,acts))
                if qo is not None:
                    v=0.35*v + 0.65*qo
            if v>best_val:
                best_val=v; chosen=c
        return chosen
    def update_primitive(self, s, goal, a, r, ns, done):
        target = r if done else r + self.gamma*max(self.Q[(ns,goal,b)] for b in range(4))
        self.Q[(s,goal,a)] += self.alpha*(target-self.Q[(s,goal,a)])
    def execute_option(self, env, s, goal, key, acts, traj, ep):
        cum=0.0; disc=1.0; out_done=False; k=0
        for a in acts:
            ns,r,done=env.step(a); traj.append((s,a,r,done))
            cum += disc*r; disc*=self.gamma; k+=1; s=ns
            if done:
                out_done=True; break
        full = cum if out_done else cum + disc*max(self.Q[(s,goal,b)] for b in range(4))
        st=self.opt_stats.get((key,acts))
        if st is None:
            st=[0,0.0,ep]; self.opt_stats[(key,acts)]=st
        st[0]+=1; st[1]+=full; st[2]=ep
        old=self.Qopt.get((s,goal,key,acts))
        self.Qopt[(s,goal,key,acts)] = full if old is None else old + 0.3*(full-old)
        self.total_opt_uses+=1; self.opt_steps+=k
        return s, out_done
    def after_episode(self, ep, traj, ok, goal, walls, W, H):
        if ok:
            n=len(traj); L=self.L
            for t in range(n):
                if t+L<=n:
                    seg=tuple(a for (_,a,_,_) in traj[t:t+L])
                    key=ctx_key(walls, traj[t][0], goal, W, H)
                    rec=self.mem.get((key,seg))
                    if rec is None:
                        rec=[0,0.0,0,ep]; self.mem[(key,seg)]=rec
                    ret=sum(traj[t+j][2] for j in range(L))
                    rec[0]+=1; rec[1]+=ret; rec[3]=ep
                    if not self.grow:
                        end_s=traj[t+L-1][0]; last_done=traj[t+L-1][3]
                        full=ret if last_done else ret + (self.gamma**L)*max(self.Q[(end_s,goal,b)] for b in range(4))
                        pr=self.mem_prior.get((key,seg[0]))
                        if pr is None:
                            pr=[0,0.0]; self.mem_prior[(key,seg[0])]=pr
                        pr[0]+=1; pr[1]+=full
            if self.grow:
                for (key,seg),rec in list(self.mem.items()):
                    if rec[0]>=self.promote and seg not in self.opt_keys.get(key, []):
                        self.opt_keys.setdefault(key, []).append(seg)
                        self.opt_stats.setdefault((key,seg), [0,0.0,ep])
        if ep % 20 == 0:
            self.consolidate(ep)
    def consolidate(self, ep):
        if len(self.mem) > self.cap:
            items=sorted(self.mem.items(), key=lambda kv:(kv[1][0], kv[1][3]))
            for kv in items[:len(self.mem)-self.cap]:
                del self.mem[kv[0]]
        if self.grow:
            for key in list(self.opt_keys.keys()):
                keep=[]
                for acts in self.opt_keys[key]:
                    st=self.opt_stats.get((key,acts))
                    last_used = st[2] if st and len(st)>2 else -999
                    if st and st[0]>=1 and (ep-last_used)<=self.forget_age:
                        keep.append(acts)
                    elif st and st[0]==0 and (ep-last_used)<=self.forget_age:
                        keep.append(acts)
                if len(keep)>self.max_opts_per_key:
                    keep.sort(key=lambda a: self.opt_stats.get((key,a),[0,0.0,0])[0], reverse=True)
                    keep=keep[:self.max_opts_per_key]
                if keep:
                    self.opt_keys[key]=keep
                else:
                    self.opt_keys.pop(key, None)
    @property
    def n_opts(self):
        return sum(len(v) for v in self.opt_keys.values())
    @property
    def mem_size(self):
        return len(self.mem)

def run_episodes(agent, walls, free, W, H, goals, rng, n_eps, ep_offset=0, learn_mem=True, eps_fixed=None):
    env=Env(walls, free, W, H, rng, goals)
    succ=[]; steps=[]; decs=[]; opts_used=[]
    for ep in range(n_eps):
        s, goal = env.reset()
        eps = eps_fixed if eps_fixed is not None else epsilon(ep_offset+ep, 600)
        traj=[]; done=False; opt_used=0; dec_start=agent.decisions
        while not done:
            key=ctx_key(walls, s, goal, W, H)
            c=agent.act(s, goal, key, eps, rng)
            if c[0]=='p':
                a=c[1]
                ns,r,done=env.step(a); traj.append((s,a,r,done))
                agent.update_primitive(s, goal, a, r, ns, done)
                s=ns
            else:
                s, out_done = agent.execute_option(env, s, goal, key, c[1], traj, ep_offset+ep)
                done=out_done; opt_used+=1
        ok=(env.pos==env.goal)
        succ.append(1.0 if ok else 0.0); steps.append(env.t); decs.append(agent.decisions-dec_start)
        opts_used.append(opt_used)
        if learn_mem:
            agent.after_episode(ep_offset+ep, traj, ok, goal, walls, W, H)
    return dict(succ=succ, steps=steps, decisions=decs, opt_used=opts_used)

def first_reach(succ, thresh=0.9, win=50, step=10):
    for i in range(0,len(succ)-win+1,step):
        if sum(succ[i:i+win])/win>=thresh:
            return i+win
    return len(succ)


if __name__ == "__main__":
    import time
    t0 = time.time()
    seeds = 16
    N = 500
    EV = 60
    names = ['flat', 'ltm', 'leap', 'leap_nc']
    train = {k: [] for k in names}
    trans = {k: [] for k in names}
    for seed in range(seeds):
        walls, free = make_grid(seed)
        rng = random.Random(1000 + seed)
        af = sorted(free)
        goals = rng.sample(af, 4)
        held = rng.sample([c for c in af if c not in goals], 2)
        agents = {
            'flat': FlatAgent(),
            'ltm': MemoryAgent(grow=False),
            'leap': MemoryAgent(grow=True),
            'leap_nc': MemoryAgent(grow=True, cap=10**9, forget_age=10**9),
        }
        for nm, ag in agents.items():
            r = run_episodes(ag, walls, free, 10, 10, goals,
                             random.Random(seed + 7), N)
            train[nm].append(dict(
                last=sum(r['succ'][-50:]) / 50,
                reach=first_reach(r['succ']),
                steps=sum(r['steps'][-50:]) / 50,
                dec=sum(r['decisions'][-50:]) / 50,
                opts=ag.n_opts,
                mem=getattr(ag, 'mem_size', 0),
                opt_uses=getattr(ag, 'total_opt_uses', 0),
            ))
            r2 = run_episodes(ag, walls, free, 10, 10, held,
                              random.Random(seed + 99), EV,
                              ep_offset=N, learn_mem=False, eps_fixed=0.05)
            trans[nm].append(dict(
                first20=sum(r2['succ'][:20]) / 20,
                last20=sum(r2['succ'][-20:]) / 20,
                reach=first_reach(r2['succ'], thresh=0.9, win=10, step=5),
                steps=sum(r2['steps']) / EV,
                dec=sum(r2['decisions']) / EV,
            ))
    print("method  trainSucc  reach90  steps  decisions  options  memory  optUses | transFirst20 transLast20 transReach transDec")
    for nm in names:
        tr = train[nm]; ts = trans[nm]
        print("%-6s  %.3f     %6.1f   %5.2f  %6.2f     %5.1f    %6.1f   %5.1f   | %.3f        %.3f       %5.1f      %5.2f" % (
            nm,
            st.mean(x['last'] for x in tr),
            st.mean(x['reach'] for x in tr),
            st.mean(x['steps'] for x in tr),
            st.mean(x['dec'] for x in tr),
            st.mean(x['opts'] for x in tr),
            st.mean(x['mem'] for x in tr),
            st.mean(x['opt_uses'] for x in tr),
            st.mean(x['first20'] for x in ts),
            st.mean(x['last20'] for x in ts),
            st.mean(x['reach'] for x in ts),
            st.mean(x['dec'] for x in ts),
        ))
    f = st.mean(x['dec'] for x in train['flat'])
    l = st.mean(x['dec'] for x in train['leap'])
    tf = st.mean(x['first20'] for x in trans['flat'])
    tl = st.mean(x['first20'] for x in trans['leap'])
    mf = st.mean(x['mem'] for x in train['leap'])
    mn = st.mean(x['mem'] for x in train['leap_nc'])
    print("decision_reduction_vs_flat=%.1f%%" % (100 * (1 - l / f)))
    print("transfer_first20_gain=%.1f%%" % (100 * (tl / tf - 1)))
    print("consolidation_memory_reduction=%.1f%%" % (100 * (1 - mf / mn)))
    print("elapsed=%.2fs" % (time.time() - t0))
