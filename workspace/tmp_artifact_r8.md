# FR-TL-GNN 产物：失效恢复感知的迁移学习 GNN

承接第 7 轮 Geo-Flex-GNN（几何图 + Flexor GNN + 软硬门控 + 创新挖掘），引入 **失败恢复** 与 **迁移学习**：用保形校准检测失效，用 Semi-MDP 恢复选项库执行恢复，用几何-失效双相似度迁移源域恢复经验，并用负迁移守卫避免“几何相似但恢复策略相反”的负迁移。实现文件：`fr_tl_gnn_r8.py`。

## 1. Python 实现

运行：

```bash
PYTHONPATH=.pylibs python3 fr_tl_gnn_r8.py
```

主要模块：

- `ConformalFailureDetector`：复合残差 r_t 与 split-conformal 阈值 δ_α
- `RecoveryOptionLibrary`：恢复选项（retreat / relocalize / replan / request_help / safe_stop）与安全约束选择
- `FailureAwareTransfer`：双相似度权重 ω_{s→t}、元初始化 Q_0、负迁移守卫
- `RecoveryLearner`：ε-greedy 恢复学习 + 失效优先回放（priority replay）
- `make_task / run_episode / evaluate_condition`：源域元训练与目标域仿真评估

## 2. 关键算法细节

### (1) 保形失效检测

```python
class ConformalFailureDetector:
    @staticmethod
    def residual(g_hat, g_true, h_belief, h_ref, u_dev):
        return abs(g_hat - g_true) + 0.5 * abs(h_belief - h_ref) + 0.25 * u_dev

    def calibrate(self, normal_residuals):
        self.calib_scores = sorted(normal_residuals)
        n = len(self.calib_scores)
        k = min(n, int(math.ceil((1 - self.alpha) * (n + 1))))
        self.threshold = self.calib_scores[k - 1]
        return self.threshold
```

### (2) 几何-失效双相似度迁移与负迁移守卫

```python
def geometric_similarity(xi_s, xi_t):
    return math.exp(-np.sum((xi_s - xi_t) ** 2) / (SIGMA_XI ** 2))

def failure_dist_similarity(p_s, p_t):
    return math.exp(-np.sum(np.abs(p_s - p_t)) / SIGMA_F)

def transferability(xi_s, xi_t, p_s, p_t):
    return geometric_similarity(xi_s, xi_t) * failure_dist_similarity(p_s, p_t)

class FailureAwareTransfer:
    def build_prior(self, xi_t, p_f_t):
        weights = np.array([transferability(xi_s, xi_t, p_s, p_f_t)
                            for xi_s, p_s in zip(self.source_xi, self.source_pf)])
        w = weights / weights.sum()
        return sum(wi * qi for wi, qi in zip(w, self.source_q)), weights

    def guard(self, q0, sample_rewards, random_baseline):
        if float(sample_rewards.mean()) >= random_baseline + self.nt_margin:
            return q0, "accepted"
        return np.full((N_F, N_O), 0.5), "rejected"
```

### (3) 失效优先回放更新

```python
class RecoveryLearner:
    def update(self, f_idx, o_idx, reward, severity):
        td = reward - self.q[f_idx, o_idx]
        priority = abs(td) + 0.5 * severity
        self.replay.append((f_idx, o_idx, reward, priority))
        self.q[f_idx, o_idx] += LEARN_ALPHA * td
        if len(self.replay) % 8 == 0:
            weights = np.array([p for *_, p in self.replay])
            probs = weights / weights.sum()
            for i in np.random.choice(len(self.replay), size=4, p=probs):
                f, o, r, _ = self.replay[i]
                self.q[f, o] += 0.5 * LEARN_ALPHA * (r - self.q[f, o])
```

### (4) 恢复选项安全选择

```python
class RecoveryOptionLibrary:
    def select(self, q_rec, f_type, safety_risk):
        f_idx = F_TYPES.index(f_type)
        cand = self.admissible(f_type)
        best = max(cand, key=lambda i: q_rec[f_idx, i] -
                   (10.0 if safety_risk > self.safety_eps and
                    self.options[OPTIONS[i]]["safety_cost"] > 0.02 else 0.0))
        safe = self.options[OPTIONS[best]]["safety_cost"] <= self.safety_eps + 0.03
        return best, safe
```

## 3. 复杂度

