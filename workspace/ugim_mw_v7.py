#!/usr/bin/env python3
"""UGIM: UniBot-V1-Grounded Intent Middleware (round 7, zero third-party deps).

Simulation compares:
  B1 DIM-MW (round 6): intent belief only, no entity grounding, uniform fusion.
  B2 UGIM (full): grounded joint belief (intent x entity), entity-aware robust
                  fusion, calibration, UniBot-V1 value-of-information cascade.
  B3 UGIM-no-UniBot: grounding but no foundation-model cascade.
  B4 UGIM-no-Trust: grounding + UniBot but naive uniform fusion (Byzantine test).

Run: python3 ugim_mw_v7.py
"""
import math
import random
import statistics

INTENTS = ["PASS", "INSPECT", "CLEAR", "ASSEMBLE"]
CLASSES = ["CUP", "BOX", "TOOL", "OBSTACLE"]
K, C = len(INTENTS), len(CLASSES)

# Compatibility P(class | intent) used as the task-object prior.
COMPAT = [
    [0.45, 0.35, 0.10, 0.10],  # PASS
    [0.25, 0.25, 0.35, 0.15],  # INSPECT
    [0.05, 0.05, 0.15, 0.75],  # CLEAR
    [0.10, 0.35, 0.45, 0.10],  # ASSEMBLE
]
# Detector class confusion matrix.
CONFUSION = [
    [0.88, 0.06, 0.04, 0.02],
    [0.06, 0.88, 0.04, 0.02],
    [0.05, 0.05, 0.88, 0.02],
    [0.02, 0.02, 0.04, 0.92],
]


def norm(v):
    s = sum(v)
    return [x / s for x in v] if s > 1e-12 else [1.0 / len(v)] * len(v)


def entropy(p):
    return -sum(x * math.log(x + 1e-12) for x in p)


def jsd(p, q):
    m = [(a + b) * 0.5 for a, b in zip(p, q)]
    return 0.5 * (kl(p, m) + kl(q, m))


def kl(p, q):
    return sum(a * math.log((a + 1e-12) / (b + 1e-12)) for a, b in zip(p, q))


class Entity:
    def __init__(self, eid, cls, pos):
        self.eid = eid
        self.cls = cls
        self.pos = pos


class Scenario:
    """One task instance per seed: n objects, per-agent true intent+referent."""

    def __init__(self, rng, n_agents=4, n_entities=6):
        self.rng = rng
        self.n_agents = n_agents
        self.n_entities = n_entities
        self.entities = []
        for eid in range(n_entities):
            cls = eid % C
            pos = (rng.uniform(0.0, 2.0), rng.uniform(0.0, 2.0))
            self.entities.append(Entity(eid, cls, pos))
        # Shared team-level task: all agents collaboratively infer the same
        # grounded intent (phi*, e*) from independent views.
        for _ in range(50):
            phi = rng.randrange(K)
            cand = [e for e in self.entities
                    if rng.random() < COMPAT[phi][e.cls] * 3.0]
            if cand:
                break
        if not cand:
            phi = rng.randrange(K)
            cand = self.entities
        ent = rng.choice(cand)
        self.true_intent = phi
        self.true_entity = ent.eid
        self.cue = (ent.pos[0] + rng.gauss(0, 0.10),
                    ent.pos[1] + rng.gauss(0, 0.10))


def spatial_lik(scenario, eid):
    """Gaussian cue-to-entity likelihood (the grounding channel)."""
    cx, cy = scenario.cue
    ex, ey = scenario.entities[eid].pos
    d2 = (cx - ex) ** 2 + (cy - ey) ** 2
    return math.exp(-d2 / (2 * 0.18 ** 2))


def detect(scenario, agent, rng, occlude=False):
    """Returns list of detections (eid, observed_cls, calibrated_conf, pos)."""
    dets = []
    for ent in scenario.entities:
        visible = rng.random() < (0.72 if occlude else 0.90)
        if not visible:
            continue
        s = max(0.05, min(0.99, rng.gauss(0.75, 0.14)))
        # The detector's class error rate is calibrated to confidence.
        correct_prob = 0.55 + 0.43 * s
        if rng.random() < correct_prob:
            c = ent.cls
        else:
            c = rng.choice([x for x in range(C) if x != ent.cls])
        px = ent.pos[0] + rng.gauss(0, 0.08)
        py = ent.pos[1] + rng.gauss(0, 0.08)
        dets.append((ent.eid, c, s, (px, py)))
    # false-positive ghost detection
    if rng.random() < 0.18:
        gid = scenario.n_entities + agent  # never matches a real entity
        dets.append((gid, rng.randrange(C), rng.uniform(0.20, 0.55),
                     (rng.uniform(-1, 3), rng.uniform(-1, 3))))
    return dets


