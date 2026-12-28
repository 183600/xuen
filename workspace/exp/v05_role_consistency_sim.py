"""Round-5 toy mechanism pilot: role-consistent object slot memory.

Not a robot result. A synthetic tracking scene with:
  - role slots: target, tool, receptacle, obstacle, human
  - target and tool are visually identical cups that cross under occlusion
  - a human hand enters/exits; false-positive cup detections appear
  - noisy positions and noisy category probabilities

Compare:
  greedy      : per-role independent nearest detection + type prior
  hungarian   : global one-to-one geometry + type prior, last-position prediction
  role_slot   : constant-velocity prediction + one-to-one assignment + type prior
                + persistence/hysteresis + causal-author gate (proposed C16 toy)

Metrics: role-swap events, ID switches, active-role RMSE, false-human rate.
"""
import json
import numpy as np

rng = np.random.default_rng(20261228)
T = 120
dt = 0.05
ROLES = ["target", "tool", "receptacle", "obstacle", "human"]
R = len(ROLES)
TRUE_CLASS = [0, 0, 1, 2, 3]  # cups, box, block, hand
ROLE_CLASS_PRIOR = np.array([
    [0.70, 0.10, 0.10, 0.10],
    [0.70, 0.10, 0.10, 0.10],
    [0.10, 0.70, 0.10, 0.10],
    [0.10, 0.10, 0.70, 0.10],
    [0.02, 0.02, 0.02, 0.94],
])


def make_scene():
    t = np.arange(T) * dt
    pos = np.zeros((T, R, 2))
    # target and tool cross at t=60 (x=0.5)
    pos[:, 0, 0] = 0.15 + 0.70 * (t / (T * dt))
    pos[:, 0, 1] = 0.50 + 0.020 * np.sin(2 * t)
    pos[:, 1, 0] = 0.85 - 0.70 * (t / (T * dt))
    pos[:, 1, 1] = 0.50 - 0.020 * np.sin(2 * t)
    pos[:, 2] = [0.78, 0.24]
    pos[:, 3] = [0.18, 0.22]
    # human enters at t=75, sweeps in, then leaves at t=108
    hu = np.clip((np.arange(T) - 75) / 18.0, 0, 1)
    hv = np.clip((110 - np.arange(T)) / 10.0, 0, 1)
    pos[:, 4, 0] = 1.15 - 0.45 * hu
    pos[:, 4, 1] = 0.85 - 0.35 * hu
    active = (np.arange(T) >= 75) & (np.arange(T) <= 108)
    return pos, active


def gen_observations(pos, active):
    obs = []
    forced = {0: set(range(57, 64)) | set(range(96, 99)),
              1: set(range(58, 65)),
              4: set(range(100, 104))}
    for ti in range(T):
        dets = []
        for r in range(R):
            if r == 4 and not active[ti]:
                continue
            visible = (rng.random() < 0.90) and (ti not in forced.get(r, set()))
            if not visible:
                continue
            p = pos[ti, r] + rng.normal(0, 0.010, 2)
            c = TRUE_CLASS[r]
            probs = np.full(4, 0.04)
            probs[c] = 0.88
            if r in (0, 1):
                probs = np.array([0.88, 0.04, 0.04, 0.04])
            probs = probs * np.exp(rng.normal(0, 0.20, 4))
            probs /= probs.sum()
            dets.append({"p": p, "probs": probs, "src": r})
        if rng.random() < 0.12:
            p = rng.uniform(0.05, 0.95, 2)
            probs = np.array([0.60, 0.20, 0.10, 0.10]) * np.exp(rng.normal(0, 0.3, 4))
            probs /= probs.sum()
            dets.append({"p": p, "probs": probs, "src": -1})
        obs.append(dets)
    return obs


def init_slots(obs):
    slots = []
    d0 = obs[0]
    # anchor four scene roles from first frame detections with true src available only for init
    for r in range(4):
        cand = [det for det in d0 if det["src"] == r]
        p = cand[0]["p"].copy() if cand else np.array([0.5, 0.5])
        slots.append({"p": p, "last": p.copy(), "v": np.zeros(2), "miss": 0,
                      "anchored": True})
    # human unanchored until first real sighting
    slots.append({"p": np.array([0.5, 0.5]), "last": np.array([0.5, 0.5]),
                  "v": np.zeros(2), "miss": 999, "anchored": False})
    return slots


def cost_matrix(slots, dets, predicted, role_slot):
    C = np.full((R, len(dets)), 4.0)
    for r in range(R):
        for k, det in enumerate(dets):
            d2 = np.sum((det["p"] - predicted[r]) ** 2) / (0.030 ** 2)
            type_lp = np.log(ROLE_CLASS_PRIOR[r] @ det["probs"] + 1e-9)
            C[r, k] = d2 - 1.0 * type_lp
            if role_slot:
                if slots[r]["anchored"]:
                    # hysteresis / no-teleport
                    if slots[r]["miss"] == 0 and np.linalg.norm(
                            det["p"] - predicted[r]) > 0.12:
                        C[r, k] += 5.0
                    # causal-author gate: a human-like detection may not bind
                    # to non-human roles unless evidence is overwhelming
                    if det["probs"][3] > 0.55 and r != 4:
                        C[r, k] += 6.0
                else:
                    # unanchored human slot: anchor only when hand evidence clear
                    if r == 4 and det["probs"][3] < 0.45:
                        C[r, k] += 4.0
        # unmatched cost
    return C


