# DDAO-EMBC 产物：对话管理 + 动态避障 + 可信块生命周期的交互安全控制器

承袭第 1 轮 PR-EMBC（事件自动机 / FTO 地图 / 主动交互）、第 2 轮 ACMS-IG-EMBC（动作分块 / 块验证回滚）、第 3 轮 LD-ROS-EMBC（延迟水位线 / deadline / `ask_feasible`）与第 4 轮 ERIM-EMBC（可靠性预算 / FMEA / 伦理三级审查 / 哈希链审计 / 痛点挖掘），本轮产物在块级生命周期上新增：**对话信念与 VOI 触发**、**动态障碍预测可达集 + 块级时空安全包络 TSE + CBF 硬安全滤器**、**同意溯源与停止硬覆盖**、**近失记忆**。以下代码零第三方依赖，`python3 ddao_embc.py` 直接运行并通过全部自检。

## 1. Python 实现（完整可运行，已实测）

```python
{{CODE}}
```

## 2. 关键算法细节

### (1) 对话信念与 VOI 触发（定义 19–20 → `DialogueBelief` / `DialogueManager`）
信念维护 `intent ∈ {yield, assert, cooperate, stop, unknown}` 的分布，观测（`yield_signal / motion_yield / continue / timeout`）经似然表做贝叶斯更新；`cooperation_evidence` 仅在正向观测时上升，并据此有界调整社会裕度。`select_action` 先处理硬伦理同意需求，再检查 pending/回合预算/通道可行性，最后用 `VOI ≈ H(b) × threat` 与打断成本比较决定 ANNOUNCE 或 SILENCE；`register_turn` 消耗回合预算并设 pending，超时注入 `timeout` 观测并回到物理让行兜底。实测：高冲突+高熵时 `entropy=1.448` 触发 `ANNOUNCE`；观测让行信号后 `entropy=0.942, yield_prob=0.846`；无冲突/已解除时 `SILENCE`；人类不合作时超时后信念收敛到 assert（`entropy=0.551`）且零碰撞让行，时间与无对话让行相同（12.60s），没有额外风险或死等。

### (2) 动态避障：预测可达集、TSE 与硬安全滤器（定义 16–18 → `DynamicSafetyFilter`）
预测障碍占用 `O_j(Δ)` 并随提前量扩张不确定半径；安全距离含 robot/human 半径、硬底线 `ε_hard`、定位与速度不确定度，以及随合作证据有界下降的社会裕度（下限为硬底线）。`min_clearance` 沿当前速度外推检查最小间隙；`safe_command` 在预测冲突时输出零速让行，否则做一阶 CBF 半空间投影并限幅，投影后仍复检；`envelope_feasible` 是整个块时长内的 TSE 检查。实测：块 envelop(2→5.0, 3.0s) 对人类横穿 `feasible=False worst=-1.09`，人类停步让行后 `feasible=True worst=0.71`；CBF 投影把 `(1.00,0.00)` 修正为 `(0.15,0.00)`；对已侵入预测冲突的期望速度，安全层直接输出 `safe_u=(0,0), yielded=True`。

### (3) 同意溯源、停止硬覆盖与伦理预检（定义 22 → `verify_consent` / `ethics_preflight`）
`verify_consent` 要求明确肯定、无否定、且 ASR 置信度 `≥ 0.85` 才置 `consent_verified=True`；低置信/歧义/拒绝均不解锁硬伦理谓词。`ethics_preflight` 延续第 4 轮硬伦理：接触动作在人体近旁且无验证同意 -> `BLOCK_E1_CONSENT_REQUIRED`；经对话验证同意后 -> `R1_PASS_VERIFIED_CONSENT`；脆弱物体高速仍独立 `BLOCK_E2_FRAGILE_SPEED`。人类停止指令触发 `human_stop_override` 事件（安全侧硬覆盖）。实测 4 类回复：`可以，继续`(0.95)->verified；`ok`(0.45)/`不要`(0.95)/`嗯？`(0.90)->均未解锁；停止指令 `hard_override=True`。

### (4) 遮挡近失记忆与审计链（定义 22 → `NearMissMemory` / `AuditLog`）
遮挡区突现行人（检测时距 1.10m < 1.3m 预警带）记为近失：`margin_bonus=0.12, speed_cap=0.92` 并对齐第 4 轮痛点；同场景第二次运行最小间距由 1.10m 提升到 1.33m。审计链覆盖对话动作/观测、同意检查、停止覆盖、TSE 检查、近失与回合结果；未篡改 `verify=True`，`tamper_last` 后 `verify=False`。

