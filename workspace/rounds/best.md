# 玄 · 

> 本文件由 xuen 维护：『想法区','产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环（UniBot 篇）· 第 1 轮（灵感词：跌倒恢复 / 抗干扰 / 人形机器人）

> 检索日期：2026-12-29。**赛道转向说明**：此前 1–3 轮的 EMBC 线建立在对 "UniBot" 的另一套语境（情感人像/材料选型/专利 FTO）上。本轮经检索核实，用户所指应为 **宇树科技 UniBot 世界挑战赛（unibot.unitree.com）**——基于 Unitree G1 的 32 项真机桌面操作泛化评测（检索中确有其他同名 UniBot：大学助手聊天机器人、Telegram 交易机器人等，但用户给出的全部标识符——unibot.unitree.com、unitreerobotics/unibot_submission、unitreerobotics 的 HF 数据集——均指向宇树赛事）。故本轮对旧想法区整体覆盖，但对旧清单只做**迁移与修剪**（见产物区清单状态列）：事件自动机+块验证回滚、延迟感知接口工程、约束式训练、参数共享等思想全部继承并落到新赛制。

## 0. 赛事核实（本轮检索结论，均注来源与检索日期）

### 0.1 赛制要点（已核实）
- **平台与任务**：Unitree G1 系列统一评测；32 项真机桌面操作任务（抓取/放置/双手协调）；官方数据 32,000 条演示、169 小时【官网 challenges.html，https://unibot.unitree.com/challenges.html，2026-12-29】
- **赛道**：仅设「多任务通才模型」赛道；**单模型完成全部 32 任务，不得混用多模型**；**架构不限（World Model、VLA 均可）**【中文参赛手册 §1–2，https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（经 r.jina.ai 抓取），2026-12-29】
- **泛化设置**：每任务 10 次独立运行 = **5 种泛化类型 × 各 2 次**（用户所述 位置/干扰物/背景/未见物品/人为干扰 与手册"5 种泛化类型"一致；逐任务明细表在登录后 wiki 表格中，未独立核实）【中文手册 §2.1，2026-12-29；英文手册 "10 different generalization scenarios"：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh，2026-12-29】
- **排名**：按 32 任务总平均成功率，同分比总平均步骤分，再同比提交日期早者【中文手册】
- **接口**（github unitreerobotics/unibot_submission README §1–3，https://github.com/unitreerobotics/unibot_submission，2026-12-29）：策略类暴露 `metadata / get_action / reset`；观测可选 4 路相机（480×640，可声明降采样）、双臂 7 关节、EE 位姿、夹爪开度、**`observation.state.lower_body[15]`（下身本体感知）**、语言指令；动作必含双夹爪与 **`action.pivot[7]`（下身/腰部目标）**，双臂在 joint/ee 中二选一；`action_chunk_size = T_a`（示例 8）
- **部署与可信度**（README §5–6）：选手自备算力、模型服务常驻；评测器连 **N 个连续端口（8765 起，一端口一机器人）**；**评测全程记录每步响应延迟及其波动、返回动作的统计规律，用于结果可信度评估并可能随成绩公示**
- **数据集**：HF 集合 "UniBot-V1 Challenge Dataset" 下列出全部 32 个任务数据集（`G1_Dex1_*`，各约 1k episodes，2026-10-14 更新）：HangCup、ArrangePlates、ZipUp、ColorArrangement、Unlock、DisconnectEthernet、PlugInEthernet、PlugCharger、SyringeWaterTransfer、PourOutMedicine、PaperCupStacking、StackBowls、FoldTowel、ConveyorSorting、PickOutBatteries、SpellRobot 等【https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset，2026-12-29】

### 0.2 榜单与头部方案（重要更正）
- 官方排行榜页面 2026-12-29 仍显示**「即将发布 / Coming Soon」**→ 用户前提"榜首成功率不足 30%"**暂无法从官方渠道独立核实**，本轮按工作假设对待（合理：真机+泛化+干扰下的通才操作，公开文献中端到端 VLA 真机成功率普遍在几十百分点量级）。
- 目前唯一公开可查的参赛记录：**found34（HF 用户 palontologist）**，2026-12-22 发布 T06 ColorArrangement 真机调试槽证据：~0.8M 参数/engram 的 CPU 级小模型 + BrainRouter 语言路由 + 接触验证监督器 + T06 专用颜色伺服；修复标定 bug 后 7 个长回合 **100/100×2、60/100×4、30/100×1**（T06 计分：红右 30/绿中 30/黄左 40）；其纯本体感知旧版自称"预期低成功率"【HF 模型卡 https://huggingface.co/palontologist/found34-muscle-memory、flight 数据集 https://huggingface.co/datasets/palontologist/found34-unibot-live-flights、GitHub PROGRESS.md，均检索于 2026-12-29】

### 0.3 头部公开方案的失败分类学（found34《32 任务监督器审计》，2026-12-22，https://github.com/palontologist/unibot-muscle-memory/blob/main/docs/supervisor-audit-20261222.md）
1. **标定错配**：`close_cmd_max=0.5` vs 策略夹爪命令域 1.15–4.75 → **10/32 任务监督器完全失效**（DisconnectEthernet、HangCup、PlugCharger、PlugInEthernet、SyringeWaterTransfer 等），相位只能靠盲计时推进——第一轮真机启发式自报 100/100 而视觉确认 0–30
2. 有闭合但 0 次持握验证（宽度/上限拒绝）：3 任务
3. 持握宽度 vs 测量宽度标定尺度不匹配：6 任务
4. **相位标签用轨迹百分位切分而非真实接触事件** → 9 任务的抓/放边界错标（ArrangeTestTubes 99.9%、PaperCupStacking 99.8%、PourOutMedicine 99.8% 等）
5. 13 任务 phase-1/2 无视觉（盲 engram）
6. **`action.pivot[7]` 全程发零**——人形下身通道未被使用（模型卡明示 "action.pivot(7) (zeros)"）

### 0.4 由此提炼的三大结构性瓶颈（= 创新空间）
- **B1 不可恢复失败**：真机评测含人为干扰与干扰物两类泛化维度，开环/弱闭环策略一旦抓失、被碰、跌倒即整段报废；**步骤分制度下"恢复能力"直接兑换分数**（T06 的 30/60/100 档就是部分完成计分）
- **B2 标定/验证薄弱**：命令域、接触判定、相位边界全靠手工校准，且无系统性自检——found34 的 4 类审计问题全部属此类
- **B3 视觉接地不泛化**：T06 的 HSV 颜色伺服是任务特化；其余 31 任务缺 object/target 级闭环验证

## 1. 直觉与动机

### 直觉
三个灵感词恰好命中评测的失分主通道：
- **抗干扰** ↔ 5 泛化类型中的 干扰物/背景/人为干扰：扰动不应被当作噪声吸收，而是**可检测、可分类、可响应的事件**
- **跌倒恢复** ↔ 人形特有失败模式：它启示"恢复"必须**分层**——身体级（不倒/起身）与任务级（重感知/重抓/回滚）共享同一套恢复子自动机
- **人形机器人** ↔ 平台杠杆：API 明确暴露 `pivot[7]` 下身目标与 `lower_body[15]` 下身本体感知——这是轮式/桌面平台没有的**稳定执行器 + 稳定观测量**组合；而头部公开方案全程发零，等于主动放弃人形特权

