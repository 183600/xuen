#!/usr/bin/env python3
"""Affect-Calibrated Competence Controller (AC3) toy mechanism check.

B-level synthetic evidence, NOT robot results. Anchor: leaderboard 2026-11-04
(32 tasks, 8 models, mean per-task success s0_t) and official rubric weights
(r16_task_profile.json). All dynamics/detection costs are explicit assumptions.
"""
import json, math, random, os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
stats = json.load(open(os.path.join(HERE, "r16_leaderboard_stats.json")))
prof = json.load(open(os.path.join(HERE, "r16_task_profile.json")))["tasks"]
pt = {p["id"]: p for p in stats["per_task"]}

TASKS = []
for tid, p in prof.items():
    s0 = pt[tid]["mean"] / 100.0
    W = p["w"]; K = len(W)
    q = min(0.98, max(0.05, (s0 ** (1.0 / K)) * 0.8))
    TASKS.append(dict(tid=tid, name=p["name"], w=W, K=K, s0=s0, q=q,
                      has_human=bool(p.get("h1") or p.get("h4"))))

CFG = dict(
    budget_mult=1.5,
    p_human=0.30,
    p_passing=0.25, p_soft=0.40, p_hard=0.35,
    p_undo=0.75,
    human_dwell=1,
    p_collision=0.55,
    p_regress_act=0.65,
    q_persist=0.40,
    reground_cost=1,
    m0_detect_human=0.0,
    m1_se=0.88, m1_fpr=0.05,
    m2_se=0.95, m2_fpr=0.02,
    m2_cls_acc=0.90,
)

class Policy:
    def __init__(self, name):
        self.name = name
        self.failed = False

    def react(self, rng, kind):
        """Returns (yield, resume_fast, collision, undo). kind in passing/soft/hard."""
        if self.name == "M0_progress":
            if kind == "passing":
                return False, False, False, False
            if rng.random() < CFG["p_collision"]:
                return False, False, True, False
            return False, False, False, rng.random() < CFG["p_regress_act"]
        if self.name == "M1_presence_yield":
            det = rng.random() < CFG["m1_se"]
            if det:
                return True, False, False, False
            if rng.random() < CFG["m1_fpr"]:
                return True, False, False, False
            # missed: act through
            if kind == "passing":
                return False, False, False, False
            if rng.random() < CFG["p_collision"]:
                return False, False, True, False
            return False, False, False, rng.random() < CFG["p_regress_act"]
        # M2 AC3: fused presence + hand-object interaction + surprise appraisal
        det = rng.random() < CFG["m2_se"]
        if not det:
            if rng.random() < CFG["m2_fpr"]:
                return True, False, False, False
            if kind == "passing":
                return False, False, False, False
            if rng.random() < CFG["p_collision"]:
                return False, False, True, False
            return False, False, False, rng.random() < CFG["p_regress_act"]
        # detected: classify intent; passing can be resumed immediately
        correct = rng.random() < CFG["m2_cls_acc"]
        est = kind if correct else ("passing" if kind != "passing" else "hard")
        if est == "passing":
            return False, True, False, False
        return True, False, False, False

def run_episode(task, policy, rng, p_human):
    K = task["K"]; W = task["w"]; q = task["q"]
    budget = max(K + 1, int(math.ceil(K * CFG["budget_mult"])))
    done = [False] * K
    j = 0; slots = 0; events = 0
    reground = False
    while j < K and slots < budget:
        if rng.random() < p_human:
            events += 1
            u = rng.random()
            kind = "passing" if u < CFG["p_passing"] else ("soft" if u < CFG["p_passing"]+CFG["p_soft"] else "hard")
            do_yield, fast_resume, collision, undo = policy.react(rng, kind)
            if collision:
                return dict(success=False, step=sum(W[i] for i in range(K) if done[i]),
                            slots=slots, events=events, unsafe=True)
            slots += 1
            if do_yield:
                slots += min(CFG["human_dwell"], max(0, budget - slots))
                if kind == "hard" and rng.random() < CFG["p_undo"] and j > 0:
                    done[j-1] = False; j -= 1
                elif kind == "soft":
                    reground = True
                continue
            if fast_resume:
                # M2 recognized a passer-by: no wait, no re-ground
                continue
            if undo and j > 0:
                done[j-1] = False; j -= 1
            reground = reground or (kind != "passing")
        # attempt subgoal j
        slots += 1
        p = q
        if policy.failed:
            p *= CFG["q_persist"]
            if policy.name == "M2_AC3":
                # low dominance / weak action effect -> re-ground instead of stale retry
                if slots < budget:
                    slots += CFG["reground_cost"]
                    p = q
        elif reground:
            # relocated/perturbed target: one re-ground slot restores q
            slots += CFG["reground_cost"]
            reground = False
        ok = rng.random() < p
        if ok:
            done[j] = True; j += 1; policy.failed = False
        else:
            policy.failed = True
    return dict(success=(j >= K), step=sum(W[i] for i in range(K) if done[i]),
                slots=slots, events=events, unsafe=False)

def evaluate(name, p_human, n_ep=20000, seed=42):
    rng = random.Random(seed)
    succ = step = slots = unsafe = events = 0
    for _ in range(n_ep):
        t = TASKS[rng.randrange(len(TASKS))]
        r = run_episode(t, Policy(name), rng, p_human)
        succ += r["success"]; step += r["step"]; slots += r["slots"]
        unsafe += r["unsafe"]; events += r["events"]
    return dict(policy=name, p_human=p_human, success=round(100*succ/n_ep,2),
                step=round(step/n_ep,2), slots=round(slots/n_ep,2),
                unsafe_pct=round(100*unsafe/n_ep,2), human_events=round(events/n_ep,2))

if __name__ == "__main__":
    out = {"meta": {"note": "B-level synthetic mechanism check; not robot evidence",
                    "n_ep": 20000, "seed": 42, "config": CFG,
                    "anchor": "leaderboard 2026-11-04 + official rubric weights"},
           "scenarios": {}}
    for scen, ph in [("ID", 0.0), ("human_soft", 0.30), ("human_hard", 0.55)]:
        out["scenarios"][scen] = []
        print("==", scen, "p_human", ph)
        for name in ["M0_progress", "M1_presence_yield", "M2_AC3"]:
            r = evaluate(name, ph)
            out["scenarios"][scen].append(r)
            print(" ", name, {k: r[k] for k in ["success","step","unsafe_pct","slots"]})
    json.dump(out, open(os.path.join(HERE, "affect_calibration_results.json"), "w"), indent=1)
