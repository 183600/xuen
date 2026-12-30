#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def mde(p, n, rho):
    z = 1.959963984540054 + 0.8416212335729143
    return z * math.sqrt(2.0 * p * (1.0 - p) * (1.0 - rho) / n)


def n_required(p, delta, rho):
    z = 1.959963984540054 + 0.8416212335729143
    return 2.0 * p * (1.0 - p) * (1.0 - rho) * (z / delta) ** 2


def leaderboard_roadmap():
    data = json.loads((HERE / "unibot_leaderboard_2026-12-30.json").read_text(encoding="utf-8"))
    tasks = data["tasks"]
    models = data["models"]
    p = np.array([[mt["success_rate"] for mt in m["task_metrics"]] for m in models], dtype=float) / 100.0
    mean = p.mean(axis=0)
    top = p.max(axis=0)
    sd = p.std(axis=0, ddof=1)
    noise = np.sqrt(np.mean(p * (1.0 - p) / 10.0, axis=0))
    ratio = sd / noise
    order = np.argsort(-ratio)

    print("== A. 任务级模型信号 vs 10-run 二项噪声 ==")
    print("task | mean% | top% | headroom_pp | between_model_sd_pp | binomial_noise_sd_pp | sd/noise")
    for i in order[:12]:
        print(
            f"{tasks[i]} | {mean[i]*100:.1f} | {top[i]*100:.1f} | {(1-top[i])*100:.1f} | "
            f"{sd[i]*100:.1f} | {noise[i]*100:.1f} | {ratio[i]:.2f}"
        )
    print(f"all_tasks: mean_between_model_sd={sd.mean()*100:.2f}pp, mean_binomial_noise_sd={noise.mean()*100:.2f}pp")
    print(f"tasks_with_between_sd_gt_binomial_noise={int((ratio > 1).sum())}/32; ratio_range=[{ratio.min():.2f},{ratio.max():.2f}]")
    for name in ["Hang the Cup", "Plug Charger", "Color Arrangement", "Organize Stationery", "Remove Pinned Note"]:
        i = tasks.index(name)
        print(
            f"pilot_check {name}: mean={mean[i]*100:.1f} top={top[i]*100:.1f} "
            f"head={(1-top[i])*100:.1f} sd={sd[i]*100:.1f} ratio={ratio[i]:.2f}"
        )

    print("\n== B. 门控 MDE 与所需 run 数（正态近似，p=0.27） ==")
    p0 = 0.27
    for label, n in [("1任务x10", 10), ("3任务x10", 30), ("10任务x10", 100), ("32任务x10", 320), ("32任务x30", 960)]:
        vals = [mde(p0, n, r) * 100 for r in (0.0, 0.4, 0.7)]
        print(f"{label} n={n}: MDE rho0/0.4/0.7 = {vals[0]:.1f}/{vals[1]:.1f}/{vals[2]:.1f} pp")
    for delta in (0.05, 0.10):
        for rho in (0.4, 0.7):
            n = n_required(p0, delta, rho)
            print(
                f"delta={int(delta*100)}pp rho={rho}: n_required~{n:.0f} runs "
                f"(~{n/10:.1f} task-equivalents at 10 runs/task)"
            )
    for label, n, p_sub in [("亚任务事件100", 100, 0.8), ("亚任务事件200", 200, 0.8), ("终止判定200", 200, 0.7)]:
        vals = [mde(p_sub, n, r) * 100 for r in (0.4, 0.7)]
        print(f"{label}: MDE rho0.4/0.7 = {vals[0]:.1f}/{vals[1]:.1f} pp")

    dm = json.loads((HERE / "unibot_dataset_meta_summary_2026-12-30.json").read_text(encoding="utf-8"))["tasks"]
    lens = sorted(d["total_frames"] / d["total_episodes"] / d["fps"] for d in dm.values())
    ev_dur = float(np.mean([[mt["avg_duration_sec"] for mt in m["task_metrics"]] for m in models]))
    print("\n== C. 演示时域 vs 评测时域 ==")
    print(f"demo_episode_sec min={lens[0]:.1f} median={np.median(lens):.1f} max={lens[-1]:.1f}")
    print(f"leaderboard_eval_mean_duration_sec={ev_dur:.2f}; ratio_to_demo_median={ev_dur/np.median(lens):.2f}x")
    print(f"episodes_total={sum(d['total_episodes'] for d in dm.values())}; horizon_180s_over_demo_median={180.0/np.median(lens):.1f}x")


