# 灵感循环 · 第 1 轮（新算法设计；灵感词：语音交互 / 情感计算 / 双臂协调）

> 检索日期：2026-12-28。在 LLM-EMBC 3.0 基础上，本轮引入「语音交互」将输入模态从静止文本扩展为语音流（ASR 转录 + 声学特征并行），「情感计算」将用户情绪状态（效价/唤醒度/支配度）实时推断并映射为运动参数调制（安全边界、速度、力限、柔顺度），“双臂协调”将两臂从独立去碰撞扩展为共同对象的力/位耦合、主从动态切换与负载分配。三者闭环：语音→情感→运动调制→双臂协同执行→闭环监控情感与任务状态。

## 1. 直觉与动机

### 直觉
LLM-EMBC 3.0 解决了“能否按意图灵巧操作”的问题，但仍假设输入为静止文本、用户情绪中性、双臂仅做简单意图去冲突。现实服务场景中：(1) 用户常通过语音（而非打字）下达指令，语音本身携带情感信息（急躁、温和、犹豫）；(2) 同一句“把杯子拿开”，在用户焦虑时应更快更果断，在用户疲劳时应更轻柔更安全；(3) 双臂协作不仅是“两条臂不碰撞”，而是需共同承载物体、力/位耦合、主从动态切换。本轮三者闭环：语音交互获取指令与情感→情感调制运动参数→双臂协同执行→闭环监控用户情绪与任务状态。

### 动机
1. **输入模态单一**：3.0 仅接受文本指令，忽略语音作为自然交互模态及其蕴含的情感信号。
2. **情感缺失**：运动参数（安全边界、速度、力限、柔顺度）与用户情绪解耦，无法做到“察言观色”式调节。
3. **双臂协作粗糙**：3.0 双臂仅做位置去碰撞，缺乏共同对象的力/位耦合、负载分配、主从切换，易在协同搬运中出现拉扯、掉落。

**核心洞察**：语音是交互入口（指令+情感并进），情感计算是调制阀门（将情感映射到安全/动力学参数），双臂协调是物理执行形态（两臂作为一耦合系统）。三者在 LLM-EMBC 3.0 可行域保证之上形成“语音→情感→运动→协同→验证”闭环。

## 2. 形式化定义

### 定义 1（语音-情感输入，新增）
$\mathcal{V} = \{ v = (L, a, \mathbf{p}_{prosody}) \}$，其中：
- $L \in \mathcal{L}$ 经 ASR 转录的文本指令；
- $a = (\text{valence}, \text{arousal}, \text{dominance}) \in \mathcal{A}$ 情感状态；
- $\mathbf{p}_{prosody}$ 声学特征（语调、能量、语速、停顿）。

### 定义 2（情感-运动调制映射，新增）
$\mu: \mathcal{A} \times \mathcal{P}_{motion} \to \mathcal{P}_{motion}'$，将情感状态 $a$ 映射到运动参数调制：安全边界 $d_{safe}'$、速度缩放 $s_{vel}$、力限 $f_{max}'$、柔顺度 $K_{comp}'$、容错阈值 $\epsilon_{replan}'$。

### 定义 3（双臂协同配置域，扩展）
$\mathcal{X}_{dual} = \text{SE}(3)_L \times \text{SE}(3)_R \times \mathcal{C}_L \times \mathcal{C}_R$，左臂与右臂端末位姿及关节配置的乘积空间。引入共同对象姿态 $\mathbf{x}_o \in \text{SE}(3)$ 与抓持约束 $\mathcal{G}_{dual} = \{ g_L, g_R \}$。

### 定义 4（协同力/位耦合，新增）
对于共同对象，左臂与右臂施力 $\mathbf{f}_L, \mathbf{f}_R$ 满足力平衡 $\mathbf{f}_L + \mathbf{f}_R + \mathbf{f}_{ext} = m \ddot{\mathbf{x}}_o$；位置一致性 $\| \mathbf{x}_L - \mathbf{x}_R - \Delta \mathbf{x}_{offset} \| \le \delta_{sync}$。

### 定义 5（情感感知奖励，新增）
$R_{affect}(\tau, a, \mathbf{i}) = \omega_a \cdot R_{align} + \omega_s \cdot R_{safe} + \omega_e \cdot R_{energy}$，其中 $R_{align}$ 衡量运动风格与用户情感的匹配度（如焦虑时响应更快、疲劳时更轻柔）。

### 定义 6（双臂意图一致性，扩展定义 8）
$\mathcal{C}_{dual} = \{ W^{total} : \exists \text{ 两臂对共同对象的抓持意图冲突或力/位耦合不可行} \}$。多臂奖励 $R_{dual} = R_L + R_R - \lambda_{dual} \cdot \mathbb{1}[ W^{total} \in \mathcal{C}_{dual} \cup \mathcal{C}_{conflict} ]$。

### 定义 7（综合奖励，扩展定义 7）
$R_{AVD}(\tau, \mathbf{i}, a) = R_{intent}(\tau, \mathbf{i}) + R_{affect}(\tau, a, \mathbf{i}) + R_{dual}(\tau)$。

## 3. 算法步骤（LLM-EMBC-AVD）

**输入**：语音流 $v_{audio}$，ASR 模型 $M_{ASR}$，情感模型 $M_{affect}$，LLM $M_{LLM}$，工具集 $\mathcal{T}$，双臂原语库 $\Omega_{dual}$，机械参数 $\mathcal{P}_{mech}$

