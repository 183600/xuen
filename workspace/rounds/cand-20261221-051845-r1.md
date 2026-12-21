# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 2 轮（灵感词：状态机 / 运动学 / 情感语音）

**检索日期：2026-12-21。** 状态文件中已有标注为「第 1 轮」的前次记录（灵感词：工具调用 / VLA / 本体感知，确立 P1–P6 清单与「PEV 门控内核」押注）；本轮顺延编号为第 2 轮，按纪律**不推倒重来**：先核实赛事新事实，再把三个新灵感词压进现有清单——能深化的深化，能落地的落地，落不了地的诚实出局。

## 0. 本轮新核实的事实（均于 2026-12-21 检索）

按对本方案的影响排序：

1. **接口新增「交互质量与成绩可信度」条款（README §6）**：评测全程记录每次 `get_action` 的响应时延与内容；**时延及波动、返回动作的统计规律性可能与其他成绩一同展示，并用于评估成绩可信度**；明确要求“保持每步推理时延稳定……避免任何导致交互模式不规律的行为” [S3]。这把上一轮的 P4（延迟工程）从“自选优化”升级为“计分可信度维度”，也让动作整形（见运动学）有了规则依据。
2. **并发/端口契约被 README 明确**：评测在 N 台机器人上以随机顺序进行（N 由组委会另行通知），提交方必须开 **N 个连续端口（8765 起）**，**每端口对应一台机器人的独立 episode，各端口的 reset 与历史状态必须相互隔离**；允许多端口共用模型，但须自行实现并发分发与状态隔离 [S3]。源码证实 `PolicyService` 一个实例封装一个 policy 对象、逐连接处理 [S12]。上一轮 G0 的“多连接共享实例串线”担忧获得官方答案：按端口隔离是硬要求。
3. **执行栈的运动学事实（本轮最大增量）**：TabTabTab 完整复盘证实，真机在命令到达电机前经过 **IK + 四抽头加权滑动平均（权重 0.4/0.3/0.2/0.1，最新优先）**平滑；同一条管线（`xr_teleoperate` 的 `robot_arm_ik.py`：casadi IK + `WeightedMovingFilter`，IK 目标带 Δq 惩罚）也用于 `unitree_IL_lerobot`，且**演示数据就是经过同一条管线采集的**；其策略输出 61–69% 方向反转 vs 遥操作 <1%，抖动被滤波压掉后净位移仍保留约 97%（30 Hz 下滤波保留 92% 的 2 Hz 运动、仅 20–32% 的 7–15 Hz 抖动，约 1 帧延迟）[S6][S13]。命令频谱、演示统计、执行残差三者因此有明确物理耦合。
4. **`action.pivot[7]` / `lower_body[15]` 的语义线索**：官方 `unifolm-decoupled-wbt`（G1 29-DoF 解耦全身遥操作，UnifoLM-WLA 配套）定义 `base_cmd = [vx, vy, wz, yaw, pitch, roll, height]`——线速度、角速度、腰 yaw/pitch/roll（约 ±2.2 / 1.3 / ±0.4 rad）与高度（0.30–0.74 m）；臂命令经 `rt/whole_body_sdk` 下发（`arm_q` 14 维 + 可选前馈力矩 + `base_cmd`）[S14]。**腰与高度是可达域的一部分**，且 ee 位姿在 base 系下的正解依赖腰关节。
5. **G1 双臂 URDF 与电机分级**：`g1_dual_arm.urdf` 给出 14 关节限位（腕 pitch/yaw 仅 ±1.61 rad、力矩 5 N·m；肩 pitch 25 N·m）；电机表显示腕部是最弱环节（5010-16：13.4 N·m）[S15]。
6. **基座与配套代码确认**：UnifoLM-WLA-1.0-Base（6B、Apache-2.0、约 2,500 小时真机数据、单模型 64 任务、支持二指夹爪）已开源，官方仓库自带 **action expert 训练、LoRA 微调与 model server** 文档；组件权重 UnifoLM-ER-1（Qwen3-VL 骨干）与 UnifoLM-ER-Flow（流匹配动作专家）可分别取用 [S8][S16]。
7. **榜单与战报**：官方排行榜与运行记录页仍为“即将发布”，无任何可核验排名 [S2]。TabTabTab 复盘（2026-12-18）仍是唯一公开战报，本轮通读全文新增细节：编排器为 **Qwen3.5-9B + LoRA，每 16 控制节拍（约 0.5 秒）运行一次**；步骤命名 93.7%、完成切换 17%→90%，早期版本“机器人保持完成姿势超过一分钟”；每机器人独立通道 **2×H20（策略）+ 1（编排器）**，**单次策略调用端到端约 1 秒**；32 任务 FLUX 全量训练 18.3M 帧、128k 步、8×H100 约 21 天（伦敦现货约 $6,700），任务按 √数据量采样；**sim replay 在仿真内把成功率抬到 ~80% 但不迁移真机，最终全量真机数据**；LLM 智能体方案因 3 分钟时限出局；评测中夹爪硬件故障靠人工盯 8 路视频发现、报组委会修复并重跑；相机 FOV 不匹配会使策略“几乎不可用” [S6]。
8. **「情感语音」的硬否定**：README §2/§3 的观测与动作 key 全清单核对完毕——**没有任何音频输入/输出通道**（仅 4 路 RGB、本体状态、语言指令字符串；动作仅臂/夹爪/pivot）[S3]。G1 硬件虽有扬声器/麦克风，但挑战 API 不暴露。字面意义的情感语音在本赛事接口下不可行，只能转译（见 §1）。

## 1. 三个灵感词的诚实转译

- **状态机**：直接命中上轮已识别、本轮再次验证的最大公开短板——终止判定（17%→90%）与“完成后停留一分钟” [S6]。落点：把 P2 从“类型化工具 + 轻调度器”升级为**分层有限状态机 + 预算感知的步骤分治理器**（episode 级 / 工具级 / 事件级三层，带前置/后置守卫、重试上限、超时转移与“止损推进”）。新增强化动机：挑战页显示步骤分是“**得分点（满分 100）**”结构 [S1]，状态机的 ADVANCE/BANK 决策可直接对齐“完成一个得分点就锁定一个得分点”的计分方式——在 180 秒预算下，这比“把当前动作打磨到完美”期望得分更高。
- **运动学**：三份一手事实（URDF 限位 [S15]、IK+滤波管线 [S6][S13]、腰-高度-臂耦合 [S14]）使“运动学”从灵感词变成可执行组件。落点：新增 **P7 KinematicsKit + 运动学一致的动作整形**——含腰 FK、IK 预检、四抽头匹配平滑、Δq/限位裕度、以及从 33k 段演示中直接量出的“运动学统计标定带”（方向反转率、Δq 分位、频谱能量）。它同时服务 PEV 残差精度（P1）、动作可行性（P4）与 §6 交互规律性。
- **情感语音**：字面出局（无音频通道 [S3]），但“情感”二字指向五类泛化中最少被公开讨论的**人为干扰**轴（“a human interfering mid-task” [S6]）。转译：新增 **P8 干扰归因与社交让步**——用进程内视觉检测（人手/人形）与 PEV 扰动事件联合归因，把“被干扰”从“未知扰动”升级为“显式社会事件”，状态机进入 YIELD 超态（停、小退、等待、再验证、再续）；“犹豫与停顿”就是这台机器人在本接口下唯一的“发声”方式，归入 P8 的行为设计而非独立创新点。