| 模块 | 时间 | 空间 |
|------|------|------|
| 残差检测 | O(d) | O(1) |
| 恢复选项选择 | O(\|F\|·\|O\|) | O(\|F\|·\|O\|) |
| 双相似度迁移构造 | O(\|S\|·(\|V\|+\|F\|)) | O(\|S\|·\|F\|·\|O\|) |
| 守卫验证 | O(k·\|F\|) | O(k) |
| 失效优先回放 | O(log B)（堆） | O(B) |
| 在线总开销 | O(\|S\|·\|V\| + k\|F\| + \|F\|·\|O\|) | O(\|S\|·\|F\|·\|O\| + B) |

## 4. 验证结果

仿真设置：5 源任务（各 600 周期元训练）+ 5 目标任务（各 400 周期在线学习），4 类失效 × 5 个恢复选项，固定随机种子；保形 α=0.10；守卫验证 k=60，κ=0.15。

检测与源域结果：

- split-conformal 阈值 δ_α = 0.5858（α=0.10）
- 经验失效周期比例 p_fail = 0.554
- 源域元训练贪心恢复率：S0=0.840, S1=0.886, S2=0.861, S3=0.895, S4=0.881（达到 0.7 恢复率约 30–32 个失效样本）

主对照结果（5 个目标任务平均）：

| 条件 | 任务成功率 | 恢复成功率 | 终窗恢复率 | 早期恢复率 | 恢复步数 | 达0.7样本数 |
|------|-----------|-----------|-----------|-----------|---------|------------|
| B1 Geo-Flex-GNN（无恢复） | 0.446 | 0.000 | 0.000 | 0.000 | 6.00 | 999.0 |
| B2 FR-TL 无迁移 | 0.913 | 0.838 | 0.836 | 0.693 | 3.65 | 36.8 |
| B3 FR-TL 有迁移无守卫 | 0.916 | 0.847 | 0.835 | 0.773 | 3.65 | 34.4 |
| B4 FR-TL 完整版（迁移+守卫） | **0.924** | **0.863** | 0.836 | 0.773 | 3.66 | **30.4** |

逐目标任务（守卫/终窗/早期恢复率）：

| 任务 | 类型 | val_transfer | val_random | 守卫 | 终窗 B2/B3/B4 | 早期 B2/B3/B4 |
|------|------|-------------|-----------|------|---------------|---------------|
| T0 | 相似 S0 | 0.883 | 0.483 | accepted | 0.840 / 0.840 / 0.840 | 0.700 / 0.750 / 0.833 |
| T1 | 相似 S1 | 0.850 | 0.450 | accepted | 0.841 / 0.836 / 0.841 | 0.683 / 0.917 / 0.733 |
| T2 | 相似 S2 | 0.783 | 0.533 | accepted | 0.770 / 0.770 / 0.770 | 0.750 / 0.750 / 0.817 |
| T3 | 冲突负迁移探针 | 0.367 | 0.467 | **rejected** | 0.825 / 0.833 / 0.825 | 0.650 / 0.550 / 0.750 |
| T4 | 中等相似 S3 | 0.933 | 0.500 | accepted | 0.906 / 0.897 / 0.906 | 0.683 / 0.900 / 0.733 |

- 负迁移率（早期恢复率低于无迁移 0.02 以上的任务比例）：B3 无守卫 = **0.20**，B4 有守卫 = **0.00**
- 迁移守卫统计：accepted = 4（T0/T1/T2/T4），rejected = 1（T3 冲突任务）
- 样本效率：完整版达到 0.7 恢复率仅需 30.4 个失效样本，比无迁移（36.8）减少约 17.4%

## 5. 与第 7 轮 Geo-Flex-GNN 的增量对比

| 维度 | Geo-Flex-GNN (R7) | FR-TL-GNN (R8) |
|------|-------------------|----------------|
| 核心 | 几何泛化全身控制 | 失效恢复 + 失败感知迁移 |
| 失效处理 | 无（失效即终止/规则停机） | 保形检测 + 恢复选项 Semi-MDP |
| 迁移对象 | 几何先验 ξ → 控制器权重 θ | 几何 ξ + 失效分布 P(z) → 恢复值 Q_rec |
| 迁移保护 | 无 | 双相似度加权 + 负迁移守卫 |
| 经验利用 | 演示正样本 | 失效优先回放 + 源域失败知识库 |
| 理论保证 | 跨任务几何泛化一致性 | 保形校准、负迁移风险界、安全恢复、韧性增益 |
| 新增复杂度 | — | 低阶 O(\|S\|·\|V\| + k\|F\| + \|F\|·\|O\|) |

**本轮方案的最大风险是：失效签名分布与保形校准依赖可交换性假设，一旦真实部署发生分布漂移，检测阈值与迁移先验会同时失效，导致恢复动作在错误时机被触发。**
