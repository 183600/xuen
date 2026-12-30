# HiFM-MW 产物：分层流匹配中间件

融合状态文件中 DIM-MW（第 6 轮：演示意图先验 + 意图中间件 + 在线贝叶斯意图推断）与 SC-GAM-CCG 共享控制脉络，引入 **分层规划** 与 **流匹配策略**，提出 **HiFM-MW**（Hierarchical Flow-Matching Middleware）。高层慢速规划器选择门洞/子目标（解决多模态离散选择），低层条件流匹配（CFM）策略生成连续动作块（解决平滑与少步推理），双层中间件（PlanBus 慢层 + FlowBus 快层）传播子目标与预测轨迹块并执行预测重叠让行。

## 1. Python 实现

见文件 `/home/runner/work/xuen/xuen/workspace/hifm_mw_r1.py`（零第三方依赖，仅标准库，可复现）：

运行：

```bash
python3 hifm_mw_r1.py
```

主要模块：

- `subgoal_for(pos, goal, gate)`：分层规划器子目标序列（门入口 → 门出口 → 目标）
- `LinearCFM`：条件流匹配速度场（直线插值目标 `u=x1-x0`，特征线性基 + 岭回归闭式拟合，Euler ODE 采样）
- `GaussianFlat`：平坦单峰回归基线
- `gen_demos` / `expert_vel`：专家演示与动作块数据生成
- `PlanBus`：两级中间件（plan/flow topic、TTL、发布订阅、冲突代价）
- `run_episode(seed, method)`：闭环多智能体仿真（信念更新、规划、CFM 采样、预测重叠协调、执行）
- `hifm_mw_r1_out.txt`：本次运行输出留档

## 2. 关键算法细节

### (1) 分层规划子目标

```python
def subgoal_for(pos, goal, gate):
    gy = GATE_Y[gate]
    if pos[0] < 4.0:
        return (4.0, gy)      # 门入口子目标
    if pos[0] < 6.0:
        return (6.0, gy)      # 门出口子目标
    return goal               # 最终目标
```

高层慢周期（每 5 步）选择门洞；中间件启用时用 PlanBus 的队友 `gate/eta/goal` 做拥堵与错峰代价：

```python
C(gate) = 0.6*|GATE_Y[gate]-goal_y|
        + 0.4*1[gate!=prev_gate]
        + 1.2*sum(conf_j for peer j with gate_j==gate and |eta_j-eta|<2.5)
```

并辅以带冷却（hold 0.4s / cooldown 1.5–2.0s）的时间错峰，避免固定优先级饿死。

### (2) 条件流匹配速度场（LinearCFM）

```python
# 训练目标（rectified flow）
x_t = (1 - t) * x_0 + t * x_1
u_t = x_1 - x_0
loss = E || v_theta(x_t, t, cond) - u_t ||^2

# 特征 phi：1, t, t^2, pos, vel, peer_rel, goal_rel(subgoal_rel),
#            skill one-hot, intent one-hot, x_t, t*x_t
# 闭式岭回归求每维输出的 W（无第三方依赖，Gauss-Jordan 解多右端线性方程组）

# 推理：Euler N 步
x = z ~ N(0, I)
for k in range(N):
    v = v_theta(x, k/N, cond)
    x = x + (1/N) * v
```

关键点：动作块为 H=4 步 × 2 维速度（xdim=8）；低层条件包含 `skill`（门）与 `goal_rel`（规划器给的子目标相对向量），低层不需要知道最终目标与墙的全局几何即可沿子目标流形平滑执行。

### (3) 中间件 PlanBus / FlowBus 与预测重叠协调

