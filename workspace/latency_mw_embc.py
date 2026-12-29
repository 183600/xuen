from __future__ import annotations

"""Latency-aware middleware for dual-arm emotional robot control (preliminary simulation).

Inspiration: middleware + communication latency.
The module implements:
  1. Envelope contract with capture/send timestamps, sequence, epoch, TTL.
  2. DelayChannel with jitter, bursts and out-of-order delivery.
  3. TimeAwareMiddleware: stale rejection, sequence fencing, age accounting.
  4. LatencyCompensator: predictive state alignment + adaptive speed cap.
  5. LatencyAwareInteractor: confidence decay / risk inflation under stale affect.
  6. A synthetic dual-arm waypoint benchmark comparing four middleware schemes.
"""

import heapq
import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


# ----------------------------------------------------------------------------
# Envelope and transport
# ----------------------------------------------------------------------------

@dataclass
class Envelope:
    stream: str                    # state / target / affect / command
    payload: Any
    t_cap: float                   # capture timestamp (sender clock)
    t_send: float
    seq: int
    epoch: int = 0
    ttl: float = 0.5               # validity horizon in seconds
    urgency: float = 0.5


class LatencyProfile:
    def __init__(self, base: float, jitter: float, burst_prob: float = 0.0,
                 burst: float = 0.0):
        self.base = base
        self.jitter = jitter
        self.burst_prob = burst_prob
        self.burst = burst

    def sample(self, rng: random.Random) -> float:
        d = self.base + rng.uniform(-self.jitter, self.jitter)
        if self.burst_prob > 0 and rng.random() < self.burst_prob:
            d += self.burst * rng.uniform(0.6, 1.0)
        return max(0.0, d)


class DelayChannel:
    """FIFO-by-delivery channel with jitter/burst; capture order can invert."""

    def __init__(self, profile: LatencyProfile, seed: int):
        self.profile = profile
        self.rng = random.Random(seed)
        self.heap: List[Tuple[float, int, Envelope]] = []
        self.counter = 0
        self.delays: List[float] = []

    def send(self, env: Envelope, d: Optional[float] = None) -> float:
        if d is None:
            d = self.profile.sample(self.rng)
        self.delays.append(d)
        self.counter += 1
        heapq.heappush(self.heap, (env.t_send + d, self.counter, env))
        return d

    def due(self, t_now: float) -> List[Envelope]:
        out = []
        while self.heap and self.heap[0][0] <= t_now:
            out.append(heapq.heappop(self.heap)[2])
        return out

    def mean_delay(self, window: int = 50) -> float:
        if not self.delays:
            return self.profile.base
        return float(np.mean(self.delays[-window:]))


# ----------------------------------------------------------------------------
# Middleware
# ----------------------------------------------------------------------------

class TimeAwareMiddleware:
    def __init__(self, use_ttl: bool = True, use_seq: bool = True,
                 use_epoch: bool = True, max_age: float = 1.0):
        self.use_ttl = use_ttl
        self.use_seq = use_seq
        self.use_epoch = use_epoch
        self.max_age = max_age
        self.latest: Dict[str, Envelope] = {}
        self.last_seq: Dict[str, int] = {}
        self.last_epoch: Dict[str, int] = {}
        self.stats = {"accepted": 0, "stale": 0, "reordered": 0,
                      "epoch_rejected": 0}

    def age(self, stream: str, t_now: float) -> float:
        env = self.latest.get(stream)
        return float("inf") if env is None else max(0.0, t_now - env.t_cap)

    def ingest(self, env: Envelope, t_now: float) -> bool:
        age = max(0.0, t_now - env.t_cap)
        if self.use_ttl and (age > env.ttl or age > self.max_age):
            self.stats["stale"] += 1
            return False
        if self.use_seq and env.seq <= self.last_seq.get(env.stream, -1):
            self.stats["reordered"] += 1
            return False
        if self.use_epoch and env.stream in ("target", "plan"):
            if env.epoch < self.last_epoch.get(env.stream, -1):
                self.stats["epoch_rejected"] += 1
                return False
        self.last_seq[env.stream] = env.seq
        self.last_epoch[env.stream] = max(
            self.last_epoch.get(env.stream, -1), env.epoch)
        self.latest[env.stream] = env
        self.stats["accepted"] += 1
        return True


