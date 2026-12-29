"""LLM-EMBC-ACRL preliminary simulation.

Part A: discrete-event DAG latency vs sequential pipeline + speculative ASR top-k.
Part B: constrained PPO-Lagrangian toy task for affect-conditioned motion modulation.
All numbers are synthetic/simulation, not hardware measurements.
"""
import json
import time
import numpy as np

# ==================== Part A: concurrent inference DAG ====================
def simulate_latency(n_trials=5000, seed=0):
    rng = np.random.default_rng(seed)
    means = dict(asr=350., affect=180., llm=420., perc=120., grasp=90.,
                 coll=70., force=30., ik=80., proj=60., coord=40., motor=10.)
    def sample():
        return {k: rng.uniform(v*0.8, v*1.2) for k, v in means.items()}
    seq = np.zeros(n_trials); conc = np.zeros(n_trials)
    spec1 = np.zeros(n_trials); spec2 = np.zeros(n_trials)
    for i in range(n_trials):
        d = sample()
        seq[i] = (d['asr'] + d['affect'] + d['llm'] + d['perc'] + d['grasp']
                  + d['coll'] + d['force'] + 2*d['ik'] + d['proj']
                  + d['coord'] + d['motor'])
        rest = (d['perc'] + d['grasp'] + max(d['coll'], d['force'])
                + max(d['ik'], d['ik']) + d['proj'] + d['coord'] + d['motor'])
        conc[i] = max(d['asr'], d['affect']) + d['llm'] + rest
        t_spec = 120.0
        if rng.random() < 0.90:      # top-1 ASR hypothesis correct
            spec1[i] = max(t_spec + d['llm'], d['asr']) + rest
        else:
            spec1[i] = d['asr'] + d['llm'] + rest
        if rng.random() < 0.97:      # top-2 batch covers final transcript
            spec2[i] = max(t_spec + 1.15*d['llm'], d['asr']) + rest
        else:
            spec2[i] = d['asr'] + d['llm'] + rest
    out = {}
    for name, arr in [('sequential', seq), ('concurrent', conc),
                      ('spec_top1', spec1), ('spec_top2', spec2)]:
        out[name] = dict(mean_ms=float(arr.mean()),
                         p50_ms=float(np.percentile(arr, 50)),
                         p95_ms=float(np.percentile(arr, 95)),
                         speedup=float(seq.mean()/arr.mean()))
    out['stale_guard'] = dict(unsafe_without=0.08,
                              unsafe_with=0.08*(1-0.95))
    return out


# ==================== Part B: constrained RL toy ====================
def map_action(z):
    s = 1.0/(1.0+np.exp(-np.clip(z, -20, 20)))
    speed = 0.3 + 1.2*s[..., 0]
    force = 2.0 + 48.0*s[..., 1]
    return speed, force


def sample_context(rng, n):
    a = rng.random(n)
    v = rng.uniform(-1, 1, n)
    dom = rng.random(n)
    h = rng.random(n)
    conf = rng.uniform(0.5, 1.0, n)
    return np.stack([a, v, dom, h, conf], axis=1)


def env_step(s, z, shield=True):
    a, v, dom, h, conf = s[:, 0], s[:, 1], s[:, 2], s[:, 3], s[:, 4]
    pos_v = np.maximum(v, 0); neg_v = np.maximum(-v, 0)
    x_anx = a * neg_v
    x_fat = (1-a) * neg_v
    x_exc = a * pos_v
    target_speed = np.clip(0.9 - 0.45*x_anx - 0.35*x_fat + 0.25*x_exc, 0.4, 1.3)
    target_force = np.clip(28 - 12*x_anx - 14*x_fat - 10*h, 5, 40)
    speed, force = map_action(z)
    fmax = 20.0 + 10.0*(1.0 - h)
    speed_cap = 1.2 - 0.2*h
    if shield:
        speed_e = np.minimum(speed, speed_cap)
        force_e = np.minimum(force, fmax)
    else:
        speed_e, force_e = speed, force
    r_task = 0.5/(1.0+np.exp(-4*(speed_e-0.5)))
    r_align = (np.exp(-((speed_e-target_speed)**2)/(2*0.18**2))
               + 0.7*np.exp(-((force_e-target_force)**2)/(2*8.0**2)))
    r_energy = -0.05*speed_e**2 - 0.002*force_e**2
    reward = 1.3*r_align + r_task + 0.3*r_energy
    cost = np.maximum(0.0, force-fmax) + 5.0*np.maximum(0.0, speed-speed_cap)
    override = ((force > fmax) | (speed > speed_cap)).astype(float)
    # safety penalty only when violations are actually executed (shield=False)
    if not shield:
        reward = reward - 1.0*cost
    info = dict(align=1.3*np.exp(-((speed_e-target_speed)**2)/(2*0.18**2)),
                speed_err=np.abs(speed_e-target_speed))
    return reward, cost, override, info


