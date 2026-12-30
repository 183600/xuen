#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""COOP-PARD v2 — 多机协同 x 产学研协同 的机制自检（合成环境）

三层协同：
  L1 本体协同：双臂+躯干多智能体（角色分配/编队约束/避碰/事件总线/稳定门控）
  L2 机群协同：N 端口共享无状态推理后端 + 每端口状态隔离 + 延迟协同调度
  L3 机构协同：官方演示 / 学术先验 / 研究仿真 三源数据的 provenance-aware 校准与集成
说明：全部为合成/代理模型，只验证机制方向，不代表 G1 真机数值。
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

RNG_SEED = 20261230
ANCHOR = 0.25
CONTACT_R = 0.18
ARM_STEP = 0.30          # 单步最大位移（speed=1）
COLLIDE_R = 0.16
SPLIT_R = 0.12           # 保持夹持时臂间距偏离 0.5 的容忍

# =====================================================================
# L1 双臂-躯干协同（intra-body multi-agent）
# =====================================================================

BI_CREDIT = {"approach_l": 10, "approach_r": 10, "dual_grasp": 25,
             "transport": 30, "place": 25}


@dataclass
class BiEnv:
    rng: np.random.Generator
    p_perturb: float
    max_steps: int = 160

    def reset(self) -> None:
        r = self.rng
        self.obj = r.uniform(-1.8, 1.8, size=2)
        self.goal = r.uniform(1.2, 2.4, size=2)
        self.arm_l = np.array([-1.0, -0.8])
        self.arm_r = np.array([1.0, -0.8])
        self.holding = False
        self.fell = False
        self.occl = 0
        self.tilt = 0.0
        self.t = 0
        self.done_ok = False
        self.score = 0.0
        self.credited: set = set()
        self.events: List[Tuple[int, str, float]] = []
        self.collisions = 0
        self.drops = 0
        self.gate_on = False

    def anchors(self, obj: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
        o = self.obj if obj is None else obj
        return o + np.array([-ANCHOR, 0.0]), o + np.array([ANCHOR, 0.0])

    def observe(self) -> Dict[str, object]:
        r = self.rng
        seen = self.occl <= 0
        return {
            "arm_l": self.arm_l.copy(),
            "arm_r": self.arm_r.copy(),
            "obj": self.obj.copy() if seen else None,
            "goal": self.goal.copy(),
            "holding_meas": float((1.0 if self.holding else 0.0) + r.normal(0, 0.04)),
            "tilt": float(min(1.2, self.tilt + r.normal(0, 0.03))),
            "fell": self.fell,
        }

    def _credit(self, k: str) -> None:
        if k not in self.credited:
            self.credited.add(k)
            self.score += BI_CREDIT[k]

    def step(self, act_l: np.ndarray, act_r: np.ndarray,
             close_l: bool, close_r: bool, speed: float,
             gate: bool = False) -> None:
        if self.done_ok or self.fell or self.t >= self.max_steps:
            return
        speed = float(np.clip(speed, 0.0, 1.0))
        self.gate_on = gate
        self.arm_l = np.clip(self.arm_l + np.clip(act_l, -1, 1) * ARM_STEP * speed, -3.2, 3.2)
        self.arm_r = np.clip(self.arm_r + np.clip(act_r, -1, 1) * ARM_STEP * speed, -3.2, 3.2)
        sep = float(np.linalg.norm(self.arm_l - self.arm_r))
        if sep < COLLIDE_R:
            self.collisions += 1
            self.events.append((self.t, "ARM_COLLISION", sep))
            if self.holding:
                self.holding = False
                self.drops += 1
                self.obj = self.obj + self.rng.normal(0, 0.15, size=2)

        al, ar = self.anchors()
        dl = float(np.linalg.norm(self.arm_l - al))
        dr = float(np.linalg.norm(self.arm_r - ar))
        if dl < CONTACT_R:
            self._credit("approach_l")
        if dr < CONTACT_R:
            self._credit("approach_r")

        if not self.holding:
            if close_l and close_r and dl < CONTACT_R and dr < CONTACT_R and 0.32 < sep < 0.68:
                self.holding = True
                self._credit("dual_grasp")
        else:
            if (not close_l) or (not close_r):
                self.holding = False
                if float(np.linalg.norm(self.obj - self.goal)) < 0.35:
                    self.done_ok = True
                    self._credit("place")
            else:
                if abs(sep - 0.5) > SPLIT_R:
                    self.holding = False
                    self.drops += 1
                    self.events.append((self.t, "FORMATION_SPLIT", sep))
                else:
                    self.obj = 0.5 * (self.arm_l + self.arm_r)
                    if float(np.linalg.norm(self.obj - self.goal)) < 0.40:
                        self._credit("transport")

        if self.holding and float(np.linalg.norm(self.obj - self.goal)) < 0.35:
            self._credit("transport")

        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.40:
                if self.holding:
                    p_drop = (0.50 + 0.40 * speed) * (0.55 if gate else 1.0)
                    if self.rng.random() < p_drop:
                        self.holding = False
                        self.drops += 1
                        self.obj = 0.5 * (self.arm_l + self.arm_r) + self.rng.normal(0, 0.25, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    d = self.rng.normal(0, 0.8, size=2)
                    self.obj = self.obj + d
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(d))))
            elif u < 0.72:
                inc = self.rng.uniform(0.20, 0.45) * (0.65 if gate else 1.0)
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self.fell = True
                    self.holding = False
                    self.events.append((self.t, "FALL", self.tilt))
            else:
                self.occl = 6
                self.events.append((self.t, "OCCL", 6.0))

        self.tilt = max(0.0, self.tilt - (0.055 if speed < 0.5 else 0.02))
        if self.occl > 0:
            self.occl -= 1
        self.t += 1


