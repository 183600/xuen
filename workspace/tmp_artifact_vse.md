# VSE-EMBC 产物：视觉伺服闭环 + 续航安全余量与三约束联合预算的块级控制器

承袭第 1 轮 PR-EMBC、第 2 轮 ACMS-IG-EMBC、第 3 轮 LD-ROS-EMBC（deadline/延迟）与第 4 轮 ERIM-EMBC（可靠性预算/FMEA/伦理审查/哈希链审计/创新挖掘），在块生命周期上新增三项机制：**IBVS 视觉伺服 + 收敛证书 + 离群门控**、**SoC 能量账本 + 返航安全余量硬谓词**、**可靠性-时间-能量三约束联合预算分配**，并把能耗与视觉事件纳入审计与痛点。以下代码零第三方依赖，`python vse_embc.py` 直接运行并通过全部自检。

## 1. Python 实现（关键模块全文，已实测）

```python
__CODE__
```

## 2. 关键算法细节

### (1) IBVS 视觉伺服与证书（定义 16/17 → `VisualServo` / `CameraModel`）
以点特征交互矩阵 `L(s)=[[-f/Z,0,u/Z],[0,-f/Z,v/Z]]` 和阻尼最小二乘 `q=-λ L^† e` 构成闭环，`s_{t+1}=s_t+L(s_t)q_t Δt`。每步用预测新息 `ν=||s^meas-ŝ||` 门控：`ν>gate` 时拒绝观测、用预测推进（抗遮挡/误匹配）。停止条件为保守界 `b_T=||e^meas||+2σ_px ≤ ε_px`，输出 `ServoResult`（是否收敛、迭代数、真误差、界、拒绝离群数、Lyapunov 下降比、时间与能量）。实测 15% 离群率下：门控开启 6 次迭代收敛（残余 2.457 px、界 2.99 px、拒绝 3 次、0.60 s / 0.0400 Wh）；关闭门控 21 次迭代（0.792 px、2.10 s / 0.1400 Wh）。

### (2) 续航模型与返航余量硬谓词（定义 18/20 → `EnergyModel` / `Battery` / `guard_energy`）
`e_servo=P_servo·t_servo/3600`（240 W×0.1 s→0.006667 Wh/迭代），`e_chunk` 按块类型 {approach 0.12, grasp 0.10, carry 0.18, place 0.10, handoff 0.08} Wh，`e_wait(τ)=P_idle·τ/3600`（12 W）；返航余量 `E_res=e_base+γ·d_ret=0.30+0.02·d_ret`（25 m→0.800 Wh）。每次扣费前/后检查 `E_rem - e(a) ≥ E_res`，不满足即 `ENDURANCE_RETURN` 并写 `endurance_guard` 审计；`Battery.spend` 在扣费后若 `E_rem<E_res` 记违规。实测：剩余 0.830 Wh、余量 0.800 Wh 时，能量盲执行 grasp 后 0.683 Wh、违规 1 次；VSE guard 直接返回、违规 0。

### (3) 三约束联合预算分配（定义 19 → `JointBudgetAllocator`）
约束为对数可靠性预算 `Σ b_k(n_k) ≤ B=-ln R_target`、时间 `Σ c_k n_k ≤ C_dl`、能量 `Σ e_k n_k ≤ E_avail`；`c_k=t_action+N_servo^plan·t_servo`，`e_k=e_chunk+N_servo^plan·e_servo`。以当前资源使用比例作为自适应对偶价格 `(w_t,w_e)`，每轮给边际收益/加权成本 `η=(b_k(n)-b_k(n+1))/(w_t·Δt/C_dl+w_e·Δe/E_avail)` 最大的块加一次尝试；任一约束加不进去即标 blocked；若基础尝试已越界返回 `base_infeasible`，若贪心耗尽仍 `Σb>B` 返回 `reliability_unreachable`，控制器置降级因子 0.6。实测 `R_target=0.85`（B=0.1625）：充裕 (60 s, 2.00 Wh) 分配 {approach:2, grasp:3, carry:2, place:2, handoff:3}，用量 B=0.1435、t=32.40 s、e=1.900 Wh，feasible=True；能量紧 1.50 Wh 分配 {1,2,2,2,2}、B=0.2571、e=1.460 Wh → 不可行；时间紧 17 s 分配 {1,2,1,1,1}、t=16.20 s、B=0.5229 → 不可行；双紧 (20 s,1.50 Wh) 分配 {1,2,1,1,2}、t=18.90 s、e=1.087 Wh、B=0.4219 → 不可行（均触发降级）。

