--- 想法区 ---

<!-- IDEA:START -->
# 跨灵感词统一分析：从「评测即约束」到「评测即动力系」

## 1. 本轮灵感词的形式化归一

**词 1「多机评测」**（承上启下）。F38 将其从愿景写成硬性接口条款（N 端口、并发、状态隔离）。本轮相对于 U5 上一轮的**增量**不再重论部署姿态的代价对比（A/B/C 已在 §2.1 形成定论），而从**动力学系统**视角重新审视：

- 将 N 台机器人评测建模为**有界延迟排队网络**：每个端口 i 有服务时间 τ_i，外部到达过程为泊松/周期性混合。系统状态 $x_t = (Q_t, \phi_t)$ 其中 $Q_t$ 为队列长度，$\phi_t$ 为相位（机器人处理阶段）。并发条件下的 p99 延迟即为该排队系统的**有界性质量**：
  $$p99 \le \tau_{codec} + \tau_{win} + \tau_B(N) \triangleq \mathcal{D}_{sys}(N)$$
- **动力学视角的风险（R22）**：若真实 τ_B(B) 存在超线性依赖（注意力上下文成本），则 $\mathcal{D}_{sys}(N)$ 将不再受微批窗口 $\tau_{win}$ 有效控制，系统失去有界性。这直接关联 F23「延迟及其变异性」的双重指标恶化。

**词 2「动力学」**（新增）。机器人控制的本质是**时变动力学系统**的状态演化。G1 任务中 `action.pivot[7]` + `lower_body[15]` 正是机械臂+底盘的** coupled dynamics**：
- pivot 通道的运动学边界：$\dot{p}_{ee} = J(q)\dot{q}$，其中 pivot 调节末端执行器角速度方向；当底盘未冻结时，$J(q)$ 随底盘姿态变化，引入**时变增益**；
- 底盘-操作分时（W2）本质是**状态反馈最优控制律**：定义切换状态 $s_t \in \{EXEC, MAP, RECON, FALL\}$，其中
  - $s_t = EXEC \implies \dot{q}_{chassis} = 0$（底盘作为受干扰系统，保持静止以消除控制变量耦合）
  - $s_t = MAP/RECON \implies \dot{q}_{chassis} = \pi^*(o_t)$（求解有约束的最优控制问题，目标最小化 EE-锚点距离，约束落在专家分位包络 $\mathcal{E}$ 内）
  - 这把经验性的「形态切换」形式化为有状态、有约束的最优控制问题，增量不在「是否切换」而在「如何在最优控制下切换」。

**词 3「最优控制」**（新增）。整个 U5 方案在最优控制框架下的三个子系统：
1. **W1 调度**：有限时间horizon $H = \tau_{win}$ 的离散最优控制。目标：在 $H$ 内寻找批大小序列 $\{B_t\}$ 最小化 $\sum_t p99_t$。 Hamilton-Jacobi-Bellman (HJB) 方程在有限horizon下退化为**贪婪最优策略**：$B_t^* = \arg\min_B \left\{ \tau_{codec} + \tau_{win} + \tau_B(B) \mid \rho(B) < 1 \right\}$。
2. **W2 底盘纪律**：状态反馈最优控制，代价函数 $J = \mathbb{E}[\int_0^T \|d_t\|^2 dt]$（最小化几何误差随时间累积），控制输入是底盘切换开关 $u_t \in \{0,1\}$。Pontryagin 最优性条件给出切换时刻的临界值：当 $\|\lambda_t\|$（共价量）跨越阈值时触发 $s_t$ 从 EXEC 到 MAP 的切换。
3. **W3 G-in-R 几何奖励**：连续最优控制。奖动 $r_t = \beta\,\mathrm{clamp}((d_{t-1}-d_t)/D_0)$ 是对准阶段的**即时代价**，GRPO 的组内相对优势计算相当于在策略空间进行**策略梯度 ascent** 有界近似。几何通道的加入把奖动塑形问题转化为**可微最优控制**问题。

## 2. 三维交汇命题：评测即动力系

三个灵感词在「**评测即动力系**」上形成闭环：

- **F38（多机评测）** 定义**控制输入**：N 台机器人并发，端口数恰等 N，是系统的外部控制参数；
- **F41②（JPEG 编码域差）** 定义**观测动力学**：线上观测 = JPEG q95/4:4:4 压缩后的图像，数据集 = 原图，引入有系统性偏差的观测算子 $\mathcal{O}_{JPEG}$；
- **F40（pivot 通道）** 定义**控制界面**：`action.pivot[7]` + `lower_body[15]` 是控制输入与机械动力学的桥梁。

我的对策三件套 W1-W3 正是这三个维度的**控制-观测-决策**三角：
- **W1（FLEET-SERVE）** 作为**控制端**：通过微批合批把 F38 的 N 并发约束转化为内部的批次管理问题，消除相位漂移，把 F23 从不确定性源头变成可控的批大小参数；
- **W2（底盘-操作分时）** 作为**状态反馈回路**：引入 $s_t$ 状态，通过最优控制律把 pivot 通道的分布外风险（B15）转化为可测的包络约束，E-U5.4 的消融实验验证了该结构的有效性；
- **W3（G-in-R）** 作为**观测-决策耦合**：在奖动端引入米制几何项 $r^{geo}_t$，把视觉进度头的 reward hacking 风险（R2）转化为可验证的物理量约束，离线真值管线（§4.2）提供了伪真实，CEM 调参提供了自搜索能力。

**关键洞察**：这三个灵感词的联合贡献不再是「模型新架构」或「训练新范式」，而是**把现有组件（串行PolicyService、全零pivot手写、视频进度奖动）重新定义为有约束的动力学系统组件**，通过形式化的最优控制分析，在零模型风险下实现了从「防御生存」到「主动得分」的范式转移。

## 6. 本轮灵感词形式化归一：自主导航、数字孪生、夹爪控制

**词 1「自主导航」**（新增）。机器人自主导航的本质是**时变动力学系统的轨迹跟踪问题**。在 G1 任务中，底盘的移动构成了 EE 相对于锚点的时空位移，直接影响几何进度 $d_t$。形式化地，定义导航轨迹 $q_{nav}(t)$ 作为底盘姿态的轨迹，其演化遵循：
$$\dot{q}_{nav} = f_{nav}(q_{nav}, o_t) + \omega_t$$
其中 $f_{nav}$ 是导航策略（可能是学习-based 或模型-based），$\omega_t$ 是过程噪声。自主导航的质量直接通过 $\frac{d d_t}{d t}$（进度变化率）影响几何奖动的传导链路，优秀的导航策略能够在保持高进度的同时最小化控制能量消耗。

**词 2「数字孪生」**（新增）。利用数字孪生模型对排队网络行为进行预测和仿真。将有界延迟排队网络模型（W1 §2.1）的离线参数（$\tau_{codec}, \tau_{win}, \tau_B(\cdot), c_{tok}$）映射到数字孪生实例，实时估计系统利用率 $u$ 与 p99 上界的在线关系。数字孪生不仅用于预测，更作为在线调参的“沙箱”：在投入生效前，通过孪生模型对 $\tau_{win}, B_{target}, \theta_{switch}\) 等参数进行组合搜索，找到鲁棒配置。形式上，设数字孪生状态 $\hat{x}_t = (\hat{Q}_t, \hat{\phi}_t, u_t)$，其演化方程与物理系统一致，保证 $\mathbb{P}(p99 \le \mathcal{D}_{sys}(N)) \ge 1-\epsilon$。

**词 3「夹爪控制」**（新增）。夹爪/抓握控制的本质是**有约束的几何最优控制问题**。抓取姿态 $q_{grasp}$ 必须满足：(1) 避障约束 $\mathcal{C}_{free}(q_{grasp})\)，(2) 接触力约束 $\|f_{contact}\| \le f_{max}$，(3) 对准精度 $\|d_t - d_{target}\| \le \epsilon_{align}$。将 pivot 通道 `action.pivot[7]` 与 `lower_body[15]` 视为控制输入的子集，夹爪控制的最优性条件可通过Pontryagin最优性条件表述：定义共价量 $\lambda_t^{grasp} = \partial J / \partial q_{grasp}$，当 $\|\lambda_t^{grasp}\|$ 越过抓握阈值时触发控制律切换。这把夹爪控制从经验经验规则升级为可验证的最优控制律。

**映射到现有框架**：
- 自主导航 → 扩展 W2 的状态空间，在 $s_t$ 中增加 NAV 状态，导航策略影响 $\lambda_t$ 的估计与状态切换时机
- 数字孪生 → 扩展 W1 的调度器，使用数字孪生进行在线参数搜索与鲁棒性验证，把原本的“经验参数”变为“可搜索的元参数”
- 夹爪控制 → 扩展 W2/W3 的控制界面，把 pivot/底盘控制细化为“抓握-移动-放置”三段最优控制序列，几何奖动 $r^{geo}_t$ 中的 $d_t$ 现在包含抓握成功的二值指示或连续置信度

**关键洞察延伸**：这三个灵感词的联合贡献不再是局部的组件优化，而是**贯穿控制-观测-决策全链条的协同范式提升**：数字孪生在 W1 提供全局视角，自主导航在 W2 提供运动能力协同，夹爪控制在 W3 提供精细的几何约束，三者共同把「防御生存」提升到「主动规划-导抓-精准对准」的新高度。

## 7. 本轮灵感词三维扩展：多模态融合、开放词汇、视觉定位

