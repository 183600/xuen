#!/usr/bin/env python3
"""U43 NormSense × AblationGrid 离线元实验：配对二项(McNemar)样本量、MDE 与 2^(4-1) 设计别名结构。"""
import json, math
from itertools import product

Z_A = 1.959963984540054
Z_B = 0.8416212335729143

def nreq(delta, psi, alpha=0.05, power=0.80):
    za = Z_A if alpha == 0.05 else 1.6448536269514722
    zb = Z_B if power == 0.80 else 1.2815515655446004
    return (za * math.sqrt(psi) + zb * math.sqrt(max(psi - delta*delta, 0.0)))**2 / (delta*delta)

def mde(n, psi):
    lo, hi = 0.001, math.sqrt(psi) - 1e-6
    for _ in range(100):
        mid = (lo + hi) / 2
        if nreq(mid, psi) <= n:
            hi = mid
        else:
            lo = mid
    return hi

rows = []
seen = set()
for delta in [0.05, 0.10, 0.15, 0.20]:
    for psi in sorted({round(2*delta, 4), 0.3, 0.4}):
        if psi <= delta*delta or (delta, psi) in seen:
            continue
        seen.add((delta, psi))
        rows.append({"delta": delta, "psi_discordant": psi,
                     "n_per_arm_80pct_power": math.ceil(nreq(delta, psi)),
                     "n_per_arm_15pct_dropout": math.ceil(nreq(delta, psi) / 0.85)})

# 2^(4-1) resolution IV, generator D=ABC: rows for A,B,C in {0,1}, D=ABC mod2
arms = []
for A, B, C in product([0, 1], repeat=3):
    arms.append({"A_C18": A, "B_C19": B, "C_C20": C, "D_C21": A ^ B ^ C})

keys = {"A": "A_C18", "B": "B_C19", "C": "C_C20", "D": "D_C21"}
cols = {name: tuple(row[k] for row in arms) for name, k in keys.items()}
def xor(x, y): return tuple(a ^ b for a, b in zip(x, y))
pairs = {f"{x}{y}": xor(cols[x], cols[y]) for x in "ABCD" for y in "ABCD" if x < y}
alias = {p: [q for q, w in pairs.items() if q != p and w == v]
         for p, v in pairs.items() if any(q != p and w == v for q, w in pairs.items())}

out = {
  "probe": "U43 NormSense x AblationGrid meta-probe",
  "method": "paired McNemar sample size with 15% dropout; 2^(4-1) resolution IV factorial (I=ABCD)",
  "power_table": rows,
  "mde_table": [{"n_per_arm": n, "psi_discordant": psi, "mde_80pct_power": round(mde(n, psi), 3)}
                for n, psi in [(32, 0.3), (64, 0.3), (96, 0.3), (128, 0.3), (192, 0.3), (96, 0.4), (192, 0.4)]],
  "fractional_design": {"generator": "D=ABC", "defining_relation": "I=ABCD", "arms": arms,
                        "alias_2fi_pairs": {k: v for k, v in alias.items() if k < v[0]}},
  "offline_budget_example": {
    "components": ["C18_consistency", "C19_retiming", "C20_omniself", "C21_normsense"],
    "full_factorial_arms": 16, "fractional_arms": 8, "tasks": 32, "paired_seeds": 3,
    "episodes_per_arm": 96, "total_episodes_full": 1536, "total_episodes_fractional": 768
  }
}
print(json.dumps(out, ensure_ascii=False, indent=2))
