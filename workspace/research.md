# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL29 参赛创新研究(灵感循环 R29 · 平衡控制 / 机器人操作系统 / 商业模式)· session v3 · 第 29 轮

**本轮随机灵感词**:平衡控制、机器人操作系统、商业模式
**上一轮基础**:UB-V3-RL28(灵感词:状态机/商业模式/研究空白)。事实库 F1–F225、痛点 P-1~P-92、清单 I-1~I-64(52 项活跃、P0 19/P1 31/P2 2、冻结 2)、假设 A1–A88、协议 E0–E90、风险登记簿全部继承;本轮只做「增量核实→四镜头挖掘→词汇交叉→深化/修剪」,不推倒重来。

**UniBot 指认**:维持宇树科技 UniBot 世界挑战赛(unibot.unitree.com;GitHub unitreerobotics/unibot_submission;HF unitreerobotics 数据集群)三源互证。本轮复核(2026-12-10):①榜单页首次出现 8 条「Ranking · Live」,但仍是 teaser——遮罩「排行榜即将公开」,HTML 注释自述「real, randomly-generated leaderboard … blurred」,详情页视频为占位,`leaderboard_data.json` 的 `specialist` 为空;②飞书规则册经 r.jina.ai 首次读到正文:32 任务、单模型全任务、每任务 10 次=5 类泛化×2、单次 180 秒、按总平均成功率排序(同分看总平均步骤分,再同分早提交者优先)、模型类型不限、自部署远程 API;③runs.html 仍 Coming Soon,`runs_data.json` 404;④GitHub 最后 commit 仍 2026-08-21;⑤HF 406 数据集/161 WBT 维持,最新上传至 12-10 19:44;⑥挑战数据 `action.pivot` 7 维、`lower_body` 15 维,演示 pivot 近乎静止(F230/F231)。

**本轮新增判断(核心)**:R28 建立「RSM 寄存器状态机 + PEV 组合经济」;本轮三个灵感词共同指向**模型之上的运行时系统层**——头部方案全是模型中心的 VLA/WAM,真正的剩余空间在「姿势/平衡 × 运行时契约 × 成功优先经济学」。四个洞察:

1. **头部方案解剖:差距主要来自「通才协议」而非操作能力**。teaser 的 8 个家庭(MolmoAct2/WALL-OSS-0.5/DreamZero/Spirit-v1.5/DM0/π0.5/GigaBrain/GR00T)都是模型中心路线;外部 RoboChallenge Table30 给出真实锚:DM0 专家 62.0%→通才 37.3%,π0.5 42.7%→17.7%,GigaBrain-0.1 51.7%,Spirit-v1.5 51.0%,wall-oss-v0.1 35.3%。**通才协议几乎腰斩成功率**;UniBot 再叠加人形 G1、5 类泛化(含人为干扰)、单模型 32 任务、180 秒——榜首 <30% 与「通才+人形+泛化」难度一致,不能简单归因于模型弱。(teaser 的具体排名/分数仍是合成,F227/F228;只把模型名与任务名当信号。)
2. **平衡控制的正确落点是「姿势调节器」,不是学习式全身平衡**。G1 的 `action.pivot`/`lower_body` 是免费自由度,但演示几乎不动:height≈0.737–0.740(std 0.0025–0.0094)、pivot_4=0.15 恒定、vx=vy≈0、pivot_3=pivot_5=0(F231);示例策略对 pivot 直接置零,零 stub 在人形上不安全。FAME 证明外力平衡可用关节力矩反推实现(F233),但我们的 API 无 torque/force;MPC 倚靠延伸(F232)属于 L1 宿主控制。**合法且便宜的做法**:演示分位数中性姿势先验+有界 lean/height 模式+稳定性监测+中性回退(I-65 SPG),只改 pivot/lower_body,不改手臂动作,权重零更新。
3. **机器人操作系统的正确落点是「策略 OS 编译器」,不是字面 ROS 2**。头部模型暴露了系统层弱点:MolmoAct2 一次规划 10–30 步、批次内不重规划、对障碍/突变无反应,且只在 SO-100/YAM/Franka 开箱可用,人形需额外训练(F240);DreamZero 7Hz、14B(F239);Spirit-v1.5 chunk 60(F241)。UniBot 的 180 秒/远程 API/5 泛化轴把「延迟-反应性-成功率」变成硬约束。**CAC(契约感知编译器)**把提交契约的三个旋钮(`obs_delta_indices`/`image_resize`/`action_chunk_size`)按 RSM 相位编译:运输段大 chunk,接触/放置/人为干扰段小 chunk;deadline 风险时降级;这是不改权重的「系统级反应性」。
4. **商业模式的正确翻译是「成功优先、步骤分只做平分、算力自付」**。规则明确:按总平均成功率排序,同分才看总平均步骤分,再同分早提交优先(F226)。因此目标函数是 **P(success)/GPU·天**,步骤分只是 tie-break;把预算押在步骤分上是负 EV。teaser 榜单又是合成数据(F227/F228),用它校准=把噪声当市场信号(P-95)。**TCE(双币种经济学)**:GPU·天 + ms/chunk 两种成本,成功优先 EV,步骤分仅在同分时加权,早提交价值单列,teaser 校准罚项——这是 R28 PEV 的修正版。

统一主题:**POS-H——Posture-OS × Step/Compute Economics(姿势操作系统 × 成功/算力经济学)**。一句话:R28 管「任务状态里存什么」;R29 管「人形身体怎么站、运行时怎么按时、预算按什么币种花」。**关系**:I-65 SPG 接 I-64 RSM 的相位(approach/transfer 允许 lean,place/release 回中性),接 I-60 事件(不稳定/超时风险),接 I-62 审计(C13 姿势安全/C14 截止契约),接 I-44 R-Grid(episode 状态+看门狗);CAC 是 R-Grid 的编译期配置器;TCE 是 PEV 的成功优先升级。主押注**维持 I-60 ETS**;新增 **I-65 SPG(P1)**;方法 2/3 不占清单计数。

**重大更新(R29 外部核查,检索日期 2026-12-10,来源见产物区 F226–F242)**:
①规则册正文首次可读:32 任务/单模型/10 次=5 泛化×2/180 秒/成功率优先、步骤分平分、早提交优先(F226)。
②榜单首次有 8 条,但为 teaser:遮罩+HTML 注释+占位视频+`specialist` 空;`leaderboard_data.json` 每模型 step/success 比恒定(±1e-4),跨模型逐任务相关均值 0.098(F227/F228)。
③外部真实锚:RoboChallenge Table30 专家 vs 通才:DM0 62.0/37.3、π0.5 42.7/17.7、GigaBrain-0.1 51.7、Spirit-v1.5 51.0、wall-oss-v0.1 35.3(F238/F242)。
④头部方案细节:MolmoAct2 180/790ms、37×、720h YAM、批次 10–30 步开环、人形需再训(F240);WALL-OSS-0.5 4B/20+本体/1M+轨迹(F237);DreamZero 14B/7Hz(F239);Spirit-v1.5 Qwen3-VL-4B+DiT/5.4B/chunk 60(F241);DM0 2B/三阶段(F238)。
⑤挑战数据 pivot:7 维,演示 height≈0.739、pivot_4=0.15、vx=vy≈0,近静止(F230/F231);无 torque/force。
⑥运行时证据族:ANCHOR(F234)、VLA-HIL/vla-hip(F235)、RONDO/Ripple/fleet/staleness(F236),支持 deadline-aware/contract-aware。
⑦平衡证据:FAME 力矩反推平衡(F233)、MPC 倚靠延伸 50cm/89%(F232)——但均非本 API 可直接用,只作方向背书。

**轮次编号说明**:任务模板写「第 1 轮」,状态文件已有 R1–R28;本轮记 **R29**。

## 0. 本轮方法