### (4) 续航感知 R2 等待与 FMEA 缓解（定义 21 + 第 4 轮定义 10 扩展）
`ask_feasible(wait_s)` 检查 `E_rem - P_idle·wait_s/3600 ≥ E_res`；实测剩余 0.900 Wh、等待 20 s（0.0667 Wh）→ True，剩余 0.820 Wh → False（DEFER）。FMEA 在 grasp 中保留 slip→swap_material、overgrip→degrade，新增 mislocalize→re_servo；通用表新增 visual_loss→re_servo（当视觉证书未通过时由 `visual_unconverged` 触发）；缓解按 RPN 降序诊断，超重试预算强制 escalate。

### (5) 审计与端到端生命周期（定义 22 → `VSEController` / `AuditLog`）
块流程：`plan`（联合预算 → 写 `joint_budget`）→ 每次尝试 `guard_energy`（写 `endurance_guard` 或继续）→ IBVS 伺服（扣能量）→ 执行与验证（扣能量）→ 失败 FMEA 缓解（写 `fmea_mitigation`）→ 写 `chunk_result`；`AuditLog` 为 SHA-256 哈希链（承袭定义 12），覆盖预算、伺服扣费、guard、FMEA 与结果。实测 Demo5：E_avail=2.00 Wh（初始 2.800 Wh）下 5/5 块通过（grasp 滑落→swap_material 重试），总伺服 32 次迭代，耗能 0.8933 Wh，剩余 1.9067 Wh（≥0.800 Wh 余量），违规 0，审计 19 条且 `verify()=True`。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|-----------|-----------|
| IBVS 每迭代 / 每块 | O(1) / O(T_max) | O(1) |
| 能量扣费 / guard | O(1) | O(1) |
| 联合预算分配（每回合）| O(K²·n_max) 朴素，堆可降 O(K·n_max·log K) | O(K) |
| 伦理审查 / FMEA | O(\|ℰ\|) / O(\|𝔉_k\|) | O(1) |
| 审计 append / verify | O(\|payload\|) / O(N_rec) | O(N_rec) / O(1) |

## 4. 验证方法

```bash
python vse_embc.py
```

应输出（实测通过）：
1. **Demo 1** 视觉伺服：门控开启 6 次迭代收敛（2.457 px / 界 2.99 px / 拒绝 3 离群 / 0.0400 Wh），门控关闭 21 次迭代（0.1400 Wh）；
2. **Demo 2** 三约束分配：充裕可行（B=0.1435≤0.1625，t=32.40 s，e=1.900 Wh）；能量紧/时间紧/双紧均判 `reliability_unreachable` 并给出部分分配；
3. **Demo 3** 返航余量硬谓词：能量盲执行后剩余 0.683 Wh、违规 1；VSE 返回、违规 0；
4. **Demo 4** R2 等待：0.900 Wh 可等 20 s，0.820 Wh 不可等（DEFER）；
5. **Demo 5** 端到端：5/5 块通过，32 次伺服迭代，0.8933 Wh，剩余 1.9067 Wh，违规 0，审计 19 条链完整。

消融建议：A1 无门控；A2 无返航硬谓词；A3 分配忽略能量；A4 固定伺服迭代不早停；A5 无 re_servo；A6 无续航感知 R2；A7 材料选择不加能量价格；A8 仅视觉/仅能量拆解。指标：任务完成∨安全中止率、返航余量违规率、每成功任务能耗、伺服迭代/时延、证书通过率与残余误差、mislocalize 率、重试次数、deadline 超时率、R2 DEFER 率、审计篡改检出率。

## 5. 本轮结论一句话

把视觉伺服编译为带收敛证书与离群门控的块内闭环，把续航编译为返航余量硬谓词与可靠性-时间-能量三约束联合预算，使 LLM-EMBC-AVD++ 从「坏了有预案、该问才动手」进一步进化为「看得准才动手、回得去才继续」的可信协作者。
