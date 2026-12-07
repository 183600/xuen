# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V3-RL1 参赛创新研究（灵感循环 · session r4 · 第 1 轮）

**本轮随机灵感词**：力觉传感、可用性评估、语言指令
**上一轮基础**：SC2M-6（TEMPO-SCOPE+ / UniBot-V2）——HTD 分层任务分解器、SPAC 仿真预测避障、VSEC 虚实融合进化，底盘 AFW+SRA 飞轮、LAX+CBF 预算早退、SCB-Sparse-Material 主干、E-Front-Stage 阶段条件后验、Scene-Ont 场景本体。本轮**不推倒重来**，但先做一次**接口级事实修正**（本轮抓到的官方接口规范直接改写两个继承组件的部署形态），再新增三支柱 **P-VCFE（力觉传感）× UXB（可用性评估）× LGO（语言指令）**，打包为 **UniBot-V3**。

**歧义排查**：联网核实确认「UniBot」当前唯一成体系的赛事语境即宇树 UniBot 世界挑战赛（unibot.unitree.com，UniBot-V1 Challenge），无更可能的同名替代指向，按此展开。

## 0. 赛事核实增量 v7（2026-12-07，继承 F1–F22）

| # | 本轮新增事实（均联网核实，检索日期 2026-12-07） | 与本轮的关联 |
|---|---|---|
| F23 | **官方接口规范**（github.com/unitreerobotics/unibot_submission README）：观测目录仅有 4 路相机（cam_left/right_high、cam_left/right_wrist，480×640）、双臂关节位置 [7]、EE 位姿 [6]（gripper-base 系）、夹爪开度 [1]、下肢 [15]、`observation.language`（str）。**没有任何力/力矩/effort/速度/触觉通道**；动作是**位置目标**（joint 或 ee 二选一，互斥），由评测端执行 | 力觉只能**软感知**重构；继承的 JOE 动量观测器（依赖力矩观测）与 1kHz 力矩级 JIC/SPAC 在该接口下**不可部署**，必须修正降级 |
| F24 | `obs_delta_indices` 允许对每个观测键声明负偏移时间堆叠（如 [-10,-5,-2,0]），**运动学历史可自由获取**；`image_resize` 可把相机降到任意目标分辨率（评测端先缩放再传输） | P-VCFE 的运动学特征窗口与 UXB 的带宽工程（降分辨率→稳延迟）都是接口一等公民 |
| F25 | `observation.language` 是**每回合一条**自然语言任务指令（如 "move the block to the target position."），全程不变、无时间轴 | LGO 的输入形态：离线可穷举 32 任务指令做计划挖掘，在线一条字符串做检索/校验/恢复 |
| F26 | README §6「Interaction quality and result credibility」：**官方逐 step 记录响应延迟及其波动、返回动作的统计规律性**，可与成绩一并公示，并建议保持延迟平滑、动作良构、无异常离群 | 「可用性评估」是**官方明示的计分外维度**：交互质量工程本身就是名次保险，且无人针对性优化 |
| F27 | 部署规范：N 台测试机器人 ↔ **N 个连续端口 8765..8765+N-1**，两 种方案——每端口独立进程（N 份模型，贵）或**共享单模型后端**（须自证并发不阻塞、逐端口 reset/历史状态隔离） | UXB 的服务架构（Usab-Serve）直接对应官方点名的两个坑：并发互阻与状态串台 |
| F28 | 数据集集合核实：32 个任务数据集（HangCup/ArrangePlates/ArrangeTestTubes/ZipUp/ColorArrangement/Unlock/DisconnectEthernet/ConveyorSorting/FruitCollection/FoldTowel/OrganizeBookshelf/FruitSorting/SpellRobot/OrganizePencilCase/OrganizeStationery/StackBowls/StoreCups/OrganizeTools/PackDoll/PackBag/PackPhone/StoreEarphones/StorePaddle/PaperCupStacking/PickOutBatteries/ToolboxStorage/PlugCharger/SyringeWaterTransfer/PlugInEthernet/PlacePhotoFrame/RemovePinnedNote/PourOutMedicine），共 **32000 episodes / 169 小时**，LeRobot v3.0，30fps，4 相机 AV1；**数据集侧同样无力矩通道**（以 G1_Dex1_PlugCharger 卡片为准），Dex1 夹爪 1 自由度（5.5→0.0，开→合） | ① 接触富集任务（插充电器/插网线/拉链/输液/挂杯/倒药）占比高，是成功率洼地的物理根源；② 力觉监督只能靠**视觉弱标签+仿真合成**，无现成力矩标签 |
| F29 | 排行榜与运行记录页均为动态加载，表格区显示「即将发布 Coming Soon」（2026-12-07 检索）；任务简报所称「榜首成功率 <30%」**今日无法独立复核**，按组织方简报采信并标注 | 瓶颈判断（接触富集任务坍缩）以数据集任务构成 + 简报佐证，不以具体百分数立论 |
| F30 | 规则手册在飞书（scnhkkqlu12w.feishu.cn/docx/...），未登录访问 302 到登录墙，无法抓取全文 | 规则细节（步骤分精确定义、泛化场景计分权重）标记为「待人工查阅」，本轮设计不依赖其未证实细节 |

## 1. 接口级继承修正（本轮最重要的方法论动作）

上两轮的闭环设计隐含「我们直接持有 1kHz 力矩环」的假设，F23 证明这是**错的**：唯一执行通道是「位置目标 chunk」。据此修正/修剪：

