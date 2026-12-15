import random, math, json

# Toy chunk-level failure/repair model for U37 RepairDialogue vs open-loop vs U36-style one-shot recovery.
# NOT a robot simulation: only validates qualitative logic (repair ladder/convergence vs noisy progress).

def run_episode(mode, rho, rng, p_fail=0.06, budget=90):
    stages = 4
    chunks_per_stage = 2
    t = 0
    stage = 0
    stage_chunks = 0
    state_version = 0  # increments when repair ultimately succeeds/state changes
    repair_attempts = {}  # (stage, state_version, repair_type) -> count
    failures_unrecovered = 0
    while stage < stages and t < budget:
        t += 1
        failed = rng.random() < p_fail
        if not failed:
            stage_chunks += 1
            if stage_chunks >= chunks_per_stage:
                stage += 1; stage_chunks = 0; state_version += 1
            continue
        # failure occurs: environment stalls; failure type determines best ladder rung
        ftype = rng.choice(['grasp','slip','disturb','occlude'])
        if mode == 'openloop':
            # chunk continues; stall until timeout -> episode lost (no progress)
            return False, t
        # detection modeled as canary + progress/grounding source
        # U36 one-shot uses single progress/canary trigger; U37 dual-source + DST
        if mode == 'oneshot':
            p_det = 0.55 + 0.4*rho
            p_false = 0.02
            if rng.random() > p_det:
                # missed failure: eventually timeout (or keep executing)
                failures_unrecovered += 1
                return False, t
            p_correct = 0.45 + 0.45*rho
            if rng.random() < p_correct:
                # repair succeeds, spends extra turns
                t += rng.randint(1, 2)
                stage_chunks = 0; state_version += 1
            else:
                # wrong repair: partial cost, maybe state worse; one-shot no escalation
                t += rng.randint(1, 2)
                return False, t
            continue
        # RepairDialogue / U37 ladder
        # dual-source: canary + grounding signal; progress reliability affects ordering, not det.
        p_det = 0.93 + 0.04*rho
        p_false = 0.01
        if rng.random() > p_det:
            # one turn re-check (clarify/observe) then retry detection
            t += 1
            if rng.random() > 0.85:
                return False, t
        # ladder rungs ordered by risk/cost; correct rung chosen with probability boosted by DST
        # but even if initial choice is wrong, convergence gate escalates next turn(s)
        rungs = ['reobserve','regrasp','clear','retreat']
        ideal_idx = {'occlude':0, 'slip':1, 'grasp':1, 'disturb':2}[ftype]
        p_first_right = 0.50 + 0.45*rho
        chosen = ideal_idx if rng.random() < p_first_right else min(ideal_idx+1, len(rungs)-1)
        solved = False
        for step in range(3):  # at most 3 turns of repair dialogue before escalate/end
            key = (stage, state_version, chosen)
            if repair_attempts.get(key, 0) >= 1 and mode == 'dialog':
                # duplicate-action suppression: skip same rung on unchanged state
                chosen = min(chosen+1, len(rungs)-1)
                key = (stage, state_version, chosen)
            repair_attempts[key] = repair_attempts.get(key, 0) + 1
            t += 1 + (1 if chosen == 2 else 0)
            if t >= budget:
                return False, t
            if chosen == 0:
                # re-observe reduces ambiguity; success if ambiguity low
                ok = rng.random() < 0.75
            elif chosen == 1:
                ok = rng.random() < (0.55 + 0.25*rho)
            elif chosen == 2:
                ok = rng.random() < 0.8
            else:
                ok = rng.random() < 0.35
            if ok:
                solved = True
                state_version += 1
                stage_chunks = 0
                break
            else:
                # convergence gate: after failed repair, escalate next rung
                chosen = min(chosen+1, len(rungs)-1)
        if not solved:
            return False, t
    return (stage >= stages), t

def eval_mode(mode, rho, n=20000, seed=0):
    rng = random.Random(seed)
    succ=0; steps=0; steps_succ=0
    for _ in range(n):
        ok, t = run_episode(mode, rho, rng)
        succ += int(ok); steps += t
        if ok: steps_succ += t
    return {'mode':mode,'rho':rho,'success':round(succ/n,4),
            'mean_steps_all':round(steps/n,2),
            'mean_steps_success':round(steps_succ/max(succ,1),2)}

rows=[]
for rho in [0.9,0.6,0.3]:
    for mode in ['openloop','oneshot','dialog']:
        rows.append(eval_mode(mode,rho,seed=42))
print(json.dumps(rows, ensure_ascii=False, indent=1))
