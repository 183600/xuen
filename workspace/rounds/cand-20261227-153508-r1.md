<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（UniBot 世界挑战赛；灵感词：模型量化 / 力觉传感 / 机器人）

> 说明：状态文件前一轮保存的 UniBot 基线（灵感词：价值对齐/通用机器人/安全对齐，清单 N1-N9）在本轮整体并入新清单 C1-C10：N8+N9 合并为 C1，N2 升级为 C3（加入力代理通道），N1/N5 保留为 C2/C6（补入新证据），N3/N7/N4/N6 保留为 C7/C8/C9/C10（N4、N6 降级）。本轮检索日期 2026-12-27；全部来源、链接与访问方式见产物区第 0 节。

## 1. 本轮检索核实的新事实（相对上轮基线）

1. **完整榜单（8/8 行，含步骤分）首次取得**：#1 MolmoAct/DexHacker 29.7%/39.0、#2 WALLOSS/Generalist Robotics 28.5%/38.9、#3 DreamZero/World Model Lab 27.9%/37.9、#4 spirit/VLAGO 25.9%/34.4、#5 DM/Embodied AI Institute 23.5%/31.7、#6 PI/RoboReasoner 22.8%/30.6、#7 GigaBrain/xembody 22.6%/29.5、#8 gr00t/Humanoid Dynamics 20.5%/28.1。前 3 名均 <30%，与给定前提一致；步骤分为榜单原生列（非推算）。
2. **规则正文部分可读（重要突破）**：每任务 10 次独立运行，5 类泛化（位置/干扰物/背景/未见物品/人为干扰）各出现 2 次；仅通才模型赛道计分（单模型完成全部 32 任务，不得混用多模型，模型类型不限——World Model/VLA 均可）；排序规则 = 32 任务总平均成功率 → 步骤分 → 提交日期早者优先；**存在不计分的单任务测试通道**（可直接用于工程冒烟）。
3. **提交接口契约精确化（README 全文 + example_env.py 源码）**：观测目录 12 键（4 路 480×640 RGB 相机、双臂各 7 关节位置、EE 位姿 6 维、夹爪开度 1 维、lower_body 15 维、language 字符串）；joint/ee 控制互斥；action 必带双夹爪 + pivot[7]；chunk 首维 = action_chunk_size；dtype 严格 float32；token 双处 HMAC 校验；**N 台机器人从 8765 起连续端口、每端口须独立完成整个交互流程**；README 新增 §6「交互质量与结果可信度」：每步响应延迟及其波动、返回动作的统计规律会被记录，并可能随成绩一并展示。
4. **观测与数据集均无力矩/effort 通道（力觉灵感词的硬约束）**：Dex1 夹爪 1 维开度（5.5→0.0，开→合）；数据 30fps、AV1 480×640；PlugCharger 单任务 1.02k 集 / 463,451 行 / 12.9GB。
5. **挑战页出现「得分点（满分 100）Scoring Steps」与「T00」标签**：步骤分大概率按任务内里程碑计分（每任务满分 100），精确公式待复核。
6. **TabTabTab 复盘全文复核**：每任务 10 次 × 180s（其参赛转述）；33k 演示、每任务 2-11 小时；杭州 8 台机器人并行 4 小时、每 lane 2×H20 policy + 1×H20 orchestrator、约 1s/policy 调用；orchestrator 每 16 tick（约 0.5s）运行、完成检测 17%→90%；**缓存 chunk 技巧**（对外声明只服务 16 步、内部 32 步计划隔次重规划）；**目标-观测残差检出夹爪硬件故障**（命令闭合但观测位置不动，官方修复后重跑）；Unitree 遥操作栈 WeightedMovingFilter(0.4,0.3,0.2,0.1)、IK 惩罚、真机位置增益 80/40；评测噪声 17% 场景翻转率 → 100 集/策略才可信约 11.5 点差。
7. **量化文献锚点**：OpenVLA 官方支持量化 LoRA（bitsandbytes 4bit）、OFT 配方 25-50× 提速且成功率更高、FAST 动作 tokenizer 至 15× 提速；DeeR-VLA（NeurIPS 2024）动态早退按情境调整激活深度、显存/计算显著下降且性能持平。

## 2. 榜单结构的新解读

- **步骤分/成功率比高度线性**（8 强比值 1.31-1.37，均值约 1.34）：没有任何队伍找到「低成功率高进度」的独立杠杆。结合挑战页「得分点（满分 100）」，步骤分大概率就是各任务得分点的完成比例，与成功率强耦合 → **把子任务边界对齐官方得分点是双指标同时受益的做法**；found34 式「独立保步骤分」路线收益上限有限（其审计出的分段错误也证明无接触 grounding 的进度标签不可靠）。
- **双指标都低 → 长程完成仍是共同瓶颈**：榜首成功 29.7%、步骤 39.0；TabTabTab 自报进度 52.1（协议/日期不同不可直接比）提示步骤分天花板远未到——大量评测价值仍在「多完成几个得分点」。
- **榜单主流是开源底座微调**：#1 MolmoAct2、#6 PI-0.5、#8 GR00T N1.5 等家族开放可得，#2 WALL-OSS-0.5 为 VLA；唯一 WAM（#3 DreamZero）与 #1 仅差 1.8 点。底座不是唯一决定因素，数据/子任务/完成判定/系统才是。
- **延迟与算力从「工程细节」升级为「评分面」**：README §6 可信度条款 + 180s 硬时限（TabTabTab 因 LLM 思考太慢放弃 agentic 路线）+ 8 台并行 4 小时对推理服务的持续压力 → 推理延迟的**稳定性**与动作输出的**统计规律性**都进入可信度评价。

## 3. 灵感词 → 创新方向映射

- **模型量化 → 量化可信运行时（C4）+ 延迟预算内的重排（C7）**：量化的目的不是「更小」，而是「同一算力预算下放下 N 个端口副本 + 为 VAO/重排/安全外环挤出延迟 + 降低延迟波动（§6 可信度）」。方法栈：W4A16 权重量化主干（AWQ/GPTQ）+ 动作专家保持 FP16（流匹配/扩散头对量化敏感）；DeeR 式动态早退按情境调深度；底座兼容时用 OFT/FAST 类并行/压缩动作解码；KV cache 量化与 image_resize 带宽优化；value/事件/HASS 小头 INT8 上 CPU；TabTabTab 缓存 chunk 技巧直接复用。
- **力觉传感 → 无传感器力代理栈（C3 标注 / C5 执行 / C6 安全）**：API 无力矩是本轮最重要的约束发现，力觉路线整体重构为「从已有观测重建接触状态」三层信号：① **目标-实际残差**——自己发出的 chunk 目标与 obs 返回的实际位置之差（TabTabTab 已实证可检夹爪故障；真机位置增益 80/40，外力/接触下会产生可测偏差）；② **运动学差分**——夹爪宽度变化率（Dex1 5.5→0.0 单调区间）、EE 速度骤降与停滞时长；③ **视觉接触验证**——腕部相机物体随动、插入偏转。主战场是 6 个插入/接触类任务（PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、Unlock）+ VAO 完成谓词 + HASS 异常接触检测。
- **机器人 → 执行层与本体约束（并入 C1/C2/C5）**：30fps、WeightedMovingFilter 四抽头平滑、IK 惩罚、chunk 执行长度按底座调（Pi0.5 执行 10-16/25、UniFoLM-VLA 25/25）、双臂协调任务的存在——执行层不是废料，它决定同一模型在真机的实际得分；policy 侧输出平滑性本身也进入 §6 可信度统计。

## 4. 创新点清单（第 1 轮 v2，C1-C10）

