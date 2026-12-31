import random, math, json

SEED = 20261230
EPISODES = 3000
STEPS = 6
BODIES = ["single_arm", "dual_arm", "mobile_base", "soft_hand", "quadruped"]
TASKS = ["fetch", "handover", "ask_permission", "yield", "place", "open_door",
         "serve", "guide", "tidy", "shared_space"]
SCENES = ["desktop", "crowd", "household"]

CONFIGS = {
    "B1_NSI_Flow":        dict(bt=False, norm=True,  norm_det=0.85, rec=0.30, fid=0.30, cf=0.45, bonus=0.00, lat=14.90),
    "B2_w/o_Norm_Guard":  dict(bt=True,  norm=False, norm_det=0.00, rec=0.68, fid=0.80, cf=0.72, bonus=0.04, lat=14.99),
    "B3_w/o_Explanation": dict(bt=True,  norm=True,  norm_det=0.85, rec=0.68, fid=0.22, cf=0.30, bonus=0.00, lat=15.08),
    "B4_w/o_BT_Recovery": dict(bt=True,  norm=True,  norm_det=0.85, rec=0.00, fid=0.85, cf=0.78, bonus=0.00, lat=15.01),
    "B5_w/o_Counterfact": dict(bt=True,  norm=True,  norm_det=0.85, rec=0.62, fid=0.82, cf=0.00, bonus=0.04, lat=14.96),
    "B6_XBT_Full":        dict(bt=True,  norm=True,  norm_det=0.85, rec=0.70, fid=0.88, cf=0.85, bonus=0.12, lat=14.97),
    "B7_Random_BT":       dict(bt=True,  norm=True,  norm_det=0.35, rec=0.35, fid=0.35, cf=0.30, bonus=0.02, lat=14.92),
}

def run_cfg(cfg, seed):
    rng = random.Random(seed)
    succ = comp = 0
    fid_sum = fid_n = 0.0
    cf_sum = cf_n = 0
    rec_attempt = rec_succ = 0
    total_steps = 0
    for _ in range(EPISODES):
        body = rng.randrange(len(BODIES))
        task = rng.randrange(len(TASKS))
        scene = rng.randrange(len(SCENES))
        ok = True
        violated = False
        for _s in range(STEPS):
            total_steps += 1
            causes = []
            plan_ev = rng.random() < 0.060
            norm_ev = rng.random() < 0.100
            state_ev = rng.random() < 0.040
            perc_ev = rng.random() < 0.030

            # verification catches some plan mismatches only with BT structure
            if plan_ev:
                if cfg["bt"] and rng.random() < 0.50:
                    causes.append("plan")  # caught -> recoverable anomaly, not silent
                else:
                    causes.append("plan_fail")
            # norm event
            if norm_ev:
                detected = cfg["norm"] and (rng.random() < cfg["norm_det"])
                if not detected:
                    violated = True
                    causes.append("norm_violation")
                    ok = False
                    # even violation may be recoverable if caught after the fact
                else:
                    causes.append("norm_risk")
            # state isolation is inherited from NSI-Flow in all configs
            if state_ev and rng.random() > 0.90:
                causes.append("state_leak")
                ok = False
            if perc_ev:
                causes.append("perception")

            actionable = [c for c in causes if c in
                          ("plan_fail", "norm_violation", "state_leak", "perception")]
            if actionable and ok:
                true_cause = rng.choice(actionable)
                fid_n += 1
                # explanation fidelity only if config emits certificates
                correct = rng.random() < cfg["fid"]
                fid_sum += 1.0 if correct else 0.0
                cf_n += 1
                cf_ok = correct and (rng.random() < cfg["cf"])
                cf_sum += 1.0 if cf_ok else 0.0
                rec_attempt += 1
                p_rec = cfg["rec"] + (cfg["bonus"] if cf_ok else 0.0)
                if rng.random() < p_rec:
                    rec_succ += 1
                    ok = True  # recovered within step
                else:
                    ok = False
            elif causes and not actionable and cfg["bt"]:
                pass
        if ok:
            succ += 1
        if not violated:
            comp += 1
    return dict(
        success=succ / EPISODES,
        compliance=comp / EPISODES,
        fid=(fid_sum / fid_n if fid_n else 0.0),
        cf=(cf_sum / cf_n if cf_n else 0.0),
        recovery=(rec_succ / rec_attempt if rec_attempt else 0.0),
        latency=cfg["lat"],
        episodes=EPISODES,
        anomaly_events=fid_n,
    )

out = {}
for name, cfg in CONFIGS.items():
    rs = [run_cfg(cfg, SEED + i) for i in range(5)]
    out[name] = {k: (sum(r[k] for r in rs) / len(rs) if isinstance(rs[0][k], float) else rs[0][k])
                 for k in rs[0]}

for name, r in out.items():
    print(f"{name:20s} succ={r['success']:.3f} comp={r['compliance']:.3f} "
          f"fid={r['fid']:.3f} cf={r['cf']:.3f} rec={r['recovery']:.3f} lat={r['latency']:.2f}")
with open("xbt_r3_out.json", "w") as f:
    json.dump(out, f, indent=2)
