<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B13（灵感循环 · 机器人竞赛 / 多端口部署 / 运动学）

**本轮随机灵感词**：机器人竞赛、多端口部署、运动学

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」理解（官网 unibot.unitree.com；提交规范 README 全文 2026-12-04 复核）。灵感循环顺延编号 UB-B13；承接 UB-B12（SENTRY：PGT/RTC/MFD），开启「ARENA」子线。

**本轮定位**：B12 补齐了执行层三条腿（度量感知 PGT、节奏 RTC、故障诊断 MFD）——观测与执行。本轮灵感词命中三个正交维度：①**机器人竞赛**→赛制本身作为目标函数（策略层：任务路由与步骤分经济学，TCG）；②**多端口部署**→N 端口评测基础设施从 RTC 机制 5 升格为一等公民（系统层：端口数与模型副本数解耦，IFS）；③**运动学**→动作层的物理约束与全身协调（物理层：FK 残差升级 MFD + 三守卫 + pivot 躯干协调，KKG）。三者与 B12 拼成完整竞技栈：观测（PGT）→ 执行（RTC）→ 物理（KKG）→ 系统（IFS）→ 策略（TCG）→ 恢复（MFD/DSR）。

**检索核实与对 B12 的修正**（全部 2026-12-04 检索）：

1. **README §5 全文复核**（github.com/unitreerobotics/unibot_submission）：「Evaluation runs across **N test robots in randomized order** (the exact N is announced separately)」；必须暴露从 8765 起的 N 个连续端口，**端口数必须精确等于机器人数 N**，每端口须独立可靠完成完整交互流程；官方给出 Approach 1（每端口独立进程，「most robust」）与 Approach 2（共享模型，须自行处理并发+状态隔离）两个方向、无实现。N 未公布 → 部署架构必须把「端口数」与「模型副本数」解耦，N 公布后零模型改动扩容。B12 F4 记录正确，本轮升格为主线 IP-B1302。
2. **WLA-1.0 官方基座落地**（github unifolm-wla README + docs/，2026-12-04）：**6B 参数**、单模型 **64 任务**（桌面+全身操作）、约 **2500h** 真机数据训练；UnifoLM-WLA-1.0-Base 权重 + LoRA 微调代码（mmdit_lora_frozen_vlm）已开源（2026-09-28 发布 Base）；统一动作空间为拼接向量：双臂 joint 7×2 + gripper + **waist[26:29]** + torso[29:32] + 双腿[42:54]（29-DoF G1 关节序），**原生 chunk_size=30**（30Hz 下约 1s）；归一化用全局 mean/std + q01/q99。→ base 候选从「假设」变为「可装」；SLCE（B11）的 LoRA 路线获得官方代码支撑。
3. **官方 server 的指令缺口**（train_action_expert_en.md §Model Server）：启动命令带固定 `--instruction "pick up the object"`——单指令实例模式；而评测 obs.language **每回合变化**、32 任务随机顺序 → **per-episode 指令注入路径必须验证/改造**（server 是否支持运行中更新指令未核实，标注推断）。这是所有以 WLA 为底座的参赛者的共同坑，也是 TCG（IP-B1303）的直接落点：wrapper 从 obs["observation.language"] 读指令并注入 base。
4. **评测动作出口复核**（README §3 + HF HangCup README）：评测动作键 = arm[7]×2（joint）**或** ee[6]×2 + gripper[1]×2 + **pivot[7]（唯一下半身出口）**；无 lower_body[15] 动作键、无独立 waist 动作键。数据集 action 全表：pivot[7] = vx, vy, angle_z, pivot_3..5, height；waist_action_joint[3]；Dex1 夹爪 **5.5(open)→0.0(close)**；ee_pose 有 base/torso 双坐标系版本；state_d435 / action_d435（头部 D435 位姿 6 维）存在。B12 F6 记录了观测侧，本轮补全动作侧。
5. **chunk 尺寸修正**：B12 按官方示例假设 chunk=8（30fps 下约 267ms 执行窗）；WLA 原生 30。action_chunk_size 是全局自声明 metadata → **「大 chunk + RTC 事件弃用」优于「小 chunk」**（摊销与失效粒度的矛盾由 RTC 消解）；候选 T_a=12-16，本地实测定。B12 的时间预算表按 chunk=8 计算的部分随 T_a 调整。
6. **G1 URDF 可得**：unitree_ros/robots/ 下有 g1_description、g1_d_description、g1_with_brainco_hand（GitHub API，2026-12-04）→ FK/JK、关节限位、碰撞体离线可装，支撑 IP-B1301。
7. **官方 uni_calib**（「A tool for robot camera calibration」，2026-11-22 更新）发现 → 可作为 PGT（B12）桌面单应自标定的离线一致性参考。
8. **榜单仍不可核**：官网所有路由返回同一 SPA 空壳（HTTP 567、约 7.3KB，2026-12-04 抓取）→「榜首成功率 <30%」仍是用户先验未核实；数据集 collection 32 个 G1_Dex1_* 子集（各 0.97k-1.53k episodes）复核不变。
9. **control_space 全局互斥再确认** → **选 joint**：与 WLA 训练分布匹配（joint+waist+torso 统一空间）、FK 可校验（IP-B1301 依赖）、避免底层黑盒 IK 在不可达目标/奇异点上的不可控行为（ee 模式下我们无法约束底层求解器）。

