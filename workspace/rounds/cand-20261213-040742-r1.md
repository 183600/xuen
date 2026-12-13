# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v14 · AXIS-MIX+CF-SIM+EDGE（创新点清单 v5）

> 本产物区继承 U13（LITESAFE+M+J+RV，v13），在 U13 基础上做一次**主押注迁移**：从「信号层精修」转向「数据侧泛化 + 仿真侧反事实 + 推理侧算力分层」。新增 I17 五轴分层数据配比（AXIS-MIX）、I18 反事实仿真数据引擎（CF-SIM）、I19 边缘算力阶梯（EDGE-LADDER）；I14 R-VAD 降级为可靠性层，I15/I16 保留为 I19 的契约底座，I11' 冻结；I1/I2'/I3/I4/I5/I6→I17/I7/I8/I9/I10/I12/I13 继承。每条含 动机 / 与现有方案差异 / 技术可行性 / 落地步骤 / 风险；新增条目附【形式化】。事实底座 F1–F17 见想法区 §0（检索于 2026-12-13）。

---

## 0. 方案概览：AXIS-MIX + CF-SIM + EDGE-LADDER

一句话：**训练侧用 I17 把官方 32 任务按五轴分层重加权、按质量/多样性采样，并用 I18 从真实场景反事实生成轴定向数据（sim gate 用不计分真机调试把关）；推理侧用 I19 把算力分成“安全层/小快策略/大 VLA/世界模型验证器”四级，小快策略常驻、大模型只在子目标边界与高不确定时升级，TTL/A-BUS 保证过期块不执行、三端口共享不串扰。**

```
训练侧（离线，1–2×A6000/4090）：
  官方 32 任务 (33,276 eps / ≈169h) ──► I17 轴代理标注（位置/干扰物/背景/未见物品/人类干扰）
        │                                   ├─ 两级组 DRO 重加权 + 质量/多样性采样
        │                                   └─ 140 个 Dex1 辅助数据 ──► 异构适配器 ──► 小比例预热/退火
        └─► I18 real2sim（3DGS/NeRF + 资产库）──► 反事实生成（换物体/背景/干扰/位姿/人扰）
              └─► 轨迹重定向 + WMA-0 筛选 ──► sim gate（不计分真机 debug 探针）──► 接受/拒绝

推理侧（在线，N=3 端口）：
  port 8765..8765+N-1 ──► A-BUS（I16：QoS/端口隔离/心跳）
    ├─ tier 0 安全层：JSG I12（≤0.1ms）+ I9 软避让（≤1ms）+ I3 沙盒（<1ms）
    ├─ tier 1 快策略：I1/I10 蒸馏 0.3–0.5B INT8（10–30Hz chunk，每端口常驻）
    ├─ tier 2 大 VLA：WLA-1.0/π0.5 级 3–7B（1–2Hz，子目标边界/高熵/OOD/恢复时升级）
    ├─ tier 3 验证器：WMA-0 未来预测 + 轻量 value head（异步、advisory）
    └─ 调度：多端口 continuous batching + 优先级（deadline+不确定性）+ TTL（I15）
```

| 条目 | 名称 | 对应灵感词 | 状态 |
|---|---|---|---|
| I1 | 轻量 VLA 主干 + 块级流水线服务 | 低成本方案 | 继承（→ tier 1） |
| I2' | 关节空间直驱跟踪 | 关节空间控制 | 继承 |
| I3 | 动作沙盒整流器 | 安全交互 | 继承 |
| I4 | 扰动反射 3.5 | 情感语音 | 继承（安全层） |
| I5 | 感知降载工程 | 低成本方案 | 继承（tier 1 前置） |
| I6 | 数据配方 | 低成本方案 | **升级为 I17** |
| I7 | 步骤分导向行为设计 | 创新点 | 继承（与 I19 协同） |
| I8 | 置信度自适应执行 | 低成本方案 × 创新点 | 继承（升级为 tier 触发） |
| I9 | ee 软避让 + 时间参数化 | 运动规划 | 继承 |
| I10 | 教师-学生自蒸馏 | 低成本方案 × 多模态大模型 | 继承（tier 2→1） |
| I11 | 语言条件画像/语气头 | 用户画像 × 情感语音 | **I11' 语气头冻结；基础语言条件保留** |
| I12 | 关节空间硬安全层 JSG | 关节驱动 | 继承 |
| I13 | 残差-速度模态 + 接触头 | 多模态大模型 × 关节驱动 | 继承（辅助头） |
| I14 | R-VAD 残差声学前端 | 情感语音 | **降级为可靠性层** |
| I15 | 期限感知推理服务 | 实时推理 | 继承（I19 契约底座） |
| I16 | A-BUS 实时中间件 | 中间件 | 继承（I19 契约底座） |
| **I17** | **五轴分层数据配比 AXIS-MIX** | **数据配比** | **新增 ★ 主押注** |
| **I18** | **反事实仿真数据引擎 CF-SIM** | **仿真到现实** | **新增 ★ 主押注** |
| **I19** | **边缘算力阶梯 EDGE-LADDER** | **边缘计算** | **新增 ★ 支撑** |

---

## 1. 创新点详细设计

### I17 五轴分层数据配比 AXIS-MIX ★新增（对应「数据配比」，治瓶颈⑫⑬）

**动机**：F14 显示 32 任务数据量已均衡（970–1533 eps/任务），数据量与成功率基本无关（episodes +0.22、frames −0.09、长度 −0.13、榜单时长 0.00；Pearson n=32）。F12/F13 显示 top-8 20.5–29.7%，最难任务 17.7%，高方差任务 sd 8–10。继续堆同分布数据不会提升；真正的杠杆是**轴覆盖、难例、反事实**。

