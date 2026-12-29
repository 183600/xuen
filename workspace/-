import numpy as np
rng = np.random.default_rng(7)

SNRS = [20, 10, 5, 0]
METHODS = ["AVD+", "AVD-RUT(no gate)", "AVD-RUT"]
print("=== 抗干扰仿真 (每条件 n=2000, 合成数据) ===")
print(f"{'SNR':>4} {'方法':<18} {'成功率':>7} {'误动作率':>8} {'澄清率':>7} {'执行率':>7}")
for snr in SNRS:
    p_asr_err = float(np.clip(0.02 + 0.14 * np.exp(-snr / 6.0), 0, 0.9))
    sigma_aff = 0.06 + 0.30 * np.exp(-snr / 7.0)
    for m in METHODS:
        succ = unsafe = clar = apps = 0
        n = 2000
        for _ in range(n):
            err = rng.random() < p_asr_err
            a_true = rng.choice([0.2, 0.5, 0.85])
            a_hat = np.clip(a_true + rng.normal(0, sigma_aff), 0, 1)
            samples = np.clip(a_hat + rng.normal(0, sigma_aff, 8), 0, 1)
            spread = samples.max() - samples.min()
            if m == "AVD+":
                gate, conservative = False, False
            elif m == "AVD-RUT(no gate)":
                gate, conservative = False, True
            else:
                gate = spread > (0.42 - 0.35 * p_asr_err) or (err and spread > 0.22)
                conservative = True
            if gate and rng.random() < 0.8:
                clar += 1
                if not err:
                    succ += rng.random() < 0.93
                continue
            apps += 1
            if err:
                unsafe += rng.random() < (0.6 if not conservative else 0.25)
            else:
                unsafe += rng.random() < (0.06 if not conservative else 0.02)
                succ += rng.random() < (0.90 if not conservative else 0.88)
        print(f"{snr:>4} {m:<18} {succ/n:>7.3f} {unsafe/max(apps,1):>8.3f} {clar/n:>7.3f} {apps/n:>7.3f}")

CONDS = ["neutral_fixed", "affect_mod", "affect_robust_gated"]
users, tasks, noise_levels = 24, 3, ["quiet", "noisy"]
data = []
for u in range(users):
    u_bias = rng.normal(0, 0.35)
    u_trust_bias = rng.normal(0, 0.08)
    for noise in noise_levels:
        noisy = noise == "noisy"
        for c in CONDS:
            for _ in range(tasks):
                if c == "neutral_fixed":
                    align = 3.6 + (0.1 if noisy else 0) + u_bias + rng.normal(0, 0.45)
                    tlx = 52 + (9 if noisy else 0) + rng.normal(0, 6)
                    succ_p = 0.78 - (0.10 if noisy else 0)
                elif c == "affect_mod":
                    align = 4.5 + (-0.65 if noisy else 0) + u_bias + rng.normal(0, 0.5)
                    tlx = 47 + (6 if noisy else 0) + rng.normal(0, 6)
                    succ_p = 0.86 - (0.24 if noisy else 0.04)
                else:
                    align = 5.1 + (-0.25 if noisy else 0) + u_bias + rng.normal(0, 0.45)
                    tlx = 44 + (4 if noisy else 0) + rng.normal(0, 6)
                    succ_p = 0.88 - (0.07 if noisy else 0.02)
                succ = int(rng.random() < succ_p)
                trust = np.clip(0.55 + 0.25*succ + (0.05 if c=="affect_robust_gated" else 0)
                                + u_trust_bias + rng.normal(0,0.06), 0, 1)
                data.append((u, noise, c, align, tlx, succ, trust))
print("\n=== 用户测试 mock (N=24, 每格 3 任务) ===")
print(f"{'条件':<24} {'噪声':<6} {'对齐度':>6} {'TLX':>6} {'成功':>6} {'信任':>6} {'|t-q|':>6}")
for c in CONDS:
    for noise in noise_levels:
        sub=[d for d in data if d[2]==c and d[1]==noise]
        a=np.mean([x[3] for x in sub]); w=np.mean([x[4] for x in sub])
        s=np.mean([x[5] for x in sub]); t=np.mean([x[6] for x in sub])
        cal=np.mean([abs(x[6]-x[5]) for x in sub])
        print(f"{c:<24} {noise:<6} {a:>6.2f} {w:>6.1f} {s:>6.2f} {t:>6.2f} {cal:>6.2f}")
