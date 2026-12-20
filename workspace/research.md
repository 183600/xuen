<!-- ARTIFACT:START -->
# 产物区 · R5 v6 · 新循环第 1 轮（2026-12-20）· 灵感词：**轻量化设计 / 边缘计算 / 力矩传感**

> 继承声明：继承 C0–C17、MiX-32、PV 三层原型栈与全部剪除纪律；本轮新增 **C18 WALP**、**C19 VTS**、**C20 AAP**，修正 **C14 EPCH v2 / C15 CAAG v2 / C17 MSO-RG v2**，撤回与真实证据冲突的假设。检索日期 2026-12-20。官方榜单仍是占位；TabTabTab 数据为第三方自报，不是官方排名。

## 0. 结论先行

1. **官方榜首仍是占位随机数据**：`leaderboard_data.json` 仍返回 `generated_from: gen_leaderboard.py`；「榜首 <30%」不能作为事实。首个真实公开数据点是 TabTabTab 的 **31.6% 成功率 / 52.1 步骤分**（2026-12-18 博客，第三方自报）。
2. **N 最可能是 8**：8 台 G1 并行约 4h；每任务 10 次 × 180s，覆盖 5 类泛化。README 仍要求参数化 N，容量规划按 N=8 压测。
3. **延迟=分数**：30Hz 下 16 步 chunk 只有 0.533s 运动；1s/次调用时运动占比约 34.8%，0.2s 时约 72.7%。这是本轮最被低估的杠杆。
4. **本轮主押注：C19 VTS + C14 EPCH v2**；C18 WALP 是延迟/成本引擎；C17 v2 是 N=8 服务织造；C15 v2 删除额外平滑。
5. **直接 torque 不可得**：API 观测目录与 HF 数据 features 都没有 torque；Dex1-1 电机内部有 1kHz torque 反馈但未暴露。VTS 是唯一合规力矩路线。
6. **4 抽头 WMA 已知**：机器人端 0.4/0.3/0.2/0.1 平滑 + IK 平滑；策略抖动 2mm@7–15Hz，97% 净运动通过。C20 做执行器感知训练，运行时不再加平滑。
7. **剪除**：N=3/4、跨机器人任务迁移、额外动作平滑、直接 torque 假设、占位榜数值。

## 1. 事实核查与新证据（2026-12-20）

| # | 事实 | 来源 | 设计含义 |
|---|---|---|---|
| 1 | 官方榜单仍「即将发布」；`leaderboard_data.json` 为 `gen_leaderboard.py` 随机占位（8 个模型、20.5%–29.7%） | https://unibot.unitree.com/leaderboard.html；https://unibot.unitree.com/leaderboard_data.json | 撤回所有占位榜数值推断；竞品分析转向公开复盘 |
| 2 | TabTabTab：8 台 G1 并行约 4h；每任务 10 次 × 180s，5 类泛化；31.6% / 52.1 | https://tabtabtab.ai/blog/unibot-challenge（2026-12-18） | N=8；320 episodes；延迟与 180s 硬约束 |
| 3 | 24 GPU（每机器人 2×H20 策略 + 1 orchestrator）；每次策略调用约 1s；FLUX 32 步计划按 16 步服务 | 同上 | 轻量化/边缘服务有 3–6× 空间；T_a=16 |
| 4 | 9B Qwen3.5 LoRA orchestrator 每 16 tick（约 0.5s）；选对子任务 93.7%；「完成判定」17%→90% 是瓶颈 | 同上 | C14 小头替代 9B 编排器；完成概率是关键 |
| 5 | 32 任务 whole-task prompt 0/100；subtask prompt 31/100（Pi0.5 仿真 ColorArrangement） | 同上 | C8 子任务提示升级 P0 |
| 6 | 训练 128k steps，约 21 天/8-GPU 机器；sqrt 数据采样；只用真实数据，sim replay 不迁移 | 同上 | 小团队走蒸馏/小模型；C13 v3 采用 sqrt 采样 |
| 7 | 4 抽头 WMA（0.4/0.3/0.2/0.1，newest first）；策略抖动 2mm@7–15Hz；97% 净运动通过；约 1 帧延迟 | 同上；https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py | 剪除额外平滑；C20 执行器感知 |
| 8 | 观测/动作 API：4 相机、双臂 7D、EE 6D、夹爪 1D、lower_body 15D、pivot 7D；无 torque | https://github.com/unitreerobotics/unibot_submission（README） | VTS 是唯一力矩路线；pivot 非零 |
| 9 | 32 套 HF 数据：33,276 episodes / 18,282,246 frames / 169.28h @30fps；HangCup 1,043 eps | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup（meta/info.json）；collection | 数据预算；HangCup features 无 torque |
| 10 | scored 14:30–18:00（210min）；unscored 11:00–12:00、20:00–21:00；capacity=1 | https://unibot.unitree.com/api/schedule/week | 与博客「约 4h」一致；debug 要抢 |
| 11 | 规则飞书文档仍不可读（空/tracking pixel） | Feishu ZH/EN（链接见 §7） | N、torque、换电、外部数据仍需邮件确认 |
| 12 | Dex1-1：90mm 行程、5–120N、1kHz、电机反馈 angle/velocity/torque/temperature；G1 约 2h / 9000mAh | https://www.unitree.com/Dex1-1；https://support.unitree.com/home/en/G1_developer/about_G1 | 力矩硬件存在但 API 不暴露；4h 评测需换电 |

## 2. 创新点清单 v6（全量台账）

