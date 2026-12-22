import json, os
import numpy as np

R_ROBOT = 0.35
R_OBS = 0.35
DT = 0.05
T_MAX = 14.0
V_MAX = 1.2
GOAL = np.array([10.0, 0.0])
START = np.array([0.0, 0.0])

def nominal_velocity(pos, obs_est, margin, v_scale):
    to_goal = GOAL - pos
    d_goal = np.linalg.norm(to_goal)
    if d_goal < 0.15:
        return np.zeros(2)
    v = V_MAX * v_scale * to_goal / max(d_goal, 1e-6)
    if obs_est is not None:
        rel = pos - obs_est
        dist = np.linalg.norm(rel)
        safe = R_ROBOT + R_OBS + margin
        if dist < safe + 0.8:
            push = max(0.0, (safe + 0.8 - dist)) * 1.6
            v = v + push * rel / max(dist, 1e-6)
            if dist < safe + 0.45:
                tang = np.array([-rel[1], rel[0]]) / max(dist, 1e-6)
                if np.dot(v, rel) < 0:
                    v = v + 0.9 * tang * (1.0 if rel[0] > 0 else -1.0)
    speed = np.linalg.norm(v)
    if speed > V_MAX * v_scale:
        v = v * (V_MAX * v_scale) / speed
    return v

def safety_filter(pos, v, obs_est, obs_vel_est, margin):
    if obs_est is None:
        return v
    safe = R_ROBOT + R_OBS + margin
    v = v.copy()
    for _ in range(2):
        p_next = pos + v * DT
        o_next = obs_est if obs_vel_est is None else obs_est + obs_vel_est * DT
        rel = p_next - o_next
        d = np.linalg.norm(rel)
        if d < safe and d > 1e-6:
            p_safe = o_next + rel / d * safe
            v = (p_safe - pos) / DT
            sp = np.linalg.norm(v)
            if sp > V_MAX:
                v = v * V_MAX / sp
    return v

class RobustFusion:
    """Cross-channel interference estimator + robust two-sensor fusion."""
    def __init__(self):
        self.prev = None
        self.prev_v = np.zeros(2)
        self.j = 0.0
        self.sigma_ema = 0.06
        self.t = 0
    def update(self, z1, z2):
        self.t += 1
        drop = 0.0
        # cross-channel residual
        if z1 is not None and z2 is not None:
            resid = np.linalg.norm(z1 - z2)
        elif z1 is None and z2 is not None:
            resid = 0.0
            drop = 1.0
        elif z1 is not None and z2 is None:
            resid = 0.0
            drop = 0.5
        else:
            resid = 0.0
            drop = 1.0
        # temporal innovation of the reference (z2 if present else z1)
        ref = z2 if z2 is not None else z1
        if ref is not None and self.prev is not None:
            pred = self.prev + self.prev_v * DT
            innov = np.linalg.norm(ref - pred)
        else:
            innov = 0.0
        # combine evidence: cross-channel disagreement, dropout, innovation
        ev = max(0.0, resid - 0.25) / 0.9 + 0.5 * drop + max(0.0, innov - 0.25) / 1.2
        self.j = float(np.clip(0.65 * self.j + 0.35 * min(1.0, ev), 0.0, 1.0))
        self.sigma_ema = 0.9 * self.sigma_ema + 0.1 * max(0.04, resid)
        # robust fusion
        if z1 is not None and z2 is not None:
            if resid <= 0.25:
                obs = 0.6 * z1 + 0.4 * z2  # trust primary slightly more when consistent
            else:
                # cross-channel conflict: trust reference channel (z2), inflate margin
                obs = z2
        elif z2 is not None:
            obs = z2
        elif z1 is not None:
            obs = z1
        else:
            obs = self.prev
        if obs is not None and self.prev is not None and np.linalg.norm(obs - self.prev) < 2.0:
            v_raw = (obs - self.prev) / DT
            self.prev_v = 0.8 * self.prev_v + 0.2 * v_raw
        if obs is not None:
            self.prev = obs.copy()
        margin_extra = 0.12 + 0.45 * self.j + 0.30 * min(1.0, max(0.0, self.sigma_ema - 0.06))
        return self.j, margin_extra, (None if obs is None else obs.copy()), self.prev_v.copy()