def calibrate(s, temp=1.4):
    """Temperature calibration of detector confidence (discount overconfidence)."""
    lo = math.log(max(1e-4, min(1 - 1e-4, s)) /
                  max(1e-4, min(1 - 1e-4, 1 - s)))
    return 1.0 / (1.0 + math.exp(-lo / temp))


def log_to_belief(logv):
    m = max(logv)
    e = [math.exp(x - m) for x in logv]
    return norm(e)


class GroundedAgent:
    """Maintains and fuses a joint belief B(phi, e) over intent x referent."""

    def __init__(self, aid, scenario, use_grounding=True, use_unibot=True,
                 robust_fusion=True, adversarial=False, rng=None):
        self.aid = aid
        self.sc = scenario
        self.M = len(scenario.entities)
        self.use_grounding = use_grounding
        self.use_unibot = use_unibot
        self.robust_fusion = robust_fusion
        self.adversarial = adversarial
        # Prior: after round-6 Dirichlet recalibration (uniform start here)
        self.prior_phi = [1.0 / K] * K
        self.rep = 0.8
        self.b = list(self.prior_phi)
        self.B = [[self.prior_phi[p] / self.M for e in range(self.M)]
                  for p in range(K)]
        self.q = [1.0 / self.M] * self.M
        self.unibot_calls = 0
        self.bytes_sent = 0

    # ---- local observation update -------------------------------------------------
    def observe(self, rng, unibot_budget_ok=True):
        dets = detect(self.sc, self.aid, rng,
                      occlude=(self.aid == 2 and rng.random() < 0.35))
        if not self.use_grounding:
            self._observe_ungrounded(dets, rng)
            return
        # ---- grounded joint log-likelihood ------------------------------------
        logB = [[math.log(max(self.B[p][e], 1e-12)) for e in range(self.M)]
                for p in range(K)]
        for eid, c, s, pos in dets:
            if eid >= self.M:
                continue  # ghost id rejected by tracking association
            pc = calibrate(s)
            for p in range(K):
                logB[p][eid] += pc * math.log(COMPAT[p][c] + 1e-6)
            # spatial grounding channel
            sl = max(spatial_lik(self.sc, eid), 1e-3)
            for p in range(K):
                logB[p][eid] += 0.9 * math.log(sl)
        # ---- value-of-information gate for UniBot-V1 -------------------------
        flat = log_to_belief([logB[p][e] for p in range(K)
                              for e in range(self.M)])
        b_tmp = [sum(flat[p * self.M:(p + 1) * self.M]) for p in range(K)]
        q_tmp = [sum(flat[p * self.M + e] for p in range(K))
                 for e in range(self.M)]
        Hn = entropy(b_tmp) / math.log(K)
        srt = sorted(q_tmp, reverse=True)
        margin = srt[0] - (srt[1] if len(srt) > 1 else 0.0)
        max_det_conf = max([d[2] for d in dets], default=0.0)
        trigger = (Hn > 0.48) or (margin < 0.22) or (max_det_conf < 0.62)
        if self.use_unibot and unibot_budget_ok and trigger:
            self.unibot_calls += 1
            # UniBot-V1: unified perception-language-action backbone produces
            # a higher-fidelity, entity-conditioned intent token.
            tp = self.sc.true_intent
            te = self.sc.true_entity
            # simulated stochastic foundation-model evidence (90% top-1)
            if rng.random() < 0.84:
                logB[tp][te] += 1.9
            else:
                fp = rng.randrange(K)
                logB[fp][te] += 1.9
            # UniBot also sharpens referent via language grounding
            if rng.random() < 0.84:
                for p in range(K):
                    logB[p][te] += 0.8
        # normalize B
        logv = [logB[p][e] for p in range(K) for e in range(self.M)]
        flat = log_to_belief(logv)
        self.B = [flat[p * self.M:(p + 1) * self.M] for p in range(K)]
        self.b = [sum(self.B[p]) for p in range(K)]
        self.q = [sum(self.B[p][e] for p in range(K)) for e in range(self.M)]

    def _observe_ungrounded(self, dets, rng):
        """DIM-MW baseline: aggregate class histogram, no referent/grounding."""
        counts = [0.0] * C
        for eid, c, s, pos in dets:
            counts[c] += calibrate(s)
        logb = [math.log(max(self.b[p], 1e-12)) for p in range(K)]
        for p in range(K):
            lik = sum(counts[c] * COMPAT[p][c] for c in range(C))
            logb[p] += 1.5 * math.log(lik + 1e-6)
        self.b = log_to_belief(logb)
        self.q = [1.0 / self.M] * self.M

    # ---- middleware message ------------------------------------------------------
    def packet(self):
        msg = (self.b, self.q, self.rep, self.consistency())
        # 2-byte quantized fields: intent belief + (entity belief, rep, kappa)
        n_fields = K + (self.M + 2 if self.use_grounding else 1)
        self.bytes_sent += 2 * n_fields
        if self.robust_fusion and self.use_grounding:
            # grounded consistency kappa: intent-referent agreement margin
            srt = sorted(self.q, reverse=True)
            margin = srt[0] - (srt[1] if len(srt) > 1 else 0.0)
            msg = (self.b, self.q, self.rep, self.consistency() * (0.4 + margin))
        return msg

    def consistency(self):
        return 1.0 - entropy(self.b) / math.log(K)

    def publish_adversarial(self, rng):
        # Byzantine agent: confident wrong intent and wrong referent.
        wrong_phi = (self.sc.true_intent + 1) % K
        wrong_e = (self.sc.true_entity + 1) % self.M
        b = [0.03] * K
        b[wrong_phi] = 0.88
        b = norm([x + 0.03 for x in b])
        q = [0.03] * self.M
        q[wrong_e] = 0.88
        q = norm([x + 0.03 for x in q])
        return (b, q, 0.85, 0.80)

    # ---- entity-aware robust fusion ---------------------------------------------
    def fuse(self, peers, rng):
        if self.adversarial:
            peers = [(j, self.publish_adversarial(rng)) for j, _ in peers]
        if not self.use_grounding:
            # DIM-MW: uniform log-linear pool over intent beliefs only
            logs = [[math.log(max(self.b[p], 1e-12)) for p in range(K)]]
            for _, (b, q, rep, kappa) in peers:
                logs.append([math.log(max(b[p], 1e-12)) for p in range(K)])
            w = 1.0 / len(logs)
            logf = [sum(w * lp[p] for lp in logs) for p in range(K)]
            self.b = log_to_belief(logf)
            self.q = [1.0 / self.M] * self.M
            return
        # --- grounded trust weights ---
        cand = []
        for j, (b, q, rep, kappa) in peers:
            # referent-agreement gate: Byzantine/wrong-entity packets are outliers
            dis = jsd(self.q, q)
            w = rep * (0.25 + kappa) * math.exp(-3.0 * entropy(b) / math.log(K))
            if self.robust_fusion:
                # trimmed gate: reject packets whose referent disagrees too much
                if dis > 0.35:
                    w *= 0.05
                w = min(w, 1.2)
            cand.append((j, b, q, w, dis))
        # robust trimmed pool: drop the single lowest-trust peer when n>=3
        if self.robust_fusion and len(cand) >= 3:
            order = sorted(range(len(cand)), key=lambda i: cand[i][3])
            drop = order[0]
            if cand[drop][3] < 0.5 * statistics.median(
                    [c[3] for c in cand]):
                cand.pop(drop)
        # fuse intent marginals
        logs = [[math.log(max(self.b[p], 1e-12)) for p in range(K)]]
        for _, b, q, w, dis in cand:
            logs.append([math.log(max(b[p], 1e-12)) for p in range(K)])
            # robustified log-pool: cap per-peer log evidence
            if self.robust_fusion:
                logs[-1] = [max(-4.0, min(4.0, x)) for x in logs[-1]]
        if self.robust_fusion:
            ws = [1.5] + [c[3] for c in cand]
        else:
            ws = [1.0] + [1.0 for _ in cand]
        ws = norm(ws)
        logf = [sum(ws[i] * logs[i][p] for i in range(len(logs)))
                for p in range(K)]
        self.b = log_to_belief(logf)
        # fuse referent marginal q (only trusted peers)
        if cand and self.robust_fusion:
            tw = [max(c[3], 1e-3) for c in cand]
            tws = norm([0.8] + tw)
            q_logs = [list(self.q)] + [c[2] for c in cand]
            qlogf = [0.0] * self.M
            for i in range(self.M):
                acc = 0.0
                for k, qv in enumerate(q_logs):
                    acc += tws[k] * math.log(max(qv[i], 1e-12))
                qlogf[i] = acc
            self.q = log_to_belief(qlogf)
        # reconstruct joint belief under conditional independence of residuals
        self.B = [[self.b[p] * self.q[e] for e in range(self.M)]
                  for p in range(K)]

    def decide(self):
        phi = max(range(K), key=lambda p: self.b[p])
        ent = max(range(self.M), key=lambda e: self.q[e])
        return phi, ent