1. **增量核实**:官网四页(challenges/leaderboard/runs/details)+`leaderboard_data.json`+飞书中英规则册(r.jina.ai 首次穿透)+GitHub API+HF 数据集 info/stats+arXiv/技术报告+RoboChallenge 真实榜单+MolmoAct2 官博;全部带来源与检索日期(F226–F242)。
2. **四镜头挖掘(IM-4)**:痛点(P-93 下半身自由度闲置/P-94 运行时截止未定价/P-95 teaser 假校准)×免费资产(API 自带 pivot/lower_body;演示分位数=中性姿势;180 秒=deadline;metadata 三旋钮;专家→通才落差=外部先验)×接口(`action.pivot` 7 维/`lower_body` 15 维/`obs_delta_indices`/`image_resize`/`action_chunk_size`/`reset`)×证据(MolmoAct2 批次开环/人形缺口;FAME/MPC;RONDO/Ripple/VLA-HIL;RoboChallenge 通才腰斩)。四镜头全过:I-65 SPG;只过一两道被弃:字面 ROS 2、FAME 式力矩反推、学习式全身平衡/主动 bracing、ANCHOR 式 LLM executive、桌面任务全基底导航、更大 VLA、单任务微调、步骤分过度优化、teaser 校准。
3. **词汇交叉**:
   - **平衡控制**:保留「演示分位数中性姿势+有界 lean/height+稳定性监测+中性回退(I-65 SPG)」;弃用「FAME 力矩反推(无 torque/force)」「学习式全身平衡恢复/MPC 主动支撑(L1 宿主控制)」「全基底导航(桌面任务无关)」。理由:F231/F232/F233。
   - **机器人操作系统**:保留「CAC 契约感知编译器(obs 堆叠/resize/chunk 按相位与 deadline 编译)+R-Grid 看门狗+ETS 事件调度」;弃用「字面 ROS 2 本体」「ANCHOR 式 LLM executive(延迟+规则风险)」。理由:F234–F241。
   - **商业模式**:保留「TCE 双币种经济学(成功优先/步骤分平分/GPU·天+ms/chunk/早提交价值/teaser 罚项)」;弃用「步骤分过度优化」「买算力堆更大模型」「单任务微调」「用 teaser 排名校准」。理由:F226–F228/F242。
   - **三词共振**:平衡控制给出「身体驱动」,机器人操作系统给出「运行时调度」,商业模式给出「目标函数」——三者都是推理时、单模型、L0、可单开关;合成 POS-H = I-65 SPG + CAC + TCE。
4. **深化**:新增 **I-65 SPG(P1)**;方法 2 **CAC**、方法 3 **TCE**(不占计数);I-60 事件源+2(不稳定/截止风险);I-62 CIA 增 C13(姿势安全)/C14(截止契约);I-44 R-Grid episode 状态增 posture/deadline 槽位;I-64 RSM 相位 token 软门控姿势/算力;I-49 报告增「头部方案解剖+teaser 警示+TCE」。活跃 52→**53**(P0 19,P1 32,P2 2;冻结 2 维持)。
5. **修剪**:维持 R26–R28 全部弃用;新增弃用:**字面 ROS 2、FAME 式力矩反推平衡、学习式全身平衡恢复/MPC 主动支撑、ANCHOR 式 LLM executive、桌面任务全基底导航、更大 VLA/新基座、单任务微调、步骤分过度优化、teaser 榜单校准**;冻结 I-22/I-27 维持。

## 1. 榜单头部方案解剖(回答「榜首为何 <30%」)

> 先给结论:可见榜单的**分数是合成 teaser**,但**模型家庭、任务名、以及外部 RoboChallenge 的真实结果**可用。把三者分开看,<30% 不是「模型不会操作」,而是「通才协议+人形+5 泛化+180 秒」四重难度的乘积;头部方案的系统层空白才是我们的机会。

| teaser 名次/分数 | 真实路线与外部锚 | 强项 | 在 UniBot 的结构性瓶颈 |
|---|---|---|---|
| 1 MolmoAct2 29.7/39.0 | VLM(Molmo 2-ER)+flow-matching action expert+KV bridge;180ms/动作,自适应深度 790ms,较前代 37×;720h bimanual YAM;Franka 零样本 87.1%;RoboEval 0.443 | 开放、推理强、零样本操作强、推理快 | **批次 10–30 步开环**,批次内不重规划,障碍/人为干扰无法中途修正;只在 SO-100/YAM/Franka 开箱可用,**人形需再训**;无全身/平衡层(F240) |
| 2 WALL-OSS-0.5 28.5/38.9 | 4B 开放 VLA(3B VLM+动作组件);20+ 本体、每 epoch 100 万+轨迹;离散动作+多模态+flow matching 梯度桥共训;明确以「预训练即可执行」为目标(F237) | 跨本体预训练、开放、零样本可执行性 | 4B 推理成本;无测试时自适应;G1 桌面分布缺口;无姿势/安全/截止层 |
| 3 DreamZero 27.9/37.9 | 14B World Action Model,视频扩散骨干联合预测未来世界+动作;7Hz 闭环;38× 加速;2× 泛化;跨本体 10–20 分钟视频/30 分钟 play data(F239) | 世界模型泛化、跨本体、未来预测 | 14B 服务成本;7Hz 对人为干扰/接触精度偏慢;世界模型幻觉;无力/触觉;无运行时降级 |
| 4 Spirit-v1.5 25.9/34.4 | Qwen3-VL-4B+DiT 动作头,5.4B,chunk 60;多样+干净数据;RoboChallenge Table30 51.0% 专家(F241/F242) | 数据多样性、开源、真机强 | 专家→通才落差;chunk 60 开环;无全身/平衡;无人为干扰恢复 |
| 5 DM0 23.5/31.7 | 2B 具身原生 VLA,预训练/中训/后训三阶段,flow-matching 动作专家,动作梯度不回传 VLM;RoboChallenge 专家 62.0%、通才 37.3%(F238/F242) | 专家操作 SOTA、数据效率、真机强 | **通才几乎腰斩**;统一导航+操作偏重;无运行时安全;无人形下半身 |
| 6 π0.5 22.8/30.6 | 通用 VLA 基线;RoboChallenge 专家 42.7%、通才 17.7%(F242) | 通用、开源生态 | 通才落差最大;无人形下半身;无人为干扰处理 |
| 7 GigaBrain 22.6/29.5 | 世界模型生成数据(视频/real2real/人体/视角/sim2real)+RGBD+具身 CoT;GigaBrain-0.1 专家 51.7%;0.5M* 世界模型 RL(F242) | 数据放大、空间推理、泛化 | 数据生成成本;sim2real gap;无运行时/姿势层 |
| 8 GR00T 20.5/28.1 | NVIDIA 人形基础模型家族(N1.5);teaser 仅家庭名,本轮未新增核实数字 | 人形本体、生态 | 算力/适配成本;无显式运行时 OS;单模型 32 任务泛化待证 |

**共同瓶颈(按可攻击性排序)**:
1. **通才协议**:专家→通才腰斩(DM0 62.0→37.3;π0.5 42.7→17.7);UniBot 强制单模型 32 任务+10 次/任务+5 泛化,且规则不允许混合模型(F226)。这不是模型容量问题,而是**推理时任务状态/记忆/恢复**问题——R28 RSM/I-63 AOM 正对此。
2. **人形全身缺口**:8 个家庭几乎都是手臂中心;G1 的 pivot/lower_body 未被使用(F230/F231);零 stub 在接触/伸展时可能失稳。这是 I-65 SPG 的直接目标。
3. **运行时/反应性缺口**:MolmoAct2 批次开环(F240)、DreamZero 7Hz(F239)、Spirit chunk 60(F241);远程 API+180 秒使延迟成为失败模式。这是 CAC 的直接目标。
4. **接触精度缺口**:Ethernet/电池/注射器/拉链等亚厘米任务无力/触觉;头部方案无例外。R28 I-58/I-59 继续,不在本轮扩线。
5. **评测信号缺口**:teaser 合成(F227/F228),真实榜单未公开;用排名校准=过拟合噪声(P-95)。这是 TCE 的直接目标。

**对我们的含义**:不要在同一维度上比模型大小(14B/4B/2B);把预算押在**推理时泛化**——SPG(身体)、CAC(按时)、RSM/AOM(任务状态/记忆)。这四项都是 L0、单模型、可关断,且与头部方案正交;头部越强,系统层的边际收益越便宜。

## 2. 新增痛点(P-93~P-95,接 R28 的 P-1~P-92)