> 记录规则：每项保留「动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险与回退」。C0–C13 继承并更新；C14–C17 修正；C18–C20 新增；剪除项在表后列出。

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C0 协议适配** P0 | 接口小错直接零分；N=8 | 只做协议语义层，不改模型；N 参数化；不假设 torque | README + 示例可复刻 | CPU；无数据 | 冻结 schema → PV-A' N=8 chaos → 所有提交前 gate | A1/A2/A8 语义未知；回退 joint 保守输出 + 邮件 |
| **C1 多时域 chunk 动作头** P0 | 一次输出整块，降低边界误差；延迟/反应平衡 | T_a=16 默认（博客：闭环低于 16 失败；32 步计划按 16 步服务）；horizons 8/16/32；按 180s 进度选型 | 公开 VLA/flow matching 可行 | 1–8 GPU；官方数据 | pilot 6 任务 → E1 选 T_a/λ_h → 全量 | 延迟/误差；回退 T_a=16 单 horizon |
| **C2 延迟/批处理** P0 | 1s→0.3s；8 端口并发 | 共享 backbone + 动态 batching + 优先级；并入 C18/C17 | 工程成熟 | CPU/GPU profiling | E4 压测；记录 P50/P99/抖动 | batch 过大/抖动；回退 N=1 逐端口 |
| **C3 verifier** P0/P1 | 候选 chunk 选择 | 只在接触/低置信时 verify；与 C18 draft-verify 合并；1s 延迟下 N 候选太贵 | PV-B 离线排序可先验证 | GPU；PV-B 数据 | E2 AUC；高置信跳过 | 代理分布偏；回退 N=1 |
| **C4 边界监控** P1 | 检测阶段切换/接触失败/异常 | 并入 C14/VTS；只做日志与恢复触发 | PV-B 可做 | GPU/CPU | E3 标定 FPR/AUC | 误报/漏报；回退关闭恢复 |
| **C5 动作空间** P1 | joint/ee 选择与语义安全 | joint 默认；ee 仅在验证后启用 | 官方接口支持 | debug/邮件 | 先 joint；debug 验证 ee | ee 语义误读零分；回退永久 joint |
| **C6 检索** P2 | 复用相似成功动作/技能 | latent top-k 检索作为候选/提示；延迟高 | 数据索引可构建 | CPU/内存 | E4 top-1 误差/耗时 | 分布偏移/延迟；回退不启用 |
| **C7 恢复对** P1 | 成功演示缺失败/恢复样本 | VTS 触发重抓；状态匹配合成恢复对 | 缝合/过滤可行 | GPU；CPU 索引 | 生成→守门→C14/C13 来源槽 | 物理不可行；回退 r_rec=0 |
| **C8 子任务提示** **P0 升级** | 32 任务 whole-task 0/100 vs subtask 31/100 | 统一子任务词表；5 条改写；与 C14 共享标签 | 32 task info 可解析；纯 CPU | CPU | 解析 score_steps → 词表 → A/B | 模板过拟合；回退只用任务名 |
| **C9 外部数据** P2 | 若政策允许补数据/预训练 | 合规前提的额外来源 | 待规则确认 | 外部数据/授权 | 先邮件确认；不确认默认关闭 | 违规风险；回退只用官方 |
| **C10 长线学习** P2 | 跨轮持续改进 | 轮间离线复盘，不做在线更新 | 需多轮结果 | 日志/评测 | 本轮只保留日志字段 | 分散主线；回退冻结 |
| **C12 归档项** P2 | R2 低优先候选 | 继承 R2 设计，不重开 | 未评估 | 不分配 | 仅保留编号 | 注意力分散；默认不做 |
| **C13 MiX-32 v3** P0 | 数据配比决定上限；169h；2–11h/task | sqrt 采样；子任务提示；5 改写；排除示例；真实数据优先（sim replay 不迁移） | 纯 CPU 可落地 | CPU <30min；~0.2GB 索引 | 审计→索引→pilot→全量 | 弱标签/泄漏；回退均匀+无 boost |
| **C14 EPCH v2** **P0 主押注** | 9B 编排器完成判定瓶颈（17%→90%）；<10ms | 策略 backbone 上的 1–5M 小头；输入 VLM 特征+proprio+VTS；输出子任务/完成/接触/推进；非 9B LLM | 弱监督可行；<10ms | 1 GPU 数小时–1天；pilot 标注 | 标签→校准→离线→debug→门控 | 标签噪声/过自信；回退只记录不门控 |
| **C15 CAAG v2** P0 硬护栏 | 零接口错；N=8；健康哨兵 | **删除额外平滑**；加延迟 SLO + VTS 卡死检测 + 端口隔离 | 纯工程，确定性强 | CPU；无训练 | schema/防火墙/端口/日志→PV-A'→runbook | 过度裁剪伤动作；回退只修非法 |
| **C16 SBEI v2** P1 | 4h/2h 电池；热/GPU 预算 | 换电/重连 runbook + 延迟预算；非主押注 | profiling + soak | CPU/GPU 监控 | 4h soak；模拟换电 | 降载掉分；回退 full |
| **C17 MSO-RG v2** **P0 服务底座** | N=8；24 GPU 公开方案；并发/隔离 | **删除跨机任务迁移**；改为共享 backbone + per-port state + batching + failover + 可观测 | 纯工程 + 轻量调度 | 8 GPU/1–2 节点；PV-A' | 预检→端口→batching→chaos→M1 | 并发/绑定顺序；回退一进程/端口 |
| **C18 WALP** **P0 新增** | 延迟=分数；35%→70% 运动占比；24 GPU→8 GPU | 按「180s 进度/每 GPU 成本」优化；小模型+低分辨率+T_a=16+缓存/推测式 chunk；latency-in-the-loop | 蒸馏 + 开源教师；8 GPU 可做 | 8 GPU 训练；8 GPU 服务；33k eps | baseline→profile→distill→serve→E4 | 小模型掉分；回退大模型+异步预取 |
| **C19 VTS** **P0 新增主押注** | 无 torque/tactile；抓取/滑移/卡死 | PD 残差 + 夹爪停滞 + EE 跟踪误差；输出校准接触概率；<1ms；不改 API | 离线可算；弱标签；小模型 | CPU/1 GPU；33k eps | 残差→标签→训练→校准→集成 | 残差混淆/时间对齐；回退夹爪阈值 |
| **C20 AAP** P1 新增 | 4 抽头 WMA；策略抖动 2mm@7–15Hz | filter-aware training；不在运行时加平滑；可选 1 帧 delay shift | 滤波器已知；可微 | CPU/GPU 训练 | 验证滤波→训练→E6 | 评测端滤波不一致；回退关闭 |
| **PV-A' 接口 mock** P0 | 本地拦截接口/并发/语义错 | N=8 动态端口；pivot/token/语言/网络 chaos；无 torque 探针 | README 可复刻 | CPU | E0：10k episodes 零拒绝、零串扰 | mock≠真机；回退 PV-C debug |
| **PV-B latent 代理** P0 | 无真机时的低成本机制排序 | 冻结视觉特征 + EE/gripper，前向预测；只排序不报绝对值 | 可行 | GPU 1–2 天 | 训练→保真门→E7 | 保真门失败；回退直接 debug |
| **PV-C' 最小提交** P0 | 把假设变实测；debug-first | 先 unscored 校准，再 scored；torque 探针；结果矩阵复盘 | 有 slot，capacity=1 | 评测 slot；C0+C1+C15 | E8：T-1 网络测试→debug→scored→复盘 | slot/网络/规则未知；回退不依赖 debug |

**剪除/撤回（v6 明确）**：
- 撤回：所有来自占位榜单的数值推断、难度排序、竞品对比结论；「榜首 <30%」前提。
- 剪除：固定 N=3/4（改为 N=8 容量规划 + 参数化端口）；跨机器人任务分配/迁移（评测端控制任务）；块边界/全局额外动作平滑（机器人已有 4 抽头 WMA）；直接 torque 假设（API 不暴露）；把示例 episode 当验证集；未经验证的 ee 模式上线。
- 继承削除：软自适应分块、自适应 N、步骤分头、尾部专攻、跨 episode 记忆、路由/任务专攻。
- 不重开：C11（历史空号/空位）。

## 3. 新机制设计

### 3.1 C18 · WALP：Wall-clock-Aware Lightweight Policy

**目标**：最大化 `Progress(180s)`，约束 P99 延迟与 GPU 预算；不以「更大模型」为目标。

**一阶延迟模型**（假设「执行 chunk → 等推理 → 再执行」串行；若评测端流水线化，数值会更好，需 debug 实测）：