| 编号 | 名称 | 灵感词 | 优先级 | 与上轮关系 | 一句话假设 |
|---|---|---|---|---|---|
| C1 | 契约与规范化运行时（Conformance-First Runtime） | 机器人 | P0 | N8+N9 合并 | 契约测试 + 任务名/得分点规范化 + 单任务通道冒烟，消除一切非模型原因的归零 |
| C2 | VAO 价值对齐分层主控（得分点对齐版） | 机器人/量化 | P0 | N1 保留升级 | 子任务 prompt + 物理完成判定 + 得分点对齐 + 180s 预算调度，双指标同升 |
| C3 | 力代理事件标注管线（Force-Proxy Labels） | 力觉传感 | P0 | N2 升级 | 目标-实际残差 + 夹爪动态 + 视觉差分，生成可靠子任务/接触标签 |
| C4 | 量化可信运行时（Quant-Credible Runtime） | 模型量化 | P0 | 新增 | W4 主干 + FP16 动作头 + 动态早退，p95 延迟降 ≥40% 且成功率损失 ≤1 点 |
| C5 | 力代理执行层（插入任务专攻） | 力觉传感/机器人 | P1 | 新增 | 接触后降速 + 残差监测 + 小步搜索，插入类子任务完成率 +10 点 |
| C6 | HASS 人机安全屏蔽（+残差通道） | 机器人 | P0 | N5 保留升级 | 视觉 + 残差异常融合，人为干扰子集碰撞 -50% 且任务分 -≤2 点 |
| C7 | Rubric Value Head + 候选重排 | 模型量化 | P1 | N3 保留 | 量化腾出的延迟预算内 K≤4 重排，关键子任务增益覆盖延迟成本 |
| C8 | RAG-VLA 演示记忆检索 | 机器人 | P1 | N7 保留 | 检索 33k 演示关键帧/位姿先验，未见轴增益 > 已见轴 |
| C9 | 价值对齐偏好微调 | 模型量化 | P2 | N4 降级 | 段级偏好 LoRA-DPO，仅在 C2/C3/C7 验证后小学习率投入 |
| C10 | VA-WAM 价值对齐世界模型（量化蒸馏路径） | 模型量化 | P2 | N6 保留 | WAM 只作离线评分器/蒸馏教师，量化后蒸馏回 VLA，不进在线路径 |

## 5. 本轮取舍

- **P0 = C1 + C2 + C3 + C4 + C6**：五项均可在不重训大模型的前提下落地。C4 是本轮唯一「新增即 P0」——它同时服务可信度评分（§6）、N 端口部署成本与外环延迟预算，且量化协议完全离线可证伪。
- **力觉路线遵循 API 约束**：不假设有硬件力/触觉；一切「力」信号从已有观测重建（残差/差分/视觉），并把 TabTabTab 的故障检测案例工程化为通用接触监测。
- **步骤分押注从「独立保底策略」转向「得分点对齐」**：榜单线性关系 + found34 的教训说明步骤分与成功率强耦合、独立保底上限有限；步骤分收益放进 C2 的子任务/得分点里程碑设计。
- **N4/N6 降级为 P2**：偏好微调需算力且有遗忘风险；14B 级 WAM 推理与 180s 限时不友好 → 只保留离线评分/蒸馏用途。
- **量化不做「为量化而量化」**：验收线 = 成功率损失 ≤1 点、p95 降 ≥40%、延迟抖动不升（§6）；不达标即回退 INT8/FP16。

## 6. 本轮可证伪假设

- H1（C4）：W4A16（AWQ/GPTQ）量化 7B 级 VLA 主干、动作头保持 FP16，在 32 任务离线回放集上回放 top-1 动作一致率 ≥99%、chunk L2 ≤ FP16 的 1.05×；p95 延迟降 ≥40%；N=3 端口并发压测无超时。不达标回退 INT8/FP16。
- H2（C5）：插入 3 任务（PlugCharger/PlugInEthernet/DisconnectEthernet）上「接触后降速 + 残差监测 + 小步搜索」比朴素 chunk 执行子任务完成率 +≥10 点（每臂 ≥50 集，按 17% 翻转率功效表：50 集可信差约 16.3 点，故 +10 点为保守线）。
- H3（C3）：加入残差与夹爪动态通道后，subtask 边界 F1 显著高于纯百分位基线，抓取成功检测准确率 ≥90%。
- H4（C6）：人为干扰子集碰撞事件 -≥50%，任务分 -≤2 点。
- H5（C2）：VAO 完成检测 F1 显著高于 LLM-only 监控；步骤分增益 ≥3-5 点。
- H6（C1）：32 任务冒烟 + 契约测试 100% 通过（含 float32/shape/token/连续 episode 状态隔离）。
- H7（C7）：K≤4 重排 p95 增量 <300ms 且关键子任务增益为正，否则剪掉。
- H8（C8）：未见物体/背景轴增益 > 已见轴增益。

## 7. 本轮最值得押注（一句话）

**「量化可信运行时（C4）+ 力代理执行层（C5）」的组合**：前者把 README §6 可信度条款、多端口部署与 180s 硬时限转化为可工程化的确定性收益，后者用目标-实际残差在无力矩 API 上重建接触感知、专攻 6 个插入/接触任务——两者都不依赖重训大模型、可离线证伪，且直指榜单前 8 名无人系统化涉足的空白。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 世界挑战赛 · 第 1 轮产物：事实核查、榜单拆解与创新点清单（灵感词：模型量化 / 力觉传感 / 机器人）

> 对应想法区 C1-C10。检索日期：**2026-12-27**。本轮整体覆盖上轮产物；来源编号重排为 S1-S20（与上轮编号不兼容，上轮内容已并入/修剪进本版）。外部信息均标注检索方式：直读 / r.jina.ai 渲染 / 搜索快照 / 自报第三方。

## 0. 来源表（检索日期均为 2026-12-27）