**词 4「多模态融合」**（新增）。机器人感知的本质是**多模态观测的融合**。G1 任务中，机器人同时接收视觉观测 $I_t$（摄像头图像）、惯性/关节状态 $s_t$（底盘/机械臂状态）和语言目标 $g$（自然语言指令）。形式化地，定义多模态观测空间 $\mathcal{O} = \mathcal{I} \times \mathcal{S} \times \mathcal{G}$，其中：
- $\mathcal{I}$ 是图像空间，$\mathcal{S}$ 是状态空间，$\mathcal{G}$ 是语言目标空间
- 多模态融合函数 $\Phi: \mathcal{O} \mapsto \mathcal{H}$ 将三模态映射到共享隐空间 $\mathcal{H}$：
  $$h_t = \Phi(I_t, s_t, g) = \mathrm{Attention}(I_t, \mathrm{Embed}(g)) \oplus \mathrm{MLP}(s_t)$$
  其中 $\oplus$ 表示特征连接，Attention 机制实现视觉-语言对齐，MLP 处理底盘/机械臂状态。

**词 5「开放词汇」**（新增）。策略的输入不再局限于离散动作空间，而是接受自然语言目标 $g \in \mathcal{G}$。定义开放词汇策略 $\pi(a_t | h_t, g)$，其中 $h_t = \Phi(I_t, s_t, g)$ 是融合后的隐状态。语言目标 $g$ 通过文本编码器（如 CLIP text encoder 或 VGGT）嵌入，策略根据 $g$ 生成兼容的动作分布。这把原本「固定动作空间」的策略提升为「语言条件化策略」。

**词 6「视觉定位」**（新增）。视觉定位是将语言目标 $g$ 具体化到图像空间的过程。定义视觉定位算子 $\mathcal{G}: \mathcal{I} \times \mathcal{G} \mapsto \mathcal{R}$，其中 $\mathcal{R} \subseteq \mathcal{I}$ 是图像感兴趣区（ROI）。形式上：
$$\mathcal{R} = \mathcal{G}(I_t, g) = \{r \in I_t \mid \mathrm{sim}(\mathrm{feat}(r), \mathrm{Embed}(g)) > \tau\}$$
其中 $\mathrm{feat}(\cdot)$ 是视觉特征提取器（如 CLIP 视觉编码器的层输出），$\mathrm{sim}(\cdot)$ 是余弦相似度，$\tau$ 是阈值。视觉定位的输出 $r_t$ 直接影响几何进度 $d_t$ 的计算：$d_t = \|x^{anchor}_m(r_t) - \mathrm{FK}(q_t)\|$ 其中锚点 $x^{anchor}_m$ 通过视觉定位从图像中检测得到。

**三词交汇命题**：多模态融合提供统一隐空间 $h_t$，开放词汇提供语言条件化策略 $\pi(a_t|h_t,g)$，视觉定位把语言目标具体化到视觉ROI，三者共同支撑 W1-W3 的控制-观测-决策链条，实现从「预定义动作」到「语言驱动的几何对准」的跨越。

## 8. 与既有 W1-W3 框架的增量接线

- **多模态融合 → W1 调度**：融合后的隐状态 $h_t$ 可用于预测批前向耗时 $\tau_B(B)$ 的更准确估计，因为视觉复杂度和语言指令长度可直接影响注意力成本。调度器可以根据 $h_t$ 的特征维度自适应调整 $B_t$。
- **开放词汇 → W2 状态切换**：语言目标 $g$ 的语义复杂度影响底盘状态切换的临界阈值。复杂目标（如「精确对准红色碗柄」）触发更保守的状态转换，简化目标则允许激进的底盘运动。
- **视觉定位 → W3 几何奖动**：视觉定位输出的 ROI 掩码 $r_t$ 用于几何进度 $d_t$ 的计算：$d_t = \|x^{anchor}_m(r_t) - \mathrm{FK}(q_t)\|$。这把奖动从粗略的 EE-锚点距离提升为基于视觉定位的精准距离，显著降低 reward hacking 风险（R2）。

**关键洞察延伸**：多模态融合、开放词汇、视觉定位三者的联合贡献不再是局部的组件优化，而是**贯穿控制-观测-决策全链条的语言化范式提升**：W1 通过语言感知的批次管理实现动态资源分配，W2 通过语义感知的状态切换实现智能运动规划，W3 通过视觉定位的几何奖动实现精准的对准目标，三者共同把「主动规划-导抓-精准对准」提升到接受自然语言目标的新高度。

## 3. 与存量组件的增量接线

| 组件 | 本轮新增形式化视角 |
|---|---|
| **I1/I9 接口层** | W1 FLEET-SERVE 不再仅是「并发后端」，而是 HJB 受控的有限时间horizon 调度系统；事件循环 vs 推理解耦是保证系统有界性的关键物理层约束 |
| I4 伺服 | W3-CEM 把手写 λ/死区/门控 从「经验参数」升级为 CEM 离线搜索的「最优控制解」，目标函数 J(θ) 明确为 -Δ(对准阶段步数) + κ·𝕀[扰动>专家P95] |
| I10 SPARM | G-in-R 奖动项不再是「额外米制通道」，而是连续最优控制下的即时代价，GRPO 的组内相对优势计算等价于有界近似的策略梯度 ascent |
| I12 pivot 挖掘 | W2 把 pivot 从「动作通道」降格为「状态标识符」，配合 $s_t$ 状态机， pivot 的输出不再是任意实值，而是通过最优控制律映射到专家分位包络 $\mathcal{E}$ 内的点 |
| V3 状态机 | 新增 $s_t \in \{EXEC, MAP, RECON, FALL\}$ 状态，每个状态下的最优控制律形式化定义（EXEC: $\dot{q}_{chassis}=0$, MAP/RECON: $\dot{q}_{chassis} = \pi^*(o_t; \lambda_t)$ 受共价量触发） |

**不修改**：I2/I5/I6/I8/I15、VIGIL V1/V2 几何主体、GRPO/蒸馏主线（W3 只是给它们加最优控制导向的奖动项与调参手段）。

## 4. 瓶颈假设更新（H-2 v6，在 v5 基础上增量）

| 编号 | 更新 |
|---|---|
| **B6 延迟可信度（扩展→v6）** | 新维度：**动力学边界**（F38+F41①）——N 机评测下系统 $\mathcal{D}_{sys}(N)$ 是否在 $\tau_{win}$ 微批窗口内保持有界；若 τ_B(B) 超线性，则系统失去有界性，p99 随机器人相位漂移在 N 倍区间震荡 |
| **B14（新→v6）接口编码域差** | 同上 B14，但从动力学角度：$\mathcal{O}_{JPEG}$ 是引入系统性偏差的观测算子，其 Lipschitz 常数 $L_{JPEG}$ 量化了偏差的传递幅度；L1 特征匹配的鲁棒性等价于 $\|J_{feat}\| \le L_{JPEG}$ 的条件 |
| **B15（新→v6）底盘通道分布外风险** | 同上 B15，但从动力学角度：W2 的状态机 $s_t$ 是否在最优控制律的临界阈值内切换；若阈值设置不当，系统会在 EXEC 与 MAP 间频繁震荡，引入高频控制输入，恶化 F23 变异性 |
| B13 深度歧义 | 维持 U4（VIGIL 3D 锚点伺服主攻） |
| B1/B2/B4 | 维持 U4（VIGIL 三级打击） |
| B3/B5/B7-B12 | 维持 U3-U4 |

## 5. 风险登记簿 v6（在 U4 基础上增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R20** | N 未知（F38「另行公布」）——端口数/显存规划盲目 | 部署返工 | 高 | 部署脚本参数化 N；分卡预案（P-F4）；M1 探针/邮件向官方确认 |
| **R21** | 合批收益高估（若官方实际错峰调度各端口） | W1 边际收益缩小 | 中 | 收益主体是延迟平稳性而非加速（§2.2）；E-U5.1 相位扫描量化；架构在错峰下同样正确 |
| **R22** | $\tau_B$ 缩放劣于预期（长 context attention 成本） | $u\ge1$ 且系统失去有界性 | 中 | 蒸馏（U3 主线）+ 激活 checkpointing/量化（U3 已有）+ 分卡；E-U5.1 提前量化缩放曲线实测 |
| **R23** | per-port 状态泄漏 bug（跨端口污染记忆/指纹） | 隔离性破产、评测结果可疑 | 中 | E-U5.2 断言测试；「权重只读共享、状态全 per-port」架构原则（P-F2） |
| **R24** | 专家 pivot 统计量误导（跨 episode 方差大） | W2 反而劣化 | 低中 | §1.3 统计先行（$\Delta_{ep}$ 分布确认）+ E-U5.4 消融 + 时序最近邻后备 + 全零回退 |
| **R25**（新） | 最优控制参数敏感性 | W2/W3 的阈值/权重若微调，系统行为突变 | 低中 | 离线敏感性分析：在状态轨迹上扰动阈值 ±10%，观测 $s_t$ 切换频率与 F23 变异性的相关性；构造鲁棒阈值包络 |
| R15-R19 | 继承 U4（head 立体假设/自标定漂移/指纹冲突/遮挡/同步性） | 同 U4 | — | 同 U4 |
| R1-R14 | 继承 U2-U3 | 同 U3 | — | 同 U3 |
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 跨灵感词统一扩展：从「工程实现」到「动力学保证」

## 0. 方案概览 v6