```python
class PlanBus:
    def publish_plan(self, aid, gate, eta, now, conf=1.0, goal=None): ...
    def publish_flow(self, aid, chunk, now, conf=1.0, pos=None): ...
    def conflict_cost(self, aid, gate, eta, now): ...

# 预测重叠：低优先级（id较大）让行
own_fut = [p + cumsum(act[:2h])*DT for h in 1..H]
for j, rec in bus.flow.items():
    if id > j and now - rec.t <= ttl_flow:
        min_d = min_h ||own_fut[h] - peer_fut[h]||
        if min_d < 1.6 * SAFE:
            act = 0.4 * act
            act[odd] += sign(pos_y - peer_y) * 0.12   # 侧向偏移
            conflicts_avoided += 1
```

### (4) 跟踪修正与执行

```python
vx, vy = chunk[2*idx], chunk[2*idx+1]
# 与所有基线同增益的闭环跟踪修正
tdx, tdy = tgt - pos
vx = 0.55*vx + 0.75*min(1, ||tgt-pos||) * lim0 * tdx/td
vy = 0.55*vy + 0.75*min(1, ||tgt-pos||) * lim0 * tdy/td
# 局部安全斥力 + 硬径向屏障 + 速度限幅
pos += v * DT
```

其中基线 `gaussian`/`flat_cfm` 的 `tgt=goal`（无分层子目标），`hifm`/`hifm_mw` 的 `tgt=subgoal_for(...)`。

## 3. 复杂度

| 模块 | 时间 | 空间 |
|---|---|---|
| 离线演示生成/CFM 拟合 | O(|D|·F²·H) 一次 | O(|D|·H + F²) |
| 高层规划（每 5 步） | O(|Z|·n_peers) | O(n·|Z|) |
| CFM 采样（每块，N=4） | O(N·F·H) | O(H) |
| 中间件 OVERLAP（每块） | O(n_peers·H) | O(n·H) |
| 每控制步执行 | O(n) | O(1) |

本实现 F≈25–33、H=4、n=3。整体在线 O(N·F·n + n²) 量级，瓶颈在 CFM 采样与中间件预测重叠；相对平坦 CFM 增加高层规划开销 O(|Z|·n/K)，相对 HiFM 增加中间件 O(n²·H) 通信/计算，用于换取预测协调。

## 4. 实验结果（实际运行输出）

运行环境与协议：24 seeds × 最多 260 控制步，3 智能体，H=4，Euler N=4，1980 个演示动作块（每门 90 条轨迹）。

```
Generating demonstrations ...
  1980 demonstration chunks (8-dim action chunks)
Evaluating closed-loop ...
  gaussian   success=0.042 reach=0.458 wall=1.62 pair=0.00 jerk=0.721 steps=214.0 conflicts=0.0
  flat_cfm   success=0.083 reach=0.458 wall=1.54 pair=0.00 jerk=0.731 steps=217.3 conflicts=0.0
  hifm       success=0.792 reach=1.000 wall=0.21 pair=0.00 jerk=0.702 steps=183.7 conflicts=0.0
  hifm_mw    success=0.875 reach=1.000 wall=0.17 pair=0.00 jerk=0.697 steps=193.0 conflicts=9.1
```

格式化表格：

| 方法 | 成功率 success | 到达率 reach | 墙撞/人 wall | 对撞 pair | 峰值 jerk | 完成步数 steps | 协调触发 conflicts |
|---|---|---|---|---|---|---|---|
| gaussian（平坦单峰） | 0.042 | 0.458 | 1.62 | 0.00 | 0.721 | 214.0 | 0.0 |
| flat_cfm（平坦流匹配） | 0.083 | 0.458 | 1.54 | 0.00 | 0.731 | 217.3 | 0.0 |
| hifm（分层，无中间件） | 0.792 | 1.000 | 0.21 | 0.00 | 0.702 | 183.7 | 0.0 |
| **hifm_mw（完整 HiFM-MW）** | **0.875** | **1.000** | **0.17** | 0.00 | **0.697** | 193.0 | 9.1 |

### 4.1 结果解读

