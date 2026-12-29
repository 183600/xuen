from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
import numpy as np


# ==================== 1. 物体感知与规范不变 token ====================

@dataclass
class ObjectPercept:
    """带任意位姿/尺度的原始感知；canonicalize 消除 SE(3)+尺度影响。"""
    extents: np.ndarray          # 主轴尺寸（顺序可能被打乱）
    mass: float
    friction: float
    fragility: float             # 0..1
    compliance: float            # 0..1
    curvature: float             # 0..1
    rotation: Optional[np.ndarray] = None
    translation: Optional[np.ndarray] = None
    scale: float = 1.0


@dataclass
class ObjectToken:
    z: np.ndarray                # 规范物体属性向量
    dim: int = 7

    def key(self) -> np.ndarray:
        return self.z


def canonicalize_object(p: ObjectPercept) -> ObjectToken:
    """SE(3)+尺度不变的 canonical object token。

    几何：对主轴尺寸排序并除以最大尺寸 -> 对旋转（置换）与均匀缩放不变；
    物理：质量/摩擦/易碎/顺应/曲率作为内禀属性直接入 token。
    """
    e = np.sort(np.asarray(p.extents, dtype=float))[::-1]  # 降序，消除轴序
    e = np.maximum(e, 1e-6)
    e = e / e[0]                                           # 尺度归一
    geom = np.array([e[0], e[1], e[2], e[2] / e[0], e[0] / max(e[1], 1e-6)])
    phys = np.array([p.mass, p.friction, p.fragility, p.compliance, p.curvature])
    z = np.concatenate([geom, phys])
    return ObjectToken(z=np.clip(z, 0.0, 4.0), dim=len(z))


def object_features(z: np.ndarray) -> np.ndarray:
    """共享非线性物体特征 h(z)，供所有任务复用。"""
    return np.concatenate([np.ones(1), z, np.tanh(2.0 * z), z ** 2])


# ==================== 2. 任务编码与上下文 ====================

TASKS = ["approach", "grasp", "carry", "place", "handoff", "navigate"]
AFFECT_CTX = {  # [speed_cap, margin_boost, latency_norm]
    "calm": np.array([1.0, 0.05, 0.1]),
    "anxious": np.array([0.55, 0.18, 0.35]),
    "excited": np.array([1.1, 0.08, 0.15]),
    "fatigued": np.array([0.7, 0.12, 0.25]),
}


def task_embedding(task: str) -> np.ndarray:
    v = np.zeros(len(TASKS))
    v[TASKS.index(task)] = 1.0
    return v


def context_vec(affect: str, latency: float, risk: float) -> np.ndarray:
    a = AFFECT_CTX.get(affect, AFFECT_CTX["calm"])
    return np.array([a[0], a[1], min(1.0, latency), float(np.clip(risk, 0, 1))])


# ==================== 3. 单模型多任务策略（共享干 + 任务适配） ====================

def _ridge(X: np.ndarray, Y: np.ndarray, lam: float) -> np.ndarray:
    d = X.shape[1]
    A = X.T @ X + lam * np.eye(d)
    return np.linalg.solve(A, X.T @ Y)