def _dir(to: np.ndarray, frm: np.ndarray) -> np.ndarray:
    d = to - frm
    n = float(np.linalg.norm(d))
    return d / n if n > 1e-9 else np.zeros(2)


def _move_arm(cur: np.ndarray, anchor: np.ndarray, speed: float) -> np.ndarray:
    d = anchor - cur
    n = float(np.linalg.norm(d))
    if n < 1e-9:
        return np.zeros(2)
    step = min(1.0, n / (ARM_STEP * max(speed, 1e-3)))
    return d / n * step


def run_bi_env(policy: str, p: float, n_eps: int = 160, seed0: int = 3000) -> Dict[str, float]:
    successes, scores, fells, colls, drops, steps = [], [], [], [], [], []
    for ep in range(n_eps):
        env = BiEnv(rng=np.random.default_rng(seed0 + 131 * ep), p_perturb=p)
        env.reset()
        r = _run_bi_episode(env, policy)
        successes.append(r["success"])
        scores.append(env.score)
        fells.append(env.fell)
        colls.append(env.collisions)
        drops.append(env.drops)
        steps.append(env.t)
    return {
        "sr": float(np.mean(successes)),
        "score": float(np.mean(scores)),
        "fall": float(np.mean(fells)),
        "collision": float(np.mean([c > 0 for c in colls])),
        "drop": float(np.mean(drops)),
        "steps": float(np.mean(steps)),
    }


