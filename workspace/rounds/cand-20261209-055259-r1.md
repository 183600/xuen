# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL10 参赛创新研究（灵感循环 R10 · 跨任务泛化 / 演示方案 / 抓取位姿估计）· session v3 · 第 10 轮

**本轮随机灵感词**：跨任务泛化、演示方案、抓取位姿估计
**继承基线**：UB-V3-RL9（检索增强生成 / 跨任务泛化 / 自适应控制）。事实库 F1–F73、痛点 P-1~P-27、创新清单 I-1~I-20、假设 A1–A20、实验协议 E0–E21、风险登记簿全部继承；本轮只做增量核实 → 词汇交叉 → 深化与修剪，不推倒重来。
**轮次说明**：任务模板写「第 1 轮」，状态文件已有 RL1–RL9 完整记录，本轮按状态文件实际记为 R10。
**指向性复核**：仍为宇树科技 UniBot 世界挑战赛（unibot.unitree.com），未发现同名赛事；官网、飞书手册、HF 数据集、GitHub 仓库交叉确认。

---

## 0. 本轮方法：先证伪，再交叉，最后收敛

本轮最重要的动作不是「找新模型」，而是**先验证上一轮赖以决策的公开信号是否真实**，再让三个灵感词在真实约束上碰撞。

1. **增量核实（2026-12-09）**
   - 官网榜单/运行页：直连被腾讯 EdgeOne WAF 拦截（HTTP 567），改用 `r.jina.ai` 读取；发现榜单与运行记录仍是「即将发布」teaser，表格由 `gen_leaderboard.py` 随机生成，详情页视频为「测试视频占位」。
   - 规则手册：飞书文档可读部分确认「每任务 10 次运行 = 5 类泛化 × 2」「单次 180s」「成功率主排序、步骤分 tie-break」「单任务测试通道不计分」。
   - 任务页：逐条读取 T01–T32 名称与描述，形成任务簇（拉链/软物、精密插拔、颜色/顺序、传送带、工具使用等）。
   - 官方模型：新发现 `unifolm-wla`（UnifoLM-WLA-1.0，6B、约 2500h 真机、64 任务、两指/五指）与动作/状态规范；`unifolm-vla`（VLA-0）；`unitree_robotskills`（技能库，非训练基座）。
   - 数据集：HF datasets-server 直读 `G1_Dex1_PlugCharger`（1022 episodes / 463,451 帧 / 4 路视频）与 `G1_Dex1_HangCup` 原始帧；验证「夹爪闭合 → 抓取事件 → EE pose 标签」全链路可行。
   - 外部方法：DemoGrasp、DEED、Pose6DAug、Ego2Robot、RGB 人类视频演示合成、RESample；模型侧 WALL-OSS-0.5、MolmoAct2、DreamZero。
2. **词汇交叉**
   - **跨任务泛化**：官方把泛化拆成 5 条可计分轴（位置、干扰物、背景、未见物品、人为干扰），每轴每任务 2 次。真正的最小单位不是「32 个任务标签」，而是「任务 × 轴」的覆盖矩阵；跨任务泛化应落成**最差任务/最差轴的课程与采样**，而不是一句架构口号。
   - **演示方案**：演示不只是训练集，还是四用资产——(a) 抓取/交互位姿的监督源（I-21）；(b) 五轴覆盖审计与反事实增广的素材（I-22）；(c) 离线影子评测的留出集（I-22）；(d) 测试时检索的片段库（I-12）。这比「再采数据」便宜一个数量级。
   - **抓取位姿估计**：32 个任务全部使用 Dex1 两指夹爪，抓取是共同瓶颈；演示中夹爪闭合事件 + EE pose 可自动生成**厘米级位姿标签**；共享 trunk 的轻量位姿头可作为动作先验、候选验证器、失败重试触发器；对未见物体，几何 affordance 比外观记忆更可迁移。进一步扩展为「交互位姿」（插头/插座、钥匙/锁、针管/杯子、拉链头），覆盖精密任务。
3. **收敛**
   - 新增 **I-21 DemoPose**：演示驱动的抓取/交互位姿先验。
   - 新增 **I-22 DemoAxis**：五轴演示配方 + 离线影子评测。
   - 深化 I-18（轴覆盖 + 最差任务课程）、I-3（抓取事件作接触标签）、I-6（深度/分辨率预算服务位姿头）、I-10（位姿质量作验证器）、I-12（以位姿为检索键）、I-11（u_t 增加抓取质量/扰动/剩余时间/自检残差）、I-17（EE 模式语义已文档化）、I-5（180s / 10 runs / 成功率主排序）。
   - 修剪：I-13 并入 I-11（自检残差作为 u_t 一维），退役独立条目；I-16 情报并入协议监控清单，退役独立条目。活跃清单维持 16 项。

---

## 1. 核实增量：F74–F80

> 检索日期均为 **2026-12-09**。官网直连受 WAF 影响时使用 `https://r.jina.ai/<原URL>` 读取；下述结论均来自页面/接口原文，不引用占位分数作为真实成绩。

### F74 公开榜单仍是占位 teaser，R9 的「分析榜首」前提不成立
- 榜单页 `https://unibot.unitree.com/leaderboard.html` 仍有「排行榜即将公开 / Coming Soon」overlay；页面内联 JS 注释自述其表格是 "randomly-generated leaderboard ... blurred behind the overlay"。
- 数据文件 `https://unibot.unitree.com/leaderboard_data.json` 头部为 `"generated_from": "gen_leaderboard.py"`，含 8 个模型的 32 任务平均成功率（约 20.5%–29.7%）；榜首 29.7% 与用户提到的「不到 30%」吻合，但这是**占位数据**。
- 运行页 `https://unibot.unitree.com/runs.html` 同样随机生成 256/256 条运行记录（8 模型 × 32 任务）；详情页视频为「测试视频占位」。
- **结论**：截至 2026-12-09，真实榜单尚未上线，不能据此判断头部方案或真实难度；但占位模型名对应的公开模型家族可作为「可能的头部架构原型」做外部证据分析，不能引用其分数。
- **方法论教训**：以后任何榜单分析先查三件事——overlay 是否「即将发布」、数据是否 `generated_from` 生成器、详情视频是否占位。三者任一命中，即视为 teaser。

### F75 规则手册：10×5 泛化、180s、成功率主排序
- 飞书中文手册：`https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`；英文：`https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`。
- 可读部分确认：
  - 每个任务 10 次独立运行，包含 5 种泛化类型（位置、干扰物、背景、未见物品、人为干扰），每种各 2 次；
  - 单次运行最长 180 秒，超时判失败；
  - 排名先按 32 任务总平均成功率，若并列按平均步骤分，再并列按提交时间；
  - 单任务测试通道可用于调试，但不计入成绩；
  - 单模型完成全部任务，架构不限（VLA/世界模型均可），模型自行部署、远程 API 评测，官方不提供算力。
- **战略含义**：优化目标应从「步骤分/轨迹漂亮」转为「**成功率优先 + 180s 内完成**」；步骤分只在并列时起作用。长时程任务（ToolboxStorage、PackBag、OrganizePencilCase、SyringeWaterTransfer、FoldTowel）的超时风险是一等公民。

### F76 任务清单：T01–T32 与难度簇
- 页面：`https://unibot.unitree.com/challenges.html`（任务视频 `tasks_v2`）。
- 32 任务完整可读。按操作瓶颈聚类：
  - **拉链/软物/形变**：ZipUp、PackBag、StorePaddle、OrganizePencilCase、FoldTowel；
  - **精密插拔/旋拧/工具**：DisconnectEthernet、PlugCharger、PlugInEthernet、Unlock、RemovePinnedNote、SyringeWaterTransfer、PourOutMedicine；
  - **抓取-放置/颜色顺序**：ColorArrangement、ArrangePlates、StackBowls、FruitSorting、HangCup、FruitCollection、PackDoll；
  - **动态/传送带/长时程**：ConveyorSorting、ToolboxStorage、StockBeverages、SortPills、ShoeRack、SoapStorage、StorageEmergencyKit、StoreBadmintonBalls、ServePizza；
  - **双臂协同**：Zipper 类、PackBag、FoldTowel、OrganizePencilCase、SyringeWaterTransfer。
- **对 I-21 的含义**：抓取位姿头不只服务「抓起来」，还要服务「抓住拉链头/插头/钥匙/针管」这类**交互位姿**；对精密任务，位姿误差容忍度可能是毫米级。

### F77 官方基座与动作语义：UnifoLM-WLA-1.0 + 54D/60D 规范
- 仓库：`https://github.com/unitreerobotics/unifolm-wla`（UnifoLM-WLA-1.0，6B，约 2500h 真机数据，64 任务，支持两指/五指；训练数据包含 UniBot-V1 集合）；`https://github.com/unitreerobotics/unifolm-vla`（VLA-0）；`https://github.com/unitreerobotics/unitree_robotskills`（技能库）。
- 动作/状态规范：`https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md`。
  - 统一 54 维动作 / 60 维状态；base 系 x 前、y 左、z 上；左右臂同一约定、不镜像；EE 相对位姿；夹爪原始值；30fps、chunk 30。
- 官方 WLA 文档给出**相对 SE(3) EE 动作**与 base 系约定；提交 API 的 EE 模式为每臂 6D `xyz + rpy`。相对/绝对的确切对应仍需 example_env 或官方回复确认；坐标系与双臂约定已明确。R9 的 P-27「EE 语义未确认」大部分关闭；仍不明确：`action.pivot[7]` 的具体含义、步骤分公式、reset 时限/计分细节。
- **战略含义**：最可能的强基线是**官方 6B WLA 微调**（LoRA/full），不是从零训练。小团队的差异化应放在数据配方、位姿先验、测试时可靠性与离线评测，而不是模型规模。