## 2. 本轮新增判断

1. **§6 让“输出规律”成为合规指标**：输出高频抖动的策略不仅浪费执行（净位移只保留 ~97%，抖动部分被滤掉 [S6]），还会在“动作统计规律性”上难看 [S3]。整形对齐演示统计既是物理匹配也是评分防御。
2. **演示统计就是“正确答案的指纹”**：演示经 IK+滤波采集 [S13]，其方向反转率 <1%、Δq 分布、频谱能量都可从数据集中直接量出目标带；把策略输出整进这些带有明确物理依据，不是审美偏好。
3. **可达域是 14+4 维耦合空间**：臂 7×2 + 腰 3 + 高度 1，ee 目标的可解性随 pivot 状态变化 [S14][S15]。多数队伍大概率把 pivot 当“照抄演示的常量”；把它纳入 KinematicsKit（含腰 FK/IK、用高度/腰扩展可达域）是低成本高杠杆的差异化。
4. **延迟目标要修**：TabTabTab 单次调用端到端 ~1 s（2×H20/机器人）[S6]，我们此前 p95<0.6 s 的目标在 7B 级基座上偏乐观；以 16/32 缓存（模型隔次运行）+ `image_resize` 降载为主要手段 [S3]，并把“时延抖动”而不只是均值作为一等指标（§6）。
5. **评测日存在硬件故障与人工重跑**：TabTabTab 靠人工监控发现夹爪故障 [S6]；PEV 的自动化“故障举证”日志（命令-实测对照时间线）在真实赛事运营里有直接价值，也是系统的附带产出。
6. **仿真数据出局再次确认**：sim replay 仿真内 ~80% 但不迁移真机 [S6]。P5 定位（仿真只做压力测试）维持不变。

## 3. 创新点清单变更摘要（深化/修剪）

| 编号 | 变更 | 说明 |
|---|---|---|
| P1 PEV | **深化** | 残差模型加入滤波感知（期望滞后 ~1 帧、通带修正 [S13]）；事件表增加归因钩子供 P8 使用 |
| P2 Tool-VLA | **升级为共同核心** | 类型化工具 → 分层状态机 HFSM + 预算感知步骤分治理（本轮“状态机”的落点） |
| P3 本体原生 | 维持（第二轮） | 不变，等 P1/P2 过门 |
| P4 缓存/延迟 | 维持并强化 | §6 把时延波动纳入可信度 [S3]；端口隔离契约已明确 [S3][S12] |
| P5 数据 | 维持并加项 | 新增“运动学统计标定集”；借鉴 TabTabTab 附录 D 的子任务标签喂入做法 [S6] |
| P6 双手角色 | 维持（暂缓） | 不变 |
| **P7 KinematicsKit + 动作整形** | **新增（核心配套）** | 本轮“运动学”的落点，见产物区 §4.4 |
| **P8 干扰归因与 YIELD** | **新增（配套）** | 本轮“情感语音”的转译落点，见产物区 §4.5 |
| 字面情感语音 / 评测期 LLM 编排 / sim 主训练 | **修剪出局** | 无通道 [S3] / 思考时间超 3 分钟 [S6] / 不迁移真机 [S6] |

## 4. 假设更新（新增两条，其余沿用）

- **H5（运动学一致性的可测增益，新增）**：(a) 整形后生成动作的方向反转率落入演示带（<2%）且净位移保持 ≥95%；(b) ee 命令经 IK 预检后“发出即不可达/超限”的 chunk 占比 <1%，预检开销 <20 ms/chunk；(c) 滤波感知 PEV 相对朴素 PEV 误报不升、检出提前或持平。做不到则 P7 降级为“仅日志 + 预检开关”。
- **H6（干扰归因可用，新增）**：在合成干扰集（演示回放 + 人手区域覆盖/目标位移）上，PEV×视觉联合归因准确率 ≥80%，YIELD 策略在注入回放中的恢复成功率不劣于“硬冲”基线；若无可信合成或真机小样本验证，P8 只保留检测与日志，不进主闭环。
- H2 锚点更新：工具/终止切换 ≥90%（对齐 TabTabTab 终版编排器）、步骤命名 ≥93.7%（内部口径）[S6]。

## 5. 下轮遗留（继承 + 新增）

- 继承：规则原文（飞书文档仍 JS 渲染、抓不到正文 [S7]，需以参赛账号或联系组委会获取）；32 仓库统一加载与状态/动作对齐；失败分类初表；`obs_delta_indices` 契约测试（是否含 chunk 内逐帧历史）；8/16/32 chunk Pareto；基座对照。
- 新增：从 32 仓库提取运动学统计标定带（方向反转率、Δq p95、频谱能量，按工具阶段分桶）；用 `unifolm-decoupled-wbt` [S14] 与数据审计确认 `lower_body[15]`、`action.pivot[7]` 确切语义；设计契约测试反推评测端是否同款 4-tap 滤波（若 obs 历史可得，用“高频净零 chunk”的执行残差反推）；工具本体命名与 `unitree_robotskills` 的 SKILL 约定对齐 [S17]。

## 6. 结论

本轮最有价值的结构变化：**P2 从“工具提示词”升格为“分层状态机 + 预算治理”**，P7 把运动学从背景知识变成三个可离线证伪的组件（整形/预检/滤波感知残差），P8 以最小成本补上五类泛化中最薄弱的人为干扰轴。三个新模块全部是确定性代码、不违反单模型约束、可先用公开数据离线证伪。

---

### 来源（检索日期：2026-12-21；S1–S11 沿用上轮并复核，S12–S17 本轮新增）