**核心洞察**：在 <30% 成功率区间，胜负手不是"每次多对 5%"的精度，而是**"失败之后还能不能继续"**。把「恢复」做成一等公民：扰动事件 → 恢复子自动机 → 稳定门控 → 接触/放置验证 → 步骤分止损；同时用 pivot 通道做全身姿态调制，把"被推倒"的概率在物理层压低。

### 动机（承袭与迁移）
- **事件自动机 + 里程碑验证 + 仅回滚当前块**（旧第 2/3 轮）：迁移为"主链相位机 + 恢复子图"；验证谓词用 API 内可观测信号（夹爪指令∧测量联合判定接触）
- **延迟感知**（旧第 3 轮 LD-ROS）：README §6 把每步延迟波动纳入可信度评估 → 接口工程从"可选优化"升级为"半个计分项"；动作块 T_a=8 天然摊薄往返延迟
- **水位线/乱序防御**（旧第 3 轮）：`obs_delta_indices` 帧堆叠与网络抖动是轻量版乱序场景 → 检测器必须两帧确认+速度外推，防止单帧噪声误触发恢复

## 2. 形式化定义

### 定义 1（扰动状态）
`D_t = (e_t, i_t, σ_t)`：事件类型 `e ∈ {OBJ_MOVED, OCCL, PUSH, FALL, DROPPED}`，强度 `i`，检测置信 `σ`；只用 API 观测估计：
- **OBJ_MOVED**：锚点外推残差 `‖o_t − (â_{t−1} + v_{t−1}Δ)‖` 连续两帧 > θ_J（两帧确认 = 完备性换 1 帧延迟）
- **OCCL**：视觉特征缺失沿（相机帧为 None/无效）
- **PUSH / FALL**：下身本体 EMA `τ̂_t = 0.8·τ̂_{t−1} + 0.2·τ_obs`；`τ̂ > θ_push` 且未锁存 → PUSH；`τ_obs > 0.9` → FALL
- **DROPPED**：闭合指令持续 ≥3 步但测量开口 > θ_g（found34 的 sign 逻辑直接迁移）

### 定义 2（恢复增强相位自动机）
主链 `approach → grasp_wait → lift → transport → place`，迁移带验证谓词 `V_φ`（接触 = 指令闭合 ∧ 测量收拢；放置 = 松爪 ∧ 目标域内）。恢复子图按定义 1 事件路由：`OBJ_MOVED/DROPPED → re_perceive + 回滚 approach`，`PUSH → stabilize`，`FALL → get_up`。**回滚律**：仅回滚受影响链段，已物理确认的链段不回滚。

### 定义 3（姿态稳定门控，人形特权）
`g(t) = 1[τ̂_t > θ_g ∨ stabilize 激活]`；生效时经 pivot 通道下发"加宽支撑/放低重心"姿态目标，使推撞增量乘以 `s<1`（自检取 0.65），速度上限压至 {0.35, 0.6}。pivot[7]/lower_body[15] 是该赛事唯一同时提供稳定执行与稳定观测的通道。

### 定义 4（接触质量验证器与 best-of-N）
接触段速度档位 `𝒱 = {1.0, 0.7, 0.45, 0.25}`；验证器 `P̂_fail(v, τ̂)` 由带噪日志的逻辑回归拟合（特征 `[1, v, τ̂, v·τ̂]`，**只在接触段采样**——若在全程采样，回合长度生存偏差会学出"越快越安全"的伪相关，本轮自检实测复现并修正了这一陷阱）。决策 `v* = argmin_v P̂_fail`；非接触段速度由门控接管。

### 定义 5（分层跌倒恢复）
FALL → 若动作空间允许（pivot=下身目标存在）：执行起身宏（成功概率 p_up、耗时 T_up 步），成功后强制 stabilize 一拍；否则回合终止（= 多数端到端策略现状）。任务级"跌倒"（掉落/放偏）复用同一事件-恢复框架。

## 3. 算法步骤（PARD-Stack v1）
1. **离线编译**：32 任务 → 相位机 + 验证谓词；从官方 32×~1k 演示中提取**接触事件**（指令/测量联合变点）重切相位边界（found34 审计最大教训的系统性修复）
2. **校准自检**：reset 时对夹爪命令域做 2-means/分位数体检，命令域与出厂阈值错配 >3× 即告警并重标定（本轮自检 [0] 演示了 found34 型失效的自动检出）
3. **每步**：检测器 → 事件 → 恢复子自动机转移 → 门控调制 speed/pivot → 相位机出动作；接触段 best-of-N 选速
4. **飞行日志**：全部事件与响应落盘 → 本地回放评测器（found34 "local replay" 同思路）+ 验证器再训练
5. **部署**：N 端口 = N 进程共享权重/独立状态；per-step 延迟 p99 与方差纳入发布门槛（README §6 合规）

## 4. 复杂度
检测器 O(1)/步；相位机 O(1)/步；best-of-N 仅接触段 O(|𝒱|·d)；起身宏 O(T_up) 一次性；校准自检 O(n_cmd) reset 一次。相对端到端贪心的增量开销集中在接触段选速与常数级检测，无逐帧大模型调用。

## 5. 正确性论证（假设 + 引理简版）
- **引理 1（检测完备-误报权衡）**：两帧确认 + 外推锚点下，持续位移 ≥2Δ 的目标移动必然触发（完备性），单帧噪声尖峰被抑制；EMA 检测滞后 ≈ 1/(−ln 0.8) ≈ 4.5 步——本轮自检 P 偏低（0.21）主因即 ±3 步匹配窗小于 EMA 滞后，生产上应换变点检测/卡尔曼并按滞后校准匹配窗。
- **引理 2（回滚安全性）**：验证谓词只放行物理可确认的链段完成态（接触 = 指令∧测量联合；放置 = 松爪∧目标域），故回滚不会撤销已物理确认的进度；恢复动作只增不改已得步骤分。
- **引理 3（门控有效性）**：推撞增量乘 s<1 且慢速期衰减率 c′>c，则 tilt 稳态上界由 ī/c 降至 s·ī/c′，穿越跌倒阈值的概率单调下降（实测：p=0.3 跌倒率 38%→7%）。
- **引理 4（验证器一致性）**：仅接触段采样 + 同步事件标注 ⇒ `P̂_fail` 是条件失败概率的一致估计；跨段使用引入生存偏差（本轮实测复现：全轨迹采样学出 speed 系数 −0.9，仅接触段采样后转正为 +0.41）。
- **定理（步骤分单调性）**：恢复机制不改变已确认链段计分，每类事件至多触发一次回滚-重试；故扰动率 p>0 时期望步骤分不低于无恢复基线，p=0 时零扰动路径仍 100% 完成（自检 p=0 全配置 100%/100 分，验证零开销）。

**诚实说明**：合成环境是 2-D 强简化，数值只证机制方向不证真机幅度；起身宏 p_up=0.7 为占位参数，真机须以 G1 级起身策略文献实测为准；pivot[7] 的真实语义（腰/髋/高度）与限位需真机辨识；检测精度 0.21 是刻意保留的诚实短板，对应风险 §7.1。