**与现有方案差异**：I6 是手工配方（任务均衡 + 简单增广）；I17 是**可优化、可消融、可验证的配比策略**：轴代理标注 → 两级组 DRO 重加权 → 质量/多样性采样 → 辅助数据适配 → 真机探针验证。它不改模型结构，只改“看什么数据、看多少”。

**技术可行性**：轴代理全部来自已有数据（DINOv2/CLIP 特征、检测器、本体位姿、语言名词），无需新采集；DRO 与采样在单卡 A6000 上可完成；辅助数据适配器是一次性脚本工程。合规模式（仅官方数据）下 I17 仍成立。

**【形式化：符号定义】**
- 轴代理：z_i = (z_pos, z_dis, z_bg, z_obj, z_hum) ∈ Z；z_pos = 物体初始位姿在可达域的分箱；z_dis = 干扰物数量/类别；z_bg = 首帧 DINOv2/CLIP 聚类；z_obj = 类别 leave-one-out；z_hum = 光流异常/任务元数据。
- 两级组：任务组 g_task = task（32 组）；轴组 g_axis = (axis, bin)（5×B 组，B≤5，跨任务共享，解决稀疏）。
- 组风险：R_g(θ) = E_{P_g}[ℓ(θ;x,a)]；DRO：min_θ [ max_{g_task} R_{g_task}(θ) + λ·max_{g_axis} R_{g_axis}(θ) ]。
- 指数权重：w_g ← w_g·exp(η·R_g)/Z，η∈[0.01,0.1]；组数 |G|≈32+25，样本效率可控。
- 配比：p_i ∝ q_i·d_i / (n_task^α·n_axis^β)；q_i=质量分（动作二阶差分平滑度+成功标签+相机清晰度），d_i=多样性分（DINOv2 特征 k-center 距离）；α,β 由 E19 消融。
- 辅助数据门控：domain classifier AUC>0.8 ⇒ 混合比×0.5；gradient cosine<0 ⇒ PCGrad 投影（arXiv:2006.04131）。

**【算法步骤】**
1. 离线轴标注：对 32 任务逐 episode 计算 5 轴代理；人工抽检 5%，报告代理噪声；小组与父组合并（最小样本数 50）。
2. 组 DRO 训练：先任务均衡 warmup 1–2 epoch，再开 DRO；每 200 step 更新 w_g；权重上限 5×，防单组过拟合。
3. 质量/多样性采样：q_i 用动作二阶差分 + 成功标签 + 相机质量；d_i 用 DINOv2 特征 k-center；每 epoch 重算一次。
4. 辅助数据适配：v2.1/v3.0 schema → canonical schema；相机 key 映射（head_stereo_left/right → cam_left_high/right_high，wrist_left/right → cam_left_wrist/right_wrist）；缺失腕相机用 mask/dropout；joint/ee 用 FK/IK 转换；30fps 重采样；domain token 区分来源。
5. 验证：轴分层 held-out（每任务每轴留 1 bin）；worst-group success；与真机 debug probe 的 Spearman；E19/E22 门。

**【复杂度分析】**：轴标注离线一次性（32×≈1000 episodes，DINOv2 特征几分钟/任务）；DRO 权重更新 O(|G|)；采样 O(N log N)；训练开销 <5%；推理零开销。辅助数据适配是一次性脚本。

**【正确性论证】**
- DRO 的 minimax 性：有限组、有界损失下，指数权重 DRO 收敛到 minimax 最优的 O(sqrt(log|G|/n)) 邻域（Sagawa et al., ICLR 2020, arXiv:1911.08731）；两级组把 |G| 从 800 降到 ≈57，保证样本效率。
- 轴代理的单调性：若代理与真实轴正相关（E19 报告 Spearman），worst-group 风险下降可迁移到真实轴；代理噪声用 5% 抽检 + 保守分箱（合并小箱）控制。
- 配比的可识别性：p_i 的对数线性形式使 α,β 可通过小规模消融识别；不做“拍脑袋比例”，避免不可复现。

**【已知风险】**
- **R62（本轮最大风险之一）**：轴代理标签噪声/外部数据合规性——代理错分导致 DRO 加权错；140 个辅助数据可能违反“仅官方数据”规则；合成数据是否允许也待确认。缓解：代理抽检 + 保守分箱；提供**合规模式**（仅官方数据 + 轴重加权/质量/多样性）与**增强模式**（+辅助数据 + 合成数据），规则确认前默认合规模式；辅助数据只做预训练、不做最终微调。
- R63：辅助数据负迁移（v2.1 schema/相机缺失/动作空间差异）→ 小比例预热 + 退火 + domain token + PCGrad；E22 一票否决。
- 组稀疏/人扰轴缺失：小组与父组合并 + 最小样本数 50 + 权重上限；人扰轴在官方训练集可能缺失，I17 只做评估，I18 补生成。

### I18 反事实仿真数据引擎 CF-SIM ★新增（对应「仿真到现实」，治瓶颈⑫）

**动机**：F17 显示官方已开源 `unitree_sim_isaaclab`（Isaac Sim 6.2/Isaac Lab 3.0，G1-D Dex1，与真机同 DDS，home/supermarket/factory，支持数据采集/回放/生成/RSI）与 `UnifoLM-WMA-0`（world-model-action，simulation engine + policy enhancement，开放权重）。仿真基础设施已就绪；缺的是**官方场景/物体的真实重建**与**轴定向反事实**。

**与现有方案差异**：不是“再做一个更真实的仿真器”，而是**在官方 sim 上补一层 real2sim + 反事实算子 + sim gate**；不是“无脑 domain randomization”，而是**按五轴定向生成、按真机探针验收**。WMA-0 同时用作生成器与筛选器。