- [S1] 官方挑战页（32 任务 / 32,000 演示 / 169 小时；“得分点（满分 100）Scoring Steps”；参赛手册与提交流程）：<https://unibot.unitree.com/challenges.html>
- [S2] 官方排行榜与运行记录页（均显示“即将发布 / Coming Soon”）：<https://unibot.unitree.com/leaderboard.html> 、<https://unibot.unitree.com/runs.html>
- [S3] 官方提交接口 README（§2/§3 观测与动作全清单、无音频通道；§5 N 端口与每端口状态隔离；§6 交互质量与成绩可信度；`obs_delta_indices` 帧偏移与首帧补齐；`image_resize`）：<https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md>
- [S4] 官方数据集合（32 任务仓库）：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>
- [S5] 第三方数据统计（33,276 段 / 169 h / 30 fps / 4 相机；G1 + Dex1 平行夹爪）：<https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge>
- [S6] TabTabTab 参赛复盘全文（2026-12-18；本轮通读：Qwen3.5-9B LoRA 编排器每 16 tick、93.7% 命名、17%→90% 切换、保持姿势 >1 分钟、2×H20+1 每机器人、单次调用 ~1 s、sim replay 不迁移、LLM 方案超时出局、61–69% 抖动 vs <1%、四抽头权重与 97% 净位移、18.3M 帧 / 128k 步 / 21 天 / ~$6,700、夹爪故障人工发现并重跑、相机 FOV 敏感、进度分定义示例）：<https://tabtabtab.ai/blog/unibot-challenge>
- [S7] 官方规则文档（本次仍未能取得正文）：<https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh>
- [S8] UnifoLM-WLA-1.0 官方仓库（6B、Apache-2.0、~2,500 h、64 任务；action expert / LoRA / model server 文档）：<https://github.com/unitreerobotics/unifolm-wla>
- [S9] UnifoLM-WLA-1.0 项目页：<https://unigen-x.github.io/unifolm-wla.github.io>
- [S10] FLUX 3 Action（BFL 世界动作模型；TabTabTab 旗舰基座）：<https://bfl.ai/models/flux-3-action>
- [S11] 官方参考环境 `example_env.py`（metadata/动作校验；历史帧语义仍需契约测试）：<https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py>
- [S12] `policy/web_policy.py`（PolicyService：一实例一 policy、逐连接处理、msgpack + JPEG q95 4:4:4 传输、无服务端超时）：<https://github.com/unitreerobotics/unibot_submission/blob/main/policy/web_policy.py>
- [S13] `xr_teleoperate` 的 `robot_arm_ik.py`（casadi IK + Δq 惩罚）与 `weighted_moving_filter.py`（0.4/0.3/0.2/0.1）：<https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/robot_control/robot_arm_ik.py> 、<https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py>
- [S14] `unifolm-decoupled-wbt`（G1 29-DoF 解耦全身控制；`base_cmd=[vx,vy,wz,yaw,pitch,roll,height]`，腰/高度范围；`rt/whole_body_sdk` 的 `arm_q`+`arm_tau`+`base_cmd`）：<https://github.com/unitreerobotics/unifolm-decoupled-wbt>
- [S15] `unitree_ros` g1_description（`g1_dual_arm.urdf` 关节限位；`motor_info.md` 电机分级）：<https://github.com/unitreerobotics/unitree_ros/tree/master/robots/g1_description>
- [S16] HuggingFace 模型清单（UnifoLM-WLA-1.0-Base / ER-1 / ER-Flow 等，多数 Apache-2.0）：<https://huggingface.co/unitreerobotics>
- [S17] `unitree_robotskills`（官方 LLM 技能库，13 个 SKILL；工具本体与技能约定参考）：<https://github.com/unitreerobotics/unitree_robotskills>
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物 · 第 2 轮：BTF–PEV–KinKit（预算感知分层工具状态机 × 执行验证 × 运动学一致的 UniBot 参赛方案）

**版本**：v0.2（对 v0.1「PEV–ToolVLA」的深化与修剪；灵感词：状态机 / 运动学 / 情感语音）。**检索日期**：2026-12-21。**目标赛事**：UniBot World Challenge（UniBot-V1）。
**范围**：只用官方接口可见的观测与固定 chunk 动作 [S3]；评测时可进程内运行的算法；不调用外部 LLM/网页/云端；可学习部分全部并入单一 checkpoint 导出。
**押注（本轮更新）**：P2 升格为「预算感知分层工具状态机（BTF）」与 P1「PEV」并列共同核心；新增 P7「KinematicsKit + 动作整形」与 P8「干扰归因与 YIELD」两个确定性配套；P3 第二轮、P4 工程支撑、P5 数据、P6 暂缓维持。

---

## 0. 结论先行

1. **契约更清楚了**：评测是 N 台机器人 = N 个连续端口（8765 起），每端口独立 episode、状态必须隔离；`PolicyService` 一实例一 policy [S3][S12]。README §6 新增「交互质量与成绩可信度」：每步时延与内容被记录，**时延波动与动作统计规律性可能随成绩展示并用于可信度评估** [S3]。
2. **执行栈有确定的运动学指纹**：命令经 casadi IK + 四抽头加权滑动平均（0.4/0.3/0.2/0.1）到达电机，演示数据同管线；遥操作方向反转率 <1% vs 教训中的策略 61–69%；净位移保留 ~97%、约 1 帧滞后 [S6][S13]。「让输出长得像演示」因此有物理依据，可离线量化验证。
3. **可达域比多数人以为的大**：`action.pivot[7]` 含腰 3 自由度与高度（0.30–0.74 m 量级），ee 位姿的正解依赖腰关节 [S14][S15]。KinematicsKit 把腰/高度纳入 FK/IK 与预检，是低成本差异化。
4. **「情感语音」字面出局**：接口无任何音频通道 [S3]；转译为人为干扰轴的「视觉归因 + YIELD 让步」，对准五类泛化中公开战报唯一未讨论的一类 [S6]。
5. **首要可证伪问题**（H1/H2/H5）：PEV 离线召回 ≥85%/FPR ≤10%；HFSM 切换正确率 ≥90%；整形后反转率落入演示带（<2%）且净位移 ≥95%。三者全部可用 33k 段公开演示离线检验，不依赖真机。
6. **当前最强押注**：不是更大的模型，而是**把「输出像演示（P7）、执行确实发生（P1）、进度被正确推进与止损（P2）、被打断时不硬冲（P8）」四件确定性的事做对**，全部挂在一个共享基座上。

---

## 1. 事实基线（v0.2 更新）

### 1.1 新核实的契约事实