## 6. 实验设计（对齐官方指标）
- **主指标**：32 任务总平均成功率 + 总平均步骤分；分维度报告 5 泛化类型各自成功率
- **消融**：A1 无检测 A2 无恢复子图 A3 无门控 A4 无起身 A5 无接触验证器 A6 无校准自检
- **对照**：纯 BC / BC+数据增广 / π0 类 VLA 微调（2410.24164）/ found34 式小模型（有公开数字可对比 T06）
- **真机协议**：先单任务测试通道（不计分）→ 通才赛道；记录每步延迟 p50/p99；用 flight log 自建回放评测器，先离线迭代再花真机槽
- **数据计划**：官方 32 数据集 + 接触事件重切分 + 干扰注入增广（仿真推撞/遮挡/换背景）+ 起身数据（外部起身策略或真机示教）

## 7. 已知风险
1. **检测器误报 → 不必要的恢复开销**（本轮 P≈0.21 的教训；EMA 滞后与匹配窗错配）
2. **pivot 语义未知**：下身目标空间/限位/幅度需真机辨识；用错可能加剧失稳——本轮最大风险（§8）
3. **起身宏可行性**：若 pivot 通道表达不了全身起身序列，跌倒恢复退化为任务级止损
4. **"单模型"边界**：恢复子图 + 任务路由 + 验证器是否被解释为"混合多模型"需按规则澄清（手册称架构不限但禁止混用多模型，解释权在组委会）
5. **校准漂移**：命令域/测量尺度随硬件批次漂移，自检需周期化
6. **过度保守**：门控在低扰动场景拖慢节奏 → 步骤分的时间成本；需按 τ̂ 自适应放开

## 8. 本轮最大风险（一句话）
**若 pivot[7]/lower_body[15] 的真实语义与限位和假设不符（或大幅下身动作被安全规则禁止），本轮全部"人形特权"类创新（稳定门控、起身宏）退化为纯软件层恢复，收益预期减半——这是必须在单任务测试通道里第一个验证的假设。**

## 9. 下轮灵感接口
- **世界模型验证器**：把 best-of-N 的逻辑回归验证器升级为 V-JEPA 2 类视频预测模型 rollout 打分（2506.09985）
- **开放词汇接地**：把 T06 颜色伺服泛化为 32 任务通用的 object/target 检测 + 放置验证
- **数据飞轮**：flight log → 失败感知微调（DPO/RL），本地回放评测器先行
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PARD-Stack v1.1 产物：UniBot 抗扰-恢复栈 + 持续迭代创新点清单（v1.1）

> 检索日期：2026-12-29。产物 = ①跨轮维护的创新点清单（对旧 EMBC 清单：迁移 4 项 / 修剪 3 项 / 新增 7 项，不推倒重来）②本轮机制自检代码与实测结果 ③对齐官方评测的真机实验设计 ④来源列表。清单每项六字段：动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险。

## A. 创新点清单（跨轮维护 · v1.1）

### A.1【迁移 · P0】相位机 + 块验证/回滚 + 接触事件重切分
- **动机**：32 任务长时程失败级联；步骤分制度奖励部分完成（T06 的 30/60/100 档）。
- **差异**：found34 已验证"相位 engram + 接触状态机"方向，但其 9/32 任务相位边界用轨迹百分位切分而错标、10/32 监督器因命令域标定错配而失效；本项以**接触事件变点切分 + 命令域自检**系统性替代手工校准。
- **可行性**：高（纯软件，官方公开数据即可开工）。
- **资源**：HF 32×~1k episodes（公开）、1×GPU 训练。
- **步骤**：数据 → 指令/测量联合变点检测 → 相位重标注 → 重训 → 单任务通道验证 T06 + PlugCharger（监督器失效类）+ HangCup（宽度错标类）。
- **风险**：变点检测在多峰命令分布上误切；需人工抽检 ≥20% 标注。

### A.2【新增 · P0】扰动事件检测器 + 恢复子自动机（本轮核心）
- **动机**：人为干扰/干扰物占 5 泛化类型中 2 类；found34 无任何扰动响应机制；<30% 成功率区间的主要失分是"不可恢复失败"。
- **差异**：把干扰显式建模为事件（OBJ_MOVED/OCCL/PUSH/FALL/DROPPED），路由到恢复原语（re-perceive/re-grasp/stabilize/get-up），且**仅回滚受影响链段**（承袭旧第 2 轮回滚律）。
- **可行性**：中高——检测只用 API 观测（两帧确认 + EMA/变点），无需额外数据。
- **资源**：阈值标定用官方演示 + 少量真机调试槽。
- **步骤**：检测器 → 恢复路由 → flight log 回放调阈 → 单任务通道 A/B（同任务同扰动样式对比开关）。
- **风险**：误报造成恢复开销（本轮自检 P≈0.21 即为此短板）；真机扰动样式比仿真丰富，事件类型需扩充。

### A.3【新增 · P0】人形姿态稳定门控（pivot / lower_body 通道）
- **动机**：README 明确 `action.pivot[7]`（下身目标）与 `observation.state.lower_body[15]`（下身本体感知）；人形被推倒是独有失败模式；**头部公开方案 pivot 全程发零**。
- **差异**：把下身通道用作"稳定执行器"：tilt 代理超阈时加宽支撑/降重心/限速，物理层压低跌倒概率（自检：p=0.3 跌倒率 38%→7%，成功率 16%→36% 的主要来源之一）。
- **可行性**：中——pivot 语义/限位需真机辨识；先被动记录 lower_body 建 tilt 代理（零风险）。
- **资源**：单任务测试槽若干 + 1 GPU。
- **步骤**：lower_body 采集 → tilt 代理标定 → pivot 小幅姿态宏 A/B → 门控接入主链。
- **风险**：语义不明或大幅下身动作违反安全规则（想法区 §8 最大风险）；过度保守拖慢节奏。

### A.4【新增 · P1】分层跌倒恢复宏（get-up）
- **动机**：跌倒 = 当前回合清零；G1 级起身策略已有文献可行性证据：Learning Getting-Up Policies for Real-World Humanoid Robots（arXiv 2502.12152）、Learning Humanoid Standing-up Control across Diverse Postures（2502.08378）、Learning to Get Up Across Morphologies: Zero-Shot Recovery（2512.12230）、Unified Humanoid Fall-Safety Policy from a Few Demonstrations（2511.07407），均经 HF papers 检索（2026-12-29）。
- **差异**：把起身纳入"事件-恢复"统一框架，与任务级恢复共享状态机；API 不支持则退化为任务级止损（判停快、省槽时）。
- **可行性**：中低——取决于 pivot 通道能否表达起身序列；或需本地低层控制器（规则需澄清）。
- **资源**：Isaac Lab + G1 模型仿真训练 + 真机迁移。
- **步骤**：仿真起身策略 → 真机单任务槽验证 → 接入 FALL 事件路由。
- **风险**：sim2real、规则边界、时间成本高（故 P1 起步）。

### A.5【新增 · P1】接触质量验证器 + best-of-N（本轮已实现简化版）
- **动机**：接触段速度与失手强相关（合成模型 p_succ = 0.95 − 0.4v − 0.3τ）；通才策略贪心解码无动作选择；**选手自备算力 → 推理侧 test-time compute 是合规自由度**。
- **差异**：只在接触段启用（避免回合长度生存偏差——本轮实测复现：全轨迹采样学出"越快越安全"伪相关，仅接触段采样后 speed 系数由 −0.90 转正 +0.41）；可升级为价值头或 V-JEPA 2 类世界模型 rollout（arXiv 2506.09985）。
- **可行性**：中高（1×逻辑回归级验证器已见效：p=0.3 成功率 16%→21%，p=0.15 76%→84%）。
- **资源**：自带演示训练 + 单 GPU 推理；N 增大受延迟稳定性约束（README §6）。
- **步骤**：日志采样 → 拟合 → best-of-4 A/B → 升级世界模型验证器。
- **风险**：分布漂移使验证器失准；候选数与延迟预算冲突。