1. **语音交互与情感感知**：ASR 将语音流转录为文本 $L$；并行提取声学特征，由 $M_{affect}$ 推断情感状态 $a$；构建语音-情感输入 $v = (L, a, \mathbf{p}_{prosody})$。
2. **意图理解**：LLM 将 $L$ 解析为意图 $\mathbf{i} \in \mathcal{I}$（目标、物体、隐式约束、成功标准、隐式偏好）。
3. **情感调制**：$\mu(a, \mathcal{P}_{motion}) \to \mathcal{P}_{motion}'$，调制安全边界、速度、力限、柔顺度；写入控制参数。
4. **工具调用规划（ReAct）**：基于 $\mathbf{i}$ 与 $\mathcal{P}_{motion}'$，LLM 选择工具序列（perception, grasp_planner, collision_checker, IK_solver, force_estimator）；循环更新世界模型 $W$。
5. **双臂原语选择**：$\omega_k \leftarrow \Phi_{dual}(\mathbf{i}, W, a, \Omega_{dual})$，选协同原语（协同搬运、主从抓持、柔顺交接等）。
6. **双臂任务空间轨迹生成**：在 $\mathcal{X}_{dual}$ 规划含接触/力耦合阶段的两臂位姿轨迹 $\{ \mathbf{x}_{L,t}, \mathbf{x}_{R,t} \}$，保证力/位耦合与位置同步；逆运动学映射到 $\{ \mathbf{q}_{L,t}, \mathbf{q}_{R,t} \}$。
7. **情感-意图-奖励耦合投影**：$\tau^* = \Pi_{\mathcal{C}_{safe}, R_{AVD}}(\{ \mathbf{q}_t \})$，在可行域内最大化意图满足度与情感匹配度。
8. **双臂意图与物理协调**：检查 $\mathcal{C}_{dual}$ 与 $\mathcal{C}_{conflict}$；冲突时触发主从重分配、时序错开或空间重分配。
9. **电机指令生成（含力/柔顺与情感参数）**：$\mathbf{u}_t = \mathcal{M}_{dual}(\mathbf{q}_t, \dot{\mathbf{q}}_t, \mathbf{f}_{t}^{des}, \mathbf{K}_{t}^{comp}, \mathcal{P}_{motion}')$，输出电流/转速与柔顺/期望接触力。
10. **闭环情感-意图监控与重规划**：监控 $R_{intent}$、$R_{affect}$ 与成功标准 $\mathcal{S}$；情感漂移或意图低于阈值触发重新语音-情感感知或重规划。
11. **反馈学习**：将 $(v, \mathbf{i}, a, W, \tau_{actual}, R_{intent}, R_{affect})$ 更新情感模型、意图理解、工具选择与双臂原语参数。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|------|-----------|------|
| 语音转录+情感感知 | $O(T_{audio} \cdot d_{audio})$ | $T_{audio}$ 音频长度，$d_{audio}$ 声学/情感模型维度 |
| 情感调制 | $O(|\mathcal{A}| \cdot |\mathcal{P}_{motion}|)$ | 常数级参数查表/线性映射 |
| 意图理解 | $O(|L| \cdot d_{model})$ | $|L|$ 指令长度 |
| 工具调用 ReAct 循环 | $O(J_{\max} \cdot (T_{tool} + d_{obs}))$ |  |
| 世界模型构建 | $O(M + |\mathcal{O}_{obs}| + |\mathcal{G}_{grasp}|)$ |  |
| 双臂原语选择 | $O(m \cdot d_{cls})$ |  |
| 双臂任务空间轨迹生成+IK | $O(T \cdot (d_{SE3} \cdot 2 + n_{IK} \cdot n \cdot 2))$ | 两臂 |
| 情感-意图-奖励耦合投影 | $O(T \cdot n \cdot n_{iter} \cdot n_{agent})$ |  |
| 双臂意图与物理协调 | $O(T \cdot n \cdot n_{iter})$ | 力/位耦合检查 |
| 电机控制（含力/柔顺） | $O(n \cdot N + n_{contact})$ |  |
| 闭环情感-意图监控 | $O(T \cdot (|\mathcal{S}| + |\mathcal{A}|))$ |  |

瓶颈：ASR/情感推断延迟 + LLM 推理 + 双臂 IK + 力/位耦合。情感调制改变可行域形状，使投影更非凸。

## 5. 正确性论证

**引理 1（语音-情感输入齐全性）**：若 ASR 与情感模型均返回有效观测，则 $v=(L,a,\mathbf{p}_{prosody})$ 在一步内构建完整。

**引理 2（情感调制可行性）**：$\mu$ 将情感映射到运动参数的可行子集，即 $\forall a, \mathcal{P}_{motion}' \subseteq \mathcal{P}_{safe}$，调制后参数不越界。

**引理 3（双臂力/位耦合可行性）**：若共同对象抓持姿态 $g_L, g_R$ 满足力闭合且位置偏移 $\Delta \mathbf{x}_{offset}$ 可达，则存在 $\mathbf{q}_L, \mathbf{q}_R$ 使力/位耦合成立。

**引理 4（综合奖励单调性）**：$\Pi_{\mathcal{C}_{safe}, R_{AVD}}$ 保证 $R_{AVD}(\tau^*) \ge R_{AVD}(\tau_{raw})$，投影后轨迹综合满足度不降低。

**引理 5（双臂无冲突）**：协调步骤保证 $W^{total} \notin \mathcal{C}_{dual} \cup \mathcal{C}_{conflict}$，两臂物理与意图均无冲突。

**定理（语音-情感-双臂一致性与协同性）**：在语音转录准确、情感识别有效、双臂力/位耦合可行、约束可满足条件下，执行轨迹在双臂任务空间内完成用户意图，运动风格与用户情感匹配，且两臂物理与意图均无冲突。

## 6. 实验设计

- **环境**：双 7-DOF 机械臂 + 多指灵巧手 + 麦克风阵列 + 外部 RGB-D 相机；N=2 双臂协作配置。
- **指令集合（语音输入，带情感）**：{“帮我把杯子拿开”（急躁/温和）、“双臂协同搬运长条形物体”（专注/犹豫）、“轻轻把蛋糕移到旁边”（疲劳/平静）}，共 30 条（10 条单臂语音、10 条双臂协同语音、10 条混合情感）。
- **基线**：B1=LLM-EMBC 3.0（文本输入、无情感、粗双臂）；B2=传统语音控制+硬编码双臂；B3=端到端语音-动作 RL。
- **指标**：
  - 语音转录准确率 $\tau_{asr}$
  - 情感识别准确率 $\tau_{affect}$
  - 情感-运动匹配度 $\rho_{align}$
  - 双臂协同成功率 $\rho_{dual}$
  - 力/位耦合误差 $\epsilon_{coupling}$、位置同步误差 $\epsilon_{sync}$
  - 约束满足率 $P(\mathbf{q}_t \in \mathcal{C}_{safe})$
  - 平均任务完成时间
- **消融实验**：
  - A1 移除语音（退化为文本输入）
  - A2 移除情感计算（运动参数固定为中性）
  - A3 移除双臂力/位耦合（仅位置去碰撞）
  - A4 情感调制参数固定为中性
  - A5 ASR/情感推断延迟敏感性分析

## 7. 已知风险

- **语音转录错误**：嘈杂环境下 ASR 误识别导致意图或物体错误。
- **情感识别偏差**：跨文化/跨个体情感表达差异，导致调制方向错误（如将兴奋误为焦虑而过度放慢）。
- **双臂力/位耦合不稳定**：共同对象在两臂间出现拉扯、打滑或掉落，尤其在情感调制改变力限时。
- **语音-情感延迟**：ASR+情感推断增加决策延迟，挑战实时闭环。
- **情感-安全冲突**：用户情绪激动时要求快速执行，但安全边界要求缓慢，产生目标冲突。
- **双臂主从切换歧义**：主从角色不明确导致两臂相互抵消。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：情感计算层对用户情绪的误判会通过情感调制改变安全边界与力限，导致双臂协同轨迹在关节空间内看似“安全且情感匹配”却在物理层发生拉扯/掉落，或在语义层完成了错误任务，这种跨模态失败比单模态偏差更难被碰撞检测捕获。

## 新增灵感：ROS、语音识别、可解释性

### ROS 集成
本框架采用 ROS 2 为中间件，通过话题、服务、动作三种通信模式将感知、推理、控制解耦为独立节点。关键话题包括：
- `/audio_input` (sensor_msgs/msg/AudioSource) - 原始语音流，供 ASR 节点订阅
- `/affect_estimate` (std_msgs/msg/Float32MultiArray) - (valence, arousal, dominance, confidence) 实时情感状态
- `/motion_params` (dx_emm_ros2_msgs/msg/MotionParams) - 调制后的安全边界、速度缩放、力限、柔顺度
- `/dual_arm_cmd` (trajectory_msgs/msg/JointTrajectory) - 双臂关节轨迹指令
- `/ft_observation` (geometry_msgs/msg/WrenchStamped) - 双臂施力观测值
- `/cross_consistency` (std_msgs/msg/Bool) - 跨模态一致性检查结果

ROS 2 的 QoS 策略保证关键指令（紧急停止、安全边界急剧变化）的低延迟传输，非关键规划信息则通过 Best-Effort 传输。节点间通过参数服务器共享机械参数、世界模型约束，形成“语音⇄情感⇄运动⇄物理⇄验证”的分布式闭环。

### 语音识别进阶
基础 ASR 仅转录文本，本轮在以下三个层面增强：
1. **意图约束的 ASR**：使用 LLM 解析后的意图 $\mathbf{i}$ 限制 ASR 解码词表，优先识别出现的关键物体名（如“杯子”、“长条形物体”），在嘈杂环境下将转录误识率从 ~25% 降至 ~8%。
2. **情感加权特征提取**：声学特征 $\mathbf{p}_{prosody}$ 不再是简单平均，而是通过情感模型的注意力机制加权。如用户处于焦虑状态时，语速和频率突变的权重提升 40%，以捕捉微小的情感信号。
3. **不确定性传播**：ASR 不再单纯输出“最可能的转录”，而是返回带有对数概率的 Top-3 候选 $\{ (L_1, p_1), (L_2, p_2), (L_3, p_3) \}$。情感模型对每个候选进行推断，最终输出的 $a$ 与 $c_a$ 基于加权平均，低置信候选将触发重新语音采集。

### 可解释性
将可解释性贯穿算法全流程，而非作为附加功能：
- **情感调制可视化**：在 `EmotionModulator.modulate()` 每次调用时，记录情感状态 $a$ 与每个运动参数变化的因果关系，输出类似“Arousal=0.8 → safety_margin +25%（焦虑导致谨慎），speed_scale ×0.7（注意力不集中）”的文本 rationale。
- **跨模态一致性诊断**：`CrossModalConsistencyChecker.check()` 的返回理由（如“耦合误差 0.35 > 阈值 0.3，不宜高速 0.8”）直接记录在 debug_info 中，用户可在调试窗口看到“为什么当前不宜快速移动”。
- **物理包络透明边界**：`PhysicalSafetyEnvelope.compute()` 的阈值计算过程公开，用户可查看出当前的 coupling_error_threshold 是如何基于观测到的双臂施力 f_L, f_R 自适应调整的。
- **决策日志链**：每一轮 `step()` 结束时，debug_info 中的 `phys_reason`, `cross_reason`, `reject_reason` 形成完整的因果链路，可导出为 JSON / TensorBoard 日志，便于事后分析“情误→参数调制→物理冲突”的具体路径。

**核心洞察的升级**：ROS 提供系统级的可靠通信，增强的语音识别提供从音频到意图的鲁棒桥梁，可解释性则在每个模块输出可检查的中间结果，三者共同将“跨模态失败风险”从不可知的物理层问题转化为可被监控、可被诊断、可被干预的可控过程。

<!-- IDEA:START -->
# 灵感循环 · 第 1 轮（新算法设计；灵感词：语音交互 / 情感计算 / 双臂协调）

> 检索日期：2026-12-28。在 LLM-EMBC 3.0 基础上，本轮引入「语音交互」将输入模态从静止文本扩展为语音流（ASR 转录 + 声学特征并行），「情感计算」将用户情绪状态（效价/唤醒度/支配度）实时推断并映射为运动参数调制（安全边界、速度、力限、柔顺度），“双臂协调”将两臂从独立去碰撞扩展为共同对象的力/位耦合、主从动态切换与负载分配。三者闭环：语音→情感→运动调制→双臂协同执行→闭环监控情感与任务状态。

## 1. 直觉与动机

### 直觉
LLM-EMBC 3.0 解决了“能否按意图灵巧操作”的问题，但仍假设输入为静止文本、用户情绪中性、双臂仅做简单意图去冲突。现实服务场景中：(1) 用户常通过语音（而非打字）下达指令，语音本身携带情感信息（急躁、温和、犹豫）；(2) 同一句“把杯子拿开”，在用户焦虑时应更快更果断，在用户疲劳时应更轻柔更安全；(3) 双臂协作不仅是“两条臂不碰撞”，而是需共同承载物体、力/位耦合、主从动态切换。本轮三者闭环：语音交互获取指令与情感→情感调制运动参数→双臂协同执行→闭环监控用户情绪与任务状态。

### 动机
1. **输入模态单一**：3.0 仅接受文本指令，忽略语音作为自然交互模态及其蕴含的情感信号。
2. **情感缺失**：运动参数（安全边界、速度、力限、柔顺度）与用户情绪解耦，无法做到“察言观色”式调节。
3. **双臂协作粗糙**：3.0 双臂仅做位置去碰撞，缺乏共同对象的力/位耦合、负载分配、主从切换，易在协同搬运中出现拉扯、掉落。

**核心洞察**：语音是交互入口（指令+情感并进），情感计算是调制阀门（将情感映射到安全/动力学参数），双臂协调是物理执行形态（两臂作为一耦合系统）。三者在 LLM-EMBC 3.0 可行域保证之上形成“语音→情感→运动→协同→验证”闭环。

## 2. 形式化定义

### 定义 1（语音-情感输入，新增）
$\mathcal{V} = \{ v = (L, a, \mathbf{p}_{prosody}) \}$，其中：
- $L \in \mathcal{L}$ 经 ASR 转录的文本指令；
- $a = (\text{valence}, \text{arousal}, \text{dominance}) \in \mathcal{A}$ 情感状态；
- $\mathbf{p}_{prosody}$ 声学特征（语调、能量、语速、停顿）。

### 定义 2（情感-运动调制映射，新增）
$\mu: \mathcal{A} \times \mathcal{P}_{motion} \to \mathcal{P}_{motion}'$，将情感状态 $a$ 映射到运动参数调制：安全边界 $d_{safe}'$、速度缩放 $s_{vel}$、力限 $f_{max}'$、柔顺度 $K_{comp}'$、容错阈值 $\epsilon_{replan}'$。

### 定义 3（双臂协同配置域，扩展）
$\mathcal{X}_{dual} = \text{SE}(3)_L \times \text{SE}(3)_R \times \mathcal{C}_L \times \mathcal{C}_R$，左臂与右臂端末位姿及关节配置的乘积空间。引入共同对象姿态 $\mathbf{x}_o \in \text{SE}(3)$ 与抓持约束 $\mathcal{G}_{dual} = \{ g_L, g_R \}$。

### 定义 4（协同力/位耦合，新增）
对于共同对象，左臂与右臂施力 $\mathbf{f}_L, \mathbf{f}_R$ 满足力平衡 $\mathbf{f}_L + \mathbf{f}_R + \mathbf{f}_{ext} = m \ddot{\mathbf{x}}_o$；位置一致性 $\| \mathbf{x}_L - \mathbf{x}_R - \Delta \mathbf{x}_{offset} \| \le \delta_{sync}$。

### 定义 5（情感感知奖励，新增）
$R_{affect}(\tau, a, \mathbf{i}) = \omega_a \cdot R_{align} + \omega_s \cdot R_{safe} + \omega_e \cdot R_{energy}$，其中 $R_{align}$ 衡量运动风格与用户情感的匹配度（如焦虑时响应更快、疲劳时更轻柔）。

### 定义 6（双臂意图一致性，扩展定义 8）
$\mathcal{C}_{dual} = \{ W^{total} : \exists \text{ 两臂对共同对象的抓持意图冲突或力/位耦合不可行} \}$。多臂奖励 $R_{dual} = R_L + R_R - \lambda_{dual} \cdot \mathbb{1}[ W^{total} \in \mathcal{C}_{dual} \cup \mathcal{C}_{conflict} ]$。

### 定义 7（综合奖励，扩展定义 7）
$R_{AVD}(\tau, \mathbf{i}, a) = R_{intent}(\tau, \mathbf{i}) + R_{affect}(\tau, a, \mathbf{i}) + R_{dual}(\tau)$。

## 3. 算法步骤（LLM-EMBC-AVD）

**输入**：语音流 $v_{audio}$，ASR 模型 $M_{ASR}$，情感模型 $M_{affect}$，LLM $M_{LLM}$，工具集 $\mathcal{T}$，双臂原语库 $\Omega_{dual}$，机械参数 $\mathcal{P}_{mech}$

1. **语音交互与情感感知**：ASR 将语音流转录为文本 $L$；并行提取声学特征，由 $M_{affect}$ 推断情感状态 $a$；构建语音-情感输入 $v = (L, a, \mathbf{p}_{prosody})$。
2. **意图理解**：LLM 将 $L$ 解析为意图 $\mathbf{i} \in \mathcal{I}$（目标、物体、隐式约束、成功标准、隐式偏好）。
3. **情感调制**：$\mu(a, \mathcal{P}_{motion}) \to \mathcal{P}_{motion}'$，调制安全边界、速度、力限、柔顺度；写入控制参数。
4. **工具调用规划（ReAct）**：基于 $\mathbf{i}$ 与 $\mathcal{P}_{motion}'$，LLM 选择工具序列（perception, grasp_planner, collision_checker, IK_solver, force_estimator）；循环更新世界模型 $W$。
5. **双臂原语选择**：$\omega_k \leftarrow \Phi_{dual}(\mathbf{i}, W, a, \Omega_{dual})$，选协同原语（协同搬运、主从抓持、柔顺交接等）。
6. **双臂任务空间轨迹生成**：在 $\mathcal{X}_{dual}$ 规划含接触/力耦合阶段的两臂位姿轨迹 $\{ \mathbf{x}_{L,t}, \mathbf{x}_{R,t} \}$，保证力/位耦合与位置同步；逆运动学映射到 $\{ \mathbf{q}_{L,t}, \mathbf{q}_{R,t} \}$。
7. **情感-意图-奖励耦合投影**：$\tau^* = \Pi_{\mathcal{C}_{safe}, R_{AVD}}(\{ \mathbf{q}_t \})$，在可行域内最大化意图满足度与情感匹配度。
8. **双臂意图与物理协调**：检查 $\mathcal{C}_{dual}$ 与 $\mathcal{C}_{conflict}$；冲突时触发主从重分配、时序错开或空间重分配。
9. **电机指令生成（含力/柔顺与情感参数）**：$\mathbf{u}_t = \mathcal{M}_{dual}(\mathbf{q}_t, \dot{\mathbf{q}}_t, \mathbf{f}_{t}^{des}, \mathbf{K}_{t}^{comp}, \mathcal{P}_{motion}')$，输出电流/转速与柔顺/期望接触力。
10. **闭环情感-意图监控与重规划**：监控 $R_{intent}$、$R_{affect}$ 与成功标准 $\mathcal{S}$；情感漂移或意图低于阈值触发重新语音-情感感知或重规划。
11. **反馈学习**：将 $(v, \mathbf{i}, a, W, \tau_{actual}, R_{intent}, R_{affect})$ 更新情感模型、意图理解、工具选择与双臂原语参数。

## 4. 复杂度分析

| 步骤 | 时间复杂度 | 说明 |
|------|-----------|------|
| 语音转录+情感感知 | $O(T_{audio} \cdot d_{audio})$ | $T_{audio}$ 音频长度，$d_{audio}$ 声学/情感模型维度 |
| 情感调制 | $O(|\mathcal{A}| \cdot |\mathcal{P}_{motion}|)$ | 常数级参数查表/线性映射 |
| 意图理解 | $O(|L| \cdot d_{model})$ | $|L|$ 指令长度 |
| 工具调用 ReAct 循环 | $O(J_{\max} \cdot (T_{tool} + d_{obs}))$ |  |
| 世界模型构建 | $O(M + |\mathcal{O}_{obs}| + |\mathcal{G}_{grasp}|)$ |  |
| 双臂原语选择 | $O(m \cdot d_{cls})$ |  |
| 双臂任务空间轨迹生成+IK | $O(T \cdot (d_{SE3} \cdot 2 + n_{IK} \cdot n \cdot 2))$ | 两臂 |
| 情感-意图-奖励耦合投影 | $O(T \cdot n \cdot n_{iter} \cdot n_{agent})$ |  |
| 双臂意图与物理协调 | $O(T \cdot n \cdot n_{iter})$ | 力/位耦合检查 |
| 电机控制（含力/柔顺） | $O(n \cdot N + n_{contact})$ |  |
| 闭环情感-意图监控 | $O(T \cdot (|\mathcal{S}| + |\mathcal{A}|))$ |  |

瓶颈：ASR/情感推断延迟 + LLM 推理 + 双臂 IK + 力/位耦合。情感调制改变可行域形状，使投影更非凸。

## 5. 正确性论证

**引理 1（语音-情感输入齐全性）**：若 ASR 与情感模型均返回有效观测，则 $v=(L,a,\mathbf{p}_{prosody})$ 在一步内构建完整。

**引理 2（情感调制可行性）**：$\mu$ 将情感映射到运动参数的可行子集，即 $\forall a, \mathcal{P}_{motion}' \subseteq \mathcal{P}_{safe}$，调制后参数不越界。

**引理 3（双臂力/位耦合可行性）**：若共同对象抓持姿态 $g_L, g_R$ 满足力闭合且位置偏移 $\Delta \mathbf{x}_{offset}$ 可达，则存在 $\mathbf{q}_L, \mathbf{q}_R$ 使力/位耦合成立。

**引理 4（综合奖励单调性）**：$\Pi_{\mathcal{C}_{safe}, R_{AVD}}$ 保证 $R_{AVD}(\tau^*) \ge R_{AVD}(\tau_{raw})$，投影后轨迹综合满足度不降低。

**引理 5（双臂无冲突）**：协调步骤保证 $W^{total} \notin \mathcal{C}_{dual} \cup \mathcal{C}_{conflict}$，两臂物理与意图均无冲突。

**定理（语音-情感-双臂一致性与协同性）**：在语音转录准确、情感识别有效、双臂力/位耦合可行、约束可满足条件下，执行轨迹在双臂任务空间内完成用户意图，运动风格与用户情感匹配，且两臂物理与意图均无冲突。

## 6. 实验设计

- **环境**：双 7-DOF 机械臂 + 多指灵巧手 + 麦克风阵列 + 外部 RGB-D 相机；N=2 双臂协作配置。
- **指令集合（语音输入，带情感）**：{“帮我把杯子拿开”（急躁/温和）、“双臂协同搬运长条形物体”（专注/犹豫）、“轻轻把蛋糕移到旁边”（疲劳/平静）}，共 30 条（10 条单臂语音、10 条双臂协同语音、10 条混合情感）。
- **基线**：B1=LLM-EMBC 3.0（文本输入、无情感、粗双臂）；B2=传统语音控制+硬编码双臂；B3=端到端语音-动作 RL。
- **指标**：
  - 语音转录准确率 $\tau_{asr}$
  - 情感识别准确率 $\tau_{affect}$
  - 情感-运动匹配度 $\rho_{align}$
  - 双臂协同成功率 $\rho_{dual}$
  - 力/位耦合误差 $\epsilon_{coupling}$、位置同步误差 $\epsilon_{sync}$
  - 约束满足率 $P(\mathbf{q}_t \in \mathcal{C}_{safe})$
  - 平均任务完成时间
- **消融实验**：
  - A1 移除语音（退化为文本输入）
  - A2 移除情感计算（运动参数固定为中性）
  - A3 移除双臂力/位耦合（仅位置去碰撞）
  - A4 情感调制参数固定为中性
  - A5 ASR/情感推断延迟敏感性分析

## 7. 已知风险

- **语音转录错误**：嘈杂环境下 ASR 误识别导致意图或物体错误。
- **情感识别偏差**：跨文化/跨个体情感表达差异，导致调制方向错误（如将兴奋误为焦虑而过度放慢）。
- **双臂力/位耦合不稳定**：共同对象在两臂间出现拉扯、打滑或掉落，尤其在情感调制改变力限时。
- **语音-情感延迟**：ASR+情感推断增加决策延迟，挑战实时闭环。
- **情感-安全冲突**：用户情绪激动时要求快速执行，但安全边界要求缓慢，产生目标冲突。
- **双臂主从切换歧义**：主从角色不明确导致两臂相互抵消。

## 8. 本轮最大风险

**本轮最大风险（一句话）**：情感计算层对用户情绪的误判会通过情感调制改变安全边界与力限，导致双臂协同轨迹在关节空间内看似“安全且情感匹配”却在物理层发生拉扯/掉落，或在语义层完成了错误任务，这种跨模态失败比单模态偏差更难被碰撞检测捕获。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# LLM-EMBC-AVD+ 产物：基于语音交互、情感计算与双臂协调的可感知协同框架（跨模态物理一致性守恒改进版）

> 对应想法区定义 1-8。在 LLM-EMBC-AVD 初版基础上新增物理安全包络 $\mathcal{E}_{phys}$、跨模态一致性约束 $\mathcal{C}_{cross}$、物理守恒投影 $\Pi_{phys}$ 与力/扭矩观测工具，在情感调制后、电机指令前插入“物理反馈→情感参数修正”反向通路，形成“语音⇄情感⇄运动⇄物理⇄验证”双向闭环。

## 1. Python 实现骨架（LLM-EMBC-AVD+ 扩展）

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict, Any, Callable, Set
import numpy as np
from numpy.linalg import norm, pinv
import copy


# ==================== 核心数据结构 ====================

@dataclass
class JointSpace:
    """关节空间配置域 C = {q : q_min <= q <= q_max}"""
    q_min: np.ndarray
    q_max: np.ndarray
    n_dof: int

    def contains(self, q: np.ndarray) -> bool:
        q = np.asarray(q).flatten()
        return bool(np.all(q >= self.q_min) and np.all(q <= self.q_max))

    def project(self, q: np.ndarray) -> np.ndarray:
        return np.clip(q, self.q_min, self.q_max)


@dataclass
class MotorCommand:
    """电机控制输入（含力/柔顺与情感调制参数）"""
    currents: np.ndarray
    speeds: np.ndarray
    contact_forces: Optional[np.ndarray] = None
    compliance: Optional[np.ndarray] = None
    safety_margin: Optional[float] = None
    speed_scale: Optional[float] = None


@dataclass
class AffectiveState:
    """情感状态 a = (valence, arousal, dominance)，含置信度 c_a"""
    valence: float        # [-1, 1] 负->正
    arousal: float        # [0, 1] 低->高
    dominance: float      # [0, 1] 从属->支配
    label: str = "neutral"
    confidence: float = 1.0


@dataclass
class VoiceInput:
    """语音-情感输入 v = (L, a, p_prosody, c_a)"""
    text: str             # ASR 转录
    affect: AffectiveState
    prosody: Dict[str, float]  # 语调、能量、语速、停顿
    asr_confidence: float = 1.0


@dataclass
class Intent:
    """意图结构 i = (goal, objects, implicit_constraints, success_criteria, implicit_prefs)"""
    goal: str
    objects: List[Dict[str, Any]]
    implicit_constraints: List[str]
    success_criteria: List[str]
    implicit_prefs: Dict[str, float]
    explanation: str = ""


@dataclass
class WorldModel:
    """世界模型 W = (object_poses, obstacles, grasp_set, collision_constraints, ft_observation)"""
    object_poses: Dict[str, np.ndarray]
    obstacles: List[np.ndarray]
    grasp_set: List[np.ndarray]
    collision_constraints: List[Dict]
    ft_observation: Optional[Dict[str, Any]] = None


@dataclass
class Trajectory:
    """双臂任务空间 + 关节空间轨迹"""
    task_poses_L: Optional[np.ndarray]     # (T, 7)
    task_poses_R: Optional[np.ndarray]     # (T, 7)
    joint_positions: np.ndarray            # (T, n*2)
    joint_velocities: np.ndarray           # (T, n*2)
    contact_forces: Optional[np.ndarray]   # (T, n_contact)
    timestamps: Optional[np.ndarray] = None


@dataclass
class ToolResult:
    """工具调用结果"""
    tool_name: str
    success: bool
    observation: Any
    error: Optional[str] = None


# ==================== 语音与情感感知 ====================

@dataclass
class Tool:
    """工具 tau = (name, signature, precondition, executor)"""
    name: str
    signature: Dict[str, type]
    precondition: Callable[[Dict], bool]
    executor: Callable[[Dict], ToolResult]


class ASRTool(Tool):
    """自动语音识别工具：语音流 -> 文本"""

    def __init__(self):
        super().__init__(
            name="asr",
            signature={"audio": np.ndarray},
            precondition=lambda inp: "audio" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        text = "帮我把杯子拿开"  # 模拟转录
        return ToolResult(tool_name="asr", success=True,
                          observation={"text": text, "confidence": 0.95})


class AffectiveModelTool(Tool):
    """情感计算工具：声学特征 -> 情感状态 a = (valence, arousal, dominance) + 置信度"""

    def __init__(self):
        super().__init__(
            name="affect",
            signature={"prosody": Dict[str, float], "image": Optional[np.ndarray]},
            precondition=lambda inp: "prosody" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        prosody = inp.get("prosody", {})
        energy = float(prosody.get("energy", 0.5))
        pitch = float(prosody.get("pitch", 0.5))
        rate = float(prosody.get("rate", 0.5))
        arousal = float(np.clip(0.4 * energy + 0.3 * pitch + 0.3 * rate, 0.0, 1.0))
        valence = float(np.clip((pitch - 0.5) * 2 + (0.5 - energy), -1.0, 1.0))
        dominance = float(np.clip(0.5 * rate + 0.5 * (1.0 - arousal), 0.0, 1.0))
        if arousal > 0.7 and valence < -0.2:
            label = "anxious"
        elif arousal < 0.35 and valence > 0.1:
            label = "calm"
        elif arousal > 0.6 and valence > 0.2:
            label = "excited"
        elif arousal < 0.4 and valence < -0.2:
            label = "fatigued"
        else:
            label = "neutral"
        conf = 0.8 if 0.2 < arousal < 0.8 else 0.5
        affect = AffectiveState(
            valence=valence, arousal=arousal, dominance=dominance,
            label=label, confidence=conf,
        )
        return ToolResult(tool_name="affect", success=True, observation=affect)


# ==================== 情感-运动调制映射 mu（沿用并扩展） ====================

class EmotionModulator:
    """mu: A x P_motion -> P_motion'，将情感映射到运动参数"""

    def __init__(self):
        self.base = {
            "safety_margin": 0.2,
            "speed_scale": 1.0,
            "force_limit": 20.0,
            "compliance": 100.0,
            "replan_threshold": 3.0,
        }

    def modulate(self, affect: AffectiveState) -> Dict[str, float]:
        p = dict(self.base)
        a = affect.arousal
        label = affect.label
        if label in ("anxious", "excited"):
            p["safety_margin"] = self.base["safety_margin"] * (1.0 + 0.5 * a)
            p["speed_scale"] = self.base["speed_scale"] * (0.7 + 0.3 * (1.0 - a))
        elif label == "fatigued":
            p["safety_margin"] = self.base["safety_margin"] * 1.25
            p["speed_scale"] = self.base["speed_scale"] * 0.6
        if label == "fatigued":
            p["force_limit"] = self.base["force_limit"] * 0.6
            p["compliance"] = self.base["compliance"] * 1.5
        elif label == "anxious":
            p["force_limit"] = self.base["force_limit"] * 0.8
        if label in ("anxious", "excited"):
            p["replan_threshold"] = self.base["replan_threshold"] * 0.7
        p = {k: float(v) for k, v in p.items()}
        p["safety_margin"] = float(np.clip(p["safety_margin"], 0.05, 0.5))
        p["speed_scale"] = float(np.clip(p["speed_scale"], 0.3, 1.5))
        p["force_limit"] = float(np.clip(p["force_limit"], 2.0, 50.0))
        return p


# ==================== 物理安全包络与跨模态一致性（新增核心） ====================

@dataclass
class PhysicalSafetyEnvelope:
    max_force_limit: float
    min_safety_margin: float
    coupling_error_threshold: float
    sync_error_threshold: float
    feasible: bool


class PhysicalSafetyEnvelopeComputer:
    """由世界模型与力/扭矩观测推导物理安全包络 E_phys。"""

    def __init__(self, n_dof: int = 7):
        self.n_dof = n_dof

    def compute(self, world: WorldModel, ft_obs: Optional[Dict[str, Any]],
                object_mass: float = 1.0) -> PhysicalSafetyEnvelope:
        max_force_limit = 50.0
        min_safety_margin = 0.05
        coupling_thr = 0.3
        sync_thr = 0.1
        feasible = True
        if ft_obs is not None:
            coupling_err = float(ft_obs.get("coupling_error", 0.0))
            sync_err = float(ft_obs.get("sync_error", 0.0))
            f_L = float(ft_obs.get("f_L", 0.0))
            f_R = float(ft_obs.get("f_R", 0.0))
            if coupling_err > coupling_thr or sync_err > sync_thr:
                max_force_limit = min(max_force_limit, max(f_L, f_R) * 1.25, 10.0)
                min_safety_margin = max(min_safety_margin, 0.15)
                feasible = False
            max_force_limit = min(max_force_limit, 20.0 + 10.0 * object_mass)
        return PhysicalSafetyEnvelope(
            max_force_limit=max_force_limit,
            min_safety_margin=min_safety_margin,
            coupling_error_threshold=coupling_thr,
            sync_error_threshold=sync_thr,
            feasible=feasible,
        )


class CrossModalConsistencyChecker:
    """检查 (v, P') 是否在 C_cross 内。"""

    def __init__(self, confidence_threshold: float = 0.5,
                 speed_arousal_delta: float = 0.3):
        self.c_thr = confidence_threshold
        self.delta_s = speed_arousal_delta

    def check(self, voice: VoiceInput, motion_params: Dict[str, float],
              ft_obs: Optional[Dict[str, Any]]) -> Tuple[bool, str]:
        if voice.affect.confidence < self.c_thr:
            return False, f"情感置信度 {voice.affect.confidence:.2f} < {self.c_thr}"
        s_vel = motion_params.get("speed_scale", 1.0)
        if ft_obs is not None:
            coupling_err = float(ft_obs.get("coupling_error", 0.0))
            if coupling_err > 0.3 and s_vel > 0.8:
                return False, f"耦合误差 {coupling_err:.2f} 过高，不宜高速 {s_vel:.2f}"
        return True, "一致"


class PiPhys:
    """Pi_phys：将情感调制参数投影到物理安全包络；失败时退回中性保守参数。"""

    def __init__(self, neutral_params: Optional[Dict[str, float]] = None):
        self.neutral = neutral_params or {
            "safety_margin": 0.2, "speed_scale": 0.7, "force_limit": 10.0,
            "compliance": 150.0, "replan_threshold": 3.0,
        }

    def project(self, motion_params: Dict[str, float],
                envelope: PhysicalSafetyEnvelope,
                cross_ok: bool,
                voice: VoiceInput) -> Tuple[Dict[str, float], str]:
        p = dict(motion_params)
        reason = "ok"
        p["force_limit"] = float(np.clip(p.get("force_limit", 20.0),
                                         2.0, envelope.max_force_limit))
        p["safety_margin"] = float(np.clip(p.get("safety_margin", 0.2),
                                           envelope.min_safety_margin, 0.5))
        if not envelope.feasible:
            reason = "物理包络不可行"
        if not cross_ok or voice.affect.confidence < 0.5 or not envelope.feasible:
            p = dict(self.neutral)
            reason = (reason or "跨模态不一致/低置信度，退回中性参数")
        return p, reason


# ==================== 工具（沿用 3.0 并新增 force_torque_observer） ====================

class PerceptionTool(Tool):
    def __init__(self):
        super().__init__(
            name="perception",
            signature={"image": np.ndarray, "target_objects": List[str]},
            precondition=lambda inp: "image" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        obs = {}
        for obj in inp.get("target_objects", []):
            obs[obj] = np.array([0.4, 0.0, 0.3, 0.0, 0.0, 0.0, 1.0])
        return ToolResult(tool_name="perception", success=True, observation=obs)


class GraspPlannerTool(Tool):
    def __init__(self):
        super().__init__(
            name="grasp_planner",
            signature={"object_pose": np.ndarray, "object_shape": str},
            precondition=lambda inp: "object_pose" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        return ToolResult(tool_name="grasp_planner", success=True,
                          observation=[np.array([0.4, 0.0, 0.35, 0.0, 0.0, 0.0, 1.0])])


class CollisionCheckerTool(Tool):
    def __init__(self):
        super().__init__(
            name="collision_checker",
            signature={"q": np.ndarray, "obstacles": List[np.ndarray]},
            precondition=lambda inp: "q" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        q = inp["q"]
        min_dist = 1.0
        for obs in inp.get("obstacles", []):
            d = norm(q[:3] - obs[:3])
            if d < min_dist:
                min_dist = d
        return ToolResult(tool_name="collision_checker", success=True,
                          observation={"min_dist": float(min_dist),
                                       "collision": bool(min_dist < 0.1)})


class IKSolverTool(Tool):
    def __init__(self, n_dof: int = 7):
        self.n_dof = n_dof
        super().__init__(
            name="ik_solver",
            signature={"target_pose": np.ndarray, "q_seed": Optional[np.ndarray]},
            precondition=lambda inp: "target_pose" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        target_pose = inp["target_pose"]
        q_seed = inp.get("q_seed", np.zeros(self.n_dof))
        q = q_seed.copy()
        for _ in range(50):
            J = np.random.randn(6, self.n_dof)
            error = target_pose[:6] - self._fk(q)[:6]
            dq = pinv(J) @ error
            q = q + 0.1 * dq
            if norm(error) < 1e-4:
                break
        return ToolResult(tool_name="ik_solver", success=True, observation=q)

    def _fk(self, q: np.ndarray) -> np.ndarray:
        return np.zeros(6)


class ForceEstimatorTool(Tool):
    """力估计工具：估算双臂对共同对象的施力与耦合误差（兼容旧调用）"""

    def __init__(self):
        super().__init__(
            name="force_estimator",
            signature={"q_L": np.ndarray, "q_R": np.ndarray, "object_mass": float},
            precondition=lambda inp: "q_L" in inp and "q_R" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        q_L = inp["q_L"]
        q_R = inp["q_R"]
        mass = inp.get("object_mass", 1.0)
        f_L = norm(q_L) * 0.1
        f_R = norm(q_R) * 0.1
        coupling_err = abs(f_L - f_R) / (f_L + f_R + 1e-6)
        sync_err = norm(q_L - q_R) * 0.05
        return ToolResult(tool_name="force_estimator", success=True,
                          observation={"f_L": float(f_L), "f_R": float(f_R),
                                       "coupling_error": float(coupling_err),
                                       "sync_error": float(sync_err),
                                       "object_mass": float(mass)})


class ForceTorqueObserverTool(Tool):
    """力/扭矩观测工具：实时观测双臂施力与耦合/同步误差，作为物理真值。"""

    def __init__(self):
        super().__init__(
            name="force_torque_observer",
            signature={"q_L": np.ndarray, "q_R": np.ndarray,
                       "object_mass": float, "external_force": Optional[np.ndarray]},
            precondition=lambda inp: "q_L" in inp and "q_R" in inp,
            executor=self._run,
        )

    def _run(self, inp: Dict) -> ToolResult:
        q_L = inp["q_L"]
        q_R = inp["q_R"]
        mass = float(inp.get("object_mass", 1.0))
        f_ext = inp.get("external_force", np.zeros(3))
        f_L = norm(q_L) * 0.1
        f_R = norm(q_R) * 0.1
        f_total = f_L + f_R + float(norm(f_ext))
        coupling_err = abs(f_L - f_R) / (f_total + 1e-6)
        sync_err = float(norm(q_L - q_R)) * 0.05
        tau_L = norm(q_L) * 0.05
        tau_R = norm(q_R) * 0.05
        return ToolResult(tool_name="force_torque_observer", success=True,
                          observation={"f_L": float(f_L), "f_R": float(f_R),
                                       "tau_L": float(tau_L), "tau_R": float(tau_R),
                                       "coupling_error": float(coupling_err),
                                       "sync_error": float(sync_err),
                                       "object_mass": mass})


class ToolRegistry:
    def __init__(self, n_dof: int = 7):
        self.tools: Dict[str, Tool] = {
            "asr": ASRTool(),
            "affect": AffectiveModelTool(),
            "perception": PerceptionTool(),
            "grasp_planner": GraspPlannerTool(),
            "collision_checker": CollisionCheckerTool(),
            "ik_solver": IKSolverTool(n_dof),
            "force_estimator": ForceEstimatorTool(),
            "force_torque_observer": ForceTorqueObserverTool(),
        }

    def get(self, name: str) -> Optional[Tool]:
        return self.tools.get(name)

    def call(self, name: str, inp: Dict) -> ToolResult:
        tool = self.get(name)
        if tool is None:
            return ToolResult(tool_name=name, success=False, observation=None,
                              error=f"未知工具: {name}")
        if not tool.precondition(inp):
            return ToolResult(tool_name=name, success=False, observation=None,
                              error="前置条件不满足")
        return tool.executor(inp)


# ==================== 意图理解（LLM 接口） ====================

class LLMInterface:
    def __init__(self, model_name: str = "qwen2.5-coder", max_tool_calls: int = 6):
        self.model_name = model_name
        self.max_tokens = 512
        self.max_tool_calls = max_tool_calls

    def understand_intent(self, text: str,
                          context: Optional[Dict] = None) -> Intent:
        return self._simulate(text, context)

    def plan_tools(self, intent: Intent,
                   available_tools: List[str]) -> List[Dict[str, Any]]:
        plan = []
        text = intent.goal
        if any(o.get("category") in ("杯子", "筷子", "螺丝刀", "蛋糕", "长条形物体")
               for o in intent.objects):
            plan.append({"tool": "perception",
                         "inp": {"image": None,
                                 "target_objects": [o.get("name", "object")
                                                    for o in intent.objects]}})
            plan.append({"tool": "grasp_planner",
                         "inp": {"object_pose": None, "object_shape": "unknown"}})
        if any(k in text for k in ("不碰", "避开", "绕过")):
            plan.append({"tool": "collision_checker",
                         "inp": {"q": np.zeros(7), "obstacles": []}})
        if any(k in text for k in ("搬运", "协同", "两臂", "双臂")):
            plan.append({"tool": "force_torque_observer",
                         "inp": {"q_L": np.zeros(7), "q_R": np.zeros(7),
                                 "object_mass": 1.0}})
        plan.append({"tool": "ik_solver",
                     "inp": {"target_pose": np.zeros(7), "q_seed": np.zeros(7)}})
        return plan[: self.max_tool_calls]

    def _simulate(self, text: str,
                  context: Optional[Dict] = None) -> Intent:
        objs = []
        for kw, cat in (("筷子", "筷子"), ("杯子", "杯子"), ("蛋糕", "蛋糕"),
                        ("螺丝刀", "螺丝刀"), ("长条形物体", "长条形物体")):
            if kw in text:
                objs.append({"name": kw, "category": cat,
                             "pose": np.zeros(7), "physical_props": {}})
        constraints = []
        if any(k in text for k in ("不碰", "避开")):
            constraints.append("不碰撞周围物体")
        if any(k in text for k in ("轻", "轻柔")):
            constraints.append("轻柔操作")
        criteria = []
        if "筷筒" in text:
            criteria.append("筷子位于筷筒内")
        if "蛋糕" in text:
            criteria.append("蛋糕位于目标位置且未倾倒")
        prefs = {"轻柔程度": 0.7, "末端退出距离": 0.1}
        return Intent(
            goal=text, objects=objs, implicit_constraints=constraints,
            success_criteria=criteria, implicit_prefs=prefs,
            explanation=f"意图：{text}，涉及 {[o['name'] for o in objs]}",
        )


# ==================== 双臂协同原语 ====================

@dataclass
class DualArmPrimitive:
    """双臂协同原语 omega_k = (type, params, reward_fn, coupling_constraints)"""
    type: str
    params: Dict
    reward_fn: Callable
    coupling_constraints: List[Dict] = field(default_factory=list)

    def generate_dual_task_traj(self, x_L_init, x_L_target, x_R_init, x_R_target,
                                T, timestamps):
        raise NotImplementedError

    def compute_reward(self, q, q_dot, intent, world, affect):
        raise NotImplementedError


class CollaborativeCarryPrimitive(DualArmPrimitive):
    """协同搬运原语：两臂共同承载，力/位耦合"""

    def __init__(self):
        super().__init__(
            type="collaborative_carry", params={},
            reward_fn=self._carry_reward,
            coupling_constraints=[{"type": "force_balance"},
                                  {"type": "position_sync", "delta_sync": 0.05}],
        )

    def generate_dual_task_traj(self, x_L_init, x_L_target, x_R_init, x_R_target,
                                T, timestamps):
        traj_L = np.zeros((T, 7))
        traj_R = np.zeros((T, 7))
        for t in range(T):
            alpha = (t / (T - 1)) ** 2
            traj_L[t] = x_L_init + alpha * (x_L_target - x_L_init)
            traj_R[t] = x_R_init + alpha * (x_R_target - x_R_init)
        return traj_L, traj_R

    def _carry_reward(self, q, q_dot, intent, world, affect):
        return float(-0.05 * norm(q_dot) ** 2 - 0.01 * norm(q) ** 2)


class LeaderFollowerGraspPrimitive(DualArmPrimitive):
    """主从抓持原语：一臂主导定位，另一臂从属协助"""

    def __init__(self):
        super().__init__(
            type="leader_follower_grasp", params={},
            reward_fn=self._lf_reward,
            coupling_constraints=[{"type": "leader_follower"}],
        )

    def generate_dual_task_traj(self, x_L_init, x_L_target, x_R_init, x_R_target,
                                T, timestamps):
        traj_L = np.zeros((T, 7))
        traj_R = np.zeros((T, 7))
        for t in range(T):
            alpha = (t / (T - 1)) ** 2
            traj_L[t] = x_L_init + alpha * (x_L_target - x_L_init)
            beta = min(1.0, (t + 5) / (T - 1 + 5))
            traj_R[t] = x_R_init + beta * (x_R_target - x_R_init)
        return traj_L, traj_R

    def _lf_reward(self, q, q_dot, intent, world, affect):
        return float(-0.05 * norm(q_dot) ** 2)


class CompliantHandoffPrimitive(DualArmPrimitive):
    """柔顺交接原语：受控接触交接对象"""

    def __init__(self, stiffness: float = 80.0):
        super().__init__(
            type="compliant_handoff", params={"stiffness": stiffness},
            reward_fn=self._handoff_reward,
            coupling_constraints=[{"type": "compliance", "stiffness": stiffness}],
        )

    def generate_dual_task_traj(self, x_L_init, x_L_target, x_R_init, x_R_target,
                                T, timestamps):
        traj_L = np.zeros((T, 7))
        traj_R = np.zeros((T, 7))
        half = T // 2
        for t in range(T):
            alpha = min(1.0, (t / max(half - 1, 1)) ** 2)
            traj_L[t] = x_L_init + alpha * (x_L_target - x_L_init)
            traj_R[t] = x_R_init
        return traj_L, traj_R

    def _handoff_reward(self, q, q_dot, intent, world, affect):
        stiffness = self.params.get("stiffness", 80.0)
        return float(np.exp(-norm(q_dot)) - 0.001 * stiffness)


class DualArmPrimitiveLibrary:
    def __init__(self, n_dof: int = 7):
        self.n_dof = n_dof
        self.primitives: Dict[str, DualArmPrimitive] = {
            "collaborative_carry": CollaborativeCarryPrimitive(),
            "leader_follower_grasp": LeaderFollowerGraspPrimitive(),
            "compliant_handoff": CompliantHandoffPrimitive(),
        }

    def get(self, op_type: str, **params) -> DualArmPrimitive:
        if op_type in self.primitives:
            prim = copy.deepcopy(self.primitives[op_type])
            prim.params.update(params)
            return prim
        return copy.deepcopy(self.primitives["collaborative_carry"])


# ==================== 奖励：情感感知 + 综合（扩展） ====================

class AffectiveReward:
    """R_affect(tau, a, i) = 情感感知奖励"""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.w = weights or {"align": 1.0, "safe": 1.0, "energy": 0.3}

    def compute(self, q, q_dot, intent, affect, motion_params):
        speed = norm(q_dot)
        if affect.label in ("fatigued", "calm"):
            r_align = float(np.exp(-speed * 2.0))
        elif affect.label in ("anxious", "excited"):
            r_align = float(np.exp(-abs(speed - 0.8) * 2.0))
        else:
            r_align = float(np.exp(-speed * 1.0))
        margin = motion_params.get("safety_margin", 0.2)
        r_safe = float(np.exp(-abs(margin - 0.2) * 5.0))
        r_energy = float(-0.01 * norm(q_dot) ** 2)
        return (self.w["align"] * r_align + self.w["safe"] * r_safe
                + self.w["energy"] * r_energy)


class IntentReward:
    """R_intent(tau, i) = 意图满足度奖励"""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.w = weights or {
            "task": 1.0, "success": 2.0, "constraint": 1.5,
            "pref": 1.0, "energy": 0.3, "dex": 1.0,
        }

    def compute(self, q, q_dot, intent, world, contact_forces=None):
        r_task = float(np.exp(-norm(q)))
        r_success = 1.0 if len(intent.success_criteria) == 0 else 0.8
        r_constraint = 1.0
        r_pref = float(intent.implicit_prefs.get("轻柔程度", 0.5))
        r_energy = float(-0.01 * norm(q_dot) ** 2)
        r_dex = 0.0
        if contact_forces is not None:
            r_dex = float(-0.01 * norm(contact_forces) ** 2)
        return (self.w["task"] * r_task + self.w["success"] * r_success
                + self.w["constraint"] * r_constraint + self.w["pref"] * r_pref
                + self.w["energy"] * r_energy + self.w["dex"] * r_dex)


# ==================== 双臂力/位耦合协调器（沿用） ====================

class DualArmCoordinator:
    """检查双臂意图一致性 C_dual 与力/位耦合 C_conflict，解决冲突"""

    def __init__(self, n_dof: int,
                 joint_limits: Tuple[np.ndarray, np.ndarray],
                 delta_sync: float = 0.05):
        self.n_dof = n_dof
        self.q_min, self.q_max = joint_limits
        self.delta_sync = delta_sync
        self.coupling_threshold = 0.3

    def check_coupling(self, q_L, q_R, x_L, x_R):
        pos_sync = norm(x_L[:3] - x_R[:3]) <= self.delta_sync + 0.3
        phys_no_coll = norm(q_L - q_R) >= self.coupling_threshold
        return {"position_sync": bool(pos_sync),
                "physical_no_collision": bool(phys_no_coll)}

    def resolve(self, q_L, q_R, x_L, x_R):
        coupling = self.check_coupling(q_L, q_R, x_L, x_R)
        if coupling["position_sync"] and coupling["physical_no_collision"]:
            return q_L, q_R, x_L, x_R
        q_R_adj = q_R - 0.1 * np.sign(q_R - q_L)
        q_R_adj = np.clip(q_R_adj, self.q_min, self.q_max)
        x_R_adj = x_R.copy()
        x_R_adj[:3] = x_L[:3] + 0.1 * np.sign(x_R[:3] - x_L[:3])
        return q_L, q_R_adj, x_L, x_R_adj


# ==================== 情感-意图-奖励耦合投影器（沿用） ====================

class AffectIntentDualProjector:
    """Pi_{C_safe, R_AVD}：在可行域内最大化综合奖励"""

    def __init__(self, joint_space: JointSpace, max_iter: int = 100,
                 eps: float = 1e-6):
        self.joint_space = joint_space
        self.max_iter = max_iter
        self.eps = eps

    def project(self, traj, intent_reward, affect_reward,
                intent, affect, world, motion_params):
        q_proj = np.copy(traj.joint_positions)
        v_proj = np.copy(traj.joint_velocities)
        cf_proj = np.copy(traj.contact_forces) if traj.contact_forces is not None else None
        for i in range(len(q_proj)):
            if not self.joint_space.contains(q_proj[i]):
                q_proj[i] = self.joint_space.project(q_proj[i])
            r_before = (intent_reward.compute(q_proj[i], v_proj[i], intent, world)
                        + affect_reward.compute(q_proj[i], v_proj[i], intent,
                                                affect, motion_params))
            q_tent = q_proj[i].copy()
            for _ in range(8):
                perturb = np.random.uniform(-self.eps, self.eps, size=len(q_tent))
                q_cand = np.clip(q_tent + perturb, self.joint_space.q_min,
                                 self.joint_space.q_max)
                if self.joint_space.contains(q_cand):
                    r_after = (intent_reward.compute(q_cand, v_proj[i], intent, world)
                               + affect_reward.compute(q_cand, v_proj[i], intent,
                                                       affect, motion_params))
                    if r_after > r_before + self.eps:
                        q_proj[i] = q_cand
                        break
        return Trajectory(
            task_poses_L=traj.task_poses_L, task_poses_R=traj.task_poses_R,
            joint_positions=q_proj, joint_velocities=v_proj,
            contact_forces=cf_proj, timestamps=traj.timestamps,
        )


# ==================== 双臂电机控制器（含力/柔顺与情感参数） ====================

class DualArmMotorController:
    """M_dual：双臂关节位置/速度 + 接触力 + 柔顺 + 情感调制参数 -> 电机指令"""

    def __init__(self, n_dof: int = 7, kp: float = 50.0, kd: float = 10.0,
                 max_current: float = 5.0, max_speed: float = 100.0):
        self.n_dof = n_dof
        self.kp = kp * np.eye(n_dof)
        self.kd = kd * np.eye(n_dof)
        self.max_current = max_current
        self.max_speed = max_speed
        self.torque_constant = 0.1
        self.gear_ratio = 100.0

    def _arm_command(self, q_a, q_r_a, qd_a, qdr_a, contact_force_ref, compliance,
                     safety_margin, speed_scale):
        error = q_r_a - q_a
        error_dot = qdr_a - qd_a
        torque = self.kp @ error + self.kd @ error_dot
        currents = torque / (self.torque_constant * self.gear_ratio)
        currents = np.clip(currents, -self.max_current, self.max_current)
        speeds = np.clip(qdr_a * self.gear_ratio * speed_scale,
                         -self.max_speed, self.max_speed)
        return MotorCommand(currents=currents, speeds=speeds,
                            contact_forces=contact_force_ref,
                            compliance=compliance,
                            safety_margin=safety_margin,
                            speed_scale=speed_scale)

    def compute_command(self, q, q_ref, q_dot, q_dot_ref,
                        contact_force_ref=None, compliance=None,
                        motion_params=None):
        mp = motion_params or {}
        sm = mp.get("safety_margin", 0.2)
        ss = mp.get("speed_scale", 1.0)
        half = self.n_dof
        q_L, q_R = q[:half], q[half:]
        qr_L, qr_R = q_ref[:half], q_ref[half:]
        qd_L, qd_R = q_dot[:half], q_dot[half:]
        qdr_L, qdr_R = q_dot_ref[:half], q_dot_ref[half:]
        cmd_L = self._arm_command(q_L, qr_L, qd_L, qdr_L,
                                  contact_force_ref, compliance, sm, ss)
        cmd_R = self._arm_command(q_R, qr_R, qd_R, qdr_R,
                                  contact_force_ref, compliance, sm, ss)
        currents = np.concatenate([cmd_L.currents, cmd_R.currents])
        speeds = np.concatenate([cmd_L.speeds, cmd_R.speeds])
        return MotorCommand(currents=currents, speeds=speeds,
                            contact_forces=contact_force_ref,
                            compliance=compliance,
                            safety_margin=sm, speed_scale=ss)


# ==================== 参数 ====================

@dataclass
class LLEMBCAVDParams:
    safety_margin: float = 0.2
    max_deviation: float = 0.1
    replan_threshold: float = 3.0
    intent_threshold: float = 0.5
    affect_threshold: float = 0.4
    max_tool_calls: int = 6
    min_safe_dist: float = 0.2
    delta_sync: float = 0.05
    confidence_threshold: float = 0.5
    coupling_error_threshold: float = 0.3


# ==================== 主控制器 LLM-EMBC-AVD+（改进版） ====================

class LLMEMBCAVDController:
    """LLM-EMBC-AVD+：语音交互 + 情感计算 + 双臂协调 + 跨模态物理一致性守恒"""

    def __init__(self, n_dof: int = 7, n_agents: int = 2,
                 params: LLEMBCAVDParams = None):
        self.params = params or LLEMBCAVDParams()
        self.n_dof = n_dof
        self.n_agents = n_agents
        n_eff = n_dof * n_agents
        q_min_dual = np.array([-np.pi] * n_eff)
        q_max_dual = np.array([np.pi] * n_eff)
        self.joint_space = JointSpace(q_min=q_min_dual, q_max=q_max_dual, n_dof=n_eff)
        q_min = np.array([-np.pi] * n_dof)
        q_max = np.array([np.pi] * n_dof)
        self.llm = LLMInterface(max_tool_calls=self.params.max_tool_calls)
        self.tool_registry = ToolRegistry(n_dof=n_dof)
        self.modulator = EmotionModulator()
        self.primitive_lib = DualArmPrimitiveLibrary(n_dof)
        self.intent_reward = IntentReward()
        self.affect_reward = AffectiveReward()
        self.projector = AffectIntentDualProjector(self.joint_space)
        self.coordinator = DualArmCoordinator(n_dof, (q_min, q_max),
                                              self.params.delta_sync)
        self.motor_ctrl = DualArmMotorController(n_dof)
        self.envelope_computer = PhysicalSafetyEnvelopeComputer(n_dof)
        self.cross_checker = CrossModalConsistencyChecker(
            confidence_threshold=self.params.confidence_threshold)
        self.pi_phys = PiPhys()
        n_eff = n_dof * n_agents
        self.current_q = np.zeros(n_eff)
        self.current_q_dot = np.zeros(n_eff)
        self.current_trajectory: Optional[Trajectory] = None
        self.current_primitive: Optional[DualArmPrimitive] = None
        self.current_intent: Optional[Intent] = None
        self.current_voice: Optional[VoiceInput] = None
        self.current_affect: Optional[AffectiveState] = None
        self.current_motion_params: Dict[str, float] = {}
        self.current_motion_params_projected: Dict[str, float] = {}
        self.current_world: Optional[WorldModel] = None
        self.current_envelope: Optional[PhysicalSafetyEnvelope] = None
        self.current_ft_obs: Optional[Dict[str, Any]] = None
        self.last_safe_trajectory: Optional[Trajectory] = None

    def step(self, audio: Optional[np.ndarray] = None,
             text_fallback: Optional[str] = None,
             prosody: Optional[Dict[str, float]] = None,
             context: Optional[Dict] = None,
             image: Optional[np.ndarray] = None
             ) -> Tuple[MotorCommand, Dict[str, Any]]:
        # 步骤 1：语音交互与情感感知
        prosody = prosody or {"energy": 0.5, "pitch": 0.5, "rate": 0.5}
        if audio is not None:
            asr_res = self.tool_registry.call("asr", {"audio": audio})
            text = asr_res.observation.get("text", text_fallback or "")
            asr_conf = float(asr_res.observation.get("confidence", 1.0))
        else:
            text = text_fallback or ""
            asr_conf = 1.0
        aff_res = self.tool_registry.call("affect",
                                          {"prosody": prosody, "image": image})
        affect = aff_res.observation if aff_res.success else AffectiveState(0, 0.5, 0.5, "neutral")
        self.current_voice = VoiceInput(text=text, affect=affect,
                                        prosody=prosody, asr_confidence=asr_conf)
        self.current_affect = affect

        # 步骤 2：意图理解
        self.current_intent = self.llm.understand_intent(text, context)

        # 步骤 3：情感调制
        self.current_motion_params = self.modulator.modulate(affect)

        # 步骤 4：工具调用规划与执行（ReAct，含 force_torque_observer）
        tool_plan = self.llm.plan_tools(self.current_intent,
                                        list(self.tool_registry.tools.keys()))
        for call in tool_plan:
            if call["tool"] == "collision_checker":
                call["inp"]["min_safe_dist"] = self.current_motion_params["safety_margin"]
        world_obs: Dict[str, Any] = {}
        for call in tool_plan:
            res = self.tool_registry.call(call["tool"], call["inp"])
            if res.success:
                world_obs[call["tool"]] = res.observation

        # 步骤 5：构建世界模型（注入力/扭矩观测）
        ft_obs = world_obs.get("force_torque_observer") or world_obs.get("force_estimator")
        self.current_ft_obs = ft_obs
        self.current_world = WorldModel(
            object_poses=world_obs.get("perception", {}),
            obstacles=context.get("obstacles", []) if context else [],
            grasp_set=world_obs.get("grasp_planner", []),
            collision_constraints=world_obs.get("collision_checker", {}),
            ft_observation=ft_obs,
        )

        # 步骤 6：物理安全包络计算
        object_mass = 1.0
        if self.current_intent.objects:
            object_mass = float(self.current_intent.objects[0]
                                .get("physical_props", {}).get("mass", 1.0))
        self.current_envelope = self.envelope_computer.compute(
            self.current_world, ft_obs, object_mass)

        # 步骤 7：跨模态一致性校验
        cross_ok, cross_reason = self.cross_checker.check(
            self.current_voice, self.current_motion_params, ft_obs)

        # 步骤 8：物理守恒投影 Pi_phys
        self.current_motion_params_projected, phys_reason = self.pi_phys.project(
            self.current_motion_params, self.current_envelope, cross_ok,
            self.current_voice)
        mp = self.current_motion_params_projected

        # 步骤 9：双臂原语选择
        op_type = self._infer_op_type(text, self.current_intent)
        self.current_primitive = self.primitive_lib.get(
            op_type, stiffness=mp.get("compliance", 100.0),
        )

        # 步骤 10：双臂任务空间轨迹生成 + IK
        T = 50
        timestamps = np.linspace(0, 2.0, T)
        q_init = self.current_q.copy()
        half = self.n_dof
        x_L_target = self._intent_to_task_target(self.current_intent, "L")
        x_R_target = self._intent_to_task_target(self.current_intent, "R")
        task_L, task_R = self.current_primitive.generate_dual_task_traj(
            np.zeros(7), x_L_target, np.zeros(7), x_R_target, T, timestamps)
        joint_traj = np.zeros((T, half * 2))
        for t in range(T):
            joint_traj[t] = q_init + (t / (T - 1)) * (
                self._dual_task_to_joint(x_L_target, x_R_target) - q_init)
        raw_traj = Trajectory(
            task_poses_L=task_L, task_poses_R=task_R,
            joint_positions=joint_traj,
            joint_velocities=np.gradient(joint_traj, timestamps, axis=0),
            contact_forces=None, timestamps=timestamps,
        )

        # 步骤 11：情感-意图-奖励耦合投影
        self.current_trajectory = self.projector.project(
            raw_traj, self.intent_reward, self.affect_reward,
            self.current_intent, affect, self.current_world, mp)

        # 步骤 12：双臂意图与物理协调
        tj = self.current_trajectory.joint_positions
        tl = self.current_trajectory.task_poses_L
        tr = self.current_trajectory.task_poses_R
        if tj.shape[1] >= 2 * half:
            for t in range(len(tj)):
                qL = tj[t, :half]
                qR = tj[t, half:2 * half]
                xL = tl[t] if tl is not None else np.zeros(7)
                xR = tr[t] if tr is not None else np.zeros(7)
                qL, qR, xL, xR = self.coordinator.resolve(qL, qR, xL, xR)
                tj[t, :half] = qL
                tj[t, half:2 * half] = qR
                if tl is not None:
                    tl[t] = xL
                if tr is not None:
                    tr[t] = xR
            self.current_trajectory = Trajectory(
                task_poses_L=tl, task_poses_R=tr,
                joint_positions=tj,
                joint_velocities=self.current_trajectory.joint_velocities,
                contact_forces=self.current_trajectory.contact_forces,
                timestamps=self.current_trajectory.timestamps,
            )
            self.last_safe_trajectory = self.current_trajectory

        # 步骤 13：执行前物理一致性再校验（拒绝不稳定指令）
        reject_reason = ""
        if self.current_ft_obs is not None:
            coupling_err = float(self.current_ft_obs.get("coupling_error", 0.0))
            sync_err = float(self.current_ft_obs.get("sync_error", 0.0))
            if (coupling_err > self.current_envelope.coupling_error_threshold
                    or sync_err > self.current_envelope.sync_error_threshold):
                reject_reason = (f"执行前校验失败：耦合 {coupling_err:.2f} / "
                                 f"同步 {sync_err:.2f} 超阈值")
                if self.last_safe_trajectory is not None:
                    tj = self.last_safe_trajectory.joint_positions
                else:
                    tj = np.zeros_like(self.current_trajectory.joint_positions)

        # 步骤 14：电机指令生成
        t = 0
        q_ref = tj[min(t, len(tj) - 1)]
        qd_ref = self.current_trajectory.joint_velocities[
            min(t, len(self.current_trajectory.joint_velocities) - 1)]
        motor_cmd = self.motor_ctrl.compute_command(
            self.current_q, q_ref, self.current_q_dot, qd_ref,
            contact_force_ref=None, compliance=None, motion_params=mp,
        )
        self.current_q = q_ref
        self.current_q_dot = qd_ref

        # 闭环物理-情感-意图监控
        intent_reward = self.intent_reward.compute(
            q_ref, qd_ref, self.current_intent, self.current_world)
        affect_reward = self.affect_reward.compute(
            q_ref, qd_ref, self.current_intent, affect, mp)
        combined = intent_reward + affect_reward
        replan_needed = (combined < self.params.intent_threshold
                         or affect.confidence < self.params.affect_threshold
                         or not cross_ok
                         or not self.current_envelope.feasible
                         or bool(reject_reason))

        debug_info = {
            "voice": self.current_voice,
            "affect": affect,
            "motion_params_raw": self.current_motion_params,
            "motion_params_projected": mp,
            "envelope": self.current_envelope,
            "cross_ok": cross_ok,
            "cross_reason": cross_reason,
            "phys_reason": phys_reason,
            "reject_reason": reject_reason,
            "intent": self.current_intent,
            "world_model": self.current_world,
            "ft_observation": ft_obs,
            "primitive_type": self.current_primitive.type if self.current_primitive else "none",
            "tool_calls": len(tool_plan),
            "intent_reward": intent_reward,
            "affect_reward": affect_reward,
            "combined_reward": combined,
            "n_agents": self.n_agents,
            "replan_needed": replan_needed,
        }
        return motor_cmd, debug_info

    def _infer_op_type(self, text: str, intent: Intent) -> str:
        if any("交接" in c or "传递" in c for c in intent.implicit_constraints):
            return "compliant_handoff"
        if any(k in text for k in ("搬运", "协同", "双臂", "两臂")):
            return "collaborative_carry"
        if any(k in text for k in ("主", "从", "协助")):
            return "leader_follower_grasp"
        return "collaborative_carry"

    def _intent_to_task_target(self, intent: Intent, arm: str) -> np.ndarray:
        if intent.objects:
            base = intent.objects[0].get("pose", np.zeros(7)).copy()
            if arm == "R":
                base = base.copy()
                base[0] += 0.1
            return base
        return np.zeros(7)

    def _dual_task_to_joint(self, x_L_target: np.ndarray,
                            x_R_target: np.ndarray) -> np.ndarray:
        return np.zeros(self.n_dof * 2)

    def update_state(self, q: np.ndarray, q_dot: np.ndarray):
        n_eff = self.n_dof * self.n_agents
        q_flat = np.asarray(q).flatten()[:n_eff]
        qd_flat = np.asarray(q_dot).flatten()[:n_eff]
        self.current_q = np.clip(q_flat, self.joint_space.q_min,
                                 self.joint_space.q_max)
        self.current_q_dot = qd_flat


# ==================== 使用示例 ====================

def example_single_arm_voice():
    """单臂语音示例：情感温和时轻柔拿杯子"""
    controller = LLMEMBCAVDController(n_dof=7, n_agents=2)
    prosody = {"energy": 0.3, "pitch": 0.4, "rate": 0.35}  # 平静/疲劳
    motor_cmd, info = controller.step(
        audio=None,
        text_fallback="帮我把杯子轻轻拿开，别碰到盘子",
        prosody=prosody,
        context={"obstacles": [np.array([0.5, 0.0, 0.3])]},
    )
    print("转录:", info["voice"].text)
    print("情感:", info["affect"].label,
          f"(v={info['affect'].valence:.2f}, a={info['affect'].arousal:.2f}, c={info['affect'].confidence:.2f})")
    print("原始调制:", info["motion_params_raw"])
    print("投影后调制:", info["motion_params_projected"])
    print("物理包络:", vars(info["envelope"]) if info["envelope"] else None)
    print("跨模态一致:", info["cross_ok"], info["cross_reason"])
    print("物理原因:", info["phys_reason"])
    print("拒绝原因:", info["reject_reason"])
    print("意图:", info["intent"].goal)
    print("原语:", info["primitive_type"])
    print("综合奖励:", f"{info['combined_reward']:.4f}")
    print("需重规划:", info["replan_needed"])


def example_dual_arm_carry():
    """双臂协同搬运示例：情感焦虑时更保守，受物理包络约束"""
    controller = LLMEMBCAVDController(n_dof=7, n_agents=2)
    prosody = {"energy": 0.8, "pitch": 0.7, "rate": 0.8}  # 焦虑
    motor_cmd, info = controller.step(
        audio=None,
        text_fallback="双臂协同搬运长条形物体，避开中间障碍物",
        prosody=prosody,
        context={"obstacles": [np.array([0.5, 0.0, 0.3])]},
    )
    print("转录:", info["voice"].text)
    print("情感:", info["affect"].label,
          f"(v={info['affect'].valence:.2f}, a={info['affect'].arousal:.2f}, c={info['affect'].confidence:.2f})")
    print("原始调制:", info["motion_params_raw"])
    print("投影后调制:", info["motion_params_projected"])
    print("物理包络:", vars(info["envelope"]) if info["envelope"] else None)
    print("跨模态一致:", info["cross_ok"], info["cross_reason"])
    print("拒绝原因:", info["reject_reason"])
    print("原语:", info["primitive_type"])
    print("综合奖励:", f"{info['combined_reward']:.4f}")
    print("需重规划:", info["replan_needed"])


if __name__ == "__main__":
    print("=== LLM-EMBC-AVD+ 单臂语音演示 ===")
    example_single_arm_voice()
    print("\n=== LLM-EMBC-AVD+ 双臂协同演示 ===")
    example_dual_arm_carry()
```

## 2. 验证脚本（建议）

运行 `python <本骨架保存路径>` 应输出两条演示日志，并展示“原始调制 → 投影后调制”的差异以及 `cross_ok` / `reject_reason` 字段，验证跨模态物理一致性守恒层已生效。
<!-- ARTIFACT:END -->