| 维度 | 事实 | 对方案的含义 | 来源 |
|---|---|---|---|
| 端口/会话 | N 台机器人随机顺序评测；N 个连续端口 8765 起；**每端口独立 episode，reset 与历史状态必须隔离**；允许共享后端但须自行分发与隔离 | 部署默认「每端口一个进程/一个 policy 实例」；共享后端必须按端口做状态映射 | [S3][S12] |
| 交互可信度（§6） | 每步时延与内容被记录；**时延波动、动作统计规律性可能与成绩一同展示并用于可信度评估**；要求避免"交互模式不规律的行为" | 延迟稳定性、动作平滑/规律是一等指标；间歇性重负载（如偶发大 VLM 调用）是可信度风险 | [S3] |
| 传输 | 图像按 JPEG q95 4:4:4 压缩过网；`image_resize` 可降载（如 240×320） | 带宽/延迟预算可观；resize 是低成本的延迟手段 | [S3][S12] |
| 时间堆叠 | `obs_delta_indices` 偏移 ≤0、严格递增、非连续间隔允许；历史不足用首帧补齐；示例含图像叠帧 [-10,-5,-2,0] | "当前步"粒度大概率是控制步（30 Hz）；chunk 内逐帧历史仍需契约测试（H1b 前提） | [S3][S11] |
| 执行链 | casadi IK（带 Δq 惩罚）+ 四抽头滤波（0.4/0.3/0.2/0.1）在命令与电机之间；演示同管线；30 Hz 下 2 Hz 保留 92%、7–15 Hz 仅 20–32%、约 1 帧滞后 | PEV 期望模型、动作整形、频谱标定三者的事实基础；评测端是否同款需 G0 契约测试 | [S6][S13] |
| pivot 语义 | `base_cmd=[vx,vy,wz,腰yaw,腰pitch,腰roll,height]`（量级：腰 ±2.2/1.3/±0.4 rad，高度 0.30–0.74 m）；臂命令 14 关节 + 可选前馈力矩 | 可达域含腰/高度；FK 链为 pelvis→腰(3)→torso→臂(7)→夹爪；`lower_body[15]` 语义待数据审计 | [S14] |
| 关节限位/电机 | 腕 pitch/yaw ±1.61 rad、5 N·m（电机表 13.4）；肩 pitch ±[−3.09, 2.67] rad、25 N·m | IK 预检用真实限位；腕部误差用独立容差（弱电机） | [S15] |
| 传输/基座 | UnifoLM-WLA-1.0-Base（6B、Apache-2.0、~2500 h、64 任务）+ LoRA/action expert/model server 文档；ER-1（Qwen3-VL）/ER-Flow 可分用 | 首选基座；微调路径官方已铺好；对照基座 FLUX 3 Action [S10] | [S8][S16] |
| 评测运营 | 公开战报：单次策略调用端到端 ~1 s（2×H20/机器人 + 编排器 GPU）；夹爪硬件故障发生过，人工发现后由组委会修复重跑；相机 FOV 不匹配几乎废掉策略 | p95 目标修正为 ~0.8–1 s 并盯抖动；故障举证日志有运营价值；相机一致性列入风险 | [S6] |
| 训练成本参照 | FLUX 32 任务全量：18.3M 帧、128k 步、batch 256、8×H100×21 天、~$6,700（现货）；任务按 √数据量采样 | 全量 FT 是重资产选项；LoRA/动作专家微调是默认路线，规模在 G1 实测后定 | [S6] |
| 榜单 | 排行榜与运行记录页均"即将发布" | 无官方排名可核验；TabTabTab 31.6%/52.1 仍是唯一公开战报口径 | [S2][S6] |

### 1.2 沿用 v0.1 的不变事实（摘要）

policy 类只有 `metadata` / `get_action(obs)` / `reset()`；观测 4×RGB（480×640）、双臂关节 7+7、ee 位姿 6+6、夹爪 1+1、`lower_body` 15、语言指令（episode 内不变）；动作 `joint`/`ee` 互斥 + 夹爪 + `pivot[7]`；`action_chunk_size` 握手固定、返回首维必须精确等于它；无力矩/电流/触觉/速度通道、无 done 标志、chunk 内无回调 [S3]。五类泛化：位置/干扰物/背景/未见物品/人为干扰；每任务 10 次 × 180 秒、先成功率后步骤分（公开复盘口径，规则原文待二次核对）[S6][S7]。

---

## 2. 三个灵感词 → 三个模块（证据 → 机制）

| 公开证据 | 不能直接推出 | 本方案机制 | 验收量 |
|---|---|---|---|
| 编排器完成切换 17%→90%；早期"保持完成姿势 >1 分钟" [S6] | 不能说明我们的 FSM 设计一定更好；只说明终止/推进是真实失分点 | P2：HFSM + 后置条件 + 预算治理（BANK/SAFE_HOLD） | 切换正确率、无效停留时长、得分点完成数 |
| 步骤分为"得分点（满分 100）"结构 [S1]；进度分一半给拾取一半给排布（单任务示例）[S6] | 不能推断所有任务权重；只说明部分完成有计分价值 | 预算治理器以"期望得分点/剩余时间"决定推进 vs 打磨 | 每任务得分点完成数、180 s 利用率 |
| 四抽头滤波 + IK 管线；策略抖动 61–69% 被滤掉、净位移 ~97% [S6][S13] | 不能证明评测端一定同款滤波；只证明"平滑输出"与演示/执行统计一致 | P7：条件性 4-tap 整形 + Δq 限幅 + IK 预检；PEV 用滤波感知期望模型 | 反转率、Δq p95、净位移保持、PEV 误报 |
| §6 时延波动与动作规律性影响可信度 [S3] | 不能量化为分数；只能当合规风险 | P4+P7：固定节奏服务、整形、避免偶发重负载 | p50/p95/σ、离群 chunk 率 |
| 人为干扰是五类泛化之一，公开战报未讨论对策 [S6] | 不能证明干扰频发；只说明该轴缺公开方案 | P8：视觉人检测 + PEV 扰动联合归因 → YIELD 超态 | 归因准确率、干扰后恢复成功率 |
| LLM 编排因 3 分钟时限出局；sim 数据不迁移 [S6] | — | 修剪出局；P8 的视觉检测必须是进程内小模型/启发式 | — |

---

## 3. 创新点清单 v0.2（持续迭代）

状态：**核心**（本轮主押注）/ **配套** / **第二轮** / **暂缓** / **出局**。每点含：动机—差异—可行性—资源—步骤—风险。变更相对 v0.1 以 ⟳ 深化 / ＋ 新增 / ＝ 维持 / ✂ 修剪 标注。

### P1 · PEV 本体感知伴随放电验证器 ⟳【核心】