| 痛点 | 依据 | 刻画 |
|---|---|---|
| **P-93 下半身自由度闲置:演示 pivot 近静止,示例策略置零,人形优势未兑现** | F230/F231:action.pivot 7 维、lower_body 15 维;height≈0.739、pivot_4=0.15 恒定、vx=vy≈0;示例 ACTION_CHUNK_SIZE=8 且 pivot 零 stub;F232/F233 证明 lean/平衡可扩展工作空间 | 位置/高度/人为干扰三轴暴露时,固定站姿把可达范围与稳定性锁死;零 stub 在伸展/接触时可能触发低层保护或失稳。需要:①演示分位数中性姿势;②有界 lean/height 模式;③稳定性监测+中性回退;④只改 pivot/lower_body,不改手臂。 |
| **P-94 运行时截止未定价:180 秒/远程 API/批次开环,无降级路径** | F226:单次 180 秒、超时记失败;F240:MolmoAct2 批次 10–30 步开环;F239 7Hz;F241 chunk 60;F234–F236 运行时证据族 | 延迟不是「慢一点」,而是「直接失败」;批次内遇到人为干扰无法重规划;metadata 三旋钮(obs 堆叠/resize/chunk)未被系统利用。需要:①按相位编译 chunk;②deadline 风险降级;③p95/超时率纳入验收;④中性动作回退。 |
| **P-95 teaser 假校准:合成榜单+步骤分冗余,诱导错误资源分配** | F227:遮罩+注释+占位视频;F228:每模型 step/success 比恒定(±1e-4)、跨模型逐任务相关 0.098、specialist 空;F226:成功率优先、步骤分只平分 | 用 teaser 排名调参=拟合随机数;把步骤分当主目标=负 EV;把「专家 62%」误读为「UniBot 也能 62%」=忽略通才协议。需要:①teaser 罚项;②成功优先 EV;③外部 RoboChallenge 只作难度先验,不作分数校准;④早提交价值单列。 |

## 3. 灵感词交叉(保留/弃用与理由)

- **平衡控制**:保留 I-65 SPG(中性姿势先验+有界 lean/height+稳定性监测+中性回退;只改 pivot/lower_body)。弃用 FAME 式力矩反推(API 无 torque/force)、学习式全身平衡恢复/MPC 主动支撑(L1 宿主控制)、全基底导航(桌面任务无关)。理由:F231–F233;P-93。
- **机器人操作系统**:保留 CAC 契约感知编译器(obs 堆叠/resize/chunk 按相位+deadline 编译)+R-Grid 看门狗+ETS 事件调度;弃用字面 ROS 2、ANCHOR 式 LLM executive(延迟+规则风险)。理由:F234–F241;P-94。
- **商业模式**:保留 TCE(成功优先/步骤分平分/GPU·天+ms/chunk/早提交价值/teaser 罚项);弃用步骤分过度优化、更大 VLA、单任务微调、teaser 校准。理由:F226–F228/F242;P-95。
- **三词共振**:平衡=身体驱动,OS=运行时调度,商业=目标函数;三者都是推理时、单模型、L0、可单开关 → POS-H = I-65 SPG + CAC + TCE;主押注仍是 I-60 ETS,新品只做 P1。

## 4. 新增假设(A89–A91,接 R28 的 A1–A88)

| 假设 | 内容 | 置信 | 闸门 | 失败退路 |
|---|---|---|---|---|
| **A89** | I-65 SPG:在位置/高度/人为干扰三轴 held-out 回放上成功率 +≥3pp;零摔倒;其余轴回归 ≤1pp;<1ms/chunk;p95 CV 不升 | 中(F231 分位数+F232/F233 方向背书;但 pivot 语义/评测端接受度未知) | E91 | 退「仅中性姿势(不主动 lean)」→再退「仅 pivot 限幅/零 stub 保护」→整层关断 |
| **A90** | CAC:phase-aware chunk+deadline 降级使 p95 延迟 −≥20%、超时率 −≥30%、成功率 +≥2pp;默认配置精度损失 ≤1pp | 中高(metadata 契约+运行时证据族;本地网络方差是主噪声) | E92 | 退「固定 chunk+仅 obs 堆叠/resize 优化」→再退「默认配置+只声明观测偏移」 |
| **A91** | TCE:成功优先 EV 使未来 4 周 pp/GPU·天 较 R28 PEV +≥25%;步骤分只在同分时加权;teaser 罚项使校准误差收缩 | 中(规则已验证;EV 估计自证偏差) | E93 | 退回「PEV+成功率权重」;TCE 降级为登记工具 |

> 继承:A1–A88 按 R28 闸门继续;R29 只叠加 A89–A91。

## 5. 下轮计划(E91–E94 新增,E86–E90 继续在飞;全部本地/离线/合成,不占真机)

1. **E91 I-65 SPG 离线审计(0.4 GPU·天)**:G1_Dex1 32 任务回放(F230/F231):①演示 pivot 分位数→中性姿势(h*、pivot_4*、vx/vy=0);②有界模式库(lean 左/右/前、height 低/高,边界取演示 q01/q99);③稳定性代理(基座/腰/EE 运动学的支撑多边形+CoM 代理+速度/加速度);④回放中模拟位置/高度/人为干扰轴,测可达范围、稳定性裕度、摔倒风险;⑤消融:无姿势/仅中性/中性+有界 lean/硬 vs 软相位门控;⑥与 I-64 RSM 相位联调(approach/transfer 允许 lean,place/release 回中性)。
2. **E92 CAC 契约/延迟基准(0.3 GPU·天)**:仪器化 `obs_delta_indices`/`image_resize`/`action_chunk_size`;网格/贝叶斯搜索 latency-success Pareto;phase-aware chunk(运输大/接触小);模拟网络抖动+180 秒 deadline;消融默认 vs CAC vs 仅降级;产出 top-3 配置与降级阶梯。
3. **E93 TCE 账本(0 GPU·天)**:全 53 项按成功优先 EV 排序;双币种成本 GPU·天+ms/chunk;步骤分仅同分加权;早提交价值单列;teaser 罚项;4 周预测-实测校准;产出 top-10 执行队列。
4. **E94 头部方案解剖矩阵(0 GPU·天)**:把 F236–F242 的 8 家庭×5 瓶颈(通才/人形/运行时/接触/评测)做成矩阵;标注每个瓶颈对应的 R29 组件与证据强度;作为 I-49 报告与下轮选题的输入。
5. **E82 扩展**:规则册精读清单追加「运行时姿势层/编译层是否属『单一模型』允许范围」「action.pivot/lower_body 的评测端语义与安全边界」「180 秒 deadline 的计时起点/网络抖动容忍」;与 R27/R28 清单合并一次读完。
6. **继承**:E86(I-63 AOM)、E87(HIL-T)、E88(I-64 RSM)、E89(WBT 迁移)、E90(PEV)继续;E83–E85、E78–E81 继续。
7. **资源**:E91–E93 合计 **0.7 GPU·天**;I-65 全量放大在 E91+E82 双门之后;CAC 全量在 E92+E82 双门之后。

## 6. 本轮最大风险

**一句话**:①`action.pivot` 语义/评测端接受度未知,主动 lean 可能被判无效或触发低层保护;②无力/触觉下稳定性代理可能误判,主动 lean 反而降低精度;③CAC 的小 chunk 增加调用次数,可能抵消延迟收益;④TCE 的 EV 估计自证偏差+teaser 噪声残留。**可观测前兆**:E91 三轴增益 ≤1pp 或其余轴回归 >1pp;稳定性代理与真实摔倒不一致 >20%;E92 p95 未降或成功率掉 >1pp;E93 4 周 pp/GPU·天 <+25%。**退路链**:SPG 退「仅中性姿势」→「仅 pivot 限幅/零 stub 保护」→整层关断;CAC 退「固定 chunk+观测优化」→默认配置;TCE 退「PEV+成功率权重」→登记工具。所有新增单开关,主栈回 R28 原样。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
## 0. 阅读说明(事实分层与轮次)