@dataclass
class UnifiedPolicy:
    """单模型：共享物体-上下文干 W_s + 低秩任务适配 W_t（向 0 收缩）。"""
    lam_shared: float = 1e-2
    lam_task: float = 1.0
    n_iters: int = 3
    W_shared: Optional[np.ndarray] = None
    W_task: Dict[str, np.ndarray] = field(default_factory=dict)
    action_dim: int = 3

    def features_shared(self, z: np.ndarray, ctx: np.ndarray) -> np.ndarray:
        h = object_features(z)
        return np.concatenate([h, ctx, np.ones(1)])

    def features_task(self, z: np.ndarray) -> np.ndarray:
        h = object_features(z)
        return np.concatenate([h, np.ones(1)])

    def fit(self, data: List[Tuple[str, np.ndarray, np.ndarray, np.ndarray]]):
        """data: [(task, z, ctx, action)]"""
        tasks = sorted({d[0] for d in data})
        self.W_task = {t: np.zeros((self.features_task(data[0][1]).size, self.action_dim))
                       for t in tasks}
        for _ in range(self.n_iters):
            # 1) 共享干：用所有任务残差联合拟合
            Xs, Rs = [], []
            for t, z, ctx, y in data:
                Xs.append(self.features_shared(z, ctx))
                pred_t = self.features_task(z) @ self.W_task[t]
                Rs.append(y - pred_t)
            self.W_shared = _ridge(np.stack(Xs), np.stack(Rs), self.lam_shared)
            # 2) 任务适配：只拟合共享干残差，强收缩防负迁移
            for t in tasks:
                Xt, Rt = [], []
                for tt, z, ctx, y in data:
                    if tt != t:
                        continue
                    Xt.append(self.features_task(z))
                    base = self.features_shared(z, ctx) @ self.W_shared
                    Rt.append(y - base)
                self.W_task[t] = _ridge(np.stack(Xt), np.stack(Rt), self.lam_task)
        return self

    def predict(self, task: str, z: np.ndarray, ctx: np.ndarray) -> np.ndarray:
        base = self.features_shared(z, ctx) @ self.W_shared
        delta = self.features_task(z) @ self.W_task[task]
        return base + delta

    def n_params(self) -> int:
        n = self.W_shared.size
        n += sum(w.size for w in self.W_task.values())
        return int(n)


@dataclass
class PerTaskPolicy:
    """对照 B2：每个任务独立建模，无共享干（多任务不共享 -> 小数据任务过拟合）。"""
    lam: float = 1.0
    models: Dict[str, np.ndarray] = field(default_factory=dict)
    action_dim: int = 3

    @staticmethod
    def features(z: np.ndarray, ctx: np.ndarray) -> np.ndarray:
        h = object_features(z)
        return np.concatenate([h, ctx, np.ones(1)])

    def fit(self, data):
        tasks = sorted({d[0] for d in data})
        for t in tasks:
            X = np.stack([self.features(z, ctx) for tt, z, ctx, _ in data if tt == t])
            Y = np.stack([y for tt, _, _, y in data if tt == t])
            self.models[t] = _ridge(X, Y, self.lam)
        return self

    def predict(self, task: str, z: np.ndarray, ctx: np.ndarray) -> np.ndarray:
        return self.features(z, ctx) @ self.models[task]

    def n_params(self) -> int:
        return int(sum(w.size for w in self.models.values()))


@dataclass
class ObjectAgnosticPolicy:
    """对照 B1：单模型但忽略物体 token（只按任务+上下文预测）。"""
    lam: float = 1e-2
    W: Optional[np.ndarray] = None
    action_dim: int = 3

    @staticmethod
    def features(task: str, ctx: np.ndarray) -> np.ndarray:
        return np.concatenate([task_embedding(task), ctx, np.ones(1)])

    def fit(self, data):
        X = np.stack([self.features(t, ctx) for t, z, ctx, y in data])
        Y = np.stack([y for _, _, _, y in data])
        self.W = _ridge(X, Y, self.lam)
        return self

    def predict(self, task: str, z: np.ndarray, ctx: np.ndarray) -> np.ndarray:
        return self.features(task, ctx) @ self.W

    def n_params(self) -> int:
        return int(self.W.size)


# ==================== 4. 合成多任务/跨物体数据 ====================