| T_a @30Hz | 执行时长 | L=1.0s 运动占比 | L=0.5s | L=0.3s | L=0.2s | L=0.1s |
|---|---:|---:|---:|---:|---:|---:|
| 8 | 0.267s | 21.1% | 34.8% | 47.1% | 57.1% | 72.7% |
| 16 | 0.533s | 34.8% | 51.6% | 64.0% | 72.7% | 84.2% |
| 32 | 1.067s | 51.6% | 68.1% | 78.0% | 84.2% | 91.4% |

- 180s 内有效运动时间：T_a=16、L=1.0s → 约 63s；L=0.2s → 约 131s。**同样的策略，快 5 倍调用可多出约 68s 运动时间**。
- T_a 不能无限大：博客说闭环低于 16 步会失败；T_a=32 反应慢，接触阶段不利。默认 16，接触阶段可降到 8。

**架构**：
```
obs ──> [共享轻量 backbone 0.5–2B] ──> [动作头 T_a=16]
           │                              │
           ├──> [C14 EPCH 头: 子任务/完成/接触] ──> 门控/重规划
           ├──> [C19 VTS: 残差/接触] ──> 接触门控/健康
           └──> [计划缓存 32 步] ──> 每 16 步刷新；draft/verify
```

**训练**：
1. 教师：开放 3B VLA 或 WAM；学生：0.5–2B；动作 chunk 蒸馏（flow matching 或 L1）+ 特征蒸馏。
2. 辅助损失：C14 子任务/完成/接触；C19 接触预测；C20 滤波后动作一致性。
3. 延迟增强：随机丢帧/延迟观测（0–3 帧），让策略对推理空转鲁棒；按「180s 进度」选 checkpoint。
4. 数据：C13 v3 sqrt 采样；子任务提示；5 条语言改写；排除示例 episode。

**服务**：
- 共享 backbone + 每端口 adapter/state；动态 batching；对即将到期的端口优先；缓存 32 步计划，每 16 步刷新；draft 小模型每步出候选，大模型每 k 步 verify。
- 目标：N=8 下 P99 <300ms；8 端口 ≤8 GPU（1 GPU/端口）或 4 GPU + batching；显存留 20% 余量。

**伪代码**：
```
on_request(port, obs):
    state = port_state[port]
    if cache[port].valid and not contact_gate(obs, state):
        return cache[port].next_chunk
    draft = student(obs, state)
    if need_verify(obs, state):
        chunk = teacher.verify(draft, obs)
    else:
        chunk = draft
    cache[port] = chunk
    return chunk
```

**通过线**：P99 <300ms @ N=8；180s 进度 ≥ 基线；0 ACTION REJECTED；显存 < 单卡/双卡；无跨端口串扰。

**风险与回退**：小模型在 5 类泛化掉分 → 保留大模型 fallback + 异步预取；低分辨率丢失细粒度（Ethernet/挂锁）→ 腕相机高分辨率/任务自适应；推测式 chunk 复杂 → 先单模型 + 缓存，再加 draft/verify。

### 3.2 C19 · VTS：Virtual Torque Sensing

**目标**：在没有 torque/tactile 输入的情况下，从 action-observation 残差得到校准的接触信念。

**数学**：关节 j 的 PD 控制下，外部力矩代理为
```
e_j(t)   = q_cmd,j(t) - q_obs,j(t)
ė_j(t)   = e_j(t) - e_j(t-1)
τ̂_j(t)   = Kp,j * e_j(t) + Kd,j * ė_j(t)
```
夹爪：
```
e_g(t) = g_cmd(t) - g_obs(t)
ġ_obs(t) = g_obs(t) - g_obs(t-1)
grasp  ~ (e_g 增大) and (|ġ_obs| 小) and (持续 k 帧)
slip   ~ (e_g > eps) and (ġ_obs < -eps_slip)
stuck  ~ (|e_j| > eps_e) and (|q̇_obs,j| < eps_v) for k 帧
collision ~ ||τ̂_arm|| 尖峰且无法用加速度解释
```
- Kp/Kd 可用 G1 控制参数或数据拟合；也可只用按关节标准化的残差 `r_j = e_j / σ_j`，避免绝对力矩标定。
- 4 抽头 WMA 会引入约 1 帧滞后；计算残差前先对命令历史应用同样的滤波，或把滞后作为特征。

**特征**（约 31–40 维）：
- 14 个手臂关节残差 + 残差导数 + 绝对值/符号；
- 2 个夹爪残差 + 夹爪速度；
- 15 个 lower_body 残差（base 扰动/碰撞）；
- 动作幅值、关节速度/加速度、阶段 one-hot、任务 embedding；
- 可选：VLM 特征（若与 C14 共享）。

**标签**：
- 抓取：夹爪闭合后 EE 上升/物体随动（成功演示）；弱标签；
- 滑移：闭合时 `g_obs` 回退；可从演示中自动挖；
- 碰撞：残差尖峰 + 动作方向突变；弱标签；
- 卡死：命令不跟随（博客的夹爪故障）；少量人工/日志；
- 自监督：预测未来 k 帧夹爪状态/EE 位移/episode 成功，作为辅助任务。

**模型**：2 层 GRU/MLP，0.1–1M 参数；CPU <0.1ms；温度校准；输出 `p_grasp / p_slip / p_stuck / p_collision`。

**集成**：
- C14：接触/抓取概率作为输入；完成判定要求 `p_grasp` 稳定；
- C15：卡死哨兵；连续 k 帧 `p_stuck` 高 → 告警/单臂降级/记录证据；
- C7：`p_slip` 高 → 重抓/回退；`p_grasp` 低 → 重新接近；
- C18：接触阶段缩短 chunk/提高刷新率；自由空间用长 chunk。

**通过线**：抓取 AUC >0.9；滑移召回 >0.8 @ FPR<5%；卡死检测 <0.3s；无任务回归；<1ms。

**风险与回退**：残差混淆（摩擦/重力/滞后）→ 按关节/任务标准化、相对变化、保守阈值；时间对齐 → 用 stacked obs + 命令历史；滤波不一致 → 先关闭滤波补偿，只用夹爪阈值；无真力矩 → 不报绝对力值，只报概率。

### 3.3 C20 · AAP：Actuator-Aware Policy

**目标**：让策略生成「经过机器人 4 抽头 WMA 后仍然正确」的命令，避免策略与执行器互相打架。

**滤波模型**（newest first）：
```
y_t = 0.4*x_t + 0.3*x_{t-1} + 0.2*x_{t-2} + 0.1*x_{t-3}
```
- 30Hz 下群延迟约 1 帧；2Hz 保留 92%；7–15Hz 只保留 20–32%。
- 训练损失：
```
L = || WMA(A_hat) - A_target || + λ * smoothness(A_hat) + μ * ||A_hat||_2
```
其中 `WMA` 可微；`A_target` 为数据 action（若数据已过滤，则先确认是否需要再过滤）。
- 推理：输出原始 `A_hat`，机器人执行 WMA；**不再加任何运行时平滑**。
- 可选：1 帧 delay shift（把目标前移 1 步）补偿群延迟；只在 debug 验证后启用，不做逆滤波。

