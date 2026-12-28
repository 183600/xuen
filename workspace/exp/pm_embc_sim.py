from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List
import numpy as np


@dataclass(frozen=True)
class Config:
    name: str
    health_derate: bool = False
    rul_predict: bool = False
    simplex: bool = False
    skill_cache: bool = False
    threshold_maint: bool = False


class HealthMonitor:
    """MCSA-like observer: sliding-window spectral energy + exponential health + slope RUL."""
    def __init__(self, n_dof: int = 2, fs: float = 100.0, win: int = 64,
                 f_fault: float = 23.0, band: float = 2.0):
        self.n_dof = n_dof
        self.fs = fs
        self.win = win
        self.f_fault = f_fault
        self.band = band
        self.buf = np.zeros((win, n_dof))
        self.ptr = 0
        self.full = False
        self.health = 1.0
        self.fault_idx = 0.0
        self.residual = 0.0
        self.rul = np.inf
        self.hist_h: List[float] = []
        self.freqs = np.fft.rfftfreq(win, d=1.0 / fs)

    def reset(self) -> None:
        self.buf[:] = 0.0
        self.ptr = 0
        self.full = False
        self.health = 1.0
        self.fault_idx = 0.0
        self.residual = 0.0
        self.rul = np.inf
        self.hist_h = []

    def update(self, i_meas: np.ndarray, i_twin: np.ndarray) -> None:
        self.buf[self.ptr] = i_meas
        self.ptr = (self.ptr + 1) % self.win
        self.full = self.full or self.ptr == 0
        self.residual = float(np.mean(np.abs(i_meas - i_twin)))
        if not self.full:
            return
        spec = np.abs(np.fft.rfft(self.buf * np.hanning(self.win)[:, None], axis=0)) ** 2
        band_mask = np.abs(self.freqs - self.f_fault) <= self.band
        band_e = np.sum(spec[band_mask], axis=0)
        dc_mask = self.freqs <= 5.0
        ref_e = np.sum(spec[dc_mask], axis=0) + 1e-6
        self.fault_idx = float(np.mean(band_e / ref_e))
        raw_h = float(np.exp(-0.9 * self.fault_idx))
        self.health = 0.86 * self.health + 0.14 * raw_h
        self.hist_h.append(self.health)
        if len(self.hist_h) >= 25:
            idx = np.arange(25)
            slope = float(np.polyfit(idx, self.hist_h[-25:], 1)[0])
            if slope < -1e-4:
                self.rul = max(0.0, (self.health - 0.25) / (-slope))
            else:
                self.rul = np.inf


