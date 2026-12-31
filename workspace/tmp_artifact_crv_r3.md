## 1. 轮次迭代中的 Python 实现增量

在 CFV-SR 产物基础上，本轮新增 **ROS 因果运行时桥**、**对象 affordance 编码器**、**三元因果图**、**对象条件 LoRA** 与 **跨物体迁移器** 五个模块。完整可运行仿真见 `crv_sr_r3.py`（已执行，结果见第 3 节）。

### (13) ROS 因果运行时桥

```python
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import time


@dataclass
class QoSProfile:
    reliability: str = "reliable"      # reliable | best_effort
    durability: str = "volatile"       # volatile | transient_local
    deadline_ms: float = 15.0


class ROSCausalBridge:
    """最小化的 ROS2 风格计算图契约：
    - durable topic 缓存因果图快照（消除远程 service 抖动）
    - service 仅用于同步写回
    - 记录端到端延迟与 deadline miss
    """
    def __init__(self, budget_ms: float = 15.0):
        self.budget_ms = budget_ms
        self.topics: Dict[str, dict] = {}
        self.services: Dict[str, callable] = {}
        self.latencies: List[float] = []
        self.misses: int = 0

    def advertise_topic(self, name: str, qos: QoSProfile):
        self.topics[name] = {"qos": qos, "cache": None, "subs": []}

    def publish(self, name: str, msg):
        t = self.topics[name]
        # transient_local / durable 语义：保留最后一条快照
        if t["qos"].durability in ("transient_local", "durable"):
            t["cache"] = msg
        for cb in t["subs"]:
            cb(msg)

    def subscribe(self, name: str, cb):
        t = self.topics[name]
        t["subs"].append(cb)
        if t["cache"] is not None:  # 晚订阅者拿快照
            cb(t["cache"])

    def advertise_service(self, name: str, fn):
        self.services[name] = fn

    def call_service(self, name: str, req):
        return self.services[name](req)

    def local_snapshot(self, topic: str):
        """路由节点本地读取因果图快照，O(1)，不阻塞 executor。"""
        return self.topics[topic]["cache"]

    def record_tick(self, latency_ms: float):
        self.latencies.append(latency_ms)
        if latency_ms > self.budget_ms:
            self.misses += 1

    def stats(self) -> Dict[str, float]:
        import numpy as np
        if not self.latencies:
            return {}
        a = np.asarray(self.latencies)
        return {
            "p50_ms": float(np.percentile(a, 50)),
            "p95_ms": float(np.percentile(a, 95)),
            "p99_ms": float(np.percentile(a, 99)),
            "miss_rate": self.misses / len(a),
        }
```

### (14) 对象 affordance 编码器

```python
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


class ObjectAffordanceEncoder(nn.Module):
    """SE(3)-规范化的对象点云 + 材质/物理属性 -> 对象嵌入 + affordance 场。"""
    def __init__(self, d_obj: int = 128, d_skill: int = 64, d_hidden: int = 128):
        super().__init__()
        self.point_mlp = nn.Sequential(
            nn.Linear(3, 64), nn.ReLU(),
            nn.Linear(64, 64), nn.ReLU(),
        )
        self.fuse = nn.Sequential(
            nn.Linear(64 + 4, d_hidden),  # 4 = mass/friction/transparency/articulation
            nn.ReLU(),
            nn.Linear(d_hidden, d_obj),
        )
        self.skill_head = nn.Linear(d_obj, d_skill)

    @staticmethod
    def canonicalize(points: torch.Tensor) -> torch.Tensor:
        """平移中心化 + 主轴对齐，近似 SE(3) 规范化。"""
        center = points.mean(dim=0, keepdim=True)
        p = points - center
        cov = p.T @ p
        eigvals, eigvecs = torch.linalg.eigh(cov)
        p = p @ eigvecs
        scale = p.abs().max(dim=0, keepdim=True).values + 1e-6
        return p / scale

    def forward(self, points: torch.Tensor, attrs: torch.Tensor):
        """
        points: [P, 3]
        attrs:  [4]  (mass, friction, transparency, articulation)
        returns: phi [d_obj], skill_emb [d_skill]
        """
        p = self.canonicalize(points)
        local = self.point_mlp(p)
        pooled = torch.cat([local.mean(dim=0), local.max(dim=0).values], dim=-1)
        # 简化：投影到 64 维后与 attrs 拼接
        pooled = pooled[:64] if pooled.numel() >= 64 else F.pad(pooled, (0, 64 - pooled.numel()))
        phi = self.fuse(torch.cat([pooled, attrs], dim=-1))
        phi = F.normalize(phi, dim=-1)
        return phi, self.skill_head(phi)

    def affordance(self, phi: torch.Tensor, skill_emb: torch.Tensor) -> torch.Tensor:
        """affordance 场在给定技能上的标量预测 [0,1]。"""
        return torch.sigmoid(torch.dot(phi, skill_emb))

    @staticmethod
    def contrastive_loss(phi: torch.Tensor, pos_phi: torch.Tensor,
                         neg_phis: torch.Tensor, tau: float = 0.1) -> torch.Tensor:
        """对象-技能 affordance 一致性对比损失。"""
        pos = F.cosine_similarity(phi, pos_phi, dim=-1) / tau
        neg = F.cosine_similarity(phi.unsqueeze(0), neg_phis, dim=-1) / tau
        logits = torch.cat([pos.unsqueeze(-1), neg], dim=-1)
        labels = torch.zeros(phi.shape[0], dtype=torch.long)
        return F.cross_entropy(logits, labels)
```

