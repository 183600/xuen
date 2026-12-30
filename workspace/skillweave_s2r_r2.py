#!/usr/bin/env python3
"""SkillWeave-S2R (Round 2): 契约感知的技能组合 + 校准残差仿真到现实迁移

承接 Geo-Flex-GNN (R7)：
1. 技能库：move / rotate / push / insert 四个带前置条件(Pre)与效果保证(Eff)的技能。
2. 仿真到现实残差辨识：对每个技能拟合仿射残差模型 Δ = A_k u + b_k，
   用少量真实标定轨迹做岭回归 + 保形校准(conformal)得到误差证书 γ_k。
3. 契约感知组合：沿任务技能链传播误差证书，若预测某技能前置条件不满足，
   触发纠正技能/安全中止；在线用递推最小二乘(RLS)更新模型，证书随数据收缩。
4. 对照：B1 仿真单体策略；B2 朴素技能组合；B3 域随机化(DR)鲁棒组合；
   B4 仅契约(无辨识)；B5 SkillWeave-S2R（辨识+契约+在线适应）。
"""

import time
import numpy as np

# ---------------------------------------------------------------------------
# Basic geometry / constants
# ---------------------------------------------------------------------------
SKILLS = ('move', 'rotate', 'push', 'insert')
TRANS_SKILLS = ('move', 'push', 'insert')
KP_POS = 0.35
KP_ROT = 0.50
U_MAX = 0.08
W_MAX = 0.25
MAX_STEPS_POS = 32
MAX_STEPS_ROT = 16
EPS_POS = 0.003
EPS_ROT = 0.004

PRE_PUSH_THETA = 0.04
PRE_PUSH_LAT = 0.032
CORRIDOR_W = 0.060
PRE_INSERT_POS = 0.065
PRE_INSERT_THETA = 0.035
TOL_INSERT_POS = 0.025
TOL_INSERT_THETA = 0.050


def wrap(a: float) -> float:
    return (a + np.pi) % (2.0 * np.pi) - np.pi


def perp_dist(pos: np.ndarray, goal: np.ndarray, d: np.ndarray) -> float:
    v = pos - goal
    perp = v - np.dot(v, d) * d
    return float(np.linalg.norm(perp))


# ---------------------------------------------------------------------------
# Hidden "real" robot vs simulator
# ---------------------------------------------------------------------------
class RealRobot:
    """Per-skill hidden affine actuation mismatch + noise (sim-to-real gap)."""

    def __init__(self, seed: int, noise: float = 0.008):
        self.seed = seed
        rng = np.random.default_rng(seed + 1000)
        self.noise = noise
        self.trans = {}
        for k in TRANS_SKILLS:
            s = rng.uniform(0.78, 1.22)
            phi = rng.normal(0.0, 0.12)
            c, si = np.cos(phi), np.sin(phi)
            R = np.array([[c, -si], [si, c]])
            A = s * R
            b = rng.normal(0.0, 0.035, size=2)
            self.trans[k] = (A, b)
        self.rot_g = rng.uniform(0.80, 1.20)
        self.rot_b = rng.normal(0.0, 0.030)

    def drift(self, step: int):
        rng = np.random.default_rng(self.seed * 100000 + step)
        for k in TRANS_SKILLS:
            A, b = self.trans[k]
            A = A * (1.0 + 0.0025 * rng.normal())
            b = b + rng.normal(0.0, 0.0006, size=2)
            self.trans[k] = (A, b)
        self.rot_g *= (1.0 + 0.0025 * rng.normal())
        self.rot_b += rng.normal(0.0, 0.0006)

    def step_trans(self, skill: str, u: np.ndarray, rng: np.random.Generator):
        A, b = self.trans[skill]
        return A @ u + b + rng.normal(0.0, self.noise, size=2)

    def step_rot(self, v: float, rng: np.random.Generator):
        return self.rot_g * v + self.rot_b + rng.normal(0.0, self.noise * 0.5)