**技术可行性**：官方 sim 与 WMA-0 均已开源；3DGS/NeRF 重建 10–30 min/场景（A6000）；Isaac 数据生成 10–50 Hz；WMA-0 视频生成秒级、异步；1–2 张 GPU 可承担。4 路相机只重建桌面可见区域，不追求全场景。

**【形式化：符号定义】**
- 场景 S = (物体集 O, 背景 B, 光照 L, 布局 P)；real2sim 重建 R(S) 用 4 路 RGB 的 3DGS/NeRF（桌面区域），物体用 SAM/CLIP 分割 + 资产库 A（Objaverse/GSO/EGAD + 官方物体扫描）。
- 反事实算子 T = (T_pos, T_dis, T_bg, T_obj, T_hum)：位姿重采样、干扰物增删、背景/光照替换、未见物体替换、人类干扰（SMPL 动画 + 外力）。
- 轨迹重定向：τ' = Retarget(τ, ΔSE3, IK, collision-free)；抓取段 gripper pose 对齐，放置段支撑面约束。
- sim gate：接受 D_syn ⇔ (i) Spearman(sim,real) ≥ ρ0=0.6；(ii) 真机 debug Δsuccess ≥ δ0=+2pt（95% CI 下界>0）；(iii) 官方验证集 Δ≥−1pt。
- 合成比例：r_t = min(r_max, r_0 + k·t)，r_max≤0.3；每轮只替换 ≤10% 真实数据；真实数据为主。

**【算法步骤】**
1. 场景重建：对官方 32 任务选 8–12 个代表场景（覆盖最难/高方差/高相关任务），4 路相机做 3DGS/NeRF；桌面区域精度优先；物体用 SAM/CLIP 分割 + 资产库对齐。
2. 反事实生成：按五轴均匀采样 T；每个真实 episode 生成 1–3 个反事实变体；WMA-0 预测未来视频，筛掉物理不合理（穿模/瞬移/物体消失）样本。
3. 轨迹重定向：EE 轨迹 SE(3) 变换 + IK + 碰撞检查；失败则回退到 sim 内 RSI 重采集。
4. sim gate：选 8–12 个代表任务（覆盖最难 + 高方差 + 高相关），用不计分单任务调试跑 20–50 次/任务；计算 Spearman 与 Δsuccess（bootstrap 95% CI）。若 debug 配额不足，优先保证最难/高方差 4–6 个任务 × 20 次，并报告 CI 宽度；仍不足则只做离线失败分析，不把 sim 结论当训练依据。
5. 数据混合：通过 gate 的合成数据进 I17 的配比器；未通过则只做难例挖掘/失败分析，不进训练。

**【复杂度分析】**：3DGS 重建 ~10–30 min/场景；渲染 480×640 ~100 FPS；Isaac 生成 ~10–50 Hz；WMA-0 视频生成 ~秒级/段（异步）；存储每任务 1–3k 合成 episode，~几十 GB；总体 1–2 张 GPU 可承担。debug probe 20–50 次/任务 × 8–12 任务，按配额分层抽样。

**【正确性论证】**
- domain randomization 的覆盖论证：若合成分布 Q 在五轴支撑上覆盖真实分布 P，则 R(P) ≤ R(Q) + d_H(P,Q) + λ（Ben-David 域适应界）；d_H 不可直接算，用 domain classifier 的 proxy A-distance 估计，作为 gate 辅助指标。
- sim gate 的统计保证：用 debug probe 的配对样本做 bootstrap；要求 95% CI 下界 >0，控制假阳性；Spearman 保证 sim 与真机同序，避免“sim 提升、真机下降”。
- 轨迹重定向的可行性：SE(3) 变换 + IK 保持任务语义；碰撞检查保证物理可行；WMA-0 一致性筛选去除不合理未来。

**【已知风险】**
- **R61（本轮最大风险）**：sim-real gap / 负迁移——合成数据可能“sim 真、真机差”。缓解：sim gate 一票否决 + 小比例 curriculum + 真实数据为主 + 逐轴消融；不达标则 I18 降级为“难例挖掘/失败分析”，不进入训练。
- 4 路相机重建覆盖不足（背面/遮挡）→ 用资产库 + 生成先验补全；只重建桌面可见区域。
- WMA-0 生成慢/幻觉 → 异步、只做筛选不做控制；以 Isaac 物理仿真为主，WMA-0 为辅。
- 人类干扰真实性不足 → 先用外力扰动 + SMPL 近似；E20 单独报告人扰轴增益。
- 合成数据合规性未知 → 规则确认前默认不进训练，只用于难例分析/验证。

### I19 边缘算力阶梯 EDGE-LADDER ★新增（对应「边缘计算」，治瓶颈⑭）

**动机**：F12 显示 top-8 模型 0.5B–7B；F17 的 WLA-1.0 是 6B；F7 要求 N=3 端口共享后端；F8 记录延迟。所有步骤都用 6B 模型，三端口延迟必然吃紧；所有步骤都用 0.4B 模型，成功率上限低。需要**按步骤难度分配算力**。

**与现有方案差异**：I1/I10 是“一个学生模型 + 双缓冲”；I19 是**多级算力 + 不确定性触发 + 多端口调度**；I15/I16 提供 TTL/QoS 契约，I19 提供“何时升级/降级”的策略。它不是“更大模型”，而是“把大模型用在刀刃上”。

**技术可行性**：0.45B INT8 在 A6000 上 ~10–30ms/chunk；6B FP16/INT8 ~150–400ms；continuous batching/paged attention 成熟；WMA-0 异步秒级；1×A6000 48G 或 2×4090 可承受三端口。默认单模型配置（early-exit/自适应去噪），多模型阶梯仅在规则允许时启用。