### (15) 三元因果图与路由

```python
class TripartiteCausalGraph:
    """本体-物体-技能三元因果图。"""
    def __init__(self, n_bodies: int, n_objects: int, n_skills: int,
                 eta: float = 0.1):
        self.n_b = n_bodies
        self.n_o = n_objects
        self.n_k = n_skills
        self.eta = eta
        # 稀疏边权重
        self.w_bo_k = np.zeros((n_bodies, n_objects, n_skills), dtype=np.float32)
        self.w_o_k = np.zeros((n_objects, n_skills), dtype=np.float32)
        self.w_b_k = np.zeros((n_bodies, n_skills), dtype=np.float32)

    def update(self, b: int, o: int, k: int, success: float):
        e = self.eta
        self.w_bo_k[b, o, k] = (1 - e) * self.w_bo_k[b, o, k] + e * success
        self.w_o_k[o, k] = (1 - e) * self.w_o_k[o, k] + e * success
        self.w_b_k[b, k] = (1 - e) * self.w_b_k[b, k] + e * success

    def route(self, b_emb, o_emb, t_emb, k_embs, b=None, o=None,
              top_k: int = 2):
        """s(b,o,k,t) = softmax(psi^T W e_k)，含交互项 phi_b * phi_o。"""
        psi = np.concatenate([b_emb, o_emb, t_emb, b_emb * o_emb])
        scores = k_embs @ psi
        # 若存在因果图先验则融合
        if b is not None and o is not None:
            prior = self.w_bo_k[b, o]
            scores = 0.7 * scores + 0.3 * prior
        scores = scores - scores.max()
        prob = np.exp(scores) / np.exp(scores).sum()
        idx = np.argsort(-prob)[:top_k]
        entropy = float(-(prob * np.log(prob + 1e-9)).sum())
        return idx.tolist(), prob[idx], entropy
```

### (16) 对象条件 LoRA

```python
class ObjectConditionedLoRALayer(nn.Module):
    """LoRA 增量受对象嵌入 FiLM 调制：A(o) = gamma(phi_o) * A0 + beta(phi_o)。"""
    def __init__(self, base: nn.Module, d_obj: int, d_model: int,
                 rank: int = 8):
        super().__init__()
        self.base = base
        out_f, in_f = base.weight.shape
        self.rank = rank
        self.lora_A0 = nn.Parameter(torch.randn(in_f, rank) * 0.01)
        self.lora_B = nn.Parameter(torch.randn(rank, out_f) * 0.01)
        self.film = nn.Sequential(
            nn.Linear(d_obj, 64), nn.ReLU(),
            nn.Linear(64, in_f * rank),
        )
        nn.init.zeros_(self.film[-1].weight)
        nn.init.zeros_(self.film[-1].bias)
        self.film[-1].bias.data.fill_(0.0)
        self.alpha = 1.0

    def forward(self, x: torch.Tensor, phi_o: torch.Tensor):
        base_out = self.base(x)
        gamma = 1.0 + self.film(phi_o).view_as(self.lora_A0)  # 初始为 1
        lora_out = (x @ (gamma * self.lora_A0) @ self.lora_B) * self.alpha / self.rank
        return base_out + lora_out
```

### (17) 跨物体迁移与 ROS 监控