- **外部事实**:F1–F225 继承 R1–R28;本轮新增 **F226–F242(检索日期 2026-12-10)**:
  - **F226 规则册正文首次可读(中英双版)**:https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh(中文)、https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh(English),经 `r.jina.ai` 穿透。关键条款:①32 个桌面任务,抓取/放置/双手协作三维;②仅设**多任务通才模型赛道**,必须**同一模型完成全部 32 任务,不得混合多个模型**;模型类型不限(World Model/VLA 均可);③每任务 **10 次独立运行=5 类泛化×2**(位置/干扰物/桌面背景/未见物品/人为干扰);④单次真机执行**最大 180 秒,超时记失败**;⑤实时榜单按 **32 任务总平均成功率**排序,同分看**总平均步骤分**,再同分**早提交者优先**;⑥选手**自部署**、官方仅远程 API 调用、算力自付;⑦单任务测试通道不计分。注:r.jina.ai 只渲染到第 2.1 节,后续章节被飞书懒加载截断;已读部分足以核实排序/次数/时限/单模型四条硬规则。
  - **F227 榜单首次出现 8 条,但仍为 teaser**:https://unibot.unitree.com/leaderboard.html ——「Ranking · Live」8 条:MolmoAct2/DexHacker 29.7%/39.0;WALLOSS/Generalist Robotics 28.5/38.9;DreamZero/World Model Lab 27.9/37.9;Spirit/VLAGO 25.9/34.4;DM/Embodied AI Institute 23.5/31.7;PI/RoboReasoner 22.8/30.6;GigaBrain/xembody 22.6/29.5;GR00T/Humanoid Dynamics 20.5/28.1。但页面仍保留「排行榜即将公开」遮罩,HTML 注释自述「The real, randomly-generated leaderboard is rendered here purely to sit (blurred) behind the '排行榜即将公开' overlay.」;`details.html?model=…&user=…` 的 8 个详情页视频全为「测试视频占位」;`runs.html` 仍 Coming Soon。**结论:名次/分数为合成 teaser,模型名/任务名可作叙事信号,不可作校准。**
  - **F228 `leaderboard_data.json` 机读坐实合成**:https://unibot.unitree.com/leaderboard_data.json(Published 2026-10-08)——`generated_from: "gen_leaderboard.py"`;32 tasks、8 models、`specialist: []`;每模型逐任务 `step_score/success_rate` 比值恒定(MolmoAct2 1.3131±0.00011、WALL-OSS-0.5 1.3649±0.00010、DreamZero 1.3584±0.00008、Spirit 1.3281±0.00013、DM0 1.3489±0.00013、π0.5 1.3421±0.00014、GigaBrain 1.3053±0.00011、GR00T 1.3707±0.00019),说明步骤分只是成功率的线性缩放,无任务效率信息;8 模型两两逐任务成功率相关均值 **0.098**(中位 0.109,绝对值均值 0.140),接近独立随机;每任务「第一名」计数 8/7/6/5/2/2/1/1,与总排名单调但逐任务无结构。32 个官方任务名: Hang the Cup, Fruit Basket Collection, Pack the Doll, Fruit Sorting, Disconnect Ethernet, Color Arrangement, Place Photo Frames, Organize Bookshelf, Toolbox Storage, Plug Charger, Pick Out Battery, Unlock, Arrange Test Tubes, Open Pill Bottle, Organize Tools, Fold Towel, Organize Stationery, Pack Bag, Zip Up, Paper Cup Stacking, Clear Plates, Spell robot, Store Racket, Conveyor Food Sorting, Stack Cups, Plug In Ethernet, Stack Bowls, Store Earphones, Pack Phone, Remove Pinned Note, Organize Pencil Case, Syringe Water Transfer。与 HF dataset 名存在映射差:PourOutMedicine→Open Pill Bottle、ArrangePlates→Clear Plates、StorePaddle→Store Racket、StoreCups→Stack Cups。
  - **F229 运行记录/详情/GitHub 复核**:https://unibot.unitree.com/runs.html 仍「Coming Soon」;`runs_data.json` 404;`details.html` 有页面壳但视频占位;GitHub https://api.github.com/repos/unitreerobotics/unibot_submission 最后 commit 仍 `edd0a1c9`(2026-08-21),pushed_at `2026-08-21T14:23:53Z`,7 stars/6 forks;仓库树未变(README、example/、policy/web_policy.py)。
  - **F230 挑战数据特征(以 G1_Dex1_FruitCollection 为例)**:https://huggingface.co/datasets/unitreerobotics/G1_Dex1_FruitCollection ——1050 episodes/340,701 frames/30fps;4 相机(head_stereo_left/right、wrist_left/right,480×640 AV1);`action.pivot` 7 维、`action.base_command` 4 维、`action.lower_body` 15 维、`observation.state.lower_body` 15 维(左右腿各 6 + waist yaw/roll/pitch)、`action.arms`/`action.grippers`/EE poses/`state_torso`/`state_d435`/`waist_state_joint`;**无 torque/force 观测**。
  - **F231 演示 pivot 近静止(6 任务抽查)**:FruitCollection、StackBowls、PourOutMedicine、HangCup、ArrangePlates、ZipUp 的 `action.pivot` 统计:vx≈0、vy≈0、angle_z≈0(std 0.002–0.012);pivot_3=0;pivot_4=0.15 恒定;pivot_5=0;height≈0.737–0.740(std 0.0025–0.0094);FruitCollection 最低 0.659 但 <1% 帧,q01/q99≈0.739。**演示未主动使用基底/身高自由度;主动 lean/height 是未开发 DOF。**
  - **F232 倚靠延伸**:https://arxiv.org/abs/2611.19100(2026-11-14)Leaning Over to Reach Far-Away Objects——whole-body sampling MPC,支撑/倚靠环境,H1-2,34Hz 笔记本,工作空间延伸约 50cm,reach 成功率 89%,可维持负载姿势 >4 分钟。**属于 L1 宿主控制,非本 API 可直接用;作方向背书。**
  - **F233 FAME 外力平衡**:https://arxiv.org/abs/2603.08961(2026-03-09)——force-adaptive RL,外力下保持平衡;上半身构型+双手交互力潜变量;力由关节力矩/状态逆动力学重建,无需腕部 F/T。**本 API 无 torque/force,不能直接复刻;作「平衡可学」背书。**
  - **F234 ANCHOR 运行时执行器**:https://arxiv.org/abs/2612.02981(2026-12-02)——面向零样本 VLN/移动操作的 executive runtime harness。**LLM executive 有延迟/规则风险,弃用;作「运行时层」趋势背书。**
  - **F235 VLA 硬件在环/实时推理**:https://arxiv.org/abs/2612.13613(2026-12-08)VLA-HIL 嵌入式平台硬件感知闭环评测;https://arxiv.org/abs/2612.13120(2026-12-08)vla-hip AMD APU 实时推理。**支持 deadline/平台感知的评测与降级。**
  - **F236 服务/调度证据族**:https://arxiv.org/abs/2612.00673(2026-12-01)RONDO 多租户 flow-VLA 分段连续批处理;https://arxiv.org/abs/2611.01067(2026-10-31)Ripple deadline-aware CPU-GPU sharing;https://arxiv.org/abs/2611.01404(2026-11-01)Serving Agentic Robot Fleets(KV-cache thrashing/admission control);https://arxiv.org/abs/2611.26858(2026-11-19)Staleness Deadlines for Motion Plans。**共同指向:延迟/截止/批处理必须在运行时层显式定价。**
  - **F237 WALL-OSS-0.5**:https://arxiv.org/abs/2605.30877(2026-05-29)——4B 开放 VLA(3B VLM+动作组件);20+ 本体、每 epoch 100 万+轨迹;离散动作+多模态+flow matching 梯度桥共训;明确以「预训练即可执行」为目标,而非只提供下游初始化。
  - **F238 DM0**:https://arxiv.org/abs/2602.14974(2026-02-16)——2B 具身原生 VLA;预训练/中训/后训三阶段;flow-matching 动作专家;动作梯度不回传 VLM 以保通用表征;RoboChallenge Table30 专家 62.0%、通才 37.3%(F242 复核)。
  - **F239 DreamZero**:https://arxiv.org/abs/2602.15922、https://dreamzero0.github.io/ ——14B World Action Model,视频扩散骨干联合预测未来世界+动作;实时闭环 7Hz;38× 加速;2× 泛化;跨本体 10–20 分钟视频/30 分钟 play data。
  - **F240 MolmoAct2**:https://allenai.org/blog/molmoact2(2026-05-05;5/28 代码+LeRobot 集成)——Molmo 2-ER(VLM)+flow-matching action expert+KV-cache bridge;单动作 180ms(基础)/790ms(自适应深度),较前代 37×;720h bimanual YAM;Franka 零样本 87.1%(15 trials/task);RoboEval 0.443;自述两大弱点:**一次规划 10–30 步、批次内不重规划**,以及**只在 SO-100/YAM/Franka 开箱可用,人形需额外训练**。
  - **F241 Spirit-v1.5**:https://github.com/Spirit-AI-Team/spirit-v1.5、https://spirit-ai.com/en/blog/spirit-v1-5 ——Qwen3-VL-4B+DiT 动作头,5.4B,chunk 60;多样+干净数据;A100 80GB;RoboChallenge Table30 51.0% 专家(F242)。
  - **F242 RoboChallenge Table30 外部真实锚**:https://robochallenge.ai/benchmark_detail、https://robochallenge.ai/leaderboard?selectBenchmark=table_30 ——30 任务、静态固定桌面机器人、22 模型;专家/通才:DM0 62.00/37.3、GigaBrain-0.1 51.67、Spirit-v1.5 51.00、π0.5 42.67/17.67、wall-oss-v0.1 35.33、π0 28.33;Era0 64.33(专家)。**通才协议几乎腰斩;这是 UniBot <30% 的最强外部解释,也证明「专家分数不能直接外推」。**