| 继承组件 | 处置 | 理由与去向 |
|---|---|---|
| JOE 动量观测器（力矩残差检测外扰） | **✂ 剪除**，由 **P-VCFE 指令差软观测**替代 | 接口无力矩观测；但「我们下发的指令 vs 观测到的达成位置」之差（command-gap）是接口内天然的接触/受力信号源 |
| SPAC 1kHz 关节环内仿真预测 | **↓ 降级**为 **chunk 级预测筛选**（每次 get_action 前对候选 chunk 目标做仿真碰撞/可行性筛选） | 无 1kHz 执行权；chunk 粒度（10–30Hz）预测仍有价值且合法 |
| LAX+CBF 预算早退 / 安全修正 | **改造**：CBF-QP → **chunk 目标安全筛选器**（拒绝会碰撞的 chunk 目标，改发回退目标）；预算早退保留于策略环 | 力矩级 CBF 不可发，位置级筛选可发 |
| VSEC 反事实伪观测注入 | **✂ 剪除**（R-T20 污染风险 > 实测收益）；VSEC 仿真副本**转用**为 P-VCFE 的合成标签工厂（回放数据集轨迹+PD 伺服模型合成 command-gap） | 保留其辨识与回放能力，服务新支柱 |
| HTD 阶段后验、E-Front-Stage、材料板、AFW+SRA、Small-Shot、Role Consistency | **保持并深化**：HTD 获得语言计划先验（LGO），E-Front-Stage 证据扩展（接触/验证器观测） | 见 IL 状态表 |

一句话：**接口事实把「力觉」从硬件问题改写成了信号重构问题，同时把上一轮两个组件的部署形态证伪——这既是修正也是机会。**

## 2. 痛点继承与新瓶颈

| 瓶颈 | 来源 | 本轮刻画 |
|---|---|---|
| **B-F 力觉真空下的接触富集任务坍缩** | F23、F28 | 32 任务中插拔类（PlugCharger/PlugInEthernet/DisconnectEthernet）、穿刺/液体类（SyringeWaterTransfer/PourOutMedicine）、柔性/钩挂类（ZipUp/HangCup/FoldTowel）全部依赖接触状态判断（插进没有？握稳没有？滑没滑？）。VLA 策略只看图像+位置，接触瞬间信息带宽骤降，抢先上提/硬怼/过力是典型失败模式——这是平均成功率被拖低的头号结构性因素 |
| **B-U 交互质量维度无人经营** | F26、F27 | 官方记录延迟稳定性与动作规律性并可能公示；头部方案普遍把算力堆在模型上，N 端口并发、图像传输体积、chunk 抖动这些「白送分」维度系统性失守；一次 ACTION REJECTED 或延迟毛刺即损可信度 |
| **B-L 语言指令只当条件嵌入用** | F25 | 每回合一条指令串，头部方案至多 CLIP 编码注入；指令里免费携带的「任务计划、成功判据、目标指代」未被结构化利用——阶段后验冷启动（R-T17 遗留）与成功后乱动（post-success disturbance）都缺语言层解法 |
| **B-C 校准缺失：不知道自己要失败** | B-U 衍生 | 模型对「本回合能不能成」无校准信念，无法在人扰/未见物品场景里自动降速、重观察、保守执行——泛化场景分数的隐性天花板 |
| **B-E 接触证据缺位导致阶段账本失真** | 上轮 R-T17 + B-F | E-Front-Stage 按 γ_t(s) 归因，但阶段边界恰在接触事件附近最模糊（reach→grasp→insert），无接触观测时后验污染风险最高 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「力觉传感」→ P-VCFE 指令差虚拟力觉 + CGP 接触门控原语
**直觉**：接口无力矩，但有两个被忽视的信号源——(a) **指令差**：我们每步知道自己下发的位置目标 $q^{\rm cmd}$，也观测到达成位置 $q^{\rm obs}$；自由运动时 $e=q^{\rm cmd}-q^{\rm obs}$ 只反映伺服滞后（可用逐速度/逐位姿基线 $b$ 归一化），一旦接触，机械臂被环境「顶住」，$e$ 立即偏离基线——这是**接口内合法的虚拟力/力矩通道**；(b) **腕相机视觉接触证据**：夹爪-物体相对像素运动停止=握稳，物体像素漂移=滑移，教师标签可自监督挖掘。训练时用视觉教师蒸馏出**本体感觉学生**（部署期免视觉、抗遮挡），再经 conformal 校准输出可决策的接触状态与置信集。
**雏形**：$z_t=[e_{t-K:t},\dot e_{t-K:t},\hat{\dot q}_{t-K:t},e^g_{t-K:t},\phi_{\rm wrist}]$ → $p(c_t),\hat f_t$，$c_t\in\{\text{free,touch,stable,slip,jam}\}$；CGP 用 $c_t$ 门控位置空间原语：**上提门**（stable 连续 m tick 才 lift）、**插入螺旋**（jam 时位置空间螺旋搜索 $r_k e^{-\lambda k}$）、**滑移再夹**、**倾倒监护**。零硬件、纯接口合法。

### 灵感 2「可用性评估」→ UXB-Governor 交互质量治理 + Usab-Serve 服务架构 + 校准自评估
**直觉**：F26 把「交互质量」变成官方明示的展示维度——把延迟稳定性、动作规律性、良构率当作**一等优化目标**：输出契约（形状/dtype/限速/NaN 守卫）、传输契约（image_resize 压带宽、obs 键最小化）、服务契约（N 端口共享单模型 + 逐端口状态隔离 + 并发微批，正面回应 F27 点名的两个坑）。更进一步，「可用性」的深层含义是**校准的自我能力评估**：对每回合维持校准的成功概率 $\hat p^{\rm succ}_t$（E-Front-Stage 先验 × 接触证据 × 验证器），映射到执行风格（chunk 长度、 dwell/限速、重观察频率），并在「场景不可挽回」时安全收场——把泛化场景里的人工干扰从「灾难」变成「可用性事件」。
**雏形**：延迟控制用令牌桶+逐端口公平队列+尾延迟看门狗（超阈自动缩 chunk）；规律性用 slew 限幅 $\|\Delta a\|_\infty\le\sigma_{\rm style}$；校准用 split-conformal，ECE ≤ 0.05 为门。

