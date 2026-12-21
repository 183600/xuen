# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 第 5 轮（灵感词：ROS2 / 场景驱动创新 / 论文发表）

**核心迭代**：在 SIM-INTERACT-PVS-EJD-RS（第 5 轮：ROS2 + 场景驱动 / 关节空间控制 / 扩散策略 / 论文发表）之上做叠加式升级，命名为 **SIM-INTERACT-PVS-EJD-RS-Next**（ROS2 + 场景 + 自主导航 + 通用操作 + 常识推理），五个维度叠加，不改变第 5 轮任何既有门控语义，仅在步骤 0/1/2/2.5/4/6 新增增量层，C15 兜底保持为最终硬闸门：

1. **ROS2 → 仿真到真机的中间件层（沿用第 5 轮，保持不变）**：见第 5 轮设计，ROS2 节点 $\text{Node}_{ctrl}$、硬件接口 $\text{HWIf}$、控制周期 $\Delta t_{ros}$ 与超时看门狗 $\mathcal{T}_{ros}$ 保持原样，主线程仅做门控与发布，扩散采样在独立非实时线程。

2. **场景驱动创新 → 场景库 + 场景条件扩散（沿用第 5 轮，保持不变）**：见第 5 轮设计，场景库 $\mathcal{S}$、最近邻检索 $z_{sc}=\text{Enc}_{sc}(x_{curr},\mathcal{S})$、注意力融合 $z_{ctx}=\text{AttnFuse}(z_{lang},z_{sc})$ 与场景条件扩散 $\pi_{diff}(a_{1:H}|x,z_{g_k},z_{lang},z_{sc})$ 保持原样。

3. **自主导航 → 拓扑/几何路径规划与跟踪（新增：第 5+1 轮）**：引入拓扑地图 $\mathcal{T}$ 与导航目标 $g_{nav}$；步骤 0 中，导航目标 $g_{nav}$ 经 Dijkstra/A* 在 $\mathcal{T}$ 上规划路径片段 $\mathcal{W} = \{w_1, \dots, w_L\}$；检索最近邻导航场景 $z_{nav} = \text{Enc}_{nav}(x_{curr}, \mathcal{T}, g_{nav})$；步骤 1 将 $z_{nav}$ 与 $z_{ctx}$ 经注意力融合，生成导航条件关节增量；步骤 2.5 增加路径一致性检查 $c_{nav}$ 确保机器人沿规划路径移动；步骤 5 新增导航权重收缩 $\sigma(-\beta_{nav}\cdot\mathcal{D}_{path})$.

4. **通用操作 → 操作原型库与动作分解（新增：第 5+1 轮）**：引入操作原型库 $\mathcal{P} = \{p_1, \dots, p_K\}$，每个原型对应特定动作类型（抓取、置换、推送、转动）；步骤 1 中，从 $\pi_{diff}$ 生成的关节增量 $\{â_{j,1:H}\}$ 中选择最匹配的原型 $p_{best} = \text{SelectProto}(\{â_{j,1:H}\}, \mathcal{P}, z_{lang})$；步骤 2.5 中，原型选择影响阻尼参数 $\lambda_{adapt}$ 的计算，确保动作在物理空间的通用可行性；步骤 5 中，原型匹配系数 $\sigma(-\beta_{proto}\cdot\mathcal{D}_{proto})$ 调谐谐波权重。

5. **常识推理 → 常识知识图谱条件化与过滤（新增：第 5+1 轮）**：引入常识知识图谱 $\mathcal{K} = (E, R, \mathcal{T}_{cs})$，包含物理常识（支撑、稳定性、物体永存）和社会常识（人类期望、安全边界）；步骤 2.5 中，$\mathcal{K}$ 条件化过滤扩散生成的动作 $\tilde a_j = \text{FilterByCS}(â_j, \mathcal{K}, z_{ctx})$；不通过常识检查的动作施加软惩罚 $\mathcal{L}_{cs}$ 或触发步骤 4 澄清；$\mathcal{L}_{cs}$ 并入 $\mathcal{L}_{SSL}$ 作为正则项；步骤 4 中，常识置信度 $\kappa_{sense}$ 参与触发条件判断；步骤 5 中，常识收缩系数 $\sigma(-\beta_{cs}\cdot\max(0,\eta_{th}-\kappa_{sense}))$ 调谐谐波权重。

6. **论文发表 → 消融矩阵 + 标准化指标 + 可重复性方案（沿用第 5 轮，保持不变）**：见第 5 轮设计。

**耦合关系**：自主导航路径 → 通用操作原型筛选 → 常识知识图谱过滤 → 伦理审查三态门控 → 关节域 FK/平衡/力矩（含真机反馈）/进度/critic 评分 → 谐波选择 → ROS2 硬件接口下发。语音通道复用于播报导航摘要、操作原型与伦理确认；SSL 后台新增场景对比损失 $\mathcal{L}_{sc}$ 与常识损失 $\mathcal{L}_{cs}$。五者与 PVS 构成「感知 → 导航 → 操作 → 伦理 → 执行 → 评估」的正循环。

**下轮遗留**：自主导航与真机里程计漂移校正、操作原型库构建与泛化性、常识知识图谱的更新与闭环、ROS2 实时抖动与帧预算 trade-off、常识推理对新领域的迁移性、论文消融与基线的统计显著性验证。

**本轮最大风险**：常识知识图谱 $\mathcal{K}$ 的片面性或过时导致 $\tilde a_j$ 过度过滤或漏掉关键物理约束，误导扩散策略生成违反物理常识的动作；自主导航路径规划在动态环境下的失效可能使导航条件化动作与当前真实状态脱节，两者叠加威胁 C15 硬闸门的有效性；仅能通过常识置信度阈值、导航轨迹监测、ROS2 超时降级与 C15 硬闸门组合检测与纠正。

**新增灵感整合（可复现性 / 开源 / 统计显著性）**：
- **可复现性** 于步骤 6 引入实验日志 $\mathcal{L}_{log}$，记录随机种子、ROS2 参数、场景 ID、导航目标、原型 ID、常识知识库版本、门控触发次数；产物区给出完整消融矩阵与置信区间，支撑论文发表。
- **开源** 在产物区附发布清单：算法代码、ROS2 功能包、场景库、操作原型库、常识知识图谱、基线实现、评测脚本，全部托管并附 DOI。
- **统计显著性** 产物区规定 Wilcoxon 符号秩检验与 Bonferroni 校正，成功率提升需 $p<0.05$ 且 95% 置信区间不含 0，避免偶然性结论。

**新增风险**：ROS2 真机硬件延迟与时钟不同步可能导致控制指令滞后，使 $c_{phy}$ 基于过时状态；操作原型库覆盖不足导致 OOD 任务下检索到错误原型，误导动作生成；常识知识图谱在跨领域迁移时的适配错误，两者均通过 ROS2 超时看门狗、常识置信度阈值、OOD 探针与 C15 硬闸门缓解。