**【形式化：符号定义】**
- tier 0：安全层（JSG/I9/I3），CPU，≤1ms，永远执行。
- tier 1：快策略 π1（0.3–0.5B INT8），延迟 ℓ1≈10–30ms/chunk，每端口常驻。
- tier 2：大 VLA π2（3–7B），延迟 ℓ2≈150–400ms/chunk，共享 GPU，按优先级调度。
- tier 3：验证器 V（WMA-0 未来预测 + 轻量 value head），延迟秒级，异步。
- 升级条件：H(π1)>H0 ∨ OOD(x)>O0 ∨ subgoal boundary ∨ recovery ∨ tier 3 veto；subgoal boundary 由 I7 的步骤分进度头/语言子任务分解给出，无进度头时用固定时间窗 + 动作停顿检测。
- 约束：P99 latency ≤ B（F8 预算）；升级率 r_esc ≤ 10%；tier 2 队列长度 ≤ N。
- 目标：max E[success] s.t. latency constraint；用 Pareto 前沿而非标量（评分权重未知）。

**【算法步骤】**
1. tier 1 常驻出 chunk，带 TTL；tier 0 安全层逐周期过滤。
2. 每步计算不确定性：动作 token 熵 / ensemble 方差 / 视觉特征 Mahalanobis / OOD 分数；只在触发时请求 tier 2。
3. tier 2 输出 subgoal/chunk，带 TTL；tier 1 的 speculative chunk 继续执行，tier 2 返回后无缝切换；过期由 A-BUS 丢弃。
4. 多端口：tier 2 用 continuous batching（batch=3）；优先级=deadline+不确定性+任务权重；tier 3 异步，不阻塞。
5. 降级：tier 2 超时/队列满 → 继续 tier 1 + 保守参数（I8）；升级抖动用滞回（连续 2 次触发才升级，连续 5 次低不确定才降级）。

**【复杂度分析】**

| 层级 | 模型/模块 | 延迟 | 频率/占比 | 硬件 |
|---|---|---|---|---|
| tier 0 | JSG/I9/I3 | ≤1ms | 每控制周期 | CPU |
| tier 1 | 0.3–0.5B INT8 | 10–30ms/chunk | 常驻，≥90% 步骤 | GPU/CPU |
| tier 2 | 3–7B | 150–400ms/chunk | ≤10% 步骤，子目标/高不确定 | 共享 GPU |
| tier 3 | WMA-0/value | 秒级 | 异步，advisory | 共享 GPU |

**【正确性论证】**
- 约束满足：tier 1 常驻保证每端口最低服务率；tier 2 只处理 ≤10% 步骤，P99 由 tier 1 主导；TTL 保证过期块不执行（I15 不变量）。
- 升级收益：高不确定步骤用大模型，等价于 test-time compute scaling；在成功率-延迟 Pareto 上优于“全小”或“全大”（E21 验证）。
- 多端口隔离：A-BUS 每端口命名空间 + 独立队列；tier 2 批处理不共享状态；心跳看门狗保证故障悬停。

**【已知风险】**
- **R64**：升级抖动/tier 2 延迟尖峰 → 滞回 + TTL + 降级保守参数 + 队列上限；E21 注入 200ms 尖峰。
- **R65**：“单模型”规则——若规则要求单模型，tier 2 不能是独立模型。缓解：默认单模型 early-exit/自适应去噪步数；tier 2 仅离线蒸馏教师；规则确认前默认单模型配置。
- tier 3 误否决 → 只做 advisory，不直接改动作；否决需 tier 2 复核。
- 多端口批处理显存 → paged attention/梯度检查点；限 batch=3。

---

## 2. 与 U13 条目的继承与修剪对照

| U13 条目 | U14 处置 | 理由 |
|---|---|---|
| I1/I2'/I3/I5/I7/I8/I9/I10/I12/I13 | 继承 | 执行栈骨架不变；I1/I10 作为 tier 1，I8 作为 tier 触发 |
| I4 反射 3.5 | 继承（安全层） | 仍保留，但不再是主押注 |
| I6 数据配方 | **升级为 I17** | 从手工配方到两级组 DRO + 质量/多样性 + 辅助适配 |
| I11' 语气头 | **冻结** | 赛题指令是任务描述，无用户画像/语气信号；低 ROI |
| I14 R-VAD | **降级为可靠性层** | 治接触阈值，不治 32 任务泛化长尾；保留代码与 E13'/E16 |
| I15 TTL/推测出块 | 继承（I19 契约底座） | 支撑 tier 1/2 切换 |
| I16 A-BUS | 继承（I19 契约底座） | 支撑多端口隔离/优先级 |
| **I17 AXIS-MIX** | **新增 ★ 主押注** | 数据侧泛化，治⑫⑬ |
| **I18 CF-SIM** | **新增 ★ 主押注** | 仿真侧反事实，治⑫ |
| **I19 EDGE-LADDER** | **新增 ★ 支撑** | 推理侧算力分配，治⑭ |

**修剪说明**：U13 的 R-VAD 是“信号层精修”，在接触密集任务上仍有价值，但榜单证据表明 32 任务的主要失败是泛化长尾而非阈值漂移；因此本轮不推倒 R-VAD，而是把它降为可靠性层，把主押注移到数据/仿真/算力。I11' 语气头在赛题中缺少监督信号，冻结以集中资源。候选的“语言接地视觉提示”不单列 I20，而是并入 I18 的 real2sim 分割/资产对齐步骤，避免条目膨胀。

---

## 3. 部署拓扑与延迟预算（v14）