def _run_bi_episode(env: BiEnv, policy: str) -> Dict[str, object]:
    """B1 独立双臂；B2 集中同步+恢复；B3 协作事件总线+门控+避碰+角色重分配。"""
    obs = env.observe()
    last_obj = obs["obj"].copy() if obs["obj"] is not None else env.obj.copy()
    phase = "approach"
    blind_left = 4
    held_seen = False
    mode_left = 0
    mode = "main"
    last_close = (False, False)
    last_act = (np.zeros(2), np.zeros(2))
    prev_obj = last_obj.copy()

    while env.t < env.max_steps and not env.done_ok and not env.fell:
        o = env.observe() if False else obs
        vis = o["obj"] is not None
        if vis:
            cur_obj = o["obj"].copy()
            if policy in ("B2", "B3"):
                jump = float(np.linalg.norm(cur_obj - prev_obj))
                if jump > 0.55 and not env.holding:
                    if policy == "B3":
                        phase, mode, mode_left = "approach", "re_perceive", 2
                    else:
                        phase = "approach"
                    env.events.append((env.t, "DET_OBJ_MOVED", jump)) if False else None
            prev_obj = cur_obj.copy()
            last_obj = cur_obj.copy()
        else:
            cur_obj = last_obj.copy()

        tilt = o["tilt"]
        holding = o["holding_meas"] > 0.5
        if holding:
            held_seen = True

        act_l = np.zeros(2)
        act_r = np.zeros(2)
        close_l = close_r = False
        speed = 1.0
        gate = False

        if policy == "B1":
            # 独立双臂：各自追自己一侧锚点；盲计时进入运输；无事件响应/门控/避碰
            if phase == "approach":
                al, ar = env.anchors(cur_obj)
                if vis:
                    act_l = _move_arm(o["arm_l"], al, 1.0)
                    act_r = _move_arm(o["arm_r"], ar, 1.0)
                else:
                    act_l = last_act[0]
                    act_r = last_act[1]
                dl = float(np.linalg.norm(o["arm_l"] - al))
                dr = float(np.linalg.norm(o["arm_r"] - ar))
                close_l = dl < CONTACT_R
                close_r = dr < CONTACT_R
                if close_l and close_r:
                    phase = "blind_close"
                    blind_left = 4
            elif phase == "blind_close":
                close_l = close_r = True
                blind_left -= 1
                if blind_left <= 0:
                    phase = "transport"
            elif phase == "transport":
                close_l = close_r = True
                gl = o["goal"] + np.array([-ANCHOR, 0.0])
                gr = o["goal"] + np.array([ANCHOR, 0.0])
                act_l = _move_arm(o["arm_l"], gl, 1.0)
                act_r = _move_arm(o["arm_r"], gr, 1.0)
                if float(np.linalg.norm(cur_obj - o["goal"])) < 0.35:
                    phase = "place"
            else:  # place
                close_l = close_r = False
                if float(np.linalg.norm(cur_obj - o["goal"])) < 0.35:
                    phase = "done"

        else:  # B2 / B3
            if policy == "B3" and mode == "re_perceive":
                mode_left -= 1
                if mode_left <= 0 and vis:
                    mode = "main"
            if policy == "B2" and not vis:
                # 短期滑行最多 4 步，之后暂停
                if mode == "main":
                    mode, mode_left = "coast", 4
                elif mode == "coast" and mode_left > 0:
                    mode_left -= 1
                    act_l, act_r = last_act
                    close_l = close_r = True if phase in ("grasp_wait", "transport") else (False, False)
            if not vis and policy == "B2" and mode == "main" and phase == "approach":
                # 遮挡：保持不动等待重观察
                pass

            if mode == "re_perceive" or (not vis):
                # B3 遮挡：停/慢速等待视觉恢复；若已握持则靠本体保持
                if env.holding:
                    close_l = close_r = True
                    al, ar = env.anchors()
                    # 保持编队，朝目标缓慢移动
                    gl = o["goal"] + np.array([-ANCHOR, 0.0])
                    gr = o["goal"] + np.array([ANCHOR, 0.0])
                    act_l = _dir(gl, o["arm_l"]) * 0.5
                    act_r = _dir(gr, o["arm_r"]) * 0.5
                    speed = 0.5
                else:
                    act_l = act_r = np.zeros(2)
                    speed = 0.0
            else:
                al, ar = env.anchors(cur_obj)
                if policy == "B3":
                    # 角色重分配：仅未握持时按最小总距离匹配 (左/右) <-> (锚点 A/B)
                    if phase == "approach" and not env.holding:
                        if np.linalg.norm(o["arm_l"] - al) + np.linalg.norm(o["arm_r"] - ar) > \
                           np.linalg.norm(o["arm_l"] - ar) + np.linalg.norm(o["arm_r"] - al):
                            al, ar = ar, al
                    # 避碰：臂间距过近时加排斥分量
                    d_lr = o["arm_r"] - o["arm_l"]
                    sep = float(np.linalg.norm(d_lr))
                    rep = np.zeros(2)
                    if 1e-6 < sep < 0.30:
                        rep = d_lr / sep * (0.30 - sep) * 2.0

                if phase == "approach":
                    dl = float(np.linalg.norm(o["arm_l"] - al))
                    dr = float(np.linalg.norm(o["arm_r"] - ar))
                    speed = 1.0
                    if policy == "B3" and tilt > 0.35:
                        gate, speed = True, 0.45
                    act_l = _move_arm(o["arm_l"], al, speed)
                    act_r = _move_arm(o["arm_r"], ar, speed)
                    if policy == "B3":
                        act_l = np.clip(act_l - rep, -1, 1)
                        act_r = np.clip(act_r + rep, -1, 1)
                    if dl < CONTACT_R and dr < CONTACT_R:
                        close_l = close_r = True
                        phase = "grasp_wait"
                    else:
                        close_l = dl < CONTACT_R
                        close_r = dr < CONTACT_R

                elif phase == "grasp_wait":
                    close_l = close_r = True
                    if policy == "B3" and tilt > 0.35:
                        gate, speed = True, 0.45
                    if holding:
                        phase = "transport"
                    else:
                        # 微调回接触半径；超时后重试
                        if not vis:
                            mode, mode_left = "re_perceive", 2
                        else:
                            act_l = _move_arm(o["arm_l"], al, 0.6)
                            act_r = _move_arm(o["arm_r"], ar, 0.6)
                            speed = 0.6
                            if env.t - 0 > 0 and (env.t % 30 == 0):
                                phase = "approach"

                elif phase == "transport":
                    close_l = close_r = True
                    if policy == "B3" and tilt > 0.35:
                        gate, speed = True, 0.4
                    if not holding:
                        phase = "approach"
                    else:
                        gl = o["goal"] + np.array([-ANCHOR, 0.0])
                        gr = o["goal"] + np.array([ANCHOR, 0.0])
                        speed = 1.0 if not gate else 0.4
                        act_l = _move_arm(o["arm_l"], gl, speed)
                        act_r = _move_arm(o["arm_r"], gr, speed)
                        if float(np.linalg.norm(cur_obj - o["goal"])) < 0.35:
                            phase = "place"

                elif phase == "place":
                    close_l = close_r = False
                    if float(np.linalg.norm(cur_obj - o["goal"])) < 0.35:
                        phase = "done"
                    else:
                        phase = "approach"
                else:
                    close_l = close_r = False

        env.step(act_l, act_r, close_l, close_r, speed, gate=gate)
        last_act = (act_l, act_r)
        last_close = (close_l, close_r)
        obs = env.observe()
        if obs["obj"] is not None:
            last_obj = obs["obj"].copy()

    return {"success": env.done_ok, "score": env.score}