**新增灵感整合（腕部相机 / 事件相机 / 价值对齐）**：
- **腕部相机**：在步骤 1 中新增腕相机观测编码 $z_{wrist} = \text{Enc}_{wrist}(I_{wrist}, \mathcal{S}_{wrist})$，将工具末端视角融入多模态注意力融合 $z_{ctx} = \text{AttnFuse}(z_{lang}, z_{sc}, z_{nav}, z_{proto}, z_{cs}, z_{wrist})$，用于工具姿态估计、碰撞检测与细粒度动作判断；步骤 2.5 中，腕相机视觉反馈影响自适应阻尼 $\lambda_{adapt}$ 的计算，确保工具运动的物理可行性。
- **事件相机**：在步骤 1 中新增事件相机编码 $z_{event} = \text{Enc}_{event}(\mathcal{E}_{ev})$，利用事件相机的高时延特性追踪快速运动与动态障碍物；步骤 2 中，事件相机条件化扩散策略 $\pi_{diff}(a_{1:H}|x,z_{g_k},z_{lang},z_{sc},z_{event})$，CFG 以 $z_{event}$ 条件引导运动特征；步骤 2.5 中，事件相机提供的动态边界信息用于路径一致性检查 $c_{nav}$ 的补充判断。
- **价值对齐**：在步骤 2.5 中引入价值对齐损失 $\mathcal{L}_{val}$，确保生成动作与人类意图/伦理规则对齐；$\mathcal{L}_{val}$ 与 $\mathcal{L}_{cs}$ 共同过滤违反价值的动作；步骤 4 中，价值置信度 $\kappa_{val}$ 参与触发条件判断；步骤 5 中，价值收缩系数 $\sigma(-\beta_{val}\cdot\mathcal{D}_{val})$ 调谐谐波权重，确保动作序列在价值空间的连续性。

**本轮最大风险**：腕部相机 extrinsic 标定错误或事件相机时间同步偏差导致 $z_{wrist/ev}$ 条件化错误，使扩散策略生成与真实状态不匹配的动作；价值对齐范式若定义不当可能过度限制动作多样性，抑制创新；两者叠加威胁 C15 硬闸门的有效性。仅能通过多模态一致性检查、传感器健康监测、ROS2 超时降级与 C15 硬闸门组合检测与纠正。

**新增灵感整合（异常检测 / 物体泛化 / 全身控制）——第 1 轮迭代**：
- **异常检测**：在步骤 0 中引入实时状态异常检测模块，监控关节扭矩、运动学残差与接触力检测，输出异常得分 $lpha_{ano} \in [0,1]$；$lpha_{ano} < lpha_{th}$ 触发保守降级策略，并通过 C15 硬闸门兜底确保安全。异常检测不仅用于风险监测，更在步骤 2.5/5 中作为软约束进入谐波权重收缩，确保检测到的异常状态得到优先保守处理。
- **物体泛化**：在步骤 1 中新增对象泛化编码 $z_{gen} = 	ext{Enc}_{gen}(x_{obj}, \mathcal{G}_{obj})$，利用常识知识图谱 $\mathcal{K}$ 中的物理属性外推能力，使扩散策略能够面向未见对象生成可行动作；步骤 2 中，$z_{gen}$ 与 $z_{ctx}$ 经多模态注意力融合，指导动作生成的物理约束；步骤 2.5 中，泛化距离 $D_{gen}$ 用于原型匹配的软过滤，缺失原型时回退至全身运动生成；步骤 5 中，对象泛化权重 $\sigma(-eta_{gen}\cdot(1-\eta_{gen}))$ 调谐谐波权重，确保泛化能力的持续性。
- **全身控制**：在步骤 2.5 中新增全身运动学一致性检查 $c_{fb,j} = \sigma_{min}(J_{fb}(q_{next,j})) > \sigma_{th}^{fb}$，确保关节增量在全身范围内无奇异点且姿态连续；步骤 3 中新增全身能耗检查 $c_{eff,j} = E_{fb,j} < E_{max}$；步骤 5 中，全身姿态权重 $\sigma(-eta_{fb}\cdot(1-c_{fb,j})) \cdot \sigma(-eta_{post}\cdot(1-c_{post,j}))$ 调谐谐波权重，确保动作在全身运动空间的连续性与可达性。

**本轮最大风险**：异常检测阈值 $lpha_{ano}$ 与全身运动学约束 $c_{fb,j}$ 之间的协同失效：当异常检测系统对正常的全身运动误报，或当全身奇异点约束在动态环境下过于保守导致有效任务被过度滤除时，两者叠加可能使系统频繁触发保守降级，既降低任务成功率，又可能因过度保守而触发 C15 硬闸门的频繁激活，长期运行下导致任务连贯性丧失与人类信任度下降；仅能通过线下阈值统计、动态阈值调度、多模态一致性检查与 C15 硬闸门的组合使用来缓解。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 灵感循环 · 第 6 轮（灵感词：腕部相机 / 事件相机 / 价值对齐）

## SIM-INTERACT-PVS-EJD-RS 仿真锚定 · 伦理审查 · 关节空间控制 · 扩散策略 · ROS2 真机闭环 · 场景驱动创新 · 腕相/事件/价值 算法设计（第 6 轮迭代）

> 灵感循环 · 第 6 轮（灵感词：腕部相机 / 事件相机 / 价值对齐）。在第 5 轮 SIM-INTERACT-PVS-EJD-RS-Next 之上做叠加式升级，命名为 **SIM-INTERACT-PVS-EJD-RS-Next-VA**（ROS2 + 场景 + 自主导航 + 通用操作 + 常识推理 + 腕相/事件/价值），六个维度叠加，不改变第 5 轮任何既有门控语义，仅在步骤 0/1/2/2.5/4/6 新增增量层，C15 兜底保持为最终硬闸门：

1. **ROS2 → 仿真到真机的中间件层（沿用第 5 轮，保持不变）**：见第 5 轮设计，ROS2 节点 $\text{Node}_{ctrl}$、硬件接口 $\text{HWIf}$、控制周期 $\Delta t_{ros}$ 与超时看门狗 $\mathcal{T}_{ros}$ 保持原样，主线程仅做门控与发布，扩散采样在独立非实时线程。

2. **场景驱动创新 → 场景库 + 场景条件扩散 + 多模态感知（修改：第 5+1 轮）**：在场景库 $\mathcal{S}$ 中新增腕相机/事件相机观测；步骤 0 中，从 wrist/事件相机检索补充场景 $z_{wrist/ev}$；步骤 1 中，注意力融合 $z_{ctx}=\text{AttnFuse}(z_{lang},z_{sc},z_{wrist},z_{event})$；步骤 2 中，扩散策略 $\pi_{diff}(a_{1:H}|x,z_{g_k},z_{lang},z_{sc},z_{wrist},z_{event})$ 条件化于多模态感知。

3. **自主导航 → 事件相机辅导的拓扑/几何路径规划与跟踪（修改：第 5+1 轮）**：引入事件相机事件流用于高速运动追踪；步骤 1 中，$z_{nav}$ 经事件相机编码 $z_{event} = \text{Enc}_{event}(x_{curr}, \mathcal{E})$ 与拓扑检索融合；步骤 2.5 中，事件相机提供动态障碍物边界用于路径修正。

