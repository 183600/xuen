# CLRD-EMBC 产物：闭环残差控制 + 奖励设计的可信块级控制器

承袭第 1 轮 PR-EMBC（事件自动机/FTO 地图）、第 2 轮 ACMS-IG-EMBC（动作分块/材料选型/块验证回滚）、第 3 轮 LD-ROS-EMBC（延迟水位线/块长自适应）与第 4 轮 ERIM-EMBC（可靠性预算/FMEA/伦理三级审查/哈希链审计/创新挖掘），本轮新增两个模块并接入块生命周期：

1. **块内闭环残差控制**：PD+I（条件积分抗饱和）+ CBF 式安全投影（速度上限/位置边界）+ Lyapunov 收缩性监控与提前中止；失败原因作为 FMEA 新失效模式进入 `degrade/retry/escalate` 分支。
2. **奖励设计**：DFA 进度奖励机 + 势能塑形 + 约束分离（硬伦理/硬安全不进奖励）+ 奖励契约测试（C1 势能不变性 / C2 无免费进度 / C3 约束分离 / C4 代理指标审计）+ 带死区/抗饱和/泄漏的对偶乘子闭环。

以下代码零第三方依赖，`python clrd_embc.py` 直接运行并通过全部自检（实际输出见第 4 节）。

## 1. Python 实现（关键模块全文，已实测）

```python
{{CODE}}
```

## 2. 关键算法细节

### (1) 块内闭环：PD+I + 条件积分抗饱和 + CBF 投影（定义 16 → `ClosedLoopChunkController`）

- 被控对象为离散双积分器 `p_{t+1}=p_t+dt·v_{t+1}, v_{t+1}=v_t+dt·(a_t+w_t)`；控制律 `a_raw = kp·e − kd·v + ki·z`，`e=p_ref−p`。
- **条件积分抗饱和**：仅当 `|raw| ≤ a_max` 或 `raw·e ≤ 0` 时更新积分状态 `z ← z+dt·e`；执行器饱和且误差继续推高指令时冻结积分，避免 windup。
- **CBF 式安全过滤**：`a_hi = min(a_max, (v_cap−v)/dt)`、`a_lo = max(−a_max, (−v_cap−v)/dt)`，另加位置边界前向约束；`v_cap = v_cap_base · speed_cap(affect) · degrade_factor`（人像焦虑 0.55 直接收紧可行域）。
- **收缩性监控**：`V=e²+0.1v²`；带噪声容差 `ε_noise=0.02` 且要求 `V>0.01`，若 `V_{t+1}>V_t+ε_noise` 连续 `rho_window=3` 步则 `divergence_rho_violation`；若 `|e|>max(√v_abort, 1.4|e_0|)` 则 `divergence_error_bound`。命中后立即中止内环，不等块末 verify。

### (2) 奖励机 + 势能塑形（定义 17 → `RewardMachine` / `RewardDesigner`）

- 奖励机状态 `q0→q1→…→q4→qT` 由里程碑事件 `reach/grasp/carry/place/handoff` 推进；任务奖励只在真实到达终端时发放 `1.0`（稀疏、防重复事件刷分）。
- 势能 `Φ(q0..qT) = [0, 0.2, 0.4, 0.6, 0.8, 0]`（终端归零），塑形项 `r_shape = γΦ(q') − Φ(q)`，`γ=0.95`。
- 总奖励 `r = r_prog + r_shape − λ_eth·c_eth − λ_dl·c_dl + hack_bonus`；硬伦理/硬安全不进入奖励，而是执行器 `BLOCK`（承袭第 4 轮引理 8）。`reward` 返回分量字典便于审计与契约检查。
- `trajectory_return` 用折扣回报 `Σ γ^t r_t`；望远镜求和验证 C1：`G_shaped − G_unshaped = γ^T Φ(q_T) − Φ(q_0)`。

### (3) 奖励契约与防刷分审计（定义 18 → `contract_*`）

