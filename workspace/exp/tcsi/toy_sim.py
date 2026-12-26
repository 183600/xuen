import json, math, random
import numpy as np

random.seed(7); np.random.seed(7)

def contact_sim(F_lim, v_lim=1e9, Kp=1500.0, Kd=30.0, m=1.0,
                k_env=1500.0, x_ref=0.012, dt=0.001, T=0.5,
                x0=0.0, v0=0.05):
    """1-DOF horizontal placement toy (no gravity):
    PD approach + optional contact-force cap + optional approach-speed cap.
    Contact surface at x=0; environment F_env = k_env * max(x,0)."""
    x, v = x0, v0
    peak_F, impulse, sat_steps, vsat_steps = 0.0, 0.0, 0, 0
    for _ in range(int(T/dt)):
        F_env = k_env * max(x, 0.0)
        F_pd = Kp*(x_ref - x) - Kd*v
        if F_pd > F_lim:
            F_cmd = F_lim; sat_steps += 1
        else:
            F_cmd = F_pd
        if v > v_lim:
            F_cmd = min(F_cmd, -Kd*(v - v_lim)); vsat_steps += 1
        a = (F_cmd - F_env)/m
        v += a*dt; x += v*dt
        F_env = k_env * max(x, 0.0)
        peak_F = max(peak_F, F_env)
        impulse += F_env*dt
    return dict(peak_force_N=round(peak_F,3), impulse_Ns=round(impulse,4),
                force_sat_steps=sat_steps, vel_sat_steps=vsat_steps)

res = {}
res['torque_toy'] = {
    'no_filter': contact_sim(F_lim=1e9),
    'force_only_1N': contact_sim(F_lim=1.0),
    'force_1N_plus_speed_0.01': contact_sim(F_lim=1.0, v_lim=0.01),
    'gentle_1N_speed_0.005': contact_sim(F_lim=1.0, v_lim=0.005),
    'fragile_0.5N_speed_0.005': contact_sim(F_lim=0.5, v_lim=0.005),
    'standard_5N_speed_0.02': contact_sim(F_lim=5.0, v_lim=0.02),
}

# Voice intent gate toy: binary intents {gentle, standard}; true=gentle.
# N-best top confidence drawn from Beta(5,2); top hypothesis correct w.p. 0.78.
def voice_gate(tau_int, delta_sem, n_trials=20000, p_correct=0.78):
    no_gate_err = gate_err = gate_abstain = gate_accept = 0
    for _ in range(n_trials):
        correct = random.random() < p_correct
        conf = min(0.999, max(0.34, random.betavariate(5, 2)))
        p = np.array([conf, 1.0-conf])
        pred = 0 if correct else 1
        if pred != 0:
            no_gate_err += 1
        ent = -np.sum([pi*math.log(pi) for pi in p if pi > 1e-12])
        if conf >= tau_int and ent <= delta_sem:
            gate_accept += 1
            if pred != 0:
                gate_err += 1
        else:
            gate_abstain += 1
    return dict(no_gate_false_actuation=round(no_gate_err/n_trials,4),
                gate_false_actuation=round(gate_err/n_trials,4),
                gate_accept_rate=round(gate_accept/n_trials,4),
                gate_clarify_or_hold_rate=round(gate_abstain/n_trials,4))

res['voice_gate'] = {
    'strict_tau0.80_delta0.35': voice_gate(0.80, 0.35),
    'relaxed_tau0.65_delta0.50': voice_gate(0.65, 0.50),
    'no_gate_reference': {'p_correct': 0.78, 'false_actuation': 0.22},
}

print(json.dumps(res, ensure_ascii=False, indent=2))
with open('/home/runner/work/xuen/xuen/workspace/exp/tcsi/toy_results.json','w') as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