# =====================================================================
# L2 机群协同推理服务（N ports, shared stateless backend）
# =====================================================================

@dataclass
class Job:
    arrival: float
    port: int
    heavy: bool
    service: float = 0.0
    start: float = 0.0
    finish: float = 0.0
    downgraded: bool = False
    batch_group: int = -1


def _simulate_fleet(mode: str, n_ports: int = 5, n_ticks: int = 400,
                    n_workers: int = 3, control_period: float = 100.0,
                    deadline: float = 120.0, seed: int = 77) -> Dict[str, float]:
    rng = np.random.default_rng(seed)
    jobs: List[Job] = []
    for k in range(n_ticks):
        for p in range(n_ports):
            jobs.append(Job(k * control_period, p, bool(rng.random() < 0.25)))
    for j in jobs:
        j.service = float(rng.lognormal(np.log(72.0 if j.heavy else 26.0), 0.28))
    jobs.sort(key=lambda j: (j.arrival, j.port))

    pending: List[Job] = []
    running: List[Tuple[float, Job]] = []
    worker_free = [0.0] * n_workers
    t_idx = 0
    now = 0.0
    latencies: List[float] = []
    downgraded = 0
    step_ms = 5.0
    max_time = n_ticks * control_period + 5000.0

    while (t_idx < len(jobs) or pending or running) and now < max_time:
        while t_idx < len(jobs) and jobs[t_idx].arrival <= now + 1e-9:
            pending.append(jobs[t_idx])
            t_idx += 1
        if mode == "coop" and pending:
            est_wait = sorted(worker_free)[min(len(pending), n_workers - 1)] - now
            for j in pending:
                if j.heavy and not j.downgraded and est_wait + 72.0 > deadline:
                    j.heavy = False
                    j.downgraded = True
                    downgraded += 1
                    j.service = float(rng.lognormal(np.log(26.0), 0.28))
        for w in range(n_workers):
            if worker_free[w] <= now + 1e-9 and pending:
                if mode == "fifo":
                    j = pending.pop(0)
                else:
                    pending.sort(key=lambda x: (-int(x.heavy), x.arrival, x.port))
                    j = pending.pop(0)
                if mode == "coop" and not j.heavy:
                    others = [x for x in pending if not x.heavy]
                    if others:
                        k = others[0]
                        pending.remove(k)
                        dur = 1.25 * max(j.service, k.service)
                        for jj in (j, k):
                            jj.start = now
                            jj.finish = now + dur
                            running.append((jj.finish, jj))
                        worker_free[w] = now + dur
                        continue
                j.start = now
                j.finish = now + j.service
                worker_free[w] = j.finish
                running.append((j.finish, j))
        running.sort(key=lambda x: x[0])
        while running and running[0][0] <= now + 1e-9:
            fin, j = running.pop(0)
            j.finish = fin
            latencies.append(j.finish - j.arrival)
        now += step_ms

    lat = np.array(latencies) if latencies else np.array([np.nan])
    heavy_total = sum(1 for j in jobs if j.heavy or j.downgraded)
    heavy_served = sum(1 for j in jobs if j.heavy and not j.downgraded)
    return {
        "p50": float(np.percentile(lat, 50)),
        "p95": float(np.percentile(lat, 95)),
        "p99": float(np.percentile(lat, 99)),
        "miss": float(np.mean(lat > deadline)),
        "heavy_cov": float(heavy_served / max(1, heavy_total)),
        "downgraded": float(downgraded),
        "throughput": float(len(lat) / max(1e-9, (n_ticks * control_period) / 1000.0)),
    }


