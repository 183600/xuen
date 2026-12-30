#!/usr/bin/env python3
"""THERM-ERIM: Thermal-aware Embedded Reliability Management
承接 SC-GAM-CCG / ERIM-EMBC，加入嵌入式实时约束 + 热管理（RC 热模型 + 热致失效率 + DVFS）
零第三方依赖，运行 python therm_erim.py 验证。
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ----------------------------- 配置 -----------------------------
T_AMB = 25.0          # 环境温度 (C)
T_MAX = 85.0          # 硬结温上限 (C)
T_SOFT = 70.0         # 软阈值：超过后降频/卸载
DT = 0.2              # 热模型积分子步长 (s)
K_B = 8.617e-5        # eV/K
EA = 0.14             # 热激活能 (eV)
T_REF_K = 298.15      # 参考温度 25C
FREQS = (0.6, 0.8, 1.0)
P_IDLE = 1.0          # W
P_DYN = 12.0          # W @ f=1
Q0 = 0.012            # 基础量化/采样误差


@dataclass
class Task:
    tid: int
    work: float       # 基准计算量 (s @ f=1)
    deadline: float   # 相对到达的截止期 (s)
    weight: float     # 优先级权重
    pose_key: int     # 姿态记忆查询键


@dataclass
class MemoryBlock:
    key: int
    confidence: float
    hits: int = 0


@dataclass
class Node:
    node_id: str
    base_rel: float          # 基础单任务可靠率
    r_th: float              # 热阻 C/W
    c_th: float              # 热容 J/C
    T: float = T_AMB
    R_est: float = 0.9       # 经验可靠率 EMA
    attempts: int = 0
    isolated: bool = False
    lam: float = 0.0         # 热-可靠拉格朗日乘子
    peak_T: float = T_AMB
    memories: Dict[int, MemoryBlock] = field(default_factory=dict)
    mem_capacity: int = 8
    failures: List[str] = field(default_factory=list)

    def power(self, f: float) -> float:
        return P_IDLE + P_DYN * (f ** 3)

    def predict_temperature(self, f: float, duration: float) -> float:
        P = self.power(f)
        n = max(1, int(math.ceil(duration / DT)))
        dt = duration / n
        T = self.T
        for _ in range(n):
            T += dt / self.c_th * (P - (T - T_AMB) / self.r_th)
        return T

    def apply_temperature(self, T_new: float) -> None:
        self.T = max(T_AMB, T_new)
        self.peak_T = max(self.peak_T, self.T)

    def thermal_derate(self) -> float:
        Tk = max(1.0, self.T + 273.15)
        return math.exp(-EA / K_B * (1.0 / T_REF_K - 1.0 / Tk))

    def effective_reliability(self) -> float:
        return max(1e-6, self.R_est * self.thermal_derate())

    def reliability_after(self, T: float) -> float:
        Tk = max(1.0, T + 273.15)
        derate = math.exp(-EA / K_B * (1.0 / T_REF_K - 1.0 / Tk))
        return max(1e-6, self.R_est * derate)

    def query_pose(self, key: int) -> Tuple[float, bool]:
        if key in self.memories:
            blk = self.memories[key]
            blk.hits += 1
            self.memories[key].confidence = min(1.0, blk.confidence + 0.01)
            return blk.confidence, True
        # 邻近键融合（简化 GAM）
        nearby = [b for k, b in self.memories.items() if abs(k - key) <= 2]
        if nearby:
            conf = sum(b.confidence for b in nearby) / len(nearby) * 0.9
            return conf, True
        return 0.0, False

    def write_memory(self, key: int, conf: float) -> None:
        if key in self.memories:
            self.memories[key].confidence = min(1.0, 0.7 * self.memories[key].confidence + 0.3 * conf)
        else:
            if len(self.memories) >= self.mem_capacity:
                victim = min(self.memories.items(), key=lambda kv: kv[1].confidence)
                del self.memories[victim[0]]
            self.memories[key] = MemoryBlock(key, conf)


@dataclass
class Metrics:
    completed: int = 0
    failed: int = 0
    deadline_misses: int = 0
    thermal_violations: int = 0
    retries: int = 0
    energy: float = 0.0
    pose_err_sum: float = 0.0
    pose_n: int = 0
    mem_hits: int = 0
    mem_queries: int = 0
    isolated_steps: int = 0
    steps: int = 0
    max_T: float = T_AMB


class Simulator:
    def __init__(self, mode: str, seed: int = 0):
        assert mode in ("b1_scgam", "b2_throttle", "b3_therm")
        self.mode = mode
        self.rng = random.Random(seed)
        self.nodes = [
            Node("N0", base_rel=0.95, r_th=6.0, c_th=10.0),
            Node("N1", base_rel=0.90, r_th=4.5, c_th=12.0),
            Node("N2", base_rel=0.84, r_th=3.0, c_th=16.0),
        ]
        self.target_rel = 0.85
        self.tau = self.target_rel
        self.m = Metrics()

    # ---------- 共享水平线 ----------
    def update_threshold(self) -> float:
        vals = []
        for n in self.nodes:
            if self.mode == "b3_therm":
                vals.append(n.effective_reliability())
            elif self.mode == "b2_throttle":
                vals.append(n.R_est * (0.92 if n.T > T_SOFT else 1.0))
            else:
                vals.append(n.R_est)
        log_prod = sum(math.log(max(1e-9, v)) for v in vals)
        self.tau = math.exp(log_prod / len(vals))
        for n in self.nodes:
            eff = n.effective_reliability() if self.mode == "b3_therm" else n.R_est
            n.isolated = n.attempts > 0 and eff < self.tau - 0.03
            if n.isolated and self.mode == "b3_therm":
                # 隔离节点仍输出低带宽 FMEA 诊断（共享池逆向贡献）
                if not n.failures:
                    n.failures.append("thermal/latency suspects")
            elif not n.isolated:
                pass
        return self.tau

    def _freq_candidates(self, node: Node) -> Tuple[float, ...]:
        if self.mode == "b1_scgam":
            return (1.0,)
        if self.mode == "b2_throttle":
            return (0.6,) if node.T >= T_SOFT else (1.0,)
        # THERM: 所有频率交给预测性代价选择
        return FREQS

    def _score(self, node: Node, task: Task, f: float, duration: float,
               T_pred: float) -> float:
        if self.mode == "b1_scgam":
            rel = max(node.R_est, 0.05)
            return task.weight * duration * (1.0 + node.lam) / rel
        if self.mode == "b2_throttle":
            rel = max(node.R_est * (0.9 if T_pred > T_SOFT else 1.0), 0.05)
            pen = 2.0 * max(0.0, T_pred - T_SOFT) ** 2
            return task.weight * duration / rel + pen
        # B3: 热-可靠耦合评分 + 漏电/能耗项 + 拉格朗日热价
        rel = max(node.reliability_after(T_pred), 0.05)
        energy = node.power(f) * duration
        thermal_pen = 20.0 * max(0.0, T_pred - T_SOFT) ** 2
        headroom = max(0.0, T_MAX - T_pred)
        risk = 0.6 * (1.0 / (1.0 + 0.15 * headroom))
        return (task.weight * duration * (1.0 + node.lam) / rel
                + thermal_pen + 0.05 * energy + risk)

    def select(self, task: Task) -> Optional[Tuple[Node, float, float, float]]:
        """返回 (node, f, duration, T_pred)"""
        best = None
        best_key = None
        for n in self.nodes:
            if n.isolated:
                continue
            for f in self._freq_candidates(n):
                dur = task.work / f
                if dur > task.deadline + 1e-9:
                    continue
                T_pred = n.predict_temperature(f, dur) if self.mode != "b1_scgam" else n.T
                if self.mode == "b3_therm" and T_pred > T_MAX:
                    continue
                if self.mode == "b2_throttle" and T_pred > T_MAX:
                    continue
                if self.mode == "b1_scgam":
                    pass
                sc = self._score(n, task, f, dur, T_pred)
                # 均衡负载：加入轻微占用时间项
                key = (sc + 0.02 * dur, n.node_id, f)
                if best_key is None or key < best_key:
                    best_key = key
                    best = (n, f, dur, T_pred)
        return best

    def execute(self, task: Task, n: Node, f: float, dur: float, T_pred: float) -> bool:
        # 温度推进
        if self.mode == "b1_scgam":
            n.apply_temperature(n.predict_temperature(f, dur))
        else:
            n.apply_temperature(T_pred)
        self.m.energy += n.power(f) * dur

        # 姿态记忆查询 / 融合
        self.m.mem_queries += 1
        conf, hit = n.query_pose(task.pose_key)
        if hit:
            self.m.mem_hits += 1
        # 热时使用缓存姿态降低 SLAM 开销（THERM 特有）：高温下置信度使用缓存但误差上升
        if self.mode == "b3_therm" and n.T > T_SOFT and hit:
            conf_used = max(0.25, conf * 0.85)
        else:
            conf_used = conf
        quant_err = Q0 / f
        pose_err = quant_err * (1.25 - 0.5 * conf_used)
        self.m.pose_err_sum += pose_err
        self.m.pose_n += 1

        derate = n.thermal_derate()
        p_success = n.base_rel * derate * (0.80 + 0.20 * conf_used) * (1.0 - min(0.5, 4.0 * pose_err))
        p_success = max(0.02, min(0.995, p_success))
        ok = self.rng.random() < p_success

        # 反馈更新 R_est (EMA)
        n.attempts += 1
        n.R_est = 0.82 * n.R_est + 0.18 * (1.0 if ok else 0.0)
        if not ok:
            n.failures.append(f"pose/thermal task{task.tid}")
            if self.mode == "b3_therm":
                # 热-可靠拉格朗日乘子更新：过热则加价，回落则衰减
                gap = (n.T - T_SOFT) / max(1.0, T_MAX - T_SOFT)
                n.lam = max(0.0, 0.9 * n.lam + 0.35 * max(-0.1, gap))
        else:
            n.lam = max(0.0, 0.95 * n.lam)
            n.write_memory(task.pose_key, min(1.0, 0.5 + 0.5 * conf_used))
        if n.T > T_MAX:
            self.m.thermal_violations += 1
        self.m.max_T = max(self.m.max_T, n.T)
        return ok

    def run_episode(self, n_tasks: int = 40) -> Metrics:
        self.m = Metrics()
        # 预置一部分姿态记忆（跨任务共享的 GAM）
        for idx, n in enumerate(self.nodes):
            for k in range(0, 6, 2):
                n.memories[k] = MemoryBlock(k, 0.55 + 0.05 * idx)

        for tid in range(n_tasks):
            # 场景：周期任务带抖动，姿态键缓慢漂移
            work = 4.0 + 4.0 * self.rng.random()
            deadline = work * (1.10 + 0.30 * self.rng.random())
            weight = 1.0 + 1.5 * self.rng.random()
            pose_key = int(tid * 0.25) % 24
            task = Task(tid, work, deadline, weight, pose_key)
            self.update_threshold()
            self.m.steps += 1
            iso = sum(1 for n in self.nodes if n.isolated)
            self.m.isolated_steps += iso

            tried = 0
            ok = False
            # 失败后最多重试一次（时间预算允许）
            while tried < 2 and not ok:
                choice = self.select(task)
                if choice is None:
                    break
                n, f, dur, T_pred = choice
                ok = self.execute(task, n, f, dur, T_pred)
                if not ok and tried == 0:
                    self.m.retries += 1
                tried += 1
                if not ok:
                    # 重试任务工作量和截止期收紧
                    task = Task(task.tid, task.work, task.deadline * 0.9, task.weight, task.pose_key)
            if ok:
                self.m.completed += 1
            else:
                self.m.failed += 1
                self.m.deadline_misses += 1
        return self.m


def summarize(mode: str, episodes: List[Metrics]) -> Dict[str, float]:
    k = len(episodes)
    return {
        "mode": mode,
        "completion": sum(m.completed for m in episodes) / k,
        "fail": sum(m.failed for m in episodes) / k,
        "deadline_miss": sum(m.deadline_misses for m in episodes) / k,
        "thermal_viol": sum(m.thermal_violations for m in episodes) / k,
        "retries": sum(m.retries for m in episodes) / k,
        "energy": sum(m.energy for m in episodes) / k,
        "pose_err": sum(m.pose_err_sum / max(1, m.pose_n) for m in episodes) / k,
        "mem_hit": sum(m.mem_hits / max(1, m.mem_queries) for m in episodes) / k,
        "isolated": sum(m.isolated_steps / max(1, m.steps) for m in episodes) / k,
        "max_T": max(m.max_T for m in episodes),
    }


def main() -> None:
    seeds = range(10)
    n_tasks = 40
    results = {}
    for mode in ("b1_scgam", "b2_throttle", "b3_therm"):
        eps = [Simulator(mode, seed=s).run_episode(n_tasks) for s in seeds]
        results[mode] = summarize(mode, eps)

    print("=== THERM-ERIM 仿真（3 节点 × 10 种子 × 40 任务）===")
    hdr = f"{'mode':<13}{'完成':>7}{'失败':>7}{'超时':>7}{'热违例':>8}{'重试':>7}{'能耗J':>9}{'姿态误差':>10}{'记忆命中':>9}{'隔离率':>8}{'峰值T':>8}"
    print(hdr)
    for mode in ("b1_scgam", "b2_throttle", "b3_therm"):
        r = results[mode]
        print(f"{mode:<13}{r['completion']:>7.2f}{r['fail']:>7.2f}{r['deadline_miss']:>7.2f}"
              f"{r['thermal_viol']:>8.2f}{r['retries']:>7.2f}{r['energy']:>9.1f}"
              f"{r['pose_err']:>10.4f}{r['mem_hit']:>9.3f}{r['isolated']:>8.3f}{r['max_T']:>8.1f}")

    # 展示一次 THERM 轨迹的关键瞬间
    sim = Simulator("b3_therm", seed=0)
    sim.run_episode(n_tasks)
    print("\nTHERM 水平线/隔离/乘子观测（末态）:")
    for n in sim.nodes:
        print(f"  {n.node_id}: R_est={n.R_est:.3f} T={n.T:.1f}C "
              f"R_eff={n.effective_reliability():.3f} lam={n.lam:.3f} "
              f"isolated={n.isolated} mem={len(n.memories)} peakT={n.peak_T:.1f}C")
    print(f"  tau={sim.tau:.3f} target={sim.target_rel}")


if __name__ == "__main__":
    main()