# ---------------------------------------------------------------------------
# Linear residual model with RLS sufficient statistics
# ---------------------------------------------------------------------------
class LinModel:
    """Δ = W^T [x,1] fitted with ridge; supports online RLS-style accumulation."""

    def __init__(self, dim_in: int, dim_out: int, ridge: float = 1e-3,
                 forget: float = 1.0):
        self.d = dim_in
        self.o = dim_out
        self.ridge = ridge
        self.forget = forget
        self.S = ridge * np.eye(dim_in)
        self.T = np.zeros((dim_in, dim_out))
        self.sigma2 = np.ones(dim_out) * 6.4e-5
        self.count = 0

    def add(self, X: np.ndarray, Y: np.ndarray):
        if len(X) == 0:
            return
        self.S = self.forget * self.S + X.T @ X
        self.T = self.forget * self.T + X.T @ Y
        W = self.params()
        res = Y - X @ W
        batch = np.mean(res ** 2, axis=0)
        if self.count == 0:
            self.sigma2 = batch
        else:
            self.sigma2 = 0.95 * self.sigma2 + 0.05 * batch
        self.count += len(X)

    def params(self) -> np.ndarray:
        return np.linalg.solve(self.S, self.T)

    def invS(self) -> np.ndarray:
        return np.linalg.inv(self.S)

    def pred_std(self, x: np.ndarray) -> float:
        P = self.invS()
        var = float(x @ P @ x)
        return float(np.sqrt(np.mean(self.sigma2)) * np.sqrt(max(var, 0.0) * self.o))


# ---------------------------------------------------------------------------
# Skill execution
# ---------------------------------------------------------------------------
def run_skill(skill, spec, state, robot, ctrl, rng, sim=False):
    """Execute one skill. Returns (new_state, transitions, violation, steps)."""
    pos = np.array(state[:2], dtype=float)
    theta = float(state[2])
    trans = []
    last_x = None
    viol = 0
    steps = 0

    if skill in ('move', 'insert'):
        goal = spec['goal_pos']
        n_steps = MAX_STEPS_POS if skill == 'move' else 40
        for t in range(n_steps):
            err = goal - pos
            if np.linalg.norm(err) < EPS_POS:
                break
            u_des = KP_POS * err
            nrm = np.linalg.norm(u_des)
            if nrm > U_MAX:
                u_des = u_des * (U_MAX / nrm)
            u_cmd = ctrl.cmd_trans(skill, u_des)
            if sim:
                delta = u_des
            else:
                delta = robot.step_trans(skill, u_cmd, rng)
                trans.append((np.array([u_cmd[0], u_cmd[1], 1.0]), delta))
            last_x = np.array([u_cmd[0], u_cmd[1], 1.0])
            pos = pos + delta
            steps += 1

    elif skill == 'rotate':
        goal = spec['goal_theta']
        for t in range(MAX_STEPS_ROT):
            e = wrap(goal - theta)
            if abs(e) < EPS_ROT:
                break
            v_des = KP_ROT * e
            v_des = float(np.clip(v_des, -W_MAX, W_MAX))
            v_cmd = ctrl.cmd_rot(v_des)
            if sim:
                delta = v_des
            else:
                delta = robot.step_rot(v_cmd, rng)
                trans.append((np.array([v_cmd, 1.0]), np.array([delta])))
            last_x = np.array([v_cmd, 1.0])
            theta = wrap(theta + delta)
            steps += 1

    elif skill == 'push':
        goal = spec['goal_pos']
        d = spec['dir']
        n_steps = 40
        for t in range(n_steps):
            proj = float(np.dot(goal - pos, d))
            if abs(proj) < EPS_POS:
                break
            u_des = np.clip(KP_POS * proj, -U_MAX, U_MAX) * d
            if not sim and hasattr(ctrl, 'shield_push'):
                u_des = ctrl.shield_push(pos, spec, u_des)
            u_cmd = ctrl.cmd_trans(skill, u_des)
            if sim:
                delta = u_des
            else:
                delta = robot.step_trans(skill, u_cmd, rng)
                trans.append((np.array([u_cmd[0], u_cmd[1], 1.0]), delta))
            last_x = np.array([u_cmd[0], u_cmd[1], 1.0])
            pos = pos + delta
            steps += 1
            if not sim and perp_dist(pos, spec['start_pos'], d) > CORRIDOR_W:
                viol = 1
                break

    return (np.array([pos[0], pos[1], theta]), trans, last_x, viol, steps)