def isolation_audit() -> Dict[str, int]:
    """共享后端状态隔离审计：每端口 state 必须只由本端口 obs 决定。"""
    ports = 3
    obs = [
        {"port": 0, "holding": True, "grip_cmd": 1.0},
        {"port": 1, "holding": False, "grip_cmd": 0.0},
        {"port": 2, "holding": True, "grip_cmd": 1.0},
    ]
    expected = [o["grip_cmd"] if o["holding"] else 0.0 for o in obs]
    # 错误实现：并发请求共享一个全局 state（后写覆盖先写，所有人读到最后一个端口）
    global_state = {"holding": False}
    for o in obs:
        global_state.update({"holding": o["holding"]})
    bad_action = [1.0 if global_state["holding"] else 0.0 for _ in obs]
    bad_mismatch = sum(1 for a, e in zip(bad_action, expected) if a != e)
    # 正确实现：per-port state dict
    good_mismatch = 0
    states = {p: {} for p in range(ports)}
    for o in obs:
        states[o["port"]] = {"holding": o["holding"]}
        act = 1.0 if states[o["port"]]["holding"] else 0.0
        if act != expected[o["port"]]:
            good_mismatch += 1
    return {"buggy_mismatch": bad_mismatch, "isolated_mismatch": good_mismatch}


# =====================================================================
# L3 产学研三源协同校准（provenance-aware ensemble + shared audit set）
# =====================================================================

V_GRID = np.array([1.0, 0.7, 0.45, 0.25])


def _true_logit(v: np.ndarray, s: np.ndarray) -> np.ndarray:
    # 低扰动：快更好（减少暴露时间）；高扰动：慢更好（保护接触）
    return -4.5 + 1.0 * v + 1.8 * s + 2.0 * s * v + 1.5 * (1.0 - v)


def _target_s(n: int, rng: np.random.Generator) -> np.ndarray:
    """目标/审计分布：50% 名义附近 + 50% 均匀覆盖强扰动，代表 5 类泛化维度。"""
    return np.where(rng.random(n) < 0.5, rng.beta(1.0, 8.0, n), rng.uniform(0.0, 1.0, n))


def _gen_dataset(kind: str, n: int, rng: np.random.Generator):
    if kind == "official":
        s = rng.beta(1.0, 8.0, n)
    elif kind == "academic":
        s = rng.uniform(0.0, 1.0, n)
    elif kind == "research":
        s = rng.beta(2.0, 2.0, n)
    elif kind in ("audit", "target"):
        s = _target_s(n, rng)
    else:
        raise ValueError(kind)
    v = rng.uniform(0.15, 1.0, n)
    z_true = _true_logit(v, s)
    if kind == "official":
        z_obs = z_true
    elif kind == "academic":
        z_obs = z_true - 1.0 + rng.normal(0.0, 0.4, n)
    elif kind == "research":
        z_obs = z_true - 1.5 + rng.normal(0.0, 0.3, n)
    else:
        z_obs = z_true
    y = (rng.random(n) < 1.0 / (1.0 + np.exp(-z_obs))).astype(float)
    s_feat = np.zeros(n) if kind == "official" else s   # 官方演示未标注/未覆盖扰动强度
    X = np.column_stack([np.ones(n), v, s_feat, s_feat * v])
    return X, y, v, s, z_true


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def _fit_logit(X: np.ndarray, y: np.ndarray, sw: Optional[np.ndarray] = None,
               l2: float = 1e-3, iters: int = 60) -> np.ndarray:
    d = X.shape[1]
    w = np.zeros(d)
    sw = np.ones(len(y)) if sw is None else sw
    for _ in range(iters):
        p = _sigmoid(X @ w)
        W = p * (1.0 - p) + 1e-6
        g = X.T @ (sw * (p - y)) + l2 * w
        H = (X * (sw * W)[:, None]).T @ X + l2 * np.eye(d)
        w_new = w - np.linalg.solve(H, g)
        if np.max(np.abs(w_new - w)) < 1e-7:
            w = w_new
            break
        w = w_new
    return w