**直觉与动机**：

1. **机器人竞赛 → 「赛制即损失函数」**：通才赛道排名 = 32 任务平均成功率（+步骤分+可信度展示）。平均值的梯度对低分任务最大；VLA base 天然偏科（精细插入类 PlugCharger/PlugInEthernet/SyringeWaterTransfer 成功率趋 0 且最难提升）→ 两个不训练就能拿分的杠杆：a) **任务条件化先验注入**——language 是明牌，32 任务可离线建先验表（速度上限、tail-hold 强度、末端姿态约束、恢复策略偏好、SSM 阶段先验），每回合路由注入 wrapper 各模块；b) **步骤分经济学**——<30% 成功率下步骤分是主要得分来源，「保住已得步骤 + 快速止损 + 重试」优于「赌成功率」；当 MFD 判定任务已不可达（关键物被撞飞）时尽快收拢回安全位，减少乱动（同时降低 KNOCK 风险与 §6 动作统计异常）。风险：错误路由伤害强任务 → 置信度门控 + default 预设兜底。
2. **多端口部署 → 「端口数与模型数解耦」**：N 未公布是资源规划最大不确定性；Approach 1 在 N 大时显存爆炸（6B fp16 ≈ 12GB+激活 ×N），Approach 2 官方只给两句警告 → **IFS：无状态薄端口层（每端口一个 asyncio ws task，msgpack 编解码+token+延迟戳）+ 共享推理后端池（连续合批）+ per-port 会话粘性 + 故障隔离 + 公平调度**。关键假设保护：不押注「N 机器人同时活跃」（randomized order 可读作任务随机顺序或机器人并行），设计满足「串行零损耗、并发自动合批」。§6 每步延迟被记录 → per-port p50/p95 监控本身就是可信度面的一部分；任一端口的延迟尖刺都会进可信度记录 → 端口间公平调度。
3. **运动学 → 「FK 是免费的物理预言」**：obs 同时给 7-DoF joint 与 ee_pose（base 系），数据集 32×~1k episodes 全是 (joint, ee) 配对样本 → 离线回归校准 FK 链（零位/方向偏置），之后**每个 joint chunk 都有确定性的期望 ee 轨迹**（0.05ms/帧级）。MFD 的 r_pose 从「base 自预测 vs 实测」（误差与被检故障同源，R-B1207 误报根因）升级为「FK 物理残差」（与 base 统计独立）→ 单点升级，检测能力严格不弱于原方案。再叠加：三守卫（限位软裁剪 / 双臂 capsule 自碰撞 / 奇异 σ_min(J) 自适应阻尼 DLS）、**pivot 腰部协调**（目标超臂展时躯干前移——「用腰够而不是用手够」，pivot 是评测动作里唯一下半身出口）、可达性门控（PGT 目标点先做 JK 存在性快检，不可达直接触发重规划而非硬伸）。

**直觉核心洞见**：

- **运动学 → MFD 残差的可靠性倍增器**：FK 预测与 base 模型统计独立，对模型故障（INFER_FAULT、策略漂移、输出畸形）的检测能力「严格不弱于」模型自预测；校准残差（数据集上预计 mm 级）直接给出阈值 θ_φ 的物理量纲。KKG 是三个新点中唯一的「乘法组件」：喂 MFD 残差、守卫动作序列、门控 PGT 目标。
- **多端口部署 → 声明式扩容**：「port must exactly match N」把部署变成了赛题的一部分，而官方没给实现；把部署做成「N 公布后零模型改动扩容」是纯工程护城河，且与 §6 可信度评分面直接联动（per-port 延迟公平）。
- **机器人竞赛 → 别人把 32 任务当一个任务的 32 次重复**：我们把每回合 language 当免费任务 ID，注入全队离线先验；这是无需训练的通才增强，也是 wrapper 层（而非 base 层）最容易做出差异化的地方。

**形式化骨架**：

- **FK 链标定**：给定配对 {(q_i, T_i)}（joint, ee_pose_base），min_{θ0,R,t} Σ_i ‖log(R·FK(q_i;θ0)ᵀ·T_i⁻¹)‖² + ‖t 项‖；块坐标下降（固定一端 Horn 刚体配准）；校准残差 σ_fk 给 MFD 阈值 θ_r = 3σ_fk。
- **DLS 阻尼**：dq = Jᵀ(JJᵀ + λ²I)⁻¹·v，λ 随 σ_min(J) 自适应（σ_min < ε 时 λ↑）；守卫在 OTG/tail-hold 之前执行。
- **IFS 延迟界**：N 个到达流，周期 T_exec = T_a/30s（chunk 执行窗）；合批窗口 W，单次合批前向 S(k) ≤ S1 + βk；稳态无积压条件 W ≤ T_exec − S(k_max)；per-port p95 ≤ max(W, 到达抖动) + S(k)。
- **TCG 置信门控**：任务预设 P 生效当且仅当模板匹配置信度 ≥ 0.8；否则 default 预设（= 无先验，等价 B12 行为）。