- **动机（不变）**：chunk 内无回调、无力矩通道 [S3]；上一 chunk 的命令副本是唯一的"预期"，实测状态是唯一的"结果"。
- **v0.2 深化**：残差模型从"朴素命令-实测差"升级为**滤波感知期望**：以 `predicted = integrate(FK(smooth4(chunk)))` 代替原始命令终点，期望滞后 ~1 帧 [S13]；进展比 `ρ` 的分母改用滤波后预期位移。若 G0 契约测试证明评测端无滤波，则关闭该模型（开关式设计）。
- **差异（不变 + 钩子）**：仍非学习型世界模型；事件表（PROGRESS / TARGET_REACHED / CONTACT_STABLE / NO_PROGRESS / MISSED_GRASP·SLIP / DISTURBANCE / TOOL_STAGNATION / UNCERTAIN / BUDGET_STALL）增加**归因钩子**：`DISTURBANCE` 事件同时输出视觉侧证据请求，交 P8 归因。
- **可行性**：纯 NumPy/CPU，毫秒级；离线可测（H1）。
- **资源**：32 仓库回放集；每工具阈值（训练折标定）；100–200 段人工抽检。
- **步骤**：①回放集与对齐（G1）→ ②事件标注规则 → ③滤波感知残差实现 + 开关 → ④留出折测 H1/H1b → ⑤过门接闭环。
- **风险**：正常接触误报（半开夹爪≠故障）；无滤波假设错误导致阈值漂移；重试浪费预算（由 P2 治理器封顶）。

### P2 · BTF：预算感知分层工具状态机 ⟳【核心】

- **动机（升级）**：终止判定与推进是已证实的失分点（17%→90%、停留 >1 分钟 [S6]）；步骤分是得分点结构 [S1]，**在 180 s 预算下"止损推进"常常优于"原地打磨"**。
- **与现有方案的差异**：v0.1 的"轻调度器"只是选工具；v0.2 是显式三层 HFSM（§4.2）：episode 级（BOOT/EXECUTE/YIELD/SAFE_HOLD）→ 得分点级（任务图节点）→ 工具级（PRECHECK/ACT/CONFIRM/RETRY/ESCALATE/BANK）；所有转移带守卫与预算；治理器按"期望边际得分点增益 / 剩余时间"决定继续、推进或止损。
- **可行性**：高。任务图是数据（32 张表）不是代码；可学习部分只有"工具/完成头"（并入单 checkpoint），v0 可先用文本工具提示 + 规则后置条件。
- **资源**：32 任务审计 → 得分点/任务图标注；后置条件的本体可验证/视觉可验证二分；基座微调（LoRA 优先 [S8]）。
- **步骤**：①任务图 v0（含得分点序列）→ ②M0 诊断模式（固定工具序列 + PEV 门控）→ ③M1（工具/完成头，联合导出）→ ④切换正确率 ≥90% 消融（H2）。
- **风险**：任务图过拟合 32 任务（用工具级共享缓解）；视觉后置条件不可靠时假完成（PEV 交叉验证）；规则若禁独立调度器，M1 头并入单 checkpoint 或退回 M0。

### P3 · 本体感知原生适配 ＝【第二轮】

与 v0.1 完全一致：分组状态 token、边界差分与命令残差输入、动作效果辅助预测头；仅在 P1/P2 过门且算力允许时启动；若与规则版 PEV 无显著差异则不做 [S8]。

### P4 · 延迟感知缓存与不确定性重规划 ⟳【工程配套】

- **更新**：p95 目标从 <0.6 s 修正为 **≤0.8–1 s**（对齐公开战报 ~1 s 实测 [S6]），且**抖动（σ、p99-p50）与均值同权重**（§6 [S3]）。16/32 缓存节奏不变：内部 32 步计划、对外 16 步、模型隔次运行；返回缓存前做执行前偏离检查，PEV 报警即弃缓存。
- **新增**：`image_resize` 降载列入首日基准（首帧编码成本是 p95 大头 [S12]）；每端口进程隔离为默认拓扑（§4.7）。
- **风险**：首推理过慢；缓存后半段失效；多端口共享后端状态串线（README 已把它列为提交方责任 [S3]）。

### P5 · 跨任务工具重标注与故障/恢复数据 ⟳【数据配套】

- **更新（本轮加项）**：新增**运动学统计标定集**——从 32 仓库按工具阶段分桶提取：方向反转率分布、逐边界 Δq 分位数（p50/p95/p99）、频谱能量带、夹爪速度带。这是 P7 整形与 PEV 阈值的"真值带"，全部来自真机演示，不涉仿真 [S6]。
- 其余不变：真机演示为主、按 episode/场景分组切分、自动切段 + 人工抽检、仿真只做压力测试。

### P6 · 双手角色/相位条件化 ＝【暂缓】

维持 v0.1。触发条件：单臂工具 + PEV 有正收益后，挑 2–3 个明确双手任务做角色 token 消融。

### P7 · KinematicsKit + 运动学一致的动作整形 ＋【新增，核心配套】

- **动机**：执行栈有确定的 IK + 四抽头滤波指纹，演示统计可直接量出 [S6][S13]；§6 把动作规律性列为可信度指标 [S3]；可达域含腰/高度 [S14]。
- **与现有方案的差异**：没有公开参赛方案把"命令频谱对齐演示统计 + 含腰 IK 预检"作为一等组件；多数方案把动作块直接下发。它不改变模型，只改变"模型输出 → 返回给评测端"之间的确定性后处理与预检。
- **组件**（伪代码见 §4.4）：①含腰 FK；②ee 计划的 IK/限位/Δq 预检（不可达即修正或弃用，防"发出即卡死"的废 chunk）；③条件性四抽头整形（仅当输出的反转率超出演示带时启用，避免双重平滑）；④腕部弱电机独立容差；⑤`pivot` 的保守策略（v0 照抄演示分布，不主动调高度/腰；v1 由 KinKit 判断是否用高度扩展可达域）。
- **可行性**：高。URDF/限位/滤波权重全部公开 [S13][S15]；casadi IK 公式可循官方实现 [S13]；纯 CPU 可跑（预检子采样 8 点/块）。
- **资源**：URDF 解析 + 标定带提取（P5）；G0 契约测试决定滤波开关。
- **步骤**：①标定带 → ②FK/IK 单元测试（对演示回放自检：FK(演示关节) ≈ 演示 ee 位姿）→ ③预检 + 整形接入 → ④离线 H5。
- **风险**：评测端执行链与公开管线不一致（开关式设计兜底）；整形引入滞后被 PEV 误判（PEV 同步用滤波感知模型）；IK 预检超时（子采样 + 预算封顶）。

### P8 · 干扰归因与社交让步（YIELD） ＋【新增，配套】