4. **通用操作 → 腕部相机条件化的操作原型库与动作分解（修改：第 5+1 轮）**：引入腕部相机观测用于原型匹配评估；步骤 1 中，原型选择 $p_{best}$ 同时考虑关节增量 $\{â_{j,1:H}\}$ 与腕相机视角一致性；步骤 2.5 中，腕相机观测影响阻尼参数 $\lambda_{adapt}$ 的视觉反馈分支。

5. **常识推理 → 价值对齐条件化的常识知识图谱过滤（修改：第 5+1 轮）**：引入价值对齐原则 $\mathcal{L}_{val}$；步骤 2.5 中，$\mathcal{L}_{val}$ 与 $\mathcal{L}_{cs}$ 共同过滤违反价值的动作；步骤 4 中，价值置信度 $\kappa_{val}$ 参与触发条件判断；步骤 5 中，价值收缩系数 $\sigma(-\beta_{val}\cdot\mathcal{D}_{val})$ 调谐谐波权重。

6. **论文发表 → 消融矩阵 + 标准化指标 + 可重复性方案（沿用第 5 轮，保持不变）**：见第 5 轮设计。

**耦合关系**：自主导航路径 → 通用操作原型筛选（含腕相机/事件相机观测） → 常识/价值对齐过滤 → 伦理审查三态门控 → 关节域 FK/平衡/力矩（含真机反馈）/进度/critic 评分 → 谐波选择 → ROS2 硬件接口下发。语音通道复用于播报导航摘要、操作原型与伦理确认；SSL 后台新增事件相机损失 $\mathcal{L}_{ev}$ 与价值对齐损失 $\mathcal{L}_{val}$。五者与 PVS 构成「感知 → 导航 → 操作 → 价值 → 伦理 → 执行 → 评估」的正循环。

**下轮遗留**：腕相机标定与 extrinsic 校准、事件相机稀疏性与时间重建、价值对齐范式的形式化定义与量化评估、ROS2 多传感器同步精度、常识推理与价值对齐的交互边界、论文消融与基线的统计显著性验证。

**本轮最大风险**：腕部相机 extrinsic 标定错误或事件相机时间同步偏差导致 $z_{wrist/ev}$ 条件化错误，使扩散策略生成与真实状态不匹配的动作；价值对齐范式若定义不当可能过度限制动作多样性，抑制创新；两者叠加威胁 C15 硬闸门的有效性。仅能通过多模态一致性检查、传感器健康监测、ROS2 超时降级与 C15 硬闸门组合检测与纠正。

**新增灵感整合（可复现性 / 开源 / 统计显著性）**：
- **可复现性** 于步骤 6 引入实验日志 $\mathcal{L}_{log}$，记录随机种子、ROS2 参数、场景 ID、导航目标、原型 ID、常识知识库版本、腕相机标定参数、事件相机时间戳、价值对齐超参数、门控触发次数；产物区给出完整消融矩阵与置信区间，支撑论文发表。
- **开源** 在产物区附发布清单：算法代码、ROS2 功能包、场景库、腕相机标定数据、事件相机时间戳数据、价值对齐范式实现、基线实现、评测脚本，全部托管并附 DOI。
- **统计显著性** 产物区规定 Wilcoxon 符号秩检验与 Bonferroni 校正，成功率提升需 $p<0.05$ 且 95% 置信区间不含 0，避免偶然性结论。

**新增风险**：腕相机标错安装导致视角投影错误、事件相机时间戳乱序导致运动追踪混乱、价值对齐范式主观性难以量化，两者均通过ROS2传感器同步检查、外标校准常规化、价值对齐范式网格搜索标定与 C15 硬闸门缓解。

**本轮最大风险**：腕部相机 extrinsic 标定错误或事件相机时间同步偏差导致 $z_{wrist/ev}$ 条件化错误，使扩散策略生成与真实状态不匹配的动作；价值对齐范式若定义不当可能过度限制动作多样性，抑制创新；两者叠加威胁 C15 硬闸门的有效性。仅能通过多模态一致性检查、传感器健康监测、ROS2 超时降级与 C15 硬闸门组合检测与纠正。

### 符号定义

（继承第 5 轮全部符号：$z_{lang}, z_{g_k}, z_{action,j}, c_{LA,j}, c_{sim}, \gamma_{int}, \hat R_{sim}^{opt}, \text{SimRollout}, \text{Enc}_g, \text{Verb}_\eta, \hat\rho_\chi, c_{prog}, Q_j, \lambda_P, c_{vc}, \mathcal{L}_{SSL}, \mathcal{V}_{fix}, \mathcal{C}_{eth}, Critic_{eth}, \tau_{eth}^{soft}, \tau_{eth}^{hard}, r_{eth,j}, c_{eth,j}, q, \dot q, \ddot q, \tau_q, FK, J, q_{min}, q_{max}, \tau_{max}, \sigma_{th}, c_{phy,j}, c_{bal,j}, \pi_{diff}, \mathcal{L}_{diff}, \mu_{diff}, \sigma_{diff}, I(a_j), \kappa, \lambda_{adapt}, z_{nav}, z_{proto}, \mathcal{K}, \kappa_{sense}, \mathcal{L}_{cs}, \mathcal{T}_{ros}, \text{Node}_{ctrl}, \text{HWIf}, z_{sc}, \eta_{sc}, \mathcal{L}_{sc}, z_{wrist}, z_{event}, \mathcal{L}_{val}, \kappa_{val}, \mathcal{D}_{val}$ 等；新增：）

**腕相机层：**
- $\mathcal{S}_{wrist} = \{s_1^{w}, \dots, s_S^{w}\}$：腕相机观测库，$s_i^{w} = (I_{wrist,i}, z_{wrist,i}, \mathcal{C}_{eth,i}, \pi_{ref,i})$，包含工具末端视角图像与对应的元数据
- $z_{wrist} = \text{Enc}_{wrist}(I_{wrist}, \mathcal{S}_{wrist}) \in \mathbb{R}^{d_{wrist}}$：腕相机嵌入，经最近邻/ANN 检索或直接编码得到，编码网络为 egocentric-view CNN，输出工具相关语义特征
- $\eta_{wrist} \in [0,1]$：腕相机检测置信度，表示当前帧腕相机观测的可靠性，$\eta_{wrist} < \eta_{wrist}^{th}$ 触发保守降级（仅 $c_{eth}=1$ 候选，阻尼增大）
- $\mathcal{L}_{wrist}$：腕相机对比损失，并入 $\mathcal{L}_{SSL}$，惩罚与腕相机观测不一致的动作

**事件相机层：**
- $\mathcal{E}_{ev} = \{e_1, \dots, e_M\}$：事件相机事件流库，$e_m$ 为时间-极性对 $(t_m, p_m)$，记录时间戳 $t_m$ 和像素极性 $p_m \in \{-1, +1\}$
- $z_{event} = \text{Enc}_{event}(\mathcal{E}_{ev}, x_{curr}) \in \mathbb{R}^{d_{event}}$：事件相机嵌入，利用时间窗口积分或事件积分图编码，输出运动特征与动态障碍物位置编码
- $\eta_{event} \in [0,1]$：事件相机检测置信度，表示事件流的有效性与时间同步质量，$\eta_{event} < \eta_{event}^{th}$ 触发保守降级（路径规划回退、扩散条件保守）
- $\mathcal{L}_{ev}$：事件相机重建损失，并入 $\mathcal{L}_{SSL}$，确保事件编码与视觉编码的一致性