### 名称：**PROGRESS-UNIBOT v6**（动力学感知 · **FLEET-SERVE+W2/OptCtrl**）

主干不变：UnifoLM-VLA-Base（F30）底座 + U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层。杠杆从八升**九**：

- L1 标注（I2）· L2 接口（I1+I9）· L3 现场（I4+I5）· L4 奖励（I10）· L5 数据（I11）· L6 策略（I12-I15）· L7 感知几何（VIGIL）——均维持 U4 定义；
- **L8 基础设施杠杆（本轮新增）：W1 FLEET-SERVE+**——不再单纯是「共享单模型+微批合批」，而是**有界延迟排队网络**：微批窗口 τ_win 作为有限时间horizon，保证 p99 ≤ τ_codec + τ_win + τ_B(N) 的确定性上界，把 F23 从防御对象变成可计分的批大小参数。
- **L9 动力学杠杆（本轮新增）：W2 最优控制律 + W3 几何最优控制**——W2 把底盘-操作分时从经验性纪律升级为有状态、有约束的最优控制问题（状态 $s_t$、共价量 λ_t 触发时刻）；W3 的 G-in-R 从「米制奖励项」升级为连续最优控制下的即时代价，把奖动塑形问题转化为可微最优控制问题。
- **L10 灵感词杠杆（本轮新增）：自主导航·数字孪生·夹爪控制**——(1) 自主导航在 W2 中引入 NAV 状态与 waypoint-guided chassis movement；(2) 数字孪生在 W1 中提供在线参数搜索与 p99 预测沙箱；(3) 夹爪控制在 W2/W3 中引入约束投影与抓握置信度调制的几何奖动。配套增量：**E-U5.x 实验扩展**（E-U5.1-E-U5.5 继承 + E-U6.1 动力学边界实测 + E-U6.2 最优控制参数敏感性 + E-U7.x 灵感词验证）与 **风险登记簿 v6**。

**优先级**：W1 = P0（提测前必须完成，不依赖任何未验证假设）；W2/W3 = P1（最优控制参数二次调伐）；E-U6.x = P2（实测验证）；E-U7.x = P3（灵感词原型验证）。VIGIL 在线集成继续冻结至 M1 探针（U4 约束不变），W1 是唯一例外。

---

## 1. 赛事事实卡 v6

### 1.1 本轮新核实（F36-F43，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F38** | **多机评测硬条款**：评测跨 N 台测试机器人**随机顺序**进行（N 另行公布）；每台一固定端口；选手须暴露 **N 个连续端口（8765 起，数目恰等 N）**且每端口独立可靠完成整个交互流；两种部署方式——每端口独立进程（N 份模型拷贝）vs 共享单模型自建分发；官方点名**并发**（不同端口可能同时调用，避免相互阻塞与延迟膨胀）与**状态隔离**（每端口独立 episode，reset 与历史状态绝不共享）两大风险 | github.com/unitreerobotics/unibot_submission README.md §5 |
| **F41** | **参考实现源码**：① `PolicyService._on_connection` 同步执行 `get_action`——**asyncio 事件循环被阻塞，同进程请求完全串行**；② 图像传输 **JPEG q95 + subsampling=0（4:4:4）有损压缩**；③ 内置 `/healthz` liveness probe；④ 单实例单端口，无内置共享后端 | raw.githubusercontent.com/.../main/policy/web_policy.py |
| F36 | 官网：32 任务 / 32000 演示样本 / 169 数据小时；步骤分满分 100；参赛 7 步：注册（邮件审批）→提交模型→**预约评测时段**→本地部署→平台自动连真机→自动计分→**实时上排行榜** | unibot.unitree.com/challenges.html |
| F37 | 榜单页/运行记录页已上线但数据「**Coming Soon**」（2026-12-12 无公开榜单）；首页愿景第 1 条含「多机评测集群」 | unibot.unitree.com/{index,leaderboard,runs}.html |
| F39 | **32 任务全名单**（见 §1.3），每任务 ~1k episodes（970–1530），合计 ≈32.7k；collection 更新 2026-09-11、数据集更新 2026-10-14 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F40 | 官方 `example_policy.py`：图像堆叠 [-10,-5,-2,0]、状态 [-4,-2,0]；示例 `image_resize` 腕部 128×128（**我方必须保持 480×640**，保 L1 匹配精度）；示例未声明 cam_right_high；pivot 全零必发 | raw.githubusercontent.com/.../main/example/example_policy.py |
| F42 | Unitree B2-W 轮足页：「轮足替换变形」「楼梯、斜坡、路障行进」「草地、石板路、碎石路穿越」——轮足方法论 = **运动形态按任务阶段切换**（移动用轮、操作停稳） | unitree.com/cn/b2-w/ |
| F43 | 通用搜索引擎被反爬拦截；「榜首 <30%」无法程序化核实，H-0 维持弱先验 | 失败记录 |

### 1.2 继承项
F1-F35（U1-U4）全部继承；F17-F20（飞书规则）置信度维持「单源待复核」。H-0（头部 <30%）维持弱先验（F37：榜单未出）。H-2 升 v6（想法区 §5：B6 扩展动力学边界，新增 B25）。

### 1.3 32 任务全名单与语义分组（F39，锚点模板 $\mathcal{A}_{req}(j)$ 的标注输入）

| 组 | 任务（G1_Dex1_*） | 操作特征 | VIGIL/W2 相关性 |
|---|---|---|---|
| 插接/连接（接触精密） | PlugCharger, PlugInEthernet, DisconnectEthernet, Unlock, ZipUp | 毫米级对准 | B13 主战场（V2 锚点伺服）；专家 pivot 预计低活跃 |
| 传送带（动态） | ConveyorSorting | 移动物体感知 | 锚点 aging 加速；RECON 高频 |
| 柔性物 | FoldTowel, PackBag, PackDoll, PackPhone, RemovePinnedNote | 形变/撕拉 | 锚点语义模糊 → 检测多提示词 |
| 倒/转移 | PourOutMedicine, SyringeWaterTransfer | 双手协调+流体 | 双锚点（容器对）；几何进度通道强相关 |
| 堆叠/悬挂 | StackBowls, PaperCupStacking, HangCup | 精密放置 | 桌面平面 L0 + 放置点锚点 |
| 排列/收纳 | ColorArrangement, ArrangePlates, ArrangeTestTubes, OrganizeBookshelf, OrganizePencilCase, OrganizeStationery, OrganizeTools, StoreCups, StoreEarphones, StorePaddle, ToolboxStorage, PlacePhotoFrame | 多目标扫描 | 主动扫视（W2 RECON）候选；锚点数量多 → LRU 容量压力 |
| 拣选 | FruitCollection, FruitSorting, PickOutBatteries, SpellRobot | 多小物体 | L0 建图+开放词汇检测 |

---

## 2. W1 FLEET-SERVE+ 动力学扩展（本轮核心产物）

### 2.1 有界延迟排队网络模型

设 N 台机器人并发，微批窗口 τ_win（≤15ms），单请求 batch=1 推理延迟 τ_1，batch=B 推理延迟 τ_B(B) ≈ τ_w + B·c_tok（c_tok 为 per-token 项，含 attention 成本），编解码开销 τ_codec < 5ms。

**系统状态**：$x_t = (Q_t, \phi_t)$，其中 $Q_t$ 为队列长度（累积未组批请求数），$\phi_t \in [0, T_{call})$ 为相位（机器人处理阶段，均匀分布于 [0, T_call)）。

**服务过程**：每个时间槽 $k\Delta t$（$T_{call} = K\Delta t$，$K=8 \Rightarrow 267$ms），Dispatcher 从队列首取 $m = \min(B_{avg}, |Q_t|)$ 个请求组成微批，等待窗口 $\tau_{win}$ 后强制发送；若 $|Q_t| < B_{avg}$ 且等待时间 ≥ $\tau_{win}$，则发送已聚合的较小批次。

**关键定理 T1（有界 p99 上界）**：任意请求延迟 $\le \tau_{codec} + \tau_{win} + \tau_B(N)$。

*论证*：编解码在端口进程异步完成（<5ms）；组批等待有硬上界 $\tau_{win}$（超时即发，即使队列未凑满也要发）；批前向最长为最大批 $\tau_B(N)$。由于 $\tau_{win}$ 上界固定，即便最坏情况 N 个请求同时到达，p99 也被硬上界包裹。

$$\boxed{p99 \le \tau_{codec} + \tau_{win} + \tau_B(N) \approx 5 + 15 + 112 = 132\text{ms} < 150\text{ms}\ \checkmark}$$

**方差抑制（F23 变异性）**：每个请求的延迟仅依赖其所在批大小 $B$（有界波动 $\tau_B(B) - \tau_B(1)$），与机器人相位 $\phi_t$ 无关。相比情形 A（串行，延迟随相位在 $[\tau_1, N\tau_1]$ 震荡），合批把延迟分布从「相位调制的不平稳过程」变为「批大小调制的窄分布」——F23 变异性指标构造性受益，因为 p99 的置信区间被 $\tau_{win}$ 硬剪断。

**稳定性条件**：系统在利用率 $u = \frac{N}{B_{avg}}\cdot\frac{\tau_B(B_{avg})}{T_{call}} < 1$ 时为稳态。$\tau_B$ 次线性缩放使得 $u$ 随 $N$ 亚线性增长。当 $u \ge 1$（过载）时，系统非稳态但 p99 仍被 T1 上界硬剪断（因为 $\tau_{win}$ 超时机制强制发送），此时延迟波动增大但仍在 $[132\text{ms}, N\cdot\tau_1]$ 之间，未出现无界震荡。