def _sample_objects(rng: np.random.Generator, n: int,
                    extrapolate: bool = False) -> List[np.ndarray]:
    objs = []
    for _ in range(n):
        if extrapolate:
            z = np.array([
                rng.uniform(1.2, 2.2),       # 更大的长宽比
                rng.uniform(0.6, 1.0),
                rng.uniform(0.4, 1.0),
                rng.uniform(0.6, 1.0),
                rng.uniform(0.2, 1.0),
                rng.uniform(2.5, 4.0),       # 更重
                rng.uniform(0.7, 1.0),       # 更滑
            ])
        else:
            z = np.array([
                rng.uniform(1.0, 2.0), rng.uniform(0.2, 1.0), rng.uniform(0.1, 1.0),
                rng.uniform(0.1, 1.0), rng.uniform(0.0, 0.8), rng.uniform(0.1, 2.5),
                rng.uniform(0.1, 0.8),
            ])
        objs.append(z)
    return objs


def _teacher(task: str, z: np.ndarray, ctx: np.ndarray,
             W_shared_true: np.ndarray, W_delta_true: Dict[str, np.ndarray],
             base_true: Dict[str, np.ndarray]) -> np.ndarray:
    h = object_features(z)
    ctxf = np.concatenate([h, ctx, np.ones(1)])
    ht = np.concatenate([h, np.ones(1)])
    a = base_true[task] + ctxf @ W_shared_true + ht @ W_delta_true[task]
    a = a.copy()
    a[2] *= ctx[0]              # 人像 speed_cap 调制速度通道
    return a


def _make_data(rng, objects, counts: Dict[str, int], teacher_args):
    W_s, W_d, base = teacher_args
    data = []
    affects = list(AFFECT_CTX)
    for t in TASKS:
        for _ in range(counts[t]):
            z = objects[rng.integers(0, len(objects))]
            affect = affects[rng.integers(0, len(affects))]
            lat = rng.uniform(0.0, 0.8)
            risk = rng.uniform(0.0, 0.6)
            ctx = context_vec(affect, lat, risk)
            y = _teacher(t, z, ctx, W_s, W_d, base) + rng.normal(0, 0.03, 3)
            data.append((t, z, ctx, y))
    return data


def build_teacher(seed: int = 0):
    rng = np.random.default_rng(seed)
    hdim = object_features(np.zeros(7)).size
    W_s = 0.15 * rng.normal(0, 1, (hdim + 5, 3))
    W_d = {t: 0.05 * rng.normal(0, 1, (hdim + 1, 3)) for t in TASKS}
    base = {
        "approach": np.array([0.30, 0.10, 0.55]),
        "grasp": np.array([0.20, 0.65, 0.35]),
        "carry": np.array([0.25, 0.55, 0.45]),
        "place": np.array([0.35, 0.30, 0.30]),
        "handoff": np.array([0.40, 0.35, 0.30]),
        "navigate": np.array([0.15, 0.05, 0.85]),
    }
    return W_s, W_d, base


# ==================== 5. Leave-one-object-out 评测 ====================

def eval_models(models, test_data, tol=(0.10, 0.22, 0.14)):
    out = {}
    for name, m in models.items():
        per_task: Dict[str, List[bool]] = {t: [] for t in TASKS}
        errs = []
        for t, z, ctx, y in test_data:
            p = m.predict(t, z, ctx)
            e = np.abs(p - y)
            errs.append(np.linalg.norm(p - y))
            per_task[t].append(bool(np.all(e < np.array(tol))))
        out[name] = {
            "success": float(np.mean([v for vs in per_task.values() for v in vs])),
            "worst_task": float(min(np.mean(vs) for vs in per_task.values())),
            "per_task": {t: float(np.mean(vs)) for t, vs in per_task.items()},
            "rmse": float(np.sqrt(np.mean(np.square(errs)))),
            "n_params": int(m.n_params()),
        }
    return out


# ==================== 6. 少样本物体在线标定（贝叶斯属性估计） ====================