### 灵感 3「语言指令」→ LGO 语言地面化执行：计划先验 + 低频验证器 + Verified-Stop + 恢复菜单
**直觉**：指令虽每回合一条，但 32 任务指令离线已知（F28 任务名+示例句式）——离线用 LLM 把指令+改写集挖掘成**阶段计划图** $\Pi=(V_{\rm stage},E)$（对齐 HTD 的阶段划分，参数槽：目标物体/目标区域），在线按嵌入检索计划，把 HTD 的阶段先验从「均匀/演示统计」升级为「语言计划先验」——直接缓解 R-T17 阶段模糊。再挂一个**低频开放词汇验证器**（头相机，每 K tick 一次，异步不阻塞）：(a) 成功核验→**Verified-Stop**：达成后只发「保持当前位姿」的 hold chunk，杜绝成功后乱动碰倒物体（这是 step 分与 SR 的双重损失源）；(b) 失败特征（如 grasp 阶段后 in-gripper 检查失败=掉落）→ 触发恢复菜单（重新接近/再夹/重对准）。
**雏形**：$p(s_t)\propto p_{\rm HTD}(s_t|o_{1:t})\cdot\pi_{\rm plan}(s_t|\Pi_l,\hat s_{t-1})\cdot p_{\rm P-VCFE}(c_t\to s_t)$；验证器输出 $\upsilon_t\in\{\text{progress,verified,fail}\:_j\}$ 三值流，入 E-Front-Stage 证据。

## 4. 统一命题（SC2M-7 / TEMPO-FUSE / UniBot-V3）

$$\boxed{\text{UniBot-V2 底盘（修正后）} \xrightarrow{\ \text{P-VCFE 虚拟力觉 + CGP 接触门控}\ } \text{接触富集任务破局} \xrightarrow{\ \text{UXB 交互质量治理 + Usab-Serve}\ } \text{可信度维度占位} \xrightarrow{\ \text{LGO 语言计划/验证/恢复}\ } \text{阶段冷启动与 post-success 双修}}$$

四句话：接口修正把上轮力矩级闭环降维成 chunk 级（合法且诚实）；**P-VCFE 用指令差+视觉蒸馏重构力觉通道**（力觉传感）；**UXB 把官方交互质量指标变成计分外护城河并加上校准自评估**（可用性评估）；**LGO 把一句话指令结构化成计划先验+验证器+恢复策略**（语言指令）；三者零梯度、纯记账/门控/检索，全部接口合法，打包为 UniBot-V3 版本化交付。

## 5. 持续迭代创新点清单（深化与修剪，非推倒）

### 5.0 继承清单状态表

| 清单项 | 状态 | 本轮动作 |
|---|---|---|
| IL-A HTD 分层任务分解（SC2M-6） | **深化** | 获得 LGO 语言计划先验（冷启动缓解），阶段先验从演示统计 → 语言计划图 |
| IL-B E-Front-Stage 阶段条件后验（SC2M-6） | **深化** | 证据流扩展：P-VCFE 接触状态、验证器三值流作为阶段归因的辅助观测 |
| IL-C 材料板 + AFW+SRA 飞轮 + Small-Shot + Role Consistency | **保持** | 不变；材料板分层验证增加「接触富集」分层轴 |
| IL-D SPAC 1kHz 仿真预测避障（SC2M-6） | **降级改造** | → chunk 级候选目标仿真筛选 + chunk 目标安全筛选器（替代力矩级 CBF） |
| IL-E VSEC 虚实融合进化（SC2M-6） | **转用+修剪** | 仿真副本转 P-VCFE 合成标签工厂 + 参数审计；**反事实伪观测注入剪除**（R-T20 收益/风险倒挂） |
| IL-F JOE 动量观测器组（SC2M-5） | **✂ 剪除** | 接口无力矩观测（F23），由 P-VCFE 指令差软观测替代 |

### 5.1 IL-1 P-VCFE：指令差虚拟力觉通道（力觉传感）
- **动机**：F23 接口零力觉，F28 接触富集任务占比高且是成功率洼地；接触瞬间视觉信息量骤降，本体感觉里却藏着指令差这一受力量表。
- **与现有方案差异**：榜单方案（VLA 端到端）把 obs 原样喂模型，无显式接触状态；学界力觉方案依赖 F/T 传感器或触觉阵列，本赛事通道不存在。P-VCFE 是「接口内重构传感器」，属无人占据的维度。
- **技术可行性**：高。指令差特征接口免费；教师标签由腕相机+VLM 弱监督+200 条人工审计；PD 伺服引起的基础滞后用逐速度/逐位姿自由运动基线 $b(v,\text{pose})$ 归一化；conformal 校准给出决策置信集。
- **所需资源**：32k episodes 的离线挖掘（2–3 GPU·天）；轻量 GRU/MLP 学生（<1M 参数）；1 人周。
- **落地步骤**：①腕相机教师标签管线（相对像素运动判 stable/slip）→ ②VSEC 仿真副本回放合成 command-gap 标签 → ③教师-学生蒸馏 + conformal → ④接入策略观测与 CGP 门控 → ⑤E-F1~E-F3 实测门。
- **风险**：指令差被伺服带宽/网络节拍混淆（R-V1，本轮最大风险，见 §7）；腕相机遮挡（学生本体-only 部署 + 头相机兜底）。

