#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GripLedger v1 — 步骤分感知的夹爪闭环控制 + 子任务记分调度（UniBot 合成自检）

灵感词：步骤分 / 夹爪控制
机制：A 部分 = 夹爪在线自标定 + 两段式柔顺闭合 + 接触stall验证 + 滑脱反射；
      B 部分 = 步骤分账本：价值/时长排序（Smith）+ 不可完成时的保分救助。
说明：纯合成模型，只演示机制方向，不代表真机幅度。
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ---------------- 通用常量 ----------------
LAM = 0.5              # 夹爪一阶响应系数
VMAX = 0.25            # 夹爪最大闭合速度/步
NOISE_W = 0.006        # 开度测量噪声
V_ARM = 0.13           # 机械臂移动速度/步
V_SAFE = 0.08          # 接触安全闭合速度上限
S_MIN = 0.025          # 最小有效夹持挤压量
S_TARGET = 0.11        # 标定后目标挤压量
S_CRUSH_FRAG = 0.16    # 易碎物挤压上限
S_CRUSH_NORM = 0.50    # 普通物挤压上限
LIFT_STEPS = 6
MAX_STEPS = 110
SLIP_H0 = 0.07          # 滑脱基准风险
PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15,
                "transport": 20, "place": 25}


def grip_curve(c, a, b):
    return np.clip(a * c + b, 0.0, 1.0)


class Env:
    """2-D 桌面抓取-搬运-放置 + 未知夹爪命令标定 + 挤压/滑脱/易碎动力学。"""

    def __init__(self, seed: int):
        rng = np.random.default_rng(seed)
        self.rng = rng
        # 夹爪真实标定：w_eq = clip(a*c + b)，策略名义假设 a=1,b=0
        self.a = float(rng.uniform(0.55, 0.85))
        self.b = float(rng.uniform(0.25, 0.40))
        self.w_obj = float(rng.uniform(0.18, 0.72))
        self.fragile = bool(rng.random() < 0.30)
        self.slipq = float(rng.uniform(0.6, 1.6))
        r_obj = float(rng.uniform(1.8, 2.4))
        th = float(rng.uniform(-np.pi / 2, np.pi / 2))
        self.obj = np.array([r_obj * np.cos(th), abs(r_obj * np.sin(th))])
        phi = float(rng.uniform(-np.pi, np.pi))
        dg = float(rng.uniform(1.4, 2.0))
        self.goal = self.obj + np.array([dg * np.cos(phi), abs(dg * np.sin(phi))])
        self.w_obj_vis = float(np.clip(self.w_obj + rng.normal(0, 0.05), 0.10, 0.9))

        self.arm = np.array([0.0, 0.0])
        self.w = 1.0
        self.w_meas = 1.0
        self.gripping = False
        self.holding = False
        self.broken = False
        self.squeeze = 0.0
        self.crush_run = 0
        self.t = 0
        self.credits = set()
        self.score = 0.0
        self.success = False
        self.done = False
        self.ejections = 0
        self.slips = 0
        self.was_ejected_step = False
        self.released_this_step = False

    # ---------- 观测（策略只见这些） ----------
    def obs(self):
        return {
            "arm": self.arm.copy(),
            "grip": self.arm.copy(),
            "w_meas": float(self.w_meas),
            "w_obj_vis": self.w_obj_vis,
            "obj": self.obj.copy(),
            "goal": self.goal.copy(),
        }

    def _credit(self, ph):
        if ph not in self.credits:
            self.credits.add(ph)
            self.score += PHASE_CREDIT[ph]

    def move_arm(self, target: Optional[np.ndarray]):
        moved = False
        if target is None:
            return moved
        d = target - self.arm
        dist = float(np.linalg.norm(d))
        if dist > 1e-9:
            step = min(V_ARM, dist)
            self.arm = self.arm + d / dist * step
            moved = True
        return moved

    def step(self, c: float, target: Optional[np.ndarray] = None,
             allow_contact: bool = False):
        self.t += 1
        self.released_this_step = False
        self.was_ejected_step = False
        moved = self.move_arm(target)

        w_eq = float(grip_curve(c, self.a, self.b))

        if self.gripping:
            # 被物体挡住：真实开度=物体宽度
            self.w = self.w_obj
            if self.broken:
                self.gripping = False
                self.holding = False
            elif w_eq >= self.w_obj:      # 命令张开超过物体 -> 释放
                was = self.holding
                self.gripping = False
                self.holding = False
                self.released_this_step = was
                # 物体留在当前位置
            else:
                self.squeeze = self.w_obj - w_eq
                if self.squeeze >= S_MIN:
                    self.holding = True
                # 易碎/过压
                thr = S_CRUSH_FRAG if self.fragile else S_CRUSH_NORM
                if self.squeeze > thr:
                    self.crush_run += 1
                    if self.crush_run >= 2:
                        self.broken = True
                        self.gripping = False
                        self.holding = False
                else:
                    self.crush_run = 0
                # 滑脱（仅在搬运移动时发生）
                if self.holding and moved and not self.broken:
                    h = SLIP_H0 * self.slipq * np.exp(-self.squeeze / 0.05)
                    if self.rng.random() < h:
                        self.holding = False
                        self.gripping = False
                        self.slips += 1
                        self.obj = self.arm.copy()   # 掉落在此处
        else:
            w_new = self.w + np.clip(LAM * (w_eq - self.w), -VMAX, VMAX)
            w_new = float(np.clip(w_new, 0.0, 1.0))
            if allow_contact and not self.broken:
                if self.w >= self.w_obj >= w_new:
                    v_cross = self.w - w_new
                    p_ej = float(np.clip((v_cross - V_SAFE) / 0.25, 0.0, 0.75))
                    if self.rng.random() < p_ej:
                        self.ejections += 1
                        self.was_ejected_step = True
                        self.w = w_new          # 空夹
                    else:
                        self.w = self.w_obj
                        self.gripping = True
                        self.squeeze = 0.0
                elif self.w < self.w_obj:
                    # 预闭合过深：直接接触
                    self.w = self.w_obj
                    self.gripping = True
                    self.squeeze = 0.0
                else:
                    self.w = w_new
            else:
                self.w = w_new

        if self.holding:
            self.obj = self.arm.copy()          # 物体随夹爪移动
        if ("grasp" not in self.credits) and self.holding and not self.broken:
            self._credit("grasp")
        self.w_meas = float(np.clip(self.w + self.rng.normal(0, NOISE_W), -0.05, 1.05))