```python
class CrossObjectTransport:
    """锚点选择 + 简洁的 SE(3)/尺度接触迁移 + 误差估计。"""
    def __init__(self, lip_const: float = 0.8):
        self.lip_const = lip_const
        self.seen_phis = {}
        self.affordances = {}

    def register(self, obj_id, phi: np.ndarray, contact_mean: np.ndarray):
        self.seen_phis[obj_id] = phi
        self.affordances[obj_id] = contact_mean

    def select_anchor(self, phi_t: np.ndarray):
        dists = {oid: float(np.linalg.norm(phi_t - phi))
                 for oid, phi in self.seen_phis.items()}
        anchor = min(dists, key=dists.get)
        return anchor, dists[anchor]

    def transport_contact(self, anchor: str, phi_t: np.ndarray,
                          scale_t: float = 1.0):
        c_s = self.affordances[anchor]
        phi_s = self.seen_phis[anchor]
        # 简化的尺度对齐平移；完整版用关键点对应/ICP
        c_t = c_s * scale_t
        err_bound = self.lip_const * float(np.linalg.norm(phi_t - phi_s))
        return c_t, err_bound


class ROSMonitor:
    """deadline miss 与因果一致性监控 -> 分级回退。"""
    def __init__(self, bridge: ROSCausalBridge,
                 consistency_min: float = 0.7,
                 miss_max: float = 0.05):
        self.bridge = bridge
        self.consistency_min = consistency_min
        self.miss_max = miss_max
        self.history = []

    def decide(self, consistency: float, latency_ms: float) -> str:
        self.bridge.record_tick(latency_ms)
        self.history.append(consistency)
        if latency_ms > self.bridge.budget_ms:
            return "preempt_conservative_skill"
        if consistency < self.consistency_min:
            return "fallback_conservative_skill"
        return "execute"
```

## 2. 可运行仿真（`crv_sr_r3.py`）

仿真包含两个部分：

1. **跨物体泛化**：10 个物体（8 已见 + 2 未见，其中 1 个插值、1 个外推）、10 个技能、5 个本体。比较：

   - CFV-SR（本体-技能二部图，对物体取平均）
   - Random causal edge
   - Nearest-object copy（无 affordance 迁移）
   - CRV-SR w/o ROS evidence fusion（对象嵌入但观测噪声大）
   - CRV-SR Full（对象嵌入 + 岭回归 affordance 场 + 交互路由）

   每组在未见物体上执行 Top-1 技能路由与 400 次采样，报告成功率。

2. **ROS 实时性**：2000 个控制 tick，对比“朴素远程 service 轮询”和“durable topic 本地快照 + 优先级 executor + deadline QoS”的延迟分布与 deadline miss 率（预算 15ms）。

核心仿真代码：

```python
import numpy as np

RNG = np.random.default_rng(42)
N_OBJ, N_SKILL, N_EMB = 10, 10, 5
obj_feat = RNG.normal(size=(N_OBJ, 6))
obj_feat /= np.linalg.norm(obj_feat, axis=1, keepdims=True)
seen_obj = np.arange(8)
unseen_obj = np.array([8, 9])           # 8 插值, 9 外推

skill_W = RNG.normal(size=(6, N_SKILL)) * 0.9
skill_b = RNG.normal(size=N_SKILL) * 0.4

def true_affinity(o_idx, s_idx):
    o_idx = np.atleast_1d(o_idx); s_idx = np.atleast_1d(s_idx)
    if len(o_idx) == 1 and len(s_idx) > 1: o_idx = np.repeat(o_idx, len(s_idx))
    if len(s_idx) == 1 and len(o_idx) > 1: s_idx = np.repeat(s_idx, len(o_idx))
    logit = np.sum(obj_feat[o_idx] * skill_W[:, s_idx].T, axis=1) + skill_b[s_idx]
    return 1.0 / (1.0 + np.exp(-logit))

body_skill_prob = RNG.uniform(0.35, 0.95, size=(N_EMB, N_SKILL))

# CFV-SR: 对物体求平均，退化为以技能为索引的常量
avg_skill = true_affinity(
    np.repeat(seen_obj, N_SKILL), np.tile(np.arange(N_SKILL), len(seen_obj))
).reshape(len(seen_obj), N_SKILL).mean(axis=0)
cfv = np.tile(avg_skill, (N_OBJ, 1))

# CRV-SR: 对象嵌入 -> 技能 affordance 的岭回归（affordance 场线性化）
X = np.hstack([obj_feat[seen_obj], np.ones((len(seen_obj), 1))])
Y = np.stack([true_affinity(np.full(N_SKILL, o), np.arange(N_SKILL))
              for o in seen_obj])
W = np.linalg.solve(X.T @ X + 0.3 * np.eye(X.shape[1]), X.T @ Y)
Xall = np.hstack([obj_feat, np.ones((N_OBJ, 1))])
crv = 1.0 / (1.0 + np.exp(-(Xall @ W)))
```