- **C1 塑形不变性**：两条样例轨迹（含重复事件延迟）塑形/非塑形回报差均等于期望 `γ^TΦ(q_T)−Φ(q_0)`（本例终端势能 0、起点 0，差为 0）。
- **C2 无免费进度**：重复 `reach`/无效 `noop` 的 `progress` 分量为 0（本例 `progress_reward=0.0`），防止原地刷里程碑。
- **C3 约束分离**：构造 `hard_violation` 动作，确认其由 executor 拦截而非奖励项；`passed=True`。
- **C4 代理审计**：对 `novelty_proxy` 反事实赋值；被黑奖励机（`hacked_novelty_bonus=0.5`）的 `max_proxy_gain=2.2622` 被检出（`passed=False`），本方案 `max_proxy_gain=0.0`（`passed=True`）；审计失败应冻结奖励更新并触发 R2。
- 离线契约测试作为发布门禁，在线按回合抽检；事件写入审计哈希链（承袭第 4 轮定义 12）。

### (4) 对偶乘子闭环：死区 + 抗饱和 + 泄漏（定义 19 → `DualWeightController`）

`ĉ_t = (1−α)ĉ_{t−1}+αc_t`，`err=ĉ_t−d`；死区内不更新（仅泄漏），饱和时冻结更新，否则 `λ ← clip(λ + η·err − leak·λ, 0, λ_max)`。端到端中 `λ_eth` 更新后写回奖励权重，形成约束→乘子→奖励→行为→约束成本的闭环。实测：`cost=0.6>budget=0.1` 时 λ 升至投影上界 3.0 且饱和窗口全部冻结；`cost=0.05<budget=0.1` 时 λ 收敛到 0（死区防抖）。

### (5) 块生命周期集成与 FMEA 衔接（定义 20 → `CLRDController`）

`execute_chunk`：先运行内环；若提前中止或块末误差 `final_error≥0.08`，记录失效模式并按规则缓解：`divergence_rho_violation → escalate`（不可恢复），其余 `residual_error / divergence_error_bound → degrade`（`v_cap×0.6` 并延长恢复窗口至 3× 原 horizon 重试一次）；每次缓解与重试写审计。通过后按奖励机推进 `q`、计算奖励、更新对偶乘子。端到端 Demo 4 中 grasp 块在初始尝试因 `residual_error` 未达标，经 `degrade` 延长窗口重试成功，3/3 块通过，终态 `q3`。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| 内环单步（PD+I + CBF） | O(d) | O(d) |
| 收缩性监控 | O(1)/步 | O(1) |
| 奖励机单步 / 势能塑形 | O(1) | O(\|Q\|) |
| 奖励契约 C1–C4 | O(T·\|Q\|) 离线；O(1) 抽检 | O(T) 轨迹缓存 |
| 对偶乘子更新 | O(\|约束\|) | O(1) |
| 端到端回合 | O(Σ_k horizon_k · d + K·n_max) | O(Σ horizon_k)（可抽样降为 O(K)） |

瓶颈：高频内环审计日志的存储/脱敏；非凸/多人场景 CBF 可行域求解；`Φ` 精确性依赖奖励机状态与感知状态一致。离线契约测试典型 `T≤10²`，毫秒级；内环标量控制微秒级，整体由物理执行轨迹主导。

## 4. 验证方法

```bash
python clrd_embc.py
```

实测输出（全部通过）：