| 编号 | 来源 | 用途与访问情况 |
|---|---|---|
| S1 | https://unibot.unitree.com/ | 官网首页；直读成功。赛事愿景（抓取/放置/双手协调、单模型多任务）、双指标说明、榜单入口。 |
| S2 | https://unibot.unitree.com/challenges.html | 挑战页；直读成功。32 任务 / 32,000 演示 / 169 小时；**「得分点（满分 100）Scoring Steps」与「T00」标签**；提交流程（注册→提交模型→预约测试→本地部署 obs→action API→评测系统连真机→自动计分上榜）。 |
| S3 | https://unibot.unitree.com/leaderboard.html | 榜单页直读；未登录显示「即将发布 Coming Soon」。 |
| S4 | https://r.jina.ai/https://unibot.unitree.com/leaderboard.html | 榜单渲染快照；**取得完整 8/8 行（含步骤分列）**。 |
| S5 | https://unibot.unitree.com/details.html?model=MolmoAct2&user=DexHacker | #1 详情页；直读仅得壳（视频占位「加载中」）；32 任务英文名沿用上轮渲染记录。 |
| S6 | https://unibot.unitree.com/details.html?model=WALL-OSS-0.5&user=Generalist%20Robotics | #2 详情页参数确认（WALL-OSS-0.5 / Generalist Robotics）。 |
| S7 | https://github.com/unitreerobotics/unibot_submission | 提交仓库 README **全文可读**：观测/动作目录、metadata schema、多端口部署、§4 token、§5 参考实现、**§6 交互质量与结果可信度**。 |
| S8 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_env.py | `example_env.py` 源码全文：OBSERVATION_SPEC / JOINT_ACTION_SPEC / EE_ACTION_SPEC、obs_delta_indices 与 image_resize 校验逻辑、HMAC token 校验、shape/dtype 严格断言。 |
| S9 | https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh | 官方规则手册（中文）；**r.jina.ai 部分可读（第 1 章 + §2.1）**：单模型不得混用、类型不限、10 次/任务、5 类泛化各 2 次、排序规则、单任务测试通道不计分。后续章节待复核。 |
| S10 | https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh | 官方规则手册（英文）；本轮未读，待复核。 |
| S11 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 数据集集合；32 个 G1_Dex1_* repo、更新 2026-10-14、每任务约 1k 集（970-1.53k）、Apache-2.0。 |
| S12 | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger | 数据集卡（PlugCharger）：**完整字段表**——观测/动作均为位置量、**无 effort/力矩**；Dex1 夹爪开度 5.5→0.0（开→合）；30fps、AV1 480×640×3；1.02k 集 / 463,451 行 / 12.9GB。 |
| S13 | https://tabtabtab.ai/blog/unibot-challenge | TabTabTab 参赛复盘（2026-12-18 发布）；**r.jina.ai 全文取得**：31.6%/52.1 自报、每任务 10 次 × 180s、8 台并行 4 小时、FLUX 3 Action + Qwen3.5-9B orchestrator、subtask prompt 对照表、完成检测 17%→90%、缓存 chunk 技巧、夹爪残差故障检测、WeightedMovingFilter、功效分析（17% 翻转率）。**自报成绩，非官方榜单。** |
| S14 | https://huggingface.co/palontologist/found34-muscle-memory 与 https://github.com/palontologist/unibot-muscle-memory | found34 无视觉模型（上轮已读）：800,513 参数、自认成功率近零、分段/标签/尺度审计问题。 |
| S15 | https://kineticblocks.com/open-data/unitree-unibot-v1-challenge | 第三方数据汇总（上轮已读）：33,276 episodes、约 25GB/repo、LeRobot v3.0+AV1。 |
| S16 | https://allenai.org/blog/molmoact2 与 https://github.com/allenai/molmoact2 | MolmoAct2 公开架构：Molmo2-ER 具身推理 VLM 主干 + flow matching 动作专家（上轮已读），用于解释 #1 家族。 |
| S17 | https://dreamzero0.github.io/ 与 https://arxiv.org/abs/2602.15922 | DreamZero 公开资料：Wan2.1-I2V-14B 视频扩散 WAM（上轮已读），用于解释 #3 家族。 |
| S18 | 2026-07-10 赛事发布媒体交叉报道（sina/ifeng/smzdm/zhihao/zol，链接见上轮记录） | 32 任务 / 32,000 演示 / 169h / 五类泛化交叉确认。 |
| S19 | https://github.com/openvla/openvla | OpenVLA README（本轮全文可读）：**量化 LoRA**（bitsandbytes 4bit，支持低显存微调）、**OFT**（2025-03：并行连续动作解码 + chunking，25-50× 提速且成功率更高）、**FAST**（2025-01：动作 tokenizer 压缩，至 15× 提速）、微调数据采集最佳实践（5-10Hz、连续慢动作、一致策略）。 |
| S20 | https://arxiv.org/abs/2411.02359 与 https://github.com/yueyang130/DeeR-VLA | DeeR-VLA（NeurIPS 2024，本轮检索确认）：VLA 动态早退框架，按情境自动调整激活的 MLLM 深度，显存/计算显著降低且性能持平；官方代码与模型开放。 |

**事实强度标记**：官方确认 = S1/S2/S7/S8/S11/S12 + S9 已读部分；渲染快照 = S4/S9/S13（r.jina.ai）；自报/第三方 = S13/S14/S15/S18；待复核 = S9 未读章节、S10、180s 官方原文、N（端口数）确切值、得分点精确定义、外部模型/数据许可。

## 1. 赛事事实核查

### 1.1 赛制与评分（已核实部分）

- **平台与赛道**：Unitree G1 + Dex1 夹爪；仅「多任务通才模型」赛道计分——单模型完成全部 32 任务，**不得混用多模型**，模型类型不限（World Model、VLA 均可）`[S9 §1.1-1.2]`。
- **每次评测**：每任务 10 次独立运行；5 类泛化（位置 / 干扰物 / 背景 / 未见物品 / 人为干扰）**各出现 2 次**；每任务的逐类型设定有官方 wiki 参照 `[S9 §2.1]`。
- **排序**：32 任务总平均成功率 → 步骤分 → 提交日期早者优先 `[S9 §1.2]`。注意：规则原文把「步骤分」写作计分列、把排序写成「成功率相同时按步骤分」，与榜单页「按平均成功率与步骤分综合排序」一致。
- **单任务测试通道**：不计分，可对单任务单独测试 `[S9 §1.2]`——这是低成本工程冒烟与 A/B 验证的官方工具（上轮不知晓）。
- **计分结构**：挑战页出现「得分点（满分 100）Scoring Steps」与任务步标签「T00」`[S2]` → 步骤分大概率按任务内里程碑计分（每任务满分 100）；榜单步骤分均值 28-39 与「成功率×进度」的量级吻合。精确得分点清单与公式待复核。
- **超时**：每集 180s（TabTabTab 转述）`[S13]`；官方规则未读到原文 → 待复核。
- **部署责任**：选手全权负责推理服务部署与运维；平台仅远程调用 API、不托管模型；评测全自动，要求稳定在线推理与统一约束下的公平性 `[S9 §1.1]`。

### 1.2 排行榜（8/8 行，2026-12-27 渲染快照 `[S4]`）

| 排名 | 模型/用户（详情页参数） | 平均成功率 | 步骤分 | 步骤/成功比 |
|---|---|---|---|---|
| 1 | MolmoAct / DexHacker（MolmoAct2） | 29.7% | 39.0 | 1.31 |
| 2 | WALLOSS / Generalist Robotics（WALL-OSS-0.5） | 28.5% | 38.9 | 1.36 |
| 3 | DreamZero / World Model Lab（DreamZero） | 27.9% | 37.9 | 1.36 |
| 4 | spirit / VLAGO（Spirit-v1.5） | 25.9% | 34.4 | 1.33 |
| 5 | DM / Embodied AI Institute（DM0） | 23.5% | 31.7 | 1.35 |
| 6 | PI / RoboReasoner（PI-0.5） | 22.8% | 30.6 | 1.34 |
| 7 | GigaBrain / xembody（GigaBrain-0） | 22.6% | 29.5 | 1.31 |
| 8 | gr00t / Humanoid Dynamics（GR00T N1.5） | 20.5% | 28.1 | 1.37 |

**三个结构性解读**：
1. 步骤/成功比 1.31-1.37 高度线性 → 无队伍找到「低成功率高进度」杠杆；步骤分与成功率强耦合，符合「步骤分 = 得分点完成比例」假设 → 子任务边界对齐得分点 = 双指标同时受益。
2. 前 3 名 <30% 且第 8 名仍有 20.5% → 分布压缩，头部优势仅 9.2 点 → 系统性工程（数据/子任务/完成判定/集成/延迟）的边际收益空间大。
3. TabTabTab 自报 31.6%/52.1 不在榜（其 2026-10-23 杭州现场协议、自报口径）`[S13]`，只能作技术参考，不能重排官方榜单。

### 1.3 接口契约（全文核实 `[S7][S8]`）

**观测目录（12 键，evaluator 只发送 `obs_delta_indices` 声明的键）**：