- **动机**：人为干扰是五类泛化之一，公开战报无对策 [S6]；接口无音频通道 [S3]，"情感语音"只能转译为"视觉感知人 + 让步行为"。
- **与现有方案的差异**：PEV 的 DISTURBANCE 只知道"有异常"，不知道"是谁"；加一个进程内低频视觉检测（人手/人形得分 + 目标区域变化）后，异常可归因为 人为干扰 / 物体被移 / 物体消失 / 自身或传感器噪声 四类，各自对应不同的状态机转移（见 §4.5 矩阵）。YIELD 是 episode 级超态：停、小退、等 N 边界、再验证、再续或止损。
- **可行性**：中高。v0 用轻量启发式（工作区运动能量 + 肤色/手形先验），v1 用小型开放词汇检测器（进程内、每 4 边界一次）；无任何外呼。
- **资源**：少量演示帧的人工标注（有人/无人）；注入式合成干扰集；真机干扰小样本（若有条件）。
- **步骤**：①检测器 v0 + 延迟基准 → ②归因矩阵接入 HFSM → ③合成集测 H6 → ④过门才进主闭环。
- **风险**：视觉检测增加延迟与误报（低频运行 + 与 PEV 联合判据 + 保守 YIELD）；合成干扰与真实干扰分布不一致（只声称离线证据）；YIELD 等待浪费预算（治理器封顶等待时长）。

### ✂ 本轮修剪出局

- **字面情感语音**（语音输出/情绪语音交互）：接口无音频通道 [S3]。
- **评测期 LLM/VLM 外部编排**：思考时间超 3 分钟时限 [S6]；§6 时延波动风险 [S3]。
- **sim 数据作为主训练来源**：仿真内 ~80% 不迁移真机 [S6]。
- **v0.1 的"纯文本工具提示即终止方案"**：升格为 HFSM 后置条件 + PEV 交叉验证（保留为 M0 诊断模式）。

---

## 4. 技术方案

### 4.1 运行时结构

```text
obs_t (4 RGB + proprio + instruction)
        │  每端口独立进程/实例，reset() 清空一切
        ▼
┌─────────────────────────────────────────────────┐
│ UniBotPolicy（单 policy 对象，无模块级可变状态） │
│                                                 │
│  1. bind(obs)          键对齐 / 图像解码         │
│  2. PEV.evaluate()     滤波感知残差 → 事件       │
│  3. P8 归因            PEV 事件 × 视觉信号       │
│  4. EpisodeFSM.step()  HFSM 转移 + 预算治理      │
│  5. 计划获取            缓存命中? 否→基座生成     │
│  6. KinKit             preflight(IK/限位/Δq)     │
│                        shape(条件性 4-tap)       │
│  7. 返回精确 T_a 步 + meta.token                 │
└─────────────────────────────────────────────────┘
```

`get_action` 顺序硬约束：解析观测 → 上一块 PEV → 归因 → FSM 转移 → 取/生成计划 → 预检/整形 → 返回。任何一步异常都退化到 SAFE_HOLD 姿态，绝不让返回形状非法。

### 4.2 P2：分层状态机 v0（伪代码）

```python
# ---- episode 级 ----
class EpisodeFSM:
    states = BOOT -> EXECUTE <-> YIELD -> SAFE_HOLD
    BOOT:    解析 instruction -> 选 TaskGraph（32 张任务图之一；未匹配->通用图）
    EXECUTE: 依次执行 ScoringPoint 节点（每个节点 = 一次 ToolRun）
    YIELD:   P8 判定人为干扰时进入；退出条件：人信号连续 k 边界为低
             且对象状态再验证通过 -> 返回被打断的 ToolRun（重 PRECHECK）
    SAFE_HOLD: 由最新实测构造的短时保持目标（裁剪步长），不再发新动作
    # 治理器（每边界更新）：
    #   T_rem = 180s - wall_now；S_rem = 剩余得分点
    #   if T_rem < margin + Σ_min(剩余工具最短期望时长): BANK 全部剩余 -> SAFE_HOLD
    #   if 当前工具期望边际增益(继续) < 期望边际增益(推进下一得分点): BANK 当前

# ---- 工具级（每个 ScoringPoint 一次实例化）----
ToolRun states: PRECHECK -> ACT -> CONFIRM -> ADVANCE
                          ACT -> RETRY(n<n_max) | ESCALATE | BANK
transitions（守卫全部显式）:
  PRECHECK: 前置谓词 P(tool) 全真 且 kin.feasible(draft_plan)
            else -> ESCALATE（重感知/重规划/换手）
  ACT:      每边界由 PEV 事件驱动:
            PROGRESS        -> 保持/用缓存
            NO_PROGRESS     -> 小回退试探 1 次 -> 仍无进展 -> RETRY++
            MISSED_GRASP    -> 回退到 grasp 的 PRECHECK（重抓）
            TOOL_STAGNATION -> RETRY++；n>=n_max -> BANK
            DISTURBANCE     -> 交 P8 归因（HUMAN->YIELD / 其他->见矩阵）
            BUDGET_STALL    -> BANK
  CONFIRM:  后置条件 Q = Q_proprio(tool)（PEV 可验） ∧ Q_visual(tool)（完成头/视觉）
            Q 真  -> ADVANCE（锁定该得分点）
            Q 假  -> RETRY++；n>=n_max -> BANK（不无限打磨）
  BANK:     记录"得分点放弃原因"到日志 -> 下一得分点或 SAFE_HOLD
# n_max、每工具时间上限、YIELD 等待上限全部是任务图里的数据字段
```

设计要点：①**ADVANCE 即锁定**——只要后置条件满足就推进，不回头重验已锁点（防"停留一分钟"）；②**BANK 是一等公民**——止损推进对应得分分结构的部分计分 [S1]；③任务图/阈值/上限全是数据，`reset()` 重建。

### 4.3 P1：PEV v0.1（滤波感知残差，节选）

```python
W4 = (0.4, 0.3, 0.2, 0.1)                      # [S13]，G0 契约测试决定开关
def smooth4(chunk):                             # 逐关节；边界用首值填充
    return convolve(chunk, W4, mode='same-ish') # 实现时按因果滤波写

def expected_end(chunk, q0, waist):             # joint 模式；ee 模式直接积分目标
    q_filt = smooth4(chunk)
    return [fk(q_t, waist_t) for t in q_filt]    # 含腰链 [S14]

def pev(obs, prev_chunk, tool):
    pred = expected_end(prev_chunk, s_prev.q, s_prev.waist)
    e_p = || x_t - pred.end_p ||                 # ee 残差（滤波后）
    e_R = geodesic(R_cmd_end, R_t)
    e_g = | g_t - g_cmd_end |                    # 夹爪残差（无滤波假设）
    rho = (u · Δx_obs) / (||Δx_pred|| + ε)       # 进展比；u 来自滤波预期方向
    n_stall, c_rep 沿用 v0.1（持续性/命令重复）
    # 滞后一帧补偿：首边界判据放宽 ~w0，次边界收紧
    return classify(tool, e_p, e_R, e_g, rho, n_stall, c_rep)  # 事件表 v0.1 不变
```

