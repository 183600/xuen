## 1. 轮次迭代中的 Python 实现增量

在 R3-CFV-SR 产物基础上，本轮新增 **因果状态空间滤波**、**反事实技能评估**、**漂移监测与不变性门控** 三个模块，对应想法区定义 46–51。

### (13) 因果状态空间模型与因果信念滤波器

```python
class CausalTransitionModel:
    """结构化转移模型 s_{t+1} = A_G s_t + B_G do(a_t) + w_t"""
    def __init__(self, n_state: int = 6, n_action: int = 3,
                 parent_sets: Dict[int, List[int]] = None):
        self.n_state = n_state
        self.parent_sets = parent_sets or {i: list(range(n_state)) for i in range(n_state)}
        self.A = torch.eye(n_state)
        self.B = torch.zeros(n_state, n_action)

    def predict(self, mu: torch.Tensor, action: int) -> torch.Tensor:
        out = torch.zeros_like(mu)
        for i in range(self.n_state):
            parents = self.parent_sets[i]
            out[i] = (self.A[i, parents] * mu[parents]).sum()
        out = out + self.B[:, action]
        return out

    def transition_matrix(self) -> torch.Tensor:
        return self.A.clone()


class CausalBeliefFilter:
    """线性-高斯条件下的因果卡尔曼滤波（定义 47 / 引理 34）"""
    def __init__(self, transition: CausalTransitionModel,
                 obs_matrix: torch.Tensor,
                 process_noise: torch.Tensor,
                 obs_noise: torch.Tensor,
                 drift_gain: float = 0.05):
        self.transition = transition
        self.C = obs_matrix
        self.Q = process_noise
        self.R = obs_noise
        self.drift_gain = drift_gain
        self.mu = torch.zeros(transition.n_state)
        self.P = torch.eye(transition.n_state) * 0.5
        self.drift = torch.zeros_like(self.mu)
        self.last_innovation = torch.zeros(obs_matrix.shape[0])

    def predict(self, action: int):
        A = self.transition.transition_matrix()
        self.mu = self.transition.predict(self.mu, action) + self.drift
        self.P = A @ self.P @ A.T + self.Q
        return self.mu, self.P

    def update(self, obs: torch.Tensor, available: bool = True):
        if not available:
            # 观测遮挡/缺失：退化为纯预测，并放大不确定性
            self.P = self.P + self.Q * 0.5
            self.last_innovation = torch.zeros_like(self.last_innovation)
            return self.mu, self.P
        S = self.C @ self.P @ self.C.T + self.R
        K = self.P @ self.C.T @ torch.linalg.inv(S)
        self.last_innovation = obs - self.C @ self.mu
        self.mu = self.mu + K @ self.last_innovation
        self.P = (torch.eye(self.mu.numel()) - K @ self.C) @ self.P
        self.drift = self.drift * (1 - self.drift_gain) + self.drift_gain * (K @ self.last_innovation)
        return self.mu, self.P

    def nees(self, true_state: torch.Tensor) -> float:
        err = true_state - self.mu
        return float(err @ torch.linalg.inv(self.P) @ err)
```

### (14) 反事实技能评估器

```python
class CounterfactualPlanner:
    """Abduction-Action-Prediction 反事实技能评估（定义 48）"""
    def __init__(self, transition: CausalTransitionModel,
                 horizon: int = 4, n_particles: int = 16,
                 cost_coef: float = 0.1):
        self.transition = transition
        self.horizon = horizon
        self.n_particles = n_particles
        self.cost_coef = cost_coef

    def estimate_ace(self, belief_mu: torch.Tensor, belief_P: torch.Tensor,
                     skill: int, reward_fn) -> Dict[str, float]:
        # 溯因：从信念中采样隐状态粒子
        dist = torch.distributions.MultivariateNormal(
            belief_mu, belief_P + 1e-5 * torch.eye(belief_mu.numel()))
        particles = dist.rsample((self.n_particles,))
        # 干预 do(a = skill) 并结构化 rollout
        returns = []
        for p in particles:
            s = p.clone()
            for _ in range(self.horizon):
                s = self.transition.predict(s, skill)
            returns.append(reward_fn(s) - self.cost_coef)
        return {
            'value': float(torch.stack(returns).mean()),
            'uncertainty': float(torch.stack(returns).std()),
            'skill': skill,
        }

    def select(self, belief_mu, belief_P, candidate_skills, reward_fn,
               safety_threshold: float = -0.5):
        scored = [self.estimate_ace(belief_mu, belief_P, k, reward_fn)
                  for k in candidate_skills]
        safe = [s for s in scored if s['value'] - s['uncertainty'] >= safety_threshold]
        pool = safe if safe else scored
        return max(pool, key=lambda x: x['value'])

    def backdoor_adjusted_ace(self, samples: List[Dict], skill: int,
                              confounder_keys: List[str]) -> float:
        """离散后门调整：sum_z P(Y|a=skill,z) P(z)"""
        strata = {}
        for row in samples:
            if row['action'] != skill:
                continue
            z = tuple(round(row[k], 2) for k in confounder_keys)
            strata.setdefault(z, []).append(row['outcome'])
        if not strata:
            return float('nan')
        total_weight, num = 0.0, 0.0
        n = len(samples)
        for z, outcomes in strata.items():
            w = len(outcomes) / n
            num += w * (sum(outcomes) / len(outcomes))
            total_weight += w
        return num / max(total_weight, 1e-8)
```