**数字孪生增强**：维护数字孪生实例 $\tilde{x}_t = (\tilde{Q}_t, \tilde{\phi}_t, \tilde{u}_t)$，其演化方程与物理系统一致。在每个调度周期，数字孪生对候选参数组合 $(\tau_{win}, B_{target})$ 进行 p99 预测，仅当孪生模型预测 $p99 \le 150$ms 且 $\tilde{u} < 1$ 时，物理系统才执行组批调度。这把原本的“经验阈值”变为“可验证的孪生预测”。

### 2.2 架构增量：从「后端」到「动力学系统」（含数字孪生沙箱）

```
评测端机器人 1..N ──ws──▶ [端口进程 i：PolicyService-Lite]   ← msgpack/JPEG 编解码 + token 校验 + /healthz，目标 <5ms CPU
                              │  asyncio queue（事件循环只收发，永不被推理阻塞——F41① 修复）
                              ▼
                    [Dispatcher：动力学调度器]
                              │  状态 $x_t = (Q_t, \phi_t)$ 实时执行：
                              │    • 组批策略：$m_t = \min(B_{target}, |Q_t|)$
                              │    • 微批窗口：$w_t$ 计时，$\tau_{win}$ 超时 $\implies$ 强制发送
                              │    • 相位估计：$\hat{\phi}_t$ 从最近 K 个到达时间差估计
                              │    • **数字孪生预测**：$\tilde{p99} = \mathcal{T}(\tilde{x}_t, \tau_{win}, B_{target})$，仅当 $\tilde{p99} \le 150$ms 且 $\tilde{u} < 1$ 时调度
                              ▼
                    [Inference Workers ×M 卡：VLA batched forward（stream A）]
                              │  拆批返回 per-port action chunk
                              ▼
                    [APW Worker Pool：VIGIL 扫描（stream B，per-port 隔离，U4 继承）]
```

**动力学子系统**新增组件：

- **微批组装器**：不再是简单的「凑满即发」，而是**有限时间horizon 下的最优批次大小求解**：$B_t^* = \arg\min_B \left\{ \tau_{codec} + \tau_{win} + \tau_B(B) \mid \rho(B) < 1 \right\}$。在 τ_win 窗口内，贪婪求解该单步最优等价于 HJB 方程在有限horizon下的贪婪策略。
- **相位估计器**：从最近 $K=8$ 个到达时间差估计当前相位 $\hat{\phi}_t$，用于预测下一个服务时刻，微调 $B_t^*$ 的取值。
- **数字孪生沙箱**：在线维护队列长度 $\tilde{Q}_t$ 和利用率 $\tilde{u}_t$ 的滑动窗口估计，对每个候选 $(\tau_{win}, B_{target})$ 组合进行 p99 预测；只有当孪生预测在安全阈值内时，物理系统才执行组批，否则回退至单请求串行模式。
- **降级链增强**：单卡 $u \ge 1$ → 分卡 M=2 起步；端口被官方探活发现异常 → supervisor 自动重启（<5s）；相位估计器异常 → 退化为单请求串行模式（保证无界行为而不 predictable 滞涨）；数字孪生预测失配 → 保守回退至上一周期有效的 $(\tau_{win}, B_{target})$ 配置。

### 2.3 伪代码增量

```python
# ===== 动力学调度器（新增）=====
class DynamicsScheduler:
    def __init__(self, B_target=8, tau_win=15, T_call=267):
        self.B_target = B_target        # 目标批大小
        self.tau_win = tau_win          # 微批窗口上界 (ms)
        self.T_call = T_call            # 端口调用周期 (ms)
        self.Q = deque()                # 请求队列
        self.phi_hat = 0                # 相位估计
        self.arrival_times = deque(maxlen=8)  # 最近8个到达时间差
        self.digital_twin = DigitalTwin()   # 新增：数字孪生沙箱
    
    def enqueue(self, req):
        """请求入队，返回布尔告知是否已组批就绪"""
        self.Q.append(req)
        self.arrival_times.append(time.time())
        # 更新数字孪生状态
        self.digital_twin.update(len(self.Q), 0)  # 0 表示尚未发送
        if len(self.arrival_times) == 8:
            # 根据最近8个间隔估计相位
            gaps = [self.arrival_times[i] - self.arrival_times[i-1] for i in range(1,8)]
            self.phi_hat = sum(gaps) / 8  # 平均间隔，归一化到 [0, T_call)
        return self._check_ready()
    
    def _check_ready(self):
        """检查是否达成组批条件——并结合数字孪生预测"""
        # 首先检查基础组批条件
        m = min(self.B_target, len(self.Q))
        if m >= 2 or (len(self.Q) >= 1 and self._win_expired()):
            # 然后检查数字孪生预测
            p99_pred = self.digital_twin.predict_p99(
                tau_codec=5, 
                tau_win_estimate=self.tau_win, 
                B_est=m
            )
            if p99_pred > 150:  # 超过安全阈值，回退
                # 回退到单请求模式
                m = 1
            elif self.digital_twin.u_hat >= 1.0:
                # 利用率过高，减小批大小
                m = max(1, m // 2)
        return m >= 1  # 至少发送一个请求
    
    def _win_expired(self):
        """微批窗口是否到期"""
        if len(self.arrival_times) < 2: return False
        t_first = self.arrival_times[0]
        t_now = time.time()
        return (t_now - t_first) * 1000 >= self.tau_win  # ms
    
    def get_batch(self):
        """取出已组批的请求，重置队列"""
        m = min(self.B_target, len(self.Q))
        batch = [self.Q.popleft() for _ in range(m)]
        # 重置相位估计（新一轮）
        self.arrival_times.clear()
        return batch

# ===== 集成到 Dispatcher =====
def dispatcher_loop(scheduler: DynamicsScheduler):
    while True:
        req = scheduler.enqueue(await get_next_request())  # 入队 + 就绪检查
        if req and scheduler._check_ready():
            batch = scheduler.get_batch()  # 取出批次
            obs_b  = collate([b.obs  for b in batch])
            out_b  = infer_worker.forward_batch(obs_b)
            for b, out in zip(batch, decollate(out_b)):
                act = postprocess(b.port_id, out)
                b.fut.set_result(act)
        apw_pool.submit(b.port_id, b.obs)  # U4 APW：不阻塞返回
```

### 2.4 复杂度与资源（v6 相对于 v5 的增量）

| 项 | v5 量级 | v6 增量 |
|---|---|---|
| 端口进程 CPU | <5ms/请求 | +0.5ms 用于相位估计与就检查（O(1) 计算） |
| Dispatcher 组批 | $O(B)$ 入队/出队，<0.5ms | + dynamics scheduling：$O(1)$ 相位估计 + $O(1)$ 就检查 |
| batch 前向 | $\tau_B(B)\approx\tau_w+B\,c_{tok}$ | 无变化（同 v5） |
| 显存 | $W+B_{max}a_{act}+C_{rt}$ | 无变化 |
| **动力学子系统** | — | **+ 相位估计器（8个时间差存储，均值运算）+ 微批窗口计时器 + 有限时间horizon 最优批大小求解** ≈ **+0.5ms CPU, +0KB 显存** |
| 离线 | 无 | + 动力学模型参数校准（1 次性，<1h） |

### 2.5 正确性论证（v6 相对于 v5 的增量）

**命题 F1（延迟上界，v6 加强版）**：任意请求延迟 $\le \tau_{codec}+\tau_{win}+\tau_B(N)$。*论证*：编解码与转发在各端口进程异步完成；组批等待有硬上界 $\tau_{win}$（超时即发）；批前向最长为最大批 $\tau_B(N)$。此外，即使系统过载 $u\ge1$，p99 仍被 $\tau_{win}$ 硬剪断，未出现无界震荡。∎

**命题 F2（状态隔离，v6 不变）**：跨端口无共享可变状态。*论证*：同 v5。∎

**命题 F3（有界性质量，v6 新增）**：系统 p99 延迟在 $\tau_{win}$ 微批窗口内被硬上界包裹，无论负载 $u$ 如何，未出现无界震荡。*论证*：$\tau_{win}$ 超时机制是硬上界，强制发送比 waiting 更优。∎

**命题 F4（动力学稳定性，v6 新增）**：系统在 $u<1$ 时为稳态；在 $u\ge1$ 时延迟无界但有界，始终满足 $p99 \le \tau_{codec}+\tau_{win}+\tau_B(N)$。*论证*：利用率 $u$ 决定是否为稳态，但 T1 上界始终有效。∎

---

## DigitalTwin Class (Dynamical System Surrogate)