# ==================== Exp A：夹爪控制策略 ====================
def run_episode(policy: str, seed: int) -> Dict[str, object]:
    env = Env(seed)
    phase = "approach"
    st: Dict[str, object] = {
        "cal_done": False, "a_hat": 1.0, "b_hat": 0.0,
        "probe_step": 0, "w_hist": [], "w_pre": 0.5,
        "stage": "", "c": 1.0, "w_target": 1.0, "prev_w": None,
        "stall": 0, "squeeze_steps": 0, "close_steps": 0,
        "lift_count": 0, "lift_secured": False,
        "w_obj_est": None, "retries": 0, "reopen_steps": 0,
    }

    while env.t < MAX_STEPS and not env.done:
        obs = env.obs()
        c = 1.0
        target = None
        allow_contact = False

        if phase == "approach":
            target = obs["obj"]
            if policy in ("A2_calib", "A3_full"):
                if not st["cal_done"]:
                    ps = st["probe_step"]
                    c = 0.0 if ps < 4 else 0.5
                    st["w_hist"].append(obs["w_meas"])
                    st["probe_step"] = ps + 1
                    if st["probe_step"] >= 8:
                        wh = st["w_hist"]
                        # 一阶动态外推：w_eq = w_t + (w_t - w_{t-1})*(1-lam)/lam = 2w_t-w_{t-1}
                        w_eq0 = 2 * wh[3] - wh[2]
                        w_eq1 = 2 * wh[7] - wh[6]
                        b_hat = float(np.clip(w_eq0, -0.2, 0.8))
                        a_hat = float(np.clip(2.0 * (w_eq1 - w_eq0), 0.2, 1.5))
                        st["b_hat"], st["a_hat"] = b_hat, a_hat
                        st["cal_done"] = True
                else:
                    w_pre = float(np.clip(obs["w_obj_vis"] + 0.13, 0.05, 0.97))
                    st["w_pre"] = w_pre
                    c = float(np.clip((w_pre - st["b_hat"]) / st["a_hat"], -1.0, 1.0))
            else:
                c = 1.0
            d = float(np.linalg.norm(obs["arm"] - obs["obj"]))
            if d <= 0.08:
                env._credit("approach")
                phase = "grasp"
                st["stage"] = "init"
                st["c"] = c
                st["prev_w"] = None
                st["stall"] = 0
                st["squeeze_steps"] = 0
                st["close_steps"] = 0
                if policy == "A1_feedback":
                    st["w_pre"] = float(np.clip(obs["w_obj_vis"] + 0.12, 0.10, 0.95))
                elif policy in ("A2_calib", "A3_full"):
                    st["w_target"] = obs["w_meas"]
        elif phase == "grasp":
            allow_contact = True
            target = None
            if policy == "A0_blind":
                c = 0.0
                st["close_steps"] += 1
                if st["close_steps"] >= 5:
                    phase = "lift"; st["lift_count"] = 0
            elif policy == "A1_feedback":
                if st["stage"] == "init":
                    st["stage"] = "pre"
                    st["prev_w"] = obs["w_meas"]
                if st["stage"] == "pre":
                    if obs["w_meas"] > st["w_pre"] + 0.02:
                        st["c"] = float(np.clip(st["c"] - 0.08, -1, 1))
                    else:
                        st["stage"] = "slow"; st["w_hist"] = [obs["w_meas"], obs["w_meas"]]
                    c = st["c"]
                elif st["stage"] == "slow":
                    st["c"] = float(np.clip(st["c"] - 0.05, -1, 1))
                    c = st["c"]
                    st["w_hist"].append(obs["w_meas"])
                    if len(st["w_hist"]) >= 3:
                        drop2 = st["w_hist"][-3] - st["w_hist"][-1]
                        if drop2 < 0.018 or st["c"] <= -1.0:
                            st["w_obj_est"] = obs["w_meas"]
                            st["stage"] = "squeeze"; st["squeeze_steps"] = 2
                elif st["stage"] == "squeeze":
                    st["c"] = float(np.clip(st["c"] - 0.025, -1, 1))
                    c = st["c"]
                    st["squeeze_steps"] -= 1
                    if st["squeeze_steps"] <= 0:
                        phase = "lift"; st["lift_count"] = 0
            elif policy in ("A2_calib", "A3_full"):
                if st["stage"] == "init":
                    st["stage"] = "slow"; st["w_target"] = obs["w_meas"]
                    st["w_pred"] = obs["w_meas"]; st["prev_c"] = None
                    st["stall"] = 0
                if st["stage"] == "reopen":
                    c_open = float(np.clip((st["w_obj_est"] + 0.16 - st["b_hat"]) / st["a_hat"], -1, 1))
                    c = c_open
                    st["reopen_steps"] -= 1
                    if st["reopen_steps"] <= 0 and obs["w_meas"] > st["w_obj_est"] + 0.08:
                        st["stage"] = "slow"; st["w_target"] = obs["w_meas"]
                        st["w_pred"] = obs["w_meas"]; st["prev_c"] = None
                        st["stall"] = 0
                    elif st["reopen_steps"] <= -4:
                        st["stage"] = "slow"; st["w_target"] = obs["w_meas"]
                        st["w_pred"] = obs["w_meas"]; st["prev_c"] = None
                        st["stall"] = 0
                elif st["stage"] == "slow":
                    if st["prev_c"] is not None:
                        w_eq_prev = float(grip_curve(st["prev_c"], st["a_hat"], st["b_hat"]))
                        pred = st["w_pred"] + float(np.clip(LAM * (w_eq_prev - st["w_pred"]), -VMAX, VMAX))
                        res = obs["w_meas"] - pred
                        if res > 0.030:
                            st["stall"] += 1
                        else:
                            st["stall"] = 0
                        st["w_pred"] = pred
                        if st["stall"] >= 2:
                            st["w_obj_est"] = obs["w_meas"]
                            st["stage"] = "squeeze"; st["squeeze_steps"] = 2
                    if st["stage"] == "slow":
                        st["w_target"] = max(0.01, st["w_target"] - 0.03)
                        c = float(np.clip((st["w_target"] - st["b_hat"]) / st["a_hat"], -1, 1))
                        st["prev_c"] = c
                        if c <= -1.0:
                            st["w_obj_est"] = obs["w_meas"]
                            st["stage"] = "squeeze"; st["squeeze_steps"] = 2
                if st["stage"] == "squeeze":
                    c_sq = float(np.clip((st["w_obj_est"] - S_TARGET - st["b_hat"]) / st["a_hat"], -1, 1))
                    c = c_sq
                    st["squeeze_steps"] -= 1
                    if st["squeeze_steps"] <= 0:
                        phase = "lift"; st["lift_count"] = 0
        elif phase == "lift":
            target = None
            if policy in ("A2_calib", "A3_full"):
                c = float(np.clip((st["w_obj_est"] - S_TARGET - st["b_hat"]) / st["a_hat"], -1, 1))
            elif policy == "A1_feedback":
                c = st["c"]
            else:
                c = 0.0
            if policy == "A3_full" and st["w_obj_est"] is not None and obs["w_meas"] < st["w_obj_est"] - 0.045 and st["retries"] < 2:
                st["retries"] += 1
                phase = "grasp"; st["stage"] = "reopen"; st["reopen_steps"] = 2
                st["lift_count"] = 0; st["lift_secured"] = False
            else:
                st["lift_count"] += 1
                if st["lift_count"] >= LIFT_STEPS:
                    if env.holding:
                        env._credit("lift")
                    st["lift_secured"] = True
                    phase = "transport"
        elif phase == "transport":
            target = obs["goal"]
            if policy in ("A2_calib", "A3_full"):
                c = float(np.clip((st["w_obj_est"] - S_TARGET - st["b_hat"]) / st["a_hat"], -1, 1))
            elif policy == "A1_feedback":
                c = st["c"]
            else:
                c = 0.0
            if policy == "A3_full" and st["w_obj_est"] is not None and obs["w_meas"] < st["w_obj_est"] - 0.045 and st["retries"] < 2:
                st["retries"] += 1
                phase = "grasp"; st["stage"] = "reopen"; st["reopen_steps"] = 2
            else:
                d = float(np.linalg.norm(obs["arm"] - obs["goal"]))
                if d <= 0.08:
                    if env.holding:
                        env._credit("transport")
                    phase = "place"
        elif phase == "place":
            c = 1.0
            target = None
            was_holding = env.holding
            # 一步释放
            env.step(c, None, False)
            if was_holding and env.released_this_step:
                dgoal = float(np.linalg.norm(env.arm - env.goal))
                if dgoal <= 0.10 and not env.broken:
                    env.success = True
                    env._credit("place")
                env.done = True
            continue

        prev_holding = env.holding
        env.step(c, target, allow_contact)

        # 碰撞/滑脱后的状态守恒：若滑脱后物体已在当前位置
        if phase == "grasp" and policy == "A3_full" and st["stage"] == "reopen":
            pass

    return {
        "success": env.success,
        "score": env.score,
        "steps": env.t,
        "ejections": env.ejections,
        "slips": env.slips,
        "broken": env.broken,
        "cal_aerr": abs(st["a_hat"] - env.a) if st["cal_done"] else np.nan,
        "cal_berr": abs(st["b_hat"] - env.b) if st["cal_done"] else np.nan,
        "true_squeeze": env.squeeze,
    }


