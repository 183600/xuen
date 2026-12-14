"""Round U-B3 synthetic mechanism check: GEO-MPC.

NOT benchmark evidence. Declared generative model, not fit to anything.

Question isolated:
  A frozen VLA proposal is biased by occasional semantic mis-grounding
  (q_miss, large bias b) plus noise. A stereo+FK metric estimate g of the
  same target is available with confidence c (low for transparent/deformable).
  Does receding-horizon selection over an augmented candidate set
      {base proposals} U {base blended toward g} U {g}
  improve over (a) greedy VLA, (b) selection by the VLA's own (biased)
  progress, (c) plain confidence-gated stereo projection -- and does the
  COST FORM matter (naive linear blend vs geometry-as-trust-region)?

Policies per task class and K in {1,4,16}:
  vla        : take base proposal 0
  mpc_prog   : argmax predicted progress over base proposals
  geo_proj   : base 0 blended toward g by confidence c
  mpc_blend  : argmin(-progress + lam*c*||a-g||^2 + contact) over candidates
  mpc_con    : geometry as trust region: among candidates within
               kappa * sigma_eff of g, argmax progress; else argmin ||a-g||,
               with sigma_eff = sigma_g / max(c, 0.2)
  oracle     : argmin true target error over the same candidate set (bound)

Evidence level B: reproduces a mechanism and its boundary, not the real board.
"""
import json
import math
import os
import random

SEED = 20261214
N = 20000
K_LIST = (1, 4, 16)
S = 0.03
ALPHAS = (0.5, 1.0)
KAPPA = 2.0

CLASSES = {
    "free":       dict(tau=0.050, q=0.02, m=0.04, sb=0.004,
                       sv=0.015, sg=0.004, gate=0.95, lam=2.0),
    "precision":  dict(tau=0.012, q=0.30, m=0.10, sb=0.006,
                       sv=0.012, sg=0.007, gate=0.90, lam=3.0),
    "deformable": dict(tau=0.008, q=0.40, m=0.10, sb=0.008,
                       sv=0.018, sg=0.020, gate=0.40, lam=0.6),
}

NAMES = ("vla", "mpc_prog", "geo_proj", "mpc_blend", "mpc_con", "oracle")


def run():
    rng = random.Random(SEED)
    out = {}
    for cname, c in CLASSES.items():
        agg = {f"k{k}": {p: [] for p in NAMES} for k in K_LIST}
        for _ in range(N):
            px, py = rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)
            if rng.random() < c["q"]:
                th = rng.uniform(0, 2 * math.pi)
                bx, by = c["m"] * math.cos(th), c["m"] * math.sin(th)
            else:
                bx, by = rng.gauss(0, c["sb"]), rng.gauss(0, c["sb"])
            gx, gy = px + rng.gauss(0, c["sg"]), py + rng.gauss(0, c["sg"])
            conf = max(0.0, min(1.0, rng.gauss(c["gate"], 0.10)))

            for k in K_LIST:
                base = [(px + bx + rng.gauss(0, c["sv"]),
                         py + by + rng.gauss(0, c["sv"])) for _ in range(k)]

                def prog(a):
                    return math.exp(-math.hypot(
                        a[0] - (px + bx), a[1] - (py + by)) / S)

                def contact(a):
                    return 1.0 / (1.0 + math.exp(
                        -(math.hypot(a[0], a[1]) - 0.25) / 0.01))

                def dg(a):
                    return math.hypot(a[0] - gx, a[1] - gy)

                def err(a):
                    return math.hypot(a[0] - px, a[1] - py)

                cand = list(base)
                for a in base:
                    for al in ALPHAS:
                        t = al * conf
                        cand.append((a[0] + t * (gx - a[0]),
                                     a[1] + t * (gy - a[1])))
                cand.append((gx, gy))

                def blend_cost(a):
                    return -prog(a) + c["lam"] * conf * dg(a) ** 2 + 1.5 * contact(a)

                sig = c["sg"] / max(conf, 0.2)
                feas = [a for a in cand if dg(a) <= KAPPA * sig]
                if feas:
                    mpc_con = max(feas, key=lambda a: (prog(a), -dg(a)))
                else:
                    mpc_con = min(cand, key=dg)

                picks = {
                    "vla": base[0],
                    "mpc_prog": max(base, key=prog),
                    "geo_proj": (base[0][0] + conf * (gx - base[0][0]),
                                 base[0][1] + conf * (gy - base[0][1])),
                    "mpc_blend": min(cand, key=blend_cost),
                    "mpc_con": mpc_con,
                    "oracle": min(cand, key=err),
                }
                for name, pick in picks.items():
                    e = err(pick)
                    succ = 1.0 if e < c["tau"] else 0.0
                    pr = math.exp(-e / (2 * c["tau"]))
                    agg[f"k{k}"][name].append((succ, pr))

        res = {}
        for k in K_LIST:
            res[f"k{k}"] = {}
            for name, vals in agg[f"k{k}"].items():
                res[f"k{k}"][name] = {
                    "success": round(sum(v[0] for v in vals) / len(vals), 4),
                    "progress": round(sum(v[1] for v in vals) / len(vals), 4),
                }
        out[cname] = res
    return out


if __name__ == "__main__":
    result = run()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "ub3_mpc_geo_results.json")
    with open(path, "w") as f:
        json.dump(result, f, indent=1)
    print(json.dumps(result, indent=1))