# ----------------------------------------------------------------------------
# Latency-aware controller and interaction
# ----------------------------------------------------------------------------

class LatencyCompensator:
    def __init__(self, kp: float = 9.0, kd: float = 4.5,
                 a_max: float = 4.5, v_base: float = 1.25,
                 predict: bool = True, adaptive_speed: bool = True,
                 prediction_damping: float = 0.9):
        self.kp = kp
        self.kd = kd
        self.a_max = a_max
        self.v_base = v_base
        self.predict = predict
        self.adaptive_speed = adaptive_speed
        self.prediction_damping = prediction_damping

    def speed_cap(self, latency: float, affect_label: str) -> float:
        aff = {"calm": 1.0, "anxious": 0.7, "excited": 1.1, "fatigued": 0.85}
        cap = self.v_base * aff.get(affect_label, 1.0)
        if self.adaptive_speed:
            cap /= (1.0 + 2.0 * max(0.0, latency))
            cap = max(0.35, cap)
        return cap

    def command(self, target: np.ndarray, obs_pos: np.ndarray,
                obs_vel: np.ndarray, age: float, cmd_delay: float,
                affect_label: str = "calm") -> np.ndarray:
        latency = max(0.0, age) + max(0.0, cmd_delay)
        if self.predict:
            horizon = latency * self.prediction_damping
            pos_ref = obs_pos + obs_vel * horizon
            vel_ref = obs_vel
        else:
            pos_ref = obs_pos
            vel_ref = obs_vel
        a = self.kp * (target - pos_ref) - self.kd * vel_ref
        n = float(np.linalg.norm(a))
        if n > self.a_max:
            a = a * (self.a_max / n)
        cap = self.speed_cap(latency, affect_label)
        if float(np.linalg.norm(vel_ref)) > cap:
            a -= 1.5 * self.kd * (vel_ref - vel_ref * (cap / np.linalg.norm(vel_ref)))
        return a


class LatencyAwareInteractor:
    """Proactive ACT/ASK/WAIT/DEFER with latency-decayed evidence."""

    def __init__(self, eps_safe: float = 0.6, conf_min: float = 0.35,
                 tau_age: float = 0.15, lambda_risk: float = 2.0,
                 lambda_cost: float = 0.2):
        self.eps_safe = eps_safe
        self.conf_min = conf_min
        self.tau_age = tau_age
        self.lambda_risk = lambda_risk
        self.lambda_cost = lambda_cost

    def utility(self, kind: str, conf: float, risk: float,
                affect_label: str, burden: float) -> float:
        if kind == "ACT":
            gain = conf * (1.0 - risk)
            cost = risk * self.lambda_risk
        elif kind == "ASK":
            gain = (1.0 - conf) * (0.6 + 0.4 * risk)
            cost = burden * self.lambda_cost * 2.0 + risk * self.lambda_risk * 0.2
        elif kind == "WAIT":
            gain = 0.05 * (1.0 - risk)
            cost = 0.05
        else:
            gain = 0.5 * risk
            cost = 0.2
        if affect_label in ("anxious", "excited") and kind == "ASK":
            cost *= 0.5
        return float(gain - cost)

    def decide(self, confidence_obs: float, risk_obs: float, age: float,
               affect_label: str, latency_aware: bool = True,
               reliability: float = 0.8) -> str:
        if latency_aware:
            decay = math.exp(-max(0.0, age) / self.tau_age)
            conf = float(np.clip(confidence_obs * decay, 0.0, 1.0))
            risk = float(np.clip(
                risk_obs + 0.35 * (1.0 - decay), 0.0, 1.0))
        else:
            conf, risk = confidence_obs, risk_obs
        candidates = []
        for kind in ("ACT", "ASK", "WAIT", "DEFER"):
            if kind == "ACT" and (risk > self.eps_safe
                                  or conf < self.conf_min
                                  or reliability < 0.5):
                continue
            u = self.utility(kind, conf, risk, affect_label,
                             burden=max(0.1, 1.0 - conf))
            candidates.append((kind, u))
        best = max(candidates, key=lambda x: x[1])[0]
        if best != "ACT" and best != "ASK":
            # Without enough evidence/value, staying passive is safe.
            best = "WAIT" if best != "DEFER" else "DEFER"
        return best