```
训练侧（离线，1–2×A6000/4090）：
  官方数据 + 辅助 Dex1 → I17 轴标注/适配/DRO → 训练 tier 1/tier 2
  官方场景 → I18 real2sim/反事实 → sim gate（debug probe）→ 合成数据回 I17

推理侧（在线，N=3 端口）：
  port 8765..8765+N-1 → A-BUS（I16）
    ├─ tier 0：JSG I12（≤0.1ms）+ I9（≤1ms）+ I3（<1ms）
    ├─ tier 1：0.3–0.5B 快策略（10–30Hz chunk，TTL）
    ├─ tier 2：3–7B VLA（1–2Hz，升级触发；continuous batching）
    ├─ tier 3：WMA-0/value verifier（异步，advisory）
    └─ 调度：优先级=deadline+不确定性；升级率≤10%；心跳悬停
```

延迟预算：tier 1 ≤30ms/chunk；tier 2 ≤400ms/chunk；tier 3 不进入控制环；`get_action` p99 目标 ≤150ms（继承 E2）；新增指标：升级率 ≤10%、过期块执行=0、端口串扰=0、debug probe Spearman ≥0.6。

---

## 4. 实验设计 E-U14（预注册，继承 E-U13 全部门并新增）

| 门 | 指标 | 阈值 |
|---|---|---|
| E1'–E18 | 继承 U13（含 E13'/E16/E17/E18/E11''/E14'：回放/延迟/冻结/干扰/增蒸/步骤分/安全/端口/量化/JSG/R-VAD/TTL/A-BUS） | 继承 |
| **E19** | **轴分层数据配比消融：官方-only vs 轴 DRO vs +质量/多样性 vs +辅助数据；worst-group success / 平均 success / 与 debug probe Spearman** | **worst-group ≥+2pt；平均不降；Spearman ≥0.6** |
| **E20** | **sim gate：8–12 任务 debug probe（20–50 次/任务）；sim-real Spearman；合成数据加入后 Δsuccess；负迁移率** | **Spearman ≥0.6；Δ≥+2pt（95% CI 下界>0）；负迁移任务 ≤1/8** |
| **E21** | **边缘阶梯：三端口并发 1h；升级率 / tier 2 P99 / 过期块执行 / 端口串扰 / 成功率 vs 全 tier1 / 全 tier2** | **升级率 ≤10%；P99 ≤400ms；过期块=0；串扰=0；成功率≥全 tier1 +3pt** |
| **E22** | **辅助数据负迁移：仅官方 vs +辅助（预热/退火/PCGrad）；每任务 Δsuccess；域分类 AUC** | **平均 ≥+1pt；负迁移任务 ≤3/32；AUC 报告** |
| **E23** | **单模型合规回退：early-exit/自适应去噪步数 vs 多模型阶梯；成功率/延迟** | **达到 E21 的 80% 收益；规则确认前默认** |

---

## 5. 风险登记（接 U13 R48–R60）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R48–R60 | 继承 U13（规则未知/动力学/量化/镜像/榜单先验/串扰/犯规/R-VAD/TTL/A-BUS） | — | 继承 |
| **R61 sim-real gap / 负迁移** | 合成数据 sim 提升、真机下降 | **高** | sim gate（debug probe + Spearman + Δ CI）+ 小比例 curriculum + 真实数据为主 + 逐轴消融；不达标 I18 降级为难例挖掘 |
| **R62 轴代理噪声/外部数据合规** | DRO 加权错；辅助/合成数据违规 | **中高** | 代理抽检 5% + 保守分箱；合规模式/增强模式双配置；规则确认前默认合规模式 |
| **R63 辅助数据 schema/域差异** | 负迁移、训练不稳定 | 中 | 异构适配器（schema/相机/动作/频率）+ domain token + 小比例预热/退火 + PCGrad + E22 |
| **R64 阶梯抖动/延迟尖峰** | 升级频繁、P99 超预算 | 中 | 滞回 + TTL + 降级保守参数 + 队列上限 + E21 尖峰注入 |
| **R65 单模型规则** | 多模型阶梯违规 | 中 | 默认单模型 early-exit/自适应去噪；tier 2 只做离线教师；E23 回退 |
| R66 人类干扰轴覆盖不足 | 人扰任务提升不明显 | 中 | SMPL + 外力 + 真实人扰数据；E20 分轴报告 |

---

## 6. 90 天路线（继承 U13，插入 U14 里程碑）

- W1–2 数据体检 + 轴代理标注（位置/干扰物/背景/未见物品/人扰）+ 5% 抽检；异构适配器 v0（v2.1→v3.0，相机 key 映射/动作/频率）；官方-only 基线复现。
- W3–5 I17 两级组 DRO + 质量/多样性采样 + E19；辅助数据小比例预热/退火 + E22；确定合规模式/增强模式。
- W6–9 I18 real2sim（8–12 代表场景）+ 反事实算子 + 轨迹重定向；sim gate v0 + E20；WMA-0 筛选接入。
- W8–10 I19 tier 1/tier 2/tier 3 + 多端口调度 + E21；I15/I16 契约联调；单模型 early-exit 回退 + E23。
- W11–12 I17/I18/I19 联合调优；debug probe 逐任务回归；R-VAD/I14 作为可靠性层保留，不投入新资源。
- W13 首次打榜（保守配置：合规模式 + 小比例合成 + tier 1 常驻 + 升级率≤5% + 单模型回退）。
- W14+ 按榜单/运行记录迭代轴权重、合成比例、升级阈值；每轮预注册，避免榜单过拟合。

---

## 7. 本轮最值得押注

**I17 AXIS-MIX + I18 CF-SIM（I19 作为算力支撑）**——榜单证据表明瓶颈不是“模型不够大/数据不够多”，而是 32 任务 × 五轴的泛化长尾；I17 把“数据配比”从手工配方变成可按轴消融的两级 DRO 策略，I18 用官方 sim + WMA-0 以低成本生成轴定向反事实，并用不计分真机调试做 sim gate，二者共同把“更多数据”换成“更对的数据”。I19 则保证 6B 级模型在三端口延迟预算内只花在该花的地方。

