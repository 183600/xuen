#!/usr/bin/env python3
"""Round-4 quick synthetic checks for UniBot 'rapid prototype + deployment' proposals.

Part A: availability multiplier (zero-score risk) for naive vs hardened runtime shell.
Part B: two-tier evaluation (fast smoke bench + full regression) expected cost & error rates.
All parameters are explicit synthetic assumptions; the point is protocol sanity, not G1 policy.
"""
import json
import math
from statistics import NormalDist
from pathlib import Path

N = NormalDist()
SEED_NOTE = "synthetic parameters; paired episode-level score difference sd=0.35"


def part_a():
    modes = ["port_bind", "schema", "nan", "timeout", "camera_drop",
             "reset_leak", "dependency", "watchdog"]
    p_naive = dict(zip(modes, [0.010, 0.010, 0.010, 0.010, 0.005, 0.005, 0.005, 0.005]))
    p_hard = dict(zip(modes, [0.0010, 0.0005, 0.0005, 0.0010, 0.0005, 0.0005, 0.0002, 0.0005]))
    base_score = 0.25  # leaderboard prior "<30%"

    def pvalid(p):
        v = 1.0
        for x in p.values():
            v *= (1.0 - x)
        return v

    pn, ph = pvalid(p_naive), pvalid(p_hard)
    return {
        "modes": modes,
        "p_naive": p_naive,
        "p_hardened": p_hard,
        "P_valid_naive": pn,
        "P_valid_hardened": ph,
        "zero_prob_naive": 1.0 - pn,
        "zero_prob_hardened": 1.0 - ph,
        "effective_score_naive": base_score * pn,
        "effective_score_hardened": base_score * ph,
        "relative_gain_pp": 100.0 * base_score * (ph - pn),
        "relative_gain_pct": 100.0 * (ph - pn) / pn,
        "base_score": base_score,
    }


def part_b():
    sd = 0.35          # paired per-episode score-difference sd (synthetic, rho~0.7)
    K_full = 512
    z_full = N.inv_cdf(0.95)   # one-sided 5% full gate
    z_smoke = 0.50             # loose smoke gate: point estimate > 0.5 SE (screen, not a test)
    scenarios = {
        "null": 0.0,
        "small_pos": 0.03,
        "medium_pos": 0.05,
        "large_pos": 0.10,
        "neg": -0.03,
    }

    def pass_prob(d, k, z):
        se = sd / math.sqrt(k)
        return 1.0 - N.cdf(z - d / se)

    rows = {}
    for ks in [16, 32, 64, 128]:
        se_full = sd / math.sqrt(K_full)
        se_smoke = sd / math.sqrt(ks)
        scen = {}
        for name, d in scenarios.items():
            ps = pass_prob(d, ks, z_smoke)
            pf = pass_prob(d, K_full, z_full)
            # sequential accept prob; false rejection of true positives at smoke is 1-ps
            accept = ps * pf
            scen[name] = {
                "smoke_pass": ps,
                "full_pass": pf,
                "overall_accept": accept,
                "false_reject": (1.0 - accept) if d > 0 else None,
                "expected_episodes": ks + ps * K_full,
            }
        # expected cost if 30% of candidates are true positives with d=0.04, 70% null
        mix = {"medium_pos": 0.30, "null": 0.70}
        exp_ep = sum(w * scen[n]["expected_episodes"] for n, w in mix.items())
        rows[str(ks)] = {
            "eps": scen,
            "mix_expected_episodes": exp_ep,
            "speedup_vs_always_full": K_full / exp_ep,
        }
    return {
        "assumptions": {"sd": sd, "K_full": K_full,
                        "z_full": z_full, "z_smoke": z_smoke},
        "rows": rows,
        "always_full_episodes": K_full,
    }


def main():
    out = {"part_a": part_a(), "part_b": part_b(), "note": SEED_NOTE}
    p = Path(__file__).with_name("unibot_rpl_smoke_sim_results.json")
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    a = out["part_a"]
    print(f"P_valid naive={a['P_valid_naive']:.4f} hardened={a['P_valid_hardened']:.4f} "
          f"gain=+{a['relative_gain_pp']:.2f}pp")
    b = out["part_b"]
    for ks, r in b["rows"].items():
        e = r["eps"]
        print(f"K_s={ks:>3}: exp_eps={r['mix_expected_episodes']:.0f} "
              f"speedup={r['speedup_vs_always_full']:.1f}x "
              f"accept_null={e['null']['overall_accept']:.3f} "
              f"accept_d04={e['medium_pos']['overall_accept']:.3f} "
              f"accept_d08={e['large_pos']['overall_accept']:.3f} "
              f"accept_neg={e['neg']['overall_accept']:.3f}")


if __name__ == "__main__":
    main()