**最大风险 R-B1301**：FK 链校准漂移（URDF 零位/方向与真机固件约定不一致、关节编码器偏置、ee_pose 由 FK 重算引入的循环依赖——数据集有 recomputed_ee_valid 标志位可用）→ 数据集回归校准 + 在线 EWMA 偏置自愈（FK 预测 vs 实测 ee 的常值偏移自动补偿）。次级风险：pivot 语义未核实（vx/vy 是速度还是位置目标、height 的量纲）→ 回放数据集验证 pivot↔lower_body 一致性之前，只做保守 waist/小幅调整（R-B1302）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B13 产物：ARENA —— 运动学守卫 × 推理织物 × 赛制感知治理

> 承接 UB-B12（SENTRY）。本轮新增 3 个核心点（IP-B1301/IP-B1302/IP-B1303），升级 1 个继承点、拆分 1 个、维持 4 个、修剪 1 项。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | §5 全文：N test robots in randomized order（N 另行公布）；暴露 8765 起 N 连续端口，端口数必须精确等于 N；每端口独立可靠完成全流程；Approach 1（每端口独立进程，most robust）/ Approach 2（共享模型，须并发+状态隔离） | github unibot_submission README §5 | 2026-12-04 |
| F2 | 评测动作键：joint 模式 action.left/right_arm[7]，或 ee 模式 action.left/right_ee_pose_gripper_base[6]（互斥、全局 metadata）；共享键 gripper[1]×2 + pivot[7]（唯一下半身出口）；meta.token 每步校验 | 同上 §3、§4 | 2026-12-04 |
| F3 | §6：每步 get_action 延迟及波动、返回动作统计规律被记录，可能随结果展示 | 同上 §6 | 2026-12-04 |
| F4 | WLA-1.0：6B 参数、单模型 64 任务、约 2500h 真机数据；UnifoLM-WLA-1.0-Base + LoRA 微调代码开源（2026-09-28）；统一动作空间拼接向量（双臂 joint 7×2、waist[26:29]、torso[29:32]、双腿[42:54]）；原生 chunk_size=30；q01/q99 归一化 | github unifolm-wla README + docs/robot_action_state_processing_en.md | 2026-12-04 |
| F5 | 官方 model_server：action_server_wbc_msgpack_unitree.py（websocket/msgpack，--host --port 8600）+ unifolm_wla_action_adapter.py（键映射/反归一化）；启动带固定 --instruction → 单指令实例；per-episode 指令注入未核实（推断：需改造） | docs/train_action_expert_en.md §Model Server | 2026-12-04 |
| F6 | 数据集 action 全表：pivot[7]=vx,vy,angle_z,pivot_3..5,height；waist_action_joint[3]；Dex1 夹爪 5.5(open)→0.0(close)；ee_pose base/torso 双系；state_d435/action_d435；recomputed_ee_valid 标志 | HF G1_Dex1_HangCup README | 2026-12-04 |
| F7 | unitree_ros/robots/ 含 g1_description、g1_d_description、g1_with_brainco_hand → G1 URDF 可得 | GitHub API unitree_ros contents | 2026-12-04 |
| F8 | uni_calib（相机标定工具，2026-11-22 更新）开源 | GitHub API | 2026-12-04 |
| F9 | 官网所有路由 SPA 空壳（HTTP 567、约 7.3KB）；榜单 Coming Soon 沿用 B12；数据集 32 子集（0.97k-1.53k eps）复核不变 | unibot.unitree.com；HF collection | 2026-12-04 |
| F10 | obs 观测目录不变：4 路 RGB 480×640 + 双臂 joint[7] + ee_pose_gripper_base[6]×2 + gripper + lower_body[15] + language；obs_delta_indices 决定发送键；image_resize 由评测器执行 | unibot_submission README §2 | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1301 KKG：运动学守卫与全身协调（Kinematics Kinematics Guard & Whole-body Coordination）

**一句话**：用 G1 URDF + 数据集 (joint, ee) 配对离线校准 FK 链，使每个 joint chunk 都有确定性的期望末端轨迹——喂给 MFD 当物理残差（升级 B12），给动作序列加三守卫（限位/自碰撞/奇异），用 pivot 做腰部可达性扩展，用 JK 快检门控 PGT 目标。