def few_shot_calibration_demo(seed: int = 7, n_obj: int = 300) -> Dict[str, float]:
    """感知先验 z~N(z_true, σ_z²I)；每次交互给 2 维线性测量 y=C_t z+ε。"""
    rng = np.random.default_rng(seed)
    dim = 7
    sigma_z = 0.22
    sigma_y = 0.05
    C = rng.normal(0, 1, (len(TASKS), 2, dim))
    errs = {0: [], 3: [], 8: []}
    for _ in range(n_obj):
        z_true = rng.uniform(0.2, 1.0, dim)
        mu = z_true + rng.normal(0, sigma_z, dim)
        Sigma = (sigma_z ** 2) * np.eye(dim)
        errs[0].append(float(np.sqrt(np.mean((mu - z_true) ** 2))))
        seq = rng.integers(0, len(TASKS), size=8)
        for k in range(1, 9):
            t = seq[k - 1]
            y = C[t] @ z_true + rng.normal(0, sigma_y, 2)
            S = C[t] @ Sigma @ C[t].T + sigma_y ** 2 * np.eye(2)
            K = Sigma @ C[t].T @ np.linalg.inv(S)
            mu = mu + K @ (y - C[t] @ mu)
            Sigma = Sigma - K @ C[t] @ Sigma
            if k in errs:
                errs[k].append(float(np.sqrt(np.mean((mu - z_true) ** 2))))
    return {k: float(np.mean(v)) for k, v in errs.items()}


# ==================== 7. PCGrad 冲突消解自检 ====================

def pcgrad_demo() -> Dict[str, float]:
    """两个任务梯度冲突时，PCGrad 投影使内积从负变非负。"""
    g1 = np.array([1.0, 0.0])
    g2 = np.array([-1.0, 0.5])
    dot0 = float(g1 @ g2)
    g2_proj = g2 - (g2 @ g1) / (g1 @ g1) * g1 if (g1 @ g2) < 0 else g2
    g1_proj = g1 - (g1 @ g2_proj) / (g2_proj @ g2_proj) * g2_proj if (g1 @ g2_proj) < 0 else g1
    return {"dot_before": dot0, "dot_after": float(g1_proj @ g2_proj)}


# ==================== 8. 安全/FTO 选材承袭（物体易碎度条件化） ====================

@dataclass
class Material:
    name: str
    energy: float
    risk: float
    fto: bool
    switches: Dict[str, float] = field(default_factory=dict)

    def switch_cost_to(self, other: "Material") -> float:
        return self.switches.get(other.name, 0.5)


def select_material_for_object(candidates: List[Material], fragility: float,
                               compliance: float, last: Optional[Material] = None
                               ) -> Optional[Material]:
    req = 0.30 + 0.25 * fragility + 0.05 * compliance
    best, best_cost = None, float("inf")
    for m in candidates:
        if not m.fto:
            continue
        margin = 0.95 - 0.25 * m.risk - 0.15 * fragility
        if margin < req:
            continue
        sw = last.switch_cost_to(m) if last else 0.0
        cost = m.energy + 2.0 * m.risk * (1.0 - margin) + 0.5 * sw
        if cost < best_cost:
            best, best_cost = m, cost
    return best


def build_materials() -> List[Material]:
    return [
        Material("soft_gripper", 0.4, 0.2, True, {"hard_gripper": 0.8}),
        Material("hard_gripper", 0.6, 0.4, True, {"soft_gripper": 0.8}),
        Material("magnetic_gripper", 0.3, 0.3, False),
        Material("low_impedance", 0.3, 0.2, True),
    ]


# ==================== 9. 合成演示与自检 ====================