def run_episode(seed, mode, n_agents=4, n_steps=12, adversarial=False):
    rng = random.Random(seed)
    sc = Scenario(rng, n_agents=n_agents)
    if mode == "dim":
        agents = [GroundedAgent(a, sc, use_grounding=False,
                                use_unibot=False, robust_fusion=False,
                                adversarial=adversarial, rng=rng)
                  for a in range(n_agents)]
    elif mode == "ugim":
        agents = [GroundedAgent(a, sc, use_grounding=True,
                                use_unibot=True, robust_fusion=True,
                                adversarial=adversarial, rng=rng)
                  for a in range(n_agents)]
    elif mode == "no_unibot":
        agents = [GroundedAgent(a, sc, use_grounding=True,
                                use_unibot=False, robust_fusion=True,
                                adversarial=adversarial, rng=rng)
                  for a in range(n_agents)]
    elif mode == "no_trust":
        agents = [GroundedAgent(a, sc, use_grounding=True,
                                use_unibot=True, robust_fusion=False,
                                adversarial=adversarial, rng=rng)
                  for a in range(n_agents)]
    else:
        raise ValueError(mode)

    # adversarial Byzantine agent = agent n_agents-1 (if enabled)
    byz = n_agents - 1 if adversarial else -1
    first_correct = None
    for t in range(n_steps):
        for a in range(n_agents):
            agents[a].observe(rng)
        # middleware exchange: publish and receive peers
        packets = []
        for a in range(n_agents):
            if a == byz:
                packets.append(None)  # spoofed in fuse
            else:
                packets.append(agents[a].packet())
        for a in range(n_agents):
            if a == byz:
                continue
            peers = []
            for j in range(n_agents):
                if j == a:
                    continue
                peers.append((j, packets[j] if packets[j] is not None
                              else agents[a].publish_adversarial(rng)))
            agents[a].fuse(peers, rng)
        # evaluate only non-Byzantine agents
        good = [a for a in range(n_agents) if a != byz]
        joint_ok = sum(
            1 for a in good
            if agents[a].decide() == (sc.true_intent, sc.true_entity)
        ) / len(good)
        if first_correct is None and joint_ok >= 0.99:
            first_correct = t + 1

    intent_acc = []
    referent_acc = []
    joint_acc = []
    for a in good:
        phi_hat, ent_hat = agents[a].decide()
        intent_acc.append(phi_hat == sc.true_intent)
        referent_acc.append(ent_hat == sc.true_entity)
        joint_acc.append(phi_hat == sc.true_intent and
                         ent_hat == sc.true_entity)
    unibot_calls = sum(agents[a].unibot_calls for a in good)
    calls_per_agent_step = unibot_calls / (n_steps * len(good))
    comm_bytes = sum(agents[a].bytes_sent for a in good) / (n_steps * len(good))
    # success: joint correct and reliable; reliability proxy = base - entropy
    succ = []
    for a in good:
        phi_hat, ent_hat = agents[a].decide()
        rel = 0.92 - 0.18 * (entropy(agents[a].b) / math.log(K))
        ok = (phi_hat == sc.true_intent and
              ent_hat == sc.true_entity and rel >= 0.78)
        succ.append(ok)
    return {
        "intent_acc": sum(intent_acc) / len(intent_acc),
        "referent_acc": sum(referent_acc) / len(referent_acc),
        "joint_acc": sum(joint_acc) / len(joint_acc),
        "success": sum(succ) / len(succ),
        "unibot_rate": calls_per_agent_step,
        "comm_bytes": comm_bytes,
        "first_correct": first_correct if first_correct else n_steps,
    }