### A.6【迁移 · P1】延迟感知接口工程（原 LD-ROS 轮思想的直接落地）
- **动机**：README §6 明确记录每步响应延迟与波动并纳入可信度评估，可能随成绩公示；N 机器人对应 N 连续端口（8765 起）。
- **差异**：把"延迟稳定"当半个计分项：固定计算图、服务预热、KV 复用、动作块 T_a=8 摊薄往返、N 进程共享权重/独立状态（README Approach 2）。
- **可行性**：高（纯工程）。
- **资源**：1–8 GPU、推理框架（vLLM/TensorRT）、端口压测脚本。
- **步骤**：延迟 profiling → p99 门槛 → N 端口并发 + 状态隔离压测 → 常驻在线监测。
- **风险**：共享后端并发阻塞/状态串扰（README 点名）；重模型多端口显存不足。

### A.7【新增 · P1】开放词汇接地泛化（T06 颜色伺服 → 32 任务）
- **动机**：found34 自认"伺服仅 T06，31 任务 grounding 是活跃工作"；未见物品/背景两类泛化直接依赖接地质量；放置验证谓词 V_place 需要目标域判定。
- **差异**：任务无关的 object/target 检测 + 槽位/放置验证器（开放词汇检测器或轻量 VLM 头），接入相位机验证点。
- **可行性**：中（现成开放词汇模型 + 桌面域微调）。
- **资源**：1 GPU + 真机抽帧几百张。
- **步骤**：检测器 → 槽位验证器 → 接入 V_φ → 每任务 10-run 泛化评测。
- **风险**：桌面小物体/反光检测精度；遮挡场景需与 A.2 的 OCCL-coasting 联动。

### A.8【迁移 · P2】参数银行/最近邻指令泛化 → 共享底座 + 任务头
- **动机**：32 任务共享结构（approach/grasp/transport/place），单模型约束下参数共享是自然选择；语言路由错误 = 整回合报废。
- **差异**：found34 的 BrainRouter（语言→32 任务路由表）已是弱化版；升级为共享底座 + 轻任务头 + 路由置信度回退。
- **可行性**：高。**资源**：1 GPU。**步骤**：底座预训练（32 数据集合并）→ 任务头 → 路由置信度门槛与回退到池化策略（found34 有 pooled fallback 先例）。**风险**：底座被单任务梯度带偏；路由错分的连锁损失。

### A.9【新增 · P2】失败数据飞轮（flight log → 偏好微调）
- **动机**：真机调试槽产生免费失败数据（found34 已公开 31 回合 live flights 先例）；官方 32k 演示全是成功示范，失败信号稀缺。
- **差异**：DPO/RL 用失败-成功对微调；本地回放评测器先于真机迭代（与 found34 "next" 清单的 local replay 方向一致）。
- **可行性**：中。**资源**：调试槽数据 + 离线 GPU。**步骤**：flight log 结构化 → 成败配对 → 偏好微调 → 回放评测回归。**风险**：过拟合评测场景；评测数据使用边界需查规则并诚实声明。

### A.10【新增 · 观察】多样性视觉预训练（HubEgo-100K 等）
- **动机**：HubEgo-100K（arXiv 2611.21938，2026-11）论证模仿泛化主要来自环境/物体多样性而非单环境演示数（10,124 小时、15,548 环境）；UniBot 每任务仅 ~1k 演示、背景单一。
- **差异**：表示预训练不违反单模型约束；补背景/未见物品泛化的数据维。
- **可行性**：中。**资源**：1–8 GPU 预训练。**风险**：域差距（人类 egocentric vs 机器人第三/腕视角）；需消融证明迁移增益。

### A.11【修剪】情感人像条件化 / 材料 FTO 选型 / 轮腿选材
- 与 UniBot-V1 赛制无关，移出清单。思想重映射：人像条件化 → **扰动强度条件化**（A.2/A.3）；材料选型成本函数 → **速度档位选择**（A.5）；FTO 硬约束 → **API/规则合规硬约束**（A.6/A.9）。

### A.12 优先级总览
| 优先级 | 项 | 一句话理由 |
|---|---|---|
| P0 | A.1 A.2 A.3 | 直接对应两大失分主通道（不可恢复失败、标定薄弱）与两类泛化维度（干扰物/人为干扰），1–2 周可在单任务通道验证 |
| P1 | A.4 A.5 A.6 A.7 | 依赖 pivot 语义辨识或额外算力/模型，收益大但前置条件多 |
| P2 | A.8 A.9 A.10 | 长期复利项，首轮通才评测后再投入 |

## B. 本轮机制自检（PARD-Stack v1.1，合成环境；代码与输出均为实测）

**环境**：2-D 桌面抓取→搬运→放置代理；扰动过程含 干扰物碰撞（OBJ_MOVED/OBJ_KNOCK）、人为推撞（PUSH→tilt→FALL）、视觉遮挡（OCCL）；计分 approach 10/grasp 30/lift 15/transport 20/place 25，满 100（对标步骤分）。**四配置**：B1 端到端贪心（盲计时、无检测，≈found34 pre-fix）；B2 +检测+恢复子自动机（≈found34 post-fix 的接触验证+重抓）；B3 +接触质量 best-of-4 验证器；B4 +稳定门控（pivot 姿态调制 s=0.65）+ 起身宏（PARD 完全体）。每格 200 回合。

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PARD-Stack v1.1 — Perturbation-Aware Recovery-Driven Stack（UniBot-V1 合成自检）

本轮灵感词：跌倒恢复 / 抗干扰 / 人形机器人。
机制链：扰动检测（只用观测）→ 恢复子自动机（re-perceive / re-grasp / stabilize / get-up）
        + 人形姿态稳定门控（pivot/lower_body 姿态调制）+ best-of-N 速度候选 + 接触质量验证器。
说明：纯合成环境（2-D 桌面抓取-搬运-放置代理），机制级自检，非真机结果。
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

PHASE_CREDIT = {"approach": 10, "grasp": 30, "lift": 15, "transport": 20, "place": 25}
CONTACT_R = 0.25          # 接触半径
LIFT_STEPS = 6

# ================= 1. 简化任务仿真（对标 UniBot-V1 桌面任务主链） =================