### F78 数据集：抓取事件可自动标注，IR 并非全任务都有
- `G1_Dex1_PlugCharger`（来源：[HF 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger)，datasets-server rows 直读）：1022 episodes、463,451 帧、30fps；v3.0 卡片列 4 路视频（head_stereo_left/right rectified + wrist_left/right，480×640、AV1）；parquet 含 `observation.state.*`（双臂 7、夹爪 1、lower_body 15、legs 6、ee_pose_gripper_base 6、ee_pose_gripper_torso 6、state_torso 6、state_d435 6、waist 3 等）与 `action.*`（双臂、夹爪、lower_body、pivot 7、gripper_controls 4、legs、base_command 4、torso、d435、waist）；视频流单独存放。
- 数据集 README v3.0：`ee_pose = (x,y,z,roll,pitch,yaw)`（base 与 torso 两套）；`gripper_controls = [left_trigger, left_squeeze, right_trigger, right_squeeze]`；`pivot = [vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`。
- **抓取标签实证**：`G1_Dex1_HangCup`（[HF 数据集卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup)，datasets-server rows 直读）episode 0 右夹爪在约 71–80 帧由 4.49 平滑闭合到 0.06，`gripper_controls.right_trigger` 同步 10→0；EE pose 同时段可读。PlugCharger episode 0 左夹爪约 98 帧开始闭合。说明**抓取事件 = 夹爪闭合转变，抓取位姿 = 闭合完成时 EE pose**，零人工标注。
- **纠正 R9**：Wipe_Table 旧卡片有 8 路视频（含 wrist IR），但 PlugCharger v3.0 仅 4 路；IR/深度并非所有任务都有，不能把「腕部 IR」当全局假设。立体头 + 双腕 RGB 是更稳的公共子集。