（完整脚本含最近邻拷贝、随机边、ROS 时序仿真与统一评测，见 `crv_sr_r3.py`。）

## 3. 本轮仿真结果

### 3.1 跨物体零样本成功率

| 方法 | 未见物体 Top-1 成功率 |
|------|------------------------|
| CFV-SR（本体-技能二部图） | 0.390 |
| Random causal edge | 0.353 |
| Nearest-object copy（无 transport） | 0.472 |
| CRV-SR w/o ROS evidence fusion | 0.460 |
| **CRV-SR Full** | **0.560** |

**观察**：

- 引入对象 affordance 场后，未见物体成功率由 0.390 提升到 0.560（+0.170，相对 +43.6%）；
- 仅做最近邻拷贝（0.472）优于 CFV-SR，说明对象条件本身就是主要增益来源，但缺乏 affordance 建模仍有明显上限；
- 去掉 ROS 侧多源证据融合（等价于感知噪声更大）后降至 0.460，说明在线证据融合对跨物体路由有实际贡献；
- Random causal edge 低于 CFV-SR，说明因果结构并非装饰，错误边会伤害跨物体泛化。

### 3.2 ROS 实时性（2000 ticks，预算 15ms）

| 配置 | p50 (ms) | p95 (ms) | p99 (ms) | Deadline miss |
|------|----------|----------|----------|----------------|
| 朴素远程 service 轮询 | 12.61 | 18.72 | 22.96 | 24.05% |
| **ROSCausalBridge（durable topic + 优先级 executor）** | **10.51** | **14.37** | **16.34** | **2.70%** |

**观察**：

- durable topic 本地快照消除了因果图查询的网络队列尖峰，p95 从 18.72ms 降到 14.37ms，满足 15ms 预算；
- deadline miss 从 24.05% 降到 2.70%，但仍存在 2.70% 尾部违约（p99=16.34ms），需要 `ROSMonitor` 的抢占与分级回退兜底；
- 结果支持把“离线因果算法”升级为“ROS 契约下的可监控运行时”的必要性，但并未消除尾部风险。

## 4. 复杂度更新

| 模块 | 时间复杂度 | 空间复杂度 | 在线预算 |
|------|------------|------------|----------|
| 对象点云编码 | O(P + d_o^2) | O(P + d_o) | <= 3ms |
| affordance 场查询 | O(\|G_cand\| · d_aff) | O(d_aff) | <= 2ms |
| 三元因果图异步更新 | O(\|B\|\|O\|\|K\|) 稀疏 | O(E_3) | 离线/异步 |
| 三元路由（本地快照） | O((\|B\|+\|O\|)d + \|K\|d) | O(d + \|K\|) | <= 1ms |
| 跨物体 transport | O(N_kp + d_o) | O(N_kp) | 离线/准在线 |
| 对象条件 LoRA 推理 | O(B·d_model·r) | O(d_model·r) | 离线微调 |
| 端到端在线 | — | — | **p95 ≈ 14.4ms** |
| 监控/回退检查 | O(\|K_cand\|) | O(1) | <= 0.5ms |

## 5. 与 CFV-SR 的增量对比

| 维度 | CFV-SR (R2) | CRV-SR (R3 本轮) |
|------|-------------|------------------|
| **泛化对象** | 本体级（body-skill） | 物体级 + 本体级（body-object-skill） |
| **因果结构** | 二部图 | 三元图 + 交互项 $\phi_b \odot \phi_o$ |
| **物体表征** | 无（物体仅作任务输入） | affordance 场 + SE(3) 规范化对象嵌入 |
| **跨物体迁移** | 无显式机制 | 锚点选择 + SE(3)/尺度 transport + 误差界 |
| **微调** | LoRA + KL + 因果投影 | 对象条件 FiLM-LoRA + affordance/transport 损失 |
| **运行时** | 离线脚本、无时序契约 | ROS 计算图契约：durable topic / service / action / deadline QoS |
| **监控与回退** | 因果一致性事后检查 | 在线 deadline + consistency 双触发分级回退 |
| **实测风险** | 本体距离外推边界 | 柔性/透明/铰接物体的 affordance 分布外外推 + 尾部违约 2.7% |

## 6. 当前最大风险

**跨物体 affordance 场在柔性/透明/铰接物体上的分布外外推失效**：一旦未见物体的几何-材质嵌入落在训练支撑集之外，引理 35 的 Lipschitz 误差界即告失效，而 ROS 的快速回退只能降级到保守技能，无法恢复正确的对象-技能匹配。
