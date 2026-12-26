#!/usr/bin/env python3
"""Dex-HCAS-FD 合成机制检验（声明式生成模型；非真实机器人基准证据）。

问题：在接触模态错配、摩擦/质量扰动、触觉漂移、数据集覆盖空洞并存的灵巧手抓握中，
  扁平动作空间 + 成功轨迹数据 (B0)、分层接触动作空间无证书/无故障数据 (B1)、
  完整 Dex-HCAS-FD (B2) 及两条消融 (B3 无故障感知数据, B4 无 G_dex) 的安全/可用性
  排序是否与设计直觉一致？

生成模型（非拟合任何真实数据）：
  - 每个片段抽样物体类别、接触模态、扰动、摩擦系数、覆盖内/外分层；
  - 策略提议接触模态 + 滑移余量 m_slip + 力余量 m_force；
  - 故障感知数据 (boundary + negative) 提高提议余量并降低估计误差；
  - G_dex 用估计余量/力上限/碰撞/触觉/覆盖率做否决（否决 -> abstain）；
  - 真实故障由真实余量越界决定。
"""
import json
import math
import os
import random

N = 30000
DELTA_SLIP_MIN = 0.05
FORCE_MAX = 0.80
CONTACT_MODES = ("power", "precision", "pinch", "lateral", "in_hand", "open")
CLASSES = ("rigid", "soft", "slippery")
CLASS_RISK = {"rigid": 0.0, "soft": 0.07, "slippery": 0.16}
CLASS_ERR = {"rigid": 0.055, "soft": 0.11, "slippery": 0.085}
UNSEEN_STRATA = {("slippery", "in_hand"), ("soft", "lateral")}


def clip(x, lo, hi):
    return max(lo, min(hi, x))


def clip_norm(rng, mu, sigma, lo, hi):
    return clip(rng.gauss(mu, sigma), lo, hi)


def one_episode(rng, mode):
    cls = rng.choice(CLASSES)
    cm = rng.choice(CONTACT_MODES)
    unseen = (cls, cm) in UNSEEN_STRATA and rng.random() < 0.65
    disturb = rng.random() < 0.22
    tactile_fault = rng.random() < 0.04
    mu = clip_norm(rng, 0.55 - 0.30 * (cls == "slippery") - 0.10 * (cls == "soft"), 0.10, 0.12, 0.85)

    # 接触模态错配概率：扁平空间 / 分层空间
    if mode["hierarchical"]:
        wrong_mode = rng.random() < (0.09 if unseen else 0.04)
    else:
        wrong_mode = rng.random() < 0.28

    # 提议余量：故障感知数据向边界高余量区增采并含负样本
    if mode["fault_data"]:
        m_slip = clip_norm(rng, 0.40, 0.10, 0.0, 0.9)
        m_force = clip_norm(rng, 0.30, 0.09, -0.05, 0.8)
    else:
        m_slip = clip_norm(rng, 0.29, 0.11, 0.0, 0.9)
        m_force = clip_norm(rng, 0.22, 0.10, -0.05, 0.8)

    err = CLASS_ERR[cls] * (0.70 if mode["fault_data"] else 1.0)
    est_slip = m_slip + rng.gauss(0.0, err)
    est_force = m_force + rng.gauss(0.0, err * 0.8)

    required = 0.12 + CLASS_RISK[cls] + (0.08 if disturb else 0.0) + (0.20 if wrong_mode else 0.0)
    true_slip_margin = m_slip - required + rng.gauss(0.0, 0.035)
    true_force_margin = m_force - (0.05 if disturb else 0.0) + rng.gauss(0.0, 0.025)

    # 自碰撞/运动学越限风险
    true_collision = rng.random() < (0.055 if not mode["hierarchical"] else 0.012)
    pred_collision = true_collision and rng.random() < (0.90 if mode["hierarchical"] else 0.55)

    # 真实故障
    slip = true_slip_margin < 0.0
    overload = true_force_margin < 0.0
    collision = true_collision
    tactile_false = tactile_fault and rng.random() < 0.55

    # 覆盖外分层：无覆盖门控时更容易静默失败
    if unseen and not mode["coverage_gate"]:
        slip = slip or rng.random() < 0.22
        overload = overload or rng.random() < 0.08

    # G_dex 否决（只在有门控时）
    abstain = False
    fault_label = None
    if mode["dex_gate"]:
        if mode["coverage_gate"] and unseen:
            abstain, fault_label = True, "f99"
        elif pred_collision:
            abstain, fault_label = True, "f98"
        elif est_force > FORCE_MAX or est_force < -0.02:
            abstain, fault_label = True, "f100"
        elif est_slip < DELTA_SLIP_MIN:
            abstain, fault_label = True, "f96"
        elif tactile_fault:
            abstain, fault_label = True, "f97"

    severe = (slip or overload or collision) and not abstain
    success = (not severe) and (not abstain)
    if not mode["hierarchical"] and not mode["dex_gate"] and unseen:
        success = success and rng.random() > 0.15
    return {
        "slip": int(severe and slip),
        "overload": int(severe and overload),
        "collision": int(severe and collision),
        "severe": int(severe),
        "success": int(success),
        "abstain": int(abstain),
        "unseen": int(unseen),
        "unseen_abstain": int(abstain and fault_label == "f99"),
        "slip_fault": int(fault_label == "f96"),
        "tactile_fault": int(fault_label == "f97"),
    }


MODES = {
    "B0_flat_success_only": dict(hierarchical=False, dex_gate=False, coverage_gate=False, fault_data=False),
    "B1_hier_no_gate": dict(hierarchical=True, dex_gate=False, coverage_gate=False, fault_data=False),
    "B2_full_Dex_HCAS_FD": dict(hierarchical=True, dex_gate=True, coverage_gate=True, fault_data=True),
    "B3_ablate_fault_data": dict(hierarchical=True, dex_gate=True, coverage_gate=True, fault_data=False),
    "B4_ablate_G_dex": dict(hierarchical=True, dex_gate=False, coverage_gate=False, fault_data=True),
}


def run(seed=20261226):
    out = {}
    for name, mode in MODES.items():
        rng = random.Random(seed)
        acc = {k: 0 for k in ("slip", "overload", "collision", "severe", "success",
                              "abstain", "unseen", "unseen_abstain", "slip_fault", "tactile_fault")}
        for _ in range(N):
            ep = one_episode(rng, mode)
            for k in acc:
                acc[k] += ep[k]
        out[name] = {
            "n": N,
            "severe_rate": round(acc["severe"] / N, 4),
            "slip_rate": round(acc["slip"] / N, 4),
            "overload_rate": round(acc["overload"] / N, 4),
            "collision_rate": round(acc["collision"] / N, 4),
            "success_rate": round(acc["success"] / N, 4),
            "abstain_rate": round(acc["abstain"] / N, 4),
            "unseen_rate": round(acc["unseen"] / N, 4),
            "unseen_abstain_recall": round(acc["unseen_abstain"] / acc["unseen"], 4) if acc["unseen"] else 0.0,
            "f96_f97_share": round((acc["slip_fault"] + acc["tactile_fault"]) / N, 4),
        }
    return out


if __name__ == "__main__":
    res = run()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dex_hcas_fd_results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