| 键 | 形状 | dtype | 说明 |
|---|---|---|---|
| observation.images.cam_left_high / cam_right_high | [480,640,3] | uint8 | 上方左/右相机，HWC RGB |
| observation.images.cam_left_wrist / cam_right_wrist | [480,640,3] | uint8 | 左/右腕相机 |
| observation.state.left_arm / right_arm | [7] | float32 | 关节状态（位置） |
| observation.state.left_ee_pose_gripper_base / right_... | [6] | float32 | EE 位姿 xyz+rpy（base 系） |
| observation.state.left_gripper / right_gripper | [1] | float32 | 夹爪开度 |
| observation.state.lower_body | [15] | float32 | 下肢本体 |
| observation.language | 标量 | str | 任务指令，全程不变，offsets 必须恰为 [0] |

**动作目录**：`control_space` = joint（action.left_arm/right_arm [7]）或 ee（action.left/right_ee_pose_gripper_base [6]），互斥；两种模式都必须返回 `action.left_gripper` [1]、`action.right_gripper` [1]、`action.pivot` [7]（下身/pivot 目标）与 `meta.token`；每个动作数组形状 (action_chunk_size, *per-frame)，**dtype 必须 float32**。

**关键验证逻辑（example_env.py 源码）**：
- `obs_delta_indices`：offsets 全为 int ≤0、严格递增；末位 ≠0 会告警（不用最新帧）；language 必须 [0]；只声明需要的键（键集合决定传输量）。
- `image_resize`：键必须同时在 obs_delta_indices；evaluator 用 cv2.resize 先缩放再传输 → **带宽/延迟优化点**（如 240×320）。
- token：`metadata.token`（握手）+ 每步 `meta.token`（hmac.compare_digest）双校验。
- 动作校验：缺失键、未知键、非 ndarray、形状不符、dtype 非 float32 都会被拒绝（ACTION REJECTED）。

**多端口部署**：评测跨 N 台机器人随机顺序进行（N 由官方另行公布；示例 N=3；TabTabTab 经历为 8 台并行 4 小时）`[S7][S13]`；须暴露 8765 起的 N 个连续端口，每端口独立完成整个交互；Approach 1（每端口独立进程、各自加载模型副本）最稳但贵——**量化直接降低 Approach 1 的显存/成本，或支撑 Approach 2 的共享后端并发**。

**§6 交互质量与结果可信度（新增条款，本轮重点）**：评测全程记录每步 `get_action` 延迟与波动、返回动作的统计规律；这些数据可能随成绩一并展示；官方建议保持延迟平滑稳定、动作格式良好无异常离群、避免不规则交互模式 → **延迟稳定性与动作输出平滑性是评分面的一部分**（直接支撑 C4 的「可信」定位，也要求 C1 的契约测试覆盖输出统计自检）。

### 1.4 数据集 schema（已核实 `[S11][S12]`）

- 32 个 repo（G1_Dex1_*），更新 2026-10-14，每任务 970-1,530 集；LeRobot v3.0 + AV1 480×640×3、30fps；Apache-2.0。
- 观测字段：left/right_arm [7]（肩×3 pitch/roll/yaw + 肘 + 腕×3）、gripper [1]（**5.5→0.0 开→合**）、lower_body [15]（双腿+腰）、EE pose（base/torso 两套）、state_torso、state_d435、waist_state_joint、recomputed_ee_valid。**无 effort/力矩/触觉字段**。
- 动作字段：目标关节/EE/夹爪/lower_body/pivot 等（与 API action 目录同构，另有 torso/d435/base_command 等数据集专用键）。
- 量级：PlugCharger 1.02k 集 / 463,451 行 / 12.9GB；全集合 32 任务约 33k 集（官方口径 32,000/169h，第三方 33,276 `[S15]`）。
- **命名映射**：详情页英文名 vs repo 名不完全一致（如 Stack Cups ↔ StoreCups、Clear Plates ↔ ArrangePlates、Open Pill Bottle ↔ PourOutMedicine、Store Racket ↔ StorePaddle）→ C1 的别名表必须以官方评测端为最终准绳。

### 1.5 待复核清单

1. 规则手册第 2 章之后全部内容：得分点定义与每任务得分点清单、人为干扰实施方式、外部模型/数据/API 许可、网络与延迟约束、N 端口确切值。
2. 180s/集的官方原文（目前仅 TabTabTab 转述）。
3. 评测控制频率（30fps?）与 chunk 执行节奏的官方约束；观测与动作的时序对齐细节。
4. 榜单步骤分的精确定义（得分点 100 分制假设待证）。

## 2. 头部方案拆解

### 2.1 8 强模型家族

| # | 家族（公开信息） | 路线 | 对我们的含义 |
|---|---|---|---|
| 1 | MolmoAct2：Molmo2-ER 具身推理 VLM + flow matching 动作专家、逐层 KV 条件，开源 `[S16]` | VLA | 最现实的微调底座候选之一；量化文献可直接套用其 7B 级主干 |
| 2 | WALL-OSS-0.5：VLA（细节未公开）`[S6]` | VLA | 观察对象；1.2 点差距说明数据/系统可弥补底座差异 |
| 3 | DreamZero：Wan2.1-I2V-14B 视频扩散 WAM，联合预测视频与动作 `[S17]` | WAM | 唯一 WAM；与 #1 差 1.8 点；14B 推理与 180s 限时的矛盾是我们的反面教材 |
| 4 | Spirit-v1.5（未知） | ? | 观察对象 |
| 5 | DM0（未知） | ? | 观察对象 |
| 6 | PI-0.5（π 系列风格 VLA；TabTabTab 亦用 Pi0.5 做实验）`[S13]` | VLA | Pi0.5 的已知行为（执行 10-16/25 chunk 最优）可直接借鉴到执行层 |
| 7 | GigaBrain-0（未知） | ? | 观察对象 |
| 8 | GR00T N1.5（NVIDIA 开源人形 VLA） | VLA | 开源可得；人形本体预训练 |

### 2.2 TabTabTab 深化（全文复核 `[S13]`）

- **成绩与流程**：自报 31.6% / 进度 52.1；19/32 任务至少一次成功；7 月末组队（无机器人经验）→ 13 周后 8 台 G1 杭州现场；每任务 10 次 × 180s；33k 演示（每任务 2-11 小时）。
- **模型**：FLUX 3 Action（Black Forest Labs WAM，开源发布约 1 周后启用）+ Qwen3.5-9B LoRA orchestrator（每 16 control tick ≈ 0.5s 运行）；LLM agentic 路线因**思考时间超 180s 预算被弃用**——延迟淘汰赛道的直接证据。
- **subtask prompt 对照表**（Pi0.5，ColorArrangement 仿真）：10 任务时整任务 prompt 反而更好（0.76 vs 0.60 进度）；32 任务时整任务 prompt 0/100 成功（进度 0.19），子任务 prompt 31/100（0.76）。**任务越多，子任务 prompt 越关键**——共享原语词汇跨任务复用。
- **orchestrator 双瓶颈**：下一步命名 93.7%（易）；步骤完成判定 17%→90%（难，主收益点）。
- **缓存 chunk 技巧**：FLUX 内部规划 32 步（约 1s 动作），对外声明只服务 16 步 → 机器人每 0.5s 回来要新 chunk，orchestrator 每次都有新鲜观测，policy 隔次运行其余从缓存出——**在评测协议内同时优化了观测新鲜度与算力**（C2/C4 直接复用）。
- **目标-观测残差实证（本轮最重要案例）**：SyringeWaterTransfer 中右夹爪被命令闭合但观测位置不动 → 现场判定硬件故障，官方修复后重跑。这正是 C3/C5 的核心信号在真实评测中的有效性与价值的证明。
- **控制链路（Unitree 公开栈）**：xr_teleoperate / unitree_IL_lerobot 的 IK 后接 WeightedMovingFilter(0.4,0.3,0.2,0.1)（新→旧），30Hz 下保留 92% 的 2Hz 运动、仅 20-32% 的 7-15Hz 抖动；IK 惩罚大关节变化；真机位置增益 80/40（仿真 300/400）→ 位置控制带宽有限、外力下有可测位置偏差（C3 残差信号可行的物理依据）。
- **评测噪声与功效**：同 checkpoint 同场景 17% 翻转率；100 集/策略的可信差约 11.5 点、50 集 16.3 点、20 集 25.8 点 → **我们所有 A/B 实验的样本量与最小可辨效应必须按此表设计**。
- **其他可复用经验**：数据增强（换色/移位）大幅提升未见布局；checkpoint 由闭环评测选择（验证损失不可靠）；归一化统计是模型的一部分（错统计静默失败）；sim 数据 sim 有效、真机不迁移；开环误差不预测闭环成功率；chunk 执行长度按底座调（Pi0.5 执行 10-16/25、UniFoLM-VLA 25/25）；相机差异使 policy 几乎不可用（相机对齐是一级工程项）；训练 8×H100×21 天（约 $6,700 spot）、推理每 lane 3×H20、约 1s/policy 调用。