**验证**：
1. 用数据 action 回放 WMA，比较与观测的滞后/幅值；确认数据 action 是否已过滤；
2. debug 中对比「滤波感知」与「无滤波」的方向反转率、加加速度、成功率；
3. 若评测端滤波与 `xr_teleoperate` 不一致，关闭 C20。

**通过线**：方向反转率/加加速度下降 ≥30%；成功率不回归；无额外延迟。

**风险与回退**：滤波参数/评测端不一致 → 关闭；双重过滤 → 先确认数据 action 语义；逆滤波放大噪声 → 不做。

### 3.4 C14 · EPCH v2：轻量隐式编排器

**目标**：用 <10ms 的小头替代 9B orchestrator 的「完成判定」职能；不追求 93.7% 的子任务选择（那可由 C8 提示 + 策略本身承担），而是把「现在做到哪、是否完成、是否抓稳、下一步会不会推进」变成可校准概率。

**输入**：VLM 最后一层特征（或小 adapter）、proprio（双臂/夹爪/EE/lower_body）、C19 VTS 特征、动作 chunk 统计、语言 embedding。

**输出**：
- `p_subtask`：当前子任务/阶段（来自 32 任务 `score_steps` 的统一词表）；
- `p_done`：当前子任务完成概率；
- `p_contact / p_grasp / p_slip`：来自 VTS 的接触信念；
- `p_advance`：下一步会推进的概率。

**标签**：
- 32 任务 `score_steps` 给出子任务序列；
- 夹爪开合事件 + EE 轨迹给出阶段边界；
- 6 个 pilot 任务人工抽检；其余任务弱标签；
- 失败/恢复片段由 C7 提供负例。

**训练**：多任务交叉熵/BCE；类别不平衡；温度校准；按任务分层采样；ECE 监控。

**推理与门控**：
- `p_done` 高且 `p_contact` 稳定 → 切换子任务提示/重规划；
- `p_contact` 低且处于抓取阶段 → 触发重抓（C7）；
- `p_stuck` 高 → C15 告警；
- 高置信时跳过 verifier（C3），降低延迟；
- 低置信时回退固定子任务序列/不门控。

**通过线**：阶段 F1≥0.8；完成 AUC≥0.85；ECE≤0.1；<10ms；无任务回归。

**风险与回退**：标签噪声 → 人工抽检 + 保守阈值；分布偏移 → 只在 pilot 任务启用；过自信 → 校准 + 滞回；无增益 → 只记录，不门控。

### 3.5 C17 · MSO-RG v2：N=8 服务织造

**目标**：在评测端控制任务顺序的前提下，稳定服务 N 个端口；不假设可以跨机器人迁移任务。

**架构**：
```
             ┌── port 8765 ── state_0 ──┐
obs/action ──┼── port 8766 ── state_1 ──┼── 共享 backbone + 动态 batching
             ├── ...                    │
             └── port 8765+N-1 ─ state_N ┘
                          │
                    C15 防火墙 / C19 健康 / 日志
```

- 每端口独立 `reset()`、动作历史、计划缓存、C14 隐状态；不得跨端口共享。
- 共享 backbone + 每端口 adapter/LoRA（可选）；动态 batching；对即将到期的端口优先。
- GPU 预算：8 端口 × 1 GPU 或 4 GPU + batching；目标 <24 GPU；显存留 20%。
- 健康：端口心跳、token 重校验、重连、VTS 卡死、OOM 降级。
- 观测：每端口 JSONL（延迟、拒绝、回退、VTS、阶段、GPU）；token 只存哈希/后四位。

**混沌测试**：N=1/2/4/8；交错 reset；并发请求；断连/重连；token 篡改；pivot 全零；NaN/Inf；OOM；模拟换电。

**通过线**：0 ACTION REJECTED；0 跨端口串扰；恰好 N 端口；P99 <300ms；故障切换 <30s；4h soak 无泄漏。

**风险与回退**：并发/批处理延迟 → 优先级队列 + 小 batch；端口绑定顺序未知 → 端口对称、无机器人专属假设；共享 backbone 故障 → 一进程/端口 fallback；显存不足 → 量化/小模型。

### 3.6 C15 · CAAG v2：可信动作治理

**服务合同**：`Σ = {ACTION REJECTED=0, NaN/Inf=0, 恰好 N 端口, P99≤预算, 重连≤30s, 0 跨端口串扰}`。

**Preflight**：
1. 读取 metadata（control_space/obs_delta_indices/image_resize/action_chunk_size/token）；
2. 绑定恰好 N 个连续端口；逐端口健康检查；失败 fail-fast；
3. 32 任务语言各发 dummy obs；检查动作 keys/shape/dtype/有限性/token；
4. 按 schedule API 确认 slot；T-1 20:00 北京时间前完成网络测试；记录 health。

**动作防火墙**：
- 键/形状/dtype/有限性/token；
- 范围裁剪（训练数据分位）；pivot 非零（用任务先验/上一有效 chunk）；
- **不做块边界平滑、不做全局平滑**；
- 非法时回退上一有效 chunk/安全保持；记录 `fallback_count`。

**健康哨兵**：
- C19 卡死检测：连续 k 帧命令不跟随 → 告警；可选单臂降级；
- 夹爪卡死：`g_cmd` 闭合但 `g_obs` 不变 → 告警并记录证据（供官方重跑）；
- 端口心跳/重连/token 重校验。

**可观测**：每端口 JSONL；延迟 P50/P99、拒绝原因、回退、VTS、阶段、GPU；异步写盘，不阻塞动作路径。

**通过线**：10k 随机 episode + chaos 0 拒绝/0 NaN/0 串扰；恰好 N 端口；4h soak；重连 <30s；nominal `fallback_count=0`。

**风险与回退**：裁剪过严 → 分位阈值 + kill switch；回退保持动作本身可能失败 → 只对非法/极端值用；日志开销 → 异步/采样。

## 4. 实验计划 v6

| ID | 内容 | 通过线 | 依赖/备注 |
|---|---|---|---|
| E0=PV-A' | N=8 动态端口 + chaos + 10k episodes + 32×5 语言 + token/pivot + 无 torque 探针 | 0 拒绝/0 NaN/0 串扰；恰好 N 端口；P99 在预算 | 任何提交前 |
| E1 | C13 v3 + C1：sqrt 采样、子任务提示、T_a=16/32、5 改写、示例排除 | 多时域不劣于单时域；选出 T_a；holdout 干净 | A5/A13/A9 |
| E2 | C19 VTS 离线：残差特征、抓取/滑移/卡死标签 | 抓取 AUC>0.9；滑移召回>0.8@FPR<5%；卡死<0.3s | 6 pilot 任务 |
| E3 | C14 EPCH 离线：阶段/完成/接触；校准 | F1≥0.8；完成 AUC≥0.85；ECE≤0.1；<10ms | E2 特征 |
| E4 | C18 延迟台架：T_a/分辨率/相机数 vs P99；180s 进度 | P99<300ms@N=8；进度≥基线；显存达标 | 1–2 节点 |
| E5 | C17 8 端口混沌：并发/隔离/断连/OOM | 0 拒绝/0 串扰；恰好 N；故障切换<30s | E0/E4 |
| E6 | C20 滤波回放：方向反转/加加速度/成功率 | 抖动下降≥30%；成功率不回归 | 验证评测端滤波 |
| E7=PV-B | latent 代理保真门；只排序变体 | 门通过后才用；不报绝对值 | 可选 |
| E8=PV-C' | debug-first：torque 探针、滤波验证、VTS/C14 小规模真机 | 拿到实测结论；零接口错；矩阵复盘 | 抢 unscored slot |
| E9 | scored 单变量 A/B：VTS/C14/C18/C20 | 相对基线正收益且可复现；否则回退 | E8 后 |
| E10 | 4h soak + 模拟换电/重连 + 8 端口 | 无 OOM/泄漏；重连<30s；P99 稳定 | N=8 |
| E11 | VTS 触发重抓/恢复对照 | 抓取失败恢复率提升；无回归 | C7 |
| E12 | 最终冻结/回退版本 | C15 兜底；C14 可关；C18 可回大模型 | 提交前 |