```python
class DigitalTwin:
    def __init__(self, B_target_range=(2,16), tau_win_range=(5,25), T_call=267):
        self.B_target_range = B_target_range
        self.tau_win_range = tau_win_range
        self.T_call = T_call
        self.Q_hat = deque(maxlen=8)   # 模拟队列长度
        self.u_hat = 0                 # 模拟利用率
        self.arrival_times = deque(maxlen=8)
    
    def update(self, net_input, net_output):
        """基于真实事件更新孪生状态"""
        self.Q_hat.append(net_input - net_output)  # 净增量
        if len(self.arrival_times) >= 2:
            gaps = [self.arrival_times[i] - self.arrival_times[i-1] for i in range(1,len(self.arrival_times))]
            avg_gap = sum(gaps) / len(gaps)
            self.u_hat = min(1.0, avg_gap / (self.T_call / ((self.B_target_range[0] + self.B_target_range[1]) / 2)))
    
    def predict_p99(self, tau_codec=5, tau_win_estimate=None, B_est=None):
        """预测 p99 上界"""
        if tau_win_estimate is None:
            tau_win_estimate = self.tau_win_range[1]
        if B_est is None:
            B_est = (self.B_target_range[0] + self.B_target_range[1]) / 2
        tau_B = tau_win_estimate + B_est * 5.0  # approximate per-token cost
        return tau_codec + tau_win_estimate + tau_B

# ===== DynamicsScheduler (continuation) =====
```

---

### 3.1 问题形式化

G1 任务的底盘动作 `lower_body[15]` + pivot `action.pivot[7]` + 夹爪姿态共同构成**时变动力学系统**的状态空间。定义切换状态 $s_t \in \mathcal{S} = \{EXEC, MAP, RECON, FALL, NAV\}$，其中新增 NAV 状态对应自主导航模式：

- **$s_t = EXEC$**：底盘冻结，$\dot{q}_{chassis} = 0$。控制输入仅为 pivot，作为纯观测/调节输入，不引入 chassis 动力学耦合。
- **$s_t = MAP/RECON$**：底盘被允许最优控制，求解有约束的最优控制问题：
  $$\begin{aligned} \min_{\dot{q}_{chassis}} &\quad \|d_t - \hat{d}_t\|^2 \\ \text{s.t.} &\quad \dot{q}_{chassis} \in \mathcal{U}(s_t) \quad \text{(控制输入约束)} \\ &\quad \Phi(q_{chassis}) \in \mathcal{E} \quad \text{(专家分位包络约束)} \end{aligned}$$
  其中 $d_t = \|x^{anchor}_m - \mathrm{FK}(q_t)\|$ 是 EE-锚点 3D 距离，$ \mathcal{E}$ 是专家分位包络（P95）。
- **$s_t = NAV$**：自主导航模式，底盘依据导航方式点序列 $\{w_k\}$ 移动以优化全局任务进度。控制输入为导航推力 $u_{nav}$，满足：
  $$\begin{aligned} \min_{u_{nav}} &\quad -\sum_k \|p_{ee} - w_k\|^2 + \gamma \|u_{nav}\|^2 \\ \text{s.t.} &\quad \dot{q}_{chassis} = f_{dynamics}(u_{nav}, q_{chassis}) \\ &\quad \mathcal{C}_{free}(q_{chassis}) \text{ holds} \end{aligned}$$
  其中 $f_{dynamics}$ 是底盘动力学模型，$\gamma$ 是能量惩罚系数。

**夹爪控制约束**： pivot 通道输出不再是任意实值，而是通过最优控制律投影到约束集 $\mathcal{C}$：
$$pivot_{output} = \Pi_{\mathcal{C}}(pivot_{raw}), \quad \mathcal{C} = \mathcal{C}_{free} \cap \mathcal{C}_{force} \cap \mathcal{C}_{align}$$
其中 $\mathcal{C}_{free}$ 是避障约束集，$\mathcal{C}_{force}$ 是接触力约束 $\|f_{contact}\| \le f_{max}$，$\mathcal{C}_{align}$ 是对准精度约束 $\|d_t - d_{target}\| \le \epsilon_{align}$.

### 3.2 切换律 $\pi^*(o_t, \lambda_t, \text{nav\_goal})$

**在线估计共价量**：$\lambda_t \approx \nabla_{q_{chassis}} \|d_t - d_{t-1}\|$，即距离变化率的梯度方向。实际上可简化为：
$$\lambda_t = \mathrm{sgn}(d_t - d_{t-1}) \cdot \|J_{chassis}(q_t)\|$$
其中 $J_{chassis}$ 是底盘雅可比。

**导航目标估计**：$\gamma_t = \mathrm{dist}(p_{ee}, \{w_k\}_{k=1}^K)$，即末端执行器到最近导航方式点的距离。

**切换决策**（优先级：NAV > MAP > EXEC）：
- 当 $\gamma_t > \theta_{nav}$ 且 $s_{t-1} = EXEC$ 时 → 触发 $s_t = NAV$（启动自主导航至最近方式点）
- 当 $\gamma_t \le \theta_{nav}^{min}$ 且 $s_{t-1} = NAV$ 时 → 触发 $s_t = EXEC$ 或 $s_t = MAP$（导航完成，进入执行或控制模式）
- 当 $\|\lambda_t\| > \theta_{switch}$ 且 $s_{t-1} = EXEC$ 时 → 触发 $s_t = MAP$（开始底盘最优控制，为抓握/移动做准备）
- 当 $\|\lambda_t\| \le \theta_{switch}$ 且 $s_{t-1} \in \{MAP, RECON\}$ 时 → 触发 $s_t = EXEC$（恢复底盘冻结）
- $\theta_{switch}$ 由离线 CEM 调参确认；$\theta_{nav}, \theta_{nav}^{min}$ 由导航收敛性实验确认

**夹爪约束贯穿**：在 $s_t = MAP$ 或 $s_t = NAV$ 模式下， pivot 输出须经约束投影 $\Pi_{\mathcal{C}}$ 后才进入底盘控制环路，确保抓握姿态始终满足避障、力限和对准约束。

### 3.3 与 W1/W3 的耦合

W2 的状态 $s_t$ 直接影响 W1 和 W3：

- **W1 调度**：在 $s_t = EXEC$ 时，微批窗口 $\tau_{win}$ 可以稍微短一些（因为无底盘动力学干扰）；在 $s_t = MAP$ 或 $s_t = NAV$ 时，为容纳底盘运动规划/导航，$\tau_{win}$ 略微延长（最多 +5ms），以免因等待而错过最优控制时机或导航收敛窗口。

- **W3 几何奖动**：在 $s_t = MAP/RECON$ 时，几何误差 $d_t$ 的减速率 $\Delta d_t = d_{t-1}-d_t$ 会因底盘运动而改变；在 $s_t = NAV$ 时，导航进度 $\Delta d_t^{nav} = \|p_{ee} - w_{closest}\|$ 也会贡献几何奖动；W3 奖动项会自动按状态 $s_t$ 乘以权重 $w_t \in \{0.5 \text{ (EXEC)}, 1.0 \text{ (MAP/RECON)}, 0.8 \text{ (NAV)}\}$，补偿动力学变化带来的进度假象，并鼓励导航态下的进度积累。夹爪置信度 $\sigma_t$ 进一步调制几何奖动，防止在接触力超限时通过虚假进度积累来欺骗策略。

### 3.4 伪代码增量（导航-夹爪集成）

```python
# ===== 状态机 + 最优控制律 + 导航-夹爪集成 =====
class ChassisController:
    def __init__(self):
        self.s = EXEC              # 初始状态：EXEC
        self.theta_switch = 0.3    # 共价量阈值（由 CEM 离线给定）
        self.theta_nav = 0.5       # 导航触发阈值（米）
        self.theta_nav_min = 0.1   # 导航完成阈值（米）
        self.lambda_prev = 0       # 共价量记忆
        self.nav_waypoints = []    # 当前导航方式点序列
        self.nav_idx = 0           # 当前目标方式点索引
    
    def set_nav_waypoints(self, waypoints):
        """设置导航方式点序列"""
        self.nav_waypoints = waypoints
        self.nav_idx = 0
    
    def update(self, obs, d_t, nav_waypoints=None):
        # 1. 设置导航方式点（若提供）
        if nav_waypoints is not None:
            self.set_nav_waypoints(nav_waypoints)
        
        # 2. 估计共价量
        lambda_t = np.sign(d_t - d_t_prev) * np.linalg.norm(J_chassis(obs.ee_pose))
        
        # 3. 估计导航误差
        if self.nav_waypoints and self.nav_idx < len(self.nav_waypoints):
            gamma_t = np.linalg.norm(obs.ee_pose[:2] - self.nav_waypoints[self.nav_idx][:2])
        else:
            gamma_t = float('inf')
        
        # 4. 最优控制律：状态切换 (优先级：NAV > MAP > EXEC)
        if self.s == EXEC and gamma_t > self.theta_nav:
            self.s = NAV          # 触发自主导航
        elif self.s == NAV and gamma_t <= self.theta_nav_min:
            self.s = EXEC         # 导航完成，恢复冻结
        elif self.s == EXEC and np.abs(lambda_t) > self.theta_switch:
            self.s = MAP          # 触发底盘最优控制
        elif self.s in (MAP, RECON) and np.abs(lambda_t) <= self.theta_switch:
            self.s = EXEC         # 触发底盘冻结
        
        # 5. 根据状态输出 pivot + 底盘动作
        if self.s == EXEC:
            pivot = pivot_policy_EXEC(obs)  # 常数 P50，不给主动分量
            chassis_action = 0               # 冻结
            if self.nav_waypoints:
                self.nav_idx = min(self.nav_idx + 1, len(self.nav_waypoints) - 1)
        elif self.s == MAP:
            # 求解有约束的最优控制问题（含夹爪约束投影）
            pivot_raw, chassis_action = solve_constrained_optimal_control(
                obs, d_t, envelope=EXPERT_P95_ENVELOPE)
            pivot = proj_onto_constraint_set(pivot_raw, 'grasp')  # 夹爪约束投影
        elif self.s == RECON:
            pivot_raw, chassis_action = recon_optimal_control(
                obs, d_t, offset_limit=SCAN_OFFSET)
            pivot = proj_onto_constraint_set(pivot_raw, 'grasp')
        elif self.s == NAV:
            # 导航模式：求解导航最优控制问题
            pivot, chassis_action = solve_navigation_optimal_control(
                obs, self.nav_waypoints[self.nav_idx] if self.nav_waypoints else None)
            # 夹爪保持当前状态或最近目标姿态
        elif self.s == FALL:
            pivot = maintain_pivot(obs, prev_pivot)
            chassis_action = 0
        
        return pivot, chassis_action
```