### 2.3 found34-muscle-memory（简，沿用上轮）

800,513 参数、无视觉、纯本体 + hash 语言 token、CPU 3-5ms、自认成功率近零、目标只是吃步骤分；审计暴露百分位分段导致 10 个任务未见 close、3 个任务零 hold、6 处尺度失配 `[S14]`。**教训**：步骤分确实有空间，但无接触 grounding 的进度标签不可靠；无视觉无法应对五类泛化。其「保步骤分」思想并入 C2 的低预算收尾策略。

### 2.4 瓶颈归纳（更新版）

| 瓶颈 | 证据 | 对应创新 |
|---|---|---|
| 长程子任务状态与完成检测弱 | TabTabTab 完成检测 17%→90%、整任务 prompt 32 任务 0/100 `[S13]`；榜单双指标线性低垂 `[S4]` | C2、C3 |
| 接触/插入类任务成功率低（无力觉） | 6 个插入/接触任务；API 与数据均无力矩 `[S7][S12]`；TabTabTab 残差检故障 `[S13]` | C3、C5 |
| 延迟可信度成为评分面 | README §6 `[S7]`；180s 限时淘汰 LLM 路线 `[S13]`；~1s/policy 的算力开销 `[S13]` | C4、C1 |
| 多端口部署成本与可靠性 | N 端口独立交互要求 `[S7]`；TabTabTab 24×H20 `[S13]` | C4、C1 |
| 人为干扰与安全对齐缺位 | 五类泛化含人为干扰 `[S9][S18]`；头部公开材料几乎只谈成功率 | C6 |
| 任务名/prompt/集成错配 | 详情页 vs repo 命名 `[S5][S11]`；TabTabTab 初期 setup bug 0% `[S13]` | C1 |
| 步骤分与成功率强耦合，独立保底上限低 | 比值 1.31-1.37 `[S4]`；found34 审计 `[S14]` | C2（得分点对齐） |

## 3. 灵感词 → 创新方向（证据链）

### 3.1 模型量化 → C4 / C7

- **为什么是 P0**：① §6 可信度条款把延迟稳定性变成评分面 `[S7]`；② N 端口独立部署（Approach 1）要求 N 份模型副本，量化直接决定成本与可行性 `[S7]`；③ 180s 限时 + 约 1s/policy 的现状（TabTabTab 24×H20）`[S13]` 意味着延迟预算必须为 VAO/重排/安全外环腾空间；④ 量化协议可完全离线证伪（回放集对照），风险可控。
- **方法栈（按优先级）**：W4A16 权重量化（AWQ/GPTQ）VLM 主干 + **动作专家保持 FP16/BF16**（流匹配/扩散头对量化敏感）；DeeR-VLA 式动态早退（按情境调激活深度）`[S20]`；底座兼容时 OFT/FAST 类并行连续动作解码/动作压缩 `[S19]`；KV cache 量化；image_resize 降分辨率省带宽（evaluator 先缩放再传输）`[S7]`；value/事件/HASS 小模型 INT8 上 CPU；TabTabTab 缓存 chunk 技巧 `[S13]`。
- **验收线**：回放 top-1 一致率 ≥99%、chunk L2 ≤ FP16 的 1.05×、p95 降 ≥40%、延迟抖动不升、N=3 端口并发无超时；不达标逐级回退 INT8 → FP16。

### 3.2 力觉传感 → C3 / C5 / C6

- **硬约束**：观测目录与数据集 schema 均无力矩/effort（本轮最终确认）`[S7][S8][S12]`；Dex1 为 1 维开度夹爪（5.5→0.0）`[S12]`；选手无法加装硬件（评测在官方 G1 上远程进行）。
- **可行依据**：① 我们发出的目标 chunk 与 obs 返回的实际状态之差在选手侧完全可得（TabTabTab 用它检出夹爪硬件故障）`[S13]`；② 真机位置增益 80/40、四抽头平滑 → 自由运动残差有稳定基线、接触/外力下产生可测偏差 `[S13]`；③ 33k 演示含同帧对齐的（动作目标，状态观测）→ 可离线构造残差监督训练接触分类器 `[S12]`。
- **主战场**：插入/接触 6 任务（PlugCharger、PlugInEthernet、DisconnectEthernet、SyringeWaterTransfer、PourOutMedicine、Unlock）+ VAO 完成谓词（抓取成功/放置稳定）+ HASS 异常接触（人挡/夹手）。

### 3.3 机器人 → C1 / C2 / C5 的执行层内容

- 30fps 控制节奏与 chunk 执行长度按底座调优 `[S13]`；WeightedMovingFilter/IK 惩罚意味着 policy 侧输出平滑性本身进入 §6 动作统计规律 `[S7][S13]`；双臂协调任务（Hang the Cup、Fold Towel、ZipUp 等）需要执行层的双臂约束；C1 把这些固化为契约测试与运行时基线。

## 4. 创新点总览（C1-C10）

| 编号 | 创新点 | 灵感词 | 优先级 | 研究问题 | 最小可证伪指标 | 依赖 |
|---|---|---|---|---|---|---|
| C1 | 契约与规范化运行时 | 机器人 | P0 | 契约测试+命名/得分点规范化能否消除非模型归零？ | 冒烟通过率、契约覆盖、p95 | S7/S8/S9 |
| C2 | VAO 得分点对齐版 | 机器人/量化 | P0 | 子任务 prompt+物理完成判定+预算调度能否双指标同升？ | 完成检测 F1、步骤分增益 | C1、C3、C4 |
| C3 | 力代理事件标注管线 | 力觉 | P0 | 残差+夹爪动态+视觉差分能否生成可靠标签？ | 边界 F1、抓取检测准确率 | S12 |
| C4 | 量化可信运行时 | 量化 | P0 | W4 主干+FP16 动作头能否达标延迟/精度双赢？ | 一致率、L2、p95、并发 | S19/S20 |
| C5 | 力代理执行层（插入专攻） | 力觉/机器人 | P1 | 接触后降速+残差监测+小步搜索能否 +10 点？ | 插入子任务完成率 | C3 |
| C6 | HASS + 残差通道 | 机器人 | P0 | 视觉+残差融合能否降碰撞保任务分？ | 碰撞数、误停率、任务分 | C3 |
| C7 | Value Head + 重排 | 量化 | P1 | 量化腾出的延迟预算内 K≤4 重排是否值得？ | 增益 vs p95 | C2、C3、C4 |
| C8 | RAG-VLA | 机器人 | P1 | 检索 33k 演示能否提升未见轴？ | 未见轴增益 | C1、C3 |
| C9 | 偏好微调 | 量化 | P2 | 段级偏好 LoRA-DPO 增益/风险比？ | 离线偏好、闭环、遗忘 | C2/C3/C7 |
| C10 | VA-WAM（量化蒸馏路径） | 量化 | P2 | WAM 离线评分/蒸馏是否优于直接微调？ | 离线评分相关性 | S17、大算力 |