# ---------------------------------------------------------------------------
# Controller objects
# ---------------------------------------------------------------------------
class NominalController:
    """No residual compensation; optional integral action for DR baseline."""

    def __init__(self, integral: bool = False, scale: float = 1.0):
        self.integral = integral
        self.scale = scale
        self.acc_t = np.zeros(2)
        self.acc_r = 0.0

    def reset(self):
        self.acc_t = np.zeros(2)
        self.acc_r = 0.0

    def cmd_trans(self, skill, u_des):
        if self.integral:
            self.acc_t += 0.20 * u_des
            u = self.scale * u_des + 0.15 * self.acc_t
            n = np.linalg.norm(u)
            if n > U_MAX * 2.5:
                u *= (U_MAX * 2.5) / n
            return u
        return u_des

    def cmd_rot(self, v_des):
        if self.integral:
            self.acc_r += 0.20 * v_des
            v = self.scale * v_des + 0.15 * self.acc_r
            return float(np.clip(v, -W_MAX * 2.5, W_MAX * 2.5))
        return v_des


class LearnedController:
    """Affine residual compensation built from calibrated models."""

    def __init__(self):
        self.mT = {k: LinModel(3, 2, ridge=1e-4, forget=0.995) for k in TRANS_SKILLS}
        self.mR = LinModel(2, 1, ridge=1e-4, forget=0.995)
        # absolute conformal effect certificates gamma0 and reference trace
        self.g0T = {k: 0.03 for k in TRANS_SKILLS}
        self.g0R = 0.02
        self.tr0T = {k: 1.0 for k in TRANS_SKILLS}
        self.tr0R = 1.0
        self.last_predT = {k: 0.0 for k in TRANS_SKILLS}
        self.last_predR = 0.0

    def reset(self):
        pass

    def cmd_trans(self, skill, u_des):
        W = self.mT[skill].params()
        A = W[:2, :].T
        b = W[2, :]
        try:
            u_cmd = np.linalg.solve(A, u_des - b)
        except np.linalg.LinAlgError:
            u_cmd = u_des
        n = np.linalg.norm(u_cmd)
        lim = U_MAX * 3.0
        if n > lim:
            u_cmd = u_cmd * (lim / n)
        self.last_predT[skill] = self.mT[skill].pred_std(
            np.array([u_cmd[0], u_cmd[1], 1.0]))
        return u_cmd

    def cmd_rot(self, v_des):
        W = self.mR.params()
        g = float(W[0, 0])
        b = float(W[1, 0])
        if abs(g) < 1e-3:
            v_cmd = v_des
        else:
            v_cmd = (v_des - b) / g
        v_cmd = float(np.clip(v_cmd, -W_MAX * 2.5, W_MAX * 2.5))
        self.last_predR = self.mR.pred_std(np.array([v_cmd, 1.0]))
        return v_cmd

    def shield_push(self, pos, spec, u_des):
        d = spec['dir']
        v = pos - spec['goal_pos']
        perp = v - np.dot(v, d) * d
        if self.cert_trans('push') > 0.05 * CORRIDOR_W:
            u = u_des - 0.80 * perp
            n = np.linalg.norm(u)
            if n > U_MAX:
                u = u * (U_MAX / n)
            return u
        return u_des

    def absorb(self, skill, trans):
        if skill in TRANS_SKILLS:
            if trans:
                X = np.array([t[0] for t in trans])
                Y = np.array([t[1] for t in trans])
                self.mT[skill].add(X, Y)
        else:
            if trans:
                X = np.array([t[0] for t in trans])
                Y = np.array([t[1] for t in trans])
                self.mR.add(X, Y)

    def cert_trans(self, skill):
        m = self.mT[skill]
        tr = float(np.trace(m.invS()))
        ratio = np.sqrt(max(tr, 1e-9) / max(self.tr0T[skill], 1e-9))
        return float(self.g0T[skill] * max(min(ratio, 1.0), 0.35))

    def cert_rot(self):
        tr = float(np.trace(self.mR.invS()))
        ratio = np.sqrt(max(tr, 1e-9) / max(self.tr0R, 1e-9))
        return float(self.g0R * max(min(ratio, 1.0), 0.35))