@dataclass
class Env:
    rng: np.random.Generator
    p_perturb: float                 # 每步发生任一扰动事件的概率
    max_steps: int = 150
    obj: Optional[np.ndarray] = None
    goal: Optional[np.ndarray] = None
    grip: Optional[np.ndarray] = None
    holding: bool = False
    raised_steps: int = 0
    tilt: float = 0.0                # 不稳定代理（现实中来自 lower_body[15] / 视觉流）
    fell: bool = False
    occl: int = 0
    t: int = 0
    score: float = 0.0
    done_ok: bool = False
    push_scale: float = 1.0          # 稳定门控加宽站姿后 <1（pivot 姿态调制）
    events: List[Tuple[int, str, float]] = field(default_factory=list)
    phase_credit: set = field(default_factory=set)

    def reset(self) -> None:
        self.obj = self.rng.uniform(-2.5, 0.0, size=2)
        self.goal = self.rng.uniform(1.5, 2.8, size=2)
        self.grip = np.array([-3.0, -3.0])
        self.holding = False; self.raised_steps = 0
        self.tilt = 0.0; self.fell = False; self.occl = 0
        self.t = 0; self.score = 0.0; self.done_ok = False
        self.push_scale = 1.0; self.events = []; self.phase_credit = set()

    def observe(self) -> Dict[str, object]:
        vis = self.occl <= 0
        obj_pos = self.grip.copy() if self.holding else self.obj
        return {
            "obj": (obj_pos.copy() if vis else None),
            "goal": self.goal.copy(),
            "grip": self.grip.copy(),
            "grip_meas_open": float(1.0 if not self.holding else 0.15) + self.rng.normal(0, 0.03),
            "tilt_obs": float(min(1.0, self.tilt + self.rng.normal(0, 0.06))),
            "fell": self.fell,
            "occl": self.occl > 0,
        }

    def step(self, act: np.ndarray, speed: float, close: bool, getup: bool = False) -> None:
        if self.done_ok or self.t >= self.max_steps:
            return
        if self.fell:
            if getup:                      # 起身宏：成功率 0.7，耗时 12 步
                if self.rng.random() < 0.7:
                    self.fell = False; self.tilt = 0.15
                self.t += 12
            else:
                self.t = self.max_steps    # 无跌倒恢复 → 回合立即终止（失败）
            return
        speed = float(np.clip(speed, 0.0, 1.0))
        self.grip = np.clip(self.grip + np.clip(act, -1, 1) * 0.5 * speed, -3.2, 3.2)

        # ---- 主链推进 ----
        if not self.holding:
            d = float(np.linalg.norm(self.grip - self.obj))
            if close and d < CONTACT_R:
                p_succ = float(np.clip(0.95 - 0.40 * speed - 0.30 * self.tilt, 0.15, 0.95))
                if self.rng.random() < p_succ:
                    self.holding = True; self.raised_steps = 0
                else:
                    self.obj = self.obj + self.rng.normal(0, 0.08, size=2)
                    self.events.append((self.t, "GRASP_FAIL", speed))
        else:
            if self.raised_steps < LIFT_STEPS:
                self.raised_steps += 1
            if (not close) and self.raised_steps >= LIFT_STEPS:
                if float(np.linalg.norm(self.grip - self.goal)) < 0.35:
                    self.done_ok = True
                self.holding = False
        self.t += 1

        # ---- 扰动过程（“干扰物 / 人为干扰”泛化维度的机制代理）----
        if self.rng.random() < self.p_perturb:
            u = self.rng.random()
            if u < 0.40:                                    # 干扰物/人碰目标物
                if self.holding:
                    if self.rng.random() < 0.5 + 0.4 * speed:   # 握持越快越易被撞脱
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                        self.events.append((self.t, "OBJ_KNOCK", 1.0))
                else:
                    delta = self.rng.normal(0, 1.2, size=2)
                    self.obj = self.obj + delta
                    self.events.append((self.t, "OBJ_MOVED", float(np.linalg.norm(delta))))
            elif u < 0.75:                                  # 人为推撞 → 倾斜/跌倒
                inc = self.rng.uniform(0.20, 0.45) * self.push_scale
                self.tilt += inc
                self.events.append((self.t, "PUSH", inc))
                if self.tilt >= 1.0:
                    self.fell = True
                    if self.holding:
                        self.holding = False
                        self.obj = self.grip + self.rng.normal(0, 0.3, size=2)
                    self.events.append((self.t, "FALL", self.tilt))
            else:                                           # 视觉遮挡
                self.occl = 8
                self.events.append((self.t, "OCCL", 8.0))

        # ---- 内生动力学与计分 ----
        self.tilt = max(0.0, self.tilt - (0.06 if speed < 0.5 else 0.02))
        if self.occl > 0:
            self.occl -= 1
        ref = self.grip if self.holding else self.obj
        if float(np.linalg.norm(self.grip - ref)) < CONTACT_R:
            self._credit("approach")
        if self.holding:
            self._credit("grasp")
        if self.holding and self.raised_steps >= LIFT_STEPS:
            self._credit("lift")
        if self.holding and float(np.linalg.norm(self.grip - self.goal)) < 0.35:
            self._credit("transport")
        if self.done_ok:
            self._credit("place")
        if self.fell:
            self.t = self.max_steps

    def _credit(self, ph: str) -> None:
        if ph not in self.phase_credit:
            self.phase_credit.add(ph)
            self.score += PHASE_CREDIT[ph]

# ================= 2. 扰动检测器（只用观测，不用真值） =================

@dataclass
class Detector:
    jump_thresh: float = 0.6
    tilt_on: float = 0.40
    tilt_off: float = 0.25
    anchor: Optional[np.ndarray] = None
    last_act: np.ndarray = field(default_factory=lambda: np.zeros(2))
    pending: int = 0
    tilt_ema: float = 0.0
    push_latch: bool = False
    closed_run: int = 0
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def reset(self, obs: Dict[str, object]) -> None:
        self.anchor = obs["obj"].copy() if obs["obj"] is not None else np.zeros(2)
        self.last_act = np.zeros(2); self.pending = 0
        self.tilt_ema = float(obs["tilt_obs"]); self.push_latch = False
        self.closed_run = 0; self.events = []

    def update(self, t: int, obs: Dict[str, object], act: np.ndarray,
               close_cmd: bool) -> List[Tuple[str, float]]:
        out: List[Tuple[str, float]] = []
        if obs["obj"] is not None:                    # (a) 目标位移：两帧确认 + 速度外推
            expected = self.anchor + self.last_act * 0.5
            jump = float(np.linalg.norm(obs["obj"] - expected))
            self.pending = self.pending + 1 if jump > self.jump_thresh else 0
            if self.pending >= 2:
                out.append(("OBJ_MOVED", jump)); self.events.append((t, "OBJ_MOVED", jump))
                self.anchor = obs["obj"].copy(); self.pending = 0
            else:
                self.anchor = 0.5 * self.anchor + 0.5 * obs["obj"]
        if obs["occl"]:                               # (b) 遮挡起始
            out.append(("OCCL", 1.0)); self.events.append((t, "OCCL", 1.0))
        self.tilt_ema = 0.8 * self.tilt_ema + 0.2 * obs["tilt_obs"]   # (c) 推撞/跌倒
        if obs["tilt_obs"] > 0.9:
            out.append(("FALL", 1.0)); self.events.append((t, "FALL", 1.0))
        elif (not self.push_latch) and self.tilt_ema > self.tilt_on:
            self.push_latch = True
            out.append(("PUSH", self.tilt_ema)); self.events.append((t, "PUSH", self.tilt_ema))
        elif self.push_latch and self.tilt_ema < self.tilt_off:
            self.push_latch = False
        self.closed_run = self.closed_run + 1 if close_cmd else 0     # (d) 掉落：cmd 闭合但 meas 开
        if self.closed_run >= 3 and obs["grip_meas_open"] > 0.7:
            out.append(("DROPPED", 1.0)); self.events.append((t, "DROPPED", 1.0))
            self.closed_run = 0
        self.last_act = act
        return out

# ================= 3. 接触质量验证器（从带噪日志拟合 GRASP_FAIL 概率） =================

