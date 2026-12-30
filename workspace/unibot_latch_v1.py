#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LATCH v1 — Long-horizon Achievement-grounded Task Contracts with
Hierarchical memory & checkpointed recovery (synthetic mechanism self-check).

灵感词：长程任务 / 移动操作。
环境：3 房间抽象移动操作；航程/跨房间取物-搬运-放置多目标长程任务；
扰动含 KNOCK（物体被碰移/碰落，含不可逆 LOST）、OCCL、PUSH→FALL。
说明：纯合成机制级自检，非真机/非官方基准结果。
"""
from __future__ import annotations
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

ROOMS = 3
PICK_P = 0.86          # 抓取物理成功率（动作自报恒为成功）
PLACE_P = 0.86         # 放置物理成功率
VERIFY_P = 0.94        # 物理验证器真阳性率（本实现只含假阴性）
GETUP_P = 0.85         # 起身宏成功率
GETUP_STEPS = 3        # 起身耗时
LOST_P = 0.06          # 碰落事件中物体永久不可达概率（不可逆失败代理）


@dataclass
class Env:
    rng: random.Random
    H: int                       # 长程任务的目标数（horizon）
    p_perturb: float
    max_steps: int
    obj_room: List[int] = field(default_factory=list)
    bin_room: List[int] = field(default_factory=list)
    lost: Set[int] = field(default_factory=set)
    held: Optional[int] = None
    base_room: int = 0
    tilt: float = 0.0
    fallen: bool = False
    occl: int = 0
    t: int = 0
    delivered: Set[int] = field(default_factory=set)
    events: List[Tuple[int, str, int]] = field(default_factory=list)

    def reset(self) -> None:
        self.obj_room = [self.rng.randrange(ROOMS) for _ in range(self.H)]
        self.bin_room = [self.rng.randrange(ROOMS) for _ in range(self.H)]
        if all(self.obj_room[i] == self.bin_room[i] for i in range(self.H)):
            self.bin_room[-1] = (self.bin_room[-1] + 1) % ROOMS
        self.lost = set()
        self.held = None
        self.base_room = 0
        self.tilt = 0.0
        self.fallen = False
        self.occl = 0
        self.t = 0
        self.delivered = set()
        self.events = []

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        if vis:
            objs_here = [k for k in range(self.H)
                         if k not in self.delivered and self.held != k
                         and self.obj_room[k] == self.base_room]
            bins_here = [k for k in range(self.H) if self.bin_room[k] == self.base_room]
            delivered_here = [k for k in self.delivered
                              if self.bin_room[k] == self.base_room]
        else:
            objs_here, bins_here, delivered_here = [], [], []
        if self.held is not None:
            held_meas = self.held if self.rng.random() < VERIFY_P else None
        else:
            held_meas = None
        return {
            "room": self.base_room, "vis": vis, "occl": self.occl > 0,
            "objs_here": objs_here, "bins_here": bins_here,
            "delivered_here": delivered_here, "held_meas": held_meas,
            "tilt": min(1.0, self.tilt + self.rng.gauss(0, 0.03)),
            "fallen": self.fallen,
        }

    def tick(self, active_k: Optional[int]) -> None:
        self.t += 1
        self.tilt = max(0.0, self.tilt - 0.04)
        if self.occl > 0:
            self.occl -= 1
        if self.fallen:
            return
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.45:                                   # 干扰物/碰撞
                cand = None
                if self.held is not None:
                    cand = self.held
                elif active_k is not None and active_k not in self.delivered:
                    cand = active_k
                else:
                    rem = [i for i in range(self.H) if i not in self.delivered]
                    if rem:
                        cand = self.rng.choice(rem)
                if cand is not None and cand not in self.lost:
                    if self.held == cand:
                        self.held = None
                    if self.rng.random() < LOST_P:         # 不可逆失败
                        self.obj_room[cand] = -3
                        self.lost.add(cand)
                        self.events.append((self.t, "LOST", cand))
                    else:
                        self.obj_room[cand] = self.rng.randrange(ROOMS)
                        self.events.append((self.t, "KNOCK", cand))
            elif u < 0.70:                                 # 遮挡
                self.occl = 3
                self.events.append((self.t, "OCCL", -1))
            else:                                          # 人为推撞→跌倒
                inc = self.rng.uniform(0.22, 0.42)
                self.tilt += inc
                self.events.append((self.t, "PUSH", -1))
                if self.tilt >= 1.0:
                    self.fallen = True
                    if self.held is not None:
                        if self.rng.random() < LOST_P:
                            self.obj_room[self.held] = -3
                            self.lost.add(self.held)
                            self.events.append((self.t, "LOST", self.held))
                        else:
                            self.obj_room[self.held] = self.base_room
                        self.held = None
                    self.tilt = 0.0
                    self.events.append((self.t, "FALL", -1))

    def act_move(self, target_room: int, active_k: Optional[int]) -> None:
        if self.fallen or self.base_room == target_room:
            return
        self.base_room += 1 if target_room > self.base_room else -1
        self.tick(active_k)

    def act_wait(self, active_k: Optional[int]) -> None:
        self.tick(active_k)

    def act_pick(self, k: int, active_k: Optional[int]) -> None:
        if self.fallen:
            return
        if self.held is not None or k in self.delivered or self.obj_room[k] != self.base_room:
            self.tick(active_k)
            return
        if self.rng.random() < PICK_P:
            self.held = k
            self.obj_room[k] = -1
            self.events.append((self.t, "PICK_OK", k))
        else:
            self.events.append((self.t, "PICK_FAIL", k))
        self.tick(active_k)

    def act_place(self, k: int, active_k: Optional[int]) -> None:
        if self.fallen:
            return
        if self.held != k or self.bin_room[k] != self.base_room:
            self.tick(active_k)
            return
        if self.rng.random() < PLACE_P:
            self.delivered.add(k)
            self.held = None
            self.obj_room[k] = -1
            self.events.append((self.t, "PLACE_OK", k))
        else:
            self.events.append((self.t, "PLACE_FAIL", k))
        self.tick(active_k)

    def act_getup(self, active_k: Optional[int]) -> bool:
        if not self.fallen:
            return True
        for _ in range(GETUP_STEPS):
            self.t += 1
            if self.t >= self.max_steps:
                return False
        if self.rng.random() < GETUP_P:
            self.fallen = False
            self.tilt = 0.1
            self.events.append((self.t, "GETUP_OK", -1))
            return True
        self.events.append((self.t, "GETUP_FAIL", -1))
        return False


@dataclass
class Config:
    scene_memory: bool = False
    verify: bool = False
    checkpoint_rollback: bool = False
    fall_aware: bool = False
    arbitration: bool = False
    seed: int = 0


def run_episode(env: Env, cfg: Config) -> Dict[str, object]:
    obs = env.observe()
    phase = "find_obj"                   # find_obj/pick/find_bin/place (plus getup on FALL)
    scene_obj: Dict[int, int] = {}       # 实体位置记忆：房间号 / -2 表示手持
    scene_bin: Dict[int, int] = {}
    search_idx = 0
    target_room: Optional[int] = None
    consecutive_fail = 0
    deferred: List[int] = []
    pending: List[int] = list(range(env.H))
    suspend_count: Dict[int, int] = {i: 0 for i in range(env.H)}
    verify = cfg.verify
    rollback = cfg.checkpoint_rollback
    fall_aware = cfg.fall_aware
    arbitration = cfg.arbitration
    job_start_t = 0
    held_miss = 0
    search_miss = 0

    def update_memory(obs: Dict[str, object]) -> None:
        if not cfg.scene_memory or not obs["vis"]:
            return
        r = int(obs["room"])
        for j in obs["objs_here"]:
            scene_obj[j] = r
        for j in obs["bins_here"]:
            scene_bin[j] = r
        hm = obs["held_meas"]
        if hm is not None:
            scene_obj[int(hm)] = -2

    while env.t < env.max_steps and len(env.delivered) < env.H:
        if not pending and deferred:
            pending = deferred
            deferred = []
        if not pending:
            break
        k = pending[0]
        if k in env.delivered:
            pending.pop(0)
            phase = "find_obj"; target_room = None
            consecutive_fail = 0; held_miss = 0; search_miss = 0
            job_start_t = env.t
            continue

        obs = env.observe()
        update_memory(obs)

        # ---- 身体级恢复：FALL → 起身 + 强制重新验证受影响进度 ----
        if obs["fallen"]:
            if not fall_aware:
                break                    # 无跌倒恢复：回合终止（多数端到端策略现状）
            env.act_getup(k)
            obs = env.observe()
            if env.fallen:
                continue
            if rollback:
                scene_obj.pop(k, None)   # 跌倒时手中物体已落地/丢失，旧持有证书失效
            phase = "find_obj"; target_room = None; search_idx = 0
            search_miss = 0; held_miss = 0
            continue

        if obs["occl"]:
            env.act_wait(k)
            continue

        steps_on_job = env.t - job_start_t
        remaining_jobs = len(pending) + len(deferred)
        share = max(10.0, (env.max_steps - env.t) / max(1, remaining_jobs))
        # 保守的进度价值仲裁：仅在耗尽远超公平份额且反复失败时延期/放弃
        if arbitration and len(pending) > 1 and steps_on_job > 2.0 * share and consecutive_fail >= 4:
            if suspend_count[k] < 1:
                pending.pop(0); deferred.append(k); suspend_count[k] += 1
            else:
                pending.pop(0)
            job_start_t = env.t; consecutive_fail = 0
            phase = "find_obj"; target_room = None; search_idx = 0
            held_miss = 0; search_miss = 0
            continue

        hm = obs["held_meas"]
        if hm == k:
            held_miss = 0
        else:
            held_miss += 1
        holding_lost = verify and held_miss >= 2   # 连续两帧确认，抗单帧假阴性
        if verify and hm == k and phase == "find_obj":
            phase = "find_bin"; target_room = None; search_idx = 0; held_miss = 0
            continue
        if holding_lost and rollback and phase in ("find_bin", "place"):
            scene_obj.pop(k, None)
            phase = "find_obj"; target_room = None; search_idx = 0; held_miss = 0
            consecutive_fail += 1
            continue

        # ---- 主链：任务契约状态机 ----
        if phase == "find_obj":
            if target_room is None:
                if cfg.scene_memory and k in scene_obj and scene_obj[k] >= 0:
                    target_room = scene_obj[k]
                else:
                    target_room = (int(obs["room"]) + (search_idx % ROOMS)) % ROOMS
                    search_idx += 1
            if obs["room"] != target_room:
                env.act_move(int(target_room), k)
                continue
            if k in obs["objs_here"]:
                if cfg.scene_memory:
                    scene_obj[k] = int(obs["room"])
                target_room = None; search_idx = 0; search_miss = 0
                phase = "pick"
                continue
            else:
                if cfg.scene_memory and scene_obj.get(k) == obs["room"]:
                    scene_obj.pop(k, None)
                search_miss += 1
                if search_miss >= ROOMS * 2:          # 两轮全房间搜索仍找不到
                    consecutive_fail += 1
                    search_miss = 0
                    if arbitration and len(pending) > 1:
                        if suspend_count[k] < 1:
                            pending.pop(0); deferred.append(k); suspend_count[k] += 1
                        else:
                            pending.pop(0)            # 不可逆丢失：止损转到剩余目标
                        job_start_t = env.t; phase = "find_obj"
                        target_room = None; search_idx = 0; held_miss = 0
                        continue
                target_room = (int(obs["room"]) + 1) % ROOMS
                env.act_move(int(target_room), k)
                continue

        elif phase == "pick":
            if k not in obs["objs_here"] and not (verify and hm == k):
                if cfg.scene_memory:
                    scene_obj.pop(k, None)
                target_room = None; search_idx = 0
                phase = "find_obj"
                continue
            env.act_pick(k, k)
            obs2 = env.observe()
            ok = (obs2["held_meas"] == k) if verify else True
            if ok:
                if cfg.scene_memory:
                    scene_obj[k] = -2
                consecutive_fail = 0
                phase = "find_bin"; target_room = None; search_idx = 0; search_miss = 0
            else:
                consecutive_fail += 1
                if cfg.scene_memory and k not in obs2["objs_here"] and obs2["held_meas"] != k:
                    scene_obj.pop(k, None)
                    phase = "find_obj"; target_room = None; search_idx = 0
            continue

        elif phase == "find_bin":
            if target_room is None:
                if cfg.scene_memory and k in scene_bin:
                    target_room = scene_bin[k]
                else:
                    target_room = (int(obs["room"]) + (search_idx % ROOMS)) % ROOMS
                    search_idx += 1
            if obs["room"] != target_room:
                env.act_move(int(target_room), k)
                continue
            if k in obs["bins_here"]:
                if cfg.scene_memory:
                    scene_bin[k] = int(obs["room"])
                target_room = None; search_idx = 0
                phase = "place"
                continue
            else:
                if cfg.scene_memory and scene_bin.get(k) == obs["room"]:
                    scene_bin.pop(k, None)
                target_room = (int(obs["room"]) + 1) % ROOMS
                env.act_move(int(target_room), k)
                continue

        elif phase == "place":
            if verify and holding_lost:
                consecutive_fail += 1
                env.act_place(k, k)       # 无回滚路径：空抓反复尝试（卡死）
                continue
            if k not in obs["bins_here"]:
                if cfg.scene_memory:
                    scene_bin.pop(k, None)
                phase = "find_bin"; target_room = None; search_idx = 0
                continue
            env.act_place(k, k)
            obs2 = env.observe()
            delivered_now = (k in env.delivered) if not verify else (k in obs2["delivered_here"])
            if delivered_now:
                pending.pop(0)
                if cfg.scene_memory:
                    scene_obj.pop(k, None); scene_bin.pop(k, None)
                phase = "find_obj"; target_room = None; search_idx = 0
                consecutive_fail = 0; held_miss = 0; search_miss = 0
                job_start_t = env.t
            else:
                consecutive_fail += 1
                if verify and obs2["held_meas"] != k and rollback:
                    scene_obj.pop(k, None)
                    phase = "find_obj"; target_room = None; search_idx = 0
            continue

        if job_start_t == 0:
            job_start_t = env.t

    return {
        "success": len(env.delivered) == env.H,
        "progress": len(env.delivered) / env.H,
        "delivered": len(env.delivered),
        "steps": env.t,
        "fallen": any(ty == "FALL" for (_, ty, _) in env.events),
        "lost": any(ty == "LOST" for (_, ty, _) in env.events),
        "events": env.events,
    }


def evaluate(cfg: Config, H: int, p: float, n_eps: int = 200,
             seed: int = 0) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        rng = random.Random(seed + 10007 * ep + 131 * H)
        env = Env(rng=rng, H=H, p_perturb=p, max_steps=12 + 7 * H)
        env.reset()
        rs.append(run_episode(env, cfg))
    return {
        "success": sum(r["success"] for r in rs) / len(rs),
        "progress": sum(r["progress"] for r in rs) / len(rs),
        "steps": sum(r["steps"] for r in rs) / len(rs),
        "fall": sum(r["fallen"] for r in rs) / len(rs),
        "lost": sum(r["lost"] for r in rs) / len(rs),
    }


CFGS = [
    ("B1 flat reactive", Config()),
    ("B2 +memory +verify", Config(scene_memory=True, verify=True)),
    ("B3 +checkpoint +fall-aware", Config(scene_memory=True, verify=True,
                                          checkpoint_rollback=True, fall_aware=True)),
    ("B4 +budget arbitration (LATCH)", Config(scene_memory=True, verify=True,
                                              checkpoint_rollback=True, fall_aware=True,
                                              arbitration=True)),
]


def main() -> None:
    print("=" * 92)
    print("LATCH v1 synthetic self-check | 3 rooms, H ∈ {3,5,7}, p ∈ {0,0.15,0.30,0.45}, 200 eps/cell")
    print("指标：success=全任务成功率；progress=已交付目标比例；steps=平均步数；fall=跌倒回合比例")
    print("=" * 92)
    for H in (3, 5, 7):
        for p in (0.0, 0.15, 0.30, 0.45):
            print(f"--- H={H}  p={p:.2f} ---")
            for name, cfg in CFGS:
                m = evaluate(cfg, H, p, n_eps=200)
                print(f"{name:32s} succ={m['success']:.2f} prog={m['progress']:.2f} "
                      f"steps={m['steps']:.1f} fall={m['fall']:.2f} lost={m['lost']:.2f}")

    print("\n" + "=" * 92)
    print("[消融] H=5/7, p=0.30, 200 eps/cell（Full=LATCH B4）")
    print("=" * 92)
    full = dict(scene_memory=True, verify=True, checkpoint_rollback=True,
                fall_aware=True, arbitration=True)
    abls = [
        ("LATCH full", Config(**full)),
        ("-arbitration", Config(**{**full, "arbitration": False})),
        ("-fall_aware", Config(**{**full, "fall_aware": False})),
        ("-checkpoint_rollback", Config(**{**full, "checkpoint_rollback": False})),
        ("-verify", Config(**{**full, "verify": False})),
        ("-scene_memory", Config(**{**full, "scene_memory": False})),
        ("-all (flat)", Config()),
    ]
    for H in (5, 7):
        print(f"--- ablation H={H} p=0.30 ---")
        for name, cfg in abls:
            m = evaluate(cfg, H, 0.30, n_eps=200)
            print(f"{name:24s} succ={m['success']:.2f} prog={m['progress']:.2f} "
                  f"steps={m['steps']:.1f} fall={m['fall']:.2f}")
    print("=" * 92)


if __name__ == "__main__":
    main()