# ---------------------------------------------------------------------------
# Task generation & evaluation
# ---------------------------------------------------------------------------
def make_task(rng: np.random.Generator):
    p = rng.uniform(-0.12, 0.12, size=2)
    theta = 0.0
    seq = []
    stage = p + rng.uniform(-0.08, 0.08, size=2)
    seq.append(('move', {'goal_pos': stage.copy()}))
    p = stage.copy()
    n_push = int(rng.integers(1, 3))
    last_theta = theta
    for i in range(n_push):
        ang = rng.uniform(-1.1, 1.1)
        d = np.array([np.cos(ang), np.sin(ang)])
        length = rng.uniform(0.28, 0.50)
        goal = p + length * d
        seq.append(('rotate', {'goal_theta': ang}))
        seq.append(('push', {'goal_pos': goal.copy(), 'dir': d.copy(),
                             'start_pos': p.copy()}))
        p = goal.copy()
        last_theta = ang
    seq.append(('insert', {'goal_pos': p.copy(), 'goal_theta': last_theta}))
    return {'start': np.array([p[0] * 0 + stage[0] * 0, 0.0, 0.0]),
            'seq': seq, 'final': p.copy(), 'final_theta': last_theta}


def precond_ok(skill, state, spec):
    pos = state[:2]
    theta = state[2]
    if skill == 'push':
        err_t = abs(wrap(theta - np.arctan2(spec['dir'][1], spec['dir'][0])))
        lat = perp_dist(pos, spec['goal_pos'], spec['dir'])
        return err_t <= PRE_PUSH_THETA and lat <= PRE_PUSH_LAT
    if skill == 'insert':
        err_p = np.linalg.norm(pos - spec['goal_pos'])
        err_t = abs(wrap(theta - spec['goal_theta']))
        return err_p <= PRE_INSERT_POS and err_t <= PRE_INSERT_THETA
    return True


