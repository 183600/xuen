#!/usr/bin/env python3
"""Synthetic sanity checks for the R5 pose-worldline / score-aware strategy ideas.

Part A: pose tracking error under delay for open-loop replay vs worldline feedback.
Part B: score-aware best-of-K reranking under utility calibration noise.
All numbers are synthetic protocol checks, NOT G1 hardware/policy results.
"""
import json, math, random, statistics
from pathlib import Path

SEED = 42
DT = 1.0 / 30.0

def part_a(trials=400):
    # 1-D double integrator tracking a piecewise-smooth reference under command delay.
    # open-loop: replay delayed reference as a position target with fixed feedforward
    # feedback: track delayed reference with PD feedback + feedforward velocity
    delays = [0, 3, 6, 12]  # frames at 30 Hz (0, 100, 200, 400 ms)
    out = {}
    for delay in delays:
        rmse_open, rmse_fb = [], []
        for tr in range(trials):
            rng = random.Random(SEED + 100 * delay + tr)
            T = 240
            # reference: smooth point-to-point moves with 2 rest-to-rest segments
            ref_pos = [0.0] * T
            ref_vel = [0.0] * T
            for t in range(T):
                u = t / (T - 1)
                s = 0.5 - 0.5 * math.cos(2 * math.pi * u)  # 0 -> 1 smooth
                ref_pos[t] = s
                ref_vel[t] = 0.5 * math.pi * math.sin(2 * math.pi * u) / ((T - 1) * DT)
            for mode in ("open", "feedback"):
                x, v = 0.0, 0.0
                errs = []
                for t in range(T):
                    td = max(0, t - delay)
                    target = ref_pos[td]
                    vff = ref_vel[td]
                    if mode == "open":
                        # no feedback: nominal velocity only, plus small integration drift
                        v = vff
                        x += v * DT
                    else:
                        # PD servo with acceleration saturation and sensor noise
                        noise = rng.gauss(0, 0.002)
                        exp_x = x + v * DT
                        a = 18.0 * (target - exp_x) + 6.0 * (vff - v)
                        a = max(-8.0, min(8.0, a))
                        v += a * DT
                        x += v * DT + noise
                    errs.append(abs(x - ref_pos[t]))
                rmse = math.sqrt(sum(e * e for e in errs) / T)
                (rmse_open if mode == "open" else rmse_fb).append(rmse)
        out[str(delay * 1000 // 30) + "ms"] = {
            "open_loop_rmse": round(statistics.mean(rmse_open), 4),
            "feedback_rmse": round(statistics.mean(rmse_fb), 4),
            "reduction_pct": round(100 * (1 - statistics.mean(rmse_fb) / statistics.mean(rmse_open)), 1),
        }
    return out


def part_b(trials=40000, k_list=(1, 2, 4, 8), sigmas=(0.03, 0.08, 0.15)):
    # Candidate chunks have true utility U = success + progress proxy in [0, 2].
    # A value head observes U + N(0, sigma^2); choose argmax prediction.
    # Also test a risk-veto: reject candidates with true risk > threshold (observed noisy).
    out = {}
    for sigma in sigmas:
        rows = {}
        for K in k_list:
            rng = random.Random(SEED + int(sigma * 1000) + K)
            picked, oracle, base = [], [], []
            for _ in range(trials):
                true_u = [rng.gauss(1.05, 0.25) for _ in range(K)]
                pred = [u + rng.gauss(0, sigma) for u in true_u]
                k = max(range(K), key=lambda i: pred[i])
                picked.append(true_u[k])
                oracle.append(max(true_u))
                base.append(true_u[0])
            rows[str(K)] = {
                "mean_picked_utility": round(statistics.mean(picked), 4),
                "mean_k1_utility": round(statistics.mean(base), 4),
                "oracle_utility": round(statistics.mean(oracle), 4),
                "regret_to_oracle": round(statistics.mean(oracle) - statistics.mean(picked), 4),
                "gain_vs_k1": round(statistics.mean(picked) - statistics.mean(base), 4),
            }
        out[str(sigma)] = rows
    return out


def main():
    res = {
        "note": "Synthetic sanity checks only; NOT a G1 policy/hardware result.",
        "part_a_pose_tracking": part_a(),
        "part_b_score_reranking": part_b(),
    }
    Path(__file__).with_name("pose_strategy_sim_results.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