**A. FK 链自标定**（离线一次 + 在线微调）：
```
Algorithm KKG-Calibrate:
  1. 从 G1_Dex1_* 回放采样 {(q_i, T_i)}：q=arm[7]×2+waist，T=ee_pose_gripper_base
     （过滤 recomputed_ee_valid==1 的帧）
  2. 初始链：unitree_ros g1_description URDF 的 FK
  3. 块坐标下降：交替 { 固定 (R,t) 解 θ0 偏置（关节零位修正，逐关节 1-DoF 扫描）
                       固定 θ0 Horn 刚体配准解 (R,t)（base↔链根坐标系差）}
  4. 输出：FK*、内点残差 σ_fk（预计 mm 级）、valid_flag
  在线：EWMA(ee_obs − FK*(q)) 常值偏置自愈（编码器漂移）
```

**B. FK 残差 → MFD 升级**：
```
r_pose(t) = ‖FK*(q_t) ⊖ ee_obs_t‖ > 3σ_fk 持续 2 帧 → STUCK/编码异常
   对 chunk 内未来步：FK*(q̂_t+k) 给出期望末端轨迹，用于抓持中物体位移
   一致性检验（r_obj 的参考轨迹从「手运动」升级为「FK 末端轨迹」）
```
与 B12 的差别：残差源从 base 自预测（与被检故障同源）→ FK 物理预测（与 base 统计独立）。INFER_FAULT/策略漂移/输出畸形全部可检。

**C. 三守卫**（OTG/tail-hold 之前，逐 chunk 批处理）：
1. 关节限位：软限位内缩 2° 裁剪 + 越界速度归零；
2. 自碰撞：双臂+腰 capsule 模型（<20 对），最近距离 < 阈值时把双臂动作投影到安全侧并削减速度（桌面双臂任务高发交叉）；
3. 奇异规避：σ_min(J(q_t)) 监控，低于 ε 时 DLS 阻尼 λ↑（dq=Jᵀ(JJᵀ+λ²I)⁻¹v），防 7-DoF 冗余臂奇异附近速度放大。

**D. pivot 腰部协调（可达性扩展）**：
- 触发：PGT 报告目标物距对应 ee 超过臂展阈值（base 系厘米级，B12 度量地基）；
- 动作：在 chunk 的 pivot 分量注入小幅前移（vx>0 数值待回放校准）+ 腰 yaw 朝向目标；接近目标后回零；
- 风险门：回放数据集验证 pivot↔lower_body 一致性（vx/vy 速度 vs 位置语义）之前，只做保守调整（R-B1302）；
- 数据先验：统计 32 数据集操作段 lower_body/pivot 分布，得「操作姿态参考带」。

**E. 可达性门控**：PGT 目标点 p → 工作空间球快检 + 必要时数值 IK → 不可达 → 直接发 MFD WRONG_TARGET/重规划事件，不让 base 硬伸（防 STUCK 与 §6 异常动作记录）。

**动机**：所有参赛者共享同样的观测目录（F10），但没人必须用 FK——把「运动学」从常识变成运行时基础设施，是 MFD 可靠性的单点最大升级，且纯 CPU <2ms。

**所需资源**：G1 URDF（开源）、32 数据集回放（已发布）、无新传感器。

**风险**：R-B1301 校准漂移（见想法区）→ EWMA 自愈；R-B1302 pivot 语义 → 保守版先行；R-B1303 自碰撞模型过保守 → 膨胀系数可调 + 仅近距离激活。

### 1.2 IP-B1302 IFS：推理织物（Inference Fabric for N-port Serving）

**一句话**：把 README §5 的 N 端口硬约束做成「端口数与模型副本数解耦」的声明式部署：无状态薄端口层 + 共享推理后端池（连续合批）+ per-port 会话粘性 + 故障隔离 + 端口间公平调度；串行零损耗、并发自动合批，N 公布后零模型改动扩容。

**架构**：
```
评测器(robot i) ──ws:8765+i──▶ PortEndpoint_i（无状态薄层：msgpack 编解码、
                               token 校验、延迟戳、拥塞整形）
                                   │ submit(session_id=i, obs, deadline=2×p95_i)
                                   ▼
                     InferenceFabric（asyncio 优先队列 + 合批窗口 W）
                                   │ batched forward（k ≤ k_max，VLA backbone 共享、
                                   ▼            action expert 按样本 batch）
                     BackendPool[GPU0..G]（WLA-6B 实例 + 健康检查 + 故障转移）
                                   │
PortEndpoint_i ◀── chunk ── SessionState_i（PGT 标定态/RTC 集成缓冲/SSM/TCG/
                                        MFD 残差历史——per-port 严格隔离）
```