阈值按工具从 P5 标定带取分位数；正常接触/滞后是独立负样本类。

### 4.4 P7：KinematicsKit v0（伪代码）

```python
class KinematicsKit:
    # 链：pelvis -> waist_yaw/roll/pitch -> torso -> arm(7) -> gripper [S14][S15]
    def fk(q14, waist, pivot_state) -> (T_L, T_R)
    def ik(T_target, q_seed, waist, dq_penalty=λ) -> q14 | None   # casadi，循 [S13]
    def stats: rev_hi=演示反转率p95, dq_p95, spectrum_band          # 来自 P5 标定带

    def preflight(plan, obs):                     # ee 模式每块调用；joint 模式仅限位检查
        q_seed = obs.q
        for wp in subsample(plan, 8):
            sol = ik(wp, q_seed, obs.waist)
            if sol is None or 超限(sol, URDF_LIMITS) or Δq(sol,q_seed) > stats.dq_p99:
                尝试 clip/插入中间路点；不可救 -> return REJECT(触发重规划)
            q_seed = sol
        return OK(带修改的 plan)

    def shape(plan, obs):                         # 条件性整形，防双重平滑
        r = reversal_rate(plan)
        if r > stats.rev_hi:  plan' = smooth4(plan); log("shaped", r)
        else:                 plan' = plan
        return clip_limits(plan', URDF_LIMITS)    # 限幅兜底
```

单元自检（G1 门）：对每段演示，`fk(演示关节) ≈ 演示 ee 位姿`（若偏差大，说明腰语义/坐标系读错，先修数据再继续）。

### 4.5 P8：归因矩阵与 YIELD

```text
信号：d = PEV.DISTURBANCE 事件；h = 视觉人得分（每 4 边界更新，进程内）；
      Δobj = 目标区域视觉变化；gone = 目标物消失

d ∧ h 高                      -> HUMAN_INTERFERE -> YIELD（停/小退/等 k 边界）
d ∧ h 低 ∧ Δobj               -> OBJECT_DISPLACED -> 重新 grounding -> 重 approach
d ∧ h 低 ∧ gone ∧ 任务图允许   -> OBJECT_MISSING  -> BANK（止损推进）
d ∧ h 低 ∧ Δobj 否            -> UNCERTAIN       -> 1 次小试探，仍异常 -> SAFE_HOLD
无 d ∧ h 高（接近中）          -> 预备态：减速、缓存弃用率提高，不动手
```

预算约束：YIELD 累计等待 ≤ y_max（任务图字段），超时按 UNCERTAIN 处理。日志记录全部归因与等待时长（赛事运营举证价值）。

### 4.6 延迟与缓存（更新）

- 实测参照 ~1 s/调用（2×H20）[S6]；我方预算：模型隔次运行（16/32），p50 目标 ≤0.5 s、p95 ≤1 s、σ 最小化；`image_resize` 240×320 起步 [S3]。
- §6 合规动作：固定服务节奏；禁止间歇性重负载（编排/检测器全部低频+固定相位）；所有 chunk 先过限幅，杜绝离群动作 [S3]。

### 4.7 部署拓扑

默认：**每端口一个进程、各自加载 policy 实例**（官方"最稳定"路线 [S3]）；显存不足时共享后端 + 端口→会话映射，`reset()`/缓存/FSM/PEV 状态全按端口键隔离 [S3][S12]。健康检查用 `/healthz`（示例实现自带）[S12]。

---

## 5. 数据与测试

### 5.1 数据流水线（沿用 + 新增）

① 32 仓库元数据/键/单位/坐标审计 → ② 按 episode/场景分组切分 → ③ 自动切段 + 人工抽检（子任务标签；借鉴 [S6] 附录 D 的喂入做法）→ ④ **新增：运动学统计标定带**（按工具阶段：反转率、Δq 分位、频谱、夹爪速度）→ ⑤ 故障注入回放集（v0.1 表不变）→ ⑥ 干扰合成集（人手覆盖/目标位移/目标消失）。

### 5.2 新增测试集

| 集 | 构造 | 用途 |
|---|---|---|
| 标定带 | 全量演示按阶段分桶统计 | P7 阈值、PEV 容差、H5 判据 |
| FK 自检集 | 演示关节 ↔ 演示 ee 位姿对 | 验证含腰 FK 与坐标系语义 |
| 干扰合成集 | 演示帧 + 人手区域覆盖 / 物体位移/消失 | H6 归因准确率 |
| 高频净零 chunk | 发已知高频+净零位移的块（真机/契约环境） | 反推评测端滤波语义（G0） |

---

## 6. 实验设计与判定

### 6.1 基线（更新）

| 编号 | 系统 | 用途 |
|---|---|---|
| B0 | 基座 + 整任务指令 | 流程跑通 |
| B1 | 基座 + 子任务文本提示 + 固定终止 | 对齐公开复盘路线 [S6] |
| B2 | B1 + HFSM（PEV 关、整形关） | 隔离 P2 |
| B3 | B2 + PEV | 隔离 P1（主方案 v1） |
| B3+K | B3 + P7 预检/整形 | 隔离 P7 |
| B3+K+Y | B3+K + P8 | 主方案 v2 |
| B3-oracle | 人工标注故障驱动恢复 | PEV 召回瓶颈上限 |
| B4 | B3+K + P3 本体原生 | 第二轮 |

### 6.2 假设与硬门（更新）

| 编号 | 假设 | 通过条件 | 失败处理 |
|---|---|---|---|
| H1 | PEV 离线检出 | 召回 ≥85%、边界 FPR ≤10%（正常接触单列） | 降级为日志 |
| H1b | 逐帧历史增益 | 仅当契约测试 (a) 成立时评估；同 FPR 下召回/判别时间改善 | 关闭轨迹特征 |
| H2 | HFSM 推进 | 切换正确率 ≥90%、误切 ≤10%、决策开销 <50 ms | 退回 B1 提示 + 规则终止 |
| H3 | 真机闭环增益 | 任务级配对 bootstrap 95% CI 不含 0；超时/安全无退化 | 只报离线证据 |
| H4 | P3 增量 | 接触/噪声子集显著优于 B3+K | 停止 P3 |
| **H5** | 运动学一致性 | (a) 反转率 <2% 且净位移 ≥95%；(b) 废 chunk <1%、预检 <20 ms/块；(c) 滤波感知 PEV 误报不升且检出提前或持平 | P7 降级为"日志+预检开关" |
| **H6** | 干扰归因 | 合成集归因准确率 ≥80%；YIELD 恢复不劣于硬冲 | P8 只留检测与日志 |