def _predict(w: np.ndarray, X: np.ndarray) -> np.ndarray:
    return _sigmoid(X @ w)


def _ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0, 1, bins + 1)
    e = 0.0
    for i in range(bins):
        m = (p >= edges[i]) & (p < edges[i + 1])
        if m.sum() == 0:
            continue
        e += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(e)


def provenance_experiment(seed: int = 5) -> Dict[str, Dict[str, float]]:
    rng = np.random.default_rng(seed)
    n_off, n_ac, n_re, n_audit, n_test = 30000, 1500, 400, 120, 5000
    Xo, yo, _, _, _ = _gen_dataset("official", n_off, rng)
    Xa, ya, _, _, _ = _gen_dataset("academic", n_ac, rng)
    Xr, yr, _, _, _ = _gen_dataset("research", n_re, rng)
    Xaud, yaud, _, _, _ = _gen_dataset("audit", n_audit, rng)
    Xte, yte, v_te, s_te, z_te = _gen_dataset("target", n_test, rng)

    w_off = _fit_logit(Xo, yo, l2=1e-3)
    w_ac = _fit_logit(Xa, ya, l2=1e-3)
    w_re = _fit_logit(Xr, yr, l2=1e-3)

    X_all = np.vstack([Xo, Xa, Xr])
    y_all = np.concatenate([yo, ya, yr])
    w_naive = _fit_logit(X_all, y_all, l2=1e-3)
    sw = np.concatenate([np.full(len(yo), 1.0 / len(yo)),
                         np.full(len(ya), 1.0 / len(ya)),
                         np.full(len(yr), 1.0 / len(yr))])
    w_bal = _fit_logit(X_all, y_all, sw=sw, l2=1e-3)
    w_aud = _fit_logit(Xaud, yaud, l2=1e-2)

    # provenance-aware 联合模型：共享 θ + 源截距（吸收各机构标定/域偏置）+ 共享审计集锚定
    def _with_source(X: np.ndarray, kind: str) -> np.ndarray:
        n = len(X)
        ia = np.ones(n) if kind == "academic" else np.zeros(n)
        ir = np.ones(n) if kind == "research" else np.zeros(n)
        return np.column_stack([X, ia, ir])

    Xj = np.vstack([_with_source(Xo, "official"), _with_source(Xa, "academic"),
                    _with_source(Xr, "research"), _with_source(Xaud, "audit")])
    yj = np.concatenate([yo, ya, yr, yaud])
    w_prov = _fit_logit(Xj, yj, l2=1e-3)

    Xj2 = np.vstack([_with_source(Xo, "official"), _with_source(Xa, "academic"),
                     _with_source(Xr, "research")])
    w_prov_noaud = _fit_logit(Xj2, np.concatenate([yo, ya, yr]), l2=1e-3)

    def _prov_score(w: np.ndarray, X: np.ndarray) -> np.ndarray:
        return _predict(w, np.column_stack([X, np.zeros(len(X)), np.zeros(len(X))]))

    def _speed_score(score_fn) -> float:
        P = np.stack([
            score_fn(np.column_stack([np.ones(len(s_te)), np.full(len(s_te), vv),
                                      s_te, vv * s_te]))
            for vv in V_GRID
        ], axis=1)
        idx = np.argmin(P, axis=1)
        v_chosen = V_GRID[idx]
        return float(np.mean(1.0 - _sigmoid(_true_logit(v_chosen, s_te))))

    preds = {
        "official_only": (lambda X: _predict(w_off, X), Xte),
        "naive_pool": (lambda X: _predict(w_naive, X), Xte),
        "balanced_pool": (lambda X: _predict(w_bal, X), Xte),
        "audit_only": (lambda X: _predict(w_aud, X), Xte),
        "prov_wo_audit": (lambda X: _prov_score(w_prov_noaud, X), Xte),
        "provenance_joint": (lambda X: _prov_score(w_prov, X), Xte),
    }
    out: Dict[str, Dict[str, float]] = {}
    p_true = _sigmoid(z_te)
    for name, (score_fn, Xt) in preds.items():
        p_hat = np.clip(score_fn(Xt), 1e-6, 1 - 1e-6)
        out[name] = {
            "rmse": float(np.sqrt(np.mean((p_hat - p_true) ** 2))),
            "ece": _ece(yte, p_hat),
            "downstream_sr": _speed_score(score_fn),
        }
    out["always_fast"] = {"downstream_sr": float(np.mean(
        1.0 - _sigmoid(_true_logit(np.ones(len(s_te)), s_te))))}
    out["always_slow"] = {"downstream_sr": float(np.mean(
        1.0 - _sigmoid(_true_logit(np.full(len(s_te), 0.25), s_te))))}
    z_best = np.min(np.stack([_true_logit(np.full(len(s_te), vv), s_te)
                              for vv in V_GRID], axis=0), axis=0)
    out["oracle"] = {"downstream_sr": float(np.mean(1.0 - _sigmoid(z_best)))}
    return out