**本轮最大风险：R61——sim-real gap 与负迁移；合成数据可能“在 sim 里很真、在真机上更差”，轴代理标签也可能错。下轮优先用 debug probe 的 Spearman 与 Δsuccess CI 裁决，不达标就把 I18 降级为难例挖掘，I17 仍可独立成立。**
<!-- ARTIFACT:END -->



<!-- IDEA:START -->
# 想法区 · U14（灵感词：边缘计算 / 数据配比 / 仿真到现实）

> 新灵感循环，血脉上接 U13（LITESAFE+M+J+RV，PROGRESS-UNIBOT v13）。本轮先复盘：U13 把主押注放在 R-VAD（残差信号精修），但新拿到的榜单/数据证据显示，**瓶颈不在接触阈值，而在 32 任务 × 五轴泛化的长尾**——top-8 平均成功率 20.5%–29.7%，最难任务 17.7%，且数据量与成功率基本无关。于是本轮做一次**主押注迁移**：从「信号层精修」转向「数据侧泛化 + 仿真侧反事实 + 推理侧算力分层」；R-VAD 保留为可靠性层，不再当主押注。三个灵感词恰好对应三条互锁改进线：
> - 「数据配比」：不是“更多数据”，而是“按五轴分层、按难度加权、按质量筛选”的数据配比。官方 32 任务数据量已均衡（约 970–1533 eps/任务），继续堆量无增益；真正的杠杆是把 140 个同 embodiment 的 Dex1 辅助数据、以及轴定向合成数据，按 DRO 原则混进训练。
> - 「仿真到现实」：Unitree 官方已开源 `unitree_sim_isaaclab`（Isaac Sim 6.2 / Isaac Lab 3.0，G1-D Dex1，与真机同 DDS）与 `UnifoLM-WMA-0`（world-model-action，可作交互式仿真器）；不必从零造仿真，只需补一层“真实场景反事实重建 + sim gate”。
> - 「边缘计算」：评测 N=3 端口共享后端，top 模型 0.5B–7B；6B 级 WLA-1.0 单端口都吃力，三端口必须做**算力阶梯**：小快策略常驻、大模型只在子目标边界/高不确定时升级、world-model 只做异步验证。边缘计算在这里不是“把模型塞进机器人”，而是“在延迟预算内做算力分配”。

---

## 0. 事实底座（F1–F17，检索于 2026-12-13）

**F1–F11 继承 U13**（检索 2026-12-12）：F1–F3 赛事基本盘（32 任务 / 32,000 演示 / 169 小时 / 五类泛化 / 平均成功率+步骤分）；F4 观测=4 路 RGB 480×640（头部双目+双腕）+ 双臂关节/EE + 夹爪 + lower_body + 语言指令；F5 joint/ee 互斥、块内依序开环；F6 非连续偏移/评测端缩放；F7 N 端口独立跑集；F8 每步延迟记录；F9 LeRobot v3.0 / 30fps；F10–F11 规则/模型约束（细节未变）。

| ID | 本轮新增事实 | 来源（检索日 2026-12-13） | 含义 |
|---|---|---|---|
| F12 | 官方 leaderboard/runs 仍 “Coming Soon”；首页 teaser 的 `leaderboard_data.json` 暴露 top-8：MolmoAct2 29.7%/39.0、WALL-OSS-0.5 28.5/38.9、DreamZero 27.9/37.9、Spirit-v1.5 25.9/34.4、DM0 23.5/31.7、PI-0.5 22.8/30.6、GigaBrain-0 22.6/29.5、GR00T N1.5 20.5/28.1 | `https://unibot.unitree.com/leaderboard_data.json`；`https://unibot.unitree.com/leaderboard.html` | 弱先验：榜首 <30%，竞争空间大；正式榜单未出，不能对 teaser 过拟合 |
| F13 | 逐任务均值 17.7%（Plug In Ethernet）–30.3%（Stack Cups）；最难：Plug In Ethernet 17.7、Unlock 20.1、Spell robot 21.8、Organize Stationery 22.5、Open Pill Bottle 22.7、Hang the Cup 23.0；高方差（样本 sd）：Hang the Cup 10.2、Remove Pinned Note 8.7、Place Photo Frames 8.3、Organize Stationery 8.2、Plug Charger 8.1、Stack Bowls 8.1；与总榜相关最高：Zip Up +0.84、Color Arrangement +0.81、Organize Bookshelf +0.80、Plug Charger +0.80；最低/负：Disconnect Ethernet −0.13、Pick Out Battery −0.03；步骤分/成功率 ≈1.34（任务均值；模型间 1.31–1.37） | 同上（Pearson，n=8 模型；样本 sd） | 瓶颈=长尾泛化与高方差，不是平均操作能力；步骤分与成功率强耦合 |
| F14 | 32 个挑战数据集共 33,276 episodes / 18,282,246 frames / ≈169h / 30fps / LeRobot v3.0 / robot_type unitree_g1；每任务 970–1533 eps（ColorArrangement 1533）；数据量与成功率（Pearson，n=32）：episodes +0.22、frames −0.09、平均 episode 长度 −0.13、榜单 avg_duration 0.00 | `https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset` | 数据量已均衡；继续堆同分布数据无效，缺的是轴覆盖/难例/反事实 |
| F15 | unitreerobotics 组织共 172 个 Dex1 数据集，140 个在挑战集之外：含仿真集 `G1_Dex1_PickPlaceCylinder_Dataset_Sim`（204 eps，v2.1）、`G1_Dex1_DiverseManip_*`（SingleArm 468 / DualArm 525 eps，仅 high 相机）、v2.1 旧 schema 集（Prepare_Fruit、Pack_PencilBox 等）、2026-10-14 新 Dex1 任务、2026-12 的 `G1_WBT_SMPL_Inspire_*` 全身任务 | `https://huggingface.co/unitreerobotics` | 免费预训练语料；但 schema/相机/动作/频率不一致，需异构适配器 |
| F16 | 个人主页提供 ① 计分多任务 32 任务评测 ② 不计分单任务调试（只测 1 个任务、不计入排行榜）；提交接口 `action_chunk_size` 示例 8，obs 4 路 480×640，joint/ee 互斥，chunk 内按序开环 | `https://github.com/unitreerobotics/unibot_submission`；`https://unibot.unitree.com/profile` | 免费真机验证探针；sim gate 可用真实 debug 锚点，而不是只看 sim 自评 |
| F17 | 官方 sim2real 资产：`unitree_sim_isaaclab`（Isaac Sim 6.2 / Isaac Lab 3.0，G1-D Dex1，DDS 与真机同 topic，home/supermarket/factory，支持数据采集/回放/生成/RSI）；`UnifoLM-WMA-0`（world-model-action，simulation engine + policy enhancement，开放权重）；`UnifoLM-WLA-1.0`（6B，Apache-2.0，≈2,500h 真机数据，64 任务，单卡 24GB 可微调） | `https://github.com/unitreerobotics/unitree_sim_isaaclab`；`https://github.com/unitreerobotics/unifolm-world-model-action`；`https://github.com/unitreerobotics/unifolm-wla`；`https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base` | sim2real 与强基座可行；不必从零造仿真/基座，重点转向场景重建、反事实与算力分配 |

