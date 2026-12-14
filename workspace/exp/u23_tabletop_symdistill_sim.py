"""U23 pilot: tabletop symmetry distillation toy (mechanism only, not a benchmark).

Three claims are probed, each as a *controlled* toy:
  (1) The table-top normal gives an EXACT rotation symmetry. When demos only
      cover a narrow orientation slice + one hand, a generic (non-equivariant)
      local model cannot extrapolate; replicating demos along the rotation
      orbit recovers the full circle at no label cost.
  (2) The left/right mirror is exact only for ACHIRAL approach (grasp). For a
      CHIRAL (keyed plug / lock) task the mirror label is off by the keying
      offset, so mirror augmentation systematically teaches the wrong 末步.
      A handful of REAL opposite-hand demos anchors chirality and fixes it.
  (3) Rotations applied in an estimated table frame carry a canonicalization
      error; the augmentation benefit degrades gracefully with that error.

This is a toy. It proves the *mechanism* (orbit augmentation = free effective
data; chirality breaks the mirror), not any number on the real leaderboard.
"""
import json
import numpy as np

RNG = np.random.default_rng(23)
ALPHA = 0.4          # canonical approach offset (object frame)
CHIRAL = 0.5         # keying/chirality offset under hand swap (rad)
WRAP = 2 * np.pi
SUCCESS_TOL = np.deg2rad(10.0)


def wrap(a):
    return (a + np.pi) % WRAP - np.pi


def true_psi(theta, s, chiral):
    """s=+1 right hand, s=-1 left hand. chiral=False -> achiral grasp."""
    psi_r = theta + ALPHA
    psi_l = np.pi - psi_r            # sagittal mirror across table y-axis
    if chiral:
        psi_l = psi_l + CHIRAL       # keyed object: mirror label is wrong
    return np.where(s > 0, psi_r, psi_l)


def make_demos(n, span, chiral, rng):
    theta = rng.uniform(-span, span, n)          # narrow, right-hand biased
    s = np.ones(n)
    psi = true_psi(theta, s, chiral)
    return {"theta": theta, "s": s, "psi": psi}


def rot_orbit(D, m_disc, noise_deg):
    """Replicate along the table-normal rotation orbit (exact if noise=0)."""
    th, s, ps = D["theta"], D["s"], D["psi"]
    out = {"theta": [], "s": [], "psi": []}
    sig = np.deg2rad(noise_deg)
    for k in range(m_disc):
        r = WRAP * k / m_disc
        out["theta"].append(wrap(th + r + RNG.normal(0, sig, len(th))))
        out["psi"].append(wrap(ps + r + RNG.normal(0, sig, len(ps))))
        out["s"].append(s.copy())
    return {k: np.concatenate(v) for k, v in out.items()}


def mirror_aug(D):
    """Left/right mirror of every demo (exact only for achiral tasks)."""
    return {
        "theta": np.concatenate([D["theta"], D["theta"]]),
        "s": np.concatenate([D["s"], -D["s"]]),
        "psi": np.concatenate([D["psi"], wrap(np.pi - D["psi"])]),
    }


def fewshot_left(n, chiral, rng):
    theta = rng.uniform(-np.pi, np.pi, n)
    s = -np.ones(n)
    return {"theta": theta, "s": s, "psi": true_psi(theta, s, chiral)}


def concat(*Ds):
    return {k: np.concatenate([D[k] for D in Ds]) for k in Ds[0]}


def knn_predict(theta_q, s_q, D, k=5, lam=0.7):
    th, ss, ps = D["theta"], D["s"], D["psi"]
    d = np.abs(wrap(theta_q[:, None] - th[None])) + lam * (s_q[:, None] != ss[None])
    out = np.empty(len(theta_q))
    for i in range(len(theta_q)):
        idx = np.argsort(d[i])[:k]
        out[i] = np.arctan2(np.sin(ps[idx]).mean(), np.cos(ps[idx]).mean())
    return out


def score(D, chiral):
    theta = RNG.uniform(-np.pi, np.pi, 4000)
    s = RNG.choice([-1.0, 1.0], 4000)
    pred = knn_predict(theta, s, D)
    err = np.abs(wrap(np.arctan2(np.sin(pred - true_psi(theta, s, chiral)),
                                 np.cos(pred - true_psi(theta, s, chiral)))))
    return {
        "success": float((err < SUCCESS_TOL).mean()),
        "mean_err_deg": float(np.rad2deg(err).mean()),
        "left_success": float((err[s < 0] < SUCCESS_TOL).mean()),
        "right_success": float((err[s > 0] < SUCCESS_TOL).mean()),
    }


def run_task(chiral, span=0.35 * np.pi, n=40, m_disc=8):
    base = make_demos(n, span, chiral, RNG)
    rot = rot_orbit(base, m_disc, 0.0)
    rot_mir = mirror_aug(rot)
    fs = fewshot_left(16, chiral, RNG)
    return {
        "naive": score(base, chiral),
        "rot_aug": score(rot, chiral),
        "rot_mirror_aug": score(rot_mir, chiral),
        "rot_plus_16_real_left_no_mirror": score(concat(rot, fs), chiral),
        "rot_mirror_plus_16_real_left": score(concat(rot_mir, fs), chiral),
    }


def noise_sweep(span=0.35 * np.pi, n=40, m_disc=8):
    base = make_demos(n, span, False, RNG)
    out = {}
    for deg in [0, 1, 2, 5, 10, 20, 30]:
        D = mirror_aug(rot_orbit(base, m_disc, deg))
        out[f"sigma={deg}deg"] = score(D, False)
    return out


if __name__ == "__main__":
    results = {
        "config": {
            "n_demos": 40,
            "demo_orientation_span_deg": 63.0,
            "rot_discretization": 8,
            "knn_k": 5,
            "success_tol_deg": 10.0,
            "chirality_offset_deg": float(np.rad2deg(CHIRAL)),
        },
        "grasp_achiral": run_task(chiral=False),
        "insert_chiral": run_task(chiral=True),
        "canonicalization_noise": noise_sweep(),
        "note": "toy mechanism check only; absolute numbers are not benchmark results",
    }
    with open("u23_tabletop_symdistill_results.json", "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))
