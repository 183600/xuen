#!/usr/bin/env python3
"""Round-1 (iteration 5 seeds: open-vocabulary / social impact) mechanism checks.

SYNTHETIC, declared-assumption simulations -- NOT robot or benchmark evidence.
Two checks:
  A  Open-vocabulary grounding with calibrated two-stage verification / abstention
     vs closed-vocab and raw cosine-threshold open-vocab.
  B  Socially-aware human-interference response on UniBot-V1-style scoring points:
     ignore vs yield-only vs adaptive (yield + state/ledger recovery + verification).

Task difficulty and rubric weights are read from the public UniBot task profile
snapshot (exp/r16_task_profile.json, tasks_v2 info.json 2026-11-04); all other
numbers (detector ROC, verification TPR/TNR, timing, hazard) are explicit
assumptions and swept.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "f1f2_ov_social_results.json"
RNG = np.random.default_rng(20261225)

# -----------------------------------------------------------------------------
# A. Open-vocabulary grounding / absence / abstention
# -----------------------------------------------------------------------------

def simulate_open_vocab(n_per_cond=20000, n_frames=8, seed=20261225):
    rng = np.random.default_rng(seed)

    def draw(cond):
        # latent episode-level difficulty / clutter shifts (correlated frames)
        if cond == "known":
            base = rng.normal(0.78, 0.09, size=n_per_cond)
            hard = rng.random(n_per_cond) < 0.10
            base[hard] -= rng.uniform(0.05, 0.18, size=hard.sum())
            ver_tpr = 0.95
        elif cond == "unseen":
            base = rng.normal(0.58, 0.10, size=n_per_cond)
            hard = rng.random(n_per_cond) < 0.20
            base[hard] -= rng.uniform(0.05, 0.18, size=hard.sum())
            ver_tpr = 0.88
        else:  # absent: max similarity over distractor objects
            base = rng.normal(0.47, 0.10, size=n_per_cond)
            clutter = rng.random(n_per_cond) < 0.20
            base[clutter] += rng.uniform(0.03, 0.10, size=clutter.sum())
            ver_tpr = 0.0
        # per-frame correlated scores around the latent episode base
        s = base[:, None] + rng.normal(0, 0.045, size=(n_per_cond, n_frames))
        # occasional occlusion dip per frame (except absent)
        occ = rng.random((n_per_cond, n_frames)) < (0.15 if cond != "absent" else 0.0)
        s = s - occ * rng.uniform(0.05, 0.15, size=s.shape)
        s = np.clip(s, 0.0, 1.0)
        return s, ver_tpr

    data = {c: draw(c) for c in ("known", "unseen", "absent")}

    # raw open-vocab: commit if any frame >= threshold; sweep threshold
    raw_sweep = []
    for tau in np.linspace(0.45, 0.85, 17):
        rec_known = np.mean(np.max(data["known"][0], axis=1) >= tau)
        rec_unseen = np.mean(np.max(data["unseen"][0], axis=1) >= tau)
        # absent specificity = no frame reaches threshold
        spec_abs = np.mean(np.max(data["absent"][0], axis=1) < tau)
        bal_unseen = 0.5 * (rec_unseen + spec_abs)
        raw_sweep.append(dict(
            tau=round(float(tau), 3),
            unseen_recall=round(float(rec_unseen), 4),
            absent_specificity=round(float(spec_abs), 4),
            known_recall=round(float(rec_known), 4),
            balanced_unseen_absent=round(float(bal_unseen), 4),
        ))
    best_raw = max(raw_sweep, key=lambda r: r["balanced_unseen_absent"])

    # proposed: stage-1 candidate + stage-2 verifier; require >=2 confirmations
    # over the window; absence requires 0 confirmations + coverage. Verifier
    # specificity is an explicit parameter (0.985) -- this is the key stage-2
    # gate whose real-world value must be measured in V7.
    tau1 = 0.52
    ver_spec = 0.985
    result = {}
    for cond, (s, ver_tpr) in data.items():
        maxs = np.max(s, axis=1)
        stage1 = s >= tau1
        # verifier called on frames where stage1 fires; independent draw
        ver_ok = rng.random(s.shape) < ver_tpr  # TPR if truly present; unused for absent
        if cond == "absent":
            # on absent, any call is a false candidate; verifier rejects with ver_spec
            ver_ok = rng.random(s.shape) < (1.0 - ver_spec)
        confirm = stage1 & ver_ok
        n_conf = confirm.sum(axis=1)
        coverage = rng.random(n_per_cond) < (0.98 if cond == "absent" else 0.85)
        if cond == "absent":
            absent_dec = (n_conf == 0) & coverage
            present_dec = n_conf >= 2
            abstain_dec = ~(absent_dec | present_dec)
            result["absent_specificity"] = round(float(np.mean(absent_dec)), 4)
            result["absent_abstain"] = round(float(np.mean(abstain_dec)), 4)
            result["absent_false_present"] = round(float(np.mean(present_dec)), 4)
        else:
            present_dec = n_conf >= 2
            result[f"{cond}_recall"] = round(float(np.mean(present_dec)), 4)
            result[f"{cond}_abstain"] = round(float(np.mean(~present_dec)), 4)
        result[f"{cond}_mean_confirms"] = round(float(np.mean(n_conf)), 3)

    # role/affordance correctness conditional on committing (from semantic
    # grounding hypothesis; unseen shares roles so lower than seen)
    role_ok = {"known": 0.90, "unseen": 0.72}
    proposed_role_error = {
        "known": round((1 - role_ok["known"]) * result["known_recall"], 4),
        "unseen": round((1 - role_ok["unseen"]) * result["unseen_recall"], 4),
    }
    proposed_components = {
        "known_role_error": proposed_role_error["known"],
        "unseen_wrong_commit": round((1 - role_ok["unseen"]) * result["unseen_recall"], 4),
        "absent_false_present": result["absent_false_present"],
    }
    raw_components = {
        "known_role_error": round((1 - role_ok["known"]) * best_raw["known_recall"], 4),
        "unseen_wrong_commit": round((1 - role_ok["unseen"]) * best_raw["unseen_recall"], 4),
        "absent_false_present": round(1 - best_raw["absent_specificity"], 4),
    }
    closed_components = {
        "known_role_error": round(1 - role_ok["known"], 4),
        "unseen_wrong_commit": 1.0,
        "absent_false_present": 1.0,
    }
    def mean3(c):
        return round((c["known_role_error"] + c["unseen_wrong_commit"] + c["absent_false_present"]) / 3.0, 4)
    return {
        "params": {
            "n_per_cond": n_per_cond, "n_frames": n_frames,
            "score_dist": "known N(.78,.09), unseen N(.58,.10), absent N(.47,.10) + latent shifts",
            "stage1_tau": tau1, "verifier_TNR_assumed": ver_spec,
            "verifier_TPR_seen": 0.95, "verifier_TPR_unseen": 0.88,
            "role_accuracy_seen": role_ok["known"], "role_accuracy_unseen": role_ok["unseen"],
        },
        "raw_sweep": raw_sweep,
        "raw_best": best_raw,
        "proposed": result,
        "wrong_commit_rate": {
            "closed_vocab": {"components": closed_components, "mean_across_3_conditions": mean3(closed_components)},
            "raw_open_vocab_best": {"components": raw_components, "mean_across_3_conditions": mean3(raw_components)},
            "proposed_two_stage_abstain": {"components": proposed_components, "mean_across_3_conditions": mean3(proposed_components)},
        },
        "note": "Synthetic calibration/abstention mechanism check; parameter values must be measured on UniBot data. wrong_commit components are condition-specific; mean is unweighted across known/unseen/absent.",
    }


# -----------------------------------------------------------------------------
# B. Social human-interference response
# -----------------------------------------------------------------------------

def load_task_profile():
    p = json.load(open(HERE / "r16_task_profile.json", encoding="utf-8"))["tasks"]
    tasks = []
    for k, v in p.items():
        tasks.append(dict(id=k, name=v["name"], diff=v["diff"], weights=v["w"]))
    return tasks


EVENT_TYPES = ["relocate", "undo", "take_away", "block", "base"]
EVENT_P = np.array([0.50, 0.20, 0.10, 0.10, 0.10])


def simulate_social(recall=0.85, fpr=0.005, p_human_trial=0.25,
                    n_eps=6000, seed=20261225, hazard=0.012,
                    latency=1.0, horizon=180.0):
    rng = np.random.default_rng(seed)
    tasks = load_task_profile()
    # map task list to weights and difficulty-based active work
    base_work = {"Easy": 95.0, "Medium": 115.0, "Hard": 135.0}

    # Pre-generate episodes so all policies see paired worlds.
    episodes = []
    for e in range(n_eps):
        task = tasks[e % len(tasks)]
        weights = task["weights"]
        work = base_work[task["diff"]] + rng.uniform(-8, 8)
        human = rng.random() < p_human_trial
        events = []
        if human:
            n_ev = rng.choice([1, 2, 3], p=[0.50, 0.35, 0.15])
            for _ in range(n_ev):
                start = rng.uniform(5, max(6.0, horizon - 25.0))
                dur = rng.uniform(6.0, 14.0)
                typ = EVENT_TYPES[rng.choice(len(EVENT_TYPES), p=EVENT_P)]
                det = rng.random() < recall
                events.append(dict(src=float(start), end=float(start + dur),
                                   typ=typ, detected=bool(det)))
            events.sort(key=lambda x: x["src"])
        # paired random draws for contact and false alarms
        contact_u = rng.random((int(horizon) + 2,))
        n_fp = int(rng.poisson(fpr * horizon))
        episodes.append(dict(task=task, weights=weights, work=float(work),
                             human=human, events=events,
                             contact_u=contact_u, n_fp=n_fp))

    def run(policy):
        succ = 0
        progress_vals = []
        contact_n = 0
        human_n = 0
        human_succ = 0
        human_prog = []
        human_contact = 0
        pause_total = 0.0
        for ep in episodes:
            weights = ep["weights"]
            m = len(weights)
            req = [ep["work"] * w / 100.0 for w in weights]
            k = 0
            prog = 0.0
            completed = [False] * m
            stale = False
            contact = False
            events = ep["events"]
            # reaction: for each event compute hold window (if detected)
            hold_windows = []
            recovery_windows = []
            for ev in events:
                if policy in ("yield_only", "f2") and ev["detected"]:
                    h_end = ev["end"] + 1.0
                    hold_windows.append((ev["src"] + latency, h_end))
                    if policy == "f2":
                        if ev["typ"] in ("relocate", "base"):
                            recovery_windows.append((h_end, h_end + 2.0))
                        elif ev["typ"] == "take_away":
                            recovery_windows.append((h_end, h_end + 1.5))
                        else:
                            recovery_windows.append((h_end, h_end + 0.5))
            # false alarm pause cost
            fp_cost = 0.0 if policy == "ignore" else (1.6 if policy == "f2" else 5.0)
            fp_pause = ep["n_fp"] * fp_cost

            def apply_event_start(ev):
                nonlocal k, prog, completed, stale
                typ = ev["typ"]
                if typ in ("relocate", "base"):
                    if policy == "f2":
                        pass  # recovered at event end / ledger
                    else:
                        # ignore / yield_only lose in-progress binding/progress
                        if k < m and not completed[k]:
                            prog = 0.0
                            stale = True
                elif typ == "undo":
                    if k > 0 and completed[k - 1]:
                        if policy == "f2":
                            # redo the undone point
                            completed[k - 1] = False
                            k = k - 1
                            prog = 0.0
                        else:
                            # never noticed / no ledger recovery
                            completed[k - 1] = False
                # take_away/block handled during active/gating

            applied = [False] * len(events)
            active_time = 0.0
            for t in range(int(horizon)):
                # apply events starting this second
                for idx, ev in enumerate(events):
                    if not applied[idx] and t >= ev["src"]:
                        applied[idx] = True
                        apply_event_start(ev)
                # human active?
                active_human = None
                for ev in events:
                    if ev["src"] <= t < ev["end"]:
                        active_human = ev
                        break
                # hold due to verified/detected human interference?
                held = False
                if policy in ("yield_only", "f2"):
                    for a, b in hold_windows:
                        if a <= t < b:
                            held = True
                            break
                    for a, b in recovery_windows:
                        if a <= t < b:
                            held = True
                            break
                # false-alarm pause budget used instead of progress
                use_fp = False
                if fp_pause > 0:
                    fp_pause -= 1.0
                    use_fp = True
                # take_away: target absent -> no progress (and ignore active risk)
                take_block = active_human is not None and active_human["typ"] == "take_away"
                # contact hazard if robot active (not held) during active human
                if active_human is not None and not held and not use_fp:
                    # for F2/undo relocation, recovery? not active? check recovery handled
                    if ep["contact_u"][t] < hazard:
                        contact = True
                        break
                if held or use_fp or take_block:
                    pause_total += 1.0
                    continue
                # active progress
                active_time += 1.0
                if k >= m:
                    continue
                prog += 1.0
                if prog >= req[k]:
                    completed[k] = (not stale)
                    k += 1
                    prog = 0.0
                    stale = False
            if contact:
                succ_ep = 0
                contact_n += 1
                prog_ep = sum(weights[i] for i in range(m) if completed[i]) / 100.0
            else:
                succ_ep = 1 if (k >= m and all(completed)) else 0
                prog_ep = sum(weights[i] for i in range(m) if completed[i]) / 100.0
            succ += succ_ep
            progress_vals.append(prog_ep)
            if ep["human"]:
                human_n += 1
                human_succ += succ_ep
                human_prog.append(prog_ep)
                human_contact += int(contact)
        return dict(
            success=round(succ / len(episodes), 4),
            progress=round(float(np.mean(progress_vals)), 4),
            contact_rate=round(contact_n / len(episodes), 4),
            human_success=round(human_succ / max(human_n, 1), 4),
            human_progress=round(float(np.mean(human_prog)) if human_prog else 0.0, 4),
            human_contact_rate=round(human_contact / max(human_n, 1), 4),
            human_n=human_n,
            mean_pause_sec=round(pause_total / len(episodes), 2),
        )

    runs = {p: run(p) for p in ("ignore", "yield_only", "f2")}
    # sweep detector recall / false-alarm rate for f2 and yield_only
    sweep = []
    for r in (0.50, 0.65, 0.80, 0.90, 0.95):
        for fp in (0.002, 0.005, 0.010):
            episodes_s = []
            # regenerate events with new recall but keep seed deterministic
            rng2 = np.random.default_rng(seed + 17)
            for ep in episodes:
                if not ep["human"]:
                    episodes_s.append(ep)
                    continue
                events = []
                for ev in ep["events"]:
                    events.append(dict(ev, detected=bool(rng2.random() < r)))
                episodes_s.append(dict(ep, events=events, n_fp=int(rng2.poisson(fp * horizon))))
            # temporarily swap episodes to reuse run via closure? quick local re-run
            old_eps = episodes
            episodes = episodes_s
            res_f2 = run("f2")
            res_y = run("yield_only")
            episodes = old_eps
            sweep.append(dict(recall=r, fpr=fp,
                              f2=res_f2, yield_only=res_y))
    return dict(
        params=dict(n_eps=n_eps, p_human_trial=p_human_trial,
                    recall=recall, fpr=fpr, hazard_per_active_sec=hazard,
                    detection_hold_latency_sec=latency,
                    active_work_by_difficulty=base_work,
                    event_type_p=dict(zip(EVENT_TYPES, EVENT_P.tolist())),
                    false_alarm_cost_sec=dict(ignore=0.0, yield_only=5.0, f2=1.6)),
        runs=runs,
        sweep=sweep,
        note="Synthetic paired-episode mechanism check; not UniBot success evidence.",
    )


if __name__ == "__main__":
    out = {
        "generated_by": "exp/f1f2_ov_social_sim.py",
        "date": "2026-12-25",
        "open_vocab": simulate_open_vocab(),
        "social_interference": simulate_social(),
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({
        "open_vocab_raw_best": out["open_vocab"]["raw_best"],
        "open_vocab_wrong_commit": out["open_vocab"]["wrong_commit_rate"],
        "open_vocab_proposed": out["open_vocab"]["proposed"],
        "social_runs": out["social_interference"]["runs"],
    }, ensure_ascii=False, indent=1))