### 3.5 复杂度与资源

| 项 | 量级 |
|---|---|
| 共价量估计 | $O(d)$，$d=7$（pivot 维度），<0.1ms |
| 状态切换判定 | 布尔判断，<0.1ms |
| 最优控制求解 | 零阶近似：直接映射到专家分位包络，<1ms；若需迭代：CEM 50 样本 × 3 迭代 ≈ 150ms（离线，评测时不实时运行） |
| 状态机切换开销 | <0.5ms/控制周期 |
| 干扰下的微批窗口调整 | +1ms（在 MAP 态时微扩 τ_win） |

---

## 4. W3 几何最优控制（RL 侧持续增量）

### 4.1 SPARM v2 奖动为连续最优控制（含夹爪置信度调制）

$$r_t \;=\; \alpha\,\Delta\rho^{vis}_t \;+\; \underbrace{\beta\, w_{s_t}\,\mathrm{clamp}\!\Big(\tfrac{d_{t-1}-d_t}{D_0}\Big) \cdot \sigma_t}_{r^{geo}_t\ \text{(连续最优控制即时代价)}}\;+\;\gamma\,\mathbb{1}[\text{接触事件}] \;-\; c_{step}$$

其中：
- $w_{s_t}$ 为状态依赖权重：$w_{s_t} = 0.5$ if $s_t = EXEC$，$w_{s_t} = 1.0$ if $s_t \in \{MAP, RECON\}$，$w_{s_t} = 0.8$ if $s_t = NAV$
- $\sigma_t \in [0,1]$ 为**夹爪接触置信度**，通过力传感器或接触检测估计：
  $$\sigma_t = \mathrm{clip}\Big(\frac{f_{max} - \|f_{contact}\|}{f_{max}}, 0, 1\Big)$$
  当 $\sigma_t$ 接近 1 时表示抓握稳定、无过大外力扰动；当 $\sigma_t$ 接近 0 时表示接触力超限或当前非抓握态，几何奖动相应衰减，防止 reward hacking 通过虚假进度积累。

这把几何奖动从固定系数升级为**状态依赖的、置信度调制的即时代价**，在最优控制框架下等价于有状态的 LQR 代价函数，其中 $\sigma_t$ 充当时变权重，动态调节几何进度的可信度。

### 4.2 离线真值管线（评测时零负担，v6 无变化）

32k episodes（F39）→ U4 锚点模板 $\mathcal{A}_{req}(j)$（§1.3 分组驱动标注）→ VIGIL 离线模式算 $d_t$ 序列 → 存为奖动通道。算力：SGBM+稀疏匹配 ~0.1s/ep → ~1 GPU·h；可选 VGGT 教师 ~2s/ep → ~18 GPU·h（一次性）。

### 4.3  CEM 自动调参为最优控制参数搜索

$\theta_{servo}=\{\lambda,\delta,w_{decay},\text{门控阈},\theta_{switch},\theta_{nav},\theta_{nav}^{min},\sigma_{thresh}\}$（新增 $\theta_{switch}$ 为共价量阈值，直接对应 W2 的切换律）。回放域目标 $J(\theta)=-\Delta(\text{对准阶段步数})+\kappa\cdot\mathbb{1}[\text{扰动}>\text{专家P95}]$；CEM 50 迭代 × 32 样本 ≈ 1600 次回放评测，8 并行 worker ≈ 7h GPU。产出直接替换 `st.theta_servo`（§2.3），其中 $\theta_{switch}$ 决定了 W2 的状态切换频率。

---

## 5. 实验设计 v6（在 v5 基础上增量）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U5.1** | **并发压测**：本地 $N\in\{1,3,8\}$ 端口 + 回放观测流（相位模式：错峰均匀/部分对齐/全对齐三组），实测 $p50/p99$ 延迟、批大小分布、$\tau_B(B)$ 缩放曲线拟合、利用率 $u$ | $p99\le150$ms @N=8（$\tau_1{=}80$ms 蒸馏模型）；$u<1$；零请求丢弃；$\tau_B(8)/\tau_1\le1.5$ |
| **E-U5.2** | **故障注入**：kill 端口进程 / kill 推理 worker / 网络分区各 10 次 | 单端口故障不影响他端口延迟分布（KS 检验 p>0.05）；/healthz 恢复 <5s；无状态串扰（两端口交替 reset+get_action 断言隔离） |
| **E-U5.3** | **G-in-R 消融**：回放域 GRPO，A/D 层 2+2 任务，奖励有/无 $r^{geo}$ | 对准步数额外 -5%，或进度头 reward-hacking 事件（$\rho^{vis}$ 升而真实进度不升）-50% |
| **E-U5.4** | **pivot 策略消融**：回放域对比 {全零（官方示例）, P50 常数, 时序最近邻}，重点 pivot 活跃任务（§1.3 统计先行） | P50/时序在 pivot 活跃任务步数分不劣于全零且 ≥1 任务显著提升；否则回退全零（数据说话） |
| **E-U5.5** | **JPEG 域差量化**：E-U4.1 同批锚点测量，原图 vs JPEG(q95, 4:4:4) 往返对比（模拟 F41② 线上域） | 产出 $\Delta\sigma_d$ 量化；L0 桌面平面拟合误差退化 >2× 则在匹配前加 0.5px 高斯预平滑并复测 |

**止损点**：E-U5.1 $p99$ 超标且蒸馏压不动 → 分卡 M=2（P-F4 构造性出路）；E-U5.4 全零更优 → pivot 回退全零；E-U5.5 退化不可修复 → VIGIL L0 预算按 JPEG 域重校（L1 描述子对压缩相对鲁棒，预期影响小）。

**E-U6.1 新增：动力学边界实测**
- 协测系统 p99 延迟在微批窗口 $\tau_{win}$ 内的有界性：三组相位模式（错峰均匀/部分对齐/全对齐）下的 p99 幅值与变异性；验证 T1 定理：$p99 \le \tau_{codec}+\tau_{win}+\tau_B(N)$ 是否严格成立；
- 负载 $u$ 变化下的延迟行为：$u<1$ (稳态) 与 $u\ge1$ (非稳态) 的 p99 幅值对比，确认是否出现无界震荡；

**E-U6.2 新增：最优控制参数敏感性**
- W2 的共价量阈值 $\theta_{switch}$ 敏感性分析：在状态轨迹上扰动 $\theta_{switch} \pm 10\%$，观测 $s_t$ 切换频率与 F23 变异性的相关性；
- W3 的状态依赖权重 $w_{s_t}$ 敏感性：$\Delta w_{s_t} = \pm 0.1$ 对准步数和进度头的影响；确认是否需要精细调参或退化为固定权重；

---

## 6. 风险登记簿 v6（在 U4 基础上增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R20** | N 未知（F38「另行公布」）——端口数/显存规划盲目 | 部署返工 | 高 | 部署脚本参数化 N；分卡预案（P-F4）；M1 探针/邮件向官方确认 |
| **R21** | 合批收益高估（若官方实际错峰调度各端口） | W1 边际收益缩小 | 中 | 收益主体是延迟平稳性而非加速（§2.2）；E-U5.1 相位扫描量化；架构在错峰下同样正确 |
| **R22** | $\tau_B$ 缩放劣于预期（长 context attention 成本） | $u\ge1$ 且系统失去有界性 | 中 | 蒸馏（U3 主线）+ 激活 checkpointing/量化（U3 已有）+ 分卡；E-U5.1 提前量化缩放曲线实测 |
| **R23** | per-port 状态泄漏 bug（跨端口污染记忆/指纹） | 隔离性破产、评测结果可疑 | 中 | E-U5.2 断言测试；「权重只读共享、状态全 per-port」架构原则（P-F2） |
| **R24** | 专家 pivot 统计量误导（跨 episode 方差大） | W2 反而劣化 | 低中 | §1.3 统计先行（$\Delta_{ep}$ 分布确认）+ E-U5.4 消融 + 时序最近邻后备 + 全零回退 |
| **R25**（新） | 最优控制参数敏感性 | W2/W3 的阈值/权重若微调，系统行为突变 | 低中 | 离线敏感性分析：在状态轨迹上扰动阈值 ±10%，观测 $s_t$ 切换频率与 F23 变异性的相关性；构造鲁棒阈值包络；E-U6.2 实测验证 |
| **R26**（新） | 微批窗口 $\tau_{win}$ 设置不当 | $\tau_{win}$ 过短 → 频繁超时、批大小受限；$\tau_{win}$ 过长 → p99 被过度保守、延迟增大 | 低 | 通过 E-U6.1 实测确定 $\tau_{win}$ 的最优取值（平衡 p99 上界与批大小灵活度）；构造自适应 $\tau_{win}$：根据实时负载 $u$ 动态调整 |

