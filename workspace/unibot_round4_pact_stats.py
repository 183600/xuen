#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PACT (Platform Assurance, Calibration & Task-safety) 第 4 轮统计自检。
输入均为 2026-12-30 本地快照：
  unibot_schema_audit_2026-12-30.json
  unibot_dataset_meta_summary_2026-12-30.json
  unibot_pose_sample_summary_2026-12-30.json
  unibot_leaderboard_2026-12-30.json
"""
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def rank(v):
    n = len(v)
    order = sorted(range(n), key=lambda i: v[i])
    r = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = rank(x), rank(y)
    n = len(x)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    rho = num / den if den else 0.0
    t = rho * math.sqrt((n - 2) / max(1e-12, 1 - rho * rho))
    return rho, t


def main():
    A = load("unibot_schema_audit_2026-12-30.json")
    D = load("unibot_dataset_meta_summary_2026-12-30.json")["tasks"]
    P = load("unibot_pose_sample_summary_2026-12-30.json")
    L = load("unibot_leaderboard_2026-12-30.json")

    tasks = L["tasks"]
    idx = {t: i for i, t in enumerate(tasks)}
    task_mean = {
        t: statistics.mean(m["task_metrics"][idx[t]]["success_rate"] for m in L["models"])
        for t in tasks
    }

    print("== [0] 接口/标定契约 ==")
    sd, ad = A["dataset_state_dims"], A["dataset_action_dims"]
    od = A["deployment_obs_state_dims_catalog"]
    aj, ae = A["deployment_action_dims_joint_catalog"], A["deployment_action_dims_ee_catalog"]
    dup = sum(A["duplicate_or_derived_state_dims"].values())
    print(f"state_dims: dataset={sd} deploy_obs={od} ({od/sd*100:.1f}%) unique_after_derived={sd-dup}")
    print(f"action_dims: dataset={ad} deploy_joint={aj} ({aj/ad*100:.1f}%) deploy_ee={ae} ({ae/ad*100:.1f}%)")
    bt = A["base_torso_transform_check"]
    print(f"base-torso transform residual: median={bt['median_mm']:.6f}mm p95={bt['p95_mm']:.6f}mm max={bt['max_mm']:.6f}mm")
    valid = sum(1 for t in D.values() if t["stats"]["observation.state.recomputed_ee_valid"]["min"][0] == 1 and
                t["stats"]["observation.state.recomputed_ee_valid"]["max"][0] == 1)
    print(f"recomputed_ee_valid constant=1 tasks: {valid}/{len(D)} (no negative labels)")
    missing_obs = ["state_torso", "state_d435", "waist_state_joint", "recomputed_ee_valid"]
    print("dataset state present but not in deploy catalog: state_torso, state_d435, waist_state_joint(only via lower_body), recomputed_ee_valid; action.action_torso/action.action_d435 also absent from deploy action catalog")

    print("\n== [1] 隐藏相机/躯干位姿在数据中显著变化 ==")
    for field in ["observation.state.state_d435", "observation.state.state_torso"]:
        max_ranges, max_stds = [], []
        channel_range_gt = [0] * 6
        for t, task in D.items():
            s = task["stats"][field]
            ranges = [s["max"][i] - s["min"][i] for i in range(6)]
            max_ranges.append(max(ranges))
            max_stds.append(max(s["std"]))
            for i in range(6):
                if ranges[i] > 0.05:
                    channel_range_gt[i] += 1
        print(field)
        print(f"  within-episode max range: median={statistics.median(max_ranges):.3f} p90={sorted(max_ranges)[int(0.9*len(max_ranges))-1]:.3f} max={max(max_ranges):.3f}")
        print(f"  within-episode max std: median={statistics.median(max_stds):.3f} max={max(max_stds):.3f}")
        print(f"  tasks with per-channel range>0.05: {channel_range_gt} / {len(D)}")

    print("\n== [2] 动作-状态时序与速度分布（起点/对齐） ==")
    ag = P["aggregate"]
    lag = ag["action_state_lag"]
    for k in sorted(lag, key=int):
        v = lag[k]
        print(f"  lag={k} ({int(k)*1000/30:.0f}ms): pos={v['pos_med_mm']:.3f}mm rot={v['rot_med_deg']:.3f}deg joint_L2={v['joint_L2_med']:.4f}")
    best = min(lag, key=lambda k: lag[k]["pos_med_mm"])
    l0, lb = lag["0"], lag[best]
    print(f"  best_lag={best} (~{int(best)*1000/30:.0f}ms) change: pos={(lb['pos_med_mm']/l0['pos_med_mm']-1)*100:+.1f}% "
          f"rot={(lb['rot_med_deg']/l0['rot_med_deg']-1)*100:+.1f}% joint={(lb['joint_L2_med']/l0['joint_L2_med']-1)*100:+.1f}%")
    print(f"  EE speed quantiles (m/s): {[round(x,3) for x in ag['speed_quantiles']]} max={ag['speed_max']:.3f}")
    print(f"  static<0.02={ag['static_frac_lt_0.02']:.3f} slow<0.05={ag['slow_frac_lt_0.05']:.3f} fast>0.2={ag['fast_frac_gt_0.2']:.3f}")
    print(f"  gripper quantiles: {[round(x,3) for x in ag['gripper_quantiles']]}")
    print(f"  frame=33.3ms; chunk16=533ms; chunk8=267ms; 1s_call/16_step=62.5ms/step")
    for overhead in [20, 50, 100, 200]:
        print(f"  overhead={overhead}ms -> {overhead/(1000/30):.1f} frames, {overhead/(16*1000/30)*100:.1f}% of chunk16")

    print("\n== [3] 相机/躯干运动与任务平均成功率（n=32，相关仅作弱证据） ==")
    crit = 2.042 / math.sqrt(2.042 ** 2 + 30)  # t(30) critical ~2.042 -> |rho|~0.349
    print(f"  |rho|>~{crit:.3f} 才达双侧 p<0.05 (n=32)")
    metrics = []
    for label, field, kind in [
        ("d435 max-range", "observation.state.state_d435", "range"),
        ("d435 max-std", "observation.state.state_d435", "std"),
        ("torso max-range", "observation.state.state_torso", "range"),
        ("torso max-std", "observation.state.state_torso", "std"),
    ]:
        vals = []
        for t in tasks:
            s = D[t]["stats"][field]
            vals.append(max(s["max"][i] - s["min"][i] for i in range(6)) if kind == "range" else max(s["std"]))
        rho, tstat = spearman(vals, [task_mean[t] for t in tasks])
        print(f"  {label:<16s} rho={rho:+.3f} t={tstat:+.2f}")
    vals = [P["tasks"][t]["action_state_pos_mm"] for t in tasks]
    rho, tstat = spearman(vals, [task_mean[t] for t in tasks])
    print(f"  {'action-state pos':<16s} rho={rho:+.3f} t={tstat:+.2f}")
    vals = [P["tasks"][t]["median_speed"] for t in tasks]
    rho, tstat = spearman(vals, [task_mean[t] for t in tasks])
    print(f"  {'median speed':<16s} rho={rho:+.3f} t={tstat:+.2f}")

    print("\n== [4] 安全干预净收益与需特定性 ==")
    print("  Delta_pp = 100 * [(1-p)*alpha*r - p*beta*c]；alpha=P(干预|会失败), beta=P(干预|会成功), r=挽救率, c=误伤率")
    p = 0.25
    print(f"  p=0.25: break-even 误伤 c_max = r*(1-p)/(p*beta_alpha) = 3*r/(beta/alpha)")
    for r in [0.05, 0.10, 0.20, 0.30]:
        print(f"    r={r:.2f}: c_max(alpha/beta=1)={r*(1-p)/p:.2f}, c_max(alpha/beta=2)={r*(1-p)/(2*p):.2f}, c_max(alpha/beta=4)={r*(1-p)/(4*p):.2f}")
    print("  equal trigger rate pi (alpha=beta): net_pp = 100*pi*(r*(1-p)-c*p)")
    for pi in [0.05, 0.10, 0.20, 0.30]:
        row = []
        for r, c in [(0.05, 0.02), (0.10, 0.05), (0.20, 0.05), (0.30, 0.10)]:
            row.append(f"r={r},c={c}:{100*pi*(r*(1-p)-c*p):+.1f}")
        print(f"    pi={pi:.2f} | " + " | ".join(row))

    print("\n== [5] Unitree 官方终止阈值 vs 本数据任务包络（引用，不当作安全评分） ==")
    print("  bad_orientation=1.0rad(57.3deg), joint_vel=10rad/s, ang_vel=6rad/s, winding=120C, casing=85C, low_battery=20%, lost_conn=1000ms")
    print(f"  数据 EE 速度 P95={ag['speed_quantiles'][4]:.3f}m/s P100={ag['speed_max']:.3f}m/s；>0.2m/s 帧占 {ag['fast_frac_gt_0.2']*100:.1f}%")
    print("  -> 任务级速度上限若拍脑袋设 0.2m/s 会裁剪 13.8% 的正常快帧；安全包络必须从数据分位数校准并避免误伤成功率。")

    print("\n== [6] 动作/状态维度重映射风险 ==")
    print(f"  dataset_state={sd}, unique_canonical={sd-dup}, deploy={od}: 32.5% 为重复/导出维度；若训练误用全量 83 维而部署只有 43 维，必须显式做字段映射/重建而不是截断。")
    print(f"  dataset_action={ad}, deploy=23(joint)或21(ee): 仅 21.6-23.7% 维度进入接口；action.action_d435/action.action_torso/waist/gripper_controls 在部署动作目录中不可直接提交。")


if __name__ == "__main__":
    main()