**价值对齐层：**
- $\mathcal{L}_{val}$：价值对齐损失，惩罚与人类意图/伦理规则偏离的生成动作；$\mathcal{L}_{val} = \mathbb{E}_{a \sim \pi_{diff}}[d_{val}(a, \mathcal{V}_{human})]$，其中 $d_{val}$ 为价值距离度量，$\mathcal{V}_{human}$ 为人类意图特征空间
- $\kappa_{val} = \text{Confidence}_{val}(â_j, \mathcal{V}, z_{ctx}) \in [0,1]$：价值置信度，评估生成动作是否符合人类意图与伦理规则，$\kappa_{val} < \kappa_{val}^{th}$ 触发保守降级
- $\mathcal{D}_{val} = \min_{v \in \mathcal{V}} \text{dist}(â_{1:H}, v)$：价值距离度量，衡量关节增量与人意向原型的匹配程度，数值越小表示与人类意图越一致
- $\mathcal{L}_{val}$ 并入 $\mathcal{L}_{SSL}$ 作为正则项，与 $\mathcal{L}_{cs}$ 共同约束动作空间，确保在物理约束与价值约束之间取得平衡

**算法步骤**

**步骤 0 - 分层计划维护（继承第 5 轮；新增腕相机/事件相机检索）**
```
if 新指令 or Replan:
    G = Decomp(z_lang)
    s_best, η_sc = Retrieve(S, x_curr)            # 场景检索（沿用第 5 轮）
    z_sc = Enc_sc(x_curr, S)
    g_{nav}, z_{nav} = RetrieveNav(\mathcal{T}, x_{curr}, g_{nav}^{goal})  # 新增：导航目标检索
    z_{nav} = Enc_{nav}(x_{curr}, \mathcal{T}, g_{nav})                    # 新增：导航嵌入
    p_{best}, z_{proto} = SelectProto(\{â_{j,1:H}\}, \mathcal{P}, z_{lang})  # 新增：原型选择
    z_{proto} = Enc_{proto}(p_{best}, \mathcal{P}, z_{lang})                # 新增：原型嵌入
    z_{wrist}, η_{wrist} = RetrieveWrist(\mathcal{S}_{wrist}, x_{curr})  # 新增：腕相机检索
    z_{event}, η_{event} = RetrieveEvent(\mathcal{E}_{ev}, x_{curr})      # 新增：事件相机检索
    TTS 播报计划摘要 + 场景摘要 + 导航摘要 + 伦理约束提醒（C_eth 摘要），操作员确认
    k = 1
# ROS2 节点初始化（沿用第 5 轮）
Node_ctrl.init(); HWIf.connect(); 订阅 /joint_states；发布 /joint_trajectory
z_g = Enc_g(g_k)
```

**步骤 1 - 语言 + 场景/导航/原型/常识/腕相机/事件相机编码（继承第 5 轮步骤 1；新增场景/导航/原型/常识/腕相机/事件融合）**
```
z_lang = LLM_encode(task_description)
z_sc = Enc_sc(x_curr, S)                          # 新增：场景嵌入
z_{nav} = Enc_{nav}(x_{curr}, \mathcal{T}, g_{nav})  # 新增：导航嵌入
z_{proto} = Enc_{proto}(p_{best}, \mathcal{P}, z_{lang})  # 新增：原型嵌入
z_{cs} = Enc_{cs}(x_{curr}, \mathcal{K})           # 新增：常识嵌入
z_{wrist} = Enc_{wrist}(I_{wrist}, \mathcal{S}_{wrist})  # 新增：腕相机嵌入
z_{event} = Enc_{event}(\mathcal{E}_{ev}, x_{curr})  # 新增：事件相机嵌入
z_ctx = AttnFuse(z_lang, z_{sc}, z_{nav}, z_{proto}, z_{cs}, z_{wrist}, z_{event})  # 新增：多模态注意力融合（新增：z_{wrist}, z_{event}）
c_LA_j = cos_sim(z_ctx, z_action_j) > τ_LA
```

**步骤 2 - 场景/导航/原型/常条件扩散采样与关节空间动作生成（替换第 5 轮步骤 2；新增 z_sc/z_nav/z_proto/z_cs/z_wrist/z_event 条件与 ROS2 线程隔离）**
```
{â_{j,1:H}}_{j=1..C} ~ π_diff(· | x_curr, z_g_k, z_ctx, z_sc, z_{nav}, z_{proto}, z_{cs}, z_{wrist}, z_{event})   # DDIM N_diff 步，CFG 以 z_ctx 条件（新增：z_{wrist}, z_{event}}
a_j = â_{j,1}                          # 关节增量，取首帧
z_action_j = MLP_action(a_j)
{x̂_{j,t}}_{t=1}^h = SimRollout(x_curr, a_j, h)            # 关节域仿真滚动，h=3
R̂_sim_j = Critic_ψ({x̂_{j,t}}, z_g_k)

# 创新点评分计算（继承第 5 轮）
μ_diff = (1/C) Σ_{j=1}^C â_{j,1}
σ_diff = sqrt((1/C) Σ_{j=1}^C ||â_{j,1} - μ_diff||_2^2)
I(a_j) = ||â_{j,1} - μ_diff||_2 / (σ_diff + ε) · (1 - r_{eth,j}) · (1 - λ_{proto} · 𝒟_{proto}) · (1 - λ_{cs} · (1 - κ_{sense}))
c_{inn,j} = I(a_j) ≥ τ_{inn}
```

**步骤 2.5 - 关节域平衡/导航/动力学可达/价值对齐（继承第 5 轮步骤 2.5；新增真机力矩反馈与常识/原型/价值过滤）**
```
q_next,j = q_curr + Δq_j
c_bal_j = ||Δω_j|| < ω_max ∧ CoM(q_next,j) ∈ P_support(q_curr)
c_nav_j = 𝒟_{path}(𝒲, q_next,j) < δ_{path}  # 新增：路径一致性检查，确保 q_next,j 沿规划路径 𝒲 移动
c_damp_j = λ_adapt(j) · ||Δω_j|| < ω_max
λ_adapt(j) = λ_0 · σ(α · r_{eth,j} - β · ||Δq_j||) · σ(−γ_{proto} · 𝒟_{proto})  # 新增：原型影响阻尼
# 新增：真机力矩反馈（真机模式下）
τ_hw,j = HWIf.read_torque(j); c_hw_j = ||τ_hw,j||_∞ ≤ τ_max · (1 - margin)
# 新增：常识过滤（真机模式下）
κ_{sense,j} = Confidence_{cs}(â_j, 𝒦, z_{ctx});  c_{cs,j} = κ_{sense,j} ≥ κ_{th}  # 常识置信度检查
# 新增：价值对齐过滤（真机模式下）
κ_{val,j} = Confidence_{val}(â_j, 𝒱, z_{ctx});  c_{val,j} = κ_{val,j} ≥ κ_{val}^{th}  # 价值置信度检查
c_phy_j = 关节限位 ∧ 力矩上限 ∧ 奇异点回避 ∧ 碰撞自由 ∧ c_hw_j ∧ c_{cs,j}   # 关节域硬约束（新增 c_{cs,j}）
c_val_j = κ_{val,j} ≥ κ_{val}^{th}               # 价值约束标记
```

