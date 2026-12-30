# QRT-DIM 产物：量化实时意图中间件

融合第 6 轮 DIM-MW（演示意图先验 + 意图中间件总线 + 在线贝叶斯意图推断），引入 **模型量化** 与 **实时性**：提出 **QRT-DIM**（Quantized Real-time Intent Middleware）。控制器在硬截止期 D 与有限带宽约束下，通过 **自适应混合精度量化（AMP-Q）** 压缩信念与似然模型，通过 **截止期感知 anytime 融合调度器（RT-Fuse）** 在保真度阶梯 L3→L2→L1→L0 上选择最高可行档位，实现“延迟有硬界、带宽约降 80%、精度近似无损”的实时预测性协作。

## 1. Python 实现

见文件 `qrt_dim_r1.py`（零第三方依赖，纯标准库，可复现）：

- `quantize_logbelief / adaptive_bits`：对数域对称均匀量化与熵自适应比特分配（AMP-Q）
- `FIDELITY / predict_latency / RTFusionScheduler`：保真度阶梯、WCET 延迟模型、截止期感知选档与信息增益过滤（RT-Fuse）
- `fuse_log_pool / fuse_cov_intersection`：量化对数线性池化与全精度 CI 融合
- `run(...)`：600 步多智能体闭环仿真（含感知抖动、意图切换、截止期错失统计）
- `weight_quant_demo(...)`：似然模型权重 int8/int4 对称量化精度验证

## 2. 关键算法细节

### (1) AMP-Q：熵自适应混合精度量化

```python
def quantize_logbelief(b, bits):
    bits = max(2, min(12, int(bits)))
    logs = [math.log(max(x, 1e-12)) for x in b]
    levels = (1 << (bits - 1)) - 1
    maxabs = max(abs(x) for x in logs)
    step = maxabs / levels
    q = [round(x / step) for x in logs]
    dq = [x * step for x in q]
    ex = [math.exp(x - max(dq)) for x in dq]
    s = sum(ex)
    return [e / s for e in ex], step

def adaptive_bits(b, bmin=3, bmax=8):
    H = entropy(b)
    frac = max(0.0, min(1.0, H / math.log(max(2, len(b)))))
    return int(round(bmin + (bmax - bmin) * frac))
```

### (2) RT-Fuse：保真度阶梯 + 截止期感知 anytime 调度

```python
FIDELITY = {  # (latency_base_ms, latency_per_peer_ms, bandwidth_bits)
    "L0_local":    (0.30, 0.00, 0),
    "L1_q4_pool":  (1.10, 0.12, 4),
    "L2_ampq_pool":(1.90, 0.18, None),   # 自适应 3-8 bit
    "L3_fp32_ci":  (5.60, 0.45, 32),
}

class RTFusionScheduler:
    def __init__(self, deadline_ms=8.0, safety_ms=0.6, importance_thresh=0.05):
        self.deadline_ms, self.safety_ms = deadline_ms, safety_ms
        self.importance_thresh = importance_thresh

    def choose(self, local_belief, peer_beliefs, remaining_ms):
        n = len(peer_beliefs)
        avg_bits = adaptive_bits(local_belief)
        budget = remaining_ms - self.safety_ms
        for level in ("L3_fp32_ci", "L2_ampq_pool", "L1_q4_pool", "L0_local"):
            if predict_latency(level, n, avg_bits) <= budget:
                return level
        return "L0_local"

    def select_peers(self, local_belief, peer_beliefs, level):
        if level in ("L3_fp32_ci", "L2_ampq_pool"):
            return peer_beliefs
        return {pid: pb for pid, pb in peer_beliefs.items()
                if 0.5 * kl(local_belief, pb) + 0.5 * entropy(pb)
                   >= self.importance_thresh}
```

### (3) 在线闭环（每周期）

```python
# 1) 剩余预算受上游感知抖动影响
remaining = deadline_ms - abs(rng.gauss(0.0, 0.9))
# 2) 本地观测更新 + 选自适应比特
local_qrt[i] = normalize([prior[k] * obs[i][k] for k in range(K)])
qbits[i] = adaptive_bits(local_qrt[i])
# 3) 调度器选最高可行保真度档位
level = sched.choose(local_qrt[0], peers, remaining)
peers_sel = sched.select_peers(local_qrt[0], peers, level)
# 4) 按档位量化融合（L1: 4bit; L2: 自适应; L3: fp32 CI）
fused_qrt = fuse_log_pool(beliefs_in, bits_in)  # 或 fuse_cov_intersection
# 5) 未超时则更新信念，超时复用旧信念（实测 QRT 无超时）
```