## 5. 创新点详细卡片

### C1 契约与规范化运行时（Conformance-First Runtime）｜P0｜由上轮 N8+N9 合并

- **动机**：TabTabTab 初期多个模型 0% 来自自身 setup bug（prompt/相机布局不一致、归一化键指错、Isaac 静默加 0.69 rad）`[S13]`；评测端逐字段严格校验（float32、shape、未知键拒绝、HMAC）`[S8]`；命名映射存在官方差异 `[S5][S11]`；§6 可信度条款要求输出统计规律正常 `[S7]`。
- **与现有方案的差异**：不止「能返回动作」——契约测试 + 每任务冒烟（用官方**不计分的单任务测试通道** `[S9]`）+ 任务名/得分点别名表 + 输出统计自检（动作幅度/抖动/NaN 监控，直接服务 §6）。
- **落地**：① 包装层输入/输出校验与安全回退（异常时返回保守保持 chunk）；② conformance tests 进 CI：metadata 完整性、双 token、连续 episode reset 隔离、多端口并发、chunk 形状/dtype、NaN/Inf、延迟 p50/p95/p99；③ 32 任务 × 得分点 JSON 本体（task_id、别名、对象、子任务、完成谓词、得分点估计）；④ 单任务通道逐任务冒烟记录；⑤ 中国区就近部署 + deadman switch + 版本回滚。
- **风险**：映射错误 → 以评测端为准、保留别名来源；外环 bug → 一键旁路到底座。

### C2 VAO：价值对齐分层主控（得分点对齐版）｜P0｜上轮 N1 保留升级

- **动机**：完成检测是 TabTabTab 公开的最大收益点（17%→90%）`[S13]`；步骤分与成功率强耦合且大概率按得分点计分 `[S2][S4]`；180s 限时要求显式预算调度 `[S13]`。
- **差异**：对 TabTabTab orchestrator 的升级——① 完成判定以**物理/接触事件为主**（C3 力代理 + 夹爪动态 + EE 位姿阈值），VLM 只作二级语义确认；② 子任务边界与**官方得分点（T00...）对齐**，prompt 直接命名共享原语；③ 显式单集时间预算（180s 待复核）与期望收益（剩余得分点 × 成功概率 / 预计耗时）驱动的重试/切换/放弃/收尾；④ 复用缓存 chunk 技巧（内部 32 步计划、对外 16 步服务）保证 orchestrator 每 0.5s 新鲜观测而不增加 policy 算力 `[S13]`。
- **资源**：轻量事件分类器（CPU/单小 GPU）；32 任务子任务-得分点模板（C1 产物）；50-100 条失败/恢复轨迹调阈值。
- **风险**：谓词误判 → 置信门控 + 多帧确认 + 回退当前子任务；预算误判 → 只在低价值/不可恢复时放弃，优先保已完成得分点。

### C3 力代理事件标注管线（Force-Proxy Labels）｜P0｜上轮 N2 升级

- **动机**：官方数据无稠密 value/progress 标签；found34 百分位分段已被证明不可靠 `[S14]`；数据集同帧含（动作目标，状态观测）→ 残差序列可离线构造 `[S12]`。
- **三层信号（全部来自已有观测）**：
  1. **目标-实际残差**：数据集内 action.*（遥操作目标，经同一 WeightedMovingFilter）与 state.*（实际）逐帧对齐；在线时为自己发出的 chunk 目标 vs obs 实际。自由运动基线残差按任务标定（含滤波器约 1 帧延迟与 30Hz 控制带宽），残差超限 = 接触/卡住/被挡/夹空。
  2. **运动学差分**：夹爪宽度变化率（5.5→0.0 单调段）、关节速度骤降、EE 停滞时长。
  3. **视觉接触验证**：腕部相机物体随动、插入前后位姿差分（离线 VLM 抽查）。
- **产物**：`(event_type, t0, t1, object, subtask, progress, confidence, quality_flags)` 的 Parquet/JSON；接触分类器训练集；found34 类错误专项审计（每任务必须出现 close/hold/release 等关键事件）。
- **验证**：先导 3 任务（HangCup、FoldTowel、ZipUp）→ 边界 F1（±0.5s）、事件准确率、与人工排序 Spearman；抓取成功检测 = 夹爪闭合 + 残差回落 + 物体随动三重确认。
- **风险**：残差对控制带宽敏感 → 按任务/按速度段标定基线；遥操作抖动 → 平滑+滞回+最小持续时间。

### C4 量化可信运行时（Quant-Credible Runtime）｜P0｜本轮新增

- **动机**：见 3.1。四个收益面：可信度评分（§6）、N 端口部署成本、外环延迟预算、180s 限时内的算力分配。
- **方法栈**：
  1. **W4A16 主干 + FP16 动作头**：AWQ/GPTQ 权重量化 VLM 主干；流匹配/扩散动作专家、价值头输入层保持 FP16。OpenVLA 官方已验证量化 LoRA 路径 `[S19]`。
  2. **动态早退**：DeeR-VLA 式按情境调整激活深度（简单接近/移动帧走浅层，精细操作帧走深层）`[S20]`；桌面任务大部分帧不需要满深度。
  3. **并行/压缩动作解码**：底座兼容时采用 OFT（并行连续动作头，25-50×）或 FAST（动作压缩，15×）`[S19]`。
  4. **KV cache 量化 + image_resize**：长上下文显存压缩；向 evaluator 声明 240×320 等降分辨率减少传输与预处理 `[S7]`。
  5. **小模型 INT8 CPU 化**：C3 接触分类器、C6 检测器、C7 价值头上 CPU/INT8，GPU 让给 policy。
  6. **缓存 chunk 技巧**：对外 chunk=16、内部 32 步计划隔次重规划 `[S13]`。
- **量化协议（离线可证伪）**：冻结 32 任务回放集（每任务 25 条代表性观测）；对比 FP16 / INT8(W8A8) / W4A16(AWQ/GPTQ) × 动作头精度（FP16 / BF16）；指标 = chunk L2、top-1 一致率、C3 完成检测 F1、p50/p95/p99 延迟、显存、N=3 端口并发吞吐；达标线 = 一致率 ≥99% ∧ L2 ≤1.05× ∧ p95 降 ≥40% ∧ 抖动不升。真机小样本闭环复核后再放量。
- **部署拓扑**：中国区节点（TabTabTab 用阿里云杭州 `[S13]`）；Approach 1 每端口独立进程时用 W4 使单卡放下更多副本；Approach 2 共享后端时量化降低并发排队延迟；两种拓扑都纳入契约压测。
- **风险与缓解**：流匹配头量化误差 → 保持 FP16，只量化主干；W4 长程误差累积 → 逐 episode 回放对照；底座不支持早退 → 该项剪掉不影响其他；量化后输出统计漂移触发 §6 异常 → 输出分布监控 + 回退。

### C5 力代理执行层（插入任务专攻）｜P1｜本轮新增