def run_task(task, robot, ctrl, rng, sim=False, contract=False,
             repair_limit=2, max_corrective=None, precond_margin=0.0):
    state = np.array([0.0, 0.0, 0.0])
    violations = 0
    steps_total = 0
    skill_calls = 0
    max_corrective = repair_limit if max_corrective is None else max_corrective
    ctrl.reset()

    for skill, spec in task['seq']:
        if contract and not sim:
            ctrl.reset()
            tries = 0
            while not precond_ok(skill, state, spec) and tries < max_corrective:
                # corrective skill: realign orientation / reposition
                if skill == 'push':
                    err_t = abs(wrap(state[2] - np.arctan2(
                        spec['dir'][1], spec['dir'][0])))
                    lat = perp_dist(state[:2], spec['goal_pos'], spec['dir'])
                    if err_t > PRE_PUSH_THETA * 0.6:
                        cs = ('rotate', {'goal_theta': np.arctan2(
                            spec['dir'][1], spec['dir'][0])})
                    elif lat > PRE_PUSH_LAT * 0.6:
                        cs = ('move', {'goal_pos': spec['start_pos']})
                    else:
                        cs = ('rotate', {'goal_theta': np.arctan2(
                            spec['dir'][1], spec['dir'][0])})
                elif skill == 'insert':
                    err_p = np.linalg.norm(state[:2] - spec['goal_pos'])
                    err_t = abs(wrap(state[2] - spec['goal_theta']))
                    if err_p > PRE_INSERT_POS * 0.6:
                        cs = ('move', {'goal_pos': spec['goal_pos']})
                    else:
                        cs = ('rotate', {'goal_theta': spec['goal_theta']})
                else:
                    break
                cctrl = ctrl
                ctrl.reset()
                state, tr, _, v, st = run_skill(
                    cs[0], cs[1], state, robot, cctrl, rng, sim=False)
                if hasattr(ctrl, 'absorb'):
                    ctrl.absorb(cs[0], tr)
                if cs[0] == 'rotate' and hasattr(ctrl, 'cR') and \
                        hasattr(ctrl, 'last_predR'):
                    # keep certificate factor updated lazily
                    pass
                violations += v
                steps_total += st
                tries += 1
                if v:
                    break
            if not precond_ok(skill, state, spec):
                # safety abort (counts as failure, not collision)
                return {'success': False, 'violations': violations,
                        'steps': steps_total, 'skills': skill_calls,
                        'aborted': True}

        if not contract:
            ctrl.reset()
            if not sim and not precond_ok(skill, state, spec):
                violations += 1
        state, tr, _, v, st = run_skill(skill, spec, state, robot, ctrl, rng, sim=sim)
        if not sim and hasattr(ctrl, 'absorb'):
            ctrl.absorb(skill, tr)
        violations += v
        steps_total += st
        skill_calls += 1

    final = task['final']
    err_p = float(np.linalg.norm(state[:2] - final))
    err_t = abs(wrap(state[2] - task['final_theta']))
    success = (err_p <= TOL_INSERT_POS and err_t <= TOL_INSERT_THETA
               and violations == 0)
    return {'success': bool(success), 'violations': violations,
            'steps': steps_total, 'skills': skill_calls,
            'aborted': False, 'err_p': err_p, 'err_t': err_t}