### 5.2 IL-2 CGP 接触门控原语（力觉传感→执行）
- **动机**：接触状态只有驱动了控制决策才变成分数；「早提/硬怼/滑移不补夹」是接触富集失败的三板斧。
- **与现有方案差异**：不是学一个更好的 VLA，而是在 VLA 输出之上加**门控的位置空间原语**（上提门/插入螺旋/再夹/倾倒监护），可解释、可回退（门全开=原始策略）。
- **技术可行性**：高。全部输出仍是位置 chunk；螺旋/门控逻辑为显式规则+少量可学参数。
- **资源**：0.5 人周；0 新算力。
- **步骤**：①按任务类型注册原语表（LGO 计划图指定）→ ②接触门控接入 → ③回退开关与消融。
- **风险**：门控过保守拖慢正常任务（用门开概率随 E-Front-Stage 阶段后验自适应）。

### 5.3 IL-3 UXB-Governor + Usab-Serve（可用性评估）
- **动机**：F26 官方记录延迟波动与动作规律性并可公示；F27 点名共享后端的并发与状态隔离两大坑——这是「白送分」且护城河式的工程维度。
- **与现有方案差异**：头部方案优化模型精度，几乎无人把「交互质量」当一等目标系统治理；也无人做**校准自评估**驱动的执行风格调制。
- **技术可行性**：高。image_resize/obs 最小键集/chunk 自适应/限速契约全部接口内；run_client + example_env 本地即可复现官方校验与延迟计量。
- **资源**：1 人周工程；0 新模型。
- **步骤**：①输出契约与预校验器（零 ACTION REJECTED 硬门）→ ②传输预算（头 240×320/腕 320×240，键最小化，延迟回归测试）→ ③N 端口共享后端（逐端口状态槽+微批+看门狗）→ ④conformal 校准 p_succ → 风格映射（chunk 1↔8、限速 σ、重观察率）→ ⑤不可挽回场景安全收场。
- **风险**：限速伤任务性能（风格条件化：自由运动松、接触/运输紧）；共享后端队头阻塞（逐端口队列+微批上限）。

### 5.4 IL-4 LGO 语言地面化执行（语言指令）
- **动机**：F25 指令每回合一条且 32 任务离线已知；语言里免费携带计划、成功判据、目标指代；R-T17 阶段模糊与 post-success 乱动都缺这一层。
- **与现有方案差异**：现有 VLA 把语言当条件嵌入；LGO 把语言当**可执行结构**（计划图先验 + 三值验证流 + 恢复菜单），且 Verified-Stop 直击 step 分。
- **技术可行性**：中高。指令挖掘用本地 LLM（离线，一次性）；验证器用开放词汇检测（异步，每 K tick，不阻塞 get_action）；未见指令回退通用计划。
- **资源**：1 人周 + 2 GPU·天（离线挖掘+验证器蒸馏）；在线增加约 0.5GB 显存。
- **步骤**：①32 任务指令+改写集 LLM 计划挖掘 → ②计划图嵌入索引 + HTD 先验融合 → ③验证器部署与 K 节流 → ④Verified-Stop 与恢复菜单 → ⑤E-L1~E-L3 实测门。
- **风险**：验证器误报成功（双视角复验+接触证据共证）；未见句式（检索阈值+通用计划回退）。

## 6. 风险表（新增强化）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V1 | 指令差混淆：伺服带宽/网络节拍/负载变化的自由运动基线漂移 → 接触误检，级联污染 CGP 与账本 | 逐速度×位姿桶基线 + 漂移在线重估；conformal 置信集；**不可逆动作（lift/insert）要求视觉共证门**；接触决策阈值按任务自适应 | 纯视觉接触检测 + 超保守门控（仅 lift 门） |
| R-V2 | 视觉弱标签噪声/腕相机遮挡 | 教师标签平滑+人工审计 200 条；本体-only 学生部署；头相机兜底 | 退回原始策略（门全开） |
| R-U1 | 限速/契约伤任务性能 | 风格条件 σ；契约只约束「良构」不约束「语义」；消融开关 | 关闭限速，仅保留预校验 |
| R-U2 | 共享后端队头阻塞/状态串台 | 逐端口 FIFO+微批上限+状态槽隔离+端口级看门狗 | 每端口独立进程（N 份模型） |
| R-L1 | 验证器误报/延迟 | 双视角复验+接触证据共证；异步 K 节流；失败静默降级 | 关闭 Verified-Stop，保留计划先验 |
| R-L2 | 未见指令句式 | 检索阈值 + 通用 approach-grasp-place 计划回退 | 退回纯 HTD 演示先验 |
| R-T1–R-T21 | 上轮全量继承 | 继承缓解（SPAC 降级后 R-T18 时延抖动风险**自动消解**；JOE 剪除后 R-T12 部分消解） | 继承回退链 |

## 7. 本轮最大风险

**一句话**：R-V1——P-VCFE 的全部价值建立在「指令差可分离接触信号」这一物理前提上，而该前提受**伺服带宽、网络节拍、位姿/负载相关的基线漂移**三重混淆，若校准集外的漂移未被 conformal 置信集捕获，接触误检会经由 CGP 门控与 E-Front-Stage 归因**级联放大**成整系统性能塌方；唯一可靠解是「不可逆动作强制视觉共证」的保守门控，但共证依赖腕相机，遮挡场景下只能退化为纯视觉检测，力觉优势归零。

## 8. 一句话押注

**当前最值得押注的创新点：P-VCFE「指令差虚拟力觉 + CGP 接触门控原语」——零硬件、纯接口合法、直击插拔/拉链/输液/挂杯等接触富集任务这一全榜单共同的成功率洼地，且没有头部团队能靠堆模型参数复制它。**
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V3-RL1 产物：SC2M-7（TEMPO-FUSE / UniBot-V3）完整算法设计