- **动机**：插入/接触 6 任务的得分点集中在「对准-接触-插入/旋出-确认」链条，是位置控制 + 无力反馈下最容易失败的一类；演示每任务约 1k 条但末端接触段占比很小 `[S11][S12]`。
- **插入状态机（在 VAO 子任务内）**：
  - `APPROACH`：正常速度接近；残差处于自由运动基线内。
  - `CONTACT_CHECK`：残差首次超限（首次接触）→ 立即降速 5-10×、缩短后续 chunk 目标步长。
  - `SEARCH`：小步螺旋/轴向抖动搜索（±2-5mm、角度 ±3-5°），每步用残差回落判定「滑入/对准」；失败则回退重试有限次。
  - `CONFIRM`：残差回落至基线 + 视觉确认（插入深度/物体位姿）+ 夹爪状态稳定 → 上报 VAO 完成谓词。
  - `ABORT/RETRY`：残差持续超限且无回落 → 回退到预接触位形，交还 VAO 决策。
- **与 C3/C6 的关系**：共享残差估计器；C6 把「残差异常 + 视觉人手」作为 HASS 的一路证据。
- **验证**：3 任务 A/B（朴素 chunk 执行 vs 状态机），每臂 ≥50 集；指标 = 插入子任务完成率、每个得分点通过率、平均耗时、误触发率。
- **风险**：位置控制带宽未知、不同任务残差分布不同 → 逐任务标定；单集内在线自适应基线；状态机超时防死循环（总预算受 VAO 管控）。

### C6 HASS 人机安全屏蔽（+残差通道）｜P0｜上轮 N5 保留升级

- **动机**：人为干扰占 10 次评测中的 2 次 `[S9]`；真实人手进入/拿走物体/递物/挡路/伸向夹爪；安全失败直接毁掉单集得分与可信度。
- **升级**：新增**残差通道**——人推/挡机械臂时目标-实际残差异常增大（位置增益 80/40 下可测 `[S13]`），与视觉人手检测融合可显著降低纯视觉误报。
- **状态机**：NORMAL → YIELD（人意图接触物体/工作区）→ RETREAT/HOLD（高碰撞风险/残差+视觉双高）→ RECOVER（人离开 + 场景稳定 T_clear → VAO 重新验证物体/目标）→ NORMAL；分级响应（减速/暂停/退避/保持），阈值用风险预算/共形校准；急停路径独立于大模型推理。
- **数据**：需自行采集 100-200 条干扰/恢复脚本轨迹 + 合成增强；先离线回放再真机影子模式红队。
- **指标**：碰撞/夹人次数（目标 0）、反应时延 p50/p95、误停率 <5%、恢复成功率、任务分变化 -≤2 点。

### C7 Rubric Value Head + 候选重排（VA-Rerank）｜P1｜上轮 N3 保留

- 量化（C4）把每步延迟预算腾出后，关键帧（接近抓取/放置/插入前）采样 K=2-4 候选 chunk，用 C3 标签训练的价值/安全头重排；安全硬约束作为 mask；p95 增量 <300ms 否则剪掉。候选来源：低噪声多采样/动作扰动/多次查询；value 头 INT8 上 CPU。

### C8 RAG-VLA 演示记忆检索｜P1｜上轮 N7 保留

- 33k 演示按 C3 子任务片段切关键帧，DINOv2/SigLIP 特征 + FAISS（<100ms）；检索结果三种融合：视觉/文本提示、抓取位姿先验、C7 重排候选；未见物体/背景轴增益必须 > 已见轴，否则剪掉。

### C9 价值对齐偏好微调｜P2｜上轮 N4 降级

- C3 段级标签构造（正确 vs 错序/漏步/提前释放/不安全）偏好对；LoRA-DPO 小学习率 + KL 约束；仅在 C2/C3/C7 验证后投入；保留冻结底座 fallback。

### C10 VA-WAM（量化蒸馏路径）｜P2｜上轮 N6 保留

- WAM（DreamZero 系 `[S17]` 或 FLUX 3 Action 系）只作离线评分器/教师：对候选 rollout 打 progress/safety 分 → 蒸馏回 VLA 价值头（C7）；若获得开源 WAM 权重与充足算力，先量化（W4 主干 + FP16 动作头）再评估在线可用性；14B 级推理与 180s 限时不友好，不进默认在线路径。

## 6. 系统架构与接口伪代码（概念级）

> 字段名/契约以官方 README 与 example_env.py 为准 `[S7][S8]`；所有外环可在超时/异常时旁路回退。

### 6.1 量化运行时加载与包装层

```python
class QuantizedRuntime:
    """C4: W4A16 主干 + FP16 动作头 + 动态降级。"""
    def __init__(self, ckpt, action_head_ckpt):
        self.backbone = load_awq_gptq_w4(ckpt)          # VLM 主干 W4A16
        self.action_head = load_fp16(action_head_ckpt)  # 流匹配/扩散专家保持 FP16
        self.exit_policy = DeerEarlyExit(self.backbone) # 动态早退（可选）
        self.kv_q = KVCacheQuant(bits=8)                # KV cache INT8

    def act_chunk(self, obs, subtask_prompt, depth=None):
        h = self.backbone.encode(obs, subtask_prompt,
                                 exit_at=depth or self.exit_policy.suggest(obs))
        return self.action_head.sample(h, n=1)          # FP16 采样

class UniBotPolicyService:
    def __init__(self, policy, vao, force_proxy, hass, value_head, token):
        ...
    @property
    def metadata(self):
        return dict(control_space=self.policy.control_space,
                    obs_delta_indices=self.policy.obs_keys,   # 只声明需要的键
                    image_resize={"observation.images.cam_left_wrist": [240, 320], ...},
                    action_chunk_size=16,                      # 对外 16（缓存技巧见 C2）
                    token=self.token)
    def reset(self):
        self.vao.reset(); self.force_proxy.reset(); self.hass.reset()
        self.last_sent = None                       # 保留本集目标历史（残差用）
    def get_action(self, obs):
        validate_contract(obs, self.metadata)       # keys/shape/dtype/token
        risk = self.hass.assess(obs, self.force_proxy)      # C6: 视觉+残差
        if risk.level >= STOP:
            return safe_chunk(obs, mode="hass_stop")
        state = self.vao.update(obs, self.force_proxy)      # C2: 得分点状态
        if state.need_hold:
            return hold_chunk(obs, mode="vao_hold")
        chunk = self.policy.act_chunk(obs, state.subtask_prompt)
        if state.at_keypoint and self.value_head is not None:
            chunk = rerank_k4(chunk, obs, self.value_head)  # C7（可选）
        action = project_envelope(chunk, obs, self.metadata)  # 平滑/限速/限幅
        self.last_sent = action                        # 残差监控的「目标」
        return pack(action, token=self.token, meta={"subtask": state.id})
```

### 6.2 力代理估计器（C3/C5 核心）

```python
class ForceProxy:
    """三层信号：目标-实际残差 / 运动学差分 / 视觉验证。"""
    def reset(self):
        self.baseline = per_task_free_motion_baseline()   # 逐任务标定
        self.buf = deque(maxlen=64)                       # 30fps 下约 2s 窗口

    def update(self, obs, last_sent):
        # L1 残差（ee 模式直接位姿差；joint 模式关节空间差）
        r_ee = norm(obs.ee_pose - compensate_filter_delay(last_sent.ee_target))
        r_arm = norm(obs.arm_q - last_sent.arm_target, per_joint=True)
        # L2 差分：夹爪宽度变化率（5.5→0.0 段）、EE 速度、停滞时长
        grip_rate = d(obs.gripper) / dt
        stall = ee_speed(obs) < v_eps and target_speed(last_sent) > v_eps
        # L3 视觉：腕部相机物体随动 / 插入偏转（轻量特征，不跑大 VLM）
        obj_moved = track_wrist_cam(obs.images.cam_left_wrist)
        return ContactState(r_ee=r_ee, r_arm=r_arm, grip_rate=grip_rate,
                            stall=stall, obj_moved=obj_moved,
                            contact=r_ee > self.baseline.p95)

    def grasp_success(self, cs):   # 抓取成功三重确认
        return cs.gripper_closed and (not cs.obj_moved is False) and cs.r_ee_stable
```