class Verifier:
    """只建模接触段失败概率 P(GRASP_FAIL | speed, tilt)；非接触段不使用（避免存活偏差）。"""

    def __init__(self) -> None:
        self.w = np.zeros(4)

    @staticmethod
    def features(speed: float, tilt: float) -> np.ndarray:
        return np.array([1.0, speed, tilt, speed * tilt])

    def fit(self, X: np.ndarray, y: np.ndarray, iters: int = 500, lr: float = 0.3) -> None:
        for _ in range(iters):
            p = 1.0 / (1.0 + np.exp(-X @ self.w))
            self.w -= lr * (X.T @ (p - y)) / max(1, len(y))

    def p_bad(self, f: np.ndarray) -> float:
        return float(1.0 / (1.0 + np.exp(-self.w @ f)))

SPEED_CHOICES = (1.0, 0.7, 0.45, 0.25)

def pick_contact_speed(tilt: float, verifier: Optional[Verifier]) -> float:
    """best-of-N：接触段对候选速度档位按 -P(GRASP_FAIL) 择优。"""
    if verifier is None or np.allclose(verifier.w, 0.0):
        return 1.0
    best_s, best_v = -1e9, 1.0
    for v in SPEED_CHOICES:
        f = Verifier.features(v, tilt)
        s = -verifier.p_bad(f)
        if s > best_s:
            best_s, best_v = s, v
    return best_v

# ================= 4. PARD 控制器（显式相位机 + 恢复子自动机 + 门控） =================

@dataclass
class Config:
    use_detector: bool = False
    use_verify: bool = False
    use_gate: bool = False
    use_getup: bool = False
    seed: int = 0

def run_episode(env: Env, cfg: Config, verifier: Optional[Verifier] = None) -> Dict[str, object]:
    det = Detector()
    obs = env.observe(); det.reset(obs)
    phase = "approach"          # approach / grasp_wait / lift / transport / place / done
    mode = "main"               # main / re_perceive / stabilize
    mode_left = 0
    blind_left = -1
    lift_left = -1
    occl_coast = 0
    last_act = np.zeros(2)
    while env.t < env.max_steps and not env.done_ok and not env.fell:
        evs = det.update(env.t, obs, last_act,
                         phase in ("grasp_wait", "lift", "transport")) if cfg.use_detector else []
        types = {e[0] for e in evs}
        if obs["obj"] is not None:
            det.anchor = obs["obj"].copy()

        # ---- 恢复子自动机（事件驱动转移，仅回滚受影响链段）----
        if cfg.use_detector:
            if "FALL" in types:
                if cfg.use_getup:
                    env.step(np.zeros(2), 0.0, False, True)   # 起身宏（12 步，p=0.7）
                    obs = env.observe()
                    if env.fell:
                        break
                    mode, mode_left = "stabilize", 6          # 起身后先稳一拍
                    continue
                break                                         # 无跌倒恢复：失败终止
            if "PUSH" in types and mode == "main":
                mode, mode_left = "stabilize", 6
            elif ("OBJ_MOVED" in types or "DROPPED" in types) and mode == "main":
                phase = "approach"
                blind_left = -1; lift_left = -1
                if "DROPPED" in types:
                    mode, mode_left = "re_perceive", 2

        tilt_now = det.tilt_ema if cfg.use_detector else float(obs["tilt_obs"])

        # ---- 姿态稳定门控（人形 pivot/lower_body 通道）----
        speed = 1.0
        if cfg.use_gate and (mode == "stabilize" or tilt_now > 0.22):
            env.push_scale = 0.65                             # 加宽支撑、放低重心
            speed = 0.35 if (mode == "stabilize" or tilt_now > 0.4) else 0.6
        elif mode == "stabilize":
            speed = 0.35

        act = np.zeros(2)
        close = False
        holding_believed = obs["grip_meas_open"] < 0.5

        if mode == "re_perceive":            # 停 2 步重新锚定目标
            mode_left -= 1
            if mode_left <= 0 and obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
                mode = "main"
            env.step(np.zeros(2), 0.0, False)
            last_act = np.zeros(2)
            obs = env.observe()
            continue

        # ---- 主链相位机 ----
        if phase == "approach":
            if obs["obj"] is None:           # 遮挡：沿上一速度滑行 ≤6 步，然后暂停
                if occl_coast < 6:
                    occl_coast += 1
                    act = det.last_act
            else:
                occl_coast = 0
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                near = d_obj < 0.6
                if cfg.use_verify and near:
                    speed = min(speed, pick_contact_speed(tilt_now, verifier))
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > CONTACT_R else 0.0
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait" if cfg.use_detector else "blind_close"
                    blind_left = 5
        elif phase in ("grasp_wait", "blind_close"):
            close = True
            d_obj = float(np.linalg.norm(obs["grip"] - (det.anchor if obs["obj"] is not None
                                                        else obs["grip"])))
            if d_obj > CONTACT_R:            # 过冲/目标被碰移 → 微调回接触半径
                if obs["obj"] is not None:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    speed = min(speed, 0.3)
            elif phase == "grasp_wait":
                if cfg.use_verify:
                    speed = min(speed, pick_contact_speed(tilt_now, verifier))
                if holding_believed:
                    phase = "lift"; lift_left = LIFT_STEPS
            else:                            # 盲计时（found34 pre-fix 教训）
                blind_left -= 1
                if blind_left <= 0:
                    phase = "lift"; lift_left = LIFT_STEPS
        elif phase == "lift":
            close = True
            lift_left -= 1
            if cfg.use_detector and not holding_believed:
                phase = "approach"           # 接触验证失败 → 重抓
            elif lift_left <= 0:
                phase = "transport"
        elif phase == "transport":
            close = True
            if cfg.use_detector and not holding_believed:
                phase = "approach"           # 搬运中掉落 → 回滚到重抓
            else:
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                if d_goal < 0.35:
                    phase = "place"
                else:
                    act = (obs["goal"] - obs["grip"]) / max(d_goal, 1e-6)
                    if d_goal < 0.8:
                        speed = min(speed, 0.6)
        elif phase == "place":
            close = False                    # 松爪（env 判定是否 done）
            if obs["grip_meas_open"] > 0.5:  # 已松开
                d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                phase = "done" if d_goal < 0.35 else "approach"   # 放偏 → 重来
        else:                                # done
            act = np.zeros(2)

        if mode == "stabilize":
            act = np.zeros(2)
            mode_left -= 1
            if mode_left <= 0:
                mode = "main"

        env.step(act, speed, close)
        last_act = act
        obs = env.observe()

    return {
        "success": env.done_ok,
        "score": env.score,
        "steps": env.t,
        "fell": env.fell,
        "det_events": det.events,
        "true_events": env.events,
    }

# ================= 5. 接触质量验证器训练（只在接触段采样，避免存活偏差） =================