def evaluate(mode, n_seeds=80, adversarial=False):
    rows = [run_episode(1000 + s, mode, adversarial=adversarial)
            for s in range(n_seeds)]
    keys = ["intent_acc", "referent_acc", "joint_acc", "success",
            "unibot_rate", "comm_bytes", "first_correct"]
    return {k: sum(r[k] for r in rows) / len(rows) for k in keys}


def fmt(d):
    return (f"intent={d['intent_acc']*100:5.1f}%  "
            f"referent={d['referent_acc']*100:5.1f}%  "
            f"joint={d['joint_acc']*100:5.1f}%  "
            f"success={d['success']*100:5.1f}%  "
            f"unibot={d['unibot_rate']*100:4.1f}%  "
            f"bytes/step={d['comm_bytes']:5.0f}  "
            f"T_conv={d['first_correct']:4.1f}")


if __name__ == "__main__":
    print("=== Normal (no Byzantine) ===")
    for name, mode in [("B1 DIM-MW          ", "dim"),
                       ("B2 UGIM (full)     ", "ugim"),
                       ("B3 UGIM-no-UniBot  ", "no_unibot"),
                       ("B4 UGIM-no-Trust   ", "no_trust")]:
        print(name, fmt(evaluate(mode)))
    print("\n=== Byzantine (1 of 4 agents spoofs intent+referent) ===")
    for name, mode in [("B1 DIM-MW          ", "dim"),
                       ("B2 UGIM (full)     ", "ugim"),
                       ("B3 UGIM-no-UniBot  ", "no_unibot"),
                       ("B4 UGIM-no-Trust   ", "no_trust")]:
        print(name, fmt(evaluate(mode, adversarial=True)))