## 1. 算法名称
**TEMPO-FUSE**：**F**orce-proxy × **U**sability × **S**emantic **E**xecutive（力觉传感 × 可用性评估 × 语言指令）三支柱融合；发布名 **UniBot-V3**（第三版版本化交付）。
= SC2M-6（UniBot-V2）底盘**接口修正后**（JOE✂→P-VCFE 替代；SPAC 1kHz→chunk 级筛选；VSEC 反事实注入✂、仿真副本转标签工厂）+ 三支柱新增：**P-VCFE**（指令差虚拟力觉）、**CGP**（接触门控原语）、**UXB**（交互质量治理+校准自评估）、**Usab-Serve**（N 端口服务架构）、**LGO**（语言计划/验证/恢复）。

## 2. 核心思想（五句）
1. **力觉是接口内的信号重构问题**：评测端执行位置指令而观测达成位置，指令差 $e_t=q^{\rm cmd}_t-q^{\rm obs}_t$ 在自由运动下只含伺服滞后（可用基线归一化），接触下显著偏离——腕相机视觉接触证据做教师，蒸馏出本体-only 学生，conformal 校准后成为接口合法的「虚拟力觉通道」（P-VCFE）；
2. **接触状态必须驱动控制才变成分数**：上提门（stable 连续 m tick 才 lift）、插入螺旋（jam 时位置空间衰减螺旋搜索）、滑移再夹、倾倒监护四原语由 $c_t$ 门控，门全开=原始策略，可解释可回退（CGP）；
3. **交互质量是官方明示的计分外维度**：输出契约（形状/dtype/限速/NaN 守卫，零 ACTION REJECTED 硬门）、传输契约（image_resize 压带宽+键最小化）、服务契约（N 端口共享单模型+逐端口状态隔离+微批），叠加 conformal 校准的每回合成功信念 $\hat p^{\rm succ}_t$ 驱动执行风格调制（UXB+Usab-Serve）；
4. **一句话指令是一等结构信息**：32 任务指令离线 LLM 挖掘成阶段计划图，在线检索融合 HTD 阶段先验（冷启动缓解）；低频开放词汇验证器输出 {progress, verified, fail_j} 三值流，verified 触发 **Verified-Stop**（只发 hold chunk，杜绝成功后碰倒），fail 特征触发恢复菜单（LGO）；
5. 全部新增**零梯度、纯记账/门控/检索**，合法性 = 参数集合不变 + F23 接口键集逐项申报 + chunk 目标安全筛选器兜底；整体以 UniBot-V3 版本门槛交付（params_hash + 契约配置 hash 前后一致 + 确定性模式）。

## 3. 形式化定义

### 定义 0（接口继承修正声明）
继承 SC2M-6 的 E-Front-Stage（账本 Ledger[k][i][s]）、Scene-Ont、材料板、AFW+SRA、Small-Shot、Role Consistency；修正：执行粒度统一为 **chunk 级**（get_action 返回 $T_a$ 步位置目标）；安全层为 **chunk 目标安全筛选器** $\mathcal S$：对候选 chunk 目标 $\{a_{t:h}\}$ 在仿真副本中前向校验碰撞/限位/奇异，不通过则替换为回退目标（原地保持或回撤 2cm）。E-Front-Stage 证据流扩展为 $(y_e,z_e,\bar\ell_e,\bar e_e) + (\bar c_{e,s},\,\upsilon_e)$：阶段加权接触统计与验证器三值流。

### 定义 1（P-VCFE：指令差虚拟力觉通道）
**指令差**：每 tick 记录我方上次下发目标与观测达成状态，
$$e_t = q^{\rm cmd}_{t-\tau_d} - q^{\rm obs}_t \in \mathbb R^7,\qquad e^g_t = g^{\rm cmd}_{t-\tau_d} - g^{\rm obs}_t$$
其中 $\tau_d$ 为指令-达成延迟（由堆叠偏移扫描互相关在线估计）。**基线归一化**：自由运动段基线 $b(v_{t}, \text{pose}_t)$ 按（速度分位 × 位姿桶）二维网格维护（在线 EMA 更新），$\tilde e_t = e_t - b(\hat v_t, \text{pose}_t)$。
**特征**：$z_t = [\tilde e_{t-K:t},\, \Delta\tilde e_{t-K:t},\, \hat{\dot q}_{t-K:t},\, e^g_{t-K:t},\, \phi_{\rm wrist}(o^{\rm wrist}_t)]$，$K=12$（≈0.4s），$\hat{\dot q}$ 由堆叠偏移有限差分。
**输出**：接触状态 $p(c_t\mid z_t)$，$c_t\in\{\text{free, touch, stable, slip, jam}\}$；力代理 $\hat f_t=\sigma(w^\top \tilde e_t)\in\mathbb R_+$；split-conformal 置信集 $C_t$（覆盖率 0.9），**决策仅当 $c_t$ 一致支配 $C_t$**。
**训练**：教师 = 腕相机时序模型（夹爪-物体相对像素运动≈0 且夹爪闭合→stable；物体像素漂移→slip；指令运动停滞→jam），标签源 = VLM 弱监督 32k episodes + 200 条人工审计；学生 = 本体-only GRU（<1M 参数）；VSEC 仿真副本回放数据集轨迹+匹配带宽 PD 伺服合成 $\tilde e$ 补充监督。损失 $\mathcal L=\text{CE}+\lambda_f\text{MSE}(\hat f, f_{\rm weak})$ + 标签平滑。
**成本**：2–3 GPU·天 + 1 人周；在线 <0.5ms/tick（GRU 增量步进）。