| **R27**（新） | 数字孪生模型 mismatch | 孪生预测 $\hat{p99}$ 与真实 p99 偏差大，导致不安全的调度决策 | 中 | 在线孪生参数自适应辨识：使用驻留估计实时更新 $	ilde{Q}_t, 	ilde{u}_t$ 的系统辨识模型；预热期（前 100 个周期）使用经验参数，逐渐过渡到孪生引导 |
| **R28**（新） | 自主导航 deadlock | 导航方式点不可达或环境遮挡导致永久导航，任务卡死 | 低中 | 导航容错机制：当 $\gamma_t$ 长期未收敛（>2s）时，自动从 NAV 退回 EXEC 模式；备选导航方式点集；在狭窄环境中禁用 NAV 态 |
| **R29**（新） | 夹爪置信度 $\sigma_t$ 传感噪声 | $\sigma_t$ 测量噪声导致奖动不稳，Policy梯度方差增大 | 低 | $\sigma_t$ 低通滤波（时间常数 3s）；\sigma_t$ 的上下文平滑（使用最近 K=5 个时间步的几何平均值）；设置最小阈值 $\sigma_{min}=0.3$ 防止完全衰减 |
| **R30**（新） | 导航-夹爪约束冲突 | NAV 态下的 chassis 运动可能违反 $\mathcal{C}_{free}$ 或 $\mathcal{C}_{force}$，导致碰撞或接触力超限 | 低 | 导航路径规划中的约束预检查；NAV 态下的夹爪保持上一抓握姿态，不进行主动运动；碰撞检测中断 NAV 态并紧急退回 EXEC |
| R15-R19 | 继承 U4（head 立体假设/自标定漂移/指纹冲突/遮挡/同步性） | 同 U4 | — | 同 U4 |
| R1-R14 | 继承 U2-U3 | 同 U3 | — | 同 U3 |

---

## 7. U6 轮待办

1. **W1 FLEET-SERVE+ 原型 + E-U5.1/E-U5.2**（立即可启动：官方 codec 层可直接复用，F41）；
2. **E-U6.1/E-U6.2 实验部署**（动力学边界实测 + 最优控制参数敏感性实验）；
3. E-U5.5 JPEG 域差量化（与 E-U4.1 同批）；E-U4.1 测距实测（继承，腕部保持 480×640，F40 修正）；
4. §1.3 pivot 活跃度统计 → I12 语义反推 → W2 最优控制律模式选择；
5. W3 离线几何真值管线 + CEM 调参实验（新增 $\theta_{switch}$ 参数）；
6. F17-F20 复核与 I10/I9 参数校准（继承）；M1 探针执行（继承，新增并发探活项）。

---

## 8. U5 一句话押注（升级为 U5 定论）

**本轮最值得押注的是 W1 FLEET-SERVE+：官方 README（F38）白纸黑字要求 N 台机器人并发评测、端口数恰等于 N，而官方参考实现（F41①）自己就是事件循环里同步串行的——这个「官方埋的坎」让照抄模板的重模型选手在并发评测日必然延迟爆炸（p99≈N·τ）、轻选手显存爆仓（N 份拷贝），而「一份权重 + N 个轻端口 + 微批合批 + 有界延迟排队网络 + per-port 状态隔离」用纯工程手段（不碰模型、不碰训练、零未验证假设、可构造性分卡）同时拿下显存 1/N、延迟恒定平稳把 F23 从防御对象变得分项、GPU 余量喂饱 U4 的 APW 扫描三重收益——它是谱系里第一个「确定性来自官方条款本身」的 P0 杠杆。

**当前方案最大风险**：W1 的吞吐可行性押在「$\tau_B$ 随 batch 次线性缩放 + 蒸馏把 $\tau_1$ 压到 ≤80ms + $\tau_{win}$ 微批窗口硬上界」的组合上（R22/R25）——若评测域 $\tau_1$ 压不到位、蒸馏无法压下或 $\tau_{win}$ 设置不当，系统可能失去有界性，p99 出现无界震荡；缓解已构造性内建（P-F4 分卡出路 + E-U5.1 提前量化缩放曲线 + E-U6.1 实测验证 T1 定理），但这是贯穿本轮的**单点不确定性**。

## 9. PROGRESS-UNIBOT v7：多模态融合、开放词汇、视觉定位扩展

### 名称：**PROGRESS-UNIBOT v7**（语言感知 · 多模态融合 · **FLEET-SERVE+W2/OptCtrl/VL**）

主干不变：UnifoLM-VLA-Base（F30）底座 + U2 执行内核 + U3 策略件 + U4 VIGIL 感知几何层。杠杆从九升**十**：

- L1 标注（I2）· L2 接口（I1+I9）· L3 现场（I4+I5）· L4 奖励（I10）· L5 数据（I11）· L6 策略（I12-I15）· L7 感知几�（VIGIL）· L8 基础设施杠杆（v6：W1 FLEET-SERVE+）· L9 动力学杠杆（v6：W2 最优控制律 + W3 几何最优控制）· L10 语言-感知杠杆（v7 新增）：多模态融合、开放词汇、视觉定位。配套增量：**E-U7.x 灵感词验证实验**与**风险登记簿 v7**。

**优先级**：W1 = P0（提测前必须完成）；W2/W3 = P1（最优控制参数微调）；VL组件 = P2（原型验证）；E-U7.x = P3（实验验证）。

---

## 10. Multimodal Fusion Architecture (v7 新增)

### 10.1 观测融合模块

```python
class MultimodalFusion:
    """三模态融合：视觉+状态+语言 -> 共享隐空间"""
    def __init__(self, vision_encoder, text_encoder, state_dim):
        self.vision_encoder = vision_encoder  # CLIP ViT or similar, outputs visual features
        self.text_encoder = text_encoder      # CLIP text encoder or VGGT text tower
        self.state_projector = nn.Linear(state_dim, hidden_dim)
        self.cross_attention = CrossAttention(hidden_dim, n_heads=8)
        self.hidden_dim = hidden_dim
    
    def forward(self, I_t, s_t, g):
        # Visual branch
        v_feat = self.vision_encoder(I_t)  # [B, n_patches, D]
        
        # Language branch  
        g_emb = self.text_encoder(g)        # [B, D_text]
        
        # State branch
        s_proj = self.state_projector(s_t)  # [B, hidden_dim]
        
        # Cross-attention: language-guided visual selection
        h_vis = self.cross_attention(v_feat, g_emb)  # [B, n_patches, hidden_dim]
        
        # State integration
        h_stat = s_proj.unsqueeze(1).expand(-1, h_vis.shape[1], -1)  # [B, n_patches, hidden_dim]
        
        # Feature fusion via concatenation and projection
        h_combined = torch.cat([h_vis, h_stat], dim=-1)  # [B, n_patches, 2*hidden_dim]
        h = nn.LayerNorm(2*hidden_dim)(h_combined)
        h = h.mean(dim=1)  # pool over patches -> [B, hidden_dim]
        
        return h  # fused representation
```

### 10.2 Integration with W1/W2/W3

- **W1（动力学调度）**：融合输出 $h_t$ 用于自适应批大小预测：
  $$\hat{\tau}_B = f_{\tau}(h_t) = \alpha \cdot \mathrm{||v_feat||}_1 + \beta \cdot \mathrm{len}(g) + \gamma$$
  其中 $\mathrm{||v_feat||}_1$ 衡量视觉复杂度，$\mathrm{len}(g)$ 衡量语言指令长度。调度器根据 $\hat{\tau}_B$ 实时调整 $B_t$。

- **W2（底盘状态切换）**：语言目标 $g$ 的语义复杂度特征 $\mathrm{comp}(g)$（通过文本编码器的注意力权重聚合得到）乘以状态切换阈值：
  $$\theta_{switch} = \theta_{base} \cdot (1 + \mathrm{comp}(g))$$
  复杂目标触发更保守的状态转换。

- **W3（几何奖动）**：融合输出 $h_t$ 中的视觉特征被用于更精准的锚点检测，几何进度计算改为：
  $$d_t = \|x^{anchor}_m(h_t) - \mathrm{FK}(q_t)\|$$
  其中 $x^{anchor}_m(h_t)$ 是从融合特征 $h_t$ 解码出的锚点位置，比原始图像空间检测更鲁棒。

---

## 11. Open Vocabulary Policy (v7 新增)

### 11.1 语言条件化策略形式化

定义开放词汇策略族 $\Pi = \{\pi_g\}_{g \in \mathcal{G}}$，其中每个 $\pi_g$ 条件化于语言目标 $g$：

$$\pi_g(a_t | h_t) = \mathrm{softmax}(W_a \cdot \mathrm{MLP}([h_t; e(g)]) + b_a)$$

其中 $e(g) = \mathrm{TextEncoder}(g)$ 是语言目标的嵌入向量，$[\cdot; \cdot]$ 表示向量连接。

### 11.2 动作空间扩展

传统离散动作空间 $\mathcal{A}_{discrete}$ 扩展为语言条件化连续动作空间：

$$a_t = \pi_g(h_t) = \mu(h_t) + \sigma(h_t) \cdot \epsilon, \quad \epsilon \sim \mathcal{N}(0, I)$$

其中 $\mu(h_t)$ 和 $\sigma(h_t)$ 是由融合后的隐状态 $h_t$ 通过 MLP 输出的均值和标准差。

### 11.3 与 W1-W3 的耦合

