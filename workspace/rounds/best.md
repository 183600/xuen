# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UniBot-V1 参赛创新研究（r8 · 第 8 轮）

**本轮灵感词**：四足机器人 / 多模态交互 / 避障控制
**一句话结论**：三个词的字面版全部与平台/接口不匹配被剪（四足移动、语音/AR 交互、导航避障——G1 在 UniBot 中不位移、无音频通道、任务全为桌面操作），但降维后汇成同一条主线：**把 v4 的"失败后检测"升级为 v5 的"失败前预防"**。「四足机器人」的真传不是腿而是方法论——Lee 2020（Science Robotics）特权教师-学生蒸馏 + CritiqueWheel（2612.02720，2026-12-01）刚把它搬进 VLA：训练期用只有仿真/标注才有的真值（物体 6D 位姿、接触状态）监督特权辅助头或蒸馏教师，推理期丢弃，**教模型"看见它部署时看不见的东西"**；「多模态交互」降维为 SPX 在场语义：人手检测→让行状态机，把"人为干扰"轴从 DSB 的机械反射（被碰了才反应）升级为语义预判（还没碰就让行），HABIT（NeurIPS 2026 D&B Oral）证明人在场数据能教出 yielding；「避障控制」降维为 CAV 操作避碰：头部 rectified 立体对→净空场、双臂胶囊自碰门控、放置前占用检查——CoFreeVLA（2601.21712）实测双臂门控让碰撞率 0.54→0.23、成功率 0.45→0.61。一句话：**v3 会做事，v4 不重复失败，v5 不制造失败。**

**与上一轮的关系**：v4 的 PRP/FSC/DSB 与 v3/v2 全部保留；本轮新增 TSD/SPX/CAV 三模块（统称安全交互层 SI）；新增事实 F33–F40；CAV/SPX 零训练、TSD-A 并入既有重训包（S3P+MTR+FSC-T 同一次重训，边际成本≈头参数+标签管线）；SPX 与 DSB 共用 freeze/恢复语义与 §6 公示口径。

## 0. 先做减法：字面版为什么被剪

| 灵感词字面版 | 判定 | 依据（本轮核查 2026-12-08） |
|---|---|---|
| 四足移动/盲走地形控制器 | **剪（平台不匹配）** | UniBot = 32 项固定站位桌面操作；lower_body[15] 是腿/腰本体观测非移动底盘；但"privileged teacher→proprioceptive student"方法论（Lee 2010.11251）完整可移植 |
| 语音/手势指令、AR/屏幕交互 | **剪（接口无通道）** | 评测 obs 目录只有 4 路图像 + 7 组状态 + language，无音频、无用户输入键（README §2 本轮复读不变）；"多模态"降维为已有模态的语义级融合（图像→人手→让行） |
| 导航避障（势场/里程计/全局规划） | **剪（无位移）** | G1 全程固定站位；"避障"降维为**操作空间避碰**：转移净空、双臂自碰、放置表面占用 |
| CPG/步态周期原语 | **剪（任务不匹配）** | 32 任务清单（F35 数据集映射核对）无周期性技能；倒液为单次动作；仅在 SKL 词表记为可选标记，不设模块 |

三问过滤器复核：TSD ① 特权头推理期丢弃、critique 是训练期资产，推理只依赖 obs ② chunk 结构不变 ③ 留出评测可验证；SPX ① 人手检测只用 obs 图像（预训练模型，无跨 episode 状态）② 5–10fps 前瞻足够、反射仍归 DSB ③ 合成基准+留出 trial 可验证；CAV ① 视差/胶囊 FK/占用检查全部 obs 内计算 ② 视差 240×320 约 3–5ms ③ 合成干扰物统计可验证。全部通过。

## 1. 事实更新（检索日 2026-12-08，当日第 2 次全量复核）