- **内部事实**:I-65 SPG 的姿势状态/中性先验/有界模式/稳定性代理/回退协议;CAC 的配置搜索/相位 chunk 图/降级阶梯;TCE 的双币种 EV 公式与 teaser 罚项。均为**内部构造**。**内部初判**:SPG/CAC 是确定性运行时层(权重零更新、只消费官方 obs+策略输出、单开关),与「单一模型」条款的兼容性承命题 75/76 的构造性论证,**最终以 E82 规则册人工精读为唯一裁定**;`action.pivot`/`lower_body` 的评测端语义未明,SPG 默认中性优先、主动 lean 仅在 E91 通过后开启。
- **工作假设更新**:①官方排序=成功率优先、步骤分平分、早提交优先(F226),故 TCE 以成功率为第一币种,R28 PEV 的步骤分权重下调;②teaser 指标不可校准(F227/F228),外部 RoboChallenge 只作难度先验(F242);③演示 pivot 近静止(F231),SPG 的中性先验用演示分位数;④通才协议是主瓶颈(F242),R28 RSM/I-63 AOM 与 R29 SPG/CAC 都是推理时泛化件;⑤所有新在线组件过 HIL-T 台账(R27 维持);⑥I-65 默认关断, E91+E82 双门后开。
- **轮次**:任务模板写「第 1 轮」,状态文件已有 R1–R28;本轮记 **R29**。
- **计数**:R28 活跃 52(P0 19/P1 31/P2 2);R29 新增 **I-65 SPG(P1)**;活跃 **53**(P0 19/P1 32/P2 2);冻结 **2**(I-22/I-27);无新增冻结;新增 9 条弃用方向(字面 ROS 2/FAME 力矩反推/学习式全身平衡/MPC 主动支撑/ANCHOR LLM executive/桌面全基底导航/更大 VLA/单任务微调/步骤分过度优化/teaser 校准)。
- **主线演进**:R17 最难 5 厘米→R18 CBF→R19 MPC→R20 VAST→R21 韧性→R22 能量经济→R23 接触智能→R24 C3-H→R25 TIC-H→R26 EHP-H→R27 SOL-H→R28 RSM-H→R29 **POS-H 姿势操作系统×成功/算力经济学**(第十三层)。全部正交叠加,单开关可回退。

## 1. 算法名称

**POS-H:Posture-OS × Step/Compute Economics(姿势操作系统 × 成功/算力经济学)**
- **I-65 SPG(Stability-Posture Governor,P1,本轮新增)**:确定性姿势/稳定调节器——中性姿势先验(演示分位数:height≈0.739、pivot_4=0.15、vx=vy=0)+有界 lean/height 模式(边界取演示 q01/q99)+稳定性代理(基座/腰/EE 运动学的支撑多边形+CoM 代理+速度/加速度)+中性回退;只改 `action.pivot`/`lower_body`,不改手臂动作;权重零更新;单开关。
- **方法 2 CAC(Contract-Aware Compiler,不占计数)**:契约感知编译器——把 `obs_delta_indices`/`image_resize`/`action_chunk_size` 按 RSM 相位与 deadline 编译成 latency-success Pareto 配置;运输段大 chunk,接触/放置/人为干扰段小 chunk;deadline 风险时按阶梯降级;产出 top-3 配置。
- **方法 3 TCE(Two-Currency Economics,不占计数)**:双币种经济学——成功优先 EV;GPU·天+ms/chunk 两种成本;步骤分仅在同分时加权;早提交价值单列;teaser 校准罚项;每周预测-实测校准。
- **升级项(不重复计数)**:I-60 ETS 事件源+2(不稳定/截止风险);I-62 CIA 扩为 C1–C14(+C13 姿势安全/+C14 截止契约);I-44 R-Grid episode 状态增 posture/deadline 槽位+看门狗;I-64 RSM 相位 token 软门控姿势/算力;I-49 报告增「头部方案解剖+teaser 警示+TCE」;I-56 TVS 上下文可选 posture token;I-63 AOM 记忆可存姿势结果(可选);I-57 RCRL 维持。
- **方法 0/1 维持**:IM-4 四镜头矩阵继续;PEV 升级为 TCE(方法 1→方法 3),不重复计数。
- **优先级说明**:P0 不变(I-60 ETS 主押注+EHP-H 全套);P1=I-63/I-64/I-65;L1 快权重与硬门控仍冻结(E82 为唯一放行口);I-65 默认关断,E91+E82 双门后开。

## 2. 核心思想(十二句)

1. **头部差距主要不是操作能力,而是通才协议**:RoboChallenge Table30 专家 62.0%(DM0)/51.0%(Spirit)/51.7%(GigaBrain-0.1),通才 DM0 37.3%、π0.5 17.7%——单模型跨任务几乎腰斩;UniBot 再叠加人形 G1+5 泛化+180 秒,<30% 与难度一致,不是模型不会抓放(F242)。
2. **teaser 分数不能当市场信号**:8 条榜单是合成(遮罩+注释+占位视频+`specialist` 空);step/success 比每模型恒定(±1e-4),跨模型逐任务相关 0.098;只把模型名/任务名当信号(F227/F228)。
3. **头部方案全是模型中心**:MolmoAct2(VLM+flow expert)、WALL-OSS-0.5(4B 开放 VLA)、DreamZero(14B WAM)、Spirit(Qwen3-VL+DiT)、DM0(2B 具身原生)、π0.5、GigaBrain(世界模型数据)、GR00T(NVIDIA 人形);没有一家把运行时 OS/姿势/截止做成一等公民(F236–F242)。
4. **MolmoAct2 的弱点就是系统层的入口**:一次规划 10–30 步、批次内不重规划、障碍/突变无法中途修正;只在 SO-100/YAM/Franka 开箱可用,人形需再训(F240)——这正好是 CAC(小 chunk/降级)+SPG(人形姿势)要补的洞。
5. **G1 下半身是免费自由度**:`action.pivot` 7 维+`lower_body` 15 维在 API 里,但演示几乎不动(height≈0.739、pivot_4=0.15、vx=vy≈0);示例策略 pivot 零 stub,人形上不安全(F230/F231)。
6. **平衡控制要「先验+有界+回退」,不是「学一个平衡策略」**:FAME 靠力矩反推(F233)、MPC 靠宿主支撑(F232),本 API 都没有;合法做法是用演示分位数定中性姿势,只在有界范围内 lean/height,稳定性代理越界即回中性(I-65 SPG)。
7. **SPG 只改身体,不改手**:手臂动作/夹爪/EE 轨迹原样保留,SPG 只合成 pivot/lower_body 的有界增量;这样与冻结 VLA 正交,失败半径小,单开关可关断。
8. **机器人 OS 的正确落点是「契约编译器」**:提交 metadata 的三个旋钮(obs 堆叠/resize/chunk)是官方给的合法接口;CAC 按 RSM 相位编译——运输大 chunk 省调用,接触/放置/干扰小 chunk 增反应;deadline 风险时降级(缩 N/缩 resize/回中性),把 180 秒超时从「失败」变成「可管理的预算」。
9. **商业模式是「成功优先、步骤分平分、算力自付」**:规则明确按成功率排序,同分才看步骤分,再同分早提交优先(F226);目标函数=P(success)/GPU·天,步骤分只在同分时值钱;把预算押在步骤分上是负 EV。
10. **TCE 把 R28 PEV 修正为双币种**:GPU·天+ms/chunk;成功优先 EV;步骤分仅同分加权;早提交价值单列;teaser 罚项;外部 RoboChallenge 只作难度先验,不作分数校准(P-95)。
11. **四层栈合体**:R28 RSM(任务状态)+R27 AOM(记忆)+R26 ETS(事件)+R29 SPG(姿势)+CAC(算力)+TCE(经济学);全部推理时、单模型、L0、可单开关;主押注仍是 I-60 ETS,新品只做 P1。
12. **修剪即聚焦**:字面 ROS 2、FAME 力矩反推、学习式全身平衡/MPC、ANCHOR LLM executive、全基底导航、更大 VLA、单任务微调、步骤分过度优化、teaser 校准——九条全部弃用,把 0.7 GPU·天集中在 SPG/CAC 两个可证伪的运行时件上。