# ---------------------------------------------------------------------------
# Calibration for SkillWeave-S2R
# ---------------------------------------------------------------------------
def calibrate(robot, rng, n_id_roll=4, n_cal=20, alpha=0.10):
    ctrl = LearnedController()
    # --- phase 1: small identification rollouts (random excitation) ---
    id_trans = {k: [] for k in TRANS_SKILLS}
    id_rot = []
    for k in TRANS_SKILLS:
        for r in range(n_id_roll):
            for t in range(8):
                ang = rng.uniform(0, 2 * np.pi)
                mag = rng.uniform(0.015, 0.06)
                u_des = mag * np.array([np.cos(ang), np.sin(ang)])
                delta = robot.step_trans(k, u_des, rng)
                id_trans[k].append((np.array([u_des[0], u_des[1], 1.0]), delta))
    for r in range(n_id_roll):
        for t in range(8):
            v = rng.uniform(-0.12, 0.12)
            delta = robot.step_rot(v, rng)
            id_rot.append((np.array([v, 1.0]), np.array([delta])))

    for k in TRANS_SKILLS:
        if id_trans[k]:
            X = np.array([t[0] for t in id_trans[k]])
            Y = np.array([t[1] for t in id_trans[k]])
            ctrl.mT[k].add(X, Y)
    if id_rot:
        X = np.array([t[0] for t in id_rot])
        Y = np.array([t[1] for t in id_rot])
        ctrl.mR.add(X, Y)

    # --- phase 2: conformal calibration executions (freeze model) ---
    errors = {k: [] for k in TRANS_SKILLS}
    errors_r = []
    for k in TRANS_SKILLS:
        for r in range(n_cal):
            p = rng.uniform(-0.25, 0.25, size=2)
            target = p + rng.uniform(-0.32, 0.32, size=2)
            if k == 'push':
                d = target - p
                d = d / max(np.linalg.norm(d), 1e-9)
                spec = {'goal_pos': target, 'dir': d, 'start_pos': p.copy()}
            else:
                spec = {'goal_pos': target}
            state = np.array([p[0], p[1], 0.0])
            ctrl_copy = LearnedController()
            for kk in TRANS_SKILLS:
                ctrl_copy.mT[kk].S = ctrl.mT[kk].S.copy()
                ctrl_copy.mT[kk].T = ctrl.mT[kk].T.copy()
                ctrl_copy.mT[kk].sigma2 = ctrl.mT[kk].sigma2.copy()
                ctrl_copy.mT[kk].count = ctrl.mT[kk].count
            ctrl_copy.mR.S = ctrl.mR.S.copy()
            ctrl_copy.mR.T = ctrl.mR.T.copy()
            ctrl_copy.mR.sigma2 = ctrl.mR.sigma2.copy()
            ctrl_copy.mR.count = ctrl.mR.count
            ns, tr, last_x, v, st = run_skill(
                k, spec, state, robot, ctrl_copy, rng, sim=False)
            err = np.linalg.norm(ns[:2] - target)
            errors[k].append(err)
    for r in range(n_cal):
        th = rng.uniform(-1.0, 1.0)
        target = rng.uniform(-1.0, 1.0)
        state = np.array([0.0, 0.0, th])
        ctrl_copy = LearnedController()
        ctrl_copy.mR.S = ctrl.mR.S.copy()
        ctrl_copy.mR.T = ctrl.mR.T.copy()
        ctrl_copy.mR.sigma2 = ctrl.mR.sigma2.copy()
        ctrl_copy.mR.count = ctrl.mR.count
        ns, tr, last_x, v, st = run_skill(
            'rotate', {'goal_theta': target}, state, robot, ctrl_copy,
            rng, sim=False)
        errors_r.append(abs(wrap(ns[2] - target)))

    def conf_quantile(vals, alpha, n_cal):
        vals = np.sort(np.array(vals))
        level = min(1.0, np.ceil((n_cal + 1) * (1 - alpha)) / n_cal)
        idx = int(np.clip(np.ceil(level * len(vals)) - 1, 0, len(vals) - 1))
        return float(vals[idx])

    for k in TRANS_SKILLS:
        ctrl.g0T[k] = conf_quantile(errors[k], alpha, n_cal)
        ctrl.tr0T[k] = float(np.trace(ctrl.mT[k].invS()))
    ctrl.g0R = conf_quantile(errors_r, alpha, n_cal)
    ctrl.tr0R = float(np.trace(ctrl.mR.invS()))
    return ctrl


# ---------------------------------------------------------------------------
# Baselines
# ---------------------------------------------------------------------------
def eval_monolithic(task, robot, rng):
    """B1: single sim-trained P controller straight to final pose."""
    state = np.array([0.0, 0.0, 0.0])
    ctrl = NominalController()
    final = task['final']
    # move straight to final position
    pos = state[:2]
    for t in range(60):
        err = final - pos
        if np.linalg.norm(err) < EPS_POS:
            break
        u = KP_POS * err
        n = np.linalg.norm(u)
        if n > U_MAX:
            u *= U_MAX / n
        pos = pos + robot.step_trans('move', u, rng)
    theta = state[2]
    for t in range(30):
        e = wrap(task['final_theta'] - theta)
        if abs(e) < EPS_ROT:
            break
        v = float(np.clip(KP_ROT * e, -W_MAX, W_MAX))
        theta = wrap(theta + robot.step_rot(v, rng))
    err_p = float(np.linalg.norm(pos - final))
    err_t = abs(wrap(theta - task['final_theta']))
    success = err_p <= TOL_INSERT_POS and err_t <= TOL_INSERT_THETA
    return {'success': bool(success), 'violations': 0, 'steps': 90,
            'skills': 1, 'aborted': False}