def run_episode(method, attack, rng):
    pos = START.copy()
    obs_pos = np.array([5.0, rng.uniform(-2.5, 2.5)])
    obs_vel = np.array([rng.uniform(-0.25, 0.25), rng.choice([-1, 1]) * rng.uniform(0.3, 0.9)])
    est = RobustFusion()
    last_obs = None
    min_d = 1e9
    collided = False
    t = 0.0
    reached = False
    degrade_steps = 0
    n_steps = 0
    bias_dir = rng.normal(size=2); bias_dir /= max(np.linalg.norm(bias_dir), 1e-6)
    attack_mag = 0.9
    while t < T_MAX:
        n_steps += 1
        d = np.linalg.norm(pos - obs_pos)
        min_d = min(min_d, d)
        if d < R_ROBOT + R_OBS:
            collided = True; break
        if np.linalg.norm(pos - GOAL) < 0.25:
            reached = True; break
        z1 = obs_pos + rng.normal(scale=0.04, size=2)
        z2 = obs_pos + rng.normal(scale=0.08, size=2)
        if attack == 'bias':
            away = obs_pos - pos; away /= max(np.linalg.norm(away), 1e-6)
            z1 = z1 + bias_dir * attack_mag * 0.6 + away * attack_mag * 0.6
        elif attack == 'noise':
            z1 = obs_pos + rng.normal(scale=0.35, size=2)
            z2 = obs_pos + rng.normal(scale=0.35, size=2)
        elif attack == 'dropout':
            if rng.random() < 0.45:
                z1 = None
        elif attack == 'ghost':
            z1 = pos + np.array([1.2, rng.uniform(-0.4, 0.4)]) + rng.normal(scale=0.1, size=2)
        elif attack == 'spoof_jump':
            if rng.random() < 0.35:
                away = obs_pos - pos; away /= max(np.linalg.norm(away), 1e-6)
                z1 = z1 + away * 2.0 + rng.normal(scale=0.2, size=2)

        if method == 'baseline':
            obs = z1 if z1 is not None else last_obs
            if obs is not None:
                last_obs = obs.copy()
            margin = 0.12
            vscale = 1.0
            j = 0.0
        else:
            j, margin, obs, _ = est.update(z1, z2)
            vscale = max(0.68, 1.0 - 0.32 * j)
            if j > 0.55:
                degrade_steps += 1

        v = nominal_velocity(pos, obs, margin, vscale)
        v = safety_filter(pos, v, obs, None, margin)
        pos = pos + v * DT
        obs_pos = obs_pos + obs_vel * DT
        t += DT
        if abs(obs_pos[1]) > 5.0:
            obs_vel[1] *= -1
    return dict(collided=collided, reached=reached, min_d=min_d,
                degrade_rate=degrade_steps / max(n_steps, 1))

def evaluate(method, attack, n=200, seed=0):
    rng = np.random.default_rng(seed)
    rows = [run_episode(method, attack, rng) for _ in range(n)]
    return dict(
        collision_rate=float(np.mean([r['collided'] for r in rows])),
        success_rate=float(np.mean([r['reached'] for r in rows])),
        min_dist_mean=float(np.mean([r['min_d'] for r in rows])),
        min_dist_p05=float(np.percentile([r['min_d'] for r in rows], 5)),
        degrade_rate=float(np.mean([r['degrade_rate'] for r in rows])),
    )

if __name__ == '__main__':
    attacks = ['none', 'bias', 'noise', 'dropout', 'ghost', 'spoof_jump']
    out = {}
    for attack in attacks:
        out[attack] = {
            'baseline': evaluate('baseline', attack, n=200, seed=42),
            'iacs': evaluate('iacs', attack, n=200, seed=42),
        }
    with open(os.path.join(os.path.dirname(__file__), 'iacs_rol_results.json'), 'w') as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