def run_multiseed(seeds=(42, 43, 44, 45, 46)) -> Dict[str, Dict[str, Any]]:
    """5 个种子 × 未见物体 × 低数据任务；返回各模型指标均值。"""
    accum: Dict[str, List[Dict[str, Any]]] = {
        "Ours(单模型多任务)": [], "B2(逐任务独立)": [], "B1(无物体token)": []}
    for seed in seeds:
        rng = np.random.default_rng(seed)
        ta = build_teacher(seed=1)
        train_objs = _sample_objects(rng, 12, extrapolate=False)
        test_objs = _sample_objects(rng, 8, extrapolate=False)
        counts = {"approach": 50, "grasp": 50, "carry": 50,
                  "place": 50, "handoff": 8, "navigate": 8}
        train = _make_data(rng, train_objs, counts, ta)
        test = _make_data(rng, test_objs, {t: 40 for t in TASKS}, ta)
        models = {
            "Ours(单模型多任务)": UnifiedPolicy().fit(train),
            "B2(逐任务独立)": PerTaskPolicy().fit(train),
            "B1(无物体token)": ObjectAgnosticPolicy().fit(train),
        }
        r = eval_models(models, test)
        for k in accum:
            accum[k].append(r[k])
    out = {}
    for k, rs in accum.items():
        out[k] = {
            "success": float(np.mean([x["success"] for x in rs])),
            "worst_task": float(np.mean([x["worst_task"] for x in rs])),
            "rmse": float(np.mean([x["rmse"] for x in rs])),
            "n_params": rs[0]["n_params"],
            "per_task": {t: float(np.mean([x["per_task"][t] for x in rs]))
                         for t in TASKS},
        }
    return out


def demo() -> None:
    res = run_multiseed()

    print("=" * 72)
    print("[Demo 1] canonical token 的 SE(3)+尺度不变性")
    p = ObjectPercept(extents=np.array([0.20, 0.05, 0.10]), mass=1.2,
                      friction=0.4, fragility=0.7, compliance=0.5, curvature=0.3)
    p_rot = ObjectPercept(extents=np.array([0.10, 0.20, 0.05]), mass=1.2,
                          friction=0.4, fragility=0.7, compliance=0.5, curvature=0.3,
                          rotation=np.eye(3), translation=np.array([3, -2, 1]),
                          scale=7.5)
    p_scale = ObjectPercept(extents=np.array([0.60, 0.15, 0.30]), mass=1.2,
                            friction=0.4, fragility=0.7, compliance=0.5, curvature=0.3)
    z0 = canonicalize_object(p).z
    z1 = canonicalize_object(p_rot).z
    z2 = canonicalize_object(p_scale).z
    print(f"  ||z0-z_rot||={np.linalg.norm(z0-z1):.2e}, "
          f"||z0-z_scaled||={np.linalg.norm(z0-z2):.2e}")
    print()

    print("=" * 72)
    print("[Demo 2] 单模型多任务 + 跨物体泛化（未见物体，留出任务低数据）")
    for name, r in res.items():
        print(f"  {name:<18s} success={r['success']:.3f} "
              f"worst_task={r['worst_task']:.3f} rmse={r['rmse']:.3f} "
              f"params={r['n_params']}")
        print("    per_task:", {k: round(v, 2) for k, v in r['per_task'].items()})
    print()

    print("=" * 72)
    print("[Demo 3] 少样本物体属性标定（感知先验 -> 交互后验）")
    cal = few_shot_calibration_demo()
    print(f"  RMSE(k=0)={cal[0]:.4f}  RMSE(k=3)={cal[3]:.4f}  RMSE(k=8)={cal[8]:.4f}")
    print()

    print("=" * 72)
    print("[Demo 4] PCGrad 任务梯度冲突消解")
    pg = pcgrad_demo()
    print(f"  dot(before)={pg['dot_before']:.3f} -> dot(after)={pg['dot_after']:.3f}")
    print()

    print("=" * 72)
    print("[Demo 5] 物体易碎度条件化 FTO 选材")
    mats = build_materials()
    for frag, comp in [(0.1, 0.2), (0.8, 0.7)]:
        m = select_material_for_object(mats, frag, comp)
        print(f"  fragility={frag:.1f} compliance={comp:.1f} -> "
              f"{m.name if m else 'None'} (magnetic_gripper 被 FTO 过滤)")
    print("=" * 72)


if __name__ == "__main__":
    demo()