### 6.3 插入状态机（C5）

```python
def insertion_step(cs, state, cfg):
    if state == APPROACH and cs.contact:      return CONTACT_CHECK, slow_down(10)
    if state == CONTACT_CHECK:
        if cs.contact and cs.rising:          return SEARCH, spiral_step(cfg.eps)
        if not cs.contact:                    return APPROACH, resume_speed()
    if state == SEARCH:
        if cs.r_ee_falling and cs.obj_settled: return CONFIRM, hold()
        if state.t > cfg.search_timeout:       return ABORT, back_off()
        return SEARCH, spiral_step(cfg.eps)
    if state == CONFIRM and cs.stable_for(cfg.t_confirm):
        return DONE, notify_vao(subtask="inserted")
    return state, keep()
```

### 6.4 VAO 得分点循环（简版更新）

```python
def vao_step(obs, cs, state, now_s, budget_s=180.0):   # 预算以官方规则为准（待复核）
    done = completion_predicates(cs, obs, state.scorepoints[state.k])  # C3 物理谓词优先
    if done.confident:      state.advance()             # 对齐官方得分点 T00...
    elif cs.anomaly and state.retries < 2: state.enter_retry()
    remaining = budget_s - now_s
    if remaining < margin and expected_gain(state) < tau:
        state.enter_bank_mode()                          # 保已完成得分点 + 安全收尾
    return state
```

## 7. 实验设计

### 7.1 实验矩阵

| 编号 | 实验 | 变量 | 主指标 | 样本量与判据（按 17% 翻转功效表 `[S13]`） |
|---|---|---|---|---|
| E-Q1 | 量化消融 | FP16/INT8/W4A16 × 动作头精度 | chunk L2、top-1 一致率、完成检测 F1、p50/p95/p99、显存 | 32 任务 × 25 条回放/档；一致率 ≥99% ∧ L2 ≤1.05× ∧ p95 降 ≥40% |
| E-Q2 | 并发压测 | N=3 端口 × 2 拓扑（独立/共享） | 无超时率、p99、抖动 | 全程 4h 模拟；超时 0 |
| E-R1 | 残差基线标定 | 每任务自由运动 vs 接触 | 残差分布、ROC-AUC | 32 任务 × 20 集；AUC ≥0.9 |
| E-C1 | 接触分类器 | 三层信号组合消融 | 抓取成功检测准确率、边界 F1 | 33k 演示 + 每任务 20-50 条人工抽检；准确率 ≥90% |
| E-I1 | 插入 A/B | 朴素 chunk vs C5 状态机 | 插入子任务完成率、得分点通过率、耗时 | 3 任务 × 每臂 ≥50 集；+10 点为最低线（50 集可信差 ~16.3 点，故预期需 >16 点才显著，+10 为先导信号） |
| E-V1 | VAO A/B | 整任务 prompt / LLM 监控 / +VAO | 成功率、步骤分、完成检测 P/R/F1 | 先导子集 ≥50 集/任务；步骤分 +3-5 点 |
| E-H1 | HASS 红队 | 无/有安全层 × 5 类干扰脚本 | 碰撞数、反应时延、误停率、恢复率、任务分 | 100-200 条脚本 + 合成增强；碰撞 0 |
| E-G1 | RAG 开/关 | 检索 on/off | 未见轴 vs 已见轴增益 | 未见子集先行；增益差异显著才保留 |
| E-S1 | 输出统计自检 | 平滑/限速包络 on/off | §6 统计指标（抖动、离群率）、延迟波动 | 契约压测内完成 |

### 7.2 统计纪律

- 所有 A/B 按 5 类泛化 × 任务分层报告；Wilson 置信区间；**不追逐 <10 点差异，除非每臂 ≥100 集**（100 集可信差 ~11.5 点 `[S13]`）。
- 离线回放与真机闭环分开报告；调参集与测试集分离；记录 checkpoint/种子/规则版本。
- 延迟报 p50/p95/p99 + 抖动（§6 对齐）；安全指标单列。

## 8. 12 周落地里程碑（更新版）

| 阶段 | 周 | 交付物 | 退出条件 |
|---|---|---|---|
| M0 契约与量化基线 | 0-2 | C1 包装层 + conformance tests + 32 任务 schema；C4 FP16 基线延迟档案 | 32 任务冒烟 100%；p95 实测；规则待复核项闭环 |
| M1 力代理与标注 | 1-4 | C3 残差标定 + 接触分类器 + 3 任务先导标签 | E-R1 AUC ≥0.9；无 found34 类标签错误 |
| M2 主控与量化 | 3-6 | C2 VAO（得分点对齐 + 预算调度）；C4 W4A16 达标档 | E-V1 步骤分 +3-5 点；E-Q1 达标 |
| M3 插入专攻 + 安全 | 5-8 | C5 状态机 3 任务 A/B；C6 HASS + 残差通道 | E-I1 先导 +10 点；E-H1 碰撞 0 |
| M4 选择性增益 | 6-9 | C7 rerank / C8 RAG 先导（二选一优先） | 增益覆盖延迟成本，否则剪掉 |
| M5 全链路集成 | 8-10 | C1+C2+C3+C4+C5+C6 集成；N 端口压测；单任务通道逐任务验证 | E-Q2 超时 0；全任务冒烟过 |
| M6 冻结与提交 | 10-12 | 版本冻结、回滚包、监控、最终报告 | 可复现提交 + 应急降级预案 |

**C9/C10 触发条件**：仅在 M2-M4 验证通过且算力富余时启动；C10 限离线蒸馏。

## 9. 风险登记与待复核

1. **规则不确定性**：得分点定义、人为干扰实施、外部模型/数据许可、N 端口值、180s 原文均待复核（S9 后续章节/S10 未读）→ 参赛前从官方规则/评测端闭环；所有假设版本化。
2. **量化精度风险**：流匹配动作头敏感 → 保持 FP16；逐 episode 回放对照；不达标回退 INT8/FP16。
3. **残差信号混淆**：接触/卡住/被挡/故障/控制带宽不足都会抬高残差 → 视觉验证 + 历史上下文 + 逐任务基线消歧；硬件故障应上报官方（TabTabTab 先例 `[S13]`）。
4. **状态机死循环**：插入重试次数与总预算硬上限，由 VAO 管控。
5. **安全误停**：分级响应 + 风险预算校准 + A/B 量化任务分代价。
6. **算力/延迟超支**：所有外环可旁路；量化是默认路径；p95 硬门槛。
7. **数据泄漏/过拟合**：未见轴 hold-out；seen/unseen 分开报告。
8. **合规**：开源权重（MolmoAct2/GR00T N1.5 等）许可与评测端可访问性赛前确认。

## 10. 本轮最值得押注（一句话）

**「量化可信运行时（C4）+ 力代理执行层（C5）」**：C4 把 §6 可信度条款、多端口部署与 180s 限时转化为可离线证伪的确定性工程收益；C5 用目标-实际残差在无力矩 API 上重建接触感知、专攻 6 个插入/接触任务——两者叠加在 C1 契约层与 C2 得分点对齐的 VAO 之上，构成不依赖重训大模型、榜单前 8 名均未系统化布局的差异化主线。
<!-- ARTIFACT:END -->