class Sim:
    def __init__(self, seed: int = 0, T: int = 1500, dt: float = 0.01):
        self.rng = np.random.default_rng(seed)
        self.T = T
        self.dt = dt
        self.kt = 1.0
        self.q_lim = 1.55
        self.i_hard = 5.0
        self.q = np.zeros(2)
        self.qd = np.zeros(2)
        self.d = 0.0
        self.fault_onset = int(self.rng.integers(120, 360))
        self.rate = float(self.rng.uniform(0.0038, 0.0052))
        self.base_load = float(self.rng.uniform(0.25, 0.45))

    def reference(self, t: int) -> tuple[np.ndarray, np.ndarray]:
        w = 2 * np.pi * 0.20
        phase = np.pi * (t // 250) / 2.0
        q_ref = np.array([1.05 * np.sin(w * t), 0.85 * np.sin(w * t + phase)])
        qd_ref = np.array([1.05 * w * np.cos(w * t), 0.85 * w * np.cos(w * t + phase)])
        return np.clip(q_ref, -self.q_lim * 0.9, self.q_lim * 0.9), qd_ref

    def advance(self, i_cmd: np.ndarray, t: int) -> tuple[np.ndarray, np.ndarray]:
        load = self.base_load + 1.1 * self.d + 0.6 * self.d * self.qd
        i_actual = np.clip(i_cmd, -self.i_hard, self.i_hard)
        qdd = self.kt * i_actual - 2.0 * self.qd - load
        self.qd = self.qd + qdd * self.dt
        self.q = self.q + self.qd * self.dt
        fault_sig = 0.85 * self.d * np.sin(2 * np.pi * 23.0 * t * self.dt + np.array([0.0, 0.7]))
        i_meas = i_actual + fault_sig + self.rng.normal(0, 0.035, size=2)
        duty = float(np.mean(np.abs(i_actual)) / self.i_hard)
        if t >= self.fault_onset:
            self.d += self.rate * (0.30 + 1.40 * duty) * self.dt * 100.0
        return i_meas, i_actual


def run_episode(cfg: Config, seed: int, healthy: bool = False, T: int = 1500,
                dt: float = 0.01) -> Dict[str, float]:
    sim = Sim(seed=seed, T=T, dt=dt)
    if healthy:
        sim.rate = 0.0
    hm = HealthMonitor()
    failed = False
    maint_events = 0
    maint_cooldown = 0
    first_alarm = None
    first_fault_t = sim.fault_onset
    constraint_viol = 0
    latency_vals: List[float] = []
    fallback_steps = 0
    energy = 0.0
    track_err_sum = 0.0
    task_steps = 0
    task_ok = 0
    budget_ms = 50.0
    kp, kd = 45.0, 6.0
    for t in range(T):
        if failed:
            break
        q_ref, qd_ref = sim.reference(t)
        # ---- deployment latency model ----
        if t % 75 == 0:
            if cfg.skill_cache:
                hit = sim.rng.random() < 0.985
                lat = (5.0 + sim.rng.uniform(0, 2.0)) if hit else (22.0 + sim.rng.uniform(0, 8.0))
            else:
                lat = 180.0 + sim.rng.uniform(0, 120.0)
        else:
            lat = 1.5 + sim.rng.uniform(0, 1.0)
        latency_vals.append(lat)
        stale = lat > budget_ms
        if stale and cfg.simplex:
            fallback_steps += 1
            q_ref_safe = 0.9 * sim.q
            qd_ref_safe = np.zeros(2)
        else:
            q_ref_safe, qd_ref_safe = q_ref, qd_ref

        # ---- health-conditioned derating ----
        if cfg.health_derate:
            i_cap = sim.i_hard * (0.52 + 0.48 * np.clip(hm.health, 0.0, 1.0))
            q_ref_safe = 0.92 * q_ref_safe + 0.08 * sim.q
            qd_ref_safe = 0.92 * qd_ref_safe
        else:
            i_cap = sim.i_hard
        i_cmd = kp * (q_ref_safe - sim.q) + kd * (qd_ref_safe - sim.qd) + sim.base_load
        i_cmd = np.clip(i_cmd, -i_cap, i_cap)

        # ---- plant step + observer update ----
        i_meas, i_actual = sim.advance(i_cmd, t)
        hm.update(i_meas, i_actual)
        if maint_cooldown > 0:
            maint_cooldown -= 1

        # ---- maintenance decision ----
        alarm = False
        if cfg.rul_predict and hm.full:
            rul_low = np.isfinite(hm.rul) and hm.rul < 120.0
            h_low = hm.health < 0.45
            alarm = (rul_low or h_low) and hm.fault_idx > 0.01
        elif cfg.threshold_maint and hm.full:
            alarm = hm.fault_idx > 0.10
        if alarm and maint_cooldown == 0:
            if first_alarm is None:
                first_alarm = t
            maint_events += 1
            maint_cooldown = 250
            sim.d = 0.0
            sim.fault_onset = t + int(sim.rng.integers(300, 600))
            hm.reset()

        if sim.d >= 1.0:
            failed = True
            break

        err = float(np.linalg.norm(q_ref - sim.q))
        track_err_sum += err
        if abs(sim.q).max() > 1.45 or np.abs(i_actual).max() > 4.9:
            constraint_viol += 1
        energy += float(np.sum(i_actual ** 2) * dt)
        if t % 250 == 0:
            task_steps += 1
            task_ok += int(err < 0.35)
        if stale and not cfg.simplex:
            constraint_viol += 1

    lat = np.asarray(latency_vals)
    p99 = float(np.percentile(lat, 99)) if len(lat) else 0.0
    sla_viol = float(np.mean(lat > budget_ms)) if len(lat) else 0.0
    first_alarm = first_alarm if first_alarm is not None else -1
    detection_latency = max(0, first_alarm - first_fault_t) if first_alarm >= 0 else T
    return {
        "failed": float(failed),
        "maint_events": float(maint_events),
        "first_alarm": float(first_alarm),
        "detection_latency": float(detection_latency),
        "constraint_viol_rate": constraint_viol / max(1, t + 1),
        "mean_track_err": track_err_sum / max(1, t + 1),
        "task_success": task_ok / max(1, task_steps),
        "energy": energy,
        "p99_latency_ms": p99,
        "sla_viol_rate": sla_viol,
        "fallback_rate": fallback_steps / max(1, T),
        "false_alarm": float(first_alarm >= 0),
    }


def evaluate(cfg: Config, n_episodes: int = 120, seed0: int = 1000) -> Dict[str, float]:
    rs = [run_episode(cfg, seed=seed0 + k) for k in range(n_episodes)]
    hs = [run_episode(cfg, seed=seed0 + 5000 + k, healthy=True)
          for k in range(max(20, n_episodes // 3))]
    keys = rs[0].keys()
    out = {k: float(np.mean([r[k] for r in rs])) for k in keys}
    out["false_alarm_rate"] = float(np.mean([h["false_alarm"] for h in hs]))
    return out


if __name__ == "__main__":
    cfgs = [
        Config("B0 LLM-EMBC 2.0"),
        Config("B1 阈值维护", threshold_maint=True, simplex=True),
        Config("A1 无健康降额", rul_predict=True, simplex=True, skill_cache=True, health_derate=False),
        Config("A2 无RUL预测", health_derate=True, simplex=True, skill_cache=True, threshold_maint=True),
        Config("A3 无Simplex", rul_predict=True, simplex=False, skill_cache=True, health_derate=True),
        Config("A4 无技能缓存", rul_predict=True, simplex=True, skill_cache=False, health_derate=True),
        Config("Ours LLM-EMBC 3.0", rul_predict=True, simplex=True, skill_cache=True, health_derate=True),
    ]
    cols = ["failed", "maint_events", "detection_latency", "constraint_viol_rate",
            "false_alarm_rate", "task_success", "energy", "p99_latency_ms",
            "sla_viol_rate", "fallback_rate"]
    print(f"{'方法':<20}" + "".join(f"{c:>18}" for c in cols))
    for c in cfgs:
        r = evaluate(c)
        print(f"{c.name:<20}" + "".join(f"{r[k]:>18.4f}" for k in cols))