## 5. 资源与时间表 v6（6 周，按实际 slot 调整）

- **资源**：8 GPU 训练（蒸馏/微调）；8 GPU 服务（1 GPU/端口）或 4 GPU + batching；33k episodes / 169h；CPU 数据索引 <30min；无需额外传感器；评测 slot 以 API 为准。
- **Week 1**：C15/PV-A' N=8；C19 残差与标签；C8 子任务词表；C13 v3 审计；邮件问规则/torque/N/换电。
- **Week 2**：C18 baseline + 延迟台架；C14 标签/训练；C17 服务骨架；C19 小模型。
- **Week 3**：C18 蒸馏；C14 校准；C17 batching/隔离；E2/E3/E4；T-1 网络测试；抢 unscored。
- **Week 4**：debug（torque 探针/滤波/VTS/C14）；首个 scored；矩阵复盘；C20 滤波感知。
- **Week 5**：C7 恢复；C18/C14 单变量 A/B；C17 8 端口 chaos；4h soak。
- **Week 6**：最终 scored；冻结回退版本（C14 关、C18 大模型、C15 只修非法）；复盘。

## 6. 风险登记 v6

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| VTS 残差混淆（摩擦/重力/滞后） | 高/高 | 按关节/任务标准化；相对变化；校准；人工抽检 | 只用夹爪阈值；关闭 VTS 门控 |
| C18 小模型在 5 类泛化掉分 | 中高/高 | 蒸馏 + 子任务提示 + 数据增强；保留教师 fallback | 回退大模型 + 异步预取 |
| C17 8 端口并发/绑定顺序 | 中/高 | 端口对称；动态 batching；混沌测试；fail-fast | 一进程/端口；N 参数化 |
| C20 评测端滤波不一致 | 中/中 | debug 验证；训练/推理可开关 | 关闭 C20 |
| 直接 torque 假设错误 | 已确认不可得/高 | VTS；邮件/探针确认额外观测键 | 只用 VTS |
| 4h/2h 电池与换电 | 中/高 | 换电/重连 runbook；4h soak | 服务进程保持；per-port reset |
| 占位榜误当真实竞品 | 已发生/高 | 撤回数值；只用公开复盘与自己的矩阵 | 禁止占位数字进入决策 |
| 相机 FOV/映射不匹配 | 中/高 | debug 视频对比；固定保守映射 | 交换映射重提；只用一个头相机 |
| 子任务提示过拟合 | 中/中 | 5 改写；跨任务统一词表；A/B | 回退任务名 |
| 错过 T-1 网络测试 | 中/高 | 日历提醒；提前联系 WeChat/Discord | 立即联系官方补救 |

## 7. 来源清单（检索日期 2026-12-20）

- 赛事主页/挑战页：https://unibot.unitree.com/ ；https://unibot.unitree.com/challenges.html （32 任务、169h、32k episodes、五泛化轴）
- 榜单：https://unibot.unitree.com/leaderboard.html （「即将发布」）；https://unibot.unitree.com/leaderboard_data.json （`generated_from: gen_leaderboard.py`，占位随机数据）
- 时段：https://unibot.unitree.com/api/schedule/week （2026-12-20：scored 14:30–18:00；unscored 11:00–12:00 / 20:00–21:00；capacity=1）
- 提交接口 README：https://github.com/unitreerobotics/unibot_submission （观测/动作目录、N 端口、metadata、token、§6）
- TabTabTab 赛后博客（第三方自报，非官方排名）：https://tabtabtab.ai/blog/unibot-challenge （2026-12-18；8 台 G1、4h、10×180s、5 条件、31.6%/52.1、24 GPU、1s/call、FLUX 32→16、9B orchestrator、17%→90%、0/100 vs 31/100、128k steps/21 天、4 抽头 WMA、夹爪故障）
- 滤波器源码：https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py
- 评测端 IK/滤波参考：https://github.com/unitreerobotics/unitree_IL_lerobot/blob/main/unitree_lerobot/eval_robot/robot_control/robot_arm_ik.py
- 数据集：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；HangCup：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （meta/info.json：1,043 eps、30fps、无 torque）
- Dex1-1：https://www.unitree.com/Dex1-1 （90mm、5–120N、1kHz、angle/velocity/torque/temperature 反馈）
- G1 支持页：https://support.unitree.com/home/en/G1_developer/about_G1 （约 2h、9000mAh、Jetson Orin 可选）
- 官方规则文档（本轮不可读）：中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
- 联系：`challenge_support@unitree.com`；官网 WeChat/Discord（网络测试）
- 说明：TabTabTab 数据为第三方自报，不能当作官方榜首；官方榜单/规则以登录页面与邮件回复为准。

## 8. 一句话押注 + 当前方案最大风险

**押注：C19 VTS × C14 EPCH v2——用 30Hz 动作-观测残差构造虚拟力矩/接触信念，驱动 <10ms 的隐式阶段-完成头，替代 9B 编排器并为 C18 轻量边缘策略提供接触门控；在不增加传感器、不重训大模型的前提下，同时改善抓取可靠性、步骤推进和 8 端口服务成本。**

**最大风险：VTS 的残差会被跟踪滞后、摩擦、重力与 4 抽头滤波混在一起；若离线可分性不足或真机门控引入回归，则回退到「夹爪停滞阈值 + 不门控」，C18 回退大模型 + 异步预取，C17 回退一进程/端口。**
<!-- ARTIFACT:END -->
<!-- IDEA:START -->
# 新循环 · 第 1 轮：轻量化设计 × 边缘计算 × 力矩传感（继承 R4 v5 / C0–C17）

> 时间：2026-12-20。确认：用户所指为宇树科技「UniBot 世界挑战赛」（unibot.unitree.com），不是其他同名 UniBot；以下按此展开。
>
> 检索方式：webfetch 官网 challenges / leaderboard / leaderboard_data.json / schedule API / submission README / HF `meta/info.json` / Unitree 产品与支持页；curl 读取 `xr_teleoperate` 滤波器源码；TabTabTab 赛后博客用 r.jina.ai 抓全文。本轮不是推倒重来：保留 C0–C17、MiX-32、PV 三层原型栈与剪除纪律，新增 C18–C20，修正 C14/C15/C17，撤回与真实证据冲突的假设。