# ----------------------------------------------------------------------------
# Synthetic dual-arm waypoint benchmark
# ----------------------------------------------------------------------------

@dataclass
class Scheme:
    name: str
    sync: bool = False
    use_ttl: bool = True
    use_seq: bool = True
    use_epoch: bool = True
    predict: bool = False
    adaptive_speed: bool = False


SCHEMES = [
    Scheme("B1_sync_blocking", sync=True, use_ttl=False, use_seq=False,
           use_epoch=False, predict=False, adaptive_speed=False),
    Scheme("B2_async_naive", use_ttl=False, use_seq=False, use_epoch=False,
           predict=False, adaptive_speed=False),
    Scheme("B3_mw_contract", use_ttl=True, use_seq=True, use_epoch=True,
           predict=False, adaptive_speed=False),
    Scheme("B4_mw_full", use_ttl=True, use_seq=True, use_epoch=True,
           predict=True, adaptive_speed=True),
]

WAYPOINTS = [np.array([0.6, 0.0]), np.array([0.6, 0.4]),
             np.array([1.2, 0.4]), np.array([1.8, 0.0])]
WALL_X = 1.9
REACH_EPS = 0.075


def run_episode(scheme: Scheme, seed: int, affect_label: str = "calm",
                t_end: float = 8.0) -> Dict[str, float]:
    rng = random.Random(seed)
    dt = 0.02
    n_steps = int(t_end / dt)

    sensor_prof = LatencyProfile(0.045, 0.02, 0.015, 0.18)
    target_prof = LatencyProfile(0.08, 0.03, 0.01, 0.12)
    cmd_prof = LatencyProfile(0.045, 0.02, 0.015, 0.16)
    credit_prof = LatencyProfile(0.06, 0.02)

    sensor_ch = DelayChannel(sensor_prof, seed + 11)
    target_ch = DelayChannel(target_prof, seed + 23)
    cmd_ch = DelayChannel(cmd_prof, seed + 37)

    mw = TimeAwareMiddleware(
        use_ttl=scheme.use_ttl, use_seq=scheme.use_seq,
        use_epoch=scheme.use_epoch) if not scheme.sync else None
    # Even the naive scheme needs a container; use flags to disable filtering.
    mw = TimeAwareMiddleware(
        use_ttl=scheme.use_ttl, use_seq=scheme.use_seq,
        use_epoch=scheme.use_epoch)
    ctrl = LatencyCompensator(predict=scheme.predict,
                              adaptive_speed=scheme.adaptive_speed)
    inter = LatencyAwareInteractor()

    pos = np.zeros(2)
    vel = np.zeros(2)
    prev_a = np.zeros(2)
    target_idx = 0
    target_seq = 0
    target_epoch = 0
    sensor_seq = 0
    cmd_seq = 0
    last_cmd = np.zeros(2)
    last_cmd_time = -1e9
    sync_counter = 0

    metrics = {
        "rmse": [], "success": 0.0, "collision_steps": 0,
        "speed_violation_steps": 0, "stale_cmd": 0, "age_sum": 0.0,
        "age_n": 0, "deadline_miss": 0, "total_steps": n_steps,
        "interaction_unsafe": 0, "interaction_n": 0, "finish_time": t_end,
        "max_latency": 0.0,
    }
    finished = False

    # Initial target publication at t=0.
    target_env = Envelope("target", WAYPOINTS[0].copy(), 0.0, 0.0,
                          seq=target_seq, epoch=target_epoch, ttl=0.5)
    target_ch.send(target_env, d=target_prof.sample(rng))

    for k in range(n_steps):
        t = k * dt

        # --- publish sensor state ---
        sens_env = Envelope("state", (pos.copy(), vel.copy()), t, t,
                            seq=sensor_seq, epoch=0, ttl=0.25)
        sensor_seq += 1
        d = sensor_ch.send(sens_env)

        # --- deliver channels into middleware ---
        for env in sensor_ch.due(t):
            mw.ingest(env, t)
        for env in target_ch.due(t):
            mw.ingest(env, t)
        for env in cmd_ch.due(t):
            if scheme.sync:
                # Blocking scheme still applies commands as they arrive,
                # but has no TTL/seq/epoch protection and no prediction.
                mw.latest["command"] = env
                mw.last_seq["command"] = env.seq
            else:
                mw.ingest(env, t)
        for env in credit_prof_ch_due(credit_prof, t):
            pass

        # --- control update ---
        control_period = 5 if scheme.sync else 1
        should_update = (k % control_period == 0)
        if should_update:
            st = mw.latest.get("state")
            tg = mw.latest.get("target")
            if st is not None:
                pos_obs, vel_obs = st.payload
                age = mw.age("state", t)
                target = tg.payload if tg is not None else WAYPOINTS[0]
                cmd_delay_est = cmd_ch.mean_delay()
                if scheme.predict:
                    a = ctrl.command(target, pos_obs, vel_obs, age,
                                     cmd_delay_est, affect_label)
                else:
                    a = ctrl.command(target, pos_obs, vel_obs, 0.0, 0.0,
                                     affect_label)
                # Proactive interaction gate (simplified): if confidence
                # proxy = 1 - age/tau, a stale controller may prefer WAIT.
                conf_proxy = float(np.clip(1.0 - age / 0.25, 0.0, 1.0))
                decision = inter.decide(conf_proxy, 0.2, age,
                                        affect_label, latency_aware=scheme.predict)
                metrics["interaction_n"] += 1
                if decision == "ACT" and age > 0.25:
                    metrics["interaction_unsafe"] += 1
                if decision == "WAIT" and scheme.predict:
                    a = np.zeros(2)
                cmd_env = Envelope("command", a, t, t, seq=cmd_seq,
                                   epoch=target_epoch, ttl=0.18)
                cmd_seq += 1
                cmd_ch.send(cmd_env)
                metrics["deadline_miss"] += int(age > 0.2)
                metrics["age_sum"] += age
                metrics["age_n"] += 1
                metrics["max_latency"] = max(metrics["max_latency"], age + d)

        # --- actuator applies latest valid command ---
        cm = mw.latest.get("command")
        if cm is not None:
            cmd_age = t - cm.t_cap
            if scheme.use_ttl and cmd_age > cm.ttl:
                metrics["stale_cmd"] += 1
                a = np.zeros(2)
            else:
                a = cm.payload
                if scheme.use_seq and cm.seq < mw.last_seq.get("command", -1):
                    a = np.zeros(2)
        else:
            a = np.zeros(2)
        # safety accel clip
        n = float(np.linalg.norm(a))
        if n > 4.5:
            a = a * (4.5 / n)
        vel = vel + a * dt
        # hard speed clamp (emergency limiter)
        vmax_hard = 1.6 * (0.7 if affect_label == "anxious" else 1.0)
        if float(np.linalg.norm(vel)) > vmax_hard:
            vel = vel * (vmax_hard / np.linalg.norm(vel))
        pos = pos + vel * dt
        prev_a = a

        # --- true target progress ---
        target = WAYPOINTS[target_idx]
        err = pos - target
        metrics["rmse"].append(float(np.linalg.norm(err)))
        if float(np.linalg.norm(pos)) > 1e3:
            break
        if np.linalg.norm(err) < REACH_EPS:
            if target_idx < len(WAYPOINTS) - 1:
                target_idx += 1
                target_seq += 1
                target_epoch += 1
                env = Envelope("target", WAYPOINTS[target_idx].copy(), t, t,
                               seq=target_seq, epoch=target_epoch, ttl=0.5)
                target_ch.send(env)
            else:
                finished = True
                metrics["finish_time"] = t
                metrics["success"] = 1.0

        # --- safety statistics ---
        if pos[0] > WALL_X:
            metrics["collision_steps"] += 1
        if float(np.linalg.norm(vel)) > 1.35:
            metrics["speed_violation_steps"] += 1

    metrics["rmse_mean"] = float(np.mean(metrics["rmse"])) if metrics["rmse"] else 0.0
    metrics["collision"] = float(metrics["collision_steps"] > 0)
    metrics["mean_age"] = (metrics["age_sum"] / metrics["age_n"]
                           if metrics["age_n"] else 0.0)
    metrics["stale_rate"] = (metrics["stale_cmd"] / max(1, n_steps))
    metrics["deadline_miss_rate"] = (
        metrics["deadline_miss"] / max(1, metrics["age_n"]))
    return metrics