# ==================== Exp B：步骤分账本 / 子任务排序 ====================
def exp_b(n_eps: int = 20000, deadline: float = 52.0, seed: int = 2026):
    """步骤分账本：排序（Smith）+ 永久失败后继续（不丢已得分，也不放弃可抢救的部分分）。"""
    values = np.array([30.0, 30.0, 40.0])
    mus = np.array([12.0, 18.0, 14.0])
    sigmas = np.array([3.0, 3.0, 3.0])
    p_succ = 0.80

    def gen_attempts(rng):
        req = []
        for i in range(3):
            att = []
            for _ in range(2):
                d = max(2.0, rng.normal(mus[i], sigmas[i]))
                att.append((float(d), bool(rng.random() < p_succ)))
            req.append(att)
        return req

    def simulate(order, abort_on_permfail, req, D):
        t = 0.0; score = 0.0; completed = set(); pending = set(range(3))
        used = {0: 0, 1: 0, 2: 0}
        while pending:
            idx = next(i for i in order if i in pending)
            k = min(used[idx], 1)
            dur, ok = req[idx][k]
            used[idx] += 1
            if t + dur > D:
                break
            t += dur
            if ok:
                score += values[idx]
                completed.add(idx); pending.discard(idx)
                continue
            if used[idx] >= 2:
                pending.discard(idx)
                if abort_on_permfail:
                    break
        return score, (len(completed) == 3), t

    orders = {
        "自然序 30→30→40": [0, 1, 2],
        "Smith 价值/时长": [2, 0, 1],   # 40/14 > 30/12 > 30/18
        "高价先但忽略时长": [2, 1, 0],
    }
    out = {}
    for name, order in orders.items():
        succ = 0; scores = []; times = []
        for ep in range(n_eps):
            rng = np.random.default_rng(seed + ep)
            req = gen_attempts(rng)
            sc, ok, t = simulate(order, False, req, deadline)
            succ += int(ok); scores.append(sc); times.append(t)
        out[name] = {"sr": succ / n_eps, "score": float(np.mean(scores)),
                     "steps": float(np.mean(times))}

    succ = 0; scores_abort = []; times_abort = []
    for ep in range(n_eps):
        rng = np.random.default_rng(seed + ep)
        req = gen_attempts(rng)
        sc, ok, t = simulate([2, 0, 1], True, req, deadline)
        succ += int(ok); scores_abort.append(sc); times_abort.append(t)
    out["Smith(永久失败即中止)"] = {"sr": succ / n_eps,
                                 "score": float(np.mean(scores_abort)),
                                 "steps": float(np.mean(times_abort)),
                                 "score_vs_fixed": out["Smith 价值/时长"]["score"]}
    return out