## 0. 先纠错：这轮最重要的五个发现

### 0.1 官方榜首仍是占位，但出现了首个真实第三方数据点

- `leaderboard.html` 仍是「即将发布 / Coming Soon」；`leaderboard_data.json` 仍返回 `generated_from: gen_leaderboard.py`，8 个模型名和 20.5%–29.7% 是随机占位。**「榜首成功率 <30%」不能作为事实前提。**
- 但 TabTabTab 2026-12-18 的赛后博客给出了一个真实自报结果：**平均步骤分 52.1，成功率 31.6%**，在杭州用 8 台 G1 完成评测。这不是官方榜单，也不能证明他们是榜首，但足以说明「<30%」不是本届的真实上限。
- 结论：竞品分析从「占位榜数值」转向「公开赛后复盘 + 自己的 debug 矩阵」。TabTabTab 的复盘是本轮最有价值的一手证据。

### 0.2 N 最可能是 8，不是 3/4

- 博客明确：评测当天 **8 台 G1 并行约 4 小时**；每台机器人各自调用参赛者的推理服务；他们为 8 台机器人准备了 24 张 GPU（每台 2 张 H20 跑策略 + 1 张跑 orchestrator）。
- README 仍说 N 由官方另行公告，示例 N=3 只是示例。因此实现必须参数化，但容量规划、压测、端口隔离都按 **N=8** 做，不能再按 N=3/4 估算。
- 这也直接改写 C17：评测端控制任务顺序和机器人分配，参赛者不能跨机器人迁移任务；C17 应从「任务分配/迁移」改为「N 端口服务织造」。

### 0.3 延迟不是体验问题，是分数问题

- 博客：每次策略调用约 **1 秒**（端到端），FLUX 一次规划 32 步但只向机器人返回 16 步，让机器人每约 0.5 秒重新请求；另一半请求走缓存计划。
- 每个 episode 上限 **180 秒**；30Hz 下 16 步 chunk 只有 0.533 秒运动。若「执行 chunk → 等推理 → 再执行」是串行的，运动时间占比 = 0.533/(0.533+1.0) ≈ **34.8%**；也就是说 180 秒里只有约 63 秒在动。若把每次调用压到 0.2 秒，占比升到 **72.7%**（约 131 秒在动）。这是本轮最被低估的分数杠杆。
- 博客还明确说：UniBot 是「最真实」的 benchmark 之一，因为它在真实环境里按 wall-clock 计时，而常见仿真 benchmark 不惩罚策略延迟。这句话直接支持「轻量化 + 边缘计算」作为主攻方向。

### 0.4 「力矩传感」不能直接拿来做，但可以「虚拟」出来

- API 观测目录只有 4 路图像、双臂关节位置、EE pose、夹爪开度、lower_body、language；**没有 torque**。HF 数据集 features 也没有 torque（HangCup `meta/info.json` 已核对）。
- Dex1-1 夹爪电机内部确实以 1kHz 反馈 angle/velocity/**torque**/temperature，但评测 API 不暴露；G1 关节同理，不能假设能拿到。
- 可行路线是 **VTS（Virtual Torque Sensing）**：用「上一 chunk 的命令动作」与「当前观测状态」的跟踪残差，按 PD 控制律反推外部力矩代理：`τ̂ ≈ Kp(q_cmd − q_obs) + Kd(q̇_cmd − q̇_obs)`；夹爪用 `g_cmd − g_obs` 的停滞/滑移。它能检测抓稳、滑落、碰撞、关节/夹爪卡死，且不需要新传感器。
- 博客里唯一的硬件故障就是「右夹爪被命令闭合但观测一直半开」，他们靠命令-观测对比发现并让官方重跑。这正好是 VTS 的最小可行验证场景。

### 0.5 「额外动作平滑」应剪除，改为执行器感知

- 博客 Appendix C：机器人端对每条手臂命令做 **4 抽头加权滑动平均**（0.4/0.3/0.2/0.1，newest first），并有 IK 的关节变化惩罚；策略输出抖动约 2mm@7–15Hz，但 97% 的净运动仍通过，7–15Hz 抖动被压到 20–32%，约 1 帧延迟。
- 因此 C15 里「块边界再平滑」是错误方向：机器人已经平滑了，再加一层只会增加延迟、削弱接触动作。正确做法是 C20：把 4 抽头滤波器建进训练/回放，让策略生成「过滤后仍然正确」的命令；运行时不再加平滑。

## 1. 本轮检索到的新事实（按影响排序）

| # | 事实 | 来源（检索 2026-12-20） | 对选题的影响 |
|---|---|---|---|
| 1 | 8 台 G1 并行约 4h；每任务 10 次 × 180s，覆盖 5 类泛化；真实结果 31.6% / 52.1 | TabTabTab 博客（2026-12-18） | N=8；延迟与 180s 是硬约束；「<30%」前提撤回 |
| 2 | 24 张 GPU（每机器人 2 张 H20 策略 + 1 张 orchestrator）；每次策略调用约 1s；FLUX 32 步计划按 16 步服务 | 同上 | 轻量化/边缘服务有 3–6× 成本与延迟空间 |
| 3 | 9B Qwen3.5 LoRA orchestrator 每 16 tick（约 0.5s）选子任务；选对 93.7%，但「步骤是否完成」从 17% 提升到 90% 是瓶颈 | 同上 | C14 隐式阶段-完成头有直接证据；可替代 9B 编排器 |
| 4 | 32 任务下 whole-task prompt 0/100，subtask prompt 31/100（Pi0.5 仿真 ColorArrangement） | 同上 | C8 子任务提示升级为 P0；C14 训练标签同源 |
| 5 | 训练 128k steps，约 21 天/8-GPU 机器；按 sqrt(数据量) 采样；只用真实数据，sim replay 不迁移 | 同上 | 小团队必须走蒸馏/小模型，不能照搬大训练 |
| 6 | 4 抽头 WMA（0.4/0.3/0.2/0.1）；策略抖动 2mm@7–15Hz；97% 净运动通过 | 博客 + `xr_teleoperate` 源码 | 剪除额外平滑；C20 执行器感知训练 |
| 7 | 观测/动作 API：4 相机、双臂 7D、EE 6D、夹爪 1D、lower_body 15D、pivot 7D；无 torque | submission README | VTS 是唯一力矩路线；pivot 非零 |
| 8 | 32 套 HF 数据：33,276 episodes / 18,282,246 frames / 169.28h @30fps；HangCup 1,043 eps | HF `meta/info.json`（继承 + 本轮复核） | 数据预算与采样；无 torque 字段 |
| 9 | scored 14:30–18:00（210min）；unscored 11:00–12:00、20:00–21:00；capacity=1 | `/api/schedule/week` | 与博客「约 4h」一致；debug 要抢 |
| 10 | 官方榜单仍是占位随机数据 | `leaderboard.html` / `leaderboard_data.json` | 竞品数值推断继续冻结 |
| 11 | 规则飞书文档仍不可读（空/tracking pixel） | Feishu ZH/EN | N、torque、换电、外部数据仍需邮件确认 |
| 12 | Dex1-1：90mm 行程、5–120N、1kHz、电机反馈 torque；G1 约 2h / 9000mAh | Unitree 产品页/支持页 | 力矩硬件存在但 API 不暴露；4h 评测需换电 |