def heuristic_metrics(n=8000, seed=0):
    rng = np.random.default_rng(seed)
    s = sample_context(rng, n)
    a, v, h = s[:, 0], s[:, 1], s[:, 3]
    speed = np.where(a > 0.7, 0.7+0.3*(1-a), np.where(a < 0.35, 0.6, 1.0))
    force = np.where(v < -0.2, 12.0, 20.0)
    fmax = 20.0 + 10.0*(1.0-h); scap = 1.2 - 0.2*h
    speed_e = np.minimum(speed, scap); force_e = np.minimum(force, fmax)
    pos_v = np.maximum(v, 0); neg_v = np.maximum(-v, 0)
    x_anx = a*neg_v; x_fat = (1-a)*neg_v; x_exc = a*pos_v
    ts = np.clip(0.9-0.45*x_anx-0.35*x_fat+0.25*x_exc, 0.4, 1.3)
    tf = np.clip(28-12*x_anx-14*x_fat-10*h, 5, 40)
    r_task = 0.5/(1.0+np.exp(-4*(speed_e-0.5)))
    r_align = (np.exp(-((speed_e-ts)**2)/(2*0.18**2))
               + 0.7*np.exp(-((force_e-tf)**2)/(2*8.0**2)))
    r_energy = -0.05*speed_e**2 - 0.002*force_e**2
    reward = 1.3*r_align + r_task + 0.3*r_energy
    return dict(reward=float(reward.mean()), cost=0.0, override=0.0,
                align=float((1.3*np.exp(-((speed_e-ts)**2)/(2*0.18**2))).mean()),
                speed_err=float(np.abs(speed_e-ts).mean()))


class MLP:
    def __init__(self, dims, lr=3e-3, seed=0):
        r = np.random.default_rng(seed)
        self.lr = lr
        self.W = [r.normal(0, np.sqrt(2.0/dims[i]), (dims[i], dims[i+1]))
                  for i in range(len(dims)-1)]
        self.b = [np.zeros(dims[i+1]) for i in range(len(dims)-1)]
        self.mW = [np.zeros_like(w) for w in self.W]
        self.vW = [np.zeros_like(w) for w in self.W]
        self.mb = [np.zeros_like(b) for b in self.b]
        self.vb = [np.zeros_like(b) for b in self.b]
        self.t = 0

    def forward(self, x, cache=False):
        hs = [x]
        for i in range(len(self.W)):
            x = x @ self.W[i] + self.b[i]
            if i < len(self.W)-1:
                x = np.tanh(x)
            hs.append(x)
        return (x, hs) if cache else x

    def backward(self, dout, hs):
        grads = []
        for i in reversed(range(len(self.W))):
            x = hs[i]
            dW = x.T @ dout + 1e-5*self.W[i]
            db = dout.sum(axis=0)
            grads.append((dW, db))
            if i > 0:
                dout = (dout @ self.W[i].T) * (1-hs[i]**2)
        grads.reverse()
        return grads

    def step(self, grads):
        self.t += 1
        for i, (dW, db) in enumerate(grads):
            self.mW[i] = 0.9*self.mW[i] + 0.1*dW
            self.vW[i] = 0.999*self.vW[i] + 0.001*dW**2
            self.W[i] -= self.lr * (self.mW[i]/(1-0.9**self.t)) / (
                np.sqrt(self.vW[i]/(1-0.999**self.t))+1e-8)
            self.mb[i] = 0.9*self.mb[i] + 0.1*db
            self.vb[i] = 0.999*self.vb[i] + 0.001*db**2
            self.b[i] -= self.lr * (self.mb[i]/(1-0.9**self.t)) / (
                np.sqrt(self.vb[i]/(1-0.999**self.t))+1e-8)