统计纪律沿用 v0.1：任务为聚类单元、预注册主端点、17% 翻转率警示小样本功效 [S6]；离线注入结论不得外推为真机召回。

### 6.3 阶段门（更新）

G0 规则/契约（新增：滤波语义、pivot 语义、单模型边界）→ G1 数据+FK 自检（新增：标定带）→ G2 离线 PEV（H1）→ G2.5 离线 P7（H5）→ G3 服务与端口隔离 → G4 小型真机对照（B1/B3/B3+K，4–6 个接触/终止密集任务）→ G5 冻结主方案正式评测 → G6 P3。

---

## 7. 资源与首周动作

- **算力**：LoRA/动作专家微调为默认路线（官方文档路径 [S8]）；全量 FT 参照 8×H100×21 天/~$6.7k 量级做预算决策 [S6]。PEV/FSM/KinKit 纯 CPU。推理按每端口进程 × N 实例预算显存；共享后端为备选。
- **首周五件事**：①下载 UnifoLM-WLA-1.0-Base + 官方 model server 跑通 1 端口端到端；②32 仓库元数据表 + 2 个仓库回放集；③FK 自检（含腰语义确认）；④标定带 v0（2 个任务）；⑤契约测试清单定稿（obs 历史、滤波、并发、规则问题 5 条——v0.1 的 5 问 + 本轮 3 问）。
- **合规**：可学习部分并入单 checkpoint；PEV/FSM/KinKit 是确定性代码；评测期零外呼；密钥走环境变量 [S3]。

---

## 8. 风险表（增量）

| 风险 | 影响 | 对策 |
|---|---|---|
| 评测端执行链与公开管线（IK+滤波）不一致 | PEV/整形模型失准 | 开关式设计 + G0 契约测试（高频净零块反推）；失效则退回朴素残差 |
| pivot/lower_body 语义误读 | FK/预检全错 | FK 自检门 + 数据审计先行；v0 对 pivot 只照抄演示分布 |
| 视觉人检测延迟/误报 | p95 恶化、误 YIELD | 每 4 边界低频 + 固定相位；与 PEV 联合判据；YIELD 上限封顶 |
| HFSM 任务图过拟合 32 任务 | 未见任务/泛化轴崩 | 工具级共享语义；场景分组验证；BANK 逻辑与任务无关 |
| 规则禁独立调度器/辅助头 | 方案重构 | 确定性 FSM/KinKit/PEV 不含学习模型；可学习头并入单 checkpoint；最坏退回 M0 |
| 单次推理 ~1 s × 缓存节奏不匹配 | 180 s 不够用 | 16/32 缓存 + resize + 实测 p95；必要时缩短内部 horizon |
| 干扰合成 ≠ 真实干扰 | H6 外推失败 | 只声称离线证据；真机小样本验证前不进主闭环 |

---

## 9. 来源（检索日期：2026-12-21）

- [S1] 官方挑战页（32 任务/32,000 演示/169 h；得分点满分 100；提交流程与参赛手册入口）：<https://unibot.unitree.com/challenges.html>
- [S2] 排行榜与运行记录页（均"Coming Soon"）：<https://unibot.unitree.com/leaderboard.html> 、<https://unibot.unitree.com/runs.html>
- [S3] 提交接口 README（§2/§3 全 key 清单、无音频通道；§5 N 端口/状态隔离；§6 交互质量与成绩可信度）：<https://github.com/unitreerobotics/unibot_submission/blob/main/README.zh.md>
- [S4] 官方数据集合：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>
- [S5] 第三方数据统计（G1 + Dex1 平行夹爪）：<https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge>
- [S6] TabTabTab 复盘全文（2026-12-18；31.6%/52.1、19/32、17% 翻转、93.7%/17%→90%、Qwen3.5-9B 编排器每 16 tick、~1 s/调用、2×H20+1、四抽头 0.4/0.3/0.2/0.1 与 97% 净位移、61–69% 抖动、sim 不迁移、LLM 超时、18.3M 帧/128k 步/21 天/~$6.7k、夹爪故障重跑、相机 FOV 敏感）：<https://tabtabtab.ai/blog/unibot-challenge>
- [S7] 官方规则文档（本次仍未取得正文）：<https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh>
- [S8] UnifoLM-WLA-1.0（Base 权重 + action expert/LoRA/model server 文档；Apache-2.0）：<https://github.com/unitreerobotics/unifolm-wla>
- [S9] UnifoLM-WLA-1.0 项目页：<https://unigen-x.github.io/unifolm-wla.github.io>
- [S10] FLUX 3 Action：<https://bfl.ai/models/flux-3-action>
- [S11] 官方参考环境 `example_env.py`：<https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py>
- [S12] `policy/web_policy.py`（一实例一 policy；JPEG q95 4:4:4；`/healthz`）：<https://github.com/unitreerobotics/unibot_submission/blob/main/policy/web_policy.py>
- [S13] `xr_teleoperate`：`robot_arm_ik.py`（casadi IK + Δq 惩罚）与 `weighted_moving_filter.py`（0.4/0.3/0.2/0.1）：<https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/robot_control/robot_arm_ik.py> 、<https://github.com/unitreerobotics/xr_teleoperate/blob/main/teleop/utils/weighted_moving_filter.py>
- [S14] `unifolm-decoupled-wbt`（`base_cmd=[vx,vy,wz,yaw,pitch,roll,height]`；腰/高度范围；`rt/whole_body_sdk`）：<https://github.com/unitreerobotics/unifolm-decoupled-wbt>
- [S15] `unitree_ros` g1_description（`g1_dual_arm.urdf` 限位；`motor_info.md`）：<https://github.com/unitreerobotics/unitree_ros/tree/master/robots/g1_description>
- [S16] HuggingFace 模型清单（UnifoLM-WLA-1.0-Base / ER-1 / ER-Flow）：<https://huggingface.co/unitreerobotics>
- [S17] `unitree_robotskills`（官方技能库；工具本体参考）：<https://github.com/unitreerobotics/unitree_robotskills>

---

**一句话押注（第 2 轮）：以「预算感知的分层工具状态机（P2）」为骨架，把三个确定性模块挂上去——PEV 保证"执行确实发生"（P1）、KinKit 保证"输出长得像演示且发得出去"（P7）、YIELD 保证"被打断时不硬冲"（P8）——三者全部可离线证伪、不违反单模型约束，并分别对准步骤分、§6 交互可信度与人为干扰这三个被公开证据点名的失分维度。**
<!-- ARTIFACT:END -->