## 3. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 |
|------|------------|------------|
| 预测可达集（每 tick）| `O(M·H/Δt)` | `O(M·H/Δt)` |
| CBF/安全滤器（每 tick）| `O(M)` | `O(M)` |
| 块 TSE 预检（每规划）| `O(K·M·L_c/Δt)` | `O(K)` |
| 信念更新（每观测）| `O(|Θ|)` | `O(|Θ|)` |
| VOI 选动作（每决策）| `O(|M|·|Θ|)` | `O(|M|)` |
| 同意溯源/停止检测 | `O(1)` | `O(1)` |
| 审计 append / verify | `O(|payload|)` / `O(N_rec)` | `O(N_rec)` / `O(1)` |
| 近失记忆 | `O(1)` | `O(|Mem|)` |

高频层由 `M·H/Δt` 主导，对话为事件驱动，主要延迟仍在 ASR/R2 人工；`ask_feasible`、回合预算、超时与 DEFER 提供兜底。

## 4. 验证方法与实测结果

```bash
cd /home/runner/work/xuen/xuen/workspace && python3 ddao_embc.py
```

实测输出摘要（与本文件代码一致）：

1. **Demo 1 对话与伦理**：初始 `entropy=1.448, yield_prob=0.300`；高冲突高熵 -> `ANNOUNCE (VOI=1.448, cost=0.15)`；观测让行信号后 `entropy=0.942, yield_prob=0.846, coop=0.70`；冲突解除后 -> `SILENCE`；同意溯源 4 用例分别为 verified / 低置信拒绝 / 明确拒绝 / 歧义拒绝；停止指令 `hard_override=True`；脆弱高速 `BLOCK_E2_FRAGILE_SPEED`；审计 9 条链完整 True。
2. **Demo 2 动态避障**：TSE 对人类横穿 `feasible=False worst=-1.09`，停步后 `True worst=0.71`；CBF 投影 `(1.00,0.00)->(0.15,0.00)`；冲突决策 `safe_u=(0.00,0.00) yielded=True clearance=-1.146`。
3. **Demo 3 横穿场景（种子 7）**：`none` 碰撞 `True`（min_dist=0.70，4.4s）；`yield` 碰撞 `False`（min_dist=1.32，12.6s，yielded_steps=25）；`ours` 碰撞 `False`（min_dist=2.10，10.7s，yielded_steps=6，对话 t=0.9 ANNOUNCE -> t=1.5 motion_yield）；`ours` 非合作行人碰撞 `False`（min_dist=1.32，12.6s，yielded_steps=25，entropy=0.551）。
4. **Demo 4 遮挡与审计**：首次遮挡突现 min_dist=1.10, near_miss=True，记忆 `occlusion:emergence=1, margin_bonus=0.12, speed_cap=0.92`；第二次 min_dist=1.33；审计 2 条链完整 True，篡改后 False。
5. **Demo 5 批量对照（每模式 40 回合，50% 合作/50% 非合作，种子 0..39）**：

| 模式 | 碰撞 | 合作场景均时 | 非合作场景均时 | 平均最小间距 |
|------|------|--------------|----------------|--------------|
| `none` | 40/40 | 4.40s | 4.40s | 0.70 |
| `yield` | 0/40 | 12.60s | 12.60s | 1.32 |
| `ours` | 0/40 | 10.75s | 12.60s | 1.69 |

**诚实说明**：以上是轻量离散仿真自检，用于验证机制闭环与数值趋势，不等于真实机器人/真人实验；真实验证需按第 6 节协议与留出场景进行，并报告置信区间与失败案例。

## 5. 消融与实验设计

- **对照**：B1=ERIM-EMBC（无动态避障/无对话）；B2=反应式避障（DWA/APF）；B3=预测式速度障碍/MPC 无对话；B4=脚本化对话+反应式；B5=保守让行无对话；B6=DDAO-EMBC（本方案）。
- **消融**：A1 无信念；A2 无 VOI（有冲突必问）；A3 无超时/回合预算；A4 无 TSE；A5 无同意溯源；A6 无停止硬覆盖；A7 无承诺迟滞；A8 无近失记忆；A9 无 CBF 仅停车。
- **指标**：碰撞率、硬安全裕度违例、最小间距、deadline 内任务成功率、完成时间、让行步数、对话回合数、不必要打断率、同意假接受/假拒绝率、硬伦理违规率、死锁率、舒适度、审计完整率与篡改检出率、近失复发率。
- **协议**：5 种子 × 10^4 场景回合，80/20 场景与人类策略留出，留一场景族测试，均值 ± 95% CI；对 `m_soc`、`θ_asr`、`λ_turn`、`ε_0/σ` 做敏感性分析；真机小样本做 Sim2Real 初探。

## 6. 本轮结论一句话

把「对话管理」从无状态问答升级为带信念、VOI、超时与同意溯源的交互策略，把「动态避障」从静态块验证升级为预测可达集 + 块级 TSE + CBF 硬安全滤器；对话只降低意图不确定性并协商合作，物理与伦理硬底线不可让渡，近失记忆与哈希链审计使 LLM-EMBC-AVD++ 从「能干活、抗延迟、可问责」进化为「会协商、可预测、遇动态人也能守住硬安全」的具身协作者。