**关键机制**：
1. **端口层无状态**：每端口一个 asyncio ws task + 一个 SessionState 句柄；内存 <10MB/端口；新增端口 O(1) 资源 → N 公布当天即可扩容；
2. **连续合批**：合批窗口 W 内聚合 k 个到达请求 → 一次 batched forward（MMDiT 结构天然支持 batch 维，F4）；k=1 时直通零开销（串行评测模式零损耗）；
3. **会话粘性**：session_id=port 固定；per-port 状态表（回合历史/集成缓冲/标定态/任务预设）严格键控隔离（F1 Approach 2 要求）；压测验证无串扰；
4. **故障隔离**：单端口 handler 崩溃不影响其他端口；后端实例崩溃 → 健康检查摘除 + 请求转移 + 端口层返回 tail-hold 悬停 chunk（复用 RTC watchdog），杜绝 ACTION REJECTED / 心跳断；
5. **公平调度**：per-port 延迟预算（deadline=2×p95_port）；F1「randomized order」不押注并发，但一旦并发，短任务优先 + 轮转，防单端口长请求阻塞其他端口（§6 记录每步延迟，尖刺进可信度）；
6. **显存预算表**：6B fp16 ≈ 12GB 权重 + 激活；单 GPU 单实例支撑全端口；N 大或延迟不达标时加 GPU 横向扩 BackendPool（Approach 1 是 N 份模型，IFS 是 1..G 份，G≪N）；
7. **降级链**：Fabric 崩溃 → 端口层独立降级为本地 tail-hold/OTG 悬停（合法动作流）；恢复后自动回归。

**与现有方案差异**：B12 RTC 机制 5 只有「共享后端+状态隔离」一句；IFS 给出完整架构、排队模型、故障树与压测方案；官方 Approach 2 无参考实现（F1），model_server（F5）是单端口单指令——IFS 是两者之上的缺失层。

**所需资源**：1-2×GPU 推理机；无额外数据。

**风险**：R-B1304 N 公布时间晚 → 无状态端口层，扩容零成本；R-B1305 并发模式未知 → 双模式兼容（k=1 直通）；R-B1306 端口串扰 → 状态表单测 + 端口级进程隔离兜底；R-B1307 合批引入延迟 → W 自适应 + 队列空直通。

### 1.3 IP-B1303 TCG：赛制感知治理（Tournament-aware Governance & Scheduling）

**一句话**：把每回合 obs.language 当免费任务 ID，路由到 32 任务的离线先验预设（速度/精度/姿态/恢复/保持强度），并修正官方模板的 per-episode 指令注入缺口；配合步骤分经济学（保已得步骤、快速止损）最大化平均成功率+步骤分期望。

**A. 任务路由**：
```
Algorithm TCG-Bind (每回合 reset() 后首步调用一次):
  1. lang = obs["observation.language"]
  2. 两级匹配：a) 关键词/模板表（32 任务 instruction 模板，离线从数据集
     task_index↔language 抽取） b) 轻量文本相似度（embedding 余弦）
  3. conf ≥ 0.8 → 预设 P；否则 default（= 无先验，等价 B12 行为）
  4. P 注入：RTC(tail-hold 强度/速度增益)、SSM(阶段先验/进近轴)、
     MFD(残差通道权重)、CBF(速度限幅)、KKG(姿态约束带)
```

**B. 任务族预设表**（离线从 32 数据集统计动作幅度/速度/双手占用得出，推断+可校验）：

| 任务族 | 代表任务 | 预设要点 |
|---|---|---|
| 精细插入 | PlugCharger, PlugInEthernet, SyringeWaterTransfer, ArrangeTestTubes | 强 tail-hold、低速限幅、SSM 接近段加长、KKG 姿态约束带（rpy 保持）、抓取修正 δ_grasp 权重高 |
| 摆放排列 | ArrangePlates, ColorArrangement, StackBowls, PaperCupStacking, Organize* | PGT 桌面系目标验证、放置高度门控、KNOCK 残差权重高 |
| 双手协调 | FoldTowel, PackBag, PackDoll, ZipUp, Unlock | 双臂 capsule 守卫激活、双手阶段同步先验 |
| 倾倒/注液 | PourOutMedicine, SyringeWaterTransfer | 末端 rpy 约束、慢速倾倒段 |
| 挂/摘 | HangCup, PlacePhotoFrame, RemovePinnedNote | 近场腕相机几何接管（B12 PGT 悬空物路径） |
| 拣选 | FruitSorting, PickOutBatteries, ConveyorSorting | 周期性动作节奏、MISS 恢复优先 |

**C. per-episode 指令注入**（F5 缺口修正）：wrapper 从 obs.language 读指令，转换为 base 的上下文输入（WLA 训练即以 language 条件化）；官方 model_server 若为单指令实例 → 改造为 obs 注入路径或按指令缓存 KV（多指令预取）。标注：WLA server 指令更新机制未核实（推断：需改造/验证）。

**D. 步骤分经济学**：
- 目标函数：E[score] = E[成功率] + E[步骤分|失败]（双指标，F3/F9）；
- 规则：MFD 判定不可恢复（关键物出界/任务前提破坏）→ 尽快收拢回安全位（abort-to-safe），停止无意义探索——降低 KNOCK 风险、降低 §6 异常动作记录、若有单回合时限则腾出预算（时限未核实，标注推断）；
- 恢复预算：每回合恢复动作总预算 ≤3 次，超出进入保步骤模式（保护已完成步骤的物体不再触碰）。

**与现有方案差异**：竞争者把 32 任务当通才模型的 32 次重复调用；TCG 是 wrapper 层免费的任务先验注入，且第一个明确处理「官方模板单指令 vs 评测每回合换指令」的缺口（F5）。

