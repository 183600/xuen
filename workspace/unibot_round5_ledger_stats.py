#!/usr/bin/env python3
import json
import math
from statistics import NormalDist

ND = NormalDist()
Z_ALPHA = ND.inv_cdf(0.95)
Z_BETA = ND.inv_cdf(0.80)


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, centre - half, centre + half


def paired_ni_n(p, rho, margin, power=0.80, alpha=0.05):
    z_a = ND.inv_cdf(1 - alpha)
    z_b = ND.inv_cdf(power)
    var_pair = 2 * p * (1 - p) * (1 - rho)
    return math.ceil(((z_a + z_b) ** 2) * var_pair / (margin ** 2))


def paired_ni_power(p, rho, margin, n, alpha=0.05):
    z_a = ND.inv_cdf(1 - alpha)
    se = math.sqrt(2 * p * (1 - p) * (1 - rho) / n)
    return ND.cdf(margin / se - z_a)


def main():
    out = []
    out.append("=== Round 5 LEDGER stats: quantization + open-source gates ===")

    # 1) Paired non-inferiority sample size for quantization gate
    out.append("\n[1] Paired non-inferiority sample size (p_FP=0.30, alpha=.05, power=.80)")
    out.append("    n = pairs; margin = allowed loss in percentage points (pp)")
    out.append("    rho | margin 1pp | 2pp | 3pp | 5pp")
    for rho in (0.0, 0.4, 0.7):
        row = [str(rho)]
        for m in (0.01, 0.02, 0.03, 0.05):
            row.append(str(paired_ni_n(0.30, rho, m)))
        out.append("    " + " | ".join(row))

    out.append("\n    Power at n=10 pairs (official single-task run count), p=.30:")
    for rho in (0.0, 0.4, 0.7):
        row = [f"rho={rho}"]
        for m in (0.01, 0.02, 0.03, 0.05):
            row.append(f"{paired_ni_power(0.30, rho, m, 10):.3f}")
        out.append("    " + " | ".join(row))

    out.append("\n    Power at n=200 pairs, p=.30:")
    for rho in (0.0, 0.4, 0.7):
        row = [f"rho={rho}"]
        for m in (0.01, 0.02, 0.03, 0.05):
            row.append(f"{paired_ni_power(0.30, rho, m, 200):.3f}")
        out.append("    " + " | ".join(row))

    # 2) Calibration data volume
    out.append("\n[2] Calibration data volume (official 32 tasks / 32000 demos / 169h)")
    avg_s = 169 * 3600 / 32000
    frames = avg_s * 30
    out.append(f"    avg episode duration = {avg_s:.2f}s; frames/view @30fps = {frames:.0f}")
    for d in (1, 2, 4):
        eps = 32 * d
        key8 = eps * 8 * 4
        key32 = eps * 32 * 4
        full = eps * frames * 4
        out.append(f"    demos/task={d}: episodes={eps}; keyframes8x4view={key8}; "
                   f"keyframes32x4view={key32}; full4view={full:.0f}")

    # 3) Quantization speedup ceiling (numbers from LoopQ 2611.05093, pi0.5 H100)
    out.append("\n[3] Quantization speedup ceiling from LoopQ pi0.5 H100 numbers")
    total = 130.5
    gpu = 59.4
    host = 71.1
    quant_layers = 11.0
    action_expert = 37.5
    action_wmul = 10.5
    speeds = {
        "only backbone quantized (save 11.0ms)": total / (total - quant_layers),
        "all weight-only matmuls removed (11.0+10.5ms)": total / (total - quant_layers - action_wmul),
        "eager -> compiled PyTorch (124.2 -> 32.3ms)": 124.2 / 32.3,
        "GGML F16 66.8ms vs OpenPI compiled 32.3ms": 66.8 / 32.3,
    }
    out.append(f"    total call={total}ms: GPU={gpu}ms ({gpu/total:.1%}), "
               f"host/launch={host}ms ({host/total:.1%})")
    out.append(f"    quantized layers={quant_layers}ms; action expert={action_expert}ms "
               f"(weight mult={action_wmul}ms, other={action_expert-action_wmul:.1f}ms)")
    for k, v in speeds.items():
        out.append(f"    {k}: {v:.3f}x")
    out.append("    LoopQ reported real 4-bit pi0.5 latency 83.1-115.4ms (1.24-1.73x slower "
               "than same-engine F16 66.8ms); only L4 int8 kernels 4-14% faster.")
    out.append("    Engine alone changes F16 latency up to 2.1x; same F16 file loses 3.7pp "
               "on LIBERO-plus across engines.")

    # 4) Open-source code/reproducibility census (OSRR 2612.13548)
    out.append("\n[4] Open-source reproducibility census (OSRR 2612.13548, v4 2026-12-29)")
    for label, k, n in [
        ("papers linking own repo", 5835, 42495),
        ("distinct repositories hold code", 5151, 5736),
        ("README/pictures only", 343, 5736),
        ("repository gone", 143, 5736),
        ("GitHub code repos with recognized license", 5064 - 2488, 5064),
        ("GitHub code repos without recognized license", 2488, 5064),
        ("Docker rebuild: replicated", 222, 833),
        ("Docker rebuild: partly replicated", 544, 833),
        ("Docker rebuild: not replicable", 56, 833),
        ("rebuilt papers with usable own Docker", 48, 833),
    ]:
        p, lo, hi = wilson(k, n)
        out.append(f"    {label}: {k}/{n} = {p:.1%} (Wilson 95% [{lo:.1%}, {hi:.1%}])")
    out.append("    of 766 builds, all needed work beyond README; median 65 min work; "
               "median image 2.9GB; 37% no push in last 3 years; 8% ever released.")

    # 5) vla-eval reproduction gaps (absolute points reported - reproduced)
    out.append("\n[5] vla-eval reproduction gaps (2603.13966) on reported scores")
    rows = [
        ("OpenVLA", "LIBERO", 76.2, -0.3),
        ("pi0.5", "LIBERO", 97.7, 0.8),
        ("OpenVLA-OFT", "LIBERO", 96.7, -0.4),
        ("GR00T N1.6", "LIBERO", 94.9, -2.1),
        ("DB-CogACT", "LIBERO", 94.7, -0.2),
        ("X-VLA", "LIBERO", 97.4, -0.7),
        ("GR00T N1.6", "SimplerEnv", 59.7, -8.0),
        ("DB-CogACT", "SimplerEnv", 63.5, -6.0),
        ("X-VLA", "SimplerEnv", 94.8, -1.0),
    ]
    out.append("    model | benchmark | reproduced | delta | implied_reported | rel_gap")
    for name, bench, reproduced, delta in rows:
        reported = reproduced - delta
        rel = delta / reported
        out.append(f"    {name} | {bench} | {reproduced:.1f} | {delta:+.1f} | "
                   f"{reported:.1f} | {rel:+.1%}")

    # 6) License/provenance quick tally from public info
    out.append("\n[6] Open-weight stack provenance checks (qualitative; verify model cards)")
    out.append("    OpenVLA: code MIT; weights derived from Llama-2 -> Llama 2 Community License.")
    out.append("    openpi (pi0/pi0.5): repo Apache-2.0; bundled Gemma terms; newer pi models API-only.")
    out.append("    GR00T: code Apache-2.0; N1.7 weights NVIDIA Open Model License; N1-N1.6 non-commercial.")
    out.append("    SmolVLA/X-VLA/Octo: Apache-2.0 / MIT; still pin commit, weights hash, env.")
    out.append("    Only 1 of 4 audited VLA-quantization releases could be timed (LoopQ 2611.05093).")

    text = "\n".join(out)
    print(text)
    with open("/tmp/opencode/round5_ledger_stats.out", "w") as f:
        f.write(text + "\n")
    with open("/tmp/opencode/round5_ledger_stats.json", "w") as f:
        json.dump({"text": text}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