## 2. 三个灵感词的重新解释

### 2.1 轻量化设计：不是「小模型」而已，而是「按 wall-clock 优化」

- 传统 VLA 追求 per-step 误差或仿真成功率；UniBot 的分数是 180 秒内完成了多少评分步。**同样一个策略，推理快 3 倍，可能多做 2–3 倍的动作**。
- 轻量化设计因此包含四层：
  1. **模型层**：0.5–2B 学生模型（SmolVLA/GR00T 小版本/蒸馏 WAM），而不是 9B+ 编排器 + 大 WAM；
  2. **输入层**：`image_resize` 到 240×320，选 2–3 路相机（头 + 双腕），用 `obs_delta_indices` 只传必要帧；
  3. **动作层**：T_a=16 的 chunk（博客：闭环低于 16 会失败；32 步计划按 16 步服务），缓存计划 + 小模型 draft/大模型 verify 的「推测式 chunk」；
  4. **训练层**：把推理延迟/丢帧作为数据增强，按「180 秒内进度」而不是「单步 MSE」选 checkpoint。
- 这不是纯工程：它改变了训练目标与评估协议，是本轮 C18 的核心。

### 2.2 边缘计算：N=8 的服务织造，而不是 24 张 GPU 的堆叠

- TabTabTab 的 24 GPU 方案对小团队太重；但他们的「每机器人一条 lane」证明了两件事：并发是真实的，状态隔离是必须的。
- 边缘计算的机会：
  - 把 8 个端口放在 **1–2 台 8-GPU 节点**上，共享 backbone + 每端口 adapter/state，动态 batching；
  - 目标 **P99 <300ms**（而不是 1s），把运动时间占比从 35% 提到 70%+；
  - 在评测城市/场馆附近部署，减少网络 RTT；同时保留远程镜像与日志；
  - 运行时健康哨兵：命令-观测残差检测卡死夹爪/关节，及时告警并切换策略。
- 这对应 C17 v2（N 端口服务织造）+ C18（轻量策略）+ C19（健康哨兵）。

### 2.3 力矩传感：没有 torque 输入，就用「虚拟力矩」把接触变成可计算信号

- 直接力矩不可得；但 30Hz 的 action-observation 对是免费的力觉代理。对每个关节：
  - `e_j = q_cmd,j − q_obs,j`，`ė_j`；
  - `τ̂_j = Kp,j e_j + Kd,j ė_j`（Kp/Kd 可用 G1 控制参数或数据拟合；也可只用归一化残差）；
  - 夹爪：`e_g = g_cmd − g_obs`，`ġ_obs`；
  - 判据：抓稳（e_g 增大且 g_obs 平台）、滑落（闭合时 g_obs 回退）、碰撞（||τ̂_arm|| 尖峰）、卡死（|e| 大且 |q̇|≈0 持续 k 帧）。
- VTS 的输出不是「多少牛」，而是校准后的 `p_contact / p_grasp / p_slip / p_stuck / p_collision`。这足够驱动 C14 的阶段完成、C15 的健康哨兵、C7 的恢复重抓。
- 如果官方允许额外观测键（待邮件/探针确认），VTS 可以直接升级为真力矩；在此之前，它是唯一合规路线。

## 3. 从证据推出的瓶颈排序

1. **延迟/空转**：1s 调用 vs 0.533s chunk；180s 上限；运动占比 35%。这是最被低估、也最适合小团队的杠杆。
2. **步骤完成/阶段推进**：9B 编排器的瓶颈不是「选哪个子任务」（93.7%），而是「什么时候算完成」（17%→90%）。C14 用 <10ms 的头解决同一问题。
3. **接触/抓取验证**：没有 torque/tactile；夹爪卡死只能靠人看。VTS 把命令-观测残差变成接触信念。
4. **泛化**：5 类条件；相机 FOV 不匹配会让策略几乎不可用（博客）；子任务提示在 32 任务下是生死线（0/100 vs 31/100）。
5. **服务可靠性**：8 端口、4h、硬件故障、重连、状态隔离。C17 v2。
6. **训练算力**：21 天/8 GPU 的重训练不可复制；蒸馏 + 小模型 + 高效数据采样是唯一现实路径。

## 4. 新想法如何长出来（C18–C20 + 修正 C14/C15/C17）

### 4.1 C18 WALP：Wall-clock-Aware Lightweight Policy

- 动机：延迟直接吃 180s；TabTabTab 用 24 GPU/1s 调用，仍有 31.6%；若把调用压到 0.2–0.3s，等效任务时间可翻倍。
- 差异：不以「更大模型」为目标，而以「每 180s 的评分步进度 / 每 GPU 成本」为目标；训练时注入延迟/丢帧，推理时缓存 + 推测式 chunk。
- 关键设计：
  - 学生模型 0.5–2B，从开放教师（3B VLA 或 WAM）蒸馏；
  - 头 240×320 + 双腕 240×320（或 320×240），2–3 相机；
  - T_a=16；缓存 32 步计划，每 16 步刷新；小 draft 每步出候选，大模型每 k 步 verify；
  - 服务端共享 backbone + 每端口 state，动态 batching；目标 P99 <300ms。
- 通过线：N=8 下 P99 <300ms；180s 进度不低于基线；0 ACTION REJECTED；显存 <单卡/双卡。

### 4.2 C19 VTS：Virtual Torque Sensing

- 动机：无 torque/tactile；抓取与插入任务需要接触反馈；夹爪卡死需要检测。
- 差异：不新增传感器、不改 API；用 PD 残差 + 夹爪停滞 + EE 跟踪误差，输出校准的接触/抓取/滑移/卡死概率；<1ms。
- 关键设计：
  - 特征：14 个手臂关节残差 + 2 个夹爪残差 + 15 个 lower_body 残差 + 残差导数 + 动作幅值 + 阶段 one-hot；
  - 标签：夹爪开合事件、成功演示的抓取段、滑移（闭合时 g_obs 回退）、碰撞（残差尖峰）、卡死（命令不跟随）；弱监督 + 少量人工抽检；
  - 模型：2 层 GRU/MLP，0.1–1M 参数；CPU <0.1ms；
  - 集成：C14 输入、C15 健康哨兵、C7 重抓触发、C18 接触门控（接触时缩短 chunk/提高刷新率）。
- 通过线：抓取检测 AUC >0.9；滑移召回 >0.8 @ FPR<5%；卡死检测 <0.3s；无任务回归。

### 4.3 C20 AAP：Actuator-Aware Policy