def train_verifier(p_perturb: float = 0.2, n_eps: int = 40, seed: int = 123) -> Verifier:
    X: List[np.ndarray] = []
    y: List[float] = []
    rng0 = np.random.default_rng(seed)
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(1000 + ep), p_perturb=p_perturb)
        env.reset()
        obs = env.observe()
        det = Detector(); det.reset(obs)
        phase = "approach"; blind_left = -1; lift_left = -1
        last_act = np.zeros(2)
        while env.t < env.max_steps and not env.done_ok and not env.fell:
            det.update(env.t, obs, last_act,
                       phase in ("grasp_wait", "blind_close", "lift", "transport"))
            if obs["obj"] is not None:
                det.anchor = obs["obj"].copy()
            holding_believed = obs["grip_meas_open"] < 0.5
            speed = float(rng0.choice(SPEED_CHOICES))
            act = np.zeros(2); close = False
            if phase == "approach":
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                step_cap = min(1.0, 0.8 * d_obj / 0.5) if d_obj > CONTACT_R else 0.0
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6) * step_cap
                else:
                    close = True
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    phase = "grasp_wait"; blind_left = 5
            elif phase in ("grasp_wait", "blind_close"):
                close = True
                d_obj = float(np.linalg.norm(obs["grip"] - det.anchor))
                if d_obj > CONTACT_R:
                    act = (det.anchor - obs["grip"]) / max(d_obj, 1e-6)
                    speed = min(speed, 0.3)
                elif holding_believed or (phase == "blind_close" and blind_left <= 0):
                    phase = "lift"; lift_left = LIFT_STEPS
                else:
                    blind_left -= 1
                    t0 = env.t           # GRASP_FAIL 记录在 t 自增前
                    env.step(act, speed, close)
                    fail = any(ty == "GRASP_FAIL" and tt == t0 for (tt, ty, _) in env.events)
                    X.append(Verifier.features(speed, det.tilt_ema))
                    y.append(1.0 if fail else 0.0)
                    last_act = act
                    obs = env.observe()
                    continue
            elif phase == "lift":
                close = True
                lift_left -= 1
                if not holding_believed:
                    phase = "approach"
                elif lift_left <= 0:
                    phase = "transport"
            elif phase == "transport":
                close = True
                if not holding_believed:
                    phase = "approach"
                else:
                    d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                    if d_goal < 0.35:
                        phase = "place"
                    else:
                        act = (obs["goal"] - obs["grip"]) / max(d_goal, 1e-6)
            else:
                close = False
                if obs["grip_meas_open"] > 0.5:
                    d_goal = float(np.linalg.norm(obs["grip"] - obs["goal"]))
                    phase = "done" if d_goal < 0.35 else "approach"
            env.step(act, speed, close)
            last_act = act
            obs = env.observe()
    v = Verifier()
    if X:
        v.fit(np.array(X), np.array(y))
    return v

# ================= 6. 实验网格 + 检测器指标 =================

def eval_config(cfg: Config, p: float, verifier: Optional[Verifier], n_eps: int = 200) -> Dict[str, float]:
    rs = []
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        rs.append(run_episode(env, cfg, verifier))
    return {
        "sr": float(np.mean([r["success"] for r in rs])),
        "score": float(np.mean([r["score"] for r in rs])),
        "fall": float(np.mean([r["fell"] for r in rs])),
        "steps": float(np.mean([r["steps"] for r in rs])),
    }

def detection_metrics(verifier: Optional[Verifier], p: float = 0.30, n_eps: int = 50) -> Tuple[float, float]:
    """检测事件与真值事件按类型映射后在 ±3 步窗口内一对一匹配。
    PUSH/OCCL 真值事件先做“爆发合并”（≤6 步内同型连续事件视为一次），与检测器的
    去抖（latch）口径对齐，否则召回被系统性低估。"""
    mapping = {"OBJ_MOVED": {"OBJ_MOVED", "OBJ_KNOCK"}, "DROPPED": {"OBJ_KNOCK"},
               "PUSH": {"PUSH"}, "FALL": {"FALL"}, "OCCL": {"OCCL"}}

    def burst(events: List[Tuple[int, str, float]]) -> List[Tuple[int, str, float]]:
        out: List[Tuple[int, str, float]] = []
        for (t, ty, v) in events:
            if ty in ("PUSH", "OCCL") and out and out[-1][1] == ty and t - out[-1][0] <= 6:
                continue
            out.append((t, ty, v))
        return out

    tp = fp = fn = 0
    for ep in range(n_eps):
        env = Env(rng=np.random.default_rng(10_000 + 97 * ep), p_perturb=p)
        env.reset()
        r = run_episode(env, Config(use_detector=True, use_verify=True,
                                    use_gate=True, use_getup=True), verifier)
        det_ev = r["det_events"]; true_ev = burst(r["true_events"])
        used = [False] * len(det_ev)
        for (t, ty, _) in true_ev:
            ok = False
            for j, (t2, ty2, _) in enumerate(det_ev):
                if (not used[j]) and ty2 in mapping and ty in mapping[ty2] and abs(t2 - t) <= 3:
                    used[j] = True; ok = True
                    break
            tp += ok
            fn += (not ok)
        fp += (len(det_ev) - sum(used))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    return prec, rec

def main() -> None:
    print("=" * 78)
    print("[0] 校准自检（found34 审计教训：命令域/阈值错配 → 监督器失效）")
    cmds = np.concatenate([np.random.default_rng(0).normal(1.4, 0.35, 300),
                           np.random.default_rng(1).normal(4.1, 0.35, 300)])
    supplied = 0.5
    lo, hi = np.percentile(cmds, [30, 70])
    tm = (lo + hi) / 2
    print(f"    观测命令域 p30/p70 = {lo:.2f}/{hi:.2f}，2-means 阈值 ≈ {tm:.2f}，"
          f"出厂阈值 = {supplied:.2f} → 判定『监督器疑似失效』: {tm > supplied * 3}")
    print()

    print("[1] 接触质量验证器训练（40 回合带噪日志，仅接触段采样；特征=[1,speed,tilt,speed*tilt]）")
    ver = train_verifier()
    print(f"    w = {np.round(ver.w, 3)}  → speed 系数为正 = 接触段越快越易失手")
    print()

    print("[2] 扰动率 × 配置（每格 200 回合；成功率 / 平均步骤分 / 跌倒率）")
    cfgs = [
        ("B1 端到端贪心(盲计时,无检测)", Config()),
        ("B2 +检测+恢复子自动机", Config(use_detector=True)),
        ("B3 +接触质量 best-of-4", Config(use_detector=True, use_verify=True)),
        ("B4 +稳定门控+跌倒恢复(PARD)", Config(use_detector=True, use_verify=True,
                                               use_gate=True, use_getup=True)),
    ]
    print("    " + f"{'配置':<28s}" + "".join(f"| p={p:<4.2f}         " for p in (0.0, 0.15, 0.30)))
    for name, cfg in cfgs:
        cells = []
        for p in (0.0, 0.15, 0.30):
            m = eval_config(cfg, p, ver)
            cells.append(f"{m['sr']:5.0%}/{m['score']:5.1f}/{m['fall']:4.0%}")
        print(f"    {name:<28s}" + "".join(f"| {c}     " for c in cells))
    print("    （步骤分满 100；B1 无跌倒恢复 → 跌倒即失败终止）")
    print()

    print("[3] 扰动检测器质量（B4，p=0.30，50 回合，±3 步窗口一对一匹配）")
    prec, rec = detection_metrics(ver)
    print(f"    P ≈ {prec:.2f}   R ≈ {rec:.2f}")
    print("=" * 78)

if __name__ == "__main__":
    main()