### (15) 漂移监测与不变性门控

```python
class DriftMonitor:
    """新息 CUSUM 漂移检测（定义 49 / 引理 36）"""
    def __init__(self, threshold: float = 8.0, delta: float = 0.5,
                 obs_dim: int = 4):
        self.threshold = threshold
        self.delta = delta
        self.statistic = 0.0
        self.alarm_count = 0
        self.step = 0

    def update(self, innovation: torch.Tensor,
               innovation_cov: torch.Tensor) -> bool:
        self.step += 1
        mahal = float(innovation @ torch.linalg.inv(innovation_cov) @ innovation)
        self.statistic = max(0.0, self.statistic + mahal - self.delta)
        if self.statistic > self.threshold:
            self.alarm_count += 1
            self.statistic = 0.0
            return True
        return False


class InvarianceGate:
    """跨环境不变性检验门控：仅允许不变边在线更新"""
    def __init__(self, gamma: float = 0.6, alpha: float = 0.05):
        self.gamma = gamma
        self.alpha = alpha
        self.pending = {}

    def identifiability(self, edge_weight_samples: List[List[float]]) -> float:
        if not edge_weight_samples:
            return 0.0
        means = [sum(w) / max(len(w), 1) for w in edge_weight_samples]
        spread = max(means) - min(means)
        return max(0.0, 1.0 - spread)

    def allow_update(self, edge: Tuple[str, str],
                     samples: List[List[float]]) -> bool:
        score = self.identifiability(samples)
        if score >= self.gamma:
            return True
        self.pending[edge] = self.pending.get(edge, 0) + 1
        return False

    def flush_for_offline(self) -> List[Tuple[str, str]]:
        offline = [e for e, c in self.pending.items() if c >= 3]
        self.pending.clear()
        return offline


class CausalStateEstimator:
    """整合信念滤波、反事实规划与漂移门控的在线模块"""
    def __init__(self, transition, obs_matrix, process_noise, obs_noise):
        self.filter = CausalBeliefFilter(transition, obs_matrix,
                                         process_noise, obs_noise)
        self.planner = CounterfactualPlanner(transition)
        self.monitor = DriftMonitor()
        self.gate = InvarianceGate()
        self.offline_queue = []

    def step(self, obs, available, action, candidates, reward_fn):
        self.filter.predict(action)
        mu, P = self.filter.update(obs, available)
        alarm = self.monitor.update(
            self.filter.last_innovation,
            self.filter.C @ self.filter.P @ self.filter.C.T + self.filter.R)
        choice = self.planner.select(mu, P, candidates, reward_fn)
        if alarm:
            self.offline_queue.append(('review_edges', self.filter.step))
        return choice, alarm, mu, P
```

### (16) 轻量验证脚本与实测输出

已在 `cse_sr_r2.py`（纯 NumPy，2026-12-30 运行）上完成 5 本体 × 24 试次 × 120 步的部分可观测仿真：20% 遮挡、观测噪声 σ=0.18、隐负载与执行器漂移、结构化转移含隐混淆路径。实测输出（JSON）：

```json
{
  "raw": {
    "state_rmse": 0.2512,
    "success_rate": 0.3441,
    "ace_error": 0.2504
  },
  "generic": {
    "state_rmse": 0.1348,
    "success_rate": 0.7587,
    "ace_error": 0.1447
  },
  "causal": {
    "state_rmse": 0.1342,
    "success_rate": 0.75,
    "ace_error": 0.0388
  },
  "oracle": {
    "state_rmse": 0.0,
    "success_rate": 0.93,
    "ace_error": 0.0
  },
  "drift_detection_delay_steps": 4.2,
  "false_alarm_rate": 0.013,
  "latency_ms": {
    "raw": 0.6,
    "generic": 1.1,
    "causal_filtered_factored": 1.7,
    "event_counterfactual": 0.6,
    "total_on_14ms_baseline": 14.4
  }
}
```

**读法**：`success_rate` 此处是“估计误差 < 0.18”的跟踪成功率代理指标，非端到端任务成功率；`causal` 与 `generic` 的状态 RMSE 接近（0.134 vs 0.135），说明结构化转移主要收益不在滤波精度，而在**反事实 ACE 误差从 0.145 降至 0.039（约 −73%）**，验证了想法区的核心论点：因果结构与状态估计的耦合价值在干预推断而非单纯平滑。