- **分层规划的收益**：平坦 `gaussian`/`flat_cfm` 到达率仅 0.458，墙撞 1.5+ 次/人——单峰回归把左右门两条模态平均成直冲墙；加入分层子目标后 `hifm` 到达率 1.000，成功率达 0.792（剩余失败来自少数门洞边缘墙撞 0.21/人）。
- **流匹配的收益**：`gaussian` 与 `flat_cfm` 成功率 0.042 vs 0.083，jerk 0.721 vs 0.731；在本仿真中因缺乏分层条件，两者都主要受多模态平均拖累，流匹配单独增益有限，与分层结合后才发挥少步平滑生成作用。
- **中间件的收益**：`hifm_mw` 相对 `hifm` 成功率 0.792 → 0.875，墙撞 0.21 → 0.17/人，jerk 0.702 → 0.697；共触发 9.1 次/回合预测让行/错峰协调，代价是完成步数略增（183.7 → 193.0），体现"以少量时间换碰撞鲁棒性"的预测协同权衡。
- **意图/信念**：每步用噪声观测（准确率 0.85）做贝叶斯更新，驱动速度上限与规划代价，延续 DIM-MW 的在线意图推断链路。

### 4.2 Euler 步数消融（hifm_mw，固定条件采样 40 次）

| Euler 步数 N | 端点展宽 endpoint_spread |
|---|---|
| 1 | 0.1398 |
| 2 | 0.0535 |
| 4 | 0.0624 |
| 8 | 0.0775 |

解读：N=1 严重欠积分；N=2 已达最紧展宽（少步采样可行，支持引理 2）；N≥4 展宽略回升，源于有限样本线性速度场的估计误差随积分步数累积（与引理 2 注记一致），因此在线取 N=2–4 是精度/时延折中。

### 4.3 与第 6 轮 DIM-MW 的增量对比

| 维度 | DIM-MW (R6) | HiFM-MW (本轮 R1) |
|---|---|---|
| 决策结构 | 单层意图感知协作 | 双层：慢规划（子目标/门洞）+ 快流匹配动作块 |
| 策略类型 | 意图驱动 SCT/GAM/CCG | 条件流匹配策略 CFM（直线插值、少步 Euler） |
| 多模态处理 | 意图类别上的信念融合 | 子目标显式选模态 + 流匹配连续多模态动作块 |
| 中间件 | 意图总线（b(φ) 传播） | 双层总线：PlanBus（慢/长TTL）+ FlowBus（快/短TTL）+ 预测重叠让行 |
| 协调触发 | 冲突观测后调 τ / 成本 | 轨迹块预测相交前主动让行（OVERLAP，9.1 次/回合） |
| 可靠性/平滑性 | 理论保证 + 成本 J | 分层组合误差 + Euler 误差界 + jerk 0.697（最优） |
| 成功率（本仿真） | — | 0.875（vs HiFM 0.792；平坦基线 ≤0.083） |

## 5. 验证命令与输出留存

```bash
python3 /home/runner/work/xuen/xuen/workspace/hifm_mw_r1.py
```

输出同步保存在 `/home/runner/work/xuen/xuen/workspace/hifm_mw_r1_out.txt`。

## 6. 已知风险（与想法区第 7 节一致）

- Sim-to-Real 子目标/流分布偏移 → 在线残差学习 + 重要度加权
- 高维动作块漂移 / N 增大误差累积 → 容量与块长、步数联合标定
- FlowBus 预测状态过期 → TTL / 重同步策略与延迟鲁棒性
- 固定优先级公平性/饿死 → 冷却 + 长期公平信誉机制
- 分层接口脆弱（错一层败全局）→ 高层不确定时保守回退与重新规划

## 7. 本轮最大风险（一句话）

**本轮最大风险**：FlowBus 的短时预测块与离线 CFM 速度场都绑定训练/发布时刻的状态分布，sim-to-real 偏移或中间件延迟会让高层"正确选择"的子目标被低层流场执行成撞墙或死锁，且固定优先级与过期缓存会进一步放大偏差。