### 定义 2（CGP：接触门控原语）
原语表（由 LGO 计划图按任务类型注册）：
- **上提门 LiftGate**：$s_{\rm lift}=1$ 当且仅当 $\sum_{i=t-m+1}^{t}\mathbb 1[c_{i}=\text{stable}]\ge m\ (m{=}8)$ 且 in-gripper 视觉检查通过；否则执行再闭合（≤2 次），仍失败→重接近；
- **插入螺旋 InsertSpiral**：jam 状态下（$\|\tilde e_t\|>\theta_{\rm jam}$ 且零进度）chunk 目标改为 $x_{\rm cmd}\leftarrow x_0 + r_k[\cos k\omega,\sin k\omega,-\delta]$，$r_k=r_0e^{-\lambda k}$；碰撞类（$c=\text{free}$ 但 $\|\tilde e\|$ 脉冲）→回撤 2cm 重对准；
- **滑移再夹 ReGrip**：slip → 夹爪步进闭合 + EE 冻结 3 tick；连续 ≥3 次 slip → 重接近；
- **倾倒监护 PourWatch**：液体/穿刺任务期间倾倒速率受 $\hat f_t$ 与腕相机液面特征共同门控。
门控概率 $p_{\rm gate}(c\to\text{原语})$ 随 E-Front-Stage 阶段后验自适应（阶段条件阈值 $\theta_{c}(k,s)$，收缩形式同 Scene-Ont）。**回退**：全部门开=原始策略直通。

### 定义 3（UXB-Governor：交互质量治理 + 校准自评估）
**输出契约**：形状/dtype 固定模板 + token 双载（metadata 与每步 meta.token）；slew 限幅 $\|\Delta a\|_\infty\le\sigma_{\rm style}$；NaN/Inf/越限预校验器（预校验失败=本地回退目标，**官方侧零 ACTION REJECTED 为硬门**）；确定性模式（固定种子、关 dropout）。
**传输契约**：`image_resize`：head 240×320、wrist 320×240；`obs_delta_indices` 键最小化（仅策略消费键 + P-VCFE 键）；延迟预算回归测试（评估端实测 step 时间 EMA > 阈值 → 自动缩 chunk 8→4→1）。
**服务架构 Usab-Serve**：单模型实例 + N 个隔离状态槽（逐端口 reset/历史缓冲/账本视图）；调度 = 逐端口 FIFO 公平 + 并发微批（上限 B）；端口级看门狗（超时→该端口回退目标）。正面回应 F27 两坑：并发互阻（微批+公平队列）、状态串台（槽隔离）。
**校准自评估**：每回合 $\hat p^{\rm succ}_t=\sigma(\alpha\bar v_{k,s}+\beta\upsilon_t+\gamma\bar c_{t})$（E-Front-Stage 阶段先验 + 验证器 + 接触统计），split-conformal 校准（ECE ≤ 0.05 为门）；**风格映射**：$\hat p<0.2$ → 保守风格（chunk=1、$\sigma$ 紧、重观察率↑）；$\hat p>0.8$ → 常规；**不可挽回收场**：场景不可恢复证据（验证器 fail_j × 接触证据）→ 安全保持 + ≤2 次恢复尝试 + 记账（避免灾难性连续输出）。

### 定义 4（LGO：语言地面化执行）
**离线计划挖掘**：对 32 任务官方指令句式 + LLM 改写集（每任务 ≥50 改写），挖掘阶段计划图 $\Pi=(V_{\rm stage},E)$：阶段模板（approach/grasp/transfer/insert/verify/...）+ 参数槽（目标物体、目标区域、容器）；嵌入（冻结文本编码器）建 FAISS 索引。
**在线**：指令串 $l$ → 检索 $\hat\Pi=\arg\max_\Pi \cos(e(l),e(\Pi))$（阈值 $\theta_\Pi$，未达→通用 approach-grasp-place 计划）；**阶段先验融合**：
$$p(s_t\mid\cdot)\ \propto\ p_{\rm HTD}(s_t\mid o_{1:t})\cdot\pi_{\rm plan}(s_t\mid\hat\Pi,\hat s_{t-1})\cdot p_{\rm P\text{-}VCFE}(c_t\to s_t)$$
**验证器**：开放词汇检测器（蒸馏小模型，0.5GB）于头相机异步运行，每 $K{=}10$ tick 一次，输出 $\upsilon_t\in\{\text{progress, verified, fail}_j\}$；**Verified-Stop**：verified 后连续 2 个视角微移复验通过 → 只发 hold chunk（重复达成位姿）直至回合结束；**恢复菜单**：fail_j 按计划图 $E$ 边选择（re-approach/re-grip/re-align），执行结果回馈 E-Front-Stage。

### 定义 5（合法性统一声明）
在线全程零梯度；参数集合 = 主干+微专家+头（离线冻结）+ P-VCFE 学生 + 验证器；账本/基线网格/conformal 分位数均为统计记账；F23 观测键集逐项申报（含语言 [0] 规则）；UniBot-V3 版本审计 = params_hash + 契约配置（image_resize/obs_delta_indices/chunk）hash + 账本一致性校验。

## 4. 算法步骤

### 训练阶段（离线）
```python
# T1–T2 飞轮冷启动 + 联合训练（继承 SC2M-5/6，材料板分层验证新增「接触富集」轴）
# T3 P-VCFE 蒸馏
teacher_labels = mine_visual_contact(dsets_32k, wrist_cams, vlm_aug, manual_audit=200)
sim_labels     = vsec_replay_with_pd_servo(dsets_32k, bandwidth_matched=True)   # 合成 command-gap
pv_cfe = distill(student=GRU(proprio_only, <1M), teacher=teacher_labels,
                 aux=sim_labels, loss='CE + MSE + label_smooth')
calibrate_conformal(pv_cfe, coverage=0.9, grid=(vel_decile, pose_bucket))       # 基线 b 与分位数
# T4 LGO 计划挖掘
plans = llm_mine_plans(official_instructions_32, paraphrases>=50/task)
plan_index = faiss_index(embed(plans)); verifier = distill_open_vocab_detector(head_cams)
# T5 UXB 契约与预校验
contracts = build_output_contracts(slew_grid, dtype_template, token_double_carrier)
transport = latency_budget_search(image_resize, obs_keys, target_p99=100ms)     # 回归测试
serve = usab_serve(model, n_ports=N, state_slots=N, microbatch_cap=B)
# T6 CGP 注册 + E-Front-Stage 账本初始化（继承）+ UniBot-V3 版本审计
```