**所需资源**：无算力（模板表离线统计）；32 数据集 language/task_index。

**风险**：R-B1308 任务分类错误 → 置信门控 + default 兜底；R-B1309 预设与 SSM/RTC 交互 bug → 预设只改参数不改控制流；R-B1310 评测指令措辞与数据集模板偏差 → 相似度匹配 + 阈值放宽为「族级」预设。

## 2. 集成：PolicyWrapper v3（ARENA 栈）与 IFS 部署

### 2.1 wrapper（per-port 会话实例）

```python
class ArenaSession:
    def __init__(self, base_backend, cfg):
        self.base = base_backend          # IFS 句柄（共享后端）或本地模型
        self.pgt = PGT()                  # B12 桌面孪生
        self.rtc = RTC()                  # B12 集成/失效/watchdog/tail-hold
        self.mfd = MFD()                  # B12 残差族（r_pose 源升级）
        self.kkg = KKG()                  # IP-B1301 FK/守卫/pivot/可达性
        self.tcg = TCG()                  # IP-B1303 任务路由
        self.dip = DIP(); self.ssm = SSM(); self.cbf = CBF3D(); self.otg = OTG()

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["control_space"] = "joint"                    # 见想法区第 9 条
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_arm":  [-4, -2, 0],
            "observation.state.right_arm": [-4, -2, 0],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0]}
        m["image_resize"] = {"observation.images.cam_left_high":  [240, 320],
                             "observation.images.cam_right_high": [240, 320],
                             "observation.images.cam_left_wrist":  [128, 128]}
        m["action_chunk_size"] = 16                      # 大 chunk + RTC 事件弃用
        return m

    def get_action(self, obs):
        if self.tcg.task is None:
            self.tcg.bind(obs["observation.language"])   # 首步路由（IP-B1303）
        m = self.pgt.update(obs)                         # 桌面系 3D 状态 + 事件
        q = self.kkg.fk_predict(obs, self.rtc.pending)   # FK 期望 ee 轨迹（IP-B1301）
        f = self.mfd.residuals(obs, fk_trace=q,          # 残差源=FK（B12 升级）
                               preset=self.tcg.preset)
        e = self.dip.fuse(m.events, f.faults)
        c, u = self.ssm.update(m, e, preset=self.tcg.preset)
        if e: self.rtc.invalidate()                      # 弃用剩余 chunk、停集成
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=2 * self.rtc.p95)
        chunk = self.kkg.guard(chunk, obs, preset=self.tcg.preset)  # 限位/自碰/奇异
        chunk = self.cbf.filter3d(chunk, m)
        if e and not f.recoverable:
            return self.mfd.abort_to_safe(chunk)         # 步骤分止损（IP-B1303）
        return self.otg.tail_hold(chunk, phase=self.ssm.phase,
                                  preset=self.tcg.preset)

    def _infer(self, obs, c, u):
        a = self.base.get_action(obs, context=(c, u),       # language 注入路径
                                 preset=self.tcg.preset)
        return self.rtc.ensemble(a)

    def reset(self):
        self.pgt.reset(); self.mfd.reset(); self.ssm.reset()
        self.rtc.reset(); self.tcg.reset()               # 每回合清回合态
        return {"ok": True}
```

### 2.2 IFS 部署层（wrapper 之外）

```python
class PortEndpoint:                                    # ×N，端口 8765..8765+N-1
    def __init__(self, port, fabric):
        self.session = ArenaSession(base_backend=fabric.handle(port))
        self.p95 = RingBuffer(1024)
    async def on_message(self, raw):
        obs = msgpack_unpack(raw)                        # JPEG 解码 4 路
        t0 = now()
        chunk = await self.session.get_action(obs)       # 含 deadline 预算
        self.p95.push(now() - t0)                        # per-port 延迟自审计（§6）
        return msgpack_pack(chunk)

class InferenceFabric:                                 # 共享后端（IP-B1302）
    async def handle(self, port): return BackendHandle(session_id=port, pool=self)
    async def get_action(self, session_id, obs, deadline):
        fut = self.queue.submit(session_id, obs, deadline)
        return await fut                                 # 合批窗口 W 内聚合 k 个请求
                                                         # → 一次 batched forward
```

## 3. 形式化

**定义 4（FK 链标定）**：FK*(q) = R · FK(q; θ0) + t，其中 (θ0, R, t) 由配对集 {(q_i, T_i)} 上 min Σ ‖log(R·FK(q_i;θ0)·T_i⁻¹)‖² 的块坐标下降解出；σ_fk = 内点残差中位数。