| # | 更新 | 来源 |
|---|---|---|
| F33 | 榜单页与运行记录页（runs.html，本轮首次核查）均仍 "Coming Soon"，无任何提交数据行。Runs 页描述透露关键信息：开榜后将公布**逐次运行的完整评测视频**——届时可逐帧分析头部方案失分模式，是后续轮次最大信息增量点。 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html) |
| F34 | 接口 README 本轮全文复读与 r7 完全一致（obs 目录/obs_delta_indices/N 端口/§6 公示条款无变化）；本轮新提炼两处工程细节：①**control_space joint/ee 互斥**，共享键含双夹爪+pivot——CAV 的动作投影在 ee 模式下是 6D 位姿闭式可解，joint 模式需 FK+IK 且破坏 chunk 连续性（**选 ee 模式的决定性理由**）；②**image_resize 由评测端服务端缩放**——CAV-D 可为头部双目对声明 [240,320]，省传输与延迟。 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读 2026-12-08） |
| F35 | HF 官方 org 下存在 **32 个按任务命名的 G1_Dex1 公开数据集**（HangCup/ArrangePlates/ArrangeTestTubes/ZipUp/Unlock/ColorArrangement/ConveyorSorting/DisconnectEthernet/FoldTowel/FruitCollection/FruitSorting/OrganizeBookshelf/OrganizePencilCase/SpellRobot/OrganizeStationery/StackBowls/StoreCups/OrganizeTools/PackBag/StoreEarphones/PackDoll/PackPhone/StorePaddle/ToolboxStorage/PaperCupStacking/PickOutBatteries/SyringeWaterTransfer/PlugCharger/PlacePhotoFrame/PlugInEthernet/PourOutMedicine/RemovePinnedNote），2026-10-14 同批更新——即挑战赛 32 任务清单的官方数据集映射（每任务独立仓库）；`unitreerobotics/unibot-v1-challenge` 存在但 gated（未认证 API 返回 401）；另发现官方 Isaac Lab 仿真仓库 **unitree_sim_isaaclab_usds**（assets.zip 1.34GB，2026-12-03 更新）——S3P/TSD 的官方仿真资产底座。 | [HF unitreerobotics](https://huggingface.co/unitreerobotics)（API 列表直读 2026-12-08） |
| F36 | **CritiqueWheel**（[arXiv 2612.02720](https://arxiv.org/abs/2612.02720)，2026-12-01）：VLA 特权自蒸馏——挖失败轨迹、VLM critic 用真值生成错误诊断 critique、教师=模型+特权 critique 上下文、学生=仅部署输入蒸馏；**特权信息瓶颈**正则教师防过度依赖特权；关键教训："最准的特权教师不是最佳蒸馏目标"（可蒸馏性×准确率折中）。TSD-B 的架构模板。 | arXiv 摘要直读 |
| F37 | **CoFreeVLA**（[arXiv 2601.21712](https://arxiv.org/abs/2601.21712)，v3 2026-09）：双臂 VLA + 轻量短时域自碰风险估计器（本体+视觉嵌入+候选动作序列→碰撞概率→门控危险指令+合成恢复轨迹）；两阶段训练（模型合成碰撞标签→真机 rollout 后训练）；五项双手任务：**碰撞率 0.54→0.23、成功率 0.45→0.61**。CAV-S 的直接背书与量化上限参考。 | arXiv 摘要直读 |
| F38 | **HABIT**（[arXiv 2606.31682](https://arxiv.org/abs/2606.31682)，NeurIPS 2026 Datasets & Evaluations Oral）：10K+ episodes/160h/60 任务的人在场数据集，三角色（Collaborator/Coworker/Supervisor）；实验证明人在场数据教出机器人缺失行为：协作同步、**Coworker 让行（yielding）**、手势接地。SPX 的数据轴背书（XPD 门控接入候选）。 | arXiv 摘要直读 |
| F39 | **DC-HIL/VRA**（[arXiv 2612.05206](https://arxiv.org/abs/2612.05206)，2026-12-03）：冻结 VLA 的人为干预学习+**可变残余权限**（干预频率学习修正幅度上界）；在线 RL 适配被规则禁止，但"权限随人机交互状态缩放"的语义直接映射 SPX 让行分级。**VLPSA**（[2609.22462](https://arxiv.org/abs/2609.22462)）：对学习策略做全身安全动作过滤（title 级背书 CAV 投影思想）。 | arXiv（摘要/标题直读） |
| F40 | **Lee et al. 2020**（[arXiv 2010.11251](https://arxiv.org/abs/2010.11251)，Science Robotics 5(47):eabc5986）：四足特权蒸馏鼻祖——教师看特权地形真值、学生只看本体信号流，"在简单域训练获得激进鲁棒性"。TSD 的方法论出处。 | arXiv 摘要直读 |

**事实边界不变**：总榜/运行记录未开、逐任务步骤分权重未拿到、N/标定/GPU 未公布、跨 episode 持久记忆默认禁止。

## 2. 三个灵感词的接口化转译

### 2.1 「四足机器人」→ TSD：特权蒸馏——教模型看见部署时看不见的东西

四足对操作的最大遗产不是形态而是训练法：Lee 2020 用特权教师（看得到地形真值）蒸馏本体学生，换来零样本 sim2real 鲁棒。操作版的"地形真值"= 仿真里的物体 6D 位姿、接触状态、摩擦——正是 v4 用手工阈值在猜的东西（PRP-C）。两个形态：

1. **TSD-A 特权辅助头（并入既有重训，边际成本最低）**：S3P 仿真段数据上挂 3 个轻量头：物体 6D 位姿（辅助监督蒸馏进 OCP 特征）、接触状态（PRP-C 的学习版：holding/grasp_empty/jam）、工作区占用图（CAV-P 先验）；监督只用仿真真值，推理期整头丢弃、零成本。PRP-C 从"手工阈值"升级为"学习估计+阈值兜底"。
2. **TSD-B 失败批判蒸馏（CritiqueWheel 模板，P2 观察）**：v5 基线跑留出评测→挖失败 episode→VLM critic 对照仿真真值生成结构化诊断（"抓空：位姿偏 3cm，闭合过早"）→教师=基线+critique 上下文→蒸馏学生=纯部署输入；特权信息瓶颈防教师跑飞；教师选择按"可蒸馏性×准确率"折中而非最准（F36 核心教训）。

与 FSC/RAM-CX 正交：它们借"别人的演示"，TSD 借"上帝视角的自己"。

### 2.2 「多模态交互」→ SPX：人在场语义——人为干扰轴的预判层

接口无音频无输入，"多模态交互"只剩一个真实落点：**人出现在视觉里**。人为干扰轴（推/碰/挡视线/挪物体）中，DSB 只覆盖"已发生的机械扰动"；推之前的"手伸过来了"、挡视线之前的"人俯下来了"，是 100ms 级的视觉预判问题：

1. **SPX-D 人手/前臂检测**：头部双目 2 路降采样帧（5–10fps）跑预训练手部检测（MediaPipe Hands 级别，通用模型对分布外稳健、不精调防域差过拟合）；
2. **SPX-S 让行状态机**：CLEAR→（手进入工作区）APPROACHING（减速）→BLOCKING（伸向操作对象/遮挡视线→pause 悬停 ≤0.5s，复用 DSB freeze 语义）→WITHDRAWN（离开→OCP 重检测→HTP 重入恢复）；超时 3s→按物体被动位移处理（重定位重试 ≤2）；
3. **SPX-L 恢复期语言再锚定**（弱）：恢复时 VLM 复核"场景与指令当前子目标一致性"，防挪位后错抓——挂在恢复路径，无常驻成本；
4. **数据轴**：S3P 语法新增"人在场"类（合成手部/遮挡帧）供 v2 微调（可选）；HABIT 为外部语料门控接入候选（XPD 通道）。

### 2.3 「避障控制」→ CAV：操作避碰——把 CAP 投影从力约束推广到几何净空

G1 不位移，避障的全部价值在**手上的路**：转移时碰倒干扰物（干扰物轴）、双臂互撞（双手协调轴）、放到干扰物上（放置精度）：

1. **CAV-D 净空场**：头部 rectified 立体对（F28）SGBM 视差@240×320→工作区高度图；transport 走廊净空检查，EE 计划路径下方低于"最高障碍+3cm"则**垂直分量闭式投影抬高**（v4 已引 CAP 闭式投影思想，本轮从力约束推广到几何净空）；立体外参未知→FK 锚定自校（ee_pose 图像投影定尺度，每 episode 一次）；E26 不过门→退化为演示统计 h_default（P95 抬升高度）；
2. **CAV-S 双臂自碰门控**：双臂胶囊模型 FK 检查 chunk 内 T_a 步轨迹；预测相碰→沿连杆中垂对称收缩，幅度上限兜底=演示同相位双臂相对位姿分布 P50（RAM-CX 索引零成本复用）；CoFreeVLA 量化背书：门控换 16pp 成功率；
3. **CAV-P 放置占用检查**：place 前腕相机近景+净空场确认目标格无干扰物，占用→SKL place 重寻位 ≤2 次。

控制空间选型的决定性理由（F34）：**选 ee 模式**——CAV-D/S 的投影直接作用在 6D EE 位姿上闭式可解，joint 模式要多一次 IK 且破坏 chunk 连续性。

## 3. 创新点清单 v8（r7 增量：+TSD/SPX/CAV，全部既有项保留/升级）

| ID | 创新点 | 动机（瓶颈） | 与现有方案差异 | 可行性 | 所需资源 | 落地步骤 | 风险 | 优先级 |
|---|---|---|---|---|---|---|---|---|
| **CAV**（新增） | 操作避碰：CAV-D 立体净空场+垂直投影 / CAV-S 双臂胶囊自碰门控 / CAV-P 放置占用检查 | 干扰物轴与双手协调轴的失分是"物理上撞出来的"——碰倒干扰物、双臂互撞、放到干扰物上，全是可预防的确定性失分（F37：门控 0.45→0.61） | v2–v4 的恢复/仲裁都是事后；CAV 是事前投影，零训练解析实现；投影沿 CAP 思想从力约束推广到几何净空 | 高 | 1 人×4 天+1 卡×1 天（视差质量 E26） | ① 立体视差管线+FK 锚定 ② 高度图+走廊检查 ③ 胶囊模型+chunk 轨迹检查 ④ 投影接线（ee 模式） ⑤ E26/E27 消融 | 视差质量不足→E26 先行、h_default 兜底；投影-BC 冲突抖动→仅 transport 中段启用+低通；双臂收缩破坏近距协调→幅度上限+演示相对位姿兜底 | **P0** |
| **SPX**（新增） | 在场语义：人手检测+让行状态机+恢复期语言再锚定 | 人为干扰轴是五轴中唯一只有反射没有预判的（DSB 是 ms 级机械反射）；"手伸过来"与"被手碰到"差一个决策周期（F38/F39） | DSB=已发生（本体信号、反射）；SPX=未发生（视觉信号、预判）——共享 freeze/恢复语义，机制正交 | 高 | 1 人×4 天+1 卡×2 天（合成基准）；零训练起步 | ① 手部检测接入（头部 2 路@10fps） ② 状态机+pause/yield 接线 ③ 恢复路径挂 SPX-L ④ E27 合成+留出评测 | 误报停顿吃步骤分→触发上限（每 episode ≤3）+净成功率门控；合成人手域差→用通用预训练模型不精调 | P1 |
| **TSD**（新增） | 特权蒸馏：TSD-A 仿真真值辅助头（位姿/接触/占用）+ TSD-B 失败批判蒸馏（可选） | BC 策略对"看不见的量"（精确位姿/接触状态）只能靠猜——PRP-C 阈值是下界；特权监督是让模型内部学会这些量的合规通道（F36/F40） | PRP-C=部署层手工信号；TSD-A=训练期特权监督的学习版（推理丢弃）；PRP-C 保留为阈值兜底 | 中高（A）/中（B） | A：并入重训包（+头参数+标签管线 1 人×3 天）；B：+1 人×4 天+8 卡×2–3 天 | ① usds 资产接入 S3P ② 3 个辅助头+仿真真值监督 ③ 混合训练（真机段无特权标签自动掩码） ④ E23 AUROC 门 ⑤（B）失败挖掘→critique→蒸馏 | 仿真-真机特权分布差→时域分离监督；教师过度依赖特权→瓶颈正则；B 的教师选择按可蒸馏性折中 | P1 |
| PRP（保留，升级路径明确） | r7 P0 不变；TSD-A 落地后 PRP-C 升级为学习版+阈值兜底 | 同 r7 | 接触估计从手工阈值→学习估计 | 高 | 见 TSD | 见 TSD | E18 门不变 | **P0** |
| FSC/DSB/SKL/RAM-CX/LWA/MTR/S3P/PES/HTP/LAG/OCP/TFE/XPD/WBX/SLF（保留） | 同 r7 | 同 r7 | S3P 语法新增"人在场"类（供 SPX v2）；WBX 统计与 PRP 合并；SLF 维持 P2 | 同 r7 | 同 r7 | 同 r7 | 同 r7 | 同 r7 |

**剪除记录**：四足移动/盲走、语音/AR 交互、导航避障/全局规划、CPG 周期原语（本轮 §0）；无既有项被删。

## 4. 交叉合成：PRC-VLA v5 一页图

```text
数据层  S3P（场景+物理扰动+人在场语法）× XPD（HABIT 等外部语料，门控）
            │ 训练分布：MTR + FSC-T 支持集条件 + TSD-A 特权辅助头    【新·特权】
感知层  PES + OCP + PRP-D/C（r7）+ SPX-D 人手检测@10fps       【新·在场】
            │ + CAV-D 立体净空场（head stereo SGBM@240×320）    【新·避碰】
决策层  HTP-SKL：退出条件双信号（r7）+ SPX-S 让行状态机        【新·在场】
            │ + DSB 恢复序列（r7）+ SPX-L 语言再锚定（恢复期）
架构层  TFE（可选 MoE）；TSD-B 失败批判蒸馏（P2，一轮观察）
条件层  FSC-I 检索演示上下文（r7）
仲裁层  LWA（+contact/扰动/在场特征）←→ RAM-CX（r7）
执行层  CAV 投影：净空抬高+双臂自碰收缩（ee 模式闭式）        【新·避碰】
            │ + CAV-P 放置占用检查 + WBX pivot 钳位 + SLF 自检
部署层  LAG：N 端口、延迟监控（r7）；§6 口径：DSB/SPX 停顿统一文档
```

一句串联：**结构层让模型会做事（v3），信号层让模型知道自己没做到（v4），预防层让模型根本不把自己搞到那一步（v5）——排行榜从 30% 往上走的失分口，正在从"看不见的失败"变成"没被预防的碰撞与干扰"。**

## 5. 一句话押注

**本轮最值得押注的是 CAV 无碰执行——零训练、一天可完成立体质量验证（E26），CoFreeVLA 的 0.45→0.61 给了同类门控 +16pp 的量化上限，直接打在"碰倒干扰物/双臂互撞/放到干扰物上"三个确定性失分口上，并顺手把控制空间选型锁死在 ee 模式；TSD-A（特权辅助头）是次优押注——边际成本并入既有重训包，把 r7 PRP-C 的手工阈值升级为学习估计。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# PRC-VLA v5 产物：预防层（TSD × SPX × CAV）（r8）

## 0. 版本定位与一句话

**PRC-VLA v5 = v4（信号层：PRP/FSC/DSB + v3 结构层 + v2 域适应）+ 预防层（安全交互层 SI）**：**TSD**（特权蒸馏：TSD-A 仿真真值辅助头 / TSD-B 失败批判蒸馏，训练期）、**SPX**（在场语义：人手检测→让行状态机，感知/决策期）、**CAV**（无碰执行：立体净空场+双臂自碰门控+放置占用检查，执行期）。除 TSD-A 随重训包外，全部为推理近零成本或解析实现。

一句话：**v4 让模型知道自己没做到，v5 让模型不撞、不让、不错放——失败从"被检测到"前移为"被避免"。**

## 1. 事实依据（复核日 2026-12-08）

| 事实 | 对 v5 的影响 | 来源 |
|---|---|---|
| 榜单与运行记录页均 Coming Soon；Runs 页预告开榜后公布逐次运行完整评测视频 | 策略仍以"基础可靠性"为主轴；评测视频是后续轮次最大信息增量点 | [Leaderboard](https://unibot.unitree.com/leaderboard.html)、[Runs](https://unibot.unitree.com/runs.html) |
| 接口 README 与 r7 一致；**joint/ee 互斥**（共享键=双夹爪+pivot）；**image_resize 服务端缩放** | CAV 投影闭式化→**锁死 ee 模式**；头部双目对可声明 [240,320] 降传输 | [unibot_submission README](https://github.com/unitreerobotics/unibot_submission)（raw 直读） |
| HF 官方 org：32 个按任务命名 G1_Dex1 数据集（=任务清单映射，2026-10-14 同批）；unibot-v1-challenge gated（401）；官方 Isaac Lab 仿真仓库 unitree_sim_isaaclab_usds（assets 1.34GB，2026-12-03） | 32 任务逐仓训练数据齐备；usds = S3P/TSD 官方仿真底座 | [HF unitreerobotics](https://huggingface.co/unitreerobotics)（API 直读） |
| CritiqueWheel（2612.02720）：VLA 特权自蒸馏+特权信息瓶颈；"最准教师≠最佳蒸馏目标" | TSD-B 模板与教师选择准则 | arXiv 2612.02720 |
| CoFreeVLA（2601.21712）：双臂自碰风险估计器门控，碰撞率 0.54→0.23、成功率 0.45→0.61 | CAV-S 量化上限参考 | arXiv 2601.21712 |
| HABIT（2606.31682，NeurIPS 2026 D&B Oral）：人在场数据教出 yielding | SPX 数据轴背书（XPD 门控候选） | arXiv 2606.31682 |
| DC-HIL/VRA（2612.05206）：可变残余权限；VLPSA（2609.22462）：学习策略安全动作过滤 | SPX 让行分级语义；CAV 投影思想 | arXiv（摘要/标题直读） |
| Lee et al. 2020（2010.11251，Science Robotics 5(47):eabc5986）：特权教师-学生蒸馏 | TSD 方法论出处 | arXiv 2010.11251 |

## 2. CAV：无碰执行（P0，零训练，解析实现）

### 2.1 metadata 与 CAV-D 立体净空场

```python
# metadata 声明（F34：image_resize 由评测端缩放；control_space 锁 ee）
META = {
    "control_space": "ee",                       # 投影闭式化的决定性理由
    "obs_delta_indices": {
        "observation.language": [0],
        "observation.images.cam_left_high":  [0],    # rectified 立体对（F28）
        "observation.images.cam_right_high": [0],
        # 其余键同 r7（wrist×2 + 7 组状态，含 obs_delta_indices 历史堆叠）
    },
    "image_resize": {
        "observation.images.cam_left_high":  [240, 320],
        "observation.images.cam_right_high": [240, 320],
    },
    "action_chunk_size": 25,
}

def cav_depth(obs, cal):
    disp = sgbm(obs.img.L_high, obs.img.R_high)      # 240×320，~3-5ms GPU
    z    = cal.fx * cal.B / (disp + eps)             # B=基线（FK 锚定标定）
    return to_heightmap(z, workspace, cell=0.02)     # 2cm 格高度图

def fk_anchor(obs, cal):                             # 尺度自校（外参未知对策）
    p_img = project_ee_to_image(obs.state.ee_pose, cal.H_est)
    z_ref = depth_at(disp, p_img)
    cal.B   = update_ema(cal.B, z_ref / cal.fx * (disp[p_img]+eps))  # 每 episode 1 次
    return cal

def transport_project(chunk, H):
    # chunk: (T_a, 6) EE 位姿序列（ee 模式）——CAP 投影思想从力约束推广到净空
    for i in range(chunk.T):
        h_max   = H.max_along_corridor(chunk.xy_path[:i+1])
        z_floor = h_max + 0.03                      # 3cm 净空裕度
        if chunk[i].z < z_floor:
            chunk[i].z = z_floor                    # 闭式垂直投影
    return lowpass(chunk, alpha=0.7)                # 防 BC-投影冲突抖动
```

- 启用范围：仅 transport 技能中段（approach/insert 不投影，防干扰精细相位）。
- **降级路径**：E26 视差 FK 锚定 MAE >2cm@30cm → 放弃视差，z_floor = 演示统计 P95 抬升高度 h_default（按技能相位分桶标定，零成本兜底）。

### 2.2 CAV-S 双臂自碰门控

```python
def self_collision_gate(chunk_L, chunk_R, node, demo_stats):
    for t in range(chunk.T):                          # 胶囊 FK 每步 <0.1ms
        d = capsule_dist(FK_caps(chunk_L[t]), FK_caps(chunk_R[t]))
        if d < demo_stats.d_min[node.skill_id]:
            # 沿两臂连杆中垂方向对称收缩；兜底=演示同相位相对位姿 P50
            pull = 0.5 * (demo_stats.rel_pose_P50[node.skill_id] - relative(chunk_L[t], chunk_R[t]))
            chunk_L[t], chunk_R[t] = apply(chunk_L[t], +0.5*pull), apply(chunk_R[t], -0.5*pull)
            if displacement(pull) > 0.2 * chunk_step:  # 幅度上限：≤20% 步长
                return htp_escalate(node)              # 连续失败交 HTP 重规划
    return chunk_L, chunk_R
```

- CoFreeVLA（F37）量化参考：同型门控在五项双手任务上碰撞率 0.54→0.23、成功率 0.45→0.61；我们的版本更轻（解析胶囊 vs 学习估计器），若 E27 显示解析不够，P2 升级为学习版风险头（合成碰撞标签两阶段训练）。
- 近距协调任务（StackBowls/StackRygBlock 类）：d_min 从演示统计取分位数而非固定值，防误收缩。

### 2.3 CAV-P 放置占用检查

```python
def place_adjust(target_xy, H, ocp_objects):
    if H.occupied(target_xy, r=obj_r+0.02) or ocp_objects.in_cell(target_xy):
        return nearest_free_cell(target_xy, k=2)      # SKL place 重寻位 ≤2 次
    return target_xy
```

## 3. SPX：在场语义（P1，零训练起步）

```python
HANDS = load_pretrained_hand_detector()   # 通用模型不精调（合成域差风险）

def spx_step(obs, st):                    # 头部 2 路降采样 @10fps 节流（~10ms）
    if st.calls >= 3: return "CAP"        # 每 episode 触发上限
    d = HANDS.detect([obs.img.L_ds, obs.img.R_ds])
    if not any(in_workspace(h.bbox) for h in d.hands):
        return "WITHDRAWN" if st.active else "CLEAR"
    if d.approach_toward(st.target_cell) or occludes_view(d, obs):
        return "BLOCK"                    # 伸向操作对象 / 挡视线 → 让行
    return "SLOW"                         # 接近未指向 → 减速

# HTP 接线（freeze 语义与 DSB 统一）
if spx == "BLOCK":
    truncate_current_chunk(); safe_hold(0.5)
    if wait_withdrawn(timeout=3.0):                       # WITHDRAWN
        ocp.re_detect(); spx_l_reanchor(lang, scene)      # 恢复期语言再锚定
        htp.retreat_to_reentrant_node()
    else:                                                 # 超时=物体被动位移
        treat_as_moved_object(retry<=2)
```

- 分工不变：DSB=已发生机械扰动（本体信号、ms 反射）；SPX=未发生语义扰动（视觉信号、100ms 预判）。
- §6 公示口径：SPX pause 与 DSB freeze 统一为"恢复语义停顿 ≤0.5s"，文档说明 + LAG 面板监控触发频率。

## 4. TSD：特权蒸馏（P1-A / P2-B）

### 4.1 TSD-A 特权辅助头（并入重训包，推理零成本）

```python
# S3P 仿真段（usds 资产，F35）生成真值标签；真机段自动掩码
for batch in mixed_loader:
    if batch.is_sim:
        priv = {"pose6d": batch.gt_obj_pose,         # 头1 → 辅助监督蒸馏进 OCP 特征
                "contact": batch.gt_contact,         # 头2 → PRP-C 学习版（holding/grasp_empty/jam）
                "occupancy": batch.gt_grid}          # 头3 → CAV-P 先验
        L_aux = aux_heads(x_vlm, priv)
    else:
        L_aux = 0                                    # 真机段无特权标签
    loss = fm_loss(model(obs, lang, subgoal, context=ctx), a_star) + lam * L_aux
# 推理期：aux_heads 整体丢弃，零成本；PRP-C 阈值保留为兜底
```

- E23 门：接触状态 AUROC ≥0.85 且优于 PRP-C 手工阈值 ≥5pp；扰动留出 trial +≥3pp。不过门→只留 S3P DR（无损失回退）。

### 4.2 TSD-B 失败批判蒸馏（P2，一轮观察）

```python
failures = mine(holdout_trials, pred="<30% 分位 episode")
critique = vlm_critic(failures, gt=sim_gt)     # "抓空：位姿偏 3cm，闭合过早"
teacher  = clone(model).train_with_context(critique)      # 特权上下文
L_kb     = KL(teacher_feat || base_feat)                  # 特权信息瓶颈（F36）
student  = distill(teacher, inputs=deployment_only)
# 教师选择：argmax{准确率 × 蒸馏后学生增益}，非最准者
```

## 5. 集成伪代码：get_action（v4 → v5 diff）

```python
class PRCPolicyV5(PRCPolicyV4):
    def __init__(self):
        super().__init__()
        self.cav = CAV(...)                  # 净空场+胶囊+占用（解析，零训练）
        self.spx = SPX(...)                  # 人手检测+状态机

    def get_action(self, obs):
        x = self.preprocess(obs)             # + 立体视差（CAV-D @240×320）
        contact = self.prp.contact_state(x)
        if self.dsb.fired(x):                # r7 不变（ms 级反射）
            self.htp.handle_disturbance(); return self.safe_hold()

        spx = self.spx.step(x)               # 【新】在场语义（10fps 节流，后台线程）
        if spx == "BLOCK":
            self.spx.hold(); return self.safe_hold()

        if self.episode_start:
            self.task, self.family = self.anchor_task(obs["observation.language"])
            self.ctx = self.fsc.build(self.task, x)          # r7 不变

        decision, node = self.htp_decide(x, pes, contact)    # SKL 退出双信号（r7）
        if decision != "advance": return self.dispatch(decision, node, x)

        a = ... v3/v4 管线 ...               # VLA+RAM-CX 检索+LWA 仲裁不变

        if node.skill_id == "transport":     # 【新】CAV-D 净空投影（ee 闭式）
            a = self.cav.project_transport(a, self.H)
        aL, aR = self.cav.self_collision(a.L, a.R, node)     # 【新】CAV-S 门控
        if node.skill_id == "place":
            a = self.cav.place_adjust(a, self.H, self.ocp)   # 【新】CAV-P 占用检查
        return self.assemble(aL, aR, pivot=self.pivot_out(a, x, node))  # WBX 不变
```

**延迟预算复核（T_a=25）**：视差 3–5ms + 净空投影 <1ms + 胶囊 <1ms + SPX 10ms@10fps 节流（后台线程不阻塞主前向）+ 其余同 r7（FSC 压缩 ~3ms + VLM +8~15% 仍为最大项，E21 门控回退不变）。p99 维持 <300ms（LAG 门不变）。§6 口径：CAV 投影/收缩是对返回 chunk 的合法变换（动作统计形态不变）；DSB/SPX 停顿统一 ≤0.5s 并文档说明、LAG 面板监控频率。

## 6. 实验矩阵（v5 新增 E23–E27；E1–E22 同 r7/r6）

| # | 实验 | 目的 | Go/No-Go 门 |
|---|---|---|---|
| E23 | TSD-A 特权辅助头 | 接触/位姿估计质量 vs PRP-C 阈值 | 接触 AUROC ≥0.85 且优于阈值 ≥5pp；扰动留出 +≥3pp；不过门仅留 S3P DR |
| E24 | TSD-B 批判蒸馏 | 失败挖掘→蒸馏增益 | 未见物品轴 +≥3pp、同任务不回退 >1pp；教师瓶颈消融 |
| E25 | SPX 让行 | 合成人手基准+留出人为干扰 trial | 检测 recall ≥90% @ precision ≥85% @10fps；恢复成功率 vs DSB-only +≥5pp；正常 trial 停顿率 <2%、每 episode ≤3 次 |
| E26 | CAV-D 立体质量 | 视差可用性（外参未知风险） | FK 锚定 MAE ≤2cm@30cm 工作距；不过门→h_default 兜底 |
| E27 | CAV 端到端 | 干扰物碰撞/放置占用/自碰统计（物理重放） | 干扰物碰撞率 −50%；place-onto-distractor −50%；自碰干预 ≤2%/trial 且成功率不回退 |

**消融顺序更新**：基线 → +MTR → +SKL/HTP（+PRP-C）→ +S3P → +PES → +PRP-D → +RAM-CX → +FSC（T→I）→ +DSB → +CAV（D→S→P）→ +SPX → +LWA → +TSD-A（随重训包）→ +TFE（过门才开）→ +WBX → +LAG/SLF 调优。每步留 checkpoint，不过门即回退（r4 §9.3 不变）。

## 7. 风险与回退（v5 增量）

| 风险 | 影响 | 缓解 | 回退 |
|---|---|---|---|
| 视差质量不足（弱纹理/曝光/外参未知） | CAV-D 落空 | FK 锚定尺度自校；E26 先行 | h_default（演示 P95 抬升）兜底 |
| 投影与 BC 输出冲突→轨迹抖动 | 成功率回退 | 仅 transport 中段启用；低通；投影幅度限幅 | 关 CAV-D（保留 CAV-S/P） |
| 双臂收缩破坏近距协调 | 双手任务失败 | 收缩幅度上限 20% 步长；演示相对位姿 P50 兜底；连续失败交 HTP | 关 CAV-S |
| SPX 误报停顿 | 步骤分损失 | 触发上限 ≤3/episode；净成功率门控；通用模型不精调 | 关 SPX（P1 可选） |
| 仿真-真机特权分布差 | TSD-A 头失真 | 时域分离监督（真机段掩码）；AUROC 门 | 不挂头（PRP-C 阈值版照常） |
| TSD-B 教师不可蒸馏 | 算力浪费 | 特权信息瓶颈；教师按可蒸馏性折中选择（F36） | 不做 B（A 已并入重训包） |
| SPX/DSB 停顿被判异常交互 | 公示形象 | 统一 ≤0.5s+文档+LAG 面板 | 取消 SPX pause，仅记日志 |

## 8. 资源与时间增量

| 项 | 估算 |
|---|---|
| CAV | 1 人×4 天（视差管线+胶囊+投影接线）+ 1 卡×1 天（E26/E27） |
| SPX | 1 人×4 天（检测接入+状态机+合成基准）+ 1 卡×2 天 |
| TSD-A | +1 人×3 天（标签管线+头）并入既有重训包（8 卡×4–6 天总量不变） |
| TSD-B | 1 人×4 天 + 8 卡×2–3 天（P2，观察轮） |
| 与 r7 路线合并 | 总周期 6–8 周不变：S2 数据引擎（S3P+人在场语法）→ S3 恢复（HTP-SKL+PRP+SPX）→ S4 检索/延迟（RAM-CX+LWA+LAG+FSC-I）→ S5 执行安全（CAV+WBX+SLF） |

## 9. 来源（检索日 2026-12-08）

- 官网/榜单/运行记录：https://unibot.unitree.com/leaderboard.html 、https://unibot.unitree.com/runs.html（均 Coming Soon；Runs 页预告"逐次运行完整评测视频"）
- 接口 README（joint/ee 互斥、image_resize 服务端缩放、obs_delta_indices、N 端口、§6 公示）：https://github.com/unitreerobotics/unibot_submission（raw 直读）
- 32 任务数据集清单 / unibot-v1-challenge（gated 401）/ unitree_sim_isaaclab_usds（assets 1.34GB）：https://huggingface.co/unitreerobotics（API 直读）
- Lee et al. 2020（Science Robotics 5(47):eabc5986）：https://arxiv.org/abs/2010.11251
- CritiqueWheel：https://arxiv.org/abs/2612.02720 ；CoFreeVLA：https://arxiv.org/abs/2601.21712 ；HABIT：https://arxiv.org/abs/2606.31682 ；DC-HIL/VRA：https://arxiv.org/abs/2612.05206 ；VLPSA：https://arxiv.org/abs/2609.22462
- r7 既有来源（PRP/FSC/DSB、数据集结构、任务族）不变，见 r7 产物 §9

## 10. 一句话押注

**v5 的胜负手是 CAV——零训练解析实现、一天完成立体质量验证（E26），CoFreeVLA 给了门控 +16pp 的量化上限，直接堵住"碰倒干扰物/双臂互撞/放到干扰物上"三个确定性失分口，并顺手把 control_space 锁死在 ee 模式让投影闭式化；TSD-A 次之（特权辅助头随重训包近乎免费地把 PRP-C 升级为学习估计），SPX 是零训练的"人为干扰"轴保险单。**
<!-- ARTIFACT:END -->