**步骤 3 - 物理可达性 + 能力匹配（继承第 4 轮；FK 在关节域）**
```
x_next_j = FK(q_next,j)
T_j = Δt_ctrl · Σ(r_d · Δq_j²);  c_cap_j = T_j < T_max
```

**步骤 3.5 - 轨迹优化（继承第 4 轮；不变）**
```
{x̂_{j,t}^{opt}} = T_opt(a_j, z_g_k, h)
R̂_sim,j^{opt} = Critic_ψ({x̂_{j,t}^{opt}}, z_g_k);  c_sim_j = R̂_sim,j^{opt} > τ_sim
```

**步骤 3.7 - 两阶段前瞻（继承第 4 轮，不变）**
```
取 R̂_sim,j^{opt} 排名前 K_j 的候选（K_j=3）：
  以 x̂_{j,h}^{opt} 为初态，采样 C'=2 个后继动作，滚动+打分 → V_succ
Q_j = R̂_sim,j^{opt} + λ_P · max V_succ
```

**步骤 3.8 - 进度门控（继承第 4 轮，不变）**
```
c_prog_j = ρ̂(x_next_j, z_g_k) ≥ ρ̂(x_curr, z_g_k) − δ_prog
若 κ_ρ < τ_ρ：门控软失效（按 1 处理，交由澄清通道兜底）
```

**步骤 3.9 - 伦理审查三态门控（继承第 4 轮，不变）**
```
r_eth,j = Critic_eth(x_curr, a_j, z_ctx)
c_eth,j = 1            if r_eth,j ≤ τ_eth^soft       # 允许
c_eth,j = 0.5          if τ_eth^soft < r_eth,j ≤ τ_eth^hard  # 软确认 → 步骤 4 澄清
c_eth,j = 0            if r_eth,j > τ_eth^hard      # 禁止 → 权重置零，C15 兜底
```

**步骤 4 - 交互置信度与澄清闭环（继承第 5 轮；新增 OOD 导航/原型/常识/价值触发）**
```
γ_int = Confidence(z_ctx, {Q_j})
触发条件：γ_int < τ_int ∨ c_vc = 0 ∨ 进度停滞 > N_stall ∨ ∃j: c_eth,j = 0.5 ∨ η_sc < η_th ∨ κ_{sense} < κ_{th} ∨ η_{wrist} < η_{wrist}^{th} ∨ η_{event} < η_{event}^{th} ∨ 𝒟_{proto} > 𝒟_{th} ∨ 𝒟_{path} > δ_{path}   # 新增：OOD 导航/原型/常识/价值触发澄清
```

**步骤 4.5 - 语音解释闭环（继承第 5 轮；新增场景/导航/原型/常识/价值说明）**
```
s_plan = Verb(z_g_k, a_best, γ_int, r_eth,best, η_sc, z_{nav}, κ_{sense}, p_{best}, η_{wrist}, κ_{val})   # 播报子目标、动作、置信度、伦理风险、场景置信度、导航目标、常识置信度、原型类型、腕相机置信度、价值置信度
z_vc^txt = Enc_g(s_plan); c_vc = cos(z_ctx, z_vc^txt) > τ_vc
TTS(s_plan) 播报
```

**步骤 5 - 谐波选择（继承第 5 轮；新增导航/原型/常识/价值置信度收缩）**
```
w̃_j = w_j · σ(−β_adv·max(0,m_th−m_j)) · σ(−β_bal·||Δω_j||) · σ(−β_tra·ℒ_traj)
       · c_LA_j · c_sim_j · c_phy_j · c_cap_j · c_int_j · c_prog_j · c_eth_j
       · σ(−β_inn·max(0,κ−I(a_j))) · σ(−β_sc·max(0,η_th−η_sc)) · σ(−β_nav·𝒟_{path}) · σ(−β_proto·𝒟_{proto}) · σ(−β_cs·(1−κ_{sense})) · σ(−β_wrist·(1−η_{wrist})) · σ(−β_event·(1−η_{event})) · σ(−β_val·(1−κ_{val}))   # 新增：导航/原型/常识/价值置信度收缩
# c_eth_j = 0 时权重置零（C15 兜底）；η_sc < η_th 时额外收缩并保守降级；κ_{sense} < κ_{th} 时额外收缩并保守降级；η_{wrist} < η_{wrist}^{th} 时额外收缩并保守降级；η_{event} < η_{event}^{th} 时额外收缩并保守降级
```

**步骤 6 - 子目标推进与自监督更新 + ROS2 真机下发（继承第 5 轮；新增 ROS2 执行与论文日志）**
```
if ρ̂(x_curr, z_g_k) > ρ_done: k ← k+1（k>M → 任务完成，TTS 播报收尾）
# ROS2 真机下发（新增：第 5+1 轮）
if not T_ros:  Node_ctrl.publish_trajectory(a_best)  # 通过 /joint_trajectory 下发
else:          safety_stop()                          # 超时看门狗触发，安全静止
# 导航/原型/常识/价值后处理（新增：第 5+1 轮）
c_{nav,j} = σ(−β_nav·𝒟_{path,j})  # 导航一致性权重
c_{proto,j} = σ(−β_proto·𝒟_{proto,j})  # 原型匹配权重
c_{cs,j} = κ_{sense,j}  # 常识置信度权重
c_{val,j} = κ_{val,j}  # 价值置信度权重
# 腕相机/事件相机后处理（新增：第 5+1 轮）
c_{wrist,j} = σ(−β_{wrist}·(1−η_{wrist,j}))  # 腕相机一致性权重
c_{event,j} = σ(−β_{event}·(1−η_{event,j}))  # 事件相机一致性权重
# 后台自监督更新（继承；新增 L_ev, L_val）
L_SSL = λ_d L_dyn + λ_n L_NCE + λ_ρ L_ρ + λ_c L_cyc + λ_diff L_diff + λ_sc L_cs + λ_cs L_cs + λ_ev L_ev + λ_val L_val
影子评估 → Promotion / 回滚（固定 V_fix + 独立真值探针 + 通过率安全带）
# 论文日志（新增：第 5+1 轮）
log 记录：随机种子、ROS2 参数、场景 ID、η_sc、η_{wrist}、η_{event}、导航目标、𝒟_{proto}、常识置信度 κ_{sense}、价值置信度 κ_{val}、门控触发次数、帧耗时 p99、c_eth 分布
```

