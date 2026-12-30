#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SPINE (state estimation + platform contract) self-check for UniBot v1.5.
Inputs (local, retrieved 2026-12-30):
  unibot_leaderboard_2026-12-30.json
  unibot_dataset_meta_summary_2026-12-30.json
  unibot_pose_sample_summary_2026-12-30.json
  unibot_schema_audit_2026-12-30.json
"""
import json, math, statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent

def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))

def wilson(p, n, z=1.96):
    den = 1 + z*z/n
    c = (p + z*z/(2*n)) / den
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return c-h, c+h

def main():
    L = load("unibot_leaderboard_2026-12-30.json")
    D = load("unibot_dataset_meta_summary_2026-12-30.json")
    P = load("unibot_pose_sample_summary_2026-12-30.json")
    A = load("unibot_schema_audit_2026-12-30.json")

    print("== [0] SCHEMA / PLATFORM CONTRACT AUDIT ==")
    print(f"tasks={A['n_tasks']} distinct_feature_sets={A['distinct_feature_sets']} features={A['n_features']} "
          f"state_fields={len(A['state_fields'])} action_fields={len(A['action_fields'])} aux={len(A['aux_fields'])}")
    sd, ad = A['dataset_state_dims'], A['dataset_action_dims']
    od = A['deployment_obs_state_dims_catalog']
    aj, ae = A['deployment_action_dims_joint_catalog'], A['deployment_action_dims_ee_catalog']
    print(f"dataset_state_dims={sd} deployment_obs_state_catalog={od} ({od/sd*100:.1f}%) images=4")
    print(f"dataset_action_dims={ad} deployment_action_joint={aj} ({aj/ad*100:.1f}%) ee={ae} ({ae/ad*100:.1f}%)")
    dup = sum(A['duplicate_or_derived_state_dims'].values())
    print(f"duplicate_or_derived_state_dims={dup}/{sd} ({dup/sd*100:.1f}%) canonical_unique={sd-dup}")
    bt = A['base_torso_transform_check']
    print(f"base_torso_transform n={bt['n_pairs']} median={bt['median_mm']:.6f}mm p95={bt['p95_mm']:.6f}mm max={bt['max_mm']:.6f}mm")
    # dataset-level facts
    tasks = D['tasks']
    valid_all_one = all(t['stats']['observation.state.recomputed_ee_valid']['min'][0] == 1 and
                        t['stats']['observation.state.recomputed_ee_valid']['max'][0] == 1 for t in tasks.values())
    print(f"recomputed_ee_valid_constant_1_tasks={sum(1 for t in tasks.values() if t['stats']['observation.state.recomputed_ee_valid']['min'][0]==1 and t['stats']['observation.state.recomputed_ee_valid']['max'][0]==1)}/{len(tasks)} all_one={valid_all_one}")
    tot_e = sum(t['total_episodes'] for t in tasks.values())
    tot_f = sum(t['total_frames'] for t in tasks.values())
    print(f"episodes_total={tot_e} frames_total={tot_f} hours_at_30fps={tot_f/30/3600:.2f} per_task_episodes=[{min(t['total_episodes'] for t in tasks.values())},{max(t['total_episodes'] for t in tasks.values())}]")
    for field in ['observation.state.state_torso', 'observation.state.state_d435']:
        mins = [t['stats'][field]['min'] for t in tasks.values()]
        maxs = [t['stats'][field]['max'] for t in tasks.values()]
        stds = [t['stats'][field]['std'] for t in tasks.values()]
        gmin = [min(m[j] for m in mins) for j in range(6)]
        gmax = [max(m[j] for m in maxs) for j in range(6)]
        avstd = [statistics.mean(s[j] for s in stds) for j in range(6)]
        maxstd = [max(s[j] for s in stds) for j in range(6)]
        print(field)
        print("  global_min", [round(x, 4) for x in gmin])
        print("  global_max", [round(x, 4) for x in gmax])
        print("  mean_within_std", [round(x, 5) for x in avstd])
        print("  max_within_std", [round(x, 5) for x in maxstd])

    print("\n== [1] LEADERBOARD: HIDDEN-STATE-HEAVY SUBSET ==")
    tasks_l = L['tasks']; models = L['models']
    idx = {t: i for i, t in enumerate(tasks_l)}
    hidden = ["Unlock", "Open Pill Bottle", "Plug Charger", "Plug In Ethernet", "Hang the Cup",
              "Fold Towel", "Syringe Water Transfer", "Zip Up", "Stack Bowls", "Stack Cups",
              "Pick Out Battery", "Store Earphones"]
    Pmat = {m['model_name']: [mt['success_rate'] for mt in m['task_metrics']] for m in models}
    task_mean = {t: statistics.mean(Pmat[m][idx[t]] for m in Pmat) for t in tasks_l}
    hm = [task_mean[t] for t in hidden]
    rm = [task_mean[t] for t in tasks_l if t not in hidden]
    diff = statistics.mean(hm) - statistics.mean(rm)
    se = math.sqrt(statistics.stdev(hm)**2/len(hm) + statistics.stdev(rm)**2/len(rm))
    print("hidden_subset=", hidden)
    print(f"hidden_mean={statistics.mean(hm):.2f} rest_mean={statistics.mean(rm):.2f} diff={diff:.2f}pp task_level_SE={se:.2f} 95CI=[{diff-1.96*se:.2f},{diff+1.96*se:.2f}]")
    per_model = []
    for m in Pmat:
        h = statistics.mean(Pmat[m][idx[t]] for t in hidden)
        r = statistics.mean(Pmat[m][i] for i, t in enumerate(tasks_l) if t not in hidden)
        per_model.append((m, h - r, h, r))
    print("models_hidden<rest=", sum(1 for x in per_model if x[1] < 0), "/", len(per_model),
          "mean_per_model_diff=", round(statistics.mean(x[1] for x in per_model), 2))
    for m, d, h, r in sorted(per_model, key=lambda x: x[1]):
        print(f"  {m}: hidden={h:.1f} rest={r:.1f} diff={d:+.1f}")
    print("task_means_bottom5=", sorted(((round(v, 2), k) for k, v in task_mean.items()))[:5])
    print("hidden_task_means_low_to_high=", sorted(round(task_mean[t], 2) for t in hidden))

    print("\n== [2] STATE/TIME ALIGNMENT (POSE SAMPLE, n=9600 frames) ==")
    lag = P['aggregate']['action_state_lag']
    for k in sorted(lag, key=int):
        v = lag[k]
        print(f"lag={k} pos_med_mm={v['pos_med_mm']:.3f} rot_med_deg={v['rot_med_deg']:.3f} joint_L2_med={v['joint_L2_med']:.4f}")
    best = min(lag, key=lambda k: lag[k]['pos_med_mm'])
    l0, lb = lag['0'], lag[best]
    print(f"best_lag={best} (~{int(best)*1000/30:.0f}ms@30fps) pos_change={(lb['pos_med_mm']/l0['pos_med_mm']-1)*100:+.1f}% "
          f"rot_change={(lb['rot_med_deg']/l0['rot_med_deg']-1)*100:+.1f}% joint_change={(lb['joint_L2_med']/l0['joint_L2_med']-1)*100:+.1f}%")
    ag = P['aggregate']
    print(f"static_frac_lt_0.02={ag['static_frac_lt_0.02']:.3f} slow_frac_lt_0.05={ag['slow_frac_lt_0.05']:.3f} fast_frac_gt_0.2={ag['fast_frac_gt_0.2']:.3f}")
    print(f"pose_bins_occupied={ag['pose_bins_occupied']} top10_frac={ag['pose_bins_top10_frac']:.3f} top20_frac={ag['pose_bins_top20_frac']:.3f} perplexity={ag['pose_bins_perplexity']:.1f} inv_simpson={ag['pose_bins_inv_simpson']:.1f}")
    print("gripper_quantiles=", [round(x, 3) for x in ag['gripper_quantiles']])

    print("\n== [3] RUN-LEVEL SAMPLE SIZES / WILSON 95% CI (unpaired) ==")
    for p in [0.25, 0.30]:
        for n in [10, 40, 100, 320, 9600]:
            lo, hi = wilson(p, n)
            print(f"p={p:.2f} n={n:5d} CI=[{lo*100:.1f},{hi*100:.1f}] halfwidth={(hi-lo)/2*100:.1f}pp")

    print("\n== [4] INTERVENTION / GATING BUDGET (ASSUMPTION GRID) ==")
    p0 = 0.25
    print("net_pp = 100 * pi * (r*(1-p) - c*p); p=0.25; pi=trigger rate, r=recovery among would-be failures, c=harm among would-be successes")
    for pi in [0.05, 0.10, 0.20, 0.30]:
        row = []
        for r, c in [(0.2, 0.0), (0.3, 0.02), (0.5, 0.05)]:
            row.append(f"r={r},c={c}: {100*pi*(r*(1-p0)-c*p0):+.1f}")
        print(f"pi={pi:.2f} | " + " | ".join(row))

    print("\n== [5] LATENCY / CHUNK BUDGETS (reference arithmetic) ==")
    print(f"frame_interval_30fps={1000/30:.1f}ms; 16_step_chunk={16*1000/30:.0f}ms; 8_step_chunk={8*1000/30:.0f}ms; 1s_policy_call_per_16_steps={1000/16:.1f}ms/step")
    for overhead in [20, 50, 100, 200]:
        print(f"added_overhead={overhead}ms -> {overhead/(1000/30):.1f} frame-intervals; {overhead/(16*1000/30)*100:.1f}% of 16-step chunk")

if __name__ == "__main__":
    main()