## 3. 形式化定义

### 定义 22(I-65:稳定-姿势调节器 SPG)

**状态**:`s_t = (m_t, ξ_t, h_t, ρ_t)`——m_t∈M 姿势模式,ξ_t∈R^2 有界 lean(前后/左右),h_t∈R 身高偏移,ρ_t∈R 稳定性裕度。

**中性先验(演示分位数,零标注)**:`h* = median(height) ≈ 0.739`,`pivot_4* = 0.15`,`vx*=vy*=0`,`pivot_3*=pivot_5*=0`;边界 `h∈[0.736,0.742]`(演示 q01/q99 附近),`ξ∈[−ξ_max,ξ_max]`(ξ_max 初始保守取 0.02–0.05 rad,由 F232 的 50cm 延伸先验反推上限,再按 E91 收紧)。

**模式库**:`M = {neutral, lean_fwd, lean_back, lean_left, lean_right, height_low, height_high}`;每模式一个有界 pivot 增量模板 `δ_m∈R^7`,`‖δ_m‖∞≤δ_max`;默认 neutral(δ=0)。

**稳定性代理(无力/触觉)**:`ρ_t = min( margin_support(base_footprint, CoM_proxy), 1−v_base/v_max, 1−|a_base|/a_max )`;CoM_proxy 由 `observation.state.lower_body` 的腰/腿关节角+基座位姿近似(正运动学,非学习);支撑多边形由双足名义足迹+安全内缩。**ρ_t<ρ_min 或基座速度/加速度越界 → 立即回 neutral,并冻结 lean 一个窗口。**

**动作合成**:`pivot_t = pivot_neutral + δ_{m_t}`(仅 pivot/lower_body);**手臂/夹爪/EE 动作不改**;`m_t` 只在 RSM 相位∈{approach, transfer} 且 ρ_t>ρ_min 时允许非 neutral;phase∈{place, release, recover} 或 `conf_prev<θ_conf` 或人为干扰事件时强制 neutral。

**回退与开关**:`ρ_t<ρ_min` 或 `deadline_risk` 或 `rsm.violation` → neutral;连续回退>W_fail → 关闭 SPG(回 R28 栈);单开关 `spg.enabled`,默认关,E91+E82 双门后开。

### 定义 23(方法 2:CAC 契约感知编译器)

**配置**:`c = (Δ_obs, r_img, K_chunk, π_phase)`——`Δ_obs`=每键 `obs_delta_indices` 时间堆叠偏移;`r_img`=`image_resize`;`K_chunk`=`action_chunk_size`;`π_phase`=RSM 相位→chunk 大小的映射。

**目标**:`max_c P(success|c)` s.t. `p95_latency(c) ≤ L_max`,`timeout_rate(c) ≤ T_max`,`accuracy_drop(c) ≤ 1pp`;在 Pareto 前沿上取成功优先、成本次优。

**相位 chunk 图**:`π_phase`:approach/transfer→大 chunk(如 16–32,省调用);place/release/人为干扰→小 chunk(如 4–8,增反应);recover→中 chunk。**小 chunk 的调用次数增加由 TCE 的 ms/chunk 成本计价**,不假设「越小越好」。

**降级阶梯(deadline 风险时)**:`L0 默认 → L1 缩 resize(如 0.75×)→ L2 缩 N/候选 → L3 缩 chunk→ L4 保持上一 chunk+中性填充 → L5 中性回退`;每级有 p95 预算与成功率损失上界,由 E92 标定。

### 定义 24(方法 3:TCE 双币种经济学)

`EV_i = [ΔP(success)_i × P(gate)_i + λ_step × Δstep_i × 1[tie-break]] / [GPU·day_i + λ_ms × Δms/chunk_i + λ_time × time_to_submit_i] − penalty_teaser_i`

- `λ_step` 只在「成功率同分」时非零(规则 F226);`λ_ms` 把每次 chunk 的延迟折成 GPU·天等价;`λ_time` 给早提交价值(同分早提交优先);`penalty_teaser` 对任何用 teaser 排名/分数校准的实验扣分。
- 排序产出 top-10 执行队列;每周记录预测 vs 实测,校准 `ΔP(success)` 与 `P(gate)`。

### 定义 25(通才落差校准,外部先验)

`G = SR_specialist − SR_generalist`;RoboChallenge Table30 观测:DM0 `G=62.0−37.3=24.7pp`,π0.5 `G=42.7−17.7=25.0pp`。UniBot 的预期成功率先验取 `SR_UniBot ≈ SR_generalist − Δ_humanoid − Δ_5axes`(只作先验,不作分数校准;F242)。

### 定义 19-R29 扩展(I-62 CIA 新检查项)

- **C13 姿势安全**:lean/height 增量在演示 q01/q99 内;ρ_t 不低于 ρ_min;place/release/人为干扰强制 neutral;零摔倒;SPG 关断可回 R28 栈;动作只改 pivot/lower_body。
- **C14 截止契约**:p95 延迟 ≤ L_max;超时率 ≤ T_max;降级阶梯每级有成功率损失上界;CAC 配置与 metadata 声明一致;网络抖动压测通过;默认配置可回退。

**性质**:C13=人形安全必要条件(反例=主动 lean 导致失稳/精度下降);C14=180 秒生存条件(P-94);并入 E85 回归与 E91/E92 闸门。

## 4. 算法步骤

### 离线阶段(增量,接 R28 D16–D17)

```
D18 SPG 校准(0.2 GPU·天,E91):演示 pivot 分位数→中性姿势(h*, pivot_4*, vx/vy=0)
    →有界模式库(lean 前后左右/height 低高,边界 q01/q99)→稳定性代理标定(ρ_min)
    →回退/冻结规则→与 I-64 RSM 相位联调
D19 CAC 配置搜索(0.2 GPU·天,E92):仪器化 obs_delta_indices/image_resize/action_chunk_size
    →网格/贝叶斯→latency-success Pareto→phase chunk 图→降级阶梯 L0–L5→top-3 配置
D20 TCE 账本(0 GPU·天,E93):53 项→成功优先 EV→双币种成本→步骤分仅同分加权
    →早提交价值+teaser 罚项→top-10 队列→每周校准
```

### 在线阶段(每 chunk;接 R28 t28_step,升级为 t29_step——只在三处增行)

```
def t29_step(obs, srv):
    ... (S3D/BCP/CDS/RSM/AOM/ETS:R28 全部原样) ...

    # ---- I-65-新1:姿势更新(确定性,<0.5ms;默认关)----
    if spg.enabled:
        posture = spg.update(obs, srv.prev_chunk, srv.phi, srv.posture)
        if spg.unsafe(posture) or srv.phi in {place, release, recover}:
            posture = spg.neutral(); srv.spg_fallback += 1
        pivot = spg.compose(posture, srv.prev_chunk.pivot)   # 仅有界增量
    else:
        pivot = srv.prev_chunk.pivot                           # 原样

    # ---- CAC-新2:按相位/deadline 编译 chunk 与降级 ----
    K = cac.chunk_for_phase(srv.phi, posture.mode, srv.deadline_left)
    if cac.deadline_risk(srv): obs_cfg, N = cac.degrade(srv)  # L1–L5 阶梯

    # ---- I-64/RSM 相位 token(可选 posture token)----
    ctx = [language, coord_token(...), rsm.tokens(srv.phi, srv.reg)]
    if spg.enabled and conf_prev < θ_conf: ctx += [spg.token(posture)]

    cands = cot.sample_n(obs, ctx, N=N)
    S = [lik(c) + β·llr(c) + γ·Q̂(c) for c in cands]
    chunk = cands[argmax(S)]; conf = top2_gap(S)
    ... (BCP 投影/I-58 填充(v_min)/SHD/E3H/R-Grid 全部原样) ...
    chunk.pivot = pivot                                       # 只改下半身
    chunk = cac.truncate(chunk, K)                            # 相位 chunk
    return chunk
```

### 服务层(R-Grid 增量)