## 3. 复杂度

| 模块 | 时间 | 空间 | 相对 DIM-MW |
|------|------|------|-------------|
| 离线 QAT + WCET 标定 | O(\|𝒟\|·d²) 一次性 | O(K·d) | 一次性开销 |
| 本地信念更新（量化似然） | O(K·d/word) | O(K·d) | 推理加速 2–4× |
| 信念量化/反量化 | O(K) | O(K) | 新增 |
| RT-Fuse 选档 | O(1) | O(1) | 新增常数 |
| 融合（主力 L2） | O(K·n) | O(n·K) | 跳过 CI 的 K³ 项 |
| 消息带宽 | O(n·K·b/8·freq) | — | 约 fp32 的 19% |
| Q-CCG 分配 | O(\|T\|·n·log n)（可截断） | O(\|T\|·n) | 支持 anytime |

## 4. 验证结果（`python3 qrt_dim_r1.py`，seed=7，600 步，n=4，K=5）

### 4.1 主场景（截止期 D = 8 ms）

| 指标 | DIM-MW（fp32 CI，无实时调度） | QRT-DIM（AMP-Q + RT-Fuse） |
|------|------------------------------|----------------------------|
| 意图推断准确率 Acc | 0.985 | **0.990** |
| 截止期错失率 | **26.17%** | **0.00%** |
| 平均融合延迟 | 7.40 ms | **2.92 ms** |
| P95 融合延迟 | 8.98 ms | **3.22 ms** |
| 平均量化比特 | 32 bit | **6.09 bit** |
| 相对 fp32 带宽 | 1.00 | **0.190（−81%）** |
| 量化 KL 误差 | 0 | **1.02×10⁻⁴** |
| 调度档位分布 | 固定 L3 | L2: 600/600 |

### 4.2 截止期压力测试（验证 anytime 阶梯单调降级、零错失）

| 截止期 D | 基线错失率 | QRT 错失率 | QRT 平均延迟 | QRT 准确率 | QRT 档位分布 |
|----------|-----------|-----------|-------------|-----------|--------------|
| 8 ms | 26.17% | 0.00% | 2.92 ms | 0.990 | L2 600 |
| 3 ms | 100% | 0.00% | 1.26 ms | 0.953 | L1 421, L0 179 |
| 2 ms | 100% | 0.00% | 0.30 ms | 0.833 | L0 600 |

> 基线在 D ≤ 3ms 时全周期超时、只能复用 stale belief（准确率跌至 0.40/0.60）；QRT-DIM 沿阶梯降级仍保持 0.95/0.83 准确率与 0 错失，验证引理 19–20。

### 4.3 似然模型权重后训练量化（`weight_quant_demo`，K=5，d=16）

| 精度 | Top-1 一致率 | 相对平方权重误差 |
|------|-------------|------------------|
| int8 | **1.0000** | 6.1×10⁻⁵ |
| int4 | 0.8975 | 2.17×10⁻² |

## 5. 与第 6 轮 DIM-MW 的增量对比

| 维度 | DIM-MW (R6) | QRT-DIM (本轮) |
|------|-------------|-----------------|
| 信念精度 | 固定 fp32 | 熵自适应 3–8 bit |
| 似然模型 | fp32 VAE | int8 QAT 量化模型 |
| 融合时延保证 | 无，超时复用旧值 | WCET + 截止期硬界，anytime 降级 |
| 融合方式 | 固定协方差交叉 | 保真度阶梯 L0–L3 动态选择 |
| 消息带宽 | O(32K) | O(b(b)·K)，实测 −81% |
| 高熵/模糊处理 | 仅调 τ | 同时提高比特精度（精度 boost 方向） |
| 理论保证 | 预测性协同可靠性 | + 量化 KL 界、anytime 单调性、EDF 可调度性 |
| 截止期错失率（D=8ms） | 26.17% | 0.00% |

## 6. 已知风险（与想法区第 7 节一致的核心摘要）

- 离线 WCET 标定偏乐观 → 在线延迟分位数自适应更新 C_ℓ 与 δ_safety
- 低比特连续融合的漂移累积 → 熵突变时强制提升比特（precision boost）
- int8 权重误差与 sim-to-real 偏移耦合 → 联合校准集 + 在线重要性加权
- anytime 截断导致 CCG 次优 → 保证初始可行解质量 + 监控最优性 gap
- 信息增益过滤误删少数派关键队友 → 信誉/任务关键度白名单保护