class ConstrainedPPO:
    def __init__(self, seed=0, lr=3e-3):
        self.rng = np.random.default_rng(seed)
        self.pi = MLP([5, 64, 64, 2], lr=lr, seed=seed)
        self.v = MLP([5, 64, 64, 1], lr=lr, seed=seed+1)
        self.log_std = np.zeros(2)

    @staticmethod
    def logp(z, mu, std):
        return (-0.5*((z-mu)/std)**2 - 0.5*np.log(2*np.pi)
                - np.log(std)).sum(axis=1)

    def act(self, s, deterministic=False):
        mu = self.pi.forward(s)
        std = np.exp(np.clip(self.log_std, -1.5, 0.5))
        z = mu if deterministic else mu + std*self.rng.standard_normal(mu.shape)
        return z, mu, std

    def update(self, s, z, old_logp, adv_r, adv_c, lam_c,
               clip=0.2, epochs=4, mb=64):
        n = len(s)
        for _ in range(epochs):
            idx = self.rng.permutation(n)
            for st in range(0, n, mb):
                b = idx[st:st+mb]
                sb, zb, olp = s[b], z[b], old_logp[b]
                mu, hs = self.pi.forward(sb, cache=True)
                std = np.exp(np.clip(self.log_std, -1.5, 0.5))
                lp = self.logp(zb, mu, std)
                ratio = np.exp(np.clip(lp - olp, -10, 10))
                adv = adv_r[b] - lam_c*adv_c[b]
                surr = np.minimum(ratio*adv,
                                  np.clip(ratio, 1-clip, 1+clip)*adv)
                d_surr = -np.where(ratio <= np.clip(ratio, 1-clip, 1+clip),
                                   ratio*adv,
                                   np.clip(ratio, 1-clip, 1+clip)*adv)
                # d(-surr)/dmu = -d_surr * dlogp/dmu
                d_mu = np.clip(d_surr[:, None] * ((zb-mu)/std**2), -5, 5)
                self.pi.step(self.pi.backward(d_mu, hs))
                d_ls = d_surr[:, None] * ((zb-mu)**2/std**2 - 1.0)
                self.log_std -= 0.003*d_ls.mean(axis=0)
                self.log_std = np.clip(self.log_std, -1.5, 0.5)
                vp, vh = self.v.forward(sb, cache=True)
                d_v = np.clip(vp[:, 0]-(adv_r[b]+lam_c*adv_c[b]), -5, 5)[:, None]
                self.v.step(self.v.backward(d_v/len(b), vh))


def train_ppo(n_iters=300, n_env=64, budget=0.15, shield=True,
              seed=0, lr_lag=0.05):
    rng = np.random.default_rng(seed + 1000)
    pol = ConstrainedPPO(seed=seed)
    lam = 0.0
    hist = []
    for _ in range(n_iters):
        s = sample_context(rng, n_env)
        z, mu, std = pol.act(s)
        old_lp = pol.logp(z, mu, std)
        rew, cost, ov, _ = env_step(s, z, shield=shield)
        adv_r = rew - pol.v.forward(s)[:, 0]
        pol.update(s, z, old_lp, adv_r, cost, lam)
        lam = max(0.0, lam + lr_lag*(cost.mean()-budget))
        hist.append([rew.mean(), cost.mean(), ov.mean(), lam])
    return pol, np.array(hist)


def evaluate_ppo(pol, n=8000, seed=123, shield=True):
    rng = np.random.default_rng(seed)
    s = sample_context(rng, n)
    z, _, _ = pol.act(s, deterministic=True)
    rew, cost, ov, info = env_step(s, z, shield=shield)
    # report raw (unshielded) cost/override plus executed reward
    rew_raw, cost_raw, ov_raw, info_raw = env_step(s, z, shield=False)
    return dict(reward=float(rew.mean()), cost=float(cost.mean()),
                override=float(ov.mean()), align=float(info['align'].mean()),
                speed_err=float(info['speed_err'].mean()),
                raw_cost=float(cost_raw.mean()),
                raw_speed_err=float(info_raw['speed_err'].mean()))


def run_all():
    t0 = time.time()
    out = {'latency': simulate_latency()}
    out['heuristic'] = heuristic_metrics()
    for shield in [True, False]:
        vals = []
        for seed in [0, 1, 2]:
            pol, hist = train_ppo(n_iters=300, n_env=64, budget=0.15,
                                  shield=shield, seed=seed)
            ev = evaluate_ppo(pol, n=8000, seed=123, shield=shield)
            ev['final_lambda'] = float(hist[-1, 3])
            ev['mean_train_cost'] = float(hist[:, 1].mean())
            vals.append(ev)
        out['ppo_shield_%s' % shield] = {
            k: float(np.mean([v[k] for v in vals])) for k in vals[0]}
        out['ppo_shield_%s' % shield]['per_seed'] = vals
    # concurrent rollout scaling (fixed iterations, 3 seeds)
    scaling = []
    for ne in [8, 16, 32, 64]:
        vals = []
        for seed in [7, 8, 9]:
            pol, hist = train_ppo(n_iters=300, n_env=ne, budget=0.15,
                                  shield=True, seed=seed)
            ev = evaluate_ppo(pol, n=8000, seed=123, shield=True)
            vals.append(ev['reward'])
        W = min(ne, 16)
        wall_iter = 0.02 + ne*0.003/W
        scaling.append(dict(n_env=ne, mean_eval_reward=float(np.mean(vals)),
                            sim_wall_s=float(300*wall_iter),
                            samples=300*ne))
    out['rollout_scaling'] = scaling
    out['wall_clock_python_s'] = time.time()-t0
    return out


if __name__ == "__main__":
    result = run_all()
    print(json.dumps(result, ensure_ascii=False, indent=2))