def main():
    print("=" * 78)
    print("[Exp A] 夹爪控制机制自检（300 回合/策略；未知命令标定 a∈[.55,.85], b∈[.25,.40]）")
    policies = ["A0_blind", "A1_feedback", "A2_calib", "A3_full"]
    labels = {
        "A0_blind": "A0 盲开环(固定闭合5步)",
        "A1_feedback": "A1 开度反馈爬坡(无自标定)",
        "A2_calib": "A2 在线自标定+两段式+目标挤压",
        "A3_full": "A3 A2+滑脱反射(重抓)",
    }
    n_eps = 300
    for pol in policies:
        rs = [run_episode(pol, 10000 + ep * 13) for ep in range(n_eps)]
        sr = np.mean([r["success"] for r in rs])
        sc = np.mean([r["score"] for r in rs])
        st = np.mean([r["steps"] for r in rs])
        ej = np.mean([r["ejections"] for r in rs])
        sl = np.mean([r["slips"] for r in rs])
        br = np.mean([r["broken"] for r in rs])
        aes = [r["cal_aerr"] for r in rs if not np.isnan(r["cal_aerr"])]
        bes = [r["cal_berr"] for r in rs if not np.isnan(r["cal_berr"])]
        ae = float(np.mean(aes)) if aes else float("nan")
        be = float(np.mean(bes)) if bes else float("nan")
        calstr = "  n/a  " if not aes else f"{ae:4.2f}/{be:4.2f}"
        print(f"  {labels[pol]:<34s} SR={sr:5.1%}  score={sc:5.1f} steps={st:5.1f} "
              f"eject={ej:4.2f} slip={sl:4.2f} broken={br:4.0%} "
              f"calErr(a/b)={calstr}")
    print()
    print("[Exp B] 步骤分账本：3 子任务 [30,30,40], 截止期 D=52, 每项最多2次尝试")
    out = exp_b()
    for k, v in out.items():
        extra = ""
        if "score_vs_fixed" in v:
            extra = f"  (无救助={v['score_vs_fixed']:.1f})"
        print(f"  {k:<20s} SR={v['sr']:5.1%}  score={v['score']:5.1f} steps={v['steps']:5.1f}{extra}")
    print("=" * 78)


if __name__ == "__main__":
    main()