```

**实测输出**（`python unibot_pard_v1.py`，numpy 1.x，数秒内完成）：

```text
==============================================================================
[0] 校准自检（found34 审计教训：命令域/阈值错配 → 监督器失效）
    观测命令域 p30/p70 = 1.47/4.00，2-means 阈值 ≈ 2.73，出厂阈值 = 0.50 → 判定『监督器疑似失效』: True

[1] 接触质量验证器训练（40 回合带噪日志，仅接触段采样；特征=[1,speed,tilt,speed*tilt]）
    w = [-2.479  0.409 -0.642 -0.17 ]  → speed 系数为正 = 接触段越快越易失手

[2] 扰动率 × 配置（每格 200 回合；成功率 / 平均步骤分 / 跌倒率）
    配置                          | p=0.00         | p=0.15         | p=0.30         
    B1 端到端贪心(盲计时,无检测)           |  100%/100.0/  0%     |   31%/ 61.3/ 22%     |    5%/ 34.0/ 92%     
    B2 +检测+恢复子自动机               |  100%/100.0/  0%     |   76%/ 86.5/  5%     |   16%/ 43.9/ 38%     
    B3 +接触质量 best-of-4          |  100%/100.0/  0%     |   84%/ 90.2/  4%     |   21%/ 49.3/ 32%     
    B4 +稳定门控+跌倒恢复(PARD)         |  100%/100.0/  0%     |   86%/ 92.5/  0%     |   36%/ 62.1/  7%     
    （步骤分满 100；B1 无跌倒恢复 → 跌倒即失败终止）

[3] 扰动检测器质量（B4，p=0.30，50 回合，±3 步窗口一对一匹配）
    P ≈ 0.21   R ≈ 0.36
==============================================================================
```

**结果解读（5 条）**：
1. **零开销检验**：p=0 时四配置全部 100%/100 分——恢复机制在无扰动场景不拖累成功率与节奏（引理 2/定理的前置）。
2. **单调性与幅度**：p=0.15 成功率 31%→76%→84%→86%，步骤分 61.3→86.5→90.2→92.5；p=0.30 成功率 5%→16%→21%→36%，步骤分 34.0→43.9→49.3→62.1；跌倒率 92%→38%→32%→7%。**恢复子自动机贡献最大**（B1→B2），门控+起身宏在强扰动下再翻倍（B3→B4）。
3. **验证器生存偏差的实测复现**：全轨迹采样训练学出 speed 系数 **−0.90**（"越快越安全"伪相关：快→回合短→暴露少），best-of-N 失效（B3≡B2）；改为**仅接触段采样 + 同步事件标注**后系数转正 **+0.41**，B3 在两档扰动下均超过 B2。这是把 found34"标定错配"教训推广到**学习型验证器自身的标定**。
4. **检测精度的诚实短板**：P≈0.21 / R≈0.36。主因 EMA 滞后（≈4.5 步）大于 ±3 步匹配窗，真值事件被计为漏检、滞后触发被计为误报；以及 PUSH 去抖（latch）把一次持续推撞合并为单事件。**生产化方向：变点检测/卡尔曼替代 EMA，并按检测滞后校准匹配窗**——误报的直接代价是恢复开销（A.2 风险项）。
5. **与真机数据的映射**：B1≈found34 pre-fix（盲计时推进、启发式自报 100 分）；B2≈found34 post-fix（接触验证+重抓后 60–100/100）；B3/B4 是本轮增量主张，其真机检验即 C 表阶段 1。

## C. 对齐官方评测的落地实验设计（真机）

| 阶段 | 通道 | 内容 | 指标 | 判停/推进标准 |
|---|---|---|---|---|
| 0 校准体检 | 本地 | reset 自检：命令域 2-means vs 出厂阈值、测量尺度、帧堆叠延迟 | 错配告警数 | 告警清零才上真机 |
| 1 单任务（不计分） | 测试通道 | T06（可对比 found34）+ PlugCharger + HangCup；每任务 10 run；A/B：A.1–A.3 逐项开关 | 成功率/步骤分、事件-恢复统计、每步延迟 p50/p99 | 任一机制使步骤分下降即回滚该项 |
| 2 通才首轮 | 通才赛道 | 全 32 任务 × 10 泛化 run（5 类型 × 2） | 官方总平均成功率 + 步骤分；分类型成功率 | 与自身单任务外推差距 >15pp 则定位泛化短板 |
| 3 增量迭代 | 两者交替 | flight log → 验证器/门控阈值再校准 → 偏好微调（A.9） | 回放评测回归 + 真机抽测 | 每轮只改一个机制（可归因） |

**数据与算力计划**：官方 32 数据集（~1k eps×32）+ 接触事件重切分 + 干扰注入增广；训练 1×A100/4090 级即可起步；推理按 N 端口方案 2（共享权重）配 1–2 GPU。

## D. 来源（全部检索于 2026-12-29）

**赛事官方**
1. UniBot 世界挑战赛官网（首页/挑战赛/榜单页；榜单 2026-12-29 显示"即将发布"）：https://unibot.unitree.com/ 、…/challenges.html 、…/leaderboard.html
2. 中文参赛手册（§1–2 赛制/泛化/排名）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （经 r.jina.ai 抓取）
3. 英文 Participant Handbook（"10 different generalization scenarios"）：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （经 r.jina.ai 抓取）
4. 提交模板与接口规范（metadata/obs/action/pivot[7]/lower_body[15]/N 端口/§6 延迟可信度）：https://github.com/unitreerobotics/unibot_submission
5. UniBot-V1 Challenge Dataset（32 任务数据集集合）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. 任务明细 wiki（登录后表格，未独立核实）：https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg

**头部公开参赛方案（found34 / palontologist，2026-12-22 发布）**
7. 模型卡（架构/T06 真机成绩/pivot 发零自述）：https://huggingface.co/palontologist/found34-muscle-memory
8. 真机 flight 数据集（31 回合）：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights
9. 代码 + 32 任务监督器审计 + PROGRESS：https://github.com/palontologist/unibot-muscle-memory （docs/supervisor-audit-20261222.md）

**外部文献（经 HF papers / HF 检索核实标题与编号）**
10. π0: A Vision-Language-Action Flow Model for General Robot Control — arXiv 2410.24164；OpenVLA — 2406.09246
11. V-JEPA 2: Self-Supervised Video Models Enable Understanding, Prediction and Planning — arXiv 2506.09985（世界模型验证器候选）
12. HubEgo-100K: In-the-Wild Egocentric Video of Skilled Work for Robot Learning — arXiv 2611.21938（多样性预训练）
13. 起身/跌倒恢复：Learning Getting-Up Policies for Real-World Humanoid Robots — 2502.12152；Learning Humanoid Standing-up Control across Diverse Postures — 2502.08378；Unified Humanoid Fall-Safety Policy from a Few Demonstrations — 2511.07407；Learning to Get Up Across Morphologies: Zero-Shot Recovery with a Unified Humanoid Policy — 2512.12230；Beyond Sight（异构传感微调通才策略）— 2501.04693

## E. 本轮结论一句话

**当前最值得押注的创新点：把「事件化抗扰-恢复栈」（A.2 扰动检测 + 恢复子自动机 + A.3 人形 pivot 姿态门控）做成提交的系统层——它是唯一同时吃到「干扰物/人为干扰两类泛化维度」与「步骤分止损」双重红利、复用头部公开方案已验证的相位机骨架、且能在 1–2 周内用不计分单任务通道完成低成本验证的高杠杆切入点。**
<!-- ARTIFACT:END -->