```text
========================================================================
[Demo 1] 块内闭环：PD+I + 抗饱和 + 收缩监控（定义 16）
  常值扰动 -0.5：final_error=0.0173, peak_error=0.9850, steps=40, abort=None
  大扰动 -4.0：final_error=1.1200, steps=3, abort=divergence_rho_violation
  开环（固定加速度+同扰动）：final_error=11.3000
  v_cap=0.3：max|v|=0.300, final_error=0.0807
  位置边界：max_p=2.105 ≤ 2.2
  抗饱和(ki=3.0,a_max=0.6)：有 AW final_err=0.0004, peak=0.9970；无 AW final_err=0.3933, peak=0.9970

========================================================================
[Demo 2] 奖励设计：奖励机 + 势能塑形 + 奖励契约（定义 17）
  塑形不变性：passed=True
    shaped=0.814506 unshaped=0.814506 diff=-0.0 expected=0.0
    shaped=0.773781 unshaped=0.773781 diff=0.0 expected=0.0
  无进度刷分防护：passed=True progress_reward=0.0
  硬约束分离：passed=True (hard_violation 被 executor 硬谓词拦截，不进入 reward)
  代理审计（被黑奖励机）：passed=False, max_proxy_gain=2.2622
  代理审计（本文奖励机）：passed=True, max_proxy_gain=0.0

========================================================================
[Demo 3] 对偶权重闭环：抗饱和 + 死区（定义 19）
  lam 起点 0.5 → 结束 3.000；饱和窗口内冻结=True
  约束已满足（cost=0.05<budget=0.1）：lam 收敛到 0.000（死区防抖）

========================================================================
[Demo 4] 端到端：闭环块 + FMEA 降级重试 + 奖励审计（定义 18）
  approach  passed=True  steps=30 final_err=0.030 mode=none                     mitigation=none     reward=0.180
  grasp     passed=True  steps=45 final_err=0.064 mode=residual_error           mitigation=degrade  reward=-0.490
  carry     passed=True  steps=40 final_err=0.019 mode=none                     mitigation=none     reward=0.170
  terminal_q=q3 return=-0.1391 audit_events=5
  回合奖励契约不变性：passed=True diff=0.514425 expected=0.514425
========================================================================
```

### 结果解读

1. **闭环收益**：常值扰动下闭环稳态误差 0.0173，开环对照误差 11.3；大扰动 3 步内提前中止（`divergence_rho_violation`），验证「失败快、不拖 deadline」。
2. **安全边界与抗饱和**：`v_cap=0.3` 时 `max|v|=0.300` 严格不越界；位置边界 `max_p=2.105≤2.2`；抗饱和将稳态误差从 0.3933 降到 0.0004（同为 `a_max=0.6` 限幅）。
3. **奖励契约**：C1 塑形不变性残差 0（含重复事件延迟轨迹）；C2 重复事件 `progress_reward=0`；C3 硬约束不进奖励；C4 被黑奖励机的代理增益 2.2622 被检出，本方案 0.0。
4. **对偶闭环**：约束超限时 λ 升到上界且饱和窗口冻结（无 windup）；约束满足后在死区/泄漏下收敛到 0。
5. **端到端**：3/3 块通过（grasp 经 `residual_error → degrade → 延长恢复窗口重试` 成功），终态 q3；奖励契约在真实回合轨迹上仍满足 `diff=expected=0.514425`。

### 消融建议

A1 去内环（仅块末 verify）；A2 去 CBF（限幅/边界不投影）；A3 去抗饱和；A4 去提前中止；A5 去势能塑形（稀疏奖励）；A6 用被黑奖励（novelty/重复事件）；A7 去契约审计；A8 去对偶闭环（固定 λ）；A9 终端势能不为 0 / 近似 `Φ` 检验不变性边界。对比 tracking error、提前中止时延/误报、CBF 违规数、块失败率、deadline 超时率、C1 残差、代理增益、审计检出率与端到端完成率。

## 5. 本轮结论一句话

在 ERIM-EMBC 的块级可信生命周期内加入「PD+I 抗饱和 + CBF 安全过滤 + 收缩性提前中止」的块内闭环残差控制，并用「DFA 奖励机 + 势能塑形 + 约束分离 + 奖励契约审计 + 抗饱和对偶乘子」重构奖励设计，使控制器从「块间可信、块内开环、奖励手工打分」进化为「块内跟踪可证、失败提前截断、奖励稠密而不改序、约束闭环不 windup」的可审计闭环协作者。