### F79 外部模型家族：公开基准上的「头部原型」
> 这些不是 UniBot 真实成绩，只是占位模型名对应家族的公开证据，用于架构侧推演。
- **WALL-OSS-0.5**（[arXiv 2605.30877](https://arxiv.org/abs/2605.30877)）：4B、20+ 本体、每 epoch 约 1M 轨迹、梯度桥接协同训练；15 个真机任务平均进度 60.5%，对比 π0.5 43.0、DreamZero 33.4。
- **MolmoAct2**（[arXiv 2605.02881](https://arxiv.org/abs/2605.02881)）：5B，Molmo2-ER 骨干 + flow matching 动作专家，逐层 KV 条件、深度 token reasoning；700h 双臂 YAM 数据；LIBERO 97.2%、零样本 Franka 87.1%、双臂微调 50.6%。
- **DreamZero**（[arXiv 2602.15922](https://arxiv.org/abs/2602.15922)）：14B 视频扩散骨干的 World Action Model，联合预测视频与动作，7Hz 实时；零样本未见任务 39.5% vs VLA 16.3%；但推理昂贵（约 3s/H100、45.9GB），且外部评测出现「right motion, wrong goal」——动作物理合理但目标错位。
- **启示**：WAM 的泛化强但指令接地/目标选择弱、延迟高；VLA 语义强但物理泛化弱。UniBot 的 180s 与成功率主指标更偏向**可靠、可验证的 VLA + 轻量后果/位姿头**，而不是在线 14B WAM。WAM 更适合做离线教师或扰动检测器（见 I-8）。

### F80 外部「演示/抓取」方法：把演示变成监督与评测
- **DemoGrasp**（[arXiv 2509.22149](https://arxiv.org/abs/2509.22149)，ICLR 2026）：单条演示 + 仿真 RL；腕部位姿决定「在哪里抓」；110 个物体真实抓取 87%，对空间/背景/光照变化鲁棒。
- **DEED**（[arXiv 2610.40430](https://arxiv.org/abs/2610.40430)）：演示扩展 + 执行设计；MetaFine 85.55%；指令配对扩展、渲染变体、动作 chunk 执行时域/去噪预算/夹爪映射都影响成功率。
- **Pose6DAug**（[arXiv 2606.20118](https://arxiv.org/abs/2606.20118)）：物理合理的多视角物体替换增强，未见物体 +16.5%。
- **Ego2Robot**（[arXiv 2608.02580](https://arxiv.org/abs/2608.02580)）：18,561h 第一视角人类数据 → 机器人数据，解耦扰动轴。
- **RGB 人类视频 → 操作策略**（[arXiv 2602.09013](https://arxiv.org/abs/2602.09013)）：3D 手-物轨迹重建 + 演示合成，真实任务 62.86%。
- **RESample**（[arXiv 2510.17640](https://arxiv.org/abs/2510.17640)）：失败恢复/探索采样的鲁棒数据增强。
- **启示**：演示的价值不只是「多」，而是「带位姿标签、带失败恢复、带轴对齐扰动」。I-21 用真实演示做位姿监督，I-22 用演示做轴覆盖与影子评测，二者互补且不需要新采数据。

---

## 2. 痛点登记（新增 P-28~P-30）

继承 P-1~P-27。本轮新增/修订：

- **P-28 公开评测信号缺失且榜单是占位**：真实反馈只有预约的真机测试/单任务通道；不能靠榜单迭代。自建离线影子评测是唯一可日更的信号，但必须验证其与真机成功率的相关性，否则会自欺。
- **P-29 演示覆盖与官方 5 轴评测分布不匹配**：32k 条演示不一定覆盖「位置/干扰物/背景/未见物品/人为干扰」各 2 次；未见物品与人为干扰在演示中天然稀缺。若不审计，模型会在某些轴上系统性失分，而平均成功率会被 32 个任务摊薄，难以定位。
- **P-30 抓取/交互位姿监督稀疏且无显式标签**：夹爪闭合事件可自动提取，但物体位姿、抓取质量、失败/重试样本无标注；位姿头易受演示偏置影响（只见过成功抓取、只见过特定物体朝向）。需要负样本挖掘、增广与质量过滤。
- **P-27 修订**：EE 模式语义已由官方文档关闭（xyz+rpy，base 系，双臂同向）；剩余 `action.pivot[7]`、步骤分公式、reset 时限、腕部硬件版本需邮件/Discord 澄清。

---

## 3. 三个灵感词的交叉：演示即监督，抓取即接口，泛化即课程

### 3.1 跨任务泛化 → I-18 升级为「任务图 × 轴覆盖 × 最差任务课程」
官方评测不是「32 个任务各跑 1 次」，而是「32 × 5 轴 × 2」；平均成功率对每个任务等权。因此：
- 训练/验证必须按「任务 × 轴」建覆盖矩阵，而不是按任务计数；
- 采样权重向「低覆盖轴 + 低成功任务」倾斜，但设上限防止过拟合稀有轴；
- 目标是最大化 32 任务平均成功率，等价于**优先补最差任务的短板**，而不是把简单任务从 95% 提到 98%；
- 需要一个「不零任务」兜底：每个任务至少有可执行的抓取-放置/交互技能，避免某个任务 0% 拖垮平均。

### 3.2 演示方案 → I-22「五轴演示配方 + 离线影子评测」
- **审计**：从演示元数据/帧统计估计每个任务在 5 轴上的覆盖（初始位置分布、背景多样性、干扰物数量、物体实例聚类、是否有人为扰动）；输出 32×5 覆盖矩阵。
- **配方**：轴定向采样 + 反事实增广（背景替换、干扰物插入、物体替换、位置平移、人为扰动拼接）+ 演示质量过滤（成功、无碰撞、时长合理）+ DEED 式执行设计（chunk 时域、去噪预算、夹爪映射）。
- **影子评测**：每任务留出 10% 演示，生成轴对齐扰动版本；用策略动作误差 + 学习到的成功率分类器排序；用单任务通道做小样本相关性验证。只有相关性达标，才把影子分数当迭代信号。
- **测试时检索**：以抓取/交互位姿为键，从演示库检索相似片段（I-12），而不是只按语言/图像检索。

### 3.3 抓取位姿估计 → I-21「DemoPose：演示驱动的抓取/交互位姿先验」
- **标签**：夹爪闭合事件 → 闭合完成时 EE pose → 相对当前 EE 的 SE(3) 变换 + 夹爪宽度 + 抓取类型 + 质量。
- **模型**：共享 VLA trunk 的轻量头（头 + 双腕 RGB，可选立体深度），输入语言/任务嵌入，输出相对位姿与质量；辅助分类抓取类型（捏/握/边缘/把手）与交互类型（抓/插/拧/拉）。
- **用法**：动作先验（approach 阶段向位姿头目标残差修正）、候选验证器（对 K 个动作 chunk 打分）、失败重试触发器（夹爪闭合但未抬起 → 重估位姿）。
- **跨任务**：任务无关位姿头 + 任务嵌入；留一任务簇验证零样本迁移；对未见物体，用几何 affordance（抓取宽度/接近方向/局部曲率）而非外观记忆。

### 3.4 三词交汇的核心判断
**演示是唯一同时携带「位姿监督、轴覆盖、失败恢复」的免费资产；抓取/交互位姿是跨任务最低维、最可复用的接口；泛化的可操作形式是「任务 × 轴」课程，而不是模型规模。** 这三点共同指向一个「数据-位姿-评测」飞轮，而不是又一个端到端大模型。

---

## 4. 深化与修剪记录

| 条目 | 本轮动作 | 关键变化 |
|---|---|---|
| I-21 DemoPose | **新增 P0** | 演示驱动抓取/交互位姿头；自动标签；共享 trunk；先验/验证器/重试三用；留一任务簇验证 |
| I-22 DemoAxis | **新增 P0** | 32×5 覆盖审计；轴定向增广；影子评测；单任务通道相关性验证；演示检索键 |
| I-18 任务图谱 | 深化 P0 | 从任务图升级为「任务图 × 轴覆盖 × 最差任务课程」；对齐成功率主指标 |
| I-3 接触状态机 | 深化 P0 | 用夹爪闭合事件自动标注接触/抓取；腕部 RGB 为主，IR 仅在有数据的任务用 |
| I-6 观察预算 | 深化 P0 | 腕部高分辨率/头部中分辨率；立体深度可选；为位姿头留带宽与延迟 |
| I-10 动作验证器 | 深化 P0 | 位姿质量作为验证器输入；K 预算按成功率优先而非步骤分优先；180s 硬截止 |
| I-11 增益调度 | 深化 P0 | u_t 增加抓取质量、扰动标志、剩余时间、自检残差；吸收 I-13 |
| I-12 检索 | 深化 P0 | 检索键从「语言/图像」扩展为「抓取/交互位姿 + 阶段 + 物体簇」；负检索 |
| I-17 动作空间 | 修正 P0 | EE 模式已文档化（xyz+rpy，base 系），可作 WLA 微调默认；joint 保留兜底 |
| I-5 接口工程 | 修正 P0 | 10 runs/5 轴、180s、成功率主排序；token/形状/带宽/延迟 |
| I-13 自检 | **并入 I-11** | 自检残差作为 u_t 一维；日志并入 I-5⑨ |
| I-16 情报 | **退役独立条目** | 并入协议监控清单（榜单/仓库/手册变更） |
| 其余 I-1/4′/8/15/19/20 | 微调 | 与 I-21/I-22 的接口对齐；不新增独立条目 |

**活跃清单仍为 16 项**：I-1、I-3、I-4′、I-5、I-6、I-8、I-10、I-11、I-12、I-15、I-17、I-18、I-19、I-20、I-21、I-22。新增 2 项、合并/退役 2 项，符合「优先深化与修剪」约束。

---

## 5. 下轮实验计划（E22–E25，承接 E20/E21）

| 编号 | 假设 | 数据/算力 | 主要 arms | 指标 | 决策门 |
|---|---|---|---|---|---|
| E22 | DemoPose 自动标签可靠；位姿头在精密/未见物体上 +5pt | 8 任务子集 ~8k episodes / 3.5M 帧；0.5–1 GPU·天 + CPU 1 天 | VLA-only / +辅助 loss / +验证器 / +重试；头输入：头 RGB vs 头+腕 vs +深度 | 位姿误差(cm/deg)、抓取成功率、单任务通道成功率 | 若闭环比 VLA-only 低，降级为仅验证器 |
| E23 | 轴定向增广 + 影子评测提升最差轴 ≥3pt，且排序相关 ≥0.6 | 32 任务；1 GPU·天 + 人工复核 | 无增广 / 均匀增广 / 轴加权 / 轴加权+反事实；影子 vs 单任务通道 | 轴成功率、最差轴、平均成功率、Spearman | 相关性不达标则影子仅作诊断，不作模型选择 |
| E24 | 任务无关位姿头可跨任务簇零样本迁移 | 留一任务簇（拉链/精密/放置/动态）；0.5 GPU·天 | 任务条件 vs 任务无关；外观 vs 几何 affordance | 留出簇抓取成功率、位姿误差 | 迁移失败则退回任务嵌入+少样本 |
| E25 | 官方 WLA-1.0 微调 > 通用 VLA/从零训练；LoRA 可行 | 8×H100 租用 2–4 天（资源依赖） | zero-shot / LoRA / full；EE vs joint；±I-21/22 | 32 任务平均成功率、180s 完成率 | 若 LoRA 不达标，优先数据侧而非全参 |

继承 E20（WMA 真实前向）、E21（数据/部署信息补齐）继续排队；E18/E19/E16/E17 按 R9 门槛执行。

**规则/信息补齐清单**：`action.pivot[7]` 语义；步骤分公式；reset 时限/计分；腕部硬件版本；评测机器人数量与时隙；榜单上线时间。渠道：官方邮箱/飞书/Discord/GitHub issue。

---

## 6. 本轮核心洞察

1. **先证伪再优化**：公开榜单是占位数据，任何「头部成功率不到 30%」的推断都不成立；真实难度未知，但外部基准与 32×5×真机约束足以支持「可靠性优先」的战略。
2. **演示是免费监督**：夹爪闭合事件已在 HangCup/PlugCharger 上验证可自动提取，抓取/交互位姿标签零人工成本；这是本轮最强的可行性证据。
3. **位姿是跨任务接口**：32 任务共享 Dex1 夹爪，抓取/交互位姿比语言/任务标签更低维、更可迁移；显式位姿头与 VLA 端到端不冲突，可共享 trunk、辅助 loss、验证器、重试。
4. **泛化要可计分**：把「跨任务泛化」落成 32×5 覆盖矩阵与最差任务课程，才能在成功率主指标上可测量地改进。
5. **官方基座是起点**：6B/2500h 的 UnifoLM-WLA 是最强基线候选；小团队的机会在数据配方、位姿先验、测试时可靠性与离线评测，而不是模型规模。

**最值得押注的一句话**：当前最值得押注的是 **I-21「演示驱动的抓取/交互位姿先验」+ I-22「五轴演示配方与离线影子评测」的组合**——用 32k 条真机演示零成本抽取抓取事件与 SE(3) 位姿标签，训练与官方 UnifoLM-WLA 共享 trunk 的轻量位姿头，并用轴对齐的演示增广/留出评测把看不见的测试分布变成可日更的离线信号；它直接服务成功率主指标，且不需要新增真机采集。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL10 产物：UniBot-V1 参赛创新点清单 v10（R10 · 跨任务泛化 / 演示方案 / 抓取位姿估计）

> 继承：R9 事实 F1–F73、假设 A1–A20、基线 BL-1~BL-13、创新 I-1~I-20、协议 E0–E21、风险登记簿。  
> 本轮检索日期：**2026-12-09**。本轮新增 F74–F80；F63 继续作废；A2 修正；A17 作废→A17′；新增 A21–A24。  
> 本轮先证伪公开榜单，再让三个灵感词交叉；新增 I-21/I-22，I-13 并入 I-11，I-16 退役独立条目；活跃 16 项。

---

## 1. 事实库 v10

### 1.1 继承事实索引（F1–F73）

- F1–F9 见 RL1；F10–F20 见 R2；F21–F33 见 R3；F34–F41 见 R4；F42–F49 见 R5；F50–F56 见 R6；F57–F62 见 R7；F64–F66 见 R8；F67–F73 见 R9。
- **F63 作废**：「数据集/实机无腕部相机」被 F67/F68 证伪；由 F67/F68/P-26 接替。
- **F67（评测接口 v2 全文直读）** [commits API](https://api.github.com/repos/unitreerobotics/unibot_submission/commits)：v1（2026-06-26）→ v2（2026-08-21，frame-skipping stacking + image scaling + 序列化修改），此后零提交；[README](https://github.com/unitreerobotics/unibot_submission) 直读：观测 12 键——`cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist`（480×640 RGB uint8）+ `left/right_arm[7]` + `left/right_ee_pose_gripper_base[6]` + `left/right_gripper[1]` + `lower_body[15]` + `observation.language`；**无 depth/IR 键**；`obs_delta_indices` 决定「发什么 + 怎么堆叠」（偏移 ≤0 严格递增，首帧 padding），metadata 握手时静态固定；`image_resize` 评测端缩放；`control_space` joint/ee 互斥；token 双校验（metadata.token + 每步 meta.token）；§5 N 机器人 + N 连续端口（8765 起）精确匹配，Approach 1（每端口独立进程，最稳健）/ Approach 2（共享模型 + 自调度 + 状态隔离）。
- **F68（深度缺口反转 + 本轮修订）** [G1_Dex1_Wipe_Table 全卡](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Wipe_Table)（Codebase v3.0）：视频流 8 路 = head_stereo_left/right(raw)+rec(rectified)+wrist_left/right+wrist_left_ir/right_ir，AV1 480×640×3 30fps；观测另含双参考系 ee_pose(base/torso)、state_torso[6]、state_d435[6]、recomputed_ee_valid、infrared_valid；动作含 leg[6]、action_torso、action_d435、base_command[4]、pivot[7]、gripper_controls[4]。**修订**：F78 显示 PlugCharger v3.0 仅 4 路视频（head_stereo_left/right + wrist_left/right，无 IR）；IR/深度并非所有任务都有，**立体头 + 双腕 RGB 是公共子集，IR 只在有数据的任务使用**。
- **F69（v2 接口工程特性）** 帧跳过堆叠（例 `[-10,-5,-2,0]`）；image_resize（例 240×320，字节 −4×）；msgpack + websockets；每步返回 `(T_a, dim)` float32——延迟工程新增「传输预算」官方旋钮。
- **F70（32 任务权威名单 + 规模）** [官方 collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)（Sep 11）：恰 32 个 G1_Dex1_*（HangCup, ArrangePlates, ArrangeTestTubes, ZipUp, ColorArrangement, Unlock, DisconnectEthernet, ConveyorSorting, FruitCollection, FoldTowel, OrganizeBookshelf, FruitSorting, SpellRobot, OrganizePencilCase, OrganizeStationery, StackBowls, StoreCups, OrganizeTools, PackDoll, PackBag, PackPhone, StoreEarphones, StorePaddle, PaperCupStacking, PickOutBatteries, ToolboxStorage, PlugCharger, SyringeWaterTransfer, PlugInEthernet, PlacePhotoFrame, RemovePinnedNote, PourOutMedicine），全部 Oct 14 更新、各 ~1k episodes（合计 ~32.7k）；官网标称 32000 episodes/169h；Dex1 夹爪 5.5–0.0 open→close，32 任务全为 Dex1 夹爪。
- **F71（数据集族 11–12 月更新 + 仿真数据集）** ① [HF API](https://huggingface.co/api/datasets?author=unitreerobotics&limit=1000)：263/248 计数不变，但 11-16~11-20 批量更新 G1_Dex1_Assemble_Stool/Fold_Clothes/Wash_Cherries/Toolbox_Storage/Tie_Sandal_Straps/Take_Out_The_Fan_And_Turn_It_On/Pink_Tool_Storage_Hard + G1_Brainco_Make_Sandwich；② [unitree_sim_isaaclab_usds](https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds)（12-03，IsaacLab 仿真，3.01k rows/8.84GB，空卡片）——官方仿真数据首次入库，I-8 腿 A 素材候选；③ 12-08 unitree_pingpong_datasets（非挑战）。
- **F72（官方响应通道堵塞）** [WMA issues](https://github.com/unitreerobotics/unifolm-world-model-action/issues)：#48（ee_action 12D 单位/坐标系/左右顺序语义）2026-06-05 至今 **零官方回复**（本轮复核：state=open, comments=0, updated=2026-06-05）；#47 PR 未合并；#46 搁置——澄清须走 [Discord](https://discord.gg/mhbdQpkf9Z)/微信/challenge_support@unitree.com。
- **F73（搜索受限 + 官网确认）** Bing/DDG 反爬；[官网 challenges](https://unibot.unitree.com/challenges.html) 直读：32 任务/32000 episodes/169h、参赛 7 步、得分点 JS 加载未取到、规则文档在[飞书中文](https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh)/[英文](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)；五愿景含「跨任务、跨物品、抗干扰」。

### 1.2 本轮新增 F74–F80（检索日期 2026-12-09）

- **F74（榜单证伪：公开榜单仍是占位 teaser）**
  - 榜单页 `https://unibot.unitree.com/leaderboard.html` 仍有「排行榜即将公开 / Coming Soon」overlay；页面内联 JS 注释自述其表格是 "randomly-generated leaderboard ... blurred behind the overlay"。
  - 数据文件 `https://unibot.unitree.com/leaderboard_data.json` 头部为 `"generated_from": "gen_leaderboard.py"`，含 8 个模型的 32 任务平均成功率（约 20.5%–29.7%）；榜首 29.7% 与「不到 30%」吻合，但这是**占位数据**。
  - 运行页 `https://unibot.unitree.com/runs.html` 同样随机生成 256/256 条运行记录（8 模型 × 32 任务）；详情页视频为「测试视频占位」。
  - **结论**：截至 2026-12-09，真实榜单尚未上线，不能据此判断头部方案或真实难度；占位模型名对应的公开模型家族可作为「可能的头部架构原型」做外部证据分析，但不能引用其分数。
  - **方法论教训**：榜单分析先查三项——overlay 是否「即将发布」、数据是否 `generated_from` 生成器、详情视频是否占位。命中任一即视为 teaser。
- **F75（规则手册：10×5 泛化、180s、成功率主排序）**
  - 飞书中文：`https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`；英文：`https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`。
  - 可读部分确认：每个任务 10 次独立运行，包含 5 种泛化类型（位置、干扰物、背景、未见物品、人为干扰），每种各 2 次；单次最长 180 秒，超时判失败；排名先按 32 任务总平均成功率，若并列按平均步骤分，再并列按提交时间；单任务测试通道可用于调试但不计分；单模型完成全部任务，架构不限（VLA/世界模型均可），模型自行部署、远程 API 评测，官方不提供算力。
  - **战略含义**：优化目标从「步骤分/轨迹漂亮」转为「**成功率优先 + 180s 内完成**」；步骤分只在并列时起作用。长时程任务的超时风险是一等公民。
- **F76（任务清单：T01–T32 与难度簇）**
  - 页面：`https://unibot.unitree.com/challenges.html`（任务视频 `tasks_v2`）。32 任务完整可读。
  - 拉链/软物/形变：ZipUp、PackBag、StorePaddle、OrganizePencilCase、FoldTowel；
  - 精密插拔/旋拧/工具：DisconnectEthernet、PlugCharger、PlugInEthernet、Unlock、RemovePinnedNote、SyringeWaterTransfer、PourOutMedicine；
  - 抓取-放置/颜色顺序：ColorArrangement、ArrangePlates、StackBowls、FruitSorting、HangCup、FruitCollection、PackDoll；
  - 动态/传送带/长时程：ConveyorSorting、ToolboxStorage、StockBeverages、SortPills、ShoeRack、SoapStorage、StorageEmergencyKit、StoreBadmintonBalls、ServePizza；
  - 双臂协同：Zipper 类、PackBag、FoldTowel、OrganizePencilCase、SyringeWaterTransfer。
  - **对 I-21 的含义**：位姿头不只服务「抓起来」，还要服务「抓住拉链头/插头/钥匙/针管」这类**交互位姿**；精密任务的容忍度可能是毫米级。
- **F77（官方基座与动作语义：UnifoLM-WLA-1.0 + 54D/60D 规范）**
  - 仓库：`https://github.com/unitreerobotics/unifolm-wla`（UnifoLM-WLA-1.0，6B，约 2500h 真机数据，64 任务，支持两指/五指；训练数据包含 UniBot-V1 集合）；`https://github.com/unitreerobotics/unifolm-vla`（VLA-0）；`https://github.com/unitreerobotics/unitree_robotskills`（技能库，非训练基座）。
  - 动作/状态规范：`https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md`：统一 54 维动作 / 60 维状态；base 系 x 前、y 左、z 上；左右臂同一约定、不镜像；EE 相对位姿；夹爪原始值；30fps、chunk 30。
  - 官方 WLA 文档给出**相对 SE(3) EE 动作**与 base 系约定；提交 API 的 EE 模式为每臂 6D `xyz + rpy`。相对/绝对的确切对应仍需 example_env 或官方回复确认；坐标系与双臂约定已明确。**R9 的 P-27「EE 语义未确认」大部分关闭**；仍不明确：`action.pivot[7]` 具体含义、步骤分公式、reset 时限/计分细节。
  - **战略含义**：最可能的强基线是**官方 6B WLA 微调**（LoRA/full），不是从零训练。小团队差异化应放在数据配方、位姿先验、测试时可靠性与离线评测。
- **F78（数据集：抓取事件可自动标注，IR 并非全任务都有）**
  - `G1_Dex1_PlugCharger`：1022 episodes、463,451 帧、30fps；v3.0 卡片列 4 路视频（head_stereo_left/right rectified + wrist_left/right，480×640、AV1）；parquet 含 `observation.state.*`（双臂 7、夹爪 1、lower_body 15、legs 6、ee_pose_gripper_base 6、ee_pose_gripper_torso 6、state_torso 6、state_d435 6、waist 3 等）与 `action.*`（双臂、夹爪、lower_body、pivot 7、gripper_controls 4、legs、base_command 4、torso、d435、waist）；视频流单独存放。来源：`https://huggingface.co/datasets/unitreerobotics/G1_Dex1_PlugCharger`（datasets-server rows 直读）。
  - 数据集 README v3.0：`ee_pose = (x,y,z,roll,pitch,yaw)`（base 与 torso 两套）；`gripper_controls = [left_trigger, left_squeeze, right_trigger, right_squeeze]`；`pivot = [vx, vy, angle_z, pivot_3, pivot_4, pivot_5, height]`。
  - **抓取标签实证**：`G1_Dex1_HangCup` episode 0 右夹爪在约 71–80 帧由 4.49 平滑闭合到 0.06，`gripper_controls.right_trigger` 同步 10→0；EE pose 同时段可读。PlugCharger episode 0 左夹爪约 98 帧开始闭合。来源：`https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup`（datasets-server rows 直读）。说明**抓取事件 = 夹爪闭合转变，抓取位姿 = 闭合完成时 EE pose**，零人工标注。
  - **纠正 R9**：Wipe_Table 旧卡片有 8 路视频（含 wrist IR），但 PlugCharger v3.0 仅 4 路；IR/深度并非所有任务都有，不能把「腕部 IR」当全局假设。
- **F79（外部模型家族：公开基准上的「头部原型」）**
  - **WALL-OSS-0.5**（[arXiv 2605.30877](https://arxiv.org/abs/2605.30877)）：4B、20+ 本体、每 epoch 约 1M 轨迹、梯度桥接协同训练；15 个真机任务平均进度 60.5%，对比 π0.5 43.0、DreamZero 33.4。
  - **MolmoAct2**（[arXiv 2605.02881](https://arxiv.org/abs/2605.02881)）：5B，Molmo2-ER 骨干 + flow matching 动作专家，逐层 KV 条件、深度 token reasoning；700h 双臂 YAM 数据；LIBERO 97.2%、零样本 Franka 87.1%、双臂微调 50.6%。
  - **DreamZero**（[arXiv 2602.15922](https://arxiv.org/abs/2602.15922)）：14B 视频扩散骨干的 World Action Model，联合预测视频与动作，7Hz 实时；零样本未见任务 39.5% vs VLA 16.3%；但推理昂贵（约 3s/H100、45.9GB），外部评测出现「right motion, wrong goal」——动作物理合理但目标错位。
  - **启示**：WAM 泛化强但指令接地/目标选择弱、延迟高；VLA 语义强但物理泛化弱。UniBot 的 180s 与成功率主指标更偏向**可靠、可验证的 VLA + 轻量后果/位姿头**，而不是在线 14B WAM；WAM 更适合做离线教师或扰动检测器（I-8）。
- **F80（外部「演示/抓取」方法：把演示变成监督与评测）**
  - **DemoGrasp**（[arXiv 2509.22149](https://arxiv.org/abs/2509.22149)，ICLR 2026）：单条演示 + 仿真 RL；腕部位姿决定「在哪里抓」；110 个物体真实抓取 87%，对空间/背景/光照变化鲁棒。
  - **DEED**（[arXiv 2610.40430](https://arxiv.org/abs/2610.40430)）：演示扩展 + 执行设计；MetaFine 85.55%；指令配对扩展、渲染变体、动作 chunk 执行时域/去噪预算/夹爪映射都影响成功率。
  - **Pose6DAug**（[arXiv 2606.20118](https://arxiv.org/abs/2606.20118)）：物理合理的多视角物体替换增强，未见物体 +16.5%。
  - **Ego2Robot**（[arXiv 2608.02580](https://arxiv.org/abs/2608.02580)）：18,561h 第一视角人类数据 → 机器人数据，解耦扰动轴。
  - **RGB 人类视频 → 操作策略**（[arXiv 2602.09013](https://arxiv.org/abs/2602.09013)）：3D 手-物轨迹重建 + 演示合成，真实任务 62.86%。
  - **RESample**（[arXiv 2510.17640](https://arxiv.org/abs/2510.17640)）：失败恢复/探索采样的鲁棒数据增强。
  - **启示**：演示的价值不只是「多」，而是「带位姿标签、带失败恢复、带轴对齐扰动」。I-21 用真实演示做位姿监督，I-22 用演示做轴覆盖与影子评测，二者互补且不需要新采数据。

### 1.3 本轮事实层面的三个修正

1. **A2 修正**：R9 的「榜首 <30% 连续九轮不可核」现在可结案——29.7% 是 `gen_leaderboard.py` 生成的占位数据，不是真实成绩；真实榜单未上线。A2 改为「真实头部未知；外部基准提示 20–60% 区间，需以官方上线为准」。
2. **P-27 修订**：EE 模式语义大部分关闭（base 系、双臂同向、6D xyz+rpy 已明确；WLA 动作为相对 SE(3)，API 的相对/绝对对应仍需 example_env 验证）；剩余 `action.pivot[7]`、步骤分公式、reset 时限/计分、腕部硬件版本。
3. **F68 修订**：IR/深度不是全任务公共通道；I-3/I-6/I-15 的富通道清单要按任务卡裁剪，公共子集为立体头 + 双腕 RGB。

---

## 2. 假设区 v10

- A1–A16 继承（A2 修正；A13 挂 E16；A14 挂 E17；A15 挂 E18；A16 挂 E19）；A17 作废→A17′；A18 热感知继续挂 E19，并被 I-11⑨ 收编；A19–A20 继承（挂 E21）。
- **A17′（继承，高置信，闸门 E20）**：wrist 相机（RGB，数据集真实监督 + 接口真机可用，零域差）使接触/滑移判别 F1 ≥ +5pt（对比头部-only 基线）；若声明带宽代价超 deadline 预算则降级为低分辨率 wrist（≤160×120）仍 +3pt。
- **A19（继承，中高置信，闸门 E21）**：增益调度治理（u_t→θ_t）比固定参数治理在注入扰动 + 热漂移的离线回放中，平均成功率 +2pt 以上且 p99 波动不劣化。
- **A20（继承，中置信，闸门 E21）**：检索式参数表优于或持平手工设计表，且冷启动保守默认兜底下无退化。
- **A21（新，中高置信，闸门 E22）**：由夹爪闭合事件 + EE pose 自动生成的 DemoPose 标签足够可靠（位姿误差中位数 ≤1.5cm/≤5°）；共享 trunk 的位姿头使精密/未见物体任务成功率 +5pt（对比 VLA-only）。
- **A22（新，中置信，闸门 E23）**：轴定向演示增广 + 最差任务课程使最差轴成功率 +3pt，且平均成功率不下降。
- **A23（新，中置信，闸门 E23）**：留出演示构造的影子评测与真机单任务通道的成功率排序相关 ≥0.6（Spearman）；达不到则影子评测仅作诊断，不作模型选择。
- **A24（新，中高置信，闸门 E25，资源依赖）**：官方 UnifoLM-WLA-1.0 微调（LoRA 优先）在 UniBot 32 任务上优于通用开源 VLA 微调或从零训练；若 LoRA 不达标，优先数据侧而非全参。

---

## 3. 基线区 v10

- BL-1~BL-9 同 R7；BL-10（无可解释性日志）/BL-11（静态 deadline 无热重置）同 R8；BL-12（固定参数治理，θ 常量）/BL-13（头部双路-only，无 wrist、无长堆叠）同 R9。
- **BL-14（新）= UnifoLM-WLA-1.0 零样本**：官方 6B/2500h/64 任务基座直接部署，检验「官方基座是否已经够强」。
- **BL-15（新）= UnifoLM-WLA-1.0 LoRA/全参微调**：I-21/I-22 的主集成基线，检验「微调 + 数据配方」的增益。
- **BL-16（新）= 通用开源 VLA 微调**（MolmoAct2 / WALL-OSS-0.5 等）：检验「官方基座不可用时的退路」。
- **BL-17（新）= VLA-only（无 DemoPose 头 / 无辅助位姿 loss）**：I-21 的直接归因对照。
- **BL-18（新）= 均匀演示采样（无轴加权 / 无影子评测 / 无位姿检索）**：I-22 的直接归因对照。

---

## 4. 创新点清单 v10（活跃 16 项）

> 谱系：I-2→I-14a→I-18；I-9→I-13⑥→I-11；I-13 本轮并入 I-11，退役独立条目；I-16 本轮退役独立条目，并入协议监控清单。  
> 新条目给全卡（动机/差异/可行性/资源/步骤/风险）；继承条目给「本轮变化」并保留关键设计。

### I-21 DemoPose：演示驱动的抓取/交互位姿先验【P0 · 新】

- **动机**：32 任务全部 Dex1 两指夹爪，抓取是共同瓶颈；精密插拔/拉链/针管等任务还要求「抓住正确位置」的交互位姿；演示中夹爪闭合事件 + EE pose 天然携带厘米级位姿监督，零人工标注（F78 已在 HangCup/PlugCharger 实证）；官方 6B WLA 端到端策略对未见物体/新位姿仍可能失手，显式位姿头提供可验证的低维接口。
- **与现有方案的差异**：① 端到端 VLA 隐式学习抓取，本方案显式监督抓取/交互位姿，可解释、可验证、可重试；② DemoGrasp 用单条演示 + 仿真 RL（多指手），本方案用 32k 条真实演示 + 多任务共享头（Dex1 两指，位姿维度更低）；③ R9 的 I-3 只输出 9 状态接触，本方案输出 SE(3) 位姿 + 宽度 + 质量；I-17 只解决动作空间，本方案解决「抓哪里」；④ 不新增真机数据，不与「单模型」规则冲突（同一 checkpoint 内共享 trunk 的辅助头，不是独立部署的第二个模型）。
- **技术可行性**：标签提取已验证（夹爪闭合 + EE pose）；相对当前 EE 的 SE(3) 变换可直接从 `ee_pose_gripper_base` 计算；腕部 RGB 可用（F67/F68）；立体头可重建近场深度（I-6③）；轻量头 <10ms；交互位姿可用「接触事件（速度停滞 + 夹爪闭合）」自动标注；失败/重试用 I-19 挖掘。
- **所需资源**：8 任务子集 ~8k episodes / 3.5M 帧；标签管线 CPU 1 天；头训练 0.5–1 GPU·天；闭环单任务通道 1–2 天；无需新采数据。
- **落地步骤**：① 从 8 个代表任务（HangCup、FruitCollection、PackDoll、PlugCharger、PlugInEthernet、Unlock、FoldTowel、OrganizePencilCase）提取闭合事件与位姿标签；② 质量过滤（成功 episode、闭合单调、EE 有效、无异常跳变）；③ 训练位姿头（头 RGB / 头+腕 / +深度 三臂；辅助抓取类型/交互类型分类）；④ 以辅助 loss 接入官方 WLA 微调（共享 trunk）；⑤ 推理期作为先验/验证器/重试触发器；⑥ 单任务通道验证；⑦ 扩到 32 任务与留一任务簇。
- **风险**：演示偏置（只见过成功抓取/特定朝向）→ 负样本挖掘 + Pose6DAug 物体替换 + 轴定向增广；腕部遮挡 → 头+腕融合、时序上下文；标签噪声（重试/滑移）→ 单调性/有效性过滤 + I-19 伪影挖掘；位姿头与 VLA 冲突 → 辅助 loss 权重退火、验证器优先；精密任务毫米级要求 → 先做「粗位姿 + 腕部视觉伺服」两阶段，不追求一次到位。

### I-22 DemoAxis：五轴演示配方 + 离线影子评测【P0 · 新】

- **动机**：官方评测是 32 任务 × 5 轴（位置/干扰物/背景/未见物品/人为干扰）× 2 次；演示覆盖未必匹配；公开榜单是占位，真实反馈稀缺（F74/F75）；没有离线信号就无法日更迭代。演示是唯一同时携带「位姿监督、轴覆盖、失败恢复」的免费资产。
- **与现有方案的差异**：① R9 的 I-18 只做任务图谱/课程，未建「任务 × 轴」覆盖矩阵与影子评测；② I-12 只做检索，不做评测；③ 外部 DEED/Pose6DAug/Ego2Robot 提供增广组件，但未针对 UniBot 的 5 轴与 G1/Dex1 接口落地；④ 本方案把「演示」升级为数据-评测-检索三用资产，且用单任务通道验证影子评测相关性；⑤ 影子评测/成功率分类器仅离线使用，不进入提交模型，不违反「单模型」规则。
- **技术可行性**：演示元数据/帧可读；初始位置可从首帧物体检测/EE 轨迹估计；背景可用分割+纹理替换；干扰物可用跨帧复制粘贴；未见物体可用 Pose6DAug 式 3D 替换；人为干扰可用物体位移/仿真拼接；影子评测用动作误差 + 学习到的成功率分类器；单任务通道可做小样本相关性验证。成本远低于新采数据。
- **所需资源**：32 任务覆盖审计 CPU 1–2 天；增广/影子评测 1 GPU·天 + 人工复核；单任务通道验证 1–2 天；总成本 ≤3 天。
- **落地步骤**：① 建 32×5 覆盖矩阵（位置分布/背景聚类/干扰物计数/物体实例聚类/人为扰动）；② 定义轴定向采样权重（低覆盖轴加权、上限防过拟合、与均匀采样混合）；③ 实现四类增广（位置平移、背景替换、干扰物插入、物体替换）+ 人为扰动模拟；④ 每任务留出 10% 演示，生成轴对齐影子集；⑤ 训练/评估策略，计算轴成功率/最差轴/平均成功率；⑥ 在 3 个任务上用单任务通道验证 Spearman ≥0.6；⑦ 通过后把影子评测接入日常迭代，否则仅作诊断。
- **风险**：影子评测与真机不相关 → 先做相关性闸门，不达标不用于模型选择；增广伪影 → 人工复核 + 小规模消融 + 真实感约束；分布漂移 → 保留真实留出集、混合真实/增广；轴权重过拟合 → 上限 + 均匀混合 + 最差任务课程；人为干扰难模拟 → 优先用仿真/物体位移，真机单任务通道验证。

### I-1 阶段化再标注【P1 · 继承 + 微扩】

同 R9（32 任务全名单、7 类画像、相位时钟 phasê + conf_phase、双臂 Δφ）。**微扩**：任务画像补「抓取/交互位姿类型」（捏/握/边缘/把手/插入/旋拧/拉链），与 I-21 的辅助分类对齐；T01–T32 官方描述（F76）入表。

### I-3 本体接触推断器【P0 · 简化 + 抓取事件监督】

同 R9 骨架（9 状态 L/R×{free,contact,slip} 联合机、概率+熵输出、驱动 I-11⑦ 同步）。**关键变化**：监督源 = 数据集真实 wrist RGB（+有 IR 的任务用 IR）+ **夹爪闭合事件自动标签**（F78）+ I-15 滑移标签（squeeze/gripper_controls）；Sim 弱监督管线②继续退役。推理侧 wrist 输入由 I-6 声明裁决（E20a）：声明→接触头吃 wrist RGB；不声明→头部-only 退化模式 + 深度重建分支补偿。
- **差异**：BL-13 头部-only 对照；现有方案无显式接触机。**资源**：标注管线 CPU 为主；E11 闸门。**风险**：wrist 声明带宽代价（E20a/c 矩阵裁决）；闭合事件误检（单调性/有效性过滤）。

### I-4′ 检查点感知分层（ER-1 规划头）【P1 · 继承 + 微扩】

同 R9（observation.language 坐实）；**微扩**：子目标先验接入 I-12 任务级检索；**新增**：plan 的 approach 阶段消费 I-21 位姿先验，接触/插入阶段消费 I-21 交互位姿；双臂子目标扩展视 E18a 结果。

### I-5 交互可信度工程【P0 · 继续深化】

同 R9 九件套（deadline 调度、降级阶梯、推理工程包 + 传输预算、良构性官方化、reset 预热、部署并发、统计公示、热感知 deadline、结构化日志）。**本轮更新**：① 规则对齐 F75——10 runs/5 轴、180s 硬截止、成功率主排序；② 传输预算按 F78 公共子集（4 路 RGB）与可选 wrist 分辨率重算；③ 成功率先行：K 预算/重试预算在 180s 内按「成功率优先」分配，步骤分仅 tie-break；④ 日志增加 I-21 位姿预测/验证器分数/重试原因。
- **差异**：BL-10/BL-11/BL-12 全对照；**资源**：E19 扩展 + E21 + E22；**风险**：带宽-延迟权衡（E20c 矩阵），token/形状错误=零分事故（本地 example_env 全流程压测兜底）。

### I-6 相机声明与带宽预算【P0 · 改写】

同 R9（声明矩阵、wrist 裁决、深度重建、padding 语义）。**本轮更新**：① 为 I-21 位姿头预留腕部高分辨率/头部中分辨率组合，E20c 矩阵增加「位姿头精度」列；② IR/深度按任务卡裁剪（F68 修订），公共子集为立体头 + 双腕 RGB；③ 180s 硬截止下的传输/推理预算重新定标。
- **差异**：BL-13 对照；**资源**：0.5 GPU·天（E20）；**风险**：深度分支延迟（小分辨率+蒸馏）；立体标定差异（raw vs rec 用 rec 对齐）。

### I-8 官方世界模型离线利用——双腿+蒸馏+兜底【P1 · 继承 + 素材扩展】

同 R9（腿 A 仿真合成、腿 B 毫秒级后果头、E17a 自训前向动力学兜底）；**素材扩展**：unitree_sim_isaaclab_usds（F71）入腿 A 审计；**新增**：DreamZero/WAM 作为离线教师与「surprise 检测器」——用未来帧预测误差检测人为干扰/物体位移，触发 I-21 重估位姿与 I-11 保守调度。**不**在线跑 14B WAM（延迟/成本不划算，F79）。
- **差异**：在线 VLA + 离线 WM 教师/扰动检测，对比纯 VLA；**资源**：1–2 GPU·天（E17）；**风险**：WM 域差/幻觉（只用其 surprise 信号，不直接用其动作）。

### I-10 测试时块搜索+学习验证器【P0 · 升格 + 位姿验证】

同 R9（K 自适应级联联动 deadline、后果头、检索一致性、负检索惩罚）。**本轮升格 P0**：① 验证器增加 I-21 位姿质量/可达性分数；② K 预算按成功率优先（高风险接触段 K↑，自由空间 K↓），180s 内动态分配；③ 重试触发：夹爪闭合但未抬起/物体未移动 → 用 I-21 重估位姿并重试；④ 失败恢复纳入 I-19 负检索。E2/E17/E19/E22 闸门。

### I-11 增益调度治理层【P0 · 吸收 I-13】

同 R9 十机制（trigger/squeeze 映射、速度上限、尾部治理、恢复标签、仲裁、pivot、双臂同步、调度日志、增益调度器、检索式参数表）。**本轮更新**：① u_t 增加 **grasp_quality**（I-21）、**disturbance_flag**（I-8 surprise/人为干扰）、**remaining_time**（180s 硬截止）、**self_check_residual**（I-13 并入）；② θ_t 增加「位姿重试预算」；③ I-13 的身体图式自检残差作为 u_t 一维，不再独立成项；④ 调度目标从「步骤分/成功率双兼顾」明确为「成功率先行、步骤分 tie-break」。
- **差异**：BL-12 固定参数对照；**合规**：无在线学习，静态确定性映射；**资源**：E21 0.5 GPU·天 + 手工表 1 人日；**风险**：调度表过拟合离线分布（θ_safe 兜底 + 边界限制 + 检索增强），u_t 估计噪声（平滑滤波）。

### I-12 多粒度检索增强记忆库【P0 · 深化】

同 R9 六机制（任务级/阶段级/chunk 级/负检索/参数检索/reset 预热）。**本轮深化**：① 检索键从「语言/图像」扩展为「**抓取/交互位姿 + 阶段 + 物体簇**」；② 以 I-21 位姿为键检索相似演示片段，返回候选动作/抓取先验；③ 负检索接入 I-19 失败/重试段；④ 参数检索为 I-11 提供 θ_t 候选，兜底手工表。**资源**：索引 CPU 为主，E9 扩展；**风险**：检索延迟（FAISS 内存库 ms 级）、相似任务混淆（复合键消歧）。

### I-15 通道不对称蒸馏【P1 · 强化】

同 R9 主战场（训练富通道 → 接口贫通道）。**本轮更新**：① IR/深度按任务卡裁剪（F68 修订）；② DemoPose 标签作为额外监督：训练侧用富通道（IR/深度/双参考系）提升位姿头，推理侧仅 RGB；③ squeeze→gripper 4→1 映射继续服务 I-11①。

### I-17 动作空间工程【P0 · 修正】

同 R9（三臂选型、零空间重定向、gripper 4→1）。**本轮修正**：官方文档给出 EE 动作/位姿约定（base 系、双臂同向、6D `xyz+rpy`；WLA 为相对 SE(3)），**EE 模式可作官方 WLA 微调的首选臂**，但需 example_env 验证 API 的相对/绝对语义；joint 模式保留为兜底（pivot[7] 语义未完全确认时更稳）；gripper clamp [0,5.5]；若 E14 显示 EE 在精密任务更稳，则优先 EE + 腕部伺服。**风险**：`action.pivot[7]` 语义、步骤分公式、相对/绝对对应未确认（P-27 剩余）。

### I-18 泛化轴定向增强工具包【P0 · 深化（跨任务泛化主落点）】

同 R9 十一机制（五族+传输对齐+动作侧+轴级记分卡+类别×轴映射+任务图谱课程+跨任务语料配方）。**本轮新增**：
- **⑫任务×轴覆盖矩阵**：按 F75 的 5 轴 × 32 任务建覆盖分数；轴定向采样权重 w ∝ 1/(C+ε)（上限+均匀混合）；与 I-22 共用审计结果。
- **⑬最差任务课程**：平均成功率等权 32 任务 → 优先补最差任务/最差轴，设「不零任务」兜底；课程从易到难，但保留难任务样本防遗忘。
- **⑭抓取/交互位姿类型分层**：按 I-21 的抓取类型（捏/握/边缘/把手）与交互类型（插/拧/拉/按）分层采样，避免「只会一种抓法」。
- 与 I-12 复合键、I-11 调度变量共用任务无关中间量。E15 扩展 + E23 闸门。

### I-19 遥操作伪影挖掘与目标精炼【P1 · 继承 + 微扩】

同 R9（矫正事件检测器+四消费端）。**微扩**：① 失败抓取/重试段自动挖掘，作为 I-21 负样本与 I-12 负检索；② 夹爪闭合但未抬起的段标记为「失败抓取」，训练位姿头的质量分类器；③ 与 I-22 的影子评测共享失败标签。E16 闸门。

### I-20 双臂协调先验包【P1 · 继承 + 微扩】

同 R9 五件套（定标器/相对位姿头/lead-lag 先验/9 状态接触机/镜像门控）。**微扩**：① 拉链/软物/针管等双臂任务（F76）优先投放；② I-21 位姿头对左右臂分别预测，双臂任务用 lead-lag 选择主/从；③ 双臂位姿一致性作为 I-11 同步变量。E18 闸门。

### 退役/合并

- **I-13 身体图式自洽**：并入 I-11（自检残差作为 u_t 一维；日志并入 I-5⑨）；不再独立维护。
- **I-16 情报与差异化布局**：退役独立条目，并入「协议监控清单」（榜单上线/仓库变更/手册更新/仿真数据卡片）。

---

## 5. 统一部署架构 v10（单模型合规视图）

```
【云侧 · 离线一次性】
  F70 32 数据集(~32.7k episodes) → E10 通道审计(F68 富通道按任务裁剪)
  → I-1 阶段化再标注(任务图谱:7 画像×32 任务×抓取/交互类型)
  → I-21 DemoPose 标签(夹爪闭合/接触事件 → SE(3) 位姿+宽度+类型+质量)
      ⊕ I-19 失败/重试段(负样本/质量标签)
  → I-22 演示审计(32×5 覆盖矩阵) → 轴定向增广 + 影子评测留出集
  → I-15 富通道蒸馏(深度/IR/双参考系 → RGB/位姿头) ⊕ I-18 课程采样
  → I-17b 零空间重定向 ⊕ I-8 离线教师/后果头(usds/WAM 审计后)
  → 官方 UnifoLM-WLA-1.0 微调(LoRA/full;辅助位姿 loss;EE 默认/joint 兜底)
  → I-12 多粒度索引(任务/阶段/chunk/位姿/参数) → I-11⑨ 调度表标定(E21)
  → 量化校准(E19b) → 工件打包

【边缘 · 在线】(N 端口;Approach 1 进程隔离默认;评估前预热稳态)

reset()(每 episode;时限未知→保守压预算):
  instruction+obs₀ → 指令嵌入缓存[I-5③] → 任务指纹 → I-12 任务级/阶段级检索
    → I-4′ 子目标 P=[g₁..g_K] ⊕ I-5⑤ 预计算 ⊕ 热重置[I-5⑧]

get_action(obs)(每 chunk):
  u_t ← (phasê[I-1], P(slip)[I-3], grasp_quality[I-21], disturbance[I-8],
         remaining_time[180s], self_check[I-11], Δpose 置信[I-20], H 熵[I-3], Θ_t)
  θ_t ← I-11⑨ 增益调度(u_t 查表+插值;超界→θ_safe) ← I-11⑩ 参数检索(兜底手工表)
  obs[I-6 声明:头部双路+wrist?;resize;stack] → 共享 trunk(单模型)
     ├─ 动作头×K[K=θ_t.K;I-10 级联] → I-17 规范化 → 输出适配
     ├─ I-21 位姿头(头+腕 RGB,可选深度) → 抓取/交互位姿 + 质量
     ├─ I-1 phasê ⊕ I-3 接触/熵 ⊕ I-20 双臂 Δpose/Δφ ⊕ I-8 后果头/surprise
     └─ I-6③ 深度重建(RGB-only) → 近场补偿
  验证器选块(I-10:位姿质量+后果+检索一致性+负检索) → 治理层(I-11) 
    → I-5④ 良构性守卫(meta.token/Dex1 clamp[0,5.5]/(T_a,dim) float32/joint-ee 互斥)
  → 返回 chunk + 结构化日志(I-5⑨:u_t→θ_t、位姿预测、验证器分数、重试原因、latency、thermal)
  → 若夹爪闭合未抬起/物体未动 → I-21 重估位姿 + I-10 重试(受 180s 预算约束)
```

**合规检查**：单策略类三成员（metadata/get_action/reset）、单 trunk、K 采样=推理时计算、增益调度=静态确定性映射（无在线学习）、检索=离线索引+在线查表、位姿头=共享 trunk 的辅助头、蒸馏/增强/世界模型全部=离线工件——逐项通过「单模型、不混用任务专用模型」规则。

---

## 6. I-21 标签提取与损失（伪代码）

```python
# 输入: episode 的 ee_pose_base[t] (6D xyz+rpy), gripper[t] (0 close .. 5.5 open),
#       gripper_controls[t] (left_trigger, left_squeeze, right_trigger, right_squeeze)
# 输出: (t0, y) 训练对; y = (Δp, Δr, width, type, quality)

def extract_grasp_events(ep, delta=0.3, close_thr=1.0, horizon=12):
    labels = []
    for arm in ["left", "right"]:
        g = ep.gripper[arm]
        for t in range(1, len(g) - horizon):
            # 闭合转变:持续下降且进入闭合区
            if g[t] < g[t-1] - delta and g[t+horizon] < close_thr:
                t_star = min(range(t, t+horizon+1), key=lambda k: g[k])
                t0 = t_star - 6                      # 预抓取 0.2s
                if t0 < 0: continue
                T0 = se3(ep.ee_pose_base[arm][t0])
                T1 = se3(ep.ee_pose_base[arm][t_star])
                dT = inv(T0) @ T1                    # 相对当前 EE 的 SE(3)
                width = g[t_star]
                typ = classify_grasp(width, dT, arm) # 捏/握/边缘/把手
                q = quality_filter(ep, t0, t_star)   # 成功、无碰撞、无跳变
                labels.append((t0, (dT.trans, dT.rot, width, typ, q)))
    return labels

# 位姿头: h(o_t, language) -> (Δp, Δr, width, type_logits, quality_logit)
# 损失:
# L = Huber(Δp, Δp*) + λ_r * geodesic(ΔR, ΔR*) + λ_w * |w - w*|
#     + λ_t * CE(type) + λ_q * BCE(quality)
# 推理:
#   y_hat = h(o_t, l);  T_grasp = T_ee(t) @ y_hat.dT
#   a_prior = IK/EE_target(T_grasp, width)          # approach 阶段
#   score(chunk) = -||T_ee(chunk_end) - T_grasp||_Σ + β * q_hat
#   if gripper closed and not lifted: re-estimate + retry (budget-aware)
```

**交互位姿扩展**：对插头/插座、钥匙/锁、针管/杯子、拉链头，检测「接触事件」（EE 速度停滞 + 夹爪闭合 + 力/电流突变，若有）→ 标注接触时相对位姿；位姿头增加 `interaction_type` 分类（抓/插/拧/拉/按），训练目标同 SE(3)。

**质量过滤**：成功 episode、夹爪闭合单调、`recomputed_ee_valid`、EE 无异常跳变、物体确实移动/抬起（可用腕部视觉或 EE 位移验证）；失败/重试段来自 I-19，作为负样本。

---

## 7. I-22 覆盖矩阵与影子评测协议

### 7.1 覆盖矩阵 C[task, axis]

| 轴 | 可从演示估计的信号 | 备注 |
|---|---|---|
| 位置 | 首帧物体检测/EE 轨迹的初始位置分布 | 位置平移增广最便宜 |
| 干扰物 | 帧内物体计数/分割 | 演示可能天然少干扰物 |
| 背景 | 背景颜色/纹理聚类 | 桌面/背景替换 |
| 未见物品 | 物体实例聚类（DINO/CLIP） | 演示只含已见物体，需 3D 替换 |
| 人为干扰 | 演示中通常无人为扰动 | 需仿真/拼接/物体位移模拟 |

### 7.2 轴定向配方

- **位置**：在可达桌面范围内平移物体与 EE 轨迹；保持抓取相对位姿；验证 IK 可达。
- **干扰物**：从其他帧复制物体到空闲桌面区域；确保不遮挡目标、不碰撞。
- **背景**：分割桌面/背景，替换纹理/颜色/光照；保持几何与阴影一致。
- **未见物品**：Pose6DAug 式 3D 物体替换；保留抓取类型/宽度标签；验证物理合理。
- **人为干扰**：物体中途位移/仿真拼接；生成恢复动作或至少标记为「需重规划」；用 I-8 surprise 检测。

### 7.3 影子评测与相关性闸门

1. 每任务留出 10% 演示（按物体实例/位置分层），不参与训练。
2. 生成 5 轴扰动版本；策略 rollout（离线动作误差）或短程闭环（仿真/代理）。
3. 指标：轴成功率、最差轴、32 任务平均、动作误差、180s 完成率。
4. 在 3 个代表任务上用单任务测试通道跑真实小样本（每任务 5–10 次），计算 Spearman。
5. **闸门**：Spearman ≥0.6 才把影子分数用于模型选择；否则只作诊断，避免自欺。

---

## 8. 验证协议 v10（E0–E21 继承；E22–E25 新增）

- E0–E19 同 R8（E16→A13；E17→A14；E18→A15；E19→A16/A18）。
- **E20 wrist/深度/带宽探针（继承，0.5 GPU·天）**：a) wrist 声明消融；b) 立体深度重建（SGBM vs 轻量学习式）；c) 带宽-延迟矩阵（相机路数×resize×stack），**新增位姿头精度列**。
- **E21 增益调度回放探针（继承，0.5 GPU·天）**：a) 固定参数/增益调度/检索式参数三臂；b) u_t 各维消融（新增 grasp_quality/disturbance/remaining_time/self_check）；c) θ_safe 兜底；d) 检索式 vs 手工表维护成本。
- **E22 DemoPose 离线+闭环（新，0.5–1 GPU·天）**：
  - 数据：8 任务子集 ~8k episodes / 3.5M 帧；标签管线 CPU 1 天。
  - 臂：VLA-only（BL-17）/ +辅助位姿 loss / +验证器 / +重试；头输入：头 RGB vs 头+腕 vs +深度。
  - 指标：位姿误差（cm/deg）、抓取成功率、单任务通道成功率、180s 完成率。
  - 闸门：A21；若闭环比 VLA-only 低，位姿头降级为仅验证器/重试。
- **E23 轴审计+影子评测（新，1 GPU·天 + 人工）**：
  - 臂：无增广 / 均匀增广 / 轴加权 / 轴加权+反事实；影子 vs 单任务通道。
  - 指标：轴成功率、最差轴、平均成功率、Spearman、增广伪影率。
  - 闸门：A22/A23；相关性不达标则影子仅诊断。
- **E24 跨任务位姿迁移（新，0.5 GPU·天）**：
  - 留一任务簇（拉链/精密/放置/动态）；任务条件 vs 任务无关；外观 vs 几何 affordance。
  - 指标：留出簇抓取成功率、位姿误差；闸门：零样本迁移 ≥ 基线-3pt，否则退回任务嵌入+少样本。
- **E25 官方 WLA 基线（新，资源依赖，8×H100 2–4 天）**：
  - 臂：zero-shot（BL-14）/ LoRA（BL-15）/ full；EE vs joint；±I-21/I-22。
  - 指标：32 任务平均成功率、180s 完成率、延迟；闸门：A24。
  - 若 LoRA 不达标，优先数据侧（I-21/I-22）而非全参。

---

## 9. 优先级矩阵 v10

| 优先级 | 创新点 | 确定性 | 预期影响 | 资源 | 闸门 |
|---|---|---|---|---|---|
| P0 | **I-21 DemoPose（新）** | 中高（标签已验证） | 高（抓取/精密/未见物体） | 低中 | E22 |
| P0 | **I-22 DemoAxis（新）** | 中（影子需验证） | 高（最差轴/平均成功率） | 低 | E23 |
| P0 | I-18 泛化增强（⑫轴覆盖+⑬最差任务+⑭位姿类型） | 高 | 高（五轴/跨任务） | 低中 | E15/E23 |
| P0 | I-11 增益调度治理层（吸收 I-13；u_t 扩展） | 高（理论成熟+全确定性） | 高（可信度+五轴） | 低 | E21 |
| P0 | I-10 测试时搜索（位姿验证+K 预算） | 高 | 中高（成功率优先） | 中 | E2/E21/E22 |
| P0 | I-5 交互可信度工程（180s/10runs/成功率主排序） | 高（官方条款） | 高 | 低 | E19/E20c |
| P0 | I-3 接触推断器（抓取事件监督） | 高 | 高（近场精细） | 低 | E11/E20a |
| P0 | I-6 相机声明与带宽预算（位姿头预算） | 高 | 中高（延迟底座） | 低 | E20 |
| P0 | I-12 多粒度检索（位姿键） | 高 | 高（消歧+验证） | 低中 | E9 |
| P0 | I-17 动作空间（EE 默认/joint 兜底） | 中高（EE 已文档化） | 高 | 中 | E14 |
| P1 | I-1 阶段化再标注（任务图谱底座） | 高 | 高 | 低 | — |
| P1 | I-4′ 检查点分层（位姿先验消费） | 中高 | 高 | 中 | E4 |
| P1 | I-8 世界模型双腿（离线教师/surprise） | 中 | 高 | 中高 | E17 |
| P1 | I-15 通道不对称蒸馏（位姿标签） | 中高 | 高 | 低 | E10/E11 |
| P1 | I-19 遥操作伪影挖掘（失败抓取负样本） | 高 | 中高 | 极低 | E16 |
| P1 | I-20 双臂协调（位姿头双臂） | 中高 | 高 | 低 | E18 |
| ~~P1~~ | ~~I-13 身体图式~~ | — | — | — | 并入 I-11 |
| ~~P3~~ | ~~I-16 情报~~ | — | — | — | 并入监控清单 |

变化 vs R9：新增 I-21/I-22（P0）；I-10 升 P0；I-13 并入 I-11；I-16 退役；I-18 深化⑫⑬⑭；I-17 从「joint 默认」改为「EE 可作 WLA 微调默认、joint 兜底」；I-5 对齐 180s/成功率主排序。活跃 16 项。

---

## 10. 风险登记簿 v10（增量，继承项略）

| 风险 | 影响 | 缓解 |
|---|---|---|
| **公开榜单是占位数据，真实信号缺失（F74）** | 无法靠榜单迭代；易误判难度 | 自建 I-22 影子评测 + 单任务通道；监控榜单上线；不引用占位分数 |
| **影子评测与真机不相关** | I-22 误导模型选择 | Spearman ≥0.6 闸门；不达标仅诊断；保留真实留出集 |
| **演示抓取标签偏置/噪声** | I-21 学错抓法 | 质量过滤（成功/单调/EE 有效/物体移动）+ I-19 负样本 + Pose6DAug/轴增广 |
| **增广伪影/物理不合理** | I-22 训练分布失真 | 人工复核 + 小规模消融 + 真实感约束；混合真实/增广 |
| **180s 超时（长时程任务）** | 直接判失败 | I-11 remaining_time + I-5 deadline + I-10 重试预算；早停/降级；成功率优先 |
| **官方 WLA 微调算力不足** | 无法验证 A24 | LoRA 优先；8×H100 短期租用；失败则数据侧差异化（I-21/I-22） |
| **EE 模式 pivot[7]/步骤分未确认** | I-17 选型风险 | EE 默认 + joint 兜底；pivot 保守；邮件/Discord 澄清；example_env 压测 |
| **「单模型」合规** | 被判违规 | 单 trunk + 辅助头；无任务专用 checkpoint；检索/调度离线静态 |
| **wrist 声明带宽超 deadline** | I-6/I-5 | E20c 矩阵；wrist 低分辨率（≤160×120）；声明静态故宁保守 |
| **深度重建分支延迟** | I-6③ | 小分辨率+蒸馏；失败退 RGB 直接回归接触/位姿头 |
| **增益调度表过拟合** | I-11⑨ | θ_safe 兜底 + 边界限制 + 检索增强；E21b 灵敏度消融 |
| **u_t 估计噪声** | I-11⑨ | 平滑滤波；低置信回落 θ_safe；日志事后审计 |
| **token/形状错误=零分** | I-5④ | 官方规范逐条断言；run_client 全流程日检 |
| **接口 v3 潜在变更** | I-6/I-3 | unibot_submission 监控；声明策略参数化一键切换 |
| （继承）热估计误判、日志开销、镜像手性、蒸馏口径、多端口互阻、检索延迟、规则文档需登录 | — | 同 R7/R8/R9 |

---

## 11. 下轮迭代议程

1. **先跑 E22/E23**（成本 ≤2 GPU·天）：E22 验证 DemoPose 自动标签与闭环增益；E23 验证轴增广/影子评测相关性。两者决定 I-21/I-22 的生死与降级路径。
2. **E24 跨任务位姿迁移**（0.5 GPU·天）：留一任务簇，验证「任务无关位姿头」是否成立；为 32 任务扩展提供依据。
3. **E25 官方 WLA 基线（gated）**：先申请/租用 8×H100，LoRA 优先；若不可行，用 BL-16 通用 VLA + 数据侧差异化。
4. **继承闸门**：E20/E21 续跑（wrist/深度/带宽/调度）；E16→A13；E17 sim 数据审计；E10 通道审计；E15 轴级记分卡；E9 检索原型（补位姿键）。
5. **规则/情报**：飞书规则全文、`action.pivot[7]`、步骤分公式、reset 时限、腕部硬件版本、N 机器人数量、榜单上线时间；渠道邮件 + Discord + GitHub issue。
6. **监控**：leaderboard/runs 是否从占位切真实；unibot_submission 是否 v3；unifolm-wla/unifolm-vla 更新；unitree_sim_isaaclab_usds 卡片填充；HF 新数据集。

---

**本轮结论（最值得押注的一句话）**：当前最值得押注的是 **I-21「演示驱动的抓取/交互位姿先验」+ I-22「五轴演示配方与离线影子评测」的组合**——用 32k 条真机演示零成本抽取抓取事件与 SE(3) 位姿标签，训练与官方 UnifoLM-WLA 共享 trunk 的轻量位姿头，并用轴对齐的演示增广/留出评测把看不见的测试分布变成可日更的离线信号；它直接服务成功率主指标，且不需要新增真机采集。
<!-- ARTIFACT:END -->