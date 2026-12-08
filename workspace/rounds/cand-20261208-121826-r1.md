# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V1 参赛创新研究（r7 · 第 7 轮）

**本轮灵感词**：少样本学习 / 本体感知 / 惯性测量单元
**一句话结论**：「惯性测量单元」的字面版被本轮数据核查直接杀死（评测端 obs 目录与数据集全量 features 双重确认均无 IMU 通道，F27/F28），「少样本学习」的字面版（测试时 K-shot 微调）被规则禁止（在线学习/跨 episode 记忆默认禁止），「本体感知」的字面版 v2/v3 已部分使用——但三个词降维后汇成同一条主线：**给 v3 补上"信号层"**。v3 的结构层（任务族 × 技能词表 × 训练配方）解决"会做事"；本轮三个新模块解决"知道自己没做到、被碰了、以及怎么借别人演示的看头"：**PRP 本体接地**（官方 `obs_delta_indices` 多帧堆叠 → 差分出速度/加速度"虚拟惯性特征"；无力/触觉传感器下的抓空/卡阻/接触检测器，喂给 SKL 退出条件与 HTP 恢复决策）、**FSC 少样本上下文**（"少样本"从测试时微调降维为 in-context 条件化：训练期支持集条件 + 推理期静态检索库压缩 token，单模型前向、无参数更新，合规——ContextFlow/RA-VLA/JEDI 三篇 2026 论文背书）、**DSB 扰动哨兵**（IMU 的功能等价物：本体尖峰 + EE 跟踪误差 + 视觉剧变的 2/3 一致性检测，触发冻结→重观察→回退重入，补上五类泛化轴中唯一没有显式模块的"人为干扰"）。
**与上一轮的关系**：v3 的 SKL/MTR/RAM-CX/TFE/XPD/WBX 与 v2 的 S3P/PES/HTP/LWA/LAG/OCP 全部保留；本轮不换骨架、不引入重训练架构，新增事实 F26–F32；PRP/SKL/RAM-CX/LWA 四处交叉升级，FSC 复用 RAM-CX 索引（零重复建库）。

## 0. 先做减法：字面版为什么被剪

| 灵感词字面版 | 判定 | 依据（本轮核查 2026-12-08） |
|---|---|---|
| 读取 IMU 原始数据（加速度计/陀螺仪） | **剪（两端无数据）** | 评测端 obs 目录全列表（README §2 本轮全文复读）只有 4 路图像 + 7 组状态 + language，无 imu/gyro/acc 键；数据集 info.json 全量 features（本轮首次完整核读）同样无 IMU。G1 真机有 IMU 但被接口截断，物理上拿不到。 |
| 测试时少样本微调 / K-shot 在线适配 | **剪（规则）** | 跨 episode 持久记忆与在线学习默认禁止（r4 FAQ 边界，事实不变）。降维为"in-context 条件化"：检索演示作为模型输入、单次前向、无参数更新（RA-VLA：training-free adaptation 先例，ICML 2026）。 |
| 纯本体盲操作技能（Blind Skateboarder 式） | **剪** | 32 任务全部需要视觉定位/识别（分拣/排列/插接），纯本体不成立；但"接触丰富阶段本体比视觉可靠"的思想保留，落进 F3 插接族的退出条件。 |
| 全身虚拟 IMU（从腿关节+腰关节二次差分躯干加速度） | **降级** | lower_body 是关节角非躯干位姿，二次差分噪声大且无明确下游；只保留 EE 层差分（噪声低、任务直接相关）。 |

三问过滤器复核：PRP/FSC/DSB 均 ① 只依赖 obs 与 `get_action`（检索库/演示统计均为训练期静态资产）② 固定 chunk、30Hz 串行下可工作 ③ 180s/10 trials 内可验证。全部通过。

## 1. 事实更新（检索日 2026-12-08）