def simulate(mode, n_episodes=50000, k_stages=4, durations=(1, 2, 3), e_plan=0.06,
             e_stage_fail=0.15, overshoot_fail=0.25, det_se=0.90, det_fpr=0.08,
             contract_se=0.95, contract_fpr=0.02, plan_catch=0.80,
             stagnation_repair=0.90, stagnation_limit=2, max_chunks=8, h=3, seed=20261230):
    rng = np.random.default_rng(seed)
    success = chunks_total = planner_calls_total = 0
    fail_plan = fail_term = fail_timeout = fail_stage = fail_overshoot = 0
    for _ in range(n_episodes):
        failed = False
        ep_chunks = 0
        planner_calls = 1
        for stage in range(k_stages):
            if rng.random() < e_stage_fail:
                fail_stage += 1
                failed = True
                break

            plan_error = rng.random() < e_plan
            if plan_error:
                if mode == "contract":
                    planner_calls += 1
                    if rng.random() < plan_catch:
                        plan_error = False
                    else:
                        ep_chunks += stagnation_limit
                        planner_calls += 1
                        if rng.random() < stagnation_repair:
                            plan_error = False
                if plan_error:
                    fail_plan += 1
                    failed = True
                    break

            if mode.startswith("fixed"):
                dd = int(rng.choice(durations))
                ep_chunks += h
                if dd > h:
                    fail_timeout += 1
                    failed = True
                    break
                extra = h - dd
                if extra > 0 and rng.random() < 1.0 - (1.0 - overshoot_fail) ** extra:
                    fail_overshoot += 1
                    failed = True
                    break
                continue

            d = int(rng.choice(durations))
            progress = 0
            stage_chunks = 0
            stage_done = False
            se, fpr = (contract_se, contract_fpr) if mode == "contract" else (det_se, det_fpr)
            while stage_chunks < max_chunks:
                stage_chunks += 1
                ep_chunks += 1
                progress += 1
                truly_done = progress >= d
                signal = rng.random() < (se if truly_done else fpr)
                if signal:
                    if truly_done:
                        stage_done = True
                        break
                    fail_term += 1
                    failed = True
                    break
                if truly_done:
                    if rng.random() < overshoot_fail:
                        fail_overshoot += 1
                        failed = True
                        break
            if failed:
                break
            if not stage_done:
                fail_timeout += 1
                failed = True
                break
        if not failed:
            success += 1
        chunks_total += ep_chunks
        planner_calls_total += planner_calls
    return {
        "mode": mode,
        "success": success / n_episodes,
        "mean_chunks": chunks_total / n_episodes,
        "planner_calls": planner_calls_total / n_episodes,
        "fail_plan": fail_plan / n_episodes,
        "fail_term": fail_term / n_episodes,
        "fail_timeout": fail_timeout / n_episodes,
        "fail_overshoot": fail_overshoot / n_episodes,
        "fail_stage": fail_stage / n_episodes,
    }


def hoc_mechanism_check():
    print("\n== D. 分层选项契约合成机制自检（非真机；每格 50k episodes） ==")
    print("假设：K=4 子任务；每子任务真实时长~U{1,2,3} chunk；每子任务执行阶段先验失败 0.15；")
    print("overshoot 失败 0.25；计划标签错误率 0.06；检测器 naive Se/FPR=0.90/0.08，contract=0.95/0.02；")
    print("contract 计划校验捕获 0.80，未捕获经停滞重规划修复 0.90。")
    configs = [
        ("fixed h=2", dict(mode="fixed", h=2, e_plan=0.0)),
        ("fixed h=3", dict(mode="fixed", h=3, e_plan=0.0)),
        ("naive_hier h=3", dict(mode="fixed", h=3, e_plan=0.06)),
        ("detector_only", dict(mode="detector")),
        ("contract", dict(mode="contract")),
    ]
    for label, kw in configs:
        r = simulate(**kw)
        print(
            f"{label:15s} success={r['success']:.3f} mean_chunks={r['mean_chunks']:.2f} "
            f"planner_calls={r['planner_calls']:.2f} fail_plan={r['fail_plan']:.3f} "
            f"fail_term={r['fail_term']:.3f} fail_overshoot={r['fail_overshoot']:.3f} "
            f"fail_timeout={r['fail_timeout']:.3f} fail_stage={r['fail_stage']:.3f}"
        )

    print("\n敏感度：contract 终止器 Se/FPR（其余同）")
    for se, fpr in [(0.95, 0.02), (0.90, 0.08), (0.80, 0.15), (0.60, 0.25)]:
        r = simulate("contract", contract_se=se, contract_fpr=fpr)
        print(
            f"Se={se:.2f} FPR={fpr:.2f}: success={r['success']:.3f} "
            f"fail_term={r['fail_term']:.3f} fail_overshoot={r['fail_overshoot']:.3f}"
        )
    print("敏感度：计划错误率 e_plan（contract vs naive_hier h=3）")
    for e in (0.0, 0.06, 0.15, 0.30):
        rc = simulate("contract", e_plan=e)
        rn = simulate("fixed", h=3, e_plan=e)
        print(f"e_plan={e:.2f}: contract={rc['success']:.3f} naive_hier={rn['success']:.3f}")


def main():
    leaderboard_roadmap()
    hoc_mechanism_check()


if __name__ == "__main__":
    main()
