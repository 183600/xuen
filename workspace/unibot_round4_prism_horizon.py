#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 4 (v1.5) synthetic self-checks for PRISM + HPL (stdlib only).

Part 1: persistent segmentation-indexed state (instance/part binding under
        occlusion and similar distractors): frame-only vs greedy tracker vs
        gated ledger.
Part 2: long-horizon progress verification and recovery: open-loop vs
        verifier+retry vs stricter predicates vs stall-triggered recovery.
All numbers are explicit synthetic mechanism checks, not robot measurements.
"""
import math
import random
import statistics as st

SEED = 20261230


# ----------------------------------------------------------------------------
# Part 1: semantic-segmentation binding ledger
# ----------------------------------------------------------------------------
def run_binding_episode2(rng, mode, n_frames=120, amb_margin=0.035):
    """2D tabletop binding problem. Target cup moves once; a visually similar
    twin cup approaches it for a while, then separates. Compare frame-only,
    greedy tracker (always updates prototype), and gated ledger (freezes
    prototype on ambiguous/low-quality frames, keeps stale record and flags it).

    Metrics are evaluated against ground-truth object IDs.
    """
    base = [(0.30, 0.50), (0.62, 0.50), (0.52, 0.24)]

    def true_positions(t):
        p = [list(q) for q in base]
        if 45 <= t <= 75:
            u = (t - 45) / 30.0
            p[0][0] = 0.30 + 0.25 * u
        elif t > 75:
            p[0][0] = 0.55
        w = 0.0
        if 55 <= t <= 70:
            w = (t - 55) / 15.0
        elif 70 < t <= 90:
            w = 1.0
        elif 90 < t <= 105:
            w = 1.0 - (t - 90) / 15.0
        if w > 0:
            p[1][0] = (1 - w) * 0.62 + w * (p[0][0] + 0.040)
            p[1][1] = (1 - w) * 0.50 + w * 0.50
        return p

    long_start = rng.randint(8, 50)
    long_len = rng.randint(8, 20)
    occluded = False
    app_mu = [0.84, 0.79, 0.64]
    target_drift = rng.gauss(0.0, 0.025)

    track_pos = None
    track_vel = [0.0, 0.0]
    track_app = None
    last_seen = -10**9
    part_votes = {"handle": 0.0, "rim": 0.0}
    seen_initial = False
    track_oid = None  # actual object id last associated (for evaluation)
    last_kind = None  # 'target' or 'distractor' hypothesis

    stats = dict(visible=0, correct_fresh=0, wrong_fresh=0, abstain=0,
                 fresh=0, stale=0, avail=0, part_correct=0, part_total=0,
                 switches=0, fresh_total=0, frames=n_frames)

    for t in range(n_frames):
        if rng.random() < 0.05:
            occluded = True
        if occluded and rng.random() < 0.30:
            occluded = False
        if long_start <= t < long_start + long_len:
            occluded = True
        if t == long_start + long_len:
            occluded = False

        ts = true_positions(t)
        dets = []
        for oid in range(3):
            if oid == 0 and occluded:
                continue
            if rng.random() > 0.92:
                continue
            x = ts[oid][0] + rng.gauss(0.0, 0.020)
            y = ts[oid][1] + rng.gauss(0.0, 0.020)
            mu = app_mu[oid] + (target_drift if oid == 0 else 0.0)
            app = max(0.0, min(1.0, rng.gauss(mu, 0.070)))
            q = max(0.0, min(1.0, rng.gauss(0.62, 0.14)))
            p_handle = min(0.97, 0.52 + 0.42 * q)
            part_pred = "handle" if rng.random() < p_handle else "rim"
            concept_cup = rng.random() < 0.98
            dets.append((oid, x, y, app, q, part_pred, concept_cup))
        cands = [d for d in dets if d[6]]
        true_visible = not occluded

        selected_oid = None   # ground-truth id currently chosen
        selected_state = "abstain"  # target / distractor / stale / abstain
        selected_fresh = False
        pred_part = None

        if mode == "frame_only":
            if cands:
                best = max(cands, key=lambda d: 0.65 * d[3] + 0.35 * d[4])
                score = 0.65 * best[3] + 0.35 * best[4]
                if score >= 0.52:
                    selected_oid = best[0]
                    selected_fresh = True
                    selected_state = "target" if selected_oid == 0 else "distractor"
                    pred_part = best[5]
                else:
                    selected_state = "abstain"
            else:
                selected_state = "abstain"
        else:
            if track_pos is None:
                init = [d for d in cands if math.hypot(d[1] - 0.30, d[2] - 0.50) < 0.10]
                if init:
                    b = max(init, key=lambda d: d[4])
                    track_pos = [b[1], b[2]]
                    track_app = b[3]
                    last_seen = t
                    track_oid = b[0]
                    seen_initial = True
            pred = None
            if track_pos is not None:
                pred = [track_pos[0] + 0.55 * track_vel[0],
                        track_pos[1] + 0.55 * track_vel[1]]
            scored = []
            if pred is not None:
                for d in cands:
                    dist = math.hypot(d[1] - pred[0], d[2] - pred[1])
                    app_gap = abs(d[3] - track_app)
                    if dist < 0.095 and app_gap < 0.30:
                        cost = dist + 0.30 * app_gap - 0.015 * d[4]
                        scored.append((cost, d, dist, app_gap))
            scored.sort(key=lambda z: z[0])
            best = scored[0][1] if scored else None
            ambiguous = False
            if len(scored) >= 2:
                if scored[1][0] - scored[0][0] < amb_margin and scored[1][2] < 0.085:
                    ambiguous = True

            do_update = best is not None
            if do_update and mode == "gated_ledger" and ambiguous:
                do_update = False

            if do_update:
                dt = max(1, t - last_seen)
                if track_pos is not None:
                    track_vel = [0.65 * track_vel[0] + 0.35 * (best[1] - track_pos[0]) / dt,
                                 0.65 * track_vel[1] + 0.35 * (best[2] - track_pos[1]) / dt]
                    track_pos = [0.55 * track_pos[0] + 0.45 * best[1],
                                 0.55 * track_pos[1] + 0.45 * best[2]]
                last_seen = t
                track_oid = best[0]
                if mode == "greedy_track":
                    track_app = 0.82 * track_app + 0.18 * best[3]
                else:
                    if best[4] > 0.55 and best[3] > 0.70:
                        track_app = 0.92 * track_app + 0.08 * best[3]
                part_votes[best[5]] += best[4]
                selected_oid = track_oid
                selected_fresh = True
                selected_state = "target" if selected_oid == 0 else "distractor"
                pred_part = max(part_votes, key=part_votes.get)
            else:
                age = t - last_seen
                if track_pos is not None and age <= 22:
                    selected_oid = track_oid
                    selected_fresh = False
                    selected_state = "stale"
                    pred_part = max(part_votes, key=part_votes.get)
                else:
                    selected_state = "abstain"

        # metrics against ground truth
        if true_visible:
            stats["visible"] += 1
        if selected_fresh:
            stats["fresh_total"] += 1
            stats["fresh"] += 1
            if selected_oid == 0:
                stats["correct_fresh"] += 1
                if true_visible:
                    stats["part_total"] += 1
                    if pred_part == "handle":
                        stats["part_correct"] += 1
            else:
                stats["wrong_fresh"] += 1
        if selected_state == "abstain":
            stats["abstain"] += 1
        if selected_state == "stale":
            stats["stale"] += 1
        if selected_state in ("target", "stale"):
            stats["avail"] += 1
        kind = None
        if selected_state in ("target", "stale"):
            kind = "target" if selected_oid == 0 else "distractor"
        elif selected_state == "distractor":
            kind = "distractor"
        if kind is not None:
            if last_kind is not None and kind != last_kind:
                stats["switches"] += 1
            last_kind = kind
    return stats


def summarize_binding():
    modes = ["frame_only", "greedy_track", "gated_ledger"]
    N = 500
    print("\n=== PART 1: SEGMENTATION-INDEXED BINDING (synthetic, %d episodes) ===" % N)
    print("mode           correct_vis  precision  wrong_all  fresh_all  avail_all  part_acc  id_switch/ep")
    for mode in modes:
        agg = dict(visible=0, correct_fresh=0, wrong_fresh=0, abstain=0,
                   avail=0, fresh=0, stale=0, part_correct=0, part_total=0,
                   switches=0, frames=0, fresh_total=0)
        rng = random.Random(SEED + 11)
        for _ in range(N):
            s = run_binding_episode2(rng, mode)
            for k in agg:
                agg[k] += s[k]
        bind_vis = agg["correct_fresh"] / max(1, agg["visible"])
        denom = agg["correct_fresh"] + agg["wrong_fresh"]
        precision = agg["correct_fresh"] / max(1, denom)
        wrong_all = agg["wrong_fresh"] / max(1, agg["frames"])
        fresh_all = agg["fresh"] / max(1, agg["frames"])
        avail_all = agg["avail"] / max(1, agg["frames"])
        part_acc = agg["part_correct"] / max(1, agg["part_total"])
        sw = agg["switches"] / N
        print("%-14s %8.3f     %7.3f   %7.3f   %8.3f   %8.3f   %7.3f   %6.3f" % (
            mode, bind_vis, precision, wrong_all, fresh_all, avail_all, part_acc, sw))

    print("\nGATED_LEDGER ambiguity-margin sweep (precision / fresh-coverage tradeoff)")
    print("margin | correct_vis  precision  wrong_all  fresh_all  avail_all  id_switch/ep")
    for margin in (0.010, 0.020, 0.035, 0.060, 0.100):
        agg = dict(visible=0, correct_fresh=0, wrong_fresh=0, abstain=0,
                   avail=0, fresh=0, stale=0, part_correct=0, part_total=0,
                   switches=0, frames=0, fresh_total=0)
        rng = random.Random(SEED + 11)
        for _ in range(N):
            s = run_binding_episode2(rng, "gated_ledger", amb_margin=margin)
            for k in agg:
                agg[k] += s[k]
        bind_vis = agg["correct_fresh"] / max(1, agg["visible"])
        precision = agg["correct_fresh"] / max(1, agg["correct_fresh"] + agg["wrong_fresh"])
        wrong_all = agg["wrong_fresh"] / max(1, agg["frames"])
        fresh_all = agg["fresh"] / max(1, agg["frames"])
        avail_all = agg["avail"] / max(1, agg["frames"])
        sw = agg["switches"] / N
        print("%.3f  | %8.3f     %7.3f   %7.3f   %8.3f   %8.3f   %6.3f" % (
            margin, bind_vis, precision, wrong_all, fresh_all, avail_all, sw))


# ----------------------------------------------------------------------------
# Part 2: long-horizon progress ledger / recovery
# ----------------------------------------------------------------------------
def simulate_policy(rng, K, policy, p=0.85, R=3, budget_mult=2.5,
                    alpha=0.08, beta=0.10, gamma=0.04, recover_p=0.93):
    """One long-horizon episode with K sequential stages.

    Actual stage state persists; a verifier reports done with:
      P(done | actual done) = 1-beta, P(done | actual fail) = alpha.
    Recovery can reset/replan a stalled stage (extra cost, higher p).
    Budget is measured in stage-attempt units, B = ceil(budget_mult * K).
    """
    B = max(K, int(math.ceil(budget_mult * K)))
    cost = 0
    actual = [False] * K
    accepted = [False] * K
    silent = 0
    stalled = 0
    done_all = True

    for k in range(K):
        attempts = 0
        stage_done = False
        while attempts < R:
            if cost >= B:
                break
            attempts += 1
            cost += 1
            # execute stage (if already done, small chance of disturbing it)
            if not actual[k]:
                if rng.random() < p:
                    actual[k] = True
            else:
                if rng.random() < gamma:
                    actual[k] = False
            # verify
            v_done = (rng.random() < (1.0 - beta)) if actual[k] else (rng.random() < alpha)
            if v_done:
                stage_done = True
                accepted[k] = True
                if not actual[k]:
                    silent += 1
                break
        if policy == "ledger_recovery" and not stage_done:
            # stall detected: pay one extra reset/replan unit if budget allows
            if cost < B:
                stalled += 1
                cost += 1
                if rng.random() < recover_p:
                    actual[k] = True
                # re-verify once
                v_done = (rng.random() < (1.0 - beta)) if actual[k] else (rng.random() < alpha)
                if v_done:
                    stage_done = True
                    accepted[k] = True
                    if not actual[k]:
                        silent += 1
        if not stage_done:
            # proceed blindly or stop? No verified completion -> stage unsolved.
            if not actual[k]:
                done_all = False
            # later stages still execute unless timeout; keep simple
    timed_out = cost >= B and not all(actual)
    success = all(actual)
    reported_success = all(accepted)
    return dict(success=success, reported=reported_success, cost=cost,
                timeout=timed_out, silent=silent, stalled=stalled, B=B)


def summarize_horizon():
    print("\n=== PART 2: LONG-HORIZON PROGRESS / RECOVERY (synthetic, 4000 ep/cell) ===")
    print("p=0.85 per-stage actual success; R=3 attempts; budget=2.5K units")
    print("K   | open_loop | verify_retry | strict_verify | ledger_recovery | open_cost | rec_cost | silent_ep% | timeout%")
    N = 4000
    for K in (2, 4, 8, 12, 16):
        rng = random.Random(SEED + 100 + K)
        res = {}
        for pol, al, be in (("open_loop", 0.08, 0.10),
                            ("verify_retry", 0.08, 0.10),
                            ("ledger_strict", 0.02, 0.06),
                            ("ledger_recovery", 0.02, 0.06)):
            if pol == "open_loop":
                succ = sum(1 for _ in range(N) if all(rng.random() < 0.85 for _ in range(K))) / N
                res[pol] = dict(success=succ, cost=K, silent=0, stalled=0)
            else:
                agg = dict(success=0, reported=0, cost=0.0, timeout=0, silent=0,
                           silent_ep=0, stalled=0)
                for _ in range(N):
                    r = simulate_policy(rng, K, pol, alpha=al, beta=be)
                    agg["success"] += r["success"]
                    agg["reported"] += r["reported"]
                    agg["cost"] += r["cost"]
                    agg["timeout"] += r["timeout"]
                    agg["silent"] += r["silent"]
                    agg["silent_ep"] += int(r["silent"] > 0)
                    agg["stalled"] += r["stalled"]
                res[pol] = dict(success=agg["success"] / N,
                                reported=agg["reported"] / N,
                                cost=agg["cost"] / N,
                                timeout=agg["timeout"] / N,
                                silent=agg["silent"] / N,
                                silent_ep=agg["silent_ep"] / N,
                                stalled=agg["stalled"] / N)
        print("%2d  |   %.3f   |    %.3f     |     %.3f     |      %.3f      |   %.1f    |   %.1f   |   %.2f  |   %.3f" % (
            K, res["open_loop"]["success"], res["verify_retry"]["success"],
            res["ledger_strict"]["success"], res["ledger_recovery"]["success"],
            res["open_loop"]["cost"], res["ledger_recovery"]["cost"],
            res["ledger_recovery"]["silent_ep"] * 100.0,
            100.0 * res["ledger_recovery"]["timeout"] / N))

    print("\nBUDGET_SWEEP ledger_recovery (K=8/16; success / timeout%)")
    print("budget/K | K=8 succ timeout | K=16 succ timeout")
    for bm in (1.5, 2.0, 2.5, 3.0):
        row = []
        for K in (8, 16):
            rng = random.Random(SEED + 300 + K)
            n = 3000
            succ = to = 0
            for _ in range(n):
                r = simulate_policy(rng, K, "ledger_recovery", alpha=0.02, beta=0.06,
                                    budget_mult=bm)
                succ += r["success"]
                to += r["timeout"]
            row.append((succ / n, 100.0 * to / n))
        print("%.1f      |  %.3f  %5.1f%%   |  %.3f  %5.1f%%" % (
            bm, row[0][0], row[0][1], row[1][0], row[1][1]))


def summarize_break_even():
    print("\n=== PART 2b: VERIFIER FALSE-POSITIVE BREAK-EVEN (K=8, p=0.85, R=3) ===")
    K, N = 8, 3000
    print("alpha | verify_retry_success | open_loop_success (p^K=%.3f) | reported_success" % (0.85 ** K))
    for alpha in (0.005, 0.01, 0.02, 0.05, 0.10, 0.20):
        rng = random.Random(SEED + 777)
        agg = dict(success=0, reported=0)
        for _ in range(N):
            r = simulate_policy(rng, K, "verify_retry", alpha=alpha, beta=0.10)
            agg["success"] += r["success"]
            agg["reported"] += r["reported"]
        print("%.3f |         %.3f        |          %.3f          |      %.3f" % (
            alpha, agg["success"] / N, 0.85 ** K, agg["reported"] / N))


def summarize_progress_illusion():
    print("\n=== PART 2c: PROGRESS-OPTIMISM GAP (naive report=1.0 vs true open-loop p^K) ===")
    print("K   | true_success  p^K | naive_reported_progress | gap")
    for K in (1, 2, 4, 8, 12, 16, 24):
        p = 0.85 ** K
        print("%2d  |      %.3f          |         1.000           | %.3f" % (K, p, 1.0 - p))


if __name__ == "__main__":
    summarize_binding()
    summarize_horizon()
    summarize_break_even()
    summarize_progress_illusion()
