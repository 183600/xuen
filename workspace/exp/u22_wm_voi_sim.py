#!/usr/bin/env python3
"""U22 toy calibration: terminal-window verification vs per-block verification.

No external deps (pure stdlib). This is NOT a competition result; it only
illustrates that the sign of the verification gain depends on the perturbation
process (scripted one-shot vs continuous memoryless) and on terminal slack.

Model (deliberately small):
  * m score-steps with per-step weights (last-step share from the U21 table).
  * Steps execute sequentially; a step is 'held' until an undo event targets it.
  * Undo events: either n_ev scripted one-shot times, or a Poisson process.
  * Policies: none / periodic (verify right after completing a step) /
    terminal (verify+repair in a terminal window). Terminal ordering is by
    weight*risk (wm) or completion order (uniform); in this toy they nearly tie.
  * Score = sum of weights of steps still held at the deadline.

Run: python3 exp/u22_wm_voi_sim.py
"""
import random
import math
import statistics

# (name, m, last_step_weight, episode_seconds) -- from U21 task table
TASKS = [
    ("clear_plates", 3, .40, 21.3), ("color_arrangement", 3, .40, 13.6),
    ("disconnect_ethernet", 2, .50, 10.5), ("fold_towel", 5, .20, 25.8),
    ("fruit_basket_collection", 2, .50, 10.8), ("hang_the_cup", 2, .50, 6.2),
    ("open_pill_bottle", 2, .50, 21.8), ("organize_bookshelf", 2, .50, 10.3),
    ("organize_stationery", 5, .20, 23.9), ("organize_test_cube", 3, .40, 17.8),
    ("organize_tools", 4, .25, 25.0), ("pack_bag", 4, .25, 15.1),
    ("pack_iphone", 3, .40, 29.2), ("pack_the_doll", 2, .50, 19.6),
    ("paper_cup_stacking", 3, .40, 13.9), ("pencil_case", 3, .40, 20.5),
    ("pick_out_battery", 3, .40, 16.1), ("place_photo_frames", 3, .40, 11.2),
    ("plug_charger", 3, .40, 15.1), ("plug_in_ethernet", 3, .40, 16.4),
    ("remove_pinned_note", 2, .50, 19.6), ("sort_food_conveyor", 2, .50, 12.2),
    ("sort_fruit", 3, .40, 10.7), ("spell_robot", 4, .25, 31.2),
    ("stack_bowls_three", 3, .40, 10.1), ("stack_cups", 3, .40, 19.8),
    ("store_earphones", 4, .25, 24.1), ("store_racket", 2, .50, 34.1),
    ("syring_water", 2, .50, 15.3), ("toolbox_storage", 4, .25, 37.6),
    ("unlock", 3, .40, 14.5), ("zip_up", 2, .50, 14.1),
]

V = 0.4          # verification cost (s)
PI_V = 0.95      # detection probability
PI_R = 0.70      # repair success probability
Q = 0.60         # P(undo targets the most recently completed step)


def make_weights(m, last):
    if m == 1:
        return [1.0]
    w = [(1.0 - last) / (m - 1)] * (m - 1)
    return w + [last]


def sim_episode(rng, m, last, T, *, n_events=None, lam=None, policy,
                buffer=0.5, repair_frac=0.5, term_cap=None):
    w = make_weights(m, last)
    e = T / m
    rc = repair_frac * e
    deadline = T * (1.0 + buffer)

    if lam is None:  # scripted one-shot times during execution
        ev = sorted(rng.uniform(0.0, T) for _ in range(n_events or 0))
    else:            # continuous memoryless process up to the deadline
        ev, t = [], 0.0
        while lam > 0:
            t += rng.expovariate(lam)
            if t > deadline:
                break
            ev.append(t)

    held = [False] * m
    comp_time = [0.0] * m
    completed = []
    ei = 0
    t = 0.0

    def advance(t0, dur):
        nonlocal ei, t
        t_end = t0 + dur
        while ei < len(ev) and ev[ei] <= t_end:
            et = max(ev[ei], t0)
            ei += 1
            cand = [s for s in completed if comp_time[s] <= et]
            if cand:
                tgt = cand[-1] if rng.random() < Q else cand[rng.randrange(len(cand))]
                held[tgt] = False
            t = et
        t = t_end

    for i in range(m):
        advance(t, e)
        comp_time[i] = t
        completed.append(i)
        held[i] = True
        if policy == "periodic":
            advance(t, V)
            if rng.random() < PI_V and not held[i] and t + rc <= deadline \
                    and rng.random() < PI_R:
                advance(t, rc)
                held[i] = True

    term_end = deadline if term_cap is None else min(deadline, t + term_cap)

    def verify(i):
        nonlocal t
        if t + V > term_end:
            return
        advance(t, V)
        if rng.random() < PI_V and not held[i] and t + rc <= term_end \
                and rng.random() < PI_R:
            advance(t, rc)
            held[i] = True

    if policy in ("terminal_uniform", "terminal_wm"):
        if policy == "terminal_wm":
            n = len(completed)
            scored = []
            for i in range(m):
                share = Q if i == completed[-1] else (1.0 - Q) / max(n, 1)
                scored.append((w[i] * share, i))
            scored.sort(key=lambda x: (-x[0], -x[1]))
            seq = [i for _, i in scored]
        else:
            seq = list(range(m))
        for i in seq:
            if t + V > term_end:
                break
            verify(i)

    return sum(w[i] for i in range(m) if held[i])


def run(policy, *, n_events=None, lam=None, buffer=0.5, term_cap=None,
        eps=700, seed=0):
    rng = random.Random(seed)
    tot = cnt = 0
    for _, m, last, T in TASKS:
        for _ in range(eps):
            tot += sim_episode(rng, m, last, T, n_events=n_events, lam=lam,
                               policy=policy, buffer=buffer, term_cap=term_cap)
            cnt += 1
    return tot / cnt


def main():
    print("scripted one-shot undos, deadline=1.5*T, repair=0.5*step")
    for n in (1, 2, 3):
        row = {p: run(p, n_events=n, buffer=0.5, eps=700, seed=41)
               for p in ("none", "periodic", "terminal_uniform", "terminal_wm")}
        print(f"n_ev={n}: " + "  ".join(f"{k}={v:.3f}" for k, v in row.items())
              + f"  | terminal-periodic={row['terminal_uniform']-row['periodic']:+.3f}")
    row = {p: run(p, n_events=3, buffer=0.5, term_cap=2.0, eps=700, seed=47)
           for p in ("none", "periodic", "terminal_uniform")}
    print("n_ev=3, terminal cap=2.0s: "
          + "  ".join(f"{k}={v:.3f}" for k, v in row.items()))

    print("\ncontinuous Poisson (lambda=.08), deadline=1.3*T")
    row = {p: run(p, lam=0.08, buffer=0.30, eps=700, seed=43)
           for p in ("none", "periodic", "terminal_uniform", "terminal_wm")}
    print("  " + "  ".join(f"{k}={v:.3f}" for k, v in row.items())
          + f"  | terminal-periodic={row['terminal_uniform']-row['periodic']:+.3f}")
    print("\ncontinuous Poisson (lambda=.08), tight deadline=1.05*T")
    row = {p: run(p, lam=0.08, buffer=0.05, eps=700, seed=45)
           for p in ("none", "periodic", "terminal_uniform", "terminal_wm")}
    print("  " + "  ".join(f"{k}={v:.3f}" for k, v in row.items())
          + f"  | terminal-periodic={row['terminal_uniform']-row['periodic']:+.3f}")


if __name__ == "__main__":
    main()