**命题 3（FK 残差优势）**：设实测 ee 含噪声 ε_obs ~ N(0, σ_obs²)，FK 校准残差 ε_fk（与 base 模型无关）。对任意 base 故障 g≠0（自预测偏移），模型自预测残差 r_self = ‖(pred+g) − obs‖ 当 g 与预测误差反号时可被抵消（漏检）；FK 残差 r_fk = ‖FK*(q) − obs‖ 与 g 统计独立，检测功效只受 ε_fk+σ_obs 支配 → 对模型侧故障检测功效严格不劣，阈值 θ = 3√(σ_fk²+σ_obs²)。证明要点：独立性 + 误差源分解。□

**定义 5（IFS 合批延迟）**：N 个端口到达流周期 T_exec = T_a/30s；合批窗口 W；k 个请求一次前向耗时 S(k) ≤ S1 + βk。p95_port ≤ W + S(k_max)。稳态无积压（确定性到达）：W + S(k_max) ≤ T_exec。

**命题 4（扩容复杂性）**：端口层新增一个端口资源增量 O(1)（一个 asyncio task + SessionState）；总容量约束为 λ_total·S(1) ≤ G·(1−ρ_reserve)，λ_total ≤ N/T_exec → N 公布后仅需校验不等式，不改动模型。□

**定义 6（TCG 门控）**：预设 P 生效当且仅当 sim(lang, 模板) ≥ τ=0.8；default 预设 ≡ B12 参数集，故 TCG 行为空间是 B12 的超集且包含恒等映射（退化为 B12，不引入新风险路径）。

## 4. 复杂度

| 模块 | 耗时 | 硬件 |
|---|---|---|
| FK（自写 URDF 链或 pinocchio） | ~0.05ms/帧/臂 | CPU |
| FK 残差（chunk=16 步） | 1-2ms | CPU |
| 限位 + DLS | <0.5ms（奇异稀有触发） | CPU |
| capsule 自碰撞（<20 对） | 0.2-0.5ms | CPU |
| 可达性球检 + IK 兜底 | <0.01ms / 稀有 5-20ms | CPU |
| TCG 模板匹配（首步一次） | <1ms | CPU |
| 端口层编解码+转发 | <0.5ms | CPU |
| 合批调度 | 异步，W≤50ms 自适应 | CPU |
| wrapper 总计（不含 base） | ~8-16ms | CPU |
| base 推理（WLA-6B） | 50-150ms（合批摊销后 per-port 更低） | GPU |

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1301 | FK 校准漂移（URDF 零位/固件约定不一致） | 数据集回归校准 + 在线 EWMA 偏置自愈 | 残差源回退 base 自预测（B12 原案） |
| R-B1302 | pivot 语义未知（速度/位置） | 回放验证 pivot↔lower_body 一致性 | 只做保守 waist/关停 pivot 注入 |
| R-B1303 | 自碰撞模型过保守 | 膨胀系数可调 + 仅近距离激活 | 关闭守卫，仅限位裁剪 |
| R-B1304 | N 公布晚、资源难规划 | 端口层无状态、扩容 O(1) | Approach 1 每端口独立进程 |
| R-B1305 | 评测并发模式未知 | 双模式兼容（k=1 直通） | 固定串行调度 |
| R-B1306 | 端口状态串扰 | per-port 状态表 + 压测 | 端口级进程隔离 |
| R-B1307 | 合批引入延迟尖刺 | W 自适应 + 队列空直通 | 关闭合批（k=1） |
| R-B1308 | 任务分类错误 | 置信门控 τ=0.8 + default 兜底 | 全 default（=B12） |
| R-B1309 | 预设与 SSM/RTC 交互 bug | 预设只改参数不改控制流 | 逐模块灰度启用 |
| R-B1310 | 评测指令措辞偏差 | 相似度匹配 + 族级预设 | 关键词匹配降级 |

## 6. 继承点升级与修剪

| 旧点 | 状态 | 说明 |
|---|---|---|
| B12 MFD | **升级** | r_pose 残差源从 base 自预测 → FK 物理预测（IP-B1301 命题 3）；r_obj 参考轨迹升级为 FK 末端轨迹 |
| B12 RTC | **拆分** | 集成/事件失效/watchdog/tail-hold 保留；「N 端口共享后端」机制 5 升格为 IP-B1302 IFS |
| B12 PGT | **维持** | 主线不变；新增 KKG 可达性门控消费其目标点、uni_calib（F8）作离线一致性参考 |
| B11 DSR / SSM | **维持** | 事件语法与阶段机不变；TCG 预设路由其参数 |
| B12 CBF 速度限幅 | **维持** | 降级后的简单版；TCG 任务族给限幅系数 |
| B11 SLCE | **维持 backlog** | WLA LoRA 代码已开源（F4）解锁实施条件；TCG 失败分布统计为它备好数据管道 |
| B12 chunk=8 假设 | **修剪** | 修正为「全局自声明 T_a，大 chunk + 事件弃用更优」，候选 12-16 实测定 |

## 7. 实验设计