| # | 更新 | 来源 |
|---|---|---|
| F26 | 榜单页直读仍"Coming Soon"（页面骨架含"按平均成功率与步骤分综合排序、可按用户/模型/任务筛选"字样，无数据行）；总榜未开，无头部方案可析，沿用已固化背景（榜首 <30%）。 | [Leaderboard](https://unibot.unitree.com/leaderboard.html) |
| F27 | 接口 README 全文复读：**评测端 obs 目录完备列表 = 4 路图像（cam_left/right_high + cam_left/right_wrist，480×640）+ left_arm[7] / right_arm[7] / left_ee_pose[6] / right_ee_pose[6] / left_gripper[1] / right_gripper[1] / lower_body[15] + language，无 IMU**；**`obs_delta_indices` 官方支持多帧历史堆叠**（偏移 ≤0、严格递增、不足补首帧，例 `[-10,-5,-2,0]`）——差分动力学特征有官方接口落点；`obs_delta_indices` 的键决定哪些 obs 被传输（按需声明）。 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读 2026-12-08） |
| F28 | 数据集 info.json 全量 features 首次完整核读：**无 IMU 原始通道**；但含 v6 未记录的通道——`state_torso[6]`（躯干位姿 x,y,z,rpy，G1 状态估计器输出=IMU+腿里程计融合）、`state_d435[6]`（D435 位姿）、`left/right_ee_pose_gripper_torso[6]`（躯干系 EE 位姿）、`gripper_controls[4]`（遥操作 trigger/squeeze 输入痕迹）、`action.base_command[4]`/`action.pivot[7]`/`waist_action_joint[3]`（与 r6 记录一致）。HangCup 单仓库：**1,043 episodes / 194,564 帧 / 30fps / LeRobot v3.0**；头部立体对 rectified（内参/畸变/外参齐全）；Dex1 夹爪 5.5–0.0（开→闭）。 | [G1_Dex1_HangCup info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json)、[README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md) |
| F29 | **ContextFlow**（[arXiv 2609.06852](https://arxiv.org/abs/2609.06852)，ECCV 2026）：flow-matching 框架内的 in-context imitation；perceiver 式多模态上下文压缩器把视觉+**本体**+动作演示序列蒸馏为紧凑 latent；LIBERO 未见任务配置上超 ICRT 35pp、追平任务专属微调的 π₀。FSC-I 的架构模板。 | arXiv 2609.06852 |
| F30 | **RA-VLA**（[arXiv 2608.25585](https://arxiv.org/abs/2608.25585)，ICML 2026）：检索增强 VLA 的 training-free test-time adaptation，行为对齐检索解决"上下文→动作"的适配瓶颈；**JEDI**（[2610.40356](https://arxiv.org/abs/2610.40356)）：演示压缩 latent slots、many-shot 上下文、预测查询 episode 未来关键帧；**MatchingPolicy**（[2608.16715](https://arxiv.org/abs/2608.16715)）：对应关系驱动的跨对象 in-context learning，少样本泛化到未见物体实例与语义类别。三者共同支撑 FSC 的合规边界（单模型前向内完成适配）与未见物品轴机制。 | arXiv（摘要直读 2026-12-08） |
| F31 | **IMPEL**（[arXiv 2611.37025](https://arxiv.org/abs/2611.37025)）：从视觉语言特征+**本体感知**显式预测 body-part engagement（各部位参与度+手的接触状态）作为动作头先验——仿真 74.3%（超 Ψ₀ 5pp）、**真实 G1 八任务 69.4%（+14.4pp）**；**RT²C**（[2611.38170](https://arxiv.org/abs/2611.38170)）：冻结骨干+轻量反射模块在 chunk 内每步用最新本体/触觉反馈重去噪滑动窗口动作——chunk 内闭环不需要等下一次 get_action；**CAP**（[2611.38921](https://arxiv.org/abs/2611.38921)）：从 live controller state 闭式导出可行动作集并投影（peg insertion 力约束）。 | arXiv（摘要直读 2026-12-08） |
| F32 | **WACO**（[arXiv 2611.24360](https://arxiv.org/abs/2611.24360)）：少样本 VLA 的隐形杀手是 camera/base 外参漂移——"被碰过的三脚架/挪过几厘米的基座"让策略伸手到错的位置；用臂 FK 做度量标定靶+静态场景做世界锚即可自标定。G1 扰动背景：**HULK**（[2610.08970](https://arxiv.org/abs/2610.08970)，130N 躯干推扰）、**ReACT**（[2611.13929](https://arxiv.org/abs/2611.13929)，单手负载的速度跟踪偏差）、**ResGAC**（[2610.09479](https://arxiv.org/abs/2610.09479)，G1 真机 peg-in-hole 90% vs SONIC 50%）。 | arXiv（摘要直读 2026-12-08） |

**事实边界不变**：总榜未开、逐任务步骤分权重未拿到、N/标定/GPU 未公布、跨 episode 持久记忆默认禁止。

## 2. 三个灵感词的接口化转译

### 2.1 「本体感知」→ PRP：43 维本体里藏着的三个未开发信号

接口给了 43 维本体（双臂 14 + 夹爪 2 + EE 位姿 12 + lower_body 15），v2/v3 只把状态当普通输入。降维后的三个信号：

1. **PRP-D 差分动力学特征**：`obs_delta_indices` 官方支持历史堆叠（F27），把 `ee_pose`[6]、`arm`[7]、`gripper`[1] 的堆叠帧差分成速度/加速度/角速度通道——**"虚拟 IMU"的本体版本**，30Hz 下 EE 位姿是状态估计量、噪声低于真 IMU，训练（数据集同构 30fps）与评测同构，零新数据。
2. **PRP-C 接触/抓取状态检测器（无力传感器代理）**：①`holding ≈ (gripper_cmd < τ) ∧ (gripper_pos > cmd + ε)`——命令闭合但开口被物体撑住 = 抓到了，完全闭合仍无缝隙 = 抓空；②`jam ≈ ‖pose_cmd_{t-k} − pose_obs_t‖` 持续超演示同相位 p99——位置伺服的跟踪误差即外力/卡阻代理；③本体加速度尖峰 = 碰撞事件。三个信号喂给 SKL 技能退出条件（grasp→holding 确认才 transport；insert→jam 触发 back-off 重试）与 HTP 决策（抓空→回退 approach；卡阻→退 2cm 重对准 ≤3 次）。Blind Skateboarder（2612.11084）"接触驱动的交互感知"与 DexFIT/M-TaSA 的概念背书：接触状态可以从运动学代理读出。
3. **PRP-G 躯干/重力先验**：数据集 `state_torso.rpy` 提供躯干姿态分布（F28），评测端虽不下发 torso 位姿，但可用 lower_body（腿+腰）+ ee_pose.rpy 推断躯干倾斜等级——PourOutMedicine（倒液）等任务的姿态参考，弱需求并入 WBX 统计。

**先验证后依赖**：夹爪 gap 信号与 EE 跟踪误差信号的有效性取决于底层伺服刚度（太硬则 pos≈cmd，无信息）——E18/E19 用数据集统计先行验证，不过门则 PRP-C 只保留可用的子信号。

### 2.2 「少样本学习」→ FSC：从"测试时微调"降维到"in-context 条件化"

字面版被规则剪（§0），但"少样本"的两种合法形态：

1. **FSC-T 支持集条件训练（训练期改动，推理零成本可关）**：训练时以 p=0.5 启用支持集——从同任务（70%）/同族同技能（30%）抽 K∈{0,1,2,4} 个演示片段（按 episode 索引隔离，绝不含当前 episode），perceiver 压缩为 M=8 个上下文 token 拼进 VLM 输入；K=0 时用可学习 null token（支持集 dropout）。模型学会"看演示做事"→ 低数据任务借高数据任务的结构，且直接教模型"从演示推断物体/位姿/方法变化"——这正是**未见物品轴**（0 演示泛化）所需的核心能力（MatchingPolicy/F30）。
2. **FSC-I 推理上下文（依赖 RAM-CX 静态库，零重复建库）**：推理时常驻 K=4 近邻演示上下文（库=训练演示静态资产）；RAM-CX 检索距离中位数超阈（疑似未见配置）→ 上下文自然成为主要行为依据，K=0 训练过的模型也不会因无上下文而崩。与 RAM-CX 的分工：RAM-CX 把检索结果当**动作候选**（行为回退），FSC 把检索结果当**模型输入**（上下文学习）——机制正交，共享同一 FAISS 索引。

合规论证：检索库训练期静态、无跨 episode 状态、单 checkpoint 单模型、无参数更新——三问过滤器通过；与 RA-VLA"training-free adaptation"同一形态。赛前向组委会书面确认"检索演示作为模型输入"的条款解读一次（与 TFE 的"单模型"确认合并为一个 TODO）。

### 2.3 「惯性测量单元」→ DSB：IMU 的功能等价物 = 人为干扰轴的哨兵

IMU 在操作里的两大经典功能——扰动检测与重力参考——降维后：

1. **扰动检测（DSB，主功能）**：五类泛化轴中，位置变化/干扰物/背景/未见物品都有显式模块（LAG/S3P/OCP/FSC），唯独"人为干扰"（推机器人/碰桌面/挡视线/挪物体）没有。IMU 不可得（F27/F28），但其功能可由三路信号等价：z1=本体加速度尖峰（PRP-D）、z2=EE 跟踪误差突增（PRP-C）、z3=头部相机帧差能量突增（PES 已有）——**2/3 一致性投票**出扰动分，触发 HTP 恢复序列：作废当前 chunk → 冻结 0.5s → 重观察（OCP 重检测+位姿刷新）→ 回退到最近可重入节点。HULK/ReACT 佐证 G1 扰动语义的真实性。
2. **重力参考（并入 PRP-G/WBX，弱功能）**：如 2.1.3。

训练侧：DSB v1 = 纯部署层规则（零训练，阈值从演示统计标定）；v2（可选）= 用 S3P 物理扰动语法 + 演示中天然失误片段训练轻量扰动分类器。P1 先做 v1。

## 3. 创新点清单 v7（在 r6 基础上增删改，每项含动机/差异/可行性/资源/步骤/风险）

| ID | 创新点 | 动机（瓶颈） | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 优先级 |
|---|---|---|---|---|---|---|---|---|
| **PRP**（新增） | 本体接地：差分动力学特征（PRP-D）+ 无力传感器接触/抓空/卡阻检测器（PRP-C）+ 躯干先验（PRP-G） | 榜首 <30% 的最大失分模式是"抓空继续搬/卡阻硬怼/插接失败不重试"——BC 策略不知道自己没做到（F27/F31） | v2/v3 本体只当普通输入；PRP 把 obs_delta_indices 的官方堆叠能力用满，检测信号直接接 SKL 退出条件与 HTP 恢复——零新数据、零架构改动 | 高 | 演示统计+阈值标定 1 人×3 天；E18/E19 验证 1 卡×1 天 | ① 数据集统计（gap/跟踪误差分布） ② 差分特征通道接入 ③ 检测器标定 ④ SKL/HTP 接线 ⑤ 消融 | 伺服太硬致信号无信息→E18 先行验证，无效子信号剔除；差分噪声→中值滤波+跨度差分 | **P0** |
| **FSC**（新增） | 少样本上下文：FSC-T 支持集条件训练 + FSC-I 推理检索上下文（压缩 token 常驻） | 未见物品轴（0 演示）是平均成功率的最大拖累之一；BC 模型无从借演示（F29/F30） | RAM-CX 用检索做动作候选；FSC 用检索做模型输入——机制正交、共享索引；K=0 null token 保证无上下文退化 | 中高 | FSC-T 1 人×1 周+8 卡×4–6 天重训；FSC-I 压缩器 1 人×4 天+1 卡×1 天 | ① 上下文压缩器（perceiver，M=8） ② 支持集采样+dropout 重训 ③ 推理常驻接入 ④ 延迟复核（超门切"疑似未见才启用"） ⑤ E20/E21 消融 | 上下文 token 延迟 +8~15%（唯一显著增量）→ 门控回退；条款解读→赛前确认 | P1 |
| **DSB**（新增） | 扰动哨兵：z1 本体尖峰 + z2 跟踪误差 + z3 视觉剧变的 2/3 融合 → 冻结-重观察-回退 | "人为干扰"轴无显式模块（LWA 只是隐式仲裁）；IMU 字面版两端无数据（F27/F28） | v1 纯部署层规则、零训练；恢复动作复用 HTP 重入语义（r5 已有）——不加新状态 | 高 | 1 人×3 天（阈值标定+接线）；零训练 | ① 三路信号标准化（演示 p99 阈值） ② 2/3 投票 ③ HTP 恢复序列 ④ 合成扰动留出评测 | 误报（正常快速运动）→ 2/3 一致性+速度门+恢复动作保守（freeze→re-observe，不粗暴重置） | P1 |
| SLF（LAG 升级） | 自标定校验：臂 FK 度量靶 + 头部立体对一致性检查，逐 episode 检测标定漂移 | 少样本域差异的防守面：N 台评测机的手眼标定差异/碰撞漂移是 WACO 指出的隐形杀手（F32） | WACO 思想转化：检测到漂移→视觉-本体融合权重移向本体+动作幅度收缩（保守模式） | 中 | 1 人×3 天 | ① FK-立体对一致性指标 ② 漂移检测阈 ③ 保守模式开关 | 指标本身对漂移不敏感→只用一次自检记录进 LAG 面板，不强依赖 | P2 |
| SKL（升级） | 技能退出条件接 PRP-C：grasp→holding 确认、insert→jam 检测、place→支撑面接触 | r6 词表已有 16 技能与检测信号列，但信号源全是视觉代理（PES/OCP） | PRP-C 提供第二信号源（本体），插接族 F3 退出条件双信号化 | 高 | 并入 PRP 工作量 | ① 退出条件双信号化 ② E12b 复测 | 本体信号无效→退回纯视觉代理（现状） | **P0** |
| RAM-CX（升级） | 检索键加 PRP-D 差分特征（技能相位判别）；索引同时服务 FSC-I | 相位判别目前靠视觉特征，接触丰富阶段本体差分更可靠（F31） | 索引重建一次，键向量 +64 维 | 高 | 1–2 卡×0.5 天重建 | ① 键扩展 ② 重建 ③ E14 复测 | 本体特征跨机器人分布漂移→键加权降权 | P1 |
| LWA（升级） | 仲裁特征加 contact 状态与扰动分 | 检索回退与 VLA 输出的仲裁目前无接触/扰动上下文 | 特征拼接级改动 | 高 | 并入 PRP/DSB | ① 特征拼接 ② E 复测 | — | P1 |
| MTR/S3P/PES/HTP/LAG/OCP/TFE/XPD/WBX（保留） | 同 r6 | 同 r6 | S3P 扰动语法新增"物理扰动"类（供 DSB v2 训练，可选）；WBX 的 pivot 统计脚本与 PRP 统计合并执行 | 同 r6 | 同 r6 | 同 r6 | 同 r6 | 同 r6 |

**剪除记录**：真 IMU 通道、测试时微调、纯本体盲操作、全身虚拟 IMU（本轮 §0）；无 v6 项被删，SKL/RAM-CX/LWA/SLF 为升级。

## 4. 交叉合成：PRC-VLA v4 一页图

```text
数据层  S3P（场景+物理扰动语法） × XPD（外部语料，门控）
            │ 训练分布：MTR（族平衡+难度过采样+噪声条件化权重）
            │ + FSC-T 支持集条件（K∈{0..4} dropout）           【新·少样本】
感知层  PES（伪事件） + OCP（对象中心） + lower_body【WBX】
            │ + PRP-D 差分动力学（速度/加速度通道，官方堆叠）  【新·本体】
            │ + PRP-C contact 状态（holding/grasp_empty/jam）  【新·本体】
            │ + DSB 扰动分（z1∧z2∧z3 2/3 投票）                【新·IMU 等价】
决策层  HTP-SKL：族级图 × 16 技能词表；退出条件双信号化（视觉+本体）
            │ + DSB 恢复序列（冻结→重观察→回退重入）
架构层  TFE（可选 MoE）；动作头先验可引入 engagement（IMPEL 思想，P2 观察）
条件层  FSC-I：K=4 检索演示 → perceiver 压缩 M=8 token 常驻进 VLM   【新·少样本】
仲裁层  LWA（+contact/扰动分） ←→ RAM-CX（键+PRP 特征，族内优先门控）
执行层  臂/夹爪 + pivot 钳位【WBX】+ RT²C 式 chunk 内反射（P2）
            │ + SLF 自标定校验（漂移→保守模式）
部署层  LAG：N 端口、延迟与动作统计监控（README §5–§6）
```

一句串联：**结构层让模型会做事（v3），信号层让模型知道自己没做到、被碰了、还能借别人的演示看一眼（v4）——排行榜上从 30% 往上走的每一分，大概率先来自"不再重复明显失败"。**

## 5. 一句话押注

**本轮最值得押注的是 PRP 本体接地——它零新数据、零架构改动、一天内可用数据集完成信号有效性验证（E18），直接打在"抓空/卡阻/插接失败"这个 30% 成率的最大失分模式上，并顺手把 SKL 退出条件、HTP 恢复、LWA 仲裁、RAM-CX 检索键四个既有模块全部升级；FSC-T（支持集条件训练）是次优押注，直攻未见物品轴但需要一次重训。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PRC-VLA v4 产物：信号层（PRP × FSC × DSB）（r7）

## 0. 版本定位与一句话

**PRC-VLA v4 = v3（结构层：SKL/MTR/RAM-CX/TFE/XPD/WBX + S3P/PES/HTP/LWA/LAG/OCP）+ 信号层**：**PRP**（本体接地：差分动力学特征 + 无力传感器接触检测）、**FSC**（少样本上下文：支持集条件训练 + 检索演示 in-context token）、**DSB**（扰动哨兵：IMU 功能等价物，人为干扰轴显式化）。v3 的族/技能/配方全部保留，本轮改动集中在感知条件与部署逻辑，除 FSC-I 的上下文 token 外全部推理近零成本。

一句话：**v3 让模型会做事，v4 让模型知道自己没做到、被碰了、还能借演示看一眼——失分模式从"看不见的失败"变成"可检测、可恢复的失败"。**

## 1. 事实依据（复核日 2026-12-08）

| 事实 | 对 v4 的影响 | 来源 |
|---|---|---|
| 评测端 obs 目录完备列表（4 图像 + 7 状态组 + language），**无 IMU**；`obs_delta_indices` 官方支持多帧历史堆叠（偏移 ≤0、严格递增、不足补首帧），键决定传输集合 | PRP-D 有官方接口落点；IMU 字面版被杀 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读） |
| 数据集 info.json 全量 features：**无 IMU**；`state_torso[6]`/`state_d435[6]`/`*_torso[6]`/`gripper_controls[4]` 为 v6 未记录通道；HangCup 1,043 ep / 194,564 帧 / 30fps / LeRobot v3.0；Dex1 5.5–0.0（开→闭） | PRP 差分与统计标定训练-评测同构；PRP-G 用 state_torso 分布 | [info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json)、[README](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md) |
| 榜单仍 Coming Soon；总榜未开，无头部方案可析（沿用榜首 <30% 背景） | 策略仍以"基础可靠性"为主轴 | [Leaderboard](https://unibot.unitree.com/leaderboard.html) |
| ContextFlow（2609.06852，ECCV 2026）：flow-matching ICIL + perceiver 多模态上下文压缩，LIBERO 未见配置 +35pp | FSC-I 架构模板 | arXiv 2609.06852 |
| RA-VLA（2608.25585，ICML 2026）：检索增强 training-free 适配；JEDI（2610.40356）：压缩 many-shot；MatchingPolicy（2608.16715）：对应关系跨对象 ICL | FSC 合规边界（单模型前向）与未见物品机制 | arXiv 摘要直读 |
| IMPEL（2611.37025）：本体+视觉 → body-part engagement 先验，真实 G1 69.4%（+14.4pp）；RT²C（2611.38170）：chunk 内本体反射闭环；CAP（2611.38921）：闭式动作投影 | PRP 有效性佐证；chunk 内反射（P2）；执行层安全 | arXiv 摘要直读 |
| WACO（2611.24360）：外参漂移是少样本 VLA 隐形杀手，FK 自标定；HULK（2610.08970）/ReACT（2611.13929）/ResGAC（2610.09479）：G1 扰动与跟踪背景 | SLF（LAG 升级）；DSB 语义 | arXiv 摘要直读 |

## 2. PRP：本体接地（P0，零新数据）

### 2.1 PRP-D 差分动力学特征

```python
# metadata：利用官方 obs_delta_indices 历史堆叠（F27）
OBS_STACK = {
    "observation.state.left_ee_pose_gripper_base":  [-9, -6, -3, 0],   # (4,6)
    "observation.state.right_ee_pose_gripper_base": [-9, -6, -3, 0],
    "observation.state.left_arm":  [-6, -3, 0],                        # (3,7)
    "observation.state.right_arm": [-6, -3, 0],
    "observation.state.left_gripper":  [-6, -3, 0],                    # (3,1)
    "observation.state.right_gripper": [-6, -3, 0],
    "observation.state.lower_body":    [-3, 0],                        # (3,15)→(2,15)
}

def prp_diff(stacked, dt=1/30):
    # ee_pose: 速度(3帧跨度平滑) + 加速度(跨跨度差分)
    v   = (s[-1] - s[-3]) / (3*dt)                 # 平滑速度，抑单帧噪声
    a   = (v_t - v_{t-3}) / (3*dt)                 # 加速度（EE 层）
    w   = rot_rate(s[-1].rpy, s[-3].rpy, 3*dt)     # 角速度
    return concat(v, a, w)                          # 每臂 ~15 维，双臂 30 维
```

- 训练侧：数据集同构 30fps，直接对 `state` 序列做相同差分（含数据集独有 `state_torso`，可离线监督评测端近似的 torso 倾斜等级）。
- 滤波：3 帧跨度中值+均值复合；关节角一阶差分即可，不二次差分（§0 降级决定）。
- 通道拼接进 VLM 输入特征（与 PES.sig、lower_body_feat 并列）。

### 2.2 PRP-C 接触/抓取状态检测器（无力传感器代理）

```python
def contact_state(x, stats):                       # stats = 演示统计（离线标定）
    holding    = (cmd_grip < stats.tau_closed) and \
                 (obs_grip  > cmd_grip + stats.eps_gap)     # ① 开度被撑住=有物
    grasp_empty = (cmd_grip < stats.tau_closed) and \
                 (obs_grip  <= cmd_grip + stats.eps_gap)    # 完全闭合=抓空
    e_t = norm(pose_cmd[t-k] - pose_obs[t])                # ② EE 跟踪误差
    jam = e_t > stats.track_p99[phase] for 5 consecutive steps
    spike = max(|a|) > stats.acc_p999                       # ③ 碰撞尖峰
    return dict(holding, grasp_empty, jam, spike)          # 状态机输出
```

- **伪标签标定（E18/E19）**：夹爪 gap 的有效性用数据集验证——抓取相位统计 `(cmd − pos)` 分布：若存在"撑住"持续 gap（伺服堵转读数停在接触点）→ 信号有效；若 pos≈cmd 恒成立 → 剔除，仅保留跟踪误差+尖峰；若两者都无信息 → PRP-C 整体降级为 PES 视觉代理（现状回退，无损失）。
- 接线：①SKL 退出条件双信号化（`grasp` 退出 = holding 确认；`insert` 运行中 jam → back-off 2cm 重对准 ≤3 次；`transport` 前置 = holding）；②HTP 决策（grasp_empty → 回退 approach 节点重抓）；③LWA 仲裁特征；④RAM-CX 检索键 +PRP 特征（接触丰富相位判别）。

### 2.3 PRP-G 躯干先验（并入 WBX 统计）

数据集 `state_torso.rpy` 分布 → torso 倾斜等级聚类；评测端用 lower_body（腰）+ ee_pose.rpy 推断近似等级，作为 PourOutMedicine 等姿态敏感任务的辅助特征。弱需求，不设独立实验门。

## 3. FSC：少样本上下文（P1，一次重训）

### 3.1 FSC-T 支持集条件训练

```python
def build_support(task, skill, exclude_ep, K):
    pool = ram_cx.index.query(skill=skill, family=task.family, k=64)
    pool = [p for p in pool if p.ep != exclude_ep]          # episode 隔离
    same_task = [p for p in pool if p.task == task][:int(0.7*K)]
    same_fam  = [p for p in pool if p.task != task][:K-len(same_task)]
    return same_task + same_fam                              # K∈{0,1,2,4}

# 训练循环（MTR 权重叠加在 batch 采样层，互不冲突）
p_on = 0.5; K = rng.choice([0,1,2,4], p=[.25,.25,.25,.25]) if rng < p_on else 0
ctx_tokens = perceiver_compress(support_clips, M=8) if K>0 else NULL_TOKEN
loss = fm_loss(model(obs, lang, subgoal, context=ctx_tokens), a_star)
```

- 支持片段 = 近邻演示的（关键帧图像对 + 8 帧动作摘要 + 技能标签），perceiver 压缩为 M=8 token（ContextFlow 模板，F29）。
- K=0 null token：模型学会"无演示靠自己"，推理端允许任意退化。
- 与 MTR 的关系：MTR 管 batch 采样权重（族/难度/噪声级），FSC 管 batch 内上下文构造——正交可叠加。

### 3.2 FSC-I 推理上下文与延迟

- 推理常驻 K=4（与训练 p=0.5 分布对齐，训练见过 K=0 故无上下文也不崩）；复用 RAM-CX FAISS 索引（零重复建库）。
- 延迟：压缩器 ~2-3ms + VLM 额外 8 token（前向 +8~15%，唯一显著增量）。**预算复核门（E21）**：p99 ≤300ms 维持则常驻；超门 → 切"疑似未见才启用"门控（检索距离中位数 > 阈 → 挂上下文，否则 NULL）。
- 分工不变：FSC 提供模型输入条件；RAM-CX 动作候选与 LWA 仲裁照旧。

### 3.3 合规论证

检索库=训练演示静态资产（r4 边界不变）；无跨 episode 状态（reset 清空 ctx）；单 checkpoint 单模型（上下文是输入不是参数）；无测试时梯度。TODO：与组委会书面确认"检索演示作为模型输入"条款（与 TFE"单模型"确认合并一次提交）。

## 4. DSB：扰动哨兵（P1，v1 零训练）

```python
def disturbance_score(x, stats):
    z1 = x.prp.acc_spike            > stats.acc_p999            # 本体尖峰
    z2 = x.prp.track_err_jump       > stats.track_p99_jump      # 跟踪误差突增
    z3 = self.pes.frame_diff_energy > stats.pes_p999            # 视觉剧变
    fired = (z1 + z2 + z3) >= 2                                  # 2/3 一致性
    return fired

# HTP 恢复序列（复用 r5 重入语义，无新状态）
if dsb.fired:
    truncate_current_chunk(); freeze(0.5s)
    ocp.re_detect(); htp.retreat_to_reentrant_node()             # 重观察→回退
```

- 阈值全部从演示统计标定（p99/p999），正常快速运动（速度门）与单信号毛刺不触发。
- v1 = 纯部署规则；v2（可选，P2）= S3P"物理扰动"语法（合成本体冲击帧+物体位移）+ 演示天然失误片段训练轻量分类器，仅当 v1 留出评测误报率 >10% 时启动。
- 评测语义："人为干扰"trial 中，恢复成功率（受扰后仍完成）是步骤分与成功率的直接保卫战。

## 5. 集成伪代码：get_action（v3 → v4 diff）

```python
class PRCPolicyV4(PRCPolicyV3):
    def __init__(self):
        super().__init__()
        self.prp = PRP(load_demo_stats())          # 差分+接触检测（E18/E19 标定）
        self.dsb = DisturbanceSentinel(self.prp)   # v1 规则版
        self.fsc = FSCContext(K=4, M=8, bank=self.ram_cx.index)

    def get_action(self, obs):
        x = self.preprocess(obs)                   # + PRP-D 差分通道（官方堆叠）
        pes = self.pes(x)
        x.feat = concat(x.feat, pes.sig, x.lower_body_feat, x.prp_diff)

        contact = self.prp.contact_state(x)        # PRP-C：holding/grasp_empty/jam
        if self.dsb.fired(x):                      # DSB：2/3 投票
            self.htp.handle_disturbance()          # 冻结→重观察→回退重入
            return self.safe_hold()

        if self.episode_start:
            self.task, self.family = self.anchor_task(obs["observation.language"])
            self.ctx = self.fsc.build(self.task, x)     # K=4 压缩 token（静态库）

        decision, node = self.htp_decide(x, pes, contact=contact)   # SKL 退出双信号
        if decision != "advance": return self.dispatch(decision, node, x)

        a_vla = self.model.predict(x, phase=node.skill_id,
                                   subgoal=f"{node.skill_id}|{node.object_slot}",
                                   context=self.ctx)         # FSC-I 常驻

        cands = [a_vla]
        if self.retrieval_enabled(node):
            pool = self.retrieve_cx(x, node, self.task)      # 键+PRP 特征
            if pool: cands.append(self.ram_gate(x, pool))
        a = cands[0] if len(cands) == 1 else self.arbitrate(x, node, cands, contact)

        a = self.smooth_and_clip(a, x)
        return self.assemble(a, pivot=self.pivot_out(a, x, node))    # WBX 不变
```

**延迟预算复核（T_a=25）**：PRP 差分+检测 <2ms；DSB <1ms；FSC 压缩 ~3ms + VLM +8~15%（唯一显著项，E21 门控回退）；其余同 r6。p99 目标维持 <300ms（LAG 门不变）。§6 延迟/动作统计公示条款：所有新增信号是 obs 内计算，不改变动作统计形态；DSB 触发时的 freeze 会使 chunk 间隔出现 0.5s 停顿——属"异常交互模式"风险点，freeze 时长压到 0.3s 并在文档中说明其恢复语义（LAG 面板监控该停顿频率）。

## 6. 实验矩阵（v4 新增 E18–E22；E1–E17 同 r6）

| # | 实验 | 目的 | Go/No-Go 门 |
|---|---|---|---|
| E18 | PRP 信号有效性 | 数据集统计验证：夹爪 gap 分布、EE 跟踪误差分布、差分信噪比 | gap 存在"撑住"分布（双峰）或跟踪误差在接触相位显著抬升（p<0.01）→ PRP-C 保留对应信号；全无信息 → PRP-C 降级视觉代理 |
| E19 | PRP-C 检测精度 | 抓空/卡阻判定 vs 伪标签（后续相位是否完成搬运） | 抓空检测 ≥90% 精度、卡阻 ≥75%；SKL 退出双信号后 E12b 步骤分 +3 |
| E20 | FSC-T 支持集条件 | +上下文 vs K=0 训练 | 未见物品轴留出 +≥3pp；同任务轴不回退 >1pp |
| E21 | FSC-I 推理上下文 | 常驻 vs 门控 vs 关闭 | 未见物品 +≥2pp 且 p99 延迟增量 ≤15%；超门切门控，再超关 FSC-I |
| E22 | DSB 扰动恢复 | 合成扰动注入留出 trial（推/碰/挪物体三类） | 恢复成功率 ≥ 基线 +5pp；正常 trial 误触发率 <2%；freeze 停顿频率 LAG 面板可见且可解释 |

**消融顺序更新**：基线 → +MTR → +SKL/HTP（含 PRP-C 接线）→ +S3P → +PES → +PRP-D → +RAM-CX → +FSC（T→I）→ +DSB → +LWA → +TFE（过门才开）→ +WBX → +LAG/SLF 调优。每步留 checkpoint，不过门即回退（r4 §9.3 不变）。

## 7. 风险与回退（v4 增量）

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| 夹爪/跟踪误差信号无信息（伺服太硬） | PRP-C 落空 | E18 先行验证；子信号独立保留 | PRP-C 降级视觉代理（现状，无损失） |
| 差分噪声放大 | 特征有害 | 3 帧跨度中值+均值复合滤波；仅 EE 层差分 | 去掉 PRP-D 通道 |
| FSC 上下文延迟超门 | p99 破线 | M=8→4；"疑似未见才启用"门控 | K=0（null token 训练过，退化安全） |
| FSC 条款解读争议 | 合规风险 | 静态库/无梯度/单模型三要素文档化；赛前书面确认 | 关 FSC-I（FSC-T 仍在训练期内，不受影响） |
| DSB 误报 | 正常 trial 被打断 | 2/3 一致性+速度门+演示 p99 阈值 | 关 DSB（P1 可选模块） |
| DSB freeze 停顿被 §6 判为异常交互 | 公示形象 | 停顿 ≤0.3s+文档说明+LAG 面板监控 | 取消 freeze，仅截断+回退 |
| SLF 自检不敏感 | 无效防御 | 只做记录不强依赖 | 保留为 LAG 面板观测项 |

## 8. 资源与时间增量

| 项 | 估算 |
|---|---|
| PRP | 1 人×3 天（统计+标定+接线）+ 1 卡×1 天（E18/E19）；零新数据、零重训（PRP-D 若进 VLM 输入需与下次重训合并，可先用小头独立编码） |
| FSC-T | 1 人×1 周 + 8 卡×4–6 天重训（与 SKL/HTP 注入合并为一次重训更省） |
| FSC-I | 1 人×4 天 + 1 卡×1 天（压缩器训练）；复用 RAM-CX 索引 |
| DSB | 1 人×3 天（阈值+接线+合成扰动评测集） |
| SLF | 1 人×3 天 |
| 与 r6 路线合并 | S2 数据引擎 → S3P+MTR+FSC-T 一次重训打包；S3 相位/恢复 → HTP-SKL+PES+PRP；S4 检索/延迟 → RAM-CX+LWA+LAG+FSC-I；总周期 6–8 周不变 |

## 9. 来源（检索日 2026-12-08）

- 官网/榜单：https://unibot.unitree.com/leaderboard.html（仍 Coming Soon）
- 接口 README 全文（obs/action 目录、obs_delta_indices 堆叠、N 端口、§6 公示条款）：https://github.com/unitreerobotics/unibot_submission（raw 直读）
- 数据集结构（info.json 全量 features：无 IMU；state_torso/state_d435/gripper_controls；HangCup 1,043ep/194,564 帧）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json
- 数据规模第三方索引：https://kineticblocks.com/open-data/unitree-unibot-v1-challenge ；官方启动报道：https://news.qq.com/rain/a/20260710A09S2Q00
- ContextFlow（ECCV 2026）：https://arxiv.org/abs/2609.06852
- RA-VLA（ICML 2026）：https://arxiv.org/abs/2608.25585 ；JEDI：https://arxiv.org/abs/2610.40356 ；MatchingPolicy：https://arxiv.org/abs/2608.16715
- IMPEL：https://arxiv.org/abs/2611.37025 ；RT²C：https://arxiv.org/abs/2611.38170 ；CAP：https://arxiv.org/abs/2611.38921
- WACO：https://arxiv.org/abs/2611.24360 ；HULK：https://arxiv.org/abs/2610.08970 ；ReACT：https://arxiv.org/abs/2611.13929 ；ResGAC：https://arxiv.org/abs/2610.09479 ；Blind Skateboarder：https://arxiv.org/abs/2612.11084
- r6 既有来源（任务族/数据规模/接口细节）不变，见 r6 产物 §12

## 10. 一句话押注

**v4 的胜负手是 PRP——用官方 `obs_delta_indices` 堆叠把 43 维本体变成"虚拟惯性+接触传感"，零新数据、一天完成信号有效性验证（E18），直接堵住"抓空/卡阻/插接失败"这个 30% 成率的最大失分口，同时升级 SKL/HTP/LWA/RAM-CX 四个既有模块；FSC-T 次之（一次重训直攻未见物品轴），DSB 是零训练的保险单。**
<!-- ARTIFACT:END -->