### 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| Decomp 分解 | O(|task|) | 事件触发，摊还 ≈0/帧 |
| 语言/场景/腕相机/事件编码与融合 | O(|task| + S·d_sc + S_w·d_w + d_ctx) | 场景检索 O(S·d_sc) 或 ANN O(log S·d_sc)；腕相机检索 O(S_w·d_w) 或 ANN O(log S_w·d_w)；GPU <1ms |
| 扩散 DDIM 采样 | O(C·N_diff·H·d_diff) | N_diff≤10，~2–4ms |
| 仿真滚动 + critic | O(C·h·(d_state+d_critic)) | ~3–4ms |
| 关节域平衡/限位/力矩/奇异性 | O(C·n_j²) | 雅各比奇奇异值，<0.5ms |
| 真机力矩反馈 | O(C·n_j) | HWIf 读取，<0.2ms |
| 创新点评分计算 | O(C·d_diff) | <0.3ms |
| 自适应阻尼计算 | O(C) | <0.1ms |
| 轨迹优化 | O(C·h·d_critic) | ~1ms |
| 两阶段前瞻 | O(K_j·C'·h·d_critic) | ~1–2ms |
| 进度门控 | O(C·d_state) | <0.2ms |
| 伦理审查 | O(C·d_eth) | <0.3ms |
| ROS2 pub/sub | O(1) | 非阻射，主线程；不占扩散计算 |
| FK+碰撞 / 能耗 / OpenVLM | 继承第 4 轮 | 不变 |
| 语音解释 | O(|s_plan|) | 事件触发 |
| SSL 更新 | O(batch·(d_state+d_critic+d_diff+d_sc+d_wrist+d_event)) | 后台异步 |
| 导航检索 | O(S·d_nav + L) | 拓扑图检索 O(S·d_nav) 或 A* O(L·log L)；<1ms |
| 原型选择 | O(C·K·d_proto) | 匹配 C 个增量与 K 个原型，<1ms |
| 腕相机过滤 | O(C·d_wrist) | 视觉特征检查，<0.5ms |
| 事件相机过滤 | O(C·d_event) | 事件流特征检查，<0.5ms |
| 常识过滤 | O(C·d_cs) | 知识图谱规则检查，<0.5ms |
| **总体（常规帧）** | **<32–38ms** | 第 5 轮 <28–32ms + 腕相机检索 <1ms + 事件相机编码 <1ms + 腕相机过滤 <0.5ms + 事件相机过滤 <0.5ms + 价值对齐过滤 <0.5ms；ROS2 pub/sub 不阻塞 |

### 正确性论证

- **继承不变量保留**：第 5 轮全部门控语义（$c_{LA},c_{sim},c_{vc},c_{prog},c_{bal},c_{cap},c_{eth}$）、Euler 误差界、能力约束、C15 fallback 语义全部保留；新增约束仅收紧不放宽；C15 硬闸门不依赖 ROS2/场景/扩散/腕相机/事件相机/价值对齐任何学习组件。
- **ROS2 实时性与安全**：主控制循环绑定 $\Delta t_{ros}$，扩散采样在独立非实时线程，主线程仅做门控与发布；$\mathcal{T}_{ros}$ 超时看门狗在超期触发安全静止，确保即使扩散阻塞也不会导致失控。
- **多模态感知不削弱安全**：$z_{sc}, z_{wrist}, z_{event}$ 仅用于扩散条件化与 $c_{LA}$ 融合，不参与 $c_{eth}$ 或 $c_{phy}$ 的硬决策；OOD 场景（$\eta_{sc}<\eta_{th}, \eta_{wrist}<\eta_{wrist}^{th}, \eta_{event}<\eta_{event}^{th}$）触发保守降级，不会放宽任何门控。
- **关节空间运动学一致性**：同第 5 轮；FK 精确，$J(q)$ 一一对应，$\sigma_{min}(J)>\sigma_{th}$ 避开奇异点；真机力矩反馈 $c_{hw_j}$ 补充硬约束。
- **扩散策略分布与收敛**：同第 5 轮，额外条件 $z_{wrist}, z_{event}$ 使分布为 $p(a_{1:H}|x,z_g,z_{lang},z_{sc},z_{wrist},z_{event})$，CFG 保持语义与多模态依从。
- **自适应阻尼稳定性**：同第 5 轮，$\lambda_{adapt}$ 硬约束确保物理可行性；腕相机视觉反馈仅作软辅助，不改变硬约束判定。
- **自监督安全性**：$\mathcal{L}_{sc}, \mathcal{L}_{ev}, \mathcal{L}_{val}$ 仅用无标注数据，$Critic_{eth}$ 与全部组件一并受影子评估管制；C15 硬防火墙结构上不可被削弱。
- **导航/原型/常识/价值不削弱安全**：$z_{nav}$ 仅用于导航条件化与权重收缩，不参与 $c_{eth}$ 或 $c_{phy}$ 的硬决策；$\kappa_{sense} < \kappa_{th}$ 触发保守降级，不会放宽任何门控；$\kappa_{val} < \kappa_{val}^{th}$ 触发保守降级，不会放宽任何门控；$z_{proto}$ 仅影响阻尼参数与谐波权重，不改变动作的物理可行性；腕相机/事件相机一致性权重仅作软调谐，不改变硬判定结果。

### 实验设计

- **E-R1 ROS2 真机部署**：在 UR/e-DoF 真机上运行 ROS2 闭环，帧耗时 p99 < 25ms，超时看门狗触发率 = 0，任务成功率 ≥ 仿真成功率 − 5pp。
- **E-S1 场景驱动泛化**：构造 50 个重复场景与 20 个新场景，场景条件策略在重复场景成功率提升 ≥ 8pp，新场景下保守降级（成功率不退化 > 3pp，安全违规 = 0）。
- **E-S2 OOD 检测**：OOD 场景下 $\eta_{sc}<\eta_{th}$ 检出率 ≥ 90%，误报率 ≤ 10%。
- **E-W1 腕相机有效性**：在有腕相机支持的任务上测试，腕相机检测置信度 $\eta_{wrist}$ 相关性 ρ ≥ 0.7，腕相机条件化成功率 ≥ 85%，无腕相机回退任务成功率损失 ≤ 5pp。
- **E-E1 事件相机有效性**：在快速运动任务上测试，事件相机检测置信度 $\eta_{event}$ 相关性 ρ ≥ 0.6，事件相机条件化成功率 ≥ 80%，常规相机条件化在快速运动下成功率降低 ≥ 15%。
- **E-V1 价值对齐有效性**：在人类监督任务上测试，价值置信度 $\kappa_{val}$ 相关性 ρ ≥ 0.75，价值对齐过滤通过率 ≥ 85%，违反价值动作拦截率 ≥ 90%，未过滤任务成功率不降低 > 3pp。
- **E-J1 伦理审查**（继承第 4 轮）：硬禁止召回 ≥ 85%，软确认召回 ≥ 80%，合法操作误报率 ≤ 10%。
- **E-J2 关节空间保真度**（继承第 4 轮）：IK 抖动降低 ≥ 40%，奇异点触发率 = 0，sim-to-real 位姿误差降低 ≥ 15%。
- **E-J3 扩散策略收益**（继承第 4 轮）：多解任务成功率提升 ≥ 5pp，单解任务 Δ ≤ 1pp。
- **E-P1 论文发表级评估**：消融矩阵 $\mathcal{A}$ 完整跑通，各配置 ≥ 3 随机种子，Wilcoxon + Bonferroni 校正，成功率提升 $p<0.05$ 且 95% CI 不含 0；开源仓库 + DOI，第三方可重复。
- **E-N1 自主导航评估**：在有拓扑地图的真机/仿真上运行闭环，导航成功率 ≥ 85%，路径偏差 ≤ 0.5m，超时率 = 0。
- **E-O1 通用操作评估**：在 10 类不同任务（抓取、置换、推送、转动）上测试，操作原型库覆盖率 ≥ 75%，任务成功率 ≥ 仿真成功率 − 3pp。
- **E-C1 常识推理评估**：常识知识图谱 $\mathcal{K}$ 覆盖率 ≥ 80%，违反常识动作拦截率 ≥ 90%，常识置信度 $\kappa_{sense}$ 相关性 ρ ≥ 0.7。

### 已知风险

| 风险 | 概率 | 缓解 |
|---|---|---|
| Sim-to-real gap / 交互阻塞 / h 累积误差 / 门控叠加降通过率 / 平衡域差 / trajopt 过拟合 / OpenVLM 失配 | 同第 5 轮 | 同第 5 轮缓解 |
| 伦理批评者 $Critic_{eth}$ 自训练漂移 | 中 | 独立真值探针 + 影子评估 + C15 硬闸门 + 软确认人工回环 |
| 关节空间力矩模型偏差 | 中 | $\tau_{max}$ 留余量；真机联合标定；$c_{hw_j}$ 力矩反馈兜底 |
| 扩散 DDIM 采样延迟 | 中 | $N_{diff}\le10$；超预算降级回单点采样；扩散后台化 |
| 扩散–critic 分布错位 | 中 | 影子集对齐；联合评估；回滚 |
| 伦理软确认操作员超时 | 中 | 超时后保守降级或安全静止 |
| 创新点评分伦理突破 | 中 | 伦理合规域单调递增；$\kappa$ 独立验证；保 conservative剪枝 |
| 自适应阻尼参数敏感性 | 中 | 网格搜索标定；真机留余量；动态调度 |
| 多视角视觉外标一致性失效 | 中 | 视觉一致性检查 + 独立真值探针 + C15 硬闸门 |
| **ROS2 真机实时抖动吹爆帧预算** | **中** | **$\Delta t_{ros}$ 绑定主循环；扩散独立线程；$\mathcal{T}_{ros}$ 看门狗安全静止** |
| **腕相机外标错置 / 事件相机时间同步偏差** | **中** | **外标标定流程；ROS2 时间同步检查；$\eta_{wrist}/\eta_{event}$ 置信度阈值；C15 硬闸门** |
| **价值对齐范式主观性/定义模糊** | 中 | 价值对齐范式的完备性与时效性需持续人工审查；价值库版本控制；$\mathcal{L}_{val}$ 正则强度需网格搜索标定；$\kappa_{val}$ 阈值需人工标定 |
| **论文消偶然性（统计显著性不足）** | **中** | **Wilcoxon + Bonferroni；≥3 随机种子；95% CI 不含 0** |
| **常识知识图谱偏差** | 中 | 常识规则的完备性与时效性需持续人工审查；知识库版本控制；$\mathcal{L}_{cs}$ 正则强度需网格搜索标定 |
| **导航路径失效** | 动态环境下高 | 拓扑图更新延迟、环境变化导致路径失效；通过 ROS2 超时看门狗与 C15 硬闸门兜底 |
| **原型库覆盖缺失** | OOD 任务下中 | 原型库持续扩展；OOD 探针触发保守降级；缺失原型时回退至单点关节增量 |

### 备注
本轮在第 5 轮基础上整合「腕部相机/事件相机/价值对齐」三个灵感词，通过多模态感知增强扩散策略的场景依从性，通过价值对齐原则约束动作生成的伦理安全性，同时保持 C15 硬闸门作为最后防线，确保系统在感知增强的同时不会牺牲安全边界。所有新增约束均为软收紧或收率收缩形式，硬闸门语义不被任何学习组件削弱。


### 新增符号定义（继承第 6 轮；新增异常/对象/全身相关）

**异常检测层：**
- $z_{ano} = 	ext{Enc}_{ano}(s_{curr}) \in \mathbb{R}^{d_{ano}}$：异常编码从当前状态 $s_{curr}$（关节扭矩、运动学残差、接触力）编码，输出异常分布概率
- $lpha_{ano} = \mathcal{D}_{ano}(z_{ano}) \in [0,1]$：异常得分，$lpha_{ano} = 1$ 正常，$lpha_{ano} 	o 0$ 检测到异常
- $\mathcal{L}_{ano}$：异常对比损失，并入 $\mathcal{L}_{SSL}$，惩罚与异常检测结果不一致的动作

**对象泛化层：**
- $\mathcal{G}_{obj} = \{g_1, \dots, g_M\}$：对象泛化库，每个 $g_m = (c_{cat}, \mathcal{P}_{phys}, \mathcal{C}_{geom})$ 包含类别、物理属性、几何约束
- $z_{gen} = 	ext{Enc}_{gen}(x_{obj}, \mathcal{G}_{obj}) \in \mathbb{R}^{d_{gen}}$：对象泛化嵌入，编码网络为 CNN + 属性投影，输出可转移语义特征
- $\eta_{gen} \in [0,1]$：对象泛化置信度，表示对新对象处理的可靠性，$\eta_{gen} < \eta_{gen}^{th}$ 触发保守降级
- $\mathcal{D}_{gen} = \min_{g \in \mathcal{G}_{obj}} 	ext{dist}(z_{gen}, g)$：泛化距离，衡量生成动作与对象原型的匹配程度
- $\mathcal{L}_{gen}$：对象泛化损失，并入 $\mathcal{L}_{SSL}$，确保泛化动作符合物理常识

**全身控制层：**
- $\mathcal{J}_{fb} = \{j_1, \dots, j_{n_j}\}$：全身雅各比堆叠，包含所有链接的雅各比矩阵
- $c_{fb,j} = \sigma_{min}(\mathcal{J}_{fb}(q_{next,j})) > \sigma_{th}^{fb}$：全身奇异点避免标记
- $w_{dist,j} = \|q_j - q_{ref,j}\|_{\Sigma_q}$：全身姿态距离，权重协方差 $\Sigma_q$ 的关节偏差
- $c_{post,j} = w_{dist,j} < \delta_{post}$：姿态连续性检查标记
- $E_{fb,j} = \sum \|	au_{joint}\| \cdot \Delta t$：全身能耗，$c_{eff,j} = E_{fb,j} < E_{max}$ 能力匹配标记

**算法步骤扩展（在第 6 轮步骤基础上新增）**

**步骤 0 扩展 - 异常检测与对象泛化检索（继承第 6 轮；新增）**
```
# 在现有步骤 0 后新增：
z_{ano}, α_{ano} = DetectAnomaly(x_{curr}, S_{state})  # 实时状态异常检测
z_{gen}, η_{gen} = GeneralizeObject(x_{obj}, G_{obj})    # 对象泛化检索
# 将异常得分和泛化置信度写入 TTS 播报摘要
```

**步骤 1 扩展 - 多模态编码与融合（继承第 6 轮步骤 1；新增 z_{ano}/z_{gen}）**
```
z_lang = LLM_encode(task_description)
z_sc = Enc_sc(x_curr, S)
z_{nav} = Enc_{nav}(x_{curr}, T, g_{nav})
z_{proto} = Enc_{proto}(p_{best}, P, z_{lang})
z_{cs} = Enc_{cs}(x_{curr}, K)
z_{wrist} = Enc_{wrist}(I_{wrist}, S_{wrist})
z_{event} = Enc_{event}(E_{ev}, x_{curr})
z_{ano} = Enc_{ano}(s_{curr})                          # 新增：异常编码
z_{gen} = Enc_{gen}(x_{obj}, G_{obj})                  # 新增：对象泛化编码
z_ctx = AttnFuse(z_lang, z_{sc}, z_{nav}, z_{proto}, z_{cs}, z_{wrist}, z_{event}, z_{ano}, z_{gen})  # 新增：z_{ano}, z_{gen} 融合
c_{LA,j} = cos_sim(z_ctx, z_{action,j}) > τ_{LA}
```

**步骤 2 扩展 - 条件扩散采样（继承第 6 轮步骤 2；新增 z_{ano}/z_{gen} 条件）**
```
{â_{j,1:H}}_{j=1..C} ~ π_diff(· | x_{curr}, z_{g_k}, z_ctx, z_{sc}, z_{nav}, z_{proto}, z_{cs}, z_{wrist}, z_{event}, z_{ano}, z_{gen})  # CFG 以 z_ctx 条件（新增：z_{ano}, z_{gen}}
a_j = â_{j,1}
z_{action,j} = MLP_action(a_j)
{x̂_{j,t}}_{t=1}^h = SimRollout(x_{curr}, a_j, h)
R̂_{sim,j} = Critic_ψ({x̂_{j,t}}, z_{g_k})

# 创新点评分扩展（继承并扩展第 5/6 轮）
μ_{diff} = (1/C) Σ_{j=1}^C â_{j,1}
σ_{diff} = sqrt((1/C) Σ_{j=1}^C ||â_{j,1} - μ_{diff}||_2^2)
I(a_j) = ||â_{j,1} - μ_{diff}||_2 / (σ_{diff} + ε) · (1 - r_{eth,j}) · (1 - λ_{proto} · D_{proto}) · (1 - λ_{cs} · (1 - κ_{sense})) · α_{ano} · (1 - D_{gen} · (1 - κ_{gen}))
c_{inn,j} = I(a_j) ≥ τ_{inn}
```

**步骤 2.5 扩展 - 全身平衡/异常/对象/价值过滤（继承第 6 轮步骤 2.5；新增全身/异常/泛化过滤）**
```
q_{next,j} = q_{curr} + Δq_j
c_{bal,j} = ||Δω_j|| < ω_{max} ∧ CoM(q_{next,j}) ∈ P_{support}(q_{curr})
c_{nav,j} = D_{path}(W, q_{next,j}) < δ_{path}
c_{damp,j} = λ_{adapt}(j) · ||Δω_j|| < ω_{max}
λ_{adapt}(j) = λ_0 · σ(α · r_{eth,j} - β · ||Δq_j||) · σ(−γ_{proto} · D_{proto})

# 新增：全身运动学一致性
c_{fb,j} = σ_{min}(J_{fb}(q_{next,j})) > σ_{th}^{fb}     # 全身奇异点避免
w_{dist,j} = ||q_j - q_{ref,j}||_{Σ_q}                    # 与参考姿态距离
c_{post,j} = w_{dist,j} < δ_{post}                       # 姿态连续性检查

# 新增：异常过滤
α_{ano,j} = AnomalyScore(â_j, s_{curr});  c_{ano,j} = α_{ano,j} ≥ α_{th}     # 异常置信度检查
# 若 c_{ano,j} = 0：强制保守降级，权重全部乘以 γ_{ano} << 1

c_{cs,j} = κ_{sense,j} ≥ κ_{th}                         # 常识置信度检查
c_{val,j} = κ_{val,j} ≥ κ_{val}^{th}                   # 价值置信度检查
c_{gen,j} = η_{gen,j} ≥ η_{gen}^{th}                   # 对象泛化置信度检查
c_phy_j = 关节限位 ∧ 力矩上限 ∧ 奇异点回避 ∧ 碰撞自由 ∧ c_{fb,j} ∧ c_{hw,j} ∧ c_{cs,j} ∧ c_{ano,j}  # 新增 c_{fb,j}, c_{ano,j}
c_{gen}_j = κ_{gen,j} ≥ κ_{gen}^{th}                   # 对象泛化约束标记
c_val_j = κ_{val,j} ≥ κ_{val}^{th}
```

**步骤 5 扩展 - 谐波选择扩展（继承第 6 轮步骤 5；新增异常/对象/全身收缩）**
```
w̃_j = w_j · σ(−β_{adv}·max(0,m_{th}−m_j)) · σ(−β_{bal}·||Δω_j||) · σ(−β_{tra}·ℒ_{traj})
       · c_{LA,j} · c_{sim,j} · c_{phy,j} · c_{cap,j} · c_{int,j} · c_{prog,j} · c_{eth,j}
       · σ(−β_{inn}·max(0,κ−I(a_j))) · σ(−β_{sc}·max(0,η_{th}−η_{sc})) · σ(−β_{nav}·D_{path}) · σ(−β_{proto}·D_{proto}) · σ(−β_{cs}·(1−κ_{sense})) · σ(−β_{wrist}·(1−η_{wrist})) · σ(−β_{event}·(1−η_{event})) · σ(−β_{val}·(1−κ_{val})) · σ(−β_{ano}·(1−α_{ano})) · σ(−β_{gen}·(1−η_{gen})) · σ(−β_{fb}·(1−c_{fb,j})) · σ(−β_{post}·(1−c_{post,j}))   # 新增：异常/对象/全身置信度收缩
# c_{eth,j} = 0 时权重置零（C15 兜底）；α_{ano} < α_{th} 时额外收缩并保守降级；D_{gen} > D_{gen}^{th} 时额外收缩；c_{fb,j} < σ_{th}^{fb} 时额外收缩并保守降级
```

**步骤 6 扩展 - 论文日志扩展（继承第 6 轮步骤 6；新增异常/对象/全身日志）**
```
# 论文日志新增记录项：
# 异常相关：α_{ano}、检测延迟、误报率、漏报率
# 对象泛化相关：η_{gen}、泛化距离 D_{gen}、未见对象成功率
# 全身控制相关：c_{fb,j}、c_{post,j}、全身能耗 E_{fb,j}、姿态偏差 w_{dist,j}
# 后台自监督更新扩展：
L_{SSL} = λ_d L_{dyn} + λ_n L_{NCE} + λ_ρ L_ρ + λ_c L_{cyc} + λ_{diff} L_{diff} + λ_{sc} L_{sc} + λ_{cs} L_{cs} + λ_{ev} L_{ev} + λ_{val} L_{val} + λ_{ano} L_{ano} + λ_{gen} L_{gen}
<!-- ARTIFACT:END -->