### e-B1301 KKG 校准与守卫
- **数据**：G1_Dex1_HangCup/ArrangePlates/FoldTowel 回放 (joint, ee_pose_base, recomputed_ee_valid)；g1_description URDF
- **假设**：FK 校准后重投影误差 ≤5mm；r_pose=FK 残差对注入故障（MISS/SLIP/STUCK 各 50 例）检测召回 ≥80% 且误报 ≤1/100 步——优于 base 自预测残差（B12 原案对照）；限位/自碰撞守卫在正常回放中干预率 ≤2%（过保守检查）；σ_min(J) 低值与 STUCK 事件显著相关（相关性检验）
- **指标**：FK 重投影误差、残差检测 P/R、守卫干预率、pivot 注入前后的可达目标覆盖距离（保守版仅统计，不启用）

### e-B1302 IFS 部署
- **数据**：本地 N=1..8 模拟端口 + example_env 桩 + 人为注入（后端崩溃/200-500ms 抖动/双端口并发）
- **假设**：per-port p95 ≤ 单端口基线 ×1.15（N≤4）；后端崩溃 → 端口层悬停兜底响应 ≤50ms、无 ACTION REJECTED；双端口 reset 交替 1000 轮零串扰；k=1 直通开销 ≤2ms
- **指标**：per-port p50/p95/max、合批吞吐增益、故障恢复时间、状态隔离断言

### e-B1303 TCG 路由与止损
- **数据**：32 数据集 (language, task_index) 全量 + 回放流
- **假设**：32 任务模板匹配准确率 ≥95%；错误路由时 default 兜底触发率 100%；族级预设消融：行为合理性代理指标（速度超限率、KNOCK 事件率、异常姿态率）相对 B12 基线单调不升、精细插入族下降 ≥20%
- **指标**：匹配混淆矩阵、代理指标族间对比、止损触发的假阳性率（对可恢复任务误止损 ≤5%）

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1301 KKG | FK 是免费物理预言；MFD 残差需与 base 独立 | 无参赛者用 FK 当运行时基础设施；残差源升级 | 高 | URDF 开源+数据集回放 | ①离线校准 ②残差接入 MFD ③三守卫 ④pivot 保守版 | 校准漂移 R-B1301 | **新增·主线** |
| IP-B1302 IFS | N 未公布+端口数硬约束+Approach 2 无实现 | 端口数与模型数解耦；官方模板缺失层 | 高 | 1-2×GPU | ①端口层 ②合批 ③故障树 ④压测 | 并发模式未知 R-B1305 | **新增·主线** |
| IP-B1303 TCG | 平均成功率梯度在低分任务；language 是明牌；官方单指令缺口 | 32 任务先验注入 wrapper；指令注入修正 | 高 | 无算力 | ①模板表 ②预设族 ③指令注入 ④止损规则 | 分类错误 R-B1308 | **新增·主线** |
| B12 PGT | 桌面系度量地基 | 本体自标定单应 | 高 | 无新传感器 | 已设计 | 漂移 R-B1201 | 继承·主线 |
| B12 RTC | §6 延迟是评分面 | 集成/失效/tail-hold | 高 | 1×GPU | 已设计 | 语义未知 R-B1204 | 继承·主线（拆出 IFS） |
| B12 MFD | 失败恢复=步骤分 | FK 残差升级 | 高 | 无 | 已设计 | 误报 R-B1207 | 继承·升级 |
| B11 DSR/SSM | 人扰回滚 | — | 高 | — | — | 误判 R-B1101 | 继承·维持 |
| B11 SLCE | 持续学习 | LoRA 代码已开源（F4）解锁 | 中 | LoRA 算力 | 待 base 实测 | 遗忘 | 继承·backlog |
| B12 CBF 限幅 | 安全 | 简单速度限幅 | 中 | — | — | 过约束 | 继承·维持 |

## 9. 来源清单（检索日期均为 2026-12-04）

1. unibot_submission README §1-§6（§5 N 端口全文、§6 可信度）：https://github.com/unitreerobotics/unibot_submission
2. unifolm-wla README（6B/64 任务/2500h/开源计划）：https://github.com/unitreerobotics/unifolm-wla
3. robot_action_state_processing_en.md（统一动作空间、chunk_size=30、waist/torso 切片、q01/q99）：https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md
4. train_action_expert_en.md（Model Server、--instruction 固定指令、adapter）：https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md
5. HF G1_Dex1_HangCup README（action 全表、Dex1 5.5→0.0、pivot[7]、d435）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
6. HF collection「UniBot-V1 Challenge Dataset」（32 子集）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
7. unitree_ros robots/ 目录（g1_description 等）：https://github.com/unitreerobotics/unitree_ros
8. uni_calib：https://github.com/unitreerobotics/uni_calib
9. unibot.unitree.com（所有路由 SPA 空壳，HTTP 567；榜单沿用 B12「Coming Soon」记录）
10. 「榜首成功率 <30%」：用户提供先验，仍未核实

## 10. 本轮最值得押注

**KKG（IP-B1301，FK 物理残差）**——唯一的乘法组件：一次离线校准同时升级 MFD 检测可靠性、守卫动作安全、门控可达性，且不依赖任何未核实假设。
<!-- ARTIFACT:END -->