def assign(slots, dets, predicted, mode):
    n = len(dets)
    if n == 0:
        return [None] * R
    if mode == "greedy":
        res, used = [None] * R, set()
        for r in range(R):
            best, bc = None, 2.2
            for k, det in enumerate(dets):
                if k in used:
                    continue
                d2 = np.sum((det["p"] - predicted[r]) ** 2) / (0.030 ** 2)
                type_lp = np.log(ROLE_CLASS_PRIOR[r] @ det["probs"] + 1e-9)
                c = d2 - 1.0 * type_lp
                if c < bc:
                    bc, best = c, k
            if best is not None:
                res[r] = best
                used.add(best)
        return res
    role_slot = (mode == "role_slot")
    C = cost_matrix(slots, dets, predicted, role_slot)
    try:
        from scipy.optimize import linear_sum_assignment
        rows, cols = linear_sum_assignment(C)
        res = [None] * R
        for r, k in zip(rows, cols):
            if C[r, k] < 2.2:
                res[r] = k
        return res
    except Exception:
        pairs = sorted((C[r, k], r, k) for r in range(R) for k in range(n))
        res, ur, uk = [None] * R, set(), set()
        for c, r, k in pairs:
            if c >= 2.2:
                break
            if r not in ur and k not in uk:
                res[r], _ = k, (ur.add(r), uk.add(k))
        return res


def run_method(name, obs, pos, active):
    slots = init_slots(obs)
    prev_src = [None] * R
    role_swaps = 0
    id_switches = 0
    sq_err = []
    human_frames, human_correct = 0, 0
    for ti in range(T):
        dets = obs[ti]
        if name == "role_slot":
            pred = [s["p"] + s["v"] * dt for s in slots]
        else:
            pred = [s["last"] for s in slots]
        a = assign(slots, dets, pred, name)
        for r in range(R):
            k = a[r]
            if k is not None:
                det = dets[k]
                src = det["src"]
                if prev_src[r] is not None and src != prev_src[r] and src >= 0:
                    role_swaps += 1
                    id_switches += 1
                prev_src[r] = src
                if name == "role_slot":
                    old = slots[r]["p"].copy()
                    meas = det["p"].copy()
                    vel = (meas - old) / dt
                    slots[r]["v"] = 0.6 * slots[r]["v"] + 0.4 * np.clip(vel, -6, 6)
                    slots[r]["p"] = meas
                    slots[r]["last"] = meas
                    slots[r]["miss"] = 0
                    slots[r]["anchored"] = True
                else:
                    slots[r]["p"] = det["p"].copy()
                    slots[r]["last"] = det["p"].copy()
                    slots[r]["miss"] = 0
                    if r == 4:
                        slots[r]["anchored"] = True
            else:
                if name == "role_slot":
                    slots[r]["p"] = slots[r]["p"] + slots[r]["v"] * dt * 0.7
                    slots[r]["miss"] += 1
                else:
                    slots[r]["miss"] += 1
        if name == "role_slot":
            for r in range(R):
                if slot_is_empty := (not slots[r]["anchored"] and r == 4):
                    pass
        errs = []
        for r in range(R):
            if r == 4 and not active[ti]:
                continue
            if r == 4 and not slots[r]["anchored"] and name == "role_slot":
                # unanchored human slot not counted as an error before first sight
                if ti < 76:
                    continue
            errs.append(float(np.sum((slots[r]["p"] - pos[ti, r]) ** 2)))
        sq_err.append(np.mean(errs) if errs else 0.0)
        if active[ti]:
            human_frames += 1
            if prev_src[4] == 4:
                human_correct += 1
    return {
        "method": name,
        "role_swaps": int(role_swaps),
        "role_swap_rate": role_swaps / (T * R),
        "id_switches": int(id_switches),
        "rmse_active": float(np.sqrt(np.mean(sq_err))),
        "human_track_rate": human_correct / max(1, human_frames),
        "human_false_identity_rate": 1.0 - human_correct / max(1, human_frames),
    }


if __name__ == "__main__":
    pos, active = make_scene()
    obs = gen_observations(pos, active)
    out = [run_method(m, obs, pos, active)
           for m in ["greedy", "hungarian", "role_slot"]]
    res = {"seed": 20261228, "T": T, "roles": ROLES,
           "note": "toy mechanism pilot; not a real-robot result",
           "results": out}
    with open("/home/runner/work/xuen/xuen/workspace/exp/v05_role_consistency_results.json",
              "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))