```
# 每 episode 状态扩:srv.posture={mode:neutral, ξ:0, h:0, ρ:1}, srv.deadline_left=180s,
#   srv.spg_fallback=0, srv.deadline_miss=0;reset 清零;SPG/CAC 单点开关(默认关)
# HIL-T 台账增列:spg_ms, posture_mode, rho_min, spg_fallback, deadline_miss, chunk_size,
#   p95_latency, degrade_level
# L1 快权重/硬门控:条件编译,默认关(E82 规则册人工精读为唯一放行口)
```

**叠加次序**:`S3D→BCP 相位/角色→I-64 谓词/寄存器→I-60 事件调度(事件源+2)→I-63 事件触发记忆写入→I-65 SPG 姿势合成(仅 pivot/lower_body)→CAC 相位 chunk/降级→I-56 N 候选(上下文=语言+coord+RSM token+可选 posture token+mem)→BCP 投影→I-58 保守填充(v_min)→CDS/SHD→EFE→下游控制链→R-Grid 端口(生命周期看门狗+恒定延迟+HIL-T 采样)`

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| SPG 姿势更新 | O(\|M\|×d),\|M\|=7,<0.3ms | v0 纯规则/正运动学,无神经网络;v1 稳定性分类器 <5M 仍 <0.5ms |
| SPG 动作合成 | O(7) | 仅 pivot/lower_body 有界增量 |
| CAC 在线查表 | O(1) | 相位→chunk 表+降级阶梯;搜索在离线 |
| CAC 小 chunk 代价 | 调用次数 × 1/K | 由 TCE 的 ms/chunk 计价;E92 测 p95,不假设单调 |
| TCE 账本 | 0 GPU·天 | 纯登记/校准 |
| E91–E93 | 0.7 GPU·天 | E91 0.4+E92 0.3+E93 0 |
| 总延迟增量预算 | SPG <0.5ms+CAC O(1);chunk 变化单独计价 | HIL-T 台账验证 p95/超时率 |

**实时性证书**:SPG 全确定性(正运动学+阈值),无新增学习前向进关键路径;CAC 只改配置与 chunk 长度,不增加模型前向;CAC 的小 chunk 可能增加调用频率,故以 p95/超时率为准,不以单次延迟为准;所有新增单开关。

## 6. 正确性论证(命题+论证+实测门)

- **命题 75(SPG 有界安全)**:若中性姿势在演示稳定流形内、lean/height 增量被演示 q01/q99 包住、稳定性代理 ρ_t 对失稳单调,则 SPG 的姿势状态保持在演示包络内;越界即回 neutral 使状态回到先验;手臂动作不改,失败半径限于下半身。**可证伪形式**:E91 三轴增益 ≤1pp、其余轴回归 >1pp、或稳定性代理与真实摔倒不一致 >20% → 命题不成立。**实测门 E91。**
- **命题 76(CAC deadline 占优)**:若每次调用延迟分布稳定、相位 chunk 图在接触段单调减小、降级阶梯每级成功率损失有界,则 phase-aware CAC 在 p95 延迟上随机占优固定 chunk,且成功率损失 ≤1pp;最优配置在 latency-success Pareto 前沿。**可证伪形式**:E92 p95 未降 ≥20% 或成功率掉 >1pp。**实测门 E92。**
- **命题 77(TCE 成功优先最优)**:在官方排序(成功率优先、步骤分平分、早提交优先)下,最大化 P(success)/成本是正确目标;步骤分过度优化是负 EV,除非成功率同分;teaser 校准是偏差而非信号。**可证伪形式**:E93 4 周 pp/GPU·天 <+25%。**实测门 E93。**
- **命题 78(通才落差先验)**:RoboChallenge Table30 的专家→通才落差 G≈25pp(DM0 24.7、π0.5 25.0)可作为 UniBot 难度先验;若 UniBot 的通用协议更强(人形+5 泛化+180 秒),则 `SR_UniBot ≤ SR_generalist`;因此不要把专家 62% 外推到 UniBot。**可证伪形式**:真实 UniBot 榜单公开后,若通才模型 >40% 且与 G 先验矛盾 → 先验失效。**实测门:真实榜单(当前不可得)。**
- **命题 72/73/74(R28,继承)**:RSM 寄存器自监督/soft conditioning/PEV 背包次优界不变;PEV 的步骤分权重由 TCE 下调,命题 74 的结论在成功优先目标下加强。

## 7. 实验设计(E91–E94 新增;E86–E90 与 E78–E85 继续在飞)

| 编号 | 实验 | 方法 | 判定门 |
|---|---|---|---|
| E91 | **I-65 SPG 离线审计(0.4 GPU·天)** | G1_Dex1 32 任务回放(F230/F231):演示 pivot 分位数→中性姿势;有界模式库;稳定性代理(支撑多边形+CoM 代理+速度/加速度);模拟位置/高度/人为干扰轴;消融无姿势/仅中性/中性+有界 lean/硬 vs 软相位门控;与 I-64 RSM 相位联调 | 三轴 held-out +≥3pp(A89);零摔倒;其余轴回归 ≤1pp;<0.5ms;p95 CV 不升;失败→仅中性→仅限幅/零 stub 保护→关断 |
| E92 | **CAC 契约/延迟基准(0.3 GPU·天)** | 仪器化 obs_delta_indices/image_resize/action_chunk_size;网格/贝叶斯搜索 latency-success Pareto;phase-aware chunk(运输大/接触小);模拟网络抖动+180s deadline;消融默认 vs CAC vs 仅降级;产出 top-3 配置+降级阶梯 | p95 −≥20%;超时率 −≥30%;成功率 +≥2pp(A90);精度损失 ≤1pp;失败→固定 chunk+观测优化→默认配置 |
| E93 | **TCE 账本(0 GPU·天)** | 53 项按成功优先 EV 排序;GPU·天+ms/chunk 双币种;步骤分仅同分加权;早提交价值+teaser 罚项;4 周预测-实测校准 | 4 周 pp/GPU·天 +≥25%(A91);校准误差收缩;失败→PEV+成功率权重→登记工具 |
| E94 | **头部方案解剖矩阵(0 GPU·天)** | F236–F242 的 8 家庭×5 瓶颈(通才/人形/运行时/接触/评测)矩阵;标注对应 R29 组件与证据强度;产出 I-49 报告节 | 至少识别 3 个系统层空白且每个有外部锚;矩阵进入下轮选题;无 GPU |
| E82 扩展 | 规则册人工精读(追加) | 追加条款:运行时姿势层/编译层是否属「单一模型」允许范围;action.pivot/lower_body 评测端语义与安全边界;180s 计时起点/网络抖动容忍;单任务测试通道是否可用于调参 | 输出 SPG/CAC 开/关判定;任何禁止表述→SPG 退离线/CAC 退默认配置 |
| 继承 | E86–E90/E78–E85 | I-63 AOM/I-64 RSM/PEV/HIL-T/WBT 迁移等继续 | 按原闸门;R29 不重复 |

> E91–E93 合计 **0.7 GPU·天**;E94/E93 零 GPU;与 R27/R28 在飞实验共享基建;I-65 全量放大在 E91+E82 双门之后;CAC 全量在 E92+E82 双门之后。

## 8. 风险登记簿 v29(增量,继承 R28)

| 风险 | 影响 | 缓解/退役 |
|---|---|---|
| **R-SPG-1 pivot 语义/评测端接受度未知** | 主动 lean 被判无效或触发低层保护 | 默认 neutral;有界小增量;E82 人工精读;单开关;零 stub 保护优先 |
| **R-SPG-2 无力/触觉下稳定性代理误判** | 主动 lean 反而失稳/降精度 | 保守 ρ_min;支撑多边形内缩;place/release/干扰强制 neutral;E91 离线审计;代理与真实摔倒不一致 >20% 即退 |
| **R-SPG-3 主动 lean 损害接触精度** | 插拔/拉链/注射器任务回归 | 仅 approach/transfer 允许;小边界;A/B;回归 >1pp 即退仅中性 |
| **R-CAC-1 契约/metadata 不一致** | 评测端拒收或行为异常 | 默认配置;metadata 校验;C14;E82;降级可回退 |
| **R-CAC-2 小 chunk 增加调用次数** | 延迟收益被抵消甚至更慢 | E92 测 p95/超时率;TCE 双币种计价;只在接触段缩小;Pareto 选型 |
| **R-TCE-1 EV 估计自证偏差** | 队列失真,错配资源 | 每周预测-实测校准;保守先验;失败退 PEV+成功率权重 |
| **R-TCE-2 teaser 噪声残留** | 误把合成排名当信号 | 显式罚项;外部 RoboChallenge 只作难度先验;E94 矩阵分离「模型名/任务名/分数」 |
| **R-HEAD-1 teaser 指标合成** | 头部解剖的数字若被当真会误导 | F227/F228 证据;只把模型名/任务名/外部 RoboChallenge 当真;真实榜单公开后重标定 |
| **R-RSM/R-AOM/R-ETS/R-CIA/R25(R26–R28 继承)** | 继承不变 | 继承不变;I-65/CAC 均整项可关断 |

