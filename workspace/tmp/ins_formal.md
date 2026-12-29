## 1.5 第 5 轮形式化摘要、伪代码与合成 sanity check

### 定义 18–21（与想法区一致，摘要）

- **定义 18（世界线与位姿契约）**：$T^i_t\in SE(3)$、$g^i_t\in[0,1]$、$W_{t:t+H}=\{(T^L_k,g^L_k,T^R_k,g^R_k)\}_{k=t}^{t+H}$；$\Delta T^i_{t\to t+k}=(T^i_t)^{-1}T^i_{t+k}$，$\xi^i=\log(\Delta T)^\vee\in\mathbb R^6$。位姿契约 $\mathcal C_m$ 把 $W$ 映射到 ee 或 joint 接口动作（joint 经带限位/零空间的 IK），约束 $e_{FK}$、平滑与预测损失；仅用推理可得 EE 位姿键，不使用 d435/pivot。
- **定义 19（位姿遥测与风险）**：$\ell_t=\|\log((T^{obs}_t)^{-1}T^{cmd}_{t-1})^\vee\|_2$，$d_t=\ell_t-\ell_{t-1}$，结合 I10 的 $\kappa_t$ 得可恢复风险 $r^{rec}_t$ 与不可逆风险 $r^{irr}_t$；阈值触发暂停/重观测/小步回退/拒绝候选。
- **定义 20（计分感知候选重排）**：对 $K$ 个候选，$\hat U(k)=\lambda_s\hat p_s^{(k)}+\lambda_p\hat m^{(k)}-\lambda_r\hat r^{(k)}-\lambda_c C(k)$，在 $r^{irr}\le\tau_{irr}$ 与 p95 延迟预算下取 $\arg\max_k\hat U(k)$；未校准时只做风险/一致性过滤。
- **定义 21（计算分配/策略组合）**：状态依赖 $K(s),m(s),\tau(s)$；仅在 $\mathcal H=\{\hat m>m_0\}\cup\{\text{接触/换手/插入相位}\}\cup\{r^{rec}>\tau_{low}\}$ 启用 $K>1$ 或复检；升级判据 $G_K(s)=\mathbb E[\max_{k\le K}U_k]-\mathbb E[U_1]>\lambda_c\Delta C_K+B_{risk}$；任务配置预登记、用 UniBench-X 回归门验收。

### 关键引理/定理（摘要）

- **引理 9（世界线表达力/误差界）**：在无奇异、关节限位可行、任务成功只依赖 EE 位姿/夹爪序列时，任意可执行 EE 轨迹可由 $W$ 表示；若位姿契约跟踪稳态误差 $\le\varepsilon$，执行 EE 路径偏差 $\le\varepsilon+$离散化误差；关节冗余/自碰撞/奇异需零空间 + I16 碰撞屏障，不能仅靠世界线声称等价。
- **引理 10（重排校准界）**：若 $|\hat U_k-U_k|\le\epsilon$，则选中者 $U_{k^\star}\ge\max_k U_k-2\epsilon$；独立候选时 $K$ 增大使期望最大效用单调不减但边际递减；候选相关/校准偏差可吞掉增益并反向选择。
- **定理 4（策略净收益条件）**：设近完成/高风险状态转化概率 $p_c$、一次成功转化总分增量 $\Delta J$、延迟/回归成本 $\Delta L,\Delta R$、校准误差界 $\epsilon$，则
  $$\mathbb E[\Delta J_{\text{total}}]\ge p_c(\Delta J-2\epsilon)-\lambda_L\Delta L-\lambda_R\Delta R.$$
  右端不为正时不应启用重排/算力升级 → E16 校准/负控与 E14/I9 延迟门是上线前置，而非事后指标。

### 推理伪代码（I18 执行契约 + I19 候选选择，事件触发）

```text
# 输入：obs (头立体/双腕RGB/本体含当前 EE 位姿)、任务指令、配置 Pi
# 输出：接口动作 a_t（joint 或 ee，互斥），并记录遥测
def step(obs, Pi):
    # 1) 低风险早期：单候选、低成本；高价值/高风险才进入重排
    h = risk_gate(obs, Pi)                 # 定义 19：用 obs EE 位姿+kappa 估计 r_rec/r_irr
    K = Pi.K if in_H(obs, h, Pi) else 1    # 定义 21：H = 近完成/接触/换手/高 r_rec
    # 2) 慢头生成 K 个 EE 世界线候选（flow/扩散共享骨干；不读 d435/pivot）
    Ws = policy.sample_worldlines(obs, K=K)
    # 3) 计分感知重排（定义 20）；未校准则仅做风险/一致性排序
    if Pi.utility_calibrated and K > 1:
        U = [lambda_s*ps(W) + lambda_p*pm(W) - lambda_r*pr(W) - lambda_c*cost(W)
             for W in Ws]
        W* = argmax_feasible(Ws, U, r_irr<=Pi.tau_irr, p95_lat<=B_lat)
    else:
        W* = argmin_feasible(Ws, risk_and_inconsistency)
    # 4) 位姿契约转接口动作；joint 模式经带限位/零空间 IK；关节/EE 互斥
    a_cmd = pose_contract(W*, mode=Pi.mode, q_prev=obs.q)
    # 5) 记录遥测，供下一步风险门与日志；不存原始帧
    log_telemetry(obs.ee_pose, a_cmd, kappa, H, K)
    return a_cmd
# 每步执行后：若 r_rec>tau_rec -> I10 保守小步 / I4 重观测；若 r_irr>tau_irr -> 拒绝候选
```

### 合成 sanity check [39]（**非 G1 结果，只验证协议/方向**）

`exp/pose_strategy_sim.py`（2026-12-29），结果在 `exp/pose_strategy_sim_results.json`：

| 延迟 | 开环延迟重放 RMSE | 反馈跟踪 RMSE | 降幅 |
|---|---|---|---|
| 0 ms | 0.3056 | 0.0469 | 84.6% |
| 100 ms | 0.3060 | 0.0745 | 75.6% |
| 200 ms | 0.3077 | 0.1020 | 66.9% |
| 400 ms | 0.3147 | 0.1565 | 50.3% |

Part A 为 1 维双积分器 + 分段光滑参考轨迹，开环按延迟参考速度前馈、反馈用 PD + 延迟参考跟踪；用于说明「显式位姿反馈能显著压低延迟误差」的方向性，不代表 G1 接触动力学。

| 价值噪声 σ | K=1 均值 | K=2 增益 | K=4 增益 | K=8 增益 | K=4 距 oracle 遗憾 |
|---|---|---|---|---|---|
| 0.03 | 1.0502 | +0.1397 | +0.2550 | +0.3536 | 0.0019 |
| 0.08 | 1.0514 | +0.1343 | +0.2440 | +0.3371 | 0.0124 |
| 0.15 | 1.0513 | +0.1204 | +0.2217 | +0.3043 | 0.0366 |

Part B 假设 $K$ 个候选独立同分布（真实效用 $\mathcal N(1.05,0.25^2)$）、预测加性高斯噪声、选择 $\arg\max$；表明低噪声下重排有正增益且随噪声衰减。**真实 flow 候选高度相关**，且官方评分权重未核，因此 [39] 只用于设计 E16（必须报多样性/相关性、ECE、最坏任务与延迟），不用于宣称实际分数提升。