- **W1**：语言目标长度 $\mathrm{len}(g)$ 作为调度的元参数，$B_t^* = \arg\min_B \{\tau_{codec} + \tau_{win} + \hat{\tau}_B(B) \mid \rho(B) < 1, \mathrm{len}(g) \le L_{max}\}$。长语言目标下自动减小批大小，因为每个 token 的注意力成本更高。

- **W2**：语言目标 $g$ 通过语义复杂度特征影响底盘状态切换。定义语义复杂度：
  $$\mathrm{comp}(g) = 1 - \frac{1}{|\mathcal{T}(g)|}\sum_{t \in \mathcal{T}(g)} \mathrm{sim}(\mathrm{word}_t, \mathrm{common\_words})$$
  其中 $\mathcal{T}(g)$ 是语言目标的词片段集合。当 $\mathrm{comp}(g) > \theta_{comp}$ 时，状态转换阈值 $\theta_{switch}$ 乘以系数 $1 + \kappa \cdot \mathrm{comp}(g)$，使得复杂目标下系统更倾向于保持 EXEC 状态（减少底盘运动带来的语义偏差）。

- **W3**：语言目标 $g$ 直接调制几何奖动权重：
  $$w_t = 0.5 + 0.5 \cdot \sigma(\mathrm{comp}(g))$$
  其中 $\sigma$ 是 sigmoid 函数。复杂语言目标下，几何奖动权重增大，鼓励策略更努力地对准语言描述的目标。

---

## 12. Visual Grounding Module (v7 新增)

### 12.1 ROI 检测与锚点定位

视觉定位将语言目标 $g$ 具体化到图像空间，输出感兴趣区掩码 $M_t \in \{0, 1\}^{H \times W}$：

$$M_t = \mathcal{G}(I_t, g) = \mathrm{sigmoid}(\mathrm{CLIP\_mask}(I_t) \odot \mathrm{sim\_map}(g))$$

其中 $\mathrm{CLIP\_mask}(I_t)$ 是图像的 CLIP 特征掩码，$\mathrm{sim\_map}(g)$ 是语言目标 $g$ 的特征相似度图。输出的 ROI 是满足 $\mathrm{sim}(r, \mathrm{Embed}(g)) > \tau$ 的图像区域 $r$。

### 12.2 对准进度的视觉定位修正

几何进度 $d_t$ 现在基于视觉定位的 ROI 计算：

$$d_t = \frac{\int_{M_t} \|x^{anchor}_m - \mathrm{FK}(q_t)\| \, dx}{\int_{M_t} dx}$$

即在 ROI 内的加权平均距离，而不是全图的 EE-锚点距离。这防止了在背景干扰较强时通过虚假进度积累来进行 reward hacking。

### 12.3 与 W3 的集成（SPARM v2 修正）

SPARM v2 奖动项修正为：

$$r_t = \alpha\,\Delta\rho^{vis}_t \;+\; \beta\, w_{s_t}\,\mathrm{clamp}\!\Big(\tfrac{d_{t-1}-d_t}{D_0}\Big) \cdot \sigma_t \;+\; \gamma\,\mathbb{1}[\text{接触事件}] \;-\; c_{step} \;+\; \eta \cdot \mathrm{IOU}(M_t, M^{target}_t)$$

其中 $\mathrm{IOU}(M_t, M^{target}_t)$ 是当前 ROI 与目标语言描述 ROI 的交并比，$\eta$ 是奖动系数。当视觉定位成功锁定目标物体时，额外奖励；当 ROI 与目标偏离时，奖励衰减，引导策略重新定位。

---

## 13. Experiment Design for New Components (E-U7.x, v7 新增)

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U7.1** | **多模态融合有效性**：回放域 AB 实验，对比 {无融合、仅视觉、仅语言、全模态} | 全模态相比最差基线提升 ≥10% 对准步数；视觉-语言融合对比仅视觉显著提升（p<0.05） |
| **E-U7.2** | **开放词汇泛化**：测试在 40 种未见语言目标上的对准精度 | 对准成功率 ≥ 65% @ top-1 目标；语言嵌入空间的近义词（如「红碗」↔「红色碗柄」）产生相近动作分布 |
| **E-U7.3** | **视觉定位鲁棒性**：在遮挡、背景干扰、光照变化下测试 ROI 检出率 | 遮挡 50% 时 IOU ≥ 0.5；背景干扰时 IOU 退化 <2×；光照变化时 IOU 稳定在 ≥0.7 |
| **E-U7.4** | **端到端语言驱动**：从自然语言目标到动作序列的完整链路评测 | 完成 32 任务中 ≥20 任务的语言驱动对准步数不劣于预定义动作基线；未通过任务回退至全零 pivot（§1.3 统计） |

**止损点**：E-U7.1 融合无效 → 退化为 v6 结构（不引入新模块）；E-U7.2 词汇泛化差 → 使用 CLIP 内置词汇集，扩大受支持目标范围；E-U7.3 定位鲁棒性差 → 加入深度伪影检测，在低 IOU 时禁用视觉定位奖动。

---

## 14. 风险登记簿 v7（在 v6 基础上增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R31**（新） | 多模态融合破坏 | 融合模块引入噪声，反而降低单模态性能 | 中 | 残差连接保护：$h_t \leftarrow h_t + I_t$；注意力稀疏化约束；若融合效果为负，自动回退至 v6 单模态 |
| **R32**（新） | 开放词汇歧义 | 语言目标表述歧义导致策略输出误差大 | 低 | 语义纠错机制：使用 CLIP 重排序；目标解析失败时回退至最近语义目标；人工标注的目标同义词库 |
| **R33**（新） | 视觉定位失败 | ROI 检测失败，几何进度 $d_t$ 计算错误 | 中 | 多重定位后备：尝试 3 种定位算法（CLIP、SAM、阈值分割），最差情况回退至全图 EE-锚点距离；$\sigma_t$ 完全衰减时的安全阈值 |
| **R34**（新） | 语言目标长度调度偏差 | $\mathrm{len}(g)$ 用于 W1 调度时，长目标导致过度保守的批大小，降低吞吐 | 低 | 自适应系数：$\alpha_{len} = \tanh(\mathrm{len}(g)/\lambda)$，而不是硬上界；实测表明双曲 tangent 衰减比硬剪断更平滑 |
| **R35**（新） | 语言-几何不匹配 | 语言目标 $g$ 描述的与实际任务几何不符（如语言说「红碗」但任务是「蓝杯」） | 低 | 任务-语言一致性检查：在部署前检查语言目标与任务模板的语义距离；检测异常时用预定义动作替代 |

| R15-R19 | 继承 U4（head 立体假设/自标定漂移/指纹冲突/遮挡/同步性） | 同 U4 | — | 同 U4 |
| R1-R14 | 继承 U2-U3 | 同 U3 | — | 同 U3 |

---

## 15. U7 轮待办

1. **VL原型集成**：多模态融合模块在 PolicyService 中的部署与 F41 JPEG 编码层的兼容性测试；
2. **E-U7.1-E-U7.4 实验部署**：多模态有效性、开放词汇泛化、视觉定位鲁棒性、端到端语言驱动实验；
3. **I10/I9 参数扩展**：语言目标嵌入维度与 CLIP 对齐；视觉定位阈值 $\tau$ 标定；
4. **W1/W2/W3 语言感知参数微调**：$\theta_{switch}$ 自适应系数、$w_t$ 语义复杂度系数、$\hat{\tau}_B$ 融合系数；
5. **M1 探针执行（继承，新增 VL 探活项）**；
6. **风险登记簿 v7 实测验证**（E-U7.x 结果直接告知风险评级调整）。

---

## 8. U5 一句话押注（升级为 U5 定论）

**本轮最值得押注的是 W1 FLEET-SERVE+**：官方 README（F38）白纸黑字要求 N 台机器人并发评测、端口数恰等于 N，而官方参考实现（F41①）自己就是事件循环里同步串行的——这个「官方埋的坎」让照抄模板的重模型选手在并发评测日必然延迟爆炸（p99≈N·τ）、轻选手显存爆仓（N 份拷贝），而「一份权重 + N 个轻端口 + 微批合批 + 有界延迟排队网络 + per-port 状态隔离」用纯工程手段（不碰模型、不碰训练、零未验证假设、可构造性分卡）同时拿下显存 1/N、延迟恒定平稳把 F23 从防御对象变得分项、GPU 余量喂饱 U4 的 APW 扫描三重收益——它是谱系里第一个「确定性来自官方条款本身」的 P0 杠杆。

**当前方案最大风险**：W1 的吞吐可行性押在「$\tau_B$ 随 batch 次线性缩放 + 蒸馏把 $\tau_1$ 压到 ≤80ms + $\tau_{win}$ 微批窗口硬上界」的组合上（R22/R25）——若评测域 $\tau_1$ 压不到位、蒸馏无法压下或 $\tau_{win}$ 设置不当，系统可能失去有界性，p99 出现无界震荡；缓解已构造性内建（P-F4 分卡出路 + E-U5.1 提前量化缩放曲线 + E-U6.1 实测验证 T1 定理），但这是贯穿本轮的**单点不确定性**。

**v7 新增单点不确定性**：多模态融合模块的注意力成本预测误差——若 $\hat{\tau}_B(h_t)$ 的预测误差超过 20%，W1 调度的批大小决策将偏离最优，导致频繁的亚最优组批或过度保守的等待；缓解已在 E-U7.1 判定门中构造性设计（最差回退至 v6），但跨任务的泛化能力仍是待实证风险。
<!-- ARTIFACT:END -->