### 推理阶段（每 tick：get_action 调用内三段式）
```python
def get_action(obs):                                   # 由 PolicyService 按端口调用
    # —— 段1 感知与信念（<15ms）——
    z = build_command_gap_features(obs, my_cmd_history, baseline_grid)   # P-VCFE
    c_t, f_hat, C_t = pv_cfe.step(z)                                     # 接触状态+置信集
    if first_tick_of_episode: plan = retrieve_plan(obs['observation.language'])  # LGO
    p_s = htd_stage_posterior(obs, plan_prior=plan, contact_prior=c_t)   # 阶段后验（融合三源）
    ups = verifier_async.poll()                          # 三值流（异步，不阻塞）
    p_succ = calibrated_success_prob(p_s, ups, c_t)      # UXB 校准信念
    style = map_style(p_succ)                            # chunk/σ/重观察率
    # —— 段2 决策与生成（≤100ms p99）——
    i_star = efront_tournament(ledger[k], p_s)           # E-Front-Stage（继承）
    a_chunk = policy(obs, board_route=..., early_exit_budget=style.budget)  # 材料板+早退（继承）
    a_chunk = cgp_gate(a_chunk, c_t, f_hat, plan.primitives)   # 上提门/螺旋/再夹/监护
    a_chunk = safety_screen(a_chunk)                     # chunk 级仿真筛选（SPAC 降级版）
    a_chunk = contract_enforce(a_chunk, style.sigma)     # 限幅/良构/NaN 守卫
    # —— 段3 记账与发射 ——
    my_cmd_history.append(a_chunk[:1])                   # 指令差特征源
    if ups == 'verified' and double_check(): emit_hold_chunk(grace=True)   # Verified-Stop
    if ups in fail_signature and recovery_budget > 0: a_chunk = recovery_menu(plan, ups)
    if hopeless_evidence(ups, c_t, p_succ): a_chunk = safe_hold(contain=True)
    return {token, a_chunk}                              # 形状/dtype 契约模板
```
```python
# Usab-Serve 主循环（每端口线程 + 共享推理后端）
def serve_loop(port):                                   # 状态槽隔离，逐端口 FIFO
    while True:
        req = queue[port].get()
        with slot(port) as st:                          # reset/历史/账本视图隔离
            resp = microbatch_or_solo(req, backend, cap=B)
        watchdog.check(port)                            # 超时→回退目标
        transport_regulator.step()                      # 实测延迟 EMA→缩 chunk
```

## 5. 复杂度分析

| 项 | 量级 | 说明 |
|---|---|---|
| 参数/显存 | 继承主干 + P-VCFE 学生 <1M + 验证器 ≈0.5GB + 计划索引 <10MB | 单模型服务 32 任务；账本 30KB 不变 |
| 训练增量 | P-VCFE 蒸馏 2–3 GPU·天；LGO 挖掘+验证器 2 GPU·天；其余 0 | 全部离线 |
| 在线延迟（策略环） | P-VCFE <0.5ms + 阶段后验 <0.1ms + 锦标赛 <0.1ms + CGP/契约 <0.1ms + 策略主干（继承） | p99 ≤100ms 预算不变；验证器异步不入关键路径 |
| 传输体积 | 4 相机 480×640→(240/320)² 缩放后 payload ↓约 5–6× | 延迟稳定性直接受益（F24 杠杆） |
| 安全筛选 | chunk 级仿真前向 ≤2ms/次（仅在接触相关阶段触发，触发率约 15–30%） | 远低于原 1kHz SPAC 假设的算力风险（R-T18 消解） |
| 服务 | N 端口共享 1 份模型；微批 B=2–4；逐端口状态槽 O(episode) | 显存 N=3 场景 ↓至 1/3（对比每端口独立进程） |
| 人力 | P-VCFE 1 人周 + CGP 0.5 + UXB 1 + LGO 1 ≈ 3.5 人周 | 接口修正使上轮部分控制层工作量回冲 |

## 6. 正确性论证（命题 + 实测门）

