#!/usr/bin/env python3
"""本轮微型数值验证：人形机器人主动深度感知（纯标准库，简化模型）。

实验 A：头部立体 / 腕部位移立体 / 多视角融合的度量深度误差。
实验 B：遮挡不确定下的主动视角选择 vs 固定前视。
实验 C：腰部协同对桌面可达域的影响（示意性运动学）。
"""
import json
import math
import random

random.seed(0)

F = 320.0          # focal length px @240x320
B_HEAD = 0.05      # head stereo baseline m
SIGMA_D = 0.30     # sub-pixel disparity noise px
Z_OBJ = 0.80       # nominal tabletop working distance m


def sigma_z(z, b, f=F, sd=SIGMA_D):
    return z * z * sd / (f * b)


def exp_a():
    zs = [0.4, 0.6, 0.8, 1.0]
    head = {f"{z:.1f}": round(sigma_z(z, B_HEAD) * 1000, 2) for z in zs}
    wrist = {f"{z:.1f}": round(sigma_z(z, 0.05) * 1000, 2)
             for z in [0.15, 0.20, 0.25, 0.30]}
    base = sigma_z(Z_OBJ, B_HEAD)
    fusion = {k: round(1000 * base / math.sqrt(k), 2) for k in [1, 2, 4, 8]}
    return {"head_sigma_mm": head, "wrist_motion_sigma_mm": wrist,
            "fusion_sigma_mm_at_0.8m": fusion}


def exp_b():
    """200 episodes; object may be occluded from the fixed forward view.

    Candidate probe views: yaw in [-25, 0, 25] deg. Each probe costs time c.
    Active policy: pick view maximizing expected variance reduction net cost;
    if all views occluded, fall back to wrist motion stereo (high cost).
    Success = grasp-region depth error < 5 mm.
    """
    trials = 2000
    threshold = 0.005
    fixed_success = 0
    active_success = 0
    probe_count = 0
    for _ in range(trials):
        obj_x = random.uniform(-0.25, 0.25)
        base_occ = random.random() < 0.30  # forward view occluded by arm/distractor
        # view observation: probability occluded depends on yaw & object offset
        views = [-25.0, 0.0, 25.0]
        p_occ = {}
        for v in views:
            align = abs(v - math.degrees(obj_x / Z_OBJ))
            p = 0.05 + 0.55 * (align / 25.0) ** 2
            if v == 0.0 and base_occ:
                p = 0.95
            p_occ[v] = min(p, 0.98)
        # fixed forward
        if random.random() > p_occ[0.0]:
            err = abs(random.gauss(0.0, sigma_z(Z_OBJ, B_HEAD)))
            if err < threshold:
                fixed_success += 1
        # active: expected information gain ~ (1-p_occ) * log(1+1/sigma^2)
        # try up to 2 probes; probe cost modeled as slight extra time only
        chosen = max(views, key=lambda v: (1.0 - p_occ[v]) * (1.0 - 0.2 * (v != 0.0)))
        probe_count += 1
        success = False
        for attempt in range(2):
            v = chosen if attempt == 0 else max(
                [v for v in views if v != chosen],
                key=lambda v: (1.0 - p_occ[v]))
            if random.random() > p_occ[v]:
                n_views = attempt + 1
                err = abs(random.gauss(0.0, sigma_z(Z_OBJ, B_HEAD) / math.sqrt(n_views)))
                if err < threshold:
                    success = True
                break
            if attempt == 1:
                # fallback wrist motion stereo: accurate but costly
                probe_count += 1
                err = abs(random.gauss(0.0, sigma_z(0.20, 0.05)))
                if err < threshold:
                    success = True
        if success:
            active_success += 1
    return {"trials": trials, "threshold_mm": threshold * 1000,
            "fixed_front_success": round(fixed_success / trials, 4),
            "active_success": round(active_success / trials, 4),
            "mean_probes": round(probe_count / trials, 3)}


def exp_c():
    """示意性：桌面高度 0.75 m；肩部静止 (x=0.10,z=1.05)；
    臂展 0.62 m；腰前倾 ±25° 与下肢下蹲 0.12 m 改变肩部位置。
    计算桌面 x∈[0.25,0.85], y∈[-0.35,0.35] 的可达比例。
    """
    table_z = 0.75
    arm = 0.62
    ys = [i * 0.05 for i in range(-7, 8)]
    xs = [0.25 + i * 0.05 for i in range(13)]

    def reach_frac(waist_deg, crouch):
        th = math.radians(waist_deg)
        torso = 0.30
        sx = 0.10 + torso * math.sin(th)
        sz = 1.05 - torso * (1 - math.cos(th)) - crouch
        cnt = 0
        for x in xs:
            for y in ys:
                d = math.sqrt((x - sx) ** 2 + (y - 0.0) ** 2 + (table_z - sz) ** 2)
                if d <= arm:
                    cnt += 1
        return cnt / (len(xs) * len(ys))

    fixed = reach_frac(0.0, 0.0)
    waist_only = max(reach_frac(a, 0.0) for a in (-25, 25))
    whole = max(reach_frac(a, c) for a in (-25, 25) for c in (0.08, 0.12, 0.16))
    return {"fixed_torso_reachable_frac": round(fixed, 3),
            "waist_only_best_frac": round(waist_only, 3),
            "waist_plus_crouch_best_frac": round(whole, 3)}


if __name__ == "__main__":
    res = {"exp_a_depth_uncertainty": exp_a(),
           "exp_b_active_view": exp_b(),
           "exp_c_whole_body_reach": exp_c()}
    print(json.dumps(res, ensure_ascii=False, indent=2))