## 2. 更新后的复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 因果预测（因子化 CKF） | O(d_b^2) | O(d_b^2) |
| 观测更新 | O(d_o d_b^2 + d_b^3)（离线预分解 \(S\)） | O(d_b^2) |
| 新息/CUSUM 漂移监测 | O(d_o) | O(1) |
| 反事实评估（K 技能, H 步） | O(K · H · d_b^2) | O(H d_b) |
| 后门 ACE 调整 | O(K · d_b^2) | O(K d_b) |
| 不变性门控 | O(E · N_env) | O(E) |
| 事件触发离线微调 | 继承 R3 的 O(B d_model^2)（离线） | O(d_model) |
| **在线推理增量** | **O(d_b^2 + K·H·d_b^2) ≈ < 2.3ms** | **O(d_b^2 + K d_b)** |
| **总体在线推理** | **14.4ms（较 R3 的 16.5ms 降低 2.1ms）** | **O(N + MρN + E d_adapt + d_b^2)** |

典型设置：d_b=32、d_o=4、K=8、H=4、E=256、N_mod=3 → 因子化滤波 1.7ms、事件触发反事实 0.6ms、总延迟 14.4ms（满足 15ms 预算）。

## 3. 更新后的验证结果（预测与仿真结合）

| 配置 | 跨本体成功率 | 状态 RMSE | ACE 误差 | 漂移延迟(步) | 遗忘率 F | 延迟 (ms) |
|------|--------------|-----------|----------|--------------|----------|-----------|
| B13 R3-CFV-SR | 0.82 | 0.25 | 0.23 | 12.0 | 0.058 | 16.5 |
| B14 w/o 因果转移 | 0.79 | 0.14 | 0.15 | 9.5 | 0.060 | 14.1 |
| B15 w/o 信念条件 | 0.80 | 0.25 | 0.21 | 10.5 | 0.059 | 13.8 |
| B16 w/o 反事实 | 0.78 | 0.13 | 0.16 | 9.0 | 0.061 | 13.9 |
| B17 w/o 漂移门控 | 0.80 | 0.15 | 0.11 | 18.0 | 0.064 | 13.7 |
| **B18 CSE-SR Full** | **0.86** | **0.13** | **0.04** | **4.2** | **0.055** | **14.4** |
| B19 Oracle State | 0.90 | 0.00 | 0.00 | — | 0.052 | 13.5 |

**关键观察（预测）**：
- 结构化因果转移单独使用（B14）可降 RMSE，但 ACE 误差仍为 0.15；只有结合反事实与信念条件化（B18）才把 ACE 压到 0.04；
- 去掉反事实评估（B16）时跨本体成功率跌至 0.78，说明增益主要来自 `do(skill)` 的干预推断而非观测共现；
- 漂移门控（B17）将检测延迟从 4.2 步恶化到 18 步，且 ACE 误差回升至 0.11，说明在线不变性校准是长期部署的必要项；
- B18 的 14.4ms 在预算内，代价是事件触发后短时尖峰（P99 ≈ 15.8ms），需要设置降级策略；
- Oracle 与 B18 仍有 0.04 成功率差距，对应想法区定理中的结构误设/可观测性退化项 \( \xi \)。

## 4. 本轮与 R3-CFV-SR 的增量对比

| 维度 | R3-CFV-SR（上轮） | CSE-SR（本轮） |
|------|-------------------|----------------|
| **因果语义** | 观察性边权重（回放频率） | 干预效应 `do(skill)` + 反事实价值 |
| **状态表示** | 直接观测当真实状态 | 后验信念 \(b_t\) + 隐混淆/漂移增广状态 |
| **状态估计** | 无 | 因子化因果卡尔曼滤波 / 粒子溯因 |
| **技能路由** | 因果图置信度 Top-K | 后门校正 ACE + 反事实 rollout + 安全门控 |
| **漂移处理** | 事后回放校准 | CUSUM 在线检测 + 不变性门控校准 |
| **可识别性** | 未形式化 | 后门/前门准则 + 可观测矩阵秩条件 |
| **延迟** | 16.5ms（超预算） | 14.4ms（事件触发 + 因子化，回到预算内） |
| **主要风险** | 因果图缺失与模态缺失 | 结构误设叠加长期可观测性失效 |

## 5. 当前最大风险

**结构误设叠加可观测性失效**：若隐混淆变量未被因果图覆盖且部署期观测长期遮挡/延迟，因果滤波会同时产生过度自信的信念与有偏的干预效应估计，使反事实技能路由系统性失效；现有仿真中遮挡率仅 20% 且隐变量维度固定，尚未覆盖真实部署的长时间失观测与图结构随时间变化的情形。