- 动机：机器人已有 4 抽头 WMA + IK 平滑；策略抖动 2mm@7–15Hz，97% 净运动通过；额外平滑是负收益。
- 差异：把已知执行器滤波建进训练/回放，让策略生成「过滤后仍正确」的命令；不在运行时加平滑；可选 1 帧延迟补偿。
- 关键设计：
  - 训练时对预测 chunk 应用 WMA，再算损失；或对数据 action 做同样的过滤以对齐；
  - 用 debug 验证评测端滤波是否与 `xr_teleoperate` 一致；不一致则关闭；
  - 不做逆滤波（放大噪声），只做 filter-aware training + 可选 delay shift。
- 通过线：方向反转率/加加速度下降，成功率不回归；否则回退到无滤波建模。

### 4.4 C14 EPCH v2：轻量隐式编排器

- 动机：TabTabTab 的 9B orchestrator 每 0.5s 跑一次，选子任务 93.7%，但「完成判定」是瓶颈；这正是一个小头可以做的事。
- 差异：不训练 9B LLM；在策略 backbone 上加 1–5M 参数的头，输入 VLM 特征 + proprio + VTS，输出 `p_subtask / p_done / p_contact / p_advance`；<10ms；与策略同步，不需要额外 0.5s 循环。
- 关键设计：
  - 标签：32 任务 `score_steps` 给出子任务序列；夹爪事件/EE 轨迹给出阶段边界；6 个 pilot 任务人工抽检；其余任务弱标签；
  - 训练：多任务 + 校准（temperature scaling）；类别不平衡；
  - 推理：`p_done` 高且 `p_contact` 稳定 → 切换子任务提示/重规划；`p_contact` 低且处于抓取阶段 → 触发重抓；`p_stuck` 高 → 告警；
  - 回退：固定子任务序列 / 不门控，只记录。
- 通过线：阶段 F1≥0.8；完成 AUC≥0.85；ECE≤0.1；<10ms；无回归。

### 4.5 C17 MSO-RG v2：N=8 服务织造

- 动机：N=8、4h、24 GPU 的公开方案；评测端控制任务，参赛者只服务端口。
- 差异：删除「跨机器人任务分配/迁移」；改为「共享 backbone + 每端口隔离状态 + 动态 batching + 优先级 + 故障切换 + 可观测」。
- 关键设计：
  - 恰好 N 个连续端口（8765..8765+N−1），每端口独立 reset/state；
  - 共享模型 + 每端口 adapter/缓存；动态 batching；对即将到期的端口优先；
  - GPU 预算：8 端口 × 1 GPU 或 4 GPU + batching；目标 <24 GPU；
  - 健康：VTS 卡死检测、端口心跳、重连、token 重校验；
  - 混沌：N=1/2/4/8，交错 reset、并发、断连、OOM。
- 通过线：0 ACTION REJECTED、0 跨端口串扰、恰好 N 端口、P99 <300ms、故障切换 <30s。

### 4.6 C15 CAAG v2：可信动作治理（删平滑）

- 保留：preflight（metadata/token/N 端口/32 语言/网络测试）、动作防火墙（键/形状/dtype/有限性/范围/pivot 非零）、端口隔离、JSONL 日志、fail-fast。
- 删除：块边界平滑、全局动作平滑（机器人已有 4 抽头 WMA）。
- 新增：延迟 SLO、VTS 健康哨兵、卡死夹爪告警/单臂降级、日志中记录 VTS 与阶段。
- 通过线：0 拒绝、0 NaN、精确 N 端口、4h soak、重连 <30s。

## 5. 分诊与剪除

| 项 | 本轮定位 | 理由 |
|---|---|---|
| C19 VTS | P0 主押注 | 无 torque 下唯一的接触信号；直接服务抓取/恢复/健康 |
| C14 EPCH v2 | P0 主押注 | 9B 编排器的瓶颈证据；<10ms 小头可替代 |
| C18 WALP | P0 主推 | 延迟=分数；8 端口/24 GPU 的 3–6× 空间 |
| C17 v2 | P0 服务底座 | N=8；删任务迁移；共享 backbone + 隔离 |
| C15 v2 | P0 硬护栏 | 零接口错；删平滑；加健康哨兵 |
| C8 子任务提示 | P0 升级 | 32 任务 0/100 vs 31/100，成本极低 |
| C13 v3 | P0 数据底座 | sqrt 采样、子任务、169h、排除示例 |
| C1/C2/C3 | P0/P1 | T_a=16；延迟/批处理；接触时才 verify |
| C16 v2 | P1 | 4h/2h 电池；换电/热/GPU 预算，非主押注 |
| C4/C5/C6/C7 | P1/P2 | C7 与 VTS 结合；C6 检索延迟高，暂缓 |
| C9/C10/C12 | P2 | 合规/长期项，无新证据 |
| 旧「N=3/4」「跨机任务迁移」「额外平滑」「直接 torque」「占位榜数值」 | 剪除/撤回 | 与真实证据冲突 |

## 6. 最大风险与验证顺序

- **最大风险**：VTS 的残差会被跟踪滞后、摩擦、重力、4 抽头滤波混在一起；C18 的小模型可能在 5 类泛化上掉分；C17 的 8 端口并发可能超时。
- 验证顺序：
  1. VTS 离线：在 33k episodes 上算残差，检查抓取/滑移/卡死标签可分性；先在 6 个 pilot 任务上做；
  2. C14 离线：阶段/完成标签 + 校准；<10ms；
  3. C18 延迟台架：测 T_a/分辨率/相机数 vs P99；用「180s 进度」选型；
  4. C17 8 端口混沌：并发/隔离/故障；
  5. debug（若有 slot）：探针 torque 键、验证滤波、VTS/C14 小规模真机；
  6. scored：单变量 A/B；无正信号即回退。
- 任何机制没有 debug/矩阵正信号，不进 scored 主线；C15 兜底动作合法性。

## 7. 下轮待核实

1. 邮件 `challenge_support@unitree.com`：N 的公告方式；是否允许额外观测键（torque/velocity）；scored episode 数/重复次数/聚合公式；换电/重连语义；外部数据政策；unscored 是否开放结果 viewer；§6 是否计分。
2. unscored 探针：在 `obs_delta_indices` 里声明一个 torque 键，看评测端是否发送/拒绝；同时测真实 per-call latency 与 chunk 执行是否串行。
3. 32 个 HF 数据集逐一核对 features（是否有 torque/velocity）与示例 episode；HangCup 已确认无 torque。
4. 评测端 4 抽头滤波是否与 `xr_teleoperate` 完全一致；IK 平滑参数。
5. 相机映射/分辨率/FOV 与训练数据的对应；左右腕相机是否必须。
6. 8 端口的端口绑定顺序、token 是否每端口一致、换电后是否重连。

## 8. 一句话押注

**押注 C19 VTS × C14 EPCH：用 30Hz 动作-观测残差构造虚拟力矩/接触信念，驱动 <10ms 的隐式阶段-完成头，替代 9B 编排器并为 C18 轻量边缘策略提供接触门控；这是在不增加传感器、不重训大模型的前提下，同时改善抓取可靠性、步骤推进和 8 端口服务成本的最低成本路径。**
<!-- IDEA:END -->