# =====================================================================
# 主程序
# =====================================================================

def main() -> None:
    print("=" * 82)
    print("COOP-PARD v2 机制自检（合成代理环境；非 G1 真机结果）")
    print("=" * 82)

    print("\n[L1] 双臂-躯干协同（多智能体）: 成功率 / 步骤分 / 跌倒率 / 碰撞率 / 掉落次数")
    cfgs = [
        ("B1 独立双臂(无通信/无恢复/无门控)", "B1"),
        ("B2 集中同步+恢复(无门控/无避碰)", "B2"),
        ("B3 协作事件总线+门控+避碰+重分配", "B3"),
    ]
    print(f"    {'配置':<34s}" + "".join(f"| p={p:<4.2f}                     " for p in (0.0, 0.15, 0.30)))
    for name, key in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = run_bi_env(key, p, n_eps=160)
            cells.append(f"{m['sr']:4.0%}/{m['score']:5.1f}/{m['fall']:3.0%}/{m['collision']:3.0%}/{m['drop']:4.2f}")
        print(f"    {name:<34s}" + "".join(f"| {c}   " for c in cells))

    print("\n[L2] N=5 端口 / 3 worker 共享推理队列（合成服务时间：轻 26ms，重 best-of-4 72ms；预算 120ms）")
    for mode in ("fifo", "coop"):
        r = _simulate_fleet(mode)
        print(f"    {mode:<6s}: p50={r['p50']:5.1f}ms  p95={r['p95']:6.1f}ms  p99={r['p99']:7.1f}ms  "
              f"miss={r['miss']:5.1%}  heavy_cov={r['heavy_cov']:5.1%}  downgraded={r['downgraded']:4.0f}")
    iso = isolation_audit()
    print(f"    状态隔离审计: per-port 串扰={iso['isolated_mismatch']}  vs  全局共享 bug 串扰={iso['buggy_mismatch']}")

    print("\n[L3] 产学研三源协同校准（官方 n=30000 / 学术 n=1500 / 研究仿真 n=400；共享审计 n=120；测试 n=5000）")
    res = provenance_experiment()
    print(f"    {'方法':<18s} {'RMSE':>8s} {'ECE':>8s} {'选速真成功率':>12s}")
    for name in ("official_only", "naive_pool", "balanced_pool", "audit_only",
                 "prov_wo_audit", "provenance_joint", "always_fast", "always_slow", "oracle"):
        r = res[name]
        rmse = f"{r['rmse']:.4f}" if "rmse" in r else "-"
        ece = f"{r['ece']:.4f}" if "ece" in r else "-"
        sr = f"{r['downstream_sr']:.1%}"
        print(f"    {name:<18s} {rmse:>8s} {ece:>8s} {sr:>12s}")
    print("=" * 82)


if __name__ == "__main__":
    main()