def credit_prof_ch_due(profile: LatencyProfile, t: float) -> List[Envelope]:
    # Placeholder to keep the main loop explicit; affect channel is exercised
    # in the interaction benchmark below.
    return []


def run_benchmark(n_seeds: int = 12) -> Dict[str, Dict[str, float]]:
    results: Dict[str, Dict[str, float]] = {}
    for scheme in SCHEMES:
        rows = []
        for s in range(n_seeds):
            rows.append(run_episode(scheme, seed=1000 + s))
        results[scheme.name] = {
            "success": float(np.mean([r["success"] for r in rows])),
            "rmse": float(np.mean([r["rmse_mean"] for r in rows])),
            "collision_rate": float(np.mean([r["collision"] for r in rows])),
            "speed_viol_rate": float(np.mean([r["speed_violation_steps"] /
                                               r["total_steps"] for r in rows])),
            "stale_rate": float(np.mean([r["stale_rate"] for r in rows])),
            "deadline_miss": float(np.mean([r["deadline_miss_rate"] for r in rows])),
            "mean_finish": float(np.mean([r["finish_time"] for r in rows])),
        }
    return results


def run_interaction_benchmark(n_trials: int = 4000,
                              seed: int = 7) -> Dict[str, Dict[str, float]]:
    rng = random.Random(seed)
    inter = LatencyAwareInteractor()
    profiles = {
        "low_delay": LatencyProfile(0.04, 0.02),
        "high_delay": LatencyProfile(0.22, 0.08, 0.05, 0.25),
    }
    out = {}
    for label, prof in profiles.items():
        stats = {"naive": {"unsafe_act": 0, "acts": 0, "asks": 0, "n": 0},
                 "aware": {"unsafe_act": 0, "acts": 0, "asks": 0, "n": 0}}
        for _ in range(n_trials):
            conf_cap = rng.uniform(0.2, 0.95)
            risk_cap = rng.uniform(0.05, 0.9)
            affect = rng.choice(["calm", "anxious", "excited", "fatigued"])
            age = prof.sample(rng)
            # truth drifts while evidence is in flight
            conf_now = float(np.clip(conf_cap - 0.25 * age, 0.0, 1.0))
            risk_now = float(np.clip(risk_cap + 0.35 * age, 0.0, 1.0))
            unsafe = (risk_now > inter.eps_safe) or (conf_now < inter.conf_min)
            for mode, aware in (("naive", False), ("aware", True)):
                act = inter.decide(conf_cap, risk_cap, age, affect,
                                   latency_aware=aware,
                                   reliability=0.8)
                st = stats[mode]
                st["n"] += 1
                if act == "ACT":
                    st["acts"] += 1
                    if unsafe:
                        st["unsafe_act"] += 1
                elif act == "ASK":
                    st["asks"] += 1
        for mode, st in stats.items():
            n = max(1, st["n"])
            out.setdefault(label, {})[f"{mode}_unsafe_act_rate"] = (
                st["unsafe_act"] / n)
            out[label][f"{mode}_act_rate"] = st["acts"] / n
            out[label][f"{mode}_ask_rate"] = st["asks"] / n
    return out


def main() -> None:
    bench = run_benchmark(n_seeds=12)
    print("=== Dual-arm delayed waypoint benchmark (12 seeds) ===")
    print(f"{'scheme':<20}{'succ':>7}{'RMSE':>8}{'coll':>7}"
          f"{'v_viol':>8}{'stale':>8}{'dl_miss':>9}{'t_fin':>8}")
    for name, r in bench.items():
        print(f"{name:<20}{r['success']:>7.2f}{r['rmse']:>8.3f}"
              f"{r['collision_rate']:>7.2f}{r['speed_viol_rate']:>8.3f}"
              f"{r['stale_rate']:>8.3f}{r['deadline_miss']:>9.3f}"
              f"{r['mean_finish']:>8.2f}")

    inter = run_interaction_benchmark()
    print("\n=== Latency-aware proactive interaction (4000 trials) ===")
    for label, vals in inter.items():
        print(label, {k: round(v, 3) for k, v in vals.items()})


if __name__ == "__main__":
    main()