def eval_naive(task, robot, rng):
    """B2: execute skill chain with nominal controllers, no contracts."""
    ctrl = NominalController()
    state = np.array([0.0, 0.0, 0.0])
    violations = 0
    steps = 0
    for skill, spec in task['seq']:
        # count true precondition breaches
        if not precond_ok(skill, state, spec):
            violations += 1
        state, tr, lx, v, st = run_skill(
            skill, spec, state, robot, ctrl, rng, sim=False)
        violations += v
        steps += st
    err_p = float(np.linalg.norm(state[:2] - task['final']))
    err_t = abs(wrap(state[2] - task['final_theta']))
    success = (err_p <= TOL_INSERT_POS and err_t <= TOL_INSERT_THETA
               and violations == 0)
    return {'success': bool(success), 'violations': violations,
            'steps': steps, 'skills': len(task['seq']), 'aborted': False}


def eval_dr(task, robot, rng):
    """B3: domain-randomized robust controller (integral + low gain)."""
    ctrl = NominalController(integral=True, scale=0.55)
    state = np.array([0.0, 0.0, 0.0])
    violations = 0
    steps = 0
    for skill, spec in task['seq']:
        ctrl.reset()
        if not precond_ok(skill, state, spec):
            violations += 1
        state, tr, lx, v, st = run_skill(
            skill, spec, state, robot, ctrl, rng, sim=False)
        violations += v
        steps += st
    err_p = float(np.linalg.norm(state[:2] - task['final']))
    err_t = abs(wrap(state[2] - task['final_theta']))
    success = (err_p <= TOL_INSERT_POS and err_t <= TOL_INSERT_THETA
               and violations == 0)
    return {'success': bool(success), 'violations': violations,
            'steps': steps, 'skills': len(task['seq']), 'aborted': False}