## 9. 创新点清单(持续迭代)

### 9.1 全清单账本(计数契约,跨轮保留)

- **I-1~I-64**:R1–R28 明细继承;**I-65 本轮新增**;I-63/I-62/I-60/I-59/I-57/I-56/I-52/I-49/I-44 为升级/接线不重复计数;**方法 2 CAC / 方法 3 TCE** 为方法件,不占清单计数。
- **计数**:活跃 **53**(P0 19 / P1 32 / P2 2);冻结 **2**(I-22/I-27);新增弃用 9 条(字面 ROS 2、FAME 力矩反推、学习式全身平衡/MPC 主动支撑、ANCHOR LLM executive、桌面全基底导航、更大 VLA/新基座、单任务微调、步骤分过度优化、teaser 校准)。
- **已知项当前状态**(一行):I-65 SPG=中性先验+有界 lean/height+稳定性代理+中性回退+单开关;I-64 RSM=相位 token 软门控姿势/算力;CAC=三旋钮+相位 chunk 图+L0–L5 降级;TCE=成功优先双币种 EV;I-60 ETS=事件源+2(不稳定/截止风险);I-62 CIA=C1–C14;I-44 R-Grid=posture/deadline 槽位+看门狗;I-49 报告=头部解剖+teaser 警示+TCE;其余维持 R28 状态。

### 9.2 本轮明细(六字段:动机/与现有方案差异/技术可行性/所需资源/落地步骤/风险)

**I-65 SPG 稳定-姿势调节器(P1,本轮新增)**
- **动机**:P-93(G1 下半身自由度闲置;演示 pivot 近静止;零 stub 不安全;位置/高度/人为干扰三轴暴露);F231 给出中性先验,F232/F233 给出「lean/平衡可扩展工作空间」的方向背书;头部方案全是手臂中心,人形全身是公开空白(F240/F242)。
- **差异**:相对 FAME(F233:需力矩反推/力传感),SPG 只需官方 obs 的运动学+演示分位数,无 torque/force 依赖;相对 MPC 倚靠(F232:宿主控制/L1),SPG 是 L0 运行时层,权重零更新;相对 R28 RSM(任务状态),SPG 管身体姿势,二者按相位软耦合;相对「更大 VLA/人形再训」(F240 的弱点),SPG 是推理时适配,不碰权重;相对零 stub,SPG 给安全中性姿势+有界主动 lean。
- **可行性**:v0 纯规则/正运动学(先跑通);v1 稳定性分类器 <5M 可选;`action.pivot` 7 维/`lower_body` 15 维在 API 内;中性先验/边界全部来自 F230/F231 公开数据;与 I-64 相位、I-60 事件、I-44 状态槽共享基建;单开关。
- **资源**:E91 0.4 GPU·天;无新数据;E82 规则阅读 0 GPU;全量放大在双门后。
- **步骤**:D18 分位数校准→模式库→稳定性代理→回放审计(E91)→E82 裁定→默认关/双门后开→与 RSM/ETS 联调→HIL-T 压测。
- **风险**:R-SPG-1/2/3;退路链:仅中性→仅 pivot 限幅/零 stub 保护→整层关断(回 R28 栈)。

**方法 2:CAC 契约感知编译器(不占计数)**
- **动机**:P-94(180 秒/远程 API/批次开环;metadata 三旋钮未用;MolmoAct2 批次 10–30 步不重规划);F234–F236 运行时证据族。
- **差异**:相对通用 serving(RONDO/Ripple/fleet),CAC 用**提交契约**做编译(obs 偏移/resize/chunk),并按 RSM 相位与 deadline 降级;相对固定 chunk,接触段小 chunk 增反应、运输段大 chunk 省调用;相对「换更大模型」,CAC 零权重、零重训。
- **可行性**:纯配置搜索(网格/贝叶斯),不改模型;metadata 在我们手里;降级阶梯可离线标定;与 R-Grid/ETS 共享状态。
- **资源**:E92 0.3 GPU·天;无新数据。
- **步骤**:仪器化→搜索→Pareto→相位 chunk 图→L0–L5 降级→top-3→E82→默认配置/双门后开。
- **风险**:R-CAC-1/2;退路:固定 chunk+观测优化→默认配置。

**方法 3:TCE 双币种经济学(不占计数)**
- **动机**:P-91/P-95;F226 规则(成功率优先/步骤分平分/早提交优先);F227/F228 teaser 合成;F242 通才落差。
- **差异**:相对 R28 PEV(Δpp×P(gate)/GPU·天),TCE 把成本扩为 GPU·天+ms/chunk,把步骤分降为同分加权,把早提交价值单列,并加 teaser 罚项;相对「按榜单排名调参」,TCE 明确拒绝合成信号。
- **可行性**:0 GPU;53 项账本已有;每周校准;与 E90 共享表格。
- **资源**:E93 0 GPU·天。
- **步骤**:更新账本→成功优先 EV→双币种→同分步骤分→早提交/teaser 项→top-10→4 周校准。
- **风险**:R-TCE-1/2;退路:PEV+成功率权重→登记工具。

### 9.3 升级/修剪(不占新项)

- **I-60 ETS**:事件源+2(`instability`/`deadline_risk`);不稳定→触发中性回退/验证;截止风险→触发 CAC 降级;不重复计数。
- **I-62 CIA**:C1–C12(R28)+C13(姿势安全)/C14(截止契约);并入 E85 回归;不重复计数。
- **I-44 R-Grid**:episode 状态增 posture/deadline 槽位;HIL-T 台账增 spg_ms/rho_min/spg_fallback/deadline_miss/chunk_size/p95/degrade_level;不重复计数。
- **I-64 RSM**:相位 token 软门控姿势(approach/transfer 允许 lean;place/release 强制 neutral)与 CAC chunk;不硬否决动作;不重复计数。
- **I-56 TVS**:上下文可选 posture token(低置信/高风险相位发);不重复计数。
- **I-63 AOM**:可选存「姿势结果」(哪种 lean 模式在哪个相位有效);不重复计数;默认关。
- **I-49 报告**:增「头部方案解剖矩阵+teaser 警示+TCE 双币种」节;不重复计数。
- **I-57 RCRL**:维持 R28;不重复计数。
- **冻结/弃用**:I-22/I-27 冻结维持;**新增弃用**:字面 ROS 2、FAME 式力矩反推平衡、学习式全身平衡恢复/MPC 主动支撑、ANCHOR 式 LLM executive、桌面任务全基底导航、更大 VLA/新基座、单任务微调、步骤分过度优化、teaser 榜单校准;**维持弃用**:LLM 规划器、ROS 2 本体、四足运动控制、恒定 N、纯 sim 端到端 RL、跨 episode 在线更新、评测期 agent 式测试时优化、骨干级自监督再预训、裸 2D 数据增广、边缘模型全套重训、评测期规划器调用。

## 10. 本轮结论

**一句话押注**:R28 RSM-H 全保留、R29 叠加 **POS-H 姿势操作系统×成功/算力经济学**;主押注**维持 I-60 ETS**,新增 **I-65 SPG(P1)**——把 G1 的 `action.pivot`/`lower_body` 从「零 stub」变成「演示分位数中性姿势+有界 lean/height+稳定性回退」的 L0 姿势调节器,目标直指位置/高度/人为干扰三轴(F231/F232/F233);同时以 **CAC** 把官方 metadata 三旋钮按 RSM 相位与 180 秒 deadline 编译成 latency-success Pareto(补 MolmoAct2 批次开环/人形缺口,F240),以 **TCE** 把R28 PEV 修正为「成功优先、步骤分只平分、GPU·天+ms/chunk 双币种、teaser 罚项」的预算器(F226–F228/F242)。头部解剖的结论是:**<30% 主要来自通才协议+人形+5 泛化,不是操作能力;剩余空间在模型之上的运行时层**——这正是我们 0.7 GPU·天能撬动的部分。
<!-- ARTIFACT:END -->