- **命题 1（指令差接触可分性）**：位置伺服控制在自由运动下跟踪误差由控制带宽与速度决定，存在基线 $b(v,\text{pose})$ 使 $\|\tilde e_t\|$ 集中于 $\sigma_0$ 邻域；接触时环境约束力使达成加速度受限，$\|\tilde e_t\|$ 以 ≥1−δ 概率越出置信带。conformal 校准给出有限样本一致的错误率控制。**门 E-F1**：接触分类 F1 ≥0.85（vs 视觉教师）；free 误报率 ≤2%。
- **命题 2（上提门有效性）**：早提失败的充分条件是 lift 时刻 grasp 未稳定；LiftGate 以 stable 连续 m tick 为必要条件，将早提失败概率压至 $P(\text{误 stable} )^m$ 级。**门 E-F2**：接触富集子集 SR +≥10pp；早提失败 ↓≥50%。
- **命题 3（插入螺旋收敛性）**：衰减螺旋在单孔/单槽邻域内以 $O(1/\lambda\omega)$ 步覆盖半径 $r_0$ 的对准误差球；碰撞回撤保证不越安全域。**门 E-F2b**：PlugCharger/PlugInEthernet 两任务 SR 单独 +≥8pp。
- **命题 4（契约不变式）**：契约层是输出流的逐元素映射（限幅/替坏值/形状模板），不改变语义分布的支撑集；故 SR 至多受限速时间尺度影响、不受分布破坏影响。**门 E-U1**：run_client+评测模拟全流程零 ACTION REJECTED；p99 ≤100ms；抖动 σ ≤10ms。
- **命题 5（校准风格调制的单调安全性）**：$\hat p^{\rm succ}$ 低→更保守（chunk 短、限速紧、重观察多）在任何单调成功率-风险权衡下不劣于固定风格，前提是校准 ECE 有界。**门 E-U2**：ECE ≤0.05；人工干扰场景 SR 回退 ≤3pp（vs 无调制）。
- **命题 6（Verified-Stop 无损性）**：达成后 hold chunk 不改变已达成状态（重复当前位置），复验双视角把误报成功压至 $p_{\rm fp}^2$；相对「继续执行」仅去除随机扰动项。**门 E-L2**：成功回合步数 ↓≥15%，SR 无回退（±1pp 内）。
- **命题 7（语言计划先验改善阶段冷启动）**：计划图先验把阶段后验的先验熵从 $H(\pi_{\rm demo})$ 降至 $H(\pi_{\rm plan})+\mathrm{KL}(\pi_{\rm demo}\|\pi_{\rm plan})$ 的有界量，冷启动误归因率按后验样本复杂度 $\propto e^{\Delta H}$ 改善。**门 E-L1**：已知指令计划 top-1 ≥95%、改写 ≥85%；E17'（上轮阶段归因 KL 门）在先验融合后达标率提升。
- **命题 8（合法性）**：全链零梯度、参数集合与申报键集固定、输出契约与 token 双载符合 F23/F26/F27 规范。**门 E-X2**：UniBot-V3 审计通过；两模式（确定性/随机）分数差 ≤1%。

## 7. 实验设计（判定门）

| 编号 | 实验 | 判定门 |
|---|---|---|
| E-F1 | P-VCFE 接触分类 vs 视觉教师标签 + 仿真真值 | F1 ≥0.85；free 误报 ≤2%；slip recall ≥0.9 |
| E-F2 | 接触富集子集（PlugCharger/PlugInEthernet/ZipUp/HangCup/PourOutMedicine）SR | +≥10pp vs 门全开；早提失败 ↓≥50% |
| E-F2b | 插入螺旋单独消融 | 两插拔任务 +≥8pp |
| E-F3 | 遮挡鲁棒性（腕相机遮挡 50% 帧） | 本体-only 学生性能退化 ≤5pp |
| E-U1 | 交互质量（run_client + 评测模拟 harness） | 零 ACTION REJECTED；p99 ≤100ms；σ_jitter ≤10ms |
| E-U2 | 校准与风格调制 | ECE ≤0.05；人工干扰场景回退 ≤3pp |
| E-U3 | Usab-Serve 并发压力（N=3 端口并发） | 无队头阻塞超阈；状态零串台（逐端口 reset 隔离断言） |
| E-L1 | 语言计划检索 | 已知 top-1 ≥95%；改写 ≥85%；未见回退率 ≤10% |
| E-L2 | Verified-Stop | 成功回合步数 ↓≥15%；SR 无回退 |
| E-L3 | 验证器 | 成功核验 precision ≥0.95 / recall ≥0.9；异步延迟不入关键路径 |
| E-X1 | 端到端 UniBot-V3 vs UniBot-V2 | 平均 SR +≥5pp；接触富集 +≥12pp；交互质量指标全面不劣化 |
| E-X2 | 合法性/确定性审计 | 审计通过；两模式分差 ≤1% |
| E-X3 | 传输契约消融 | image_resize/键最小化对 SR 影响 ≤1pp、延迟 σ 改善 ≥30% |

## 8. 风险表与回退（继承 + 新增）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V1 | 指令差基线漂移→接触误检级联 | 逐速度×位姿桶基线+在线重估；conformal；不可逆动作视觉共证门 | 纯视觉检测+超保守门（仅 lift 门） |
| R-V2 | 视觉弱标签噪声/腕相机遮挡 | 标签平滑+人工审计；本体-only 学生；头相机兜底 | 门全开（原始策略） |
| R-U1 | 契约/限速伤性能 | 风格条件 σ；契约只管良构不管语义；消融开关 | 关限速留预校验 |
| R-U2 | 共享后端队头阻塞/串台 | 逐端口 FIFO+微批上限+状态槽+看门狗 | 每端口独立进程 |
| R-L1 | 验证器误报成功 | 双视角复验+接触证据共证；K 节流 | 关 Verified-Stop 留计划先验 |
| R-L2 | 未见指令句式 | 检索阈值+通用计划回退 | 退回 HTD 演示先验 |
| R-T1–R-T21 | 上轮继承（R-T18 时延抖动随 SPAC 降级**消解**；R-T12 随 JOE 剪除**部分消解**；R-T20 随反事实注入剪除**消解**） | 继承缓解 | 继承回退链 |

## 9. 本轮最大风险
**一句话**：R-V1——P-VCFE 的全部价值建立在「指令差可分离接触信号」上，而伺服带宽、网络节拍、位姿/负载漂移三重混淆若逃出 conformal 置信集，接触误检将经 CGP 门控与 E-Front-Stage 归因级联放大为整系统塌方；兜底是「不可逆动作强制视觉共证」的保守门控，但遮挡场景下只能退回纯视觉，力觉优势归零。

## 10. 一句话押注
**当前最值得押注：P-VCFE「指令差虚拟力觉 + CGP 接触门控」——零硬件、接口合法、直击接触富集任务成功率洼地，且是头部团队无法用更大模型复制的维度。**
<!-- ARTIFACT:END -->