# ---------------------------------------------------------------------------
# Main experiment
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    seeds = [0, 1, 2, 3, 4]
    n_tasks = 80
    methods = ['B1 Mono-Sim', 'B2 Naive-Comp', 'B3 DR-Robust',
               'B4 Contract-Only', 'B5 ID-NoContract',
               'B6 SkillWeave-S2R']
    agg = {m: {'succ': [], 'viol': [], 'steps': [], 'abort': []}
           for m in methods}
    sim_sr = []
    on_curve = np.zeros((len(seeds), n_tasks))
    fr_curve = np.zeros((len(seeds), n_tasks))

    for si, seed in enumerate(seeds):
        robot = RealRobot(seed)
        tasks = [make_task(np.random.default_rng(seed * 10000 + i))
                 for i in range(n_tasks)]
        ctrl_learned = calibrate(robot, np.random.default_rng(seed + 900))
        ctrl_nocontract = calibrate(robot, np.random.default_rng(seed + 900))
        ctrl_contract = NominalController()

        # frozen-calibration ablation robot (same initial model, no absorb)
        robot_fr = RealRobot(seed)
        ctrl_fr = calibrate(robot_fr, np.random.default_rng(seed + 900))
        ctrl_fr.absorb = lambda *a, **k: None

        res = {m: [] for m in methods}
        fr_succ = []
        for ti, task in enumerate(tasks):
            r = np.random.default_rng(seed * 7919 + ti)
            res['B1 Mono-Sim'].append(eval_monolithic(task, robot, r))
            r = np.random.default_rng(seed * 7919 + ti)
            res['B2 Naive-Comp'].append(eval_naive(task, robot, r))
            r = np.random.default_rng(seed * 7919 + ti)
            res['B3 DR-Robust'].append(run_task(
                task, robot, NominalController(integral=True, scale=0.55), r,
                sim=False, contract=True, repair_limit=2))
            r = np.random.default_rng(seed * 7919 + ti)
            res['B4 Contract-Only'].append(run_task(
                task, robot, ctrl_contract, r, sim=False, contract=True,
                repair_limit=2))
            r = np.random.default_rng(seed * 7919 + ti)
            res['B5 ID-NoContract'].append(run_task(
                task, robot, ctrl_nocontract, r, sim=False, contract=False))
            r = np.random.default_rng(seed * 7919 + ti)
            out5 = run_task(task, robot, ctrl_learned, r, sim=False,
                            contract=True, repair_limit=2)
            res['B6 SkillWeave-S2R'].append(out5)
            on_curve[si, ti] = float(out5['success'])

            # frozen ablation on identical drifted robot schedule
            r = np.random.default_rng(seed * 7919 + ti)
            outf = run_task(task, robot_fr, ctrl_fr, r, sim=False,
                            contract=True, repair_limit=2)
            fr_succ.append(float(outf['success']))
            fr_curve[si, ti] = float(outf['success'])

            robot.drift(ti)
            robot_fr.drift(ti)

            # nominal simulator feasibility (ideal dynamics)
            if ti == 0:
                rsim = np.random.default_rng(seed + 123)
                so = run_task(task, robot, NominalController(), rsim,
                              sim=True, contract=False)
                sim_sr.append(float(so['success']))

        for m in methods:
            arr = res[m]
            agg[m]['succ'].append(np.mean([x['success'] for x in arr]))
            agg[m]['viol'].append(np.mean([x['violations'] > 0 for x in arr]))
            agg[m]['steps'].append(np.mean([x['steps'] for x in arr]))
            agg[m]['abort'].append(np.mean([x.get('aborted', False) for x in arr]))

    print('=' * 82)
    print(f'SkillWeave-S2R (Round 2) | {len(seeds)} robots x {n_tasks} tasks '
          f'(with slow sim-to-real drift)')
    print('=' * 82)
    print(f'{"Method":<22}{"Real SR":>16}{"Violation":>14}{"Abort":>10}{"Steps":>10}')
    print('-' * 82)
    for m in methods:
        sr = np.array(agg[m]['succ']) * 100
        vi = np.array(agg[m]['viol']) * 100
        ab = np.array(agg[m]['abort']) * 100
        st = np.array(agg[m]['steps'])
        print(f'{m:<22}{sr.mean():>7.1f} ± {sr.std():<5.1f}'
              f'{vi.mean():>8.1f} ± {vi.std():<4.1f}'
              f'{ab.mean():>7.1f}%{st.mean():>8.1f}')
    print(f'\nNominal simulator feasibility (ideal dynamics): '
          f'{np.mean(sim_sr)*100:.1f}%')

    print('\nOnline adaptation curve (B6 success rate per 20-task block):')
    print('  block        ' + ''.join(f'  T{i*20:>2d}-{(i+1)*20:<2d}'
                                      for i in range(4)))
    print('  B6 online    ' + ''.join(
        f'{on_curve[:, j*20:(j+1)*20].mean()*100:>8.1f}%' for j in range(4)))
    print('  B6 frozen    ' + ''.join(
        f'{fr_curve[:, j*20:(j+1)*20].mean()*100:>8.1f}%' for j in range(4)))
    print(f'  overall online {on_curve.mean()*100:.1f}% vs '
          f'frozen {fr_curve.mean()*100:.1f}%')

    # calibration certificate summary (mean over robots)
    g0s = {k: [] for k in TRANS_SKILLS}
    g0r = []
    for seed in seeds:
        robot = RealRobot(seed)
        ctrl = calibrate(robot, np.random.default_rng(seed + 900))
        for k in TRANS_SKILLS:
            g0s[k].append(ctrl.g0T[k])
        g0r.append(ctrl.g0R)
    print('\nCalibrated effect certificates gamma0 (90% conformal):')
    for k in TRANS_SKILLS:
        print(f'  {k:<8}: {np.mean(g0s[k]):.4f}')
    print(f'  rotate  : {np.mean(g0r):.4f}')

    print(f'\nElapsed: {time.time() - t0:.2f}s')


if __name__ == '__main__':
    main()