**本轮被重新照亮的旧事实**：
- F8 的延迟记录从“别超时”变成**算力分配约束**：N=3 端口共享后端，tier 2 不能每步都开。
- F7 的端口隔离从“工程注意”变成**阶梯调度的硬约束**：tier 2 批处理不能共享 episode 状态。
- F14 的“数据量均衡”直接否定了“再采更多同分布数据”的直觉，把问题指向**数据配比**。

---

## 1. 复盘与瓶颈（U14 追加 ⑫⑬⑭）

| 瓶颈 | 机制 | 对应灵感词 |
|---|---|---|
| ⑫ 泛化长尾 | top-8 20.5–29.7%；最难 Plug In Ethernet 17.7、Unlock 20.1、Spell robot 21.8；高方差 Hang the Cup sd 10.2。失败集中在五轴尾部，而非平均操作能力 | 数据配比 × 仿真到现实 |
| ⑬ 数据同质化 | 32 任务数据量均衡（970–1533 eps）；数据量与成功率基本无关（episodes +0.22、frames −0.09、长度 −0.13、时长 0.00）。继续堆量是低 ROI | 数据配比 |
| ⑭ 算力错配 | N=3 端口共享后端；6B WLA-1.0 单端口延迟已高；全大模型浪费、全小模型上限低 | 边缘计算 |

**U13 复盘**：R-VAD 把 R56 从“标定工程”重构为“信号处理”，在接触密集任务上仍有价值；但 F12/F13 显示 32 任务的主要失败是泛化长尾，不是阈值漂移。因此本轮**不推倒 R-VAD，但降级为可靠性层**，主押注迁移到数据/仿真/算力。

---

## 2. 三个灵感词的映射

### 2.1 「数据配比」→ 五轴分层 DRO，而不是“更多数据”

官方数据没有显式轴标签，但有可计算的代理：
- **位置**：物体初始位姿在可达域的分箱（本体/视觉估计）；
- **干扰物**：检测器/场景图的物体计数与类别；
- **背景**：首帧 DINOv2/CLIP embedding 聚类；
- **未见物品**：类别 leave-one-out（按语言名词/检测类别）；
- **人类干扰**：光流异常/任务元数据（官方训练集可能缺失，交由 I18 生成）。

**两级 DRO**（解决组稀疏）：
- 任务组 g_task = task（32 组），保证任务均衡；
- 轴组 g_axis = (axis, bin)（5×B 组，B≤5），跨任务共享；
- 损失 L = L_task-DRO + λ·L_axis-DRO，或交替更新；指数权重 w_g ← w_g·exp(η·R_g)/Z。
- 理论锚点：Group DRO（Sagawa et al., ICLR 2020, arXiv:1911.08731）在有限组、有界损失下收敛到 minimax 最优的 O(sqrt(log|G|/n)) 邻域；|G|≈32+25，样本效率可控。

**数据配比**：p_i ∝ q_i·d_i / (n_task^α·n_axis^β)，q_i=质量（动作平滑/成功标签/相机清晰度），d_i=多样性（DINOv2 特征 k-center）。α,β 由 E19 消融，不拍脑袋。

**辅助数据**：140 个 Dex1 数据集 → 异构适配器（v2.1→v3.0 schema、相机缺失 mask、joint/ee FK/IK、30fps 重采样）→ 小比例预热 + 退火 + domain token；用 gradient cosine/PCGrad 检测冲突。**合规性待规则确认**：默认“合规模式”（仅官方数据；合成数据是否允许也待确认），规则允许再开“增强模式”。

### 2.2 「仿真到现实」→ 反事实引擎，而不是“更真实的仿真”

官方 sim 已足够真（Isaac + 同 DDS），缺的是**官方场景/物体的真实重建**与**轴定向反事实**：
- **real2sim**：4 路相机对桌面区域做 3DGS/NeRF；物体用 SAM/CLIP 分割 + 资产库（Objaverse/GSO/EGAD + 官方物体扫描）；背景/光照可替换。
- **反事实算子** T=(T_pos, T_dis, T_bg, T_obj, T_hum)：位姿重采样、干扰物增删、背景/光照替换、未见物体替换、人类干扰（SMPL 动画 + 外力）。
- **轨迹重定向**：真实 episode 的 EE 轨迹做 SE(3) 变换 + IK + 碰撞检查；抓取段对齐 gripper pose，放置段约束支撑面。
- **WMA-0 两用**：作为 interactive simulator 生成反事实未来；作为筛选器去掉穿模/瞬移/物体消失的不合理样本。
- **sim gate**：合成数据不是无条件加入；用 F16 的不计分单任务调试做真实锚点，要求 (i) sim-real Spearman ≥0.6；(ii) 加入后真机 debug Δsuccess ≥+2pt（95% CI 下界>0）；(iii) 官方验证集无回归。不达标只做难例挖掘，不进训练。
- 理论锚点：domain randomization（Tobin et al., 2017, arXiv:1703.06907）；域适应界 R(P) ≤ R(Q) + d_H(P,Q) + λ，d_H 用 domain classifier 的 proxy A-distance 估计，作为 gate 辅助指标。

### 2.3 「边缘计算」→ 算力阶梯，而不是“更大的模型”

- **tier 0 安全层**：JSG I12（≤0.1ms）+ I9（≤1ms）+ I3（<1ms），永远在。
- **tier 1 快策略**：0.3–0.5B 蒸馏（I1/I10），INT8，10–30Hz chunk，每端口常驻。
- **tier 2 大 VLA**：3–7B（WLA-1.0/π0.5 级），1–2Hz，只在子目标边界、高熵、OOD、恢复时升级；输出带 TTL 的 chunk/subgoal。
- **tier 3 验证器**：WMA-0 未来预测 + 轻量 value head（可选），异步、advisory，不进入控制环。
- **调度**：多端口 continuous batching/paged attention；优先级=deadline+不确定性；升级率目标 ≤10%；滞回避免抖动。
- **约束**：max E[success] s.t. P99 latency ≤ B；评分权重未知，用 Pareto 而非标量。
- 与 I15/I16 的关系：TTL/A-BUS 是契约底座，I19 是“何时升级/降级”的策略。

---

## 3. 形式化草图（U14 三个核心新概念）

### 3.1 五轴分层数据配比（I17）

- 轴代理 z_i=(z_pos,z_dis,z_bg,z_obj,z_hum)∈Z；任务组 g_task=task，轴组 g_axis=(axis,bin)。
- DRO：min_θ [ max_{g_task} R_{g_task}(θ) + λ·max_{g_axis} R_{g_axis}(θ) ]；指数权重 w_g ← w_g·exp(η·R_g)/Z。
- 配比：p_i ∝ q_i·d_i/(n_task^α·n_axis^β)；q_i=动作二阶差分平滑度+成功标签+相机质量；d_i=DINOv2 特征 k-center。
- 辅助数据门控：domain classifier AUC>0.8 ⇒ 混合比×0.5；gradient cosine<0 ⇒ PCGrad 投影。
- 评估：轴分层 held-out（每任务每轴留 1 bin）；worst-group success；与 debug probe 的 Spearman。

### 3.2 反事实仿真数据引擎（I18）

- real2sim：场景 S=(O,B,L,P) → 3DGS/NeRF 重建 R(S)；资产库 A；反事实算子 T_a(S,o,b,d,h)→S'。
- 轨迹重定向：τ'=Retarget(τ,ΔSE3,IK,collision-free)；抓取段 gripper pose 对齐，放置段支撑面约束。
- sim gate：接受 D_syn ⇔ (i) Spearman(sim,real)≥0.6；(ii) Δsuccess≥+2pt 且 95% CI 下界>0；(iii) 官方验证集 Δ≥−1pt。
- 合成比例：r_t=min(r_max,r_0+k·t)，r_max≤0.3；每轮替换 ≤10% 真实数据；真实数据为主。

### 3.3 边缘算力阶梯（I19）

- 每端口状态 s，动作 π_tier(s)∈{1,2,3}；tier 1 常驻；tier 2 触发：H(π1)>H0 ∨ OOD(x)>O0 ∨ subgoal boundary ∨ recovery ∨ tier 3 veto。
- 约束：P99 latency≤B；升级率 r_esc≤10%；tier 2 队列≤N。
- TTL：tier 2 输出带 TTL；tier 1 speculative chunk 继续执行，tier 2 返回后无缝切换；过期由 A-BUS 丢弃（I15）。
- 多端口：tier 2 continuous batching（batch=3）；tier 3 异步；心跳看门狗（I16）。

---

## 4. 数据侧洞察（U14 追加）

- 官方数据量已均衡；关键是“轴覆盖 + 难例 + 反事实”，不是“再采 10 万条”。
- 140 个辅助 Dex1 数据集是“免费预训练语料”，但 schema/相机/动作/频率不一致；适配器是前置工程，不能跳过。
- 不计分单任务调试是“免费真机验证探针”；sim gate 必须用它，不能只用 sim 自评。
- WLA-1.0（6B/Apache-2.0/2,500h/64 任务）是强基座，但三端口延迟高；必须蒸馏/分层。
- WMA-0 的“simulation engine + policy enhancement”双模式，正好对应 I18 的“生成”与“验证”两用。

---

## 5. 本轮最大风险

**R61：sim-real gap + 负迁移——反事实合成数据可能“在 sim 里很真、在真机上更差”；轴代理标签也可能错。缓解：sim gate（不计分真机 debug 锚点 + Spearman + Δsuccess CI）、小比例 curriculum、真实数据为主、逐轴消融；不达标则 I18 降级为“仅难例挖掘/失败分析”，I17 仍可独立成立。**
<!-- IDEA:END -->