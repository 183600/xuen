# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# 灵感循环 · 本轮（灵感词：泛化能力 / 视觉定位）

> 检索日期：2026-12-22。本轮承接 QUASAR-ROL（双速率 MLLM、精度级联、量化感知共形、开放词表语义图）、SLAM-ROBUST（实例分割、同步SLAM、三层碰撞势、动态障碍图、$G_{SLAM}$）与 SPEECH-SHIELD-ROL-v2（抗干扰声学前端、多假设共形、随机平滑认证、竞赛训练、行为克隆、预训练基座、$G_{ASR}$）的全部积累，提出 **GENLOC-ROL**：Generalization-Calibrated, Uncertainty-Aware Visual Localization for Robust Locomotion。核心主张：此前所有轮次都默认「局部化/定位给出的位姿可信」，却没有回答更前置的问题——当机器人被部署到**训练分布之外的场景、外观、光照、视角与相机内参**时，学习型视觉定位/地点识别会不会**静默地自信出错**？本轮把**泛化能力**做成「可在线度量、可共形校准、可触发降级」的定位可靠性维度，把**视觉定位**从「输出单个位姿的模块」升级为「多假设 + 几何一致性 + 分布移位加权共形位姿集 + 测试时自适应 + 主动重定位」的一等观测流，并把定位不确定性和泛化裕度显式传播进 SLAM-ROBUST 的三层碰撞势与 QUASAR-ROL 的质量向量 $q_t$。

**直觉解释（先给画面，再给定义）**：
- **泛化能力**：不是把地图「背下来」，而是到了没见过的城市还能靠地标认出「我在哪」；更关键的是，一个诚实的导航者在自己不熟时会说「我不太确定」，而不是自信地报一个错误坐标。对机器人而言，泛化能力 = 在未见域上的性能保持 + **知道自己何时不知道**（选择性泛化/OOD 自检）。
- **视觉定位**：不是「看一帧、算一个位姿」就完事，而是同时保留若干候选位姿（来自不同地标检索结果/位姿回归），用重投影残差、共视关系与时序一致性互相「对质」；若候选分歧太大，就主动转头/环视/寻找地标做重定位，而不是硬着头皮往前走。
- **两者结合**：当泛化分数低（当前画面陌生）时，定位的位姿集合自动变宽、碰撞势自动膨胀、速度自动下降，甚至进入 $G_{LOC}$ 降级；只有当泛化裕度与几何一致性同时过关，才允许把「精确但危险的快速运动」交给下游规划器。

**本轮动机**：
- SLAM-ROBUST 的 $G_{SLAM}$、三层碰撞势和 QUASAR-ROL 的规划都建立在「当前位姿可信」之上；然而真实部署中的开放环境、光照/季节/服装/遮挡变化、相机标定漂移、地图过期与「绑架机器人」场景，会让学习型视觉定位/地点识别产生严重的**分布外静默失效**。
- 深度定位模型的置信度（softmax/检索相似度）在 OOD 下同样过自信；必须引入**几何自检**、**分布移位感知共形位姿集**、**在线泛化分数**与**主动重定位**四类证据。
- 泛化能力不能只靠离线留一环境评测宣称，还要能在线上以 OOD/新颖度分数近似并驱动安全策略——即「可测泛化」。
- 机器人天然拥有多视角、运动连续性与已有语义图；可利用视角多样性、几何一致性与时序滤波获得低成本的重定位纠错能力。

**本轮核心判断**：
1. **泛化可测（OOD 与选择性泛化）**：用描述子空间密度/能量分数与域距离得到在线泛化分数 $\gamma_{gen,t}$，并校准其与定位误差的条件风险 $\Pr[\text{err}>\epsilon \mid \gamma_{gen}]$。
2. **定位多假设化**：检索 top-K 地标 + PnP/位姿回归得到位姿假设集 $\Xi_t$，以重投影残差、共视一致性与时序一致性构造几何共识 $c^{geo}_t$ 与位姿分歧 $\Delta_\xi$。
3. **移位下仍可覆盖**：采用似然比加权的共形预测构造位姿可信集 $\mathcal C^{pose}_t$，并把权重估计误差显式计入覆盖率界，使 covariate shift 下的覆盖仍有下界。
4. **不确定性进入安全壳**：由 $\mathcal C^{pose}_t$ 与位姿协方差 $\Sigma_t$ 得到位置/航向不确定度，进而膨胀三层碰撞势、收紧速度上限、扩大安全距离。
5. **在线自适应且不忘本**：测试时自适应只在信任域内更新少量 adapter/normalization 参数，并设遗忘监测与回滚，保证域适应收益不被源域灾难性遗忘抵消。
6. **闭环降级**：新增 $G_{LOC}$ 降级模式与主动重定位动作（原地环视、转向地标、回退到最近已确认位姿、安全停止），置入统一降级格；$q^{loc}_t$ 与既有 $q_t$ 融合。

**形式化框架（全新编号 156–175）**：
156. **视觉观测与内参**：$I_t\in\mathbb R^{H\times W\times3}$ 为当前图像，$K_t\in\mathbb R^{3\times3}$ 为相机内参；多视角窗口 $\mathcal I_t^w=\{I_{t-k}\}_{k=0}^{L_w-1}$。
157. **混合地图**：$\mathcal M_t=(\mathcal M^{topo}_t,\mathcal M^{geo}_t,\mathcal M^{sem}_t)$，分别存放拓扑地点节点、几何地标点云/路标与继承自 QUASAR-ROL/SLAM-ROBUST 的开放词表语义图。
158. **学习型定位器与多假设输出**：$f_\theta(I_t,K_t,\mathcal M_t)\to\Xi_t=\{(\hat\xi_{t,j},w_{t,j},\mathcal V_{t,j})\}_{j=1}^{J}$，其中 $\hat\xi_{t,j}\in SE(3)$ 为候选位姿，$w_{t,j}$ 为归一化权重，$\mathcal V_{t,j}$ 为支撑地标/检索匹配集。
159. **几何一致性**：$c^{geo}_t=\frac{1}{J}\sum_{j=1}^{J}w_{t,j}\,\rho^{inl}_j\exp(-\bar e^{reproj}_j/\tau_e)\,\mathbf 1[\text{covisible}_j]$，其中 $\rho^{inl}_j$ 为 RANSAC/重投影内点率，$\bar e^{reproj}_j$ 为平均重投影残差；位姿分歧 $\Delta_\xi=\sum_j w_j\,d_{SE3}(\hat\xi_{t,j},\bar\xi_t)$，$\bar\xi_t=\sum_j w_j\hat\xi_{t,j}$。
160. **泛化/OOD 分数**：$\phi(I)$ 为视觉描述子；$s_{ood}(I)=d_{kNN}(\phi(I),\mathcal D_{ref})$ 或能量分数 $-\log\sum_i\exp(\phi(I)^\top \phi(r_i))$；在线泛化分数 $\gamma_{gen,t}=\sigma\big(-(s_{ood}(I_t)-\tau_0)/s_\tau\big)\in[0,1]$，越大表示越「熟悉/可信」。
161. **泛化差距与选择性风险**：$\mathrm{GG}(\theta)=\mathbb E_{D_{out}}[\ell_{loc}]-\mathbb E_{D_{in}}[\ell_{loc}]$；条件风险 $R(\epsilon\mid\gamma)=\Pr[d_{SE3}(\hat\xi,\xi^*)>\epsilon\mid\gamma_{gen}=\gamma]$ 需经校准并随 $\gamma$ 单调不增。
162. **域距离泛化界**：$\mathrm{GG}(\theta)\le \sqrt{\tfrac12 d_{\mathcal H\Delta\mathcal H}(D_{in},D_{out})}+\sqrt{\tfrac{1}{N}\log\tfrac{2}{\delta}}+\text{复杂度项}$（或以 $TV$/MMD 替代），用于离线留一环境评测与上线阈值设计。
163. **移位加权共形位姿集**：非一致性分数 $s_j=d_{SE3}(\hat\xi_j,\xi^*)$；目标域/源域密度比 $\omega(x)=p_{out}(x)/p_{in}(x)$（截断为 $\bar\omega$）；加权分位数 $\hat q^{loc}_{1-\delta}$ 由加权经验分布求得；$\mathcal C^{pose}_t=\{\xi: s(\xi)\le \hat q^{loc}_{1-\delta}\}$，在加权可交换性与权重误差 $\epsilon_\omega$ 下有 $\Pr[\xi^*\in\mathcal C^{pose}_t]\ge 1-\delta-\epsilon_\omega$。
164. **位姿不确定度**：$\Sigma_t=\sum_j w_j(\hat\xi_{t,j}-\bar\xi_t)(\hat\xi_{t,j}-\bar\xi_t)^\top+\Sigma_{geom,t}$；$\sigma_{pos,t}=\sqrt{\mathrm{tr}(\Sigma_t^{pos})}$，$\sigma_{yaw,t}=\sqrt{\Sigma_t^{yaw}}$，并可由 $\mathcal C^{pose}_t$ 的半径互相校验。
165. **不确定性感知碰撞势**：$\tilde\Phi^{(k)}_t(\mathbf x)=\Phi^{(k)}_t\big(\mathbf x;\,r_i\leftarrow r_i+\kappa_k\sigma_{pos,t},\ \theta_{margin}\leftarrow\lambda_k\sigma_{yaw,t}\big)$，即障碍几何膨胀与势场角向加宽；$\tilde\Phi_t=\max_k\tilde\Phi^{(k)}_t$，保证可信位姿集内处处保守。
166. **泛化感知路由**：$m^*=\arg\max_{m\in\{\text{map},\text{landmark},\text{relocalize}\}} g_m(\gamma_{gen,t},c^{geo}_t,\mathrm{vol}(\mathcal C^{pose}_t))$，对应已知/半已知/未知三态；未知态禁止快速运动并优先重定位。
167. **测试时自适应（TTA）**：$\theta_{t+1}=\theta_t-\eta\nabla_\theta\mathcal L_{tta}$，约束 $\|\theta_{t+1}-\theta_0\|_2\le\epsilon_{TTA}$；$\mathcal L_{tta}=\mathcal L_{cons}+\lambda_e\mathcal L_{ent}+\lambda_g\mathcal L_{geom}$；并维护遗忘监测 $\Delta_{forget}$ 与回滚条件。
168. **主动重定位触发**：$\Gamma_{loc}=\mathbf 1[\gamma_{gen,t}<\tau_{gen}]+\mathbf 1[c^{geo}_t<\tau_{geo}]+\mathbf 1[\Delta_\xi>\tau_\xi]+\mathbf 1[|\mathcal C^{pose}_t|>N_{max}]$；$\Gamma_{loc}>0$ 触发主动重定位/降级。
169. **主动重定位策略**：$\pi^{reloc}$ 在环视、转向高共视地标、沿原路回退到最近已确认位姿等动作中选择，直至 $\Gamma_{loc}=0$ 或超时进入 $G_{LOC}$。
170. **定位质量向量**：$q^{loc}_t=(\gamma_{gen,t},\,c^{geo}_t,\,1-\tilde\Delta_\xi,\,\mathrm{vol}(\mathcal C^{pose}_t)^{-1},\,\sigma_{pos,t}/\sigma_{max},\,1-\Delta_{forget})$；与既有 $q_t$ 拼接/加权融合。
171. **降级模式 $G_{LOC}$**：仅使用最近已确认位姿或安全停止（速度 $v\le v_{safe}$），禁止在定位闸门未通过时执行快速/新动作；统一降级格优先级 $G_{LOC}>G_{ASR}>G_{SLAM}>G_4>G_2>\text{正常}$。
172. **泛化训练损失**：$\mathcal L_{gen}=\mathcal L_{loc}+\lambda_{inv}\mathcal L_{inv}+\lambda_{ood}\mathcal L_{ood}+\lambda_{meta}\mathcal L_{meta}$；$\mathcal L_{meta}$ 为跨环境 episode/留一域元学习，$\mathcal L_{inv}$ 为外观/几何增强不变性，$\mathcal L_{ood}$ 为 OOD 分数与条件风险的校准损失。
173. **联合损失**：$\mathcal L_{GENLOC}=\mathcal L_{SPEECH-SHIELD-v2}+\lambda_{loc}\mathcal L_{loc}+\lambda_{gen}\mathcal L_{gen}+\lambda_{cal}^{loc}\mathcal L_{conformal}^{loc}+\lambda_{tta}\mathcal L_{tta}$。
174. **复杂度与时延**：检索 $O(N\log N)$（ANN），PnP $O(JN_k)$，TTA 摊还 $O(|\theta_{adapter}|)$；总定位时延约 10–40ms；主动重定位为条件触发的秒级恢复过程。
175. **风险界**：若 OOD 漏报 $\land$ 几何验证误通过 $\land$ 移位共形不覆盖 $\land$ 主动重定位超时同时发生，则错误位姿可能驱动运动；概率由各失效事件 union bound 控制，但**对抗性外观/地图投毒**可同时抬高 $\gamma_{gen}$ 与 $c^{geo}$，故必须以「未知区域限速/禁入 + 最近已确认位姿兜底」作为不可协商的硬约束。

**下轮遗留**：
- OOD 分数的跨环境可迁移性：如何避免 OOD 检测器本身在更远域上失效（二阶泛化）？
- 移位加权共形中密度比 $\omega(x)$ 在目标域无标签时如何稳定估计，及其置信界。
- TTA 的长期稳定性与遗忘监测：开放世界连续部署数周后的参数漂移与回滚策略。
- 多模态定位融合（视觉+LiDAR+语义图+IMU）在跨模态缺失下的鲁棒性与冲突仲裁。
- 主动重定位的动作选择与代价：何时值得环视/回退 vs 直接安全停止。
- 地图更新与隐私/记忆：新场景地标在线写入地图后的验证与污染防护。

**本轮最大风险**：泛化分数/OOD 检测与几何一致性都可能被精心构造的外观或地图投毒同时欺骗，导致「自信的 OOD 错误定位」绕过所有软闸门；因此必须把「未测绘区域限速/禁入 + 最近已确认位姿兜底」作为不可协商的硬约束。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# RAPID-OP v1: Rubric-Aware, Progress-Informed, Latency-Adaptive Dual-System Generalist Manipulation for UniBot-V1

## 0. 问题定义与符号

### 0.1 任务、评分与目标

设任务集 $\mathcal T=\{\tau_i\}_{i=1}^{32}$，任务 $i$ 的语言指令为 $l_i$，官方 rubric 为

$$
\mathcal G_i=\{(g_{i,k},w_{i,k})\}_{k=1}^{K_i},\qquad \sum_{k=1}^{K_i}w_{i,k}=100,
$$

其中 $g_{i,k}$ 是第 $k$ 个子目标的自然语言描述，$w_{i,k}$ 是其分值。评测结束时，步骤分与成功率分别为

$$
S_{step}(i)=\sum_{k=1}^{K_i}w_{i,k}\,\mathbf 1[g_{i,k}\text{ achieved}],\qquad
S_{succ}(i)=\prod_{k=1}^{K_i}\mathbf 1[g_{i,k}\text{ achieved}].
$$

官方分别报告平均成功率与平均步骤分，不公开二者加权系数。本方案不假设单一标量权重，而以**步骤分—成功率 Pareto 改进**为目标：先保证“能拿的分不丢”，再追求整任务成功。

### 0.2 观测、动作与干扰

单步观测

$$
o_t=(I^{hl}_t,I^{hr}_t,I^{wl}_t,I^{wr}_t,s_t,l),
$$

其中 $I^{hl},I^{hr}$ 为头部双目，$I^{wl},I^{wr}$ 为左右腕相机，$s_t$ 为机器人状态（双臂 7+7、夹爪、下肢 15、腿部 6+6、EE 位姿），$l$ 为评测方给出的指令句（**不假设评测方提供 task id**）。动作为关节空间或 EE 空间向量 $a_t\in\mathbb R^{d_a}$，动作块为 $A_{t:t+H}=(a_t,\dots,a_{t+H-1})$。

人类干扰建模为回滚算子

$$
\mathcal H:(s_t,\rho_t)\mapsto(s'_t,\rho'_t),\qquad \rho'_t\le \rho_t,
$$

即人可以移动/拿走物体、遮挡、破坏已完成子目标（官方 human_1/human_4 注记已给出具体形式，如“拧开盖子之后拧动回来”“拉上拉链之后拉开”“叠了第二个之后拿下第二个”“把插头拔起”“中途把锁拿走”）。

### 0.3 延迟约束

远程 policy server + 大 VLA 的单次推理记为 $T_{slow}$，快控制器单步记为 $T_{fast}$，感知/通信记为 $T_{io}$。控制频率目标 $f_{ctrl}=30$Hz，即单步预算约 $33$ms；但慢模型不必每步调用，而是以动作块摊销：

$$
T_{fast}+T_{io}\le 20\text{ms},\qquad
\frac{T_{slow}}{H}+T_{fast}+T_{io}\le 33\text{ms}\quad\text{(amortized)}.
$$

快控制器保证接触丰富阶段的反应速度，慢模型保证语义与长程规划；二者异步。

### 0.4 符号表

| 符号 | 含义 |
|---|---|
| $\mathcal G_i,g_{i,k},w_{i,k},K_i$ | 任务 $i$ 的 rubric、子目标、分值、子目标数 |
| $o_t,s_t,l,a_t,A_{t:t+H}$ | 观测、机器人状态、指令、动作、动作块 |
| $q_\phi(k\mid o_t,l)$ | 进度 critic 输出的“子目标 $k$ 已完成”概率 |
| $\hat y_{t,k}$ | 二值化后的子目标完成指示 |
| $\rho_t=\sum_k w_{i,k}\hat y_{t,k}$ | 在线估计的步骤分（0–100） |
| $v_t,a_t$ | valence（预期进度）与 arousal（不确定性/风险） |
| $\pi_S,\pi_F$ | 慢 VLA 系统、快反应控制器 |
| $d_{gap},w_{sim}$ | real2sim gap 估计与仿真样本权重 |
| $\mathcal D_{rec}$ | 恢复轨迹数据集 |
| $H_t$ | 自适应动作块长度 |
| $\tau_v,\tau_a$ | 恢复/重规划触发阈值 |

### 0.5 关键假设（须在参赛手册可访问后核验）

1. 允许使用公开预训练权重（UnifoLM-WLA-1.0、MolmoAct 等）与官方 32k 演示。
2. 允许使用仿真/数字表亲生成恢复数据；若不允许，切换到“真机扰动飞轮”版本。
3. 允许在提交的策略服务内使用经典视觉伺服/力控 primitive；若规则要求“单一神经网络”，把 primitive 蒸馏进快控制器，保留同一 `get_action` 接口。
4. 不依赖评测方提供 task id；只使用指令句、观测与机器人状态。

## 1. 系统总览

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 4 相机 + 本体状态 + 指令 l                                                   │
│        │                                                                    │
│        ▼                                                                    │
│ [测试时校准 TTC] → [开放词表 grounding：目标物体/3D 位置/affordance]          │
│        │                                                                    │
│        ├──────────────► [进度 critic RPD] ──► ρ_t, 子目标完成概率            │
│        │                        │                                           │
│        ▼                        ▼                                           │
│ [慢 VLA π_S：动作块 + phase + 不确定性] ──► [VAMC：v_t, a_t]                 │
│        │                        │                                           │
│        │                        ├─ CONTINUE / RECOVER / REPLAN / SECURE / YIELD
│        │                        │                                           │
│        ▼                        ▼                                           │
│ [投机动作块选择] ──► [快控制器 π_F + 接触 primitive] ──► 30–50Hz 动作         │
│        ▲                        │                                           │
│        └──────── 恢复数据引擎 RDE（离线）────────┘                           │
└─────────────────────────────────────────────────────────────────────────────┘
```

RAPID-OP 的四个关键词：**R**ubric-aware（官方 rubric 作为进度先验）、**A**daptive（按 valence/arousal 分配算力与动作块）、**P**rogress-informed（在线估计步骤分）、**D**ual-system（慢语义 + 快接触控制）。

## 2. Rubric-to-Progress Distillation（RPD）

### 2.1 Rubric 解析

用 VLM/LLM 把 `score_steps` 解析为规范化的子目标序列：

$$
\mathcal G_i \;\longrightarrow\; \{(g_{i,k},w_{i,k},\kappa_{i,k})\}_{k=1}^{K_i},
$$

其中 $\kappa_{i,k}$ 是子目标类型（抓取/放置/插入/旋转/拉链/倾倒/堆叠/折叠等），用于选择 primitive 与验证方式。解析结果人工抽检 32 项任务，确保与官方中英文描述一致。

### 2.2 演示—子目标对齐

对每个任务：

1. 取 5–10 条成功演示，用 VLM 对关键帧打“当前正在完成哪个子目标”的伪标签；
2. 用帧—文本相似度（CLIP/SigLIP）与物体运动变化点检测，估计子目标边界；
3. 用 DTW 把伪标签边界传播到其余演示；
4. 人工抽检 10%，边界误差超过 $\pm 0.5$s 的样本回退到 VLM 重标。

得到每条演示的帧级标签 $y_{t,k}\in\{0,1\}$，满足 $y_{t,k}\le y_{t,k-1}$ 且随 $t$ 单调非减。

### 2.3 进度 critic

采用轻量视觉骨干（SigLIP/DINOv2，冻结或低秩微调）+ 2 层时序 Transformer：

$$
q_\phi(k\mid o_t,l)=\sigma\big(f_\phi(o_t,l)\big)_k,\qquad k=1,\dots,K_i.
$$

训练损失：

$$
\mathcal L_{RPD}
=\underbrace{\mathcal L_{BCE}(q_\phi,y)}_{\text{逐子目标}}
+\lambda_{ord}\underbrace{\mathcal L_{ord}(q_\phi,y)}_{\text{保序}}
+\lambda_{mono}\underbrace{\sum_k\max(0,q_{\phi,k}-q_{\phi,k-1})^2}_{\text{单调}}
+\lambda_{temp}\underbrace{\sum_t\max(0,q_{\phi,k}(t-1)-q_{\phi,k}(t))^2}_{\text{时间不回退}}.
$$

### 2.4 共形校准与二值化

在留出演示上计算非一致性分数 $s_k=1-q_\phi(k\mid o_t,l)$，取共形分位数 $\hat q_{1-\alpha}$，构造完成集合

$$
\mathcal C_t=\{k:\;q_\phi(k\mid o_t,l)\ge \hat q_{1-\alpha}\},
$$

并以 $\hat y_{t,k}=\mathbf 1[k\in\mathcal C_t]$ 计算 $\rho_t$。共形覆盖保证在演示分布下真实完成集合以 $\ge 1-\alpha$ 的概率被包含；对 OOD 观测，覆盖率会下降，此时由 VAMC 提高 arousal 并降低对 $\rho_t$ 的信任。

### 2.5 进度信号的三处使用

1. **训练**：progress-weighted BC。对帧 $t$，若当前子目标为 $k$，则损失权重 $1+\beta w_{i,k}/100$，让高价值子目标（如最后 40 分）获得更多容量；同时对“已完成子目标被回滚”的样本加恢复损失。
2. **推理**：best-of-N 动作块选择。慢模型采样 $M$ 个候选块，用 critic 预测每个块执行后的 $\rho_{t+H}$，选期望进度最大且风险可控的块。
3. **评测自检**：在线记录 $\rho_t$ 曲线；若最终 $\rho_T$ 与人工/自动评分差异大，触发“评分不一致”日志，用于离线分析（不改变官方评分）。

### 2.6 阶段路由与滞回

令 $k_t=\max\{k:\hat y_{t,k}=1\}$ 为当前已完成到的最远子目标。为避免边界抖动：

$$
k_t^{route}=
\begin{cases}
k_t, & k_t\ge k_{t-1}^{route},\\
k_t, & k_t<k_{t-1}^{route}\ \text{且连续 }N_{roll}\text{ 帧确认回滚},\\
k_{t-1}^{route}, & \text{otherwise}.
\end{cases}
$$

只有连续 $N_{roll}$ 帧（默认 5）确认“已完成子目标被破坏”，才允许路由回退并触发恢复；否则保持当前阶段，防止把正常遮挡/检测噪声误判为回滚。

## 3. Real2Sim2Real Recovery Data Engine（RDE）

### 3.1 数字表亲构建

对每个任务：

1. 用 4 路相机做静态 3DGS/NeRF 重建，得到桌面、架子、容器、背景的几何与纹理；
2. 从演示视频/公开 CAD 重建物体网格；未见物体设置用同类替代物（不同颜色/形状/材质）；
3. 导入 Unitree G1 模型、关节限位、夹爪碰撞体；
4. 在 Isaac Lab/MuJoCo 中做系统辨识：摩擦、质量、关节阻尼、相机外参；以真机演示的末端轨迹做轨迹回放校准。

### 3.2 扰动目录（来自官方 human 注记）

| 扰动 | 形式 | 对应官方设置 |
|---|---|---|
| $\delta_{move}$ | 物体平移 5–20cm / 旋转 | 位置变化、human_1/human_4 |
| $\delta_{remove}$ | 拿走物体 | 未见物体、human_4“中途把锁拿走” |
| $\delta_{undo}$ | 回滚已完成子目标（合上拉链、重新插回网线、拧回瓶盖、拿走叠好的碗） | human_1/human_4 |
| $\delta_{occlude}$ | 人手/手臂遮挡相机 | 人类干扰 |
| $\delta_{replace}$ | 替换为未见物体类别/颜色/材质 | 未见物体 |
| $\delta_{bg}$ | 换背景、光照、色温 | 背景差异 |
| $\delta_{distract}$ | 加入干扰物 | 干扰物 |

### 3.3 恢复轨迹生成

对每个扰动后的状态 $s'$，设最后完成的子目标为 $k^*$，生成“回到 $k^*$ 并继续”的轨迹：

1. 用运动规划（RRT/CHOMP）或脚本 primitive 把末端移到安全预抓取位；
2. 用视觉伺服对准目标物体；
3. 执行 primitive 完成 $k^*$（抓取/放置/插入/拉链/倾倒等）；
4. 用 RPD critic 验证 $k^*$ 已恢复；
5. 记录 $(o_t,a_t,k^*)$，成功则加入 $\mathcal D_{rec}$，失败则丢弃或重试。

每条轨迹都带“扰动类型、恢复子目标、恢复耗时、是否成功”元数据，用于分层采样与课程学习。

### 3.4 Gap 估计与加权

对每个仿真样本 $x$，估计

$$
d_{gap}(x)=\lambda_1\|f_{vis}(x_{real})-f_{vis}(x_{sim})\|_2
+\lambda_2\|\hat s^{sim}_{t+1}-s^{real}_{t+1}\|_2
+\lambda_3 d_{contact}(x),
$$

其中 $f_{vis}$ 为 DINO/CLIP 特征，第二项为动作条件动力学预测误差，$d_{contact}$ 为力/电流/接触深度差异。仿真样本权重

$$
w_{sim}(x)=\exp(-\lambda d_{gap}(x)),\qquad
w_{sim}(x)=0\ \text{if }d_{gap}(x)>\tau_{gap}.
$$

**按任务接触属性分层**：

- 低 gap（刚性抓取/放置/堆叠/书架/餐具）：仿真恢复数据权重高；
- 中 gap（插头/网线/锁/瓶盖）：仿真用于“接近—对准”阶段，接触阶段以真机为主；
- 高 gap（毛巾折叠、针管液体、耳机小物体）：仿真只做场景/遮挡扰动，恢复轨迹以真机 live-flight 为主。

### 3.5 恢复损失

$$
\mathcal L_{rec}
=\mathbb E_{(o,a)\sim\mathcal D_{rec}}\big[\ell(\pi_S(o,l),a)\big]
+\lambda_{prog}\mathbb E_{s'\sim\mathcal D_{rec}}\big[\mathcal L_{RPD}(q_\phi, y^{rec})\big],
$$

第二项让 critic 学会识别“恢复后子目标重新完成”，避免把恢复动作误判为失败。

### 3.6 规则不允许仿真时的 fallback

若参赛手册禁止外部仿真数据：

1. 只使用官方 32k 演示 + 真机评测中记录的失败/人工干预片段；
2. 在真机上用脚本 primitive 主动制造扰动（移动物体、回滚拉链/插头/瓶盖），采恢复轨迹；
3. 用同样的 gap 加权逻辑，把“真机扰动”视为 $d_{gap}=0$ 的高权重数据；
4. 恢复数据量目标降为每任务 30–50 条，优先覆盖 hard 任务与高价值子目标。

## 4. Latency-Adaptive Dual-System（LADS）

### 4.1 慢系统 $\pi_S$

以 UnifoLM-WLA-1.0（6B，30 步动作块，4 步推理）为主干，输出

$$
\pi_S:\ (o_t,l)\mapsto \big(A^{S}_{t:t+H},\;p_t(k),\;u_t\big),
$$

其中 $p_t(k)$ 为阶段后验，$u_t$ 为不确定性（ensemble 方差/MC dropout/能量分数）。若显存/延迟允许，可用 MolmoAct 7B 作为第二意见；二者不同时每步调用，而是由 VAMC 按需调度。

### 4.2 快系统 $\pi_F$

轻量控制器（10–50M 参数）输入当前帧、目标物体 mask/3D 位置、primitive 参数与本体状态，输出单步动作或短动作块：

$$
\pi_F:\ (o_t,\text{target},\text{primitive params})\mapsto a_t,\qquad f_{fast}=30\text{–}50\text{Hz}.
$$

训练来源：对 $\pi_S$ 做动作蒸馏 + 对经典视觉伺服/阻抗控制器做行为克隆 + 少量真机微调。快系统不负责语义选择，只负责“对准、跟踪、插入、拉链、拧转、倾倒”等局部闭环。

### 4.3 投机动作块与进度验证

慢系统异步采样 $M$ 个候选块 $\{A^{(m)}\}_{m=1}^M$；对每个块，用 RPD critic 预测执行后的进度分布：

$$
\hat\rho^{(m)}_{t+H}=q_\phi\big(o_t,A^{(m)},l\big).
$$

VAMC 以风险敏感准则选择：

$$
A^*=\arg\max_{A^{(m)}}\Big(\mathbb E[\hat\rho^{(m)}_{t+H}]-\lambda a_t\,\mathrm{Var}[\hat\rho^{(m)}_{t+H}]\Big).
$$

执行 $A^*$ 的前 $H_t$ 步；同时后台继续生成下一批候选。若执行中进度停滞或回退，立即丢弃剩余块并触发恢复/重规划。

### 4.4 自适应动作块长度

$$
H_t=H_{min}+(H_{max}-H_{min})\,\sigma(\alpha v_t-\beta a_t),
$$

默认 $H_{min}=4,H_{max}=32$。高 valence（进展顺利）→ 更长块，减少慢模型调用；高 arousal（不确定/接触异常）→ 更短块，增加闭环与重规划频率。该式把“推理延迟”从固定成本变成**按风险分配的资源**。

### 4.5 延迟条件训练

训练时对慢系统注入随机延迟 $\tau\sim p(\tau)$（0–200ms），并让模型输入“预计执行时刻”：

$$
\mathcal L_{lat}=\mathbb E_{\tau\sim p(\tau)}\big\|\pi_S(o_t,\tau)-a_{t+\tau:t+\tau+H}\big\|^2.
$$

同时训练一个轻量前向模型 $\hat s_{t+\tau}=f_{fwd}(s_t,A_{t:t+\tau})$，用于把动作块对齐到真实执行时刻；若预测状态与观测偏差大，VAMC 提高 arousal 并缩短块长。

### 4.6 接口与系统优化

| 项 | 设置 | 目的 |
|---|---|---|
| 观测选择 | 头部左目 + 左右腕（3 路）；必要时加头部右目 | 降带宽、保留双手细节 |
| 图像缩放 | 224×224（慢）/ 320×320（腕部裁剪） | 匹配骨干、降延迟 |
| 编码 | JPEG q=90 或 PNG（按带宽） | 降传输延迟 |
| 时序堆叠 | 2–4 帧 | 提供运动线索，不显著增延迟 |
| 动作块 | 16–32 步，按 $H_t$ 自适应 | 摊销慢模型延迟 |
| 服务 | 模型/分词器常驻、warmup、TensorRT/ONNX、per-port 状态隔离 | 降 p95 延迟 |
| 并发 | 每端口独立策略状态；慢模型批处理候选块 | 多机器人评测不串状态 |
| 监控 | p50/p95 推理延迟、动作一致性、掉线率 | 满足官方延迟/一致性要求 |

## 5. Valence-Arousal Meta-Controller（VAMC）

### 5.1 定义

$$
v_t=\tanh\left(\frac{\rho_t-\rho_{t-1}-\mu_\rho}{\sigma_\rho}\right),
$$

$$
a_t=\sigma\Big(\lambda_1 H\big(q_\phi(\cdot\mid o_t)\big)
+\lambda_2\,\mathrm{disag}\big(\{\pi_S^{(j)}\}\big)
+\lambda_3\,d_{OOD}(o_t)
+\lambda_4\,c_{contact}(s_t)\Big).
$$

- $v_t>0$：进度高于预期；$v_t<0$：进度停滞或回退。
- $a_t$ 高：critic 熵大、慢模型分歧大、观测 OOD、接触力/电流异常。
- 这里**不做人脸/语音情绪识别**；affective computing 被重解释为机器人自身的二维元认知信号，所有输入均可从接口获得且与评分相关。

### 5.2 元动作

| 元动作 | 触发 | 行为 |
|---|---|---|
| CONTINUE | $v_t\ge 0,a_t<\tau_a$ | 执行当前块/快控制器 |
| RECOVER | $v_t<-\tau_v$ 或连续 $N_{stall}$ 步无进度 | 回到最后完成子目标 $k^*$，用恢复策略重做 |
| REPLAN | $a_t\ge\tau_a$ 或阶段后验熵高 | 调慢模型重新规划，增加候选块 |
| SECURE | 剩余子目标期望进度低 | 停止高风险探索，优先完成容易的剩余子目标，锁定步骤分 |
| YIELD | 检测到人手/物体被拿走/遮挡 | 减速/停止，等待干扰结束，重估 $\rho_t$ |

### 5.3 恢复触发与验证

当 $k^*$ 曾被 critic 判为完成、但当前 $q_\phi(k^*\mid o_t)<\tau_k$ 连续 $N_{roll}$ 帧，触发 RECOVER：

1. 慢模型以“重新完成子目标 $k^*$”为条件生成动作块；
2. 快控制器执行对应 primitive；
3. critic 重新验证 $k^*$；
4. 成功则恢复 CONTINUE；失败 $M_{rec}$ 次则转 SECURE，避免无限恢复。

### 5.4 保分模式（SECURE）

当 VAMC 判断剩余子目标成功概率低（如 $q_\phi(k\mid o_t)<\tau_{low}$ 且 $a_t$ 高），不再追求整任务，而是：

1. 选择当前可完成的最高分值子目标；
2. 用保守 primitive 完成它；
3. 若所有剩余子目标都不可行，保持当前姿态/退出，避免破坏已完成状态。

这直接优化步骤分：例如 T06 已完成红 30 + 绿 30，黄 40 风险高时，保分模式会优先确保前 60 分不被破坏，而不是盲目追求最后 40 分导致整体回滚。

### 5.5 人类干扰下的让行

当检测到人手进入工作空间、目标物体被拿走、或已完成子目标被破坏：

1. 立即 YIELD：停止末端运动，保持夹爪状态；
2. 干扰结束后重新运行 RPD，更新 $\rho_t$ 与 $k^*$；
3. 若 $k^*$ 回退，进入 RECOVER；若物体被拿走且不在场景中，进入 SECURE/等待；
4. 记录该片段到 live-flight 数据，供离线恢复训练。

## 6. Test-Time Calibration + Open-Vocab Grounding + Hybrid Primitives（TTC-H）

### 6.1 视觉校准

- 每 episode 用演示帧统计做直方图匹配/白平衡/曝光归一化；
- 背景差异大时，用 DINO/CLIP 特征而非原始像素做匹配；
- 对颜色相关任务（T06、T04、T21、T27），额外做颜色恒常性与 HSV 阈值校验，但**不作为唯一依据**，避免参赛者此前“HSV 伺服过拟合、换背景失效”的问题。

### 6.2 开放词表 grounding

用 GroundingDINO/SAM + 指令名词定位目标物体：

$$
\text{target}=\mathrm{Ground}(l,o_t),\qquad
\text{pos3D}=\mathrm{Triangulate}(\text{target},I^{hl},I^{wl},I^{wr}).
$$

输出目标 mask、3D 位置、affordance 点（杯把、拉链头、插头、瓶盖、网口等）。未见物体设置下，按类别/功能描述而非固定实例匹配；检测置信度低时提高 $a_t$，转 REPLAN 或保守 primitive。

### 6.3 指令改写鲁棒

官方每任务有约 5 条指令改写。用句向量把评测指令映射到 rubric 子目标，不依赖 task id：

$$
\hat i=\arg\max_i \mathrm{sim}\big(\mathrm{Emb}(l),\mathrm{Emb}(l_i)\big),\qquad
\text{若 sim 低于阈值则用 rubric 关键词匹配}.
$$

映射结果只用于选择 rubric 与 primitive 先验；最终动作仍由观测条件化，避免“指令分类错就全错”。

### 6.4 共形 OOD

在演示上校准 $d_{OOD}$ 的分位数；若 $d_{OOD}>\hat q_{1-\beta}$，提高 $a_t$、缩短动作块、优先保守 primitive，并在恢复前要求更严格的 critic 验证。

### 6.5 接触丰富子目标的 hybrid primitive

| 任务 | 子目标 | primitive |
|---|---|---|
| T05/T26 网线 | 夹网口、拔/插 | 视觉伺服对准 + 阻抗插入/拔出 |
| T10 插头 | 抓插排、抓插头、插入 | 位姿对齐 + 力控插入 |
| T12 开锁 | 抓锁、拧钥匙、拨铁环 | 钥匙抓取 + 扭矩控制 + 环拨动 |
| T14 药瓶 | 拧盖、倒药 | 瓶盖抓取 + 恒扭矩拧转 + 倾倒角控制 |
| T16 毛巾 | 铺平、对折 | 角点抓取 + 折叠轨迹 + 视觉验证 |
| T18/T19/T23/T31 拉链 | 对齐、拉合 | 拉链头抓取 + 恒张力牵引 + 视觉跟踪 |
| T28 耳机 | 抓耳机舱、放左右耳机 | 高分辨率腕部裁剪 + 精细抓取 |
| T32 针管 | 吸水、注水 | 针管抓取 + 活塞牵引 + 液面/角度验证 |

路由逻辑：慢 VLA 输出子目标 $k$ 与目标物体；VAMC 判断是否进入 primitive 模式；快控制器执行 primitive 并返回“成功/失败/不确定”；critic 验证后更新 $\rho_t$。若规则要求单一神经网络，把 primitive 的策略蒸馏进 $\pi_F$，保留同一动作接口。

## 7. 训练流程与损失

### 7.1 阶段

| 阶段 | 内容 | 产出 |
|---|---|---|
| S0 基线 | 加载 UnifoLM-WLA-1.0，官方 32k 演示微调/复现 | $\pi_S^0$ |
| S1 RPD | rubric 解析、伪标注、critic 训练、共形校准 | $q_\phi$、阈值 |
| S2 RDE | 数字表亲、扰动、恢复轨迹、gap 加权 | $\mathcal D_{rec}$、$d_{gap}$ |
| S3 LADS | 快控制器蒸馏、延迟条件训练、投机块 | $\pi_F$、$\pi_S^*$ |
| S4 VAMC/TTC-H | 阈值校准、live-flight 微调、primitive 调参 | 完整策略 |

### 7.2 总损失

$$
\mathcal L=\mathcal L_{BC}
+\lambda_1\mathcal L_{RPD}
+\lambda_2\mathcal L_{rec}
+\lambda_3\mathcal L_{lat}
+\lambda_4\mathcal L_{cal}
+\lambda_5\mathcal L_{reg}.
$$

- $\mathcal L_{BC}$：官方演示行为克隆（含 progress-weighted 权重）；
- $\mathcal L_{RPD}$：进度 critic 的 BCE + 保序 + 单调 + 时间不回退；
- $\mathcal L_{rec}$：恢复轨迹 BC + 恢复后 critic 验证；
- $\mathcal L_{lat}$：随机延迟下的动作块对齐；
- $\mathcal L_{cal}$：共形覆盖率惩罚/分位数校准；
- $\mathcal L_{reg}$：EMA、权重衰减、对 $\pi_S^0$ 的 KL 正则，防止灾难性遗忘。

### 7.3 算力与数据预算

- 慢模型微调：单卡 24GB 可跑 UnifoLM-WLA-1.0 LoRA；全量微调建议 8×A100。
- 快控制器/critic：单卡 A100 数小时至一天。
- 3DGS：每任务 1–2 小时；32 任务可并行。
- 恢复数据：每任务 100–300 条（仿真）或 30–50 条（真机 fallback）。
- 总周期：6 周（见想法区）。

## 8. 在线推理伪代码

```python
def rapid_op_step(obs, instruction, state):
    # 1. 测试时校准 + grounding
    obs = calibrate_visual(obs, state.demo_stats)
    target = ground_target(instruction, obs)
    state.update_target(target)

    # 2. 进度 critic
    q = progress_critic(obs, instruction)          # [K]
    y_hat = conformal_threshold(q, state.tau_q)
    rho = sum(w * y_hat for w, y_hat in zip(state.rubric_weights, y_hat))

    # 3. valence / arousal
    v = tanh((rho - state.prev_rho - state.mu_rho) / state.sigma_rho)
    a = arousal(q, state.slow_disagreement, state.ood_score, state.contact_score)
    state.prev_rho = rho

    # 4. 元动作
    meta = vamc_policy(v, a, q, state)
    if meta == "YIELD":
        return hold_position()
    if meta == "RECOVER":
        return recover_to(state.last_completed_subgoal, obs, state)
    if meta == "SECURE":
        return secure_partial_credit(obs, q, state)

    # 5. 慢系统：投机动作块
    if meta == "REPLAN" or state.need_new_chunk:
        chunks = slow_vla_sample(obs, instruction, M=state.M)
        scores = [progress_critic.predict_delta(obs, c, instruction) for c in chunks]
        chunk = risk_sensitive_select(chunks, scores, a, state.lam)
        state.chunk = chunk
        state.need_new_chunk = False

    # 6. 快控制器/primitive 执行
    H_t = adaptive_horizon(v, a, state)
    action = fast_controller(obs, state.chunk, target, state.primitive, H_t)

    # 7. 执行后验证
    state.record(action)
    if progress_stalled(state) or progress_regressed(state):
        state.need_new_chunk = True
    return action
```

## 9. 实验设计

### 9.1 基线

| 基线 | 说明 |
|---|---|
| UnifoLM-WLA-1.0 | 同源最强 6B 基线 |
| MolmoAct 7B | 动作推理、OOD 强 |
| WALL-OSS-0.5 4B | flow-matching、单帧输入 |
| DreamZero 14B | 视频世界动作模型、7Hz |
| GR00T N1.5 3B | NVIDIA 通用 VLA |
| BC-only | 官方演示纯行为克隆（消融基线） |
| 手写 phase/HSV | 参赛者 muscle-memory 风格基线 |

### 9.2 消融

| 变体 | RPD | RDE | LADS | VAMC | TTC-H | 目的 |
|---|---|---|---|---|---|---|
| A0 | × | × | × | × | × | 纯 BC |
| A1 | ✓ | × | × | × | × | 进度信号收益 |
| A2 | ✓ | ✓ | × | × | × | 恢复数据收益 |
| A3 | ✓ | ✓ | ✓ | × | × | 双系统/延迟收益 |
| A4 | ✓ | ✓ | ✓ | ✓ | × | 元控制收益 |
| A5 (RAPID-OP) | ✓ | ✓ | ✓ | ✓ | ✓ | 完整系统 |

### 9.3 指标

1. **平均成功率**（官方口径）；
2. **平均步骤分**（官方口径，0–100）；
3. **子目标完成率**（按 rubric 分解）；
4. **恢复成功率**：被 human 回滚后重新完成的子目标比例；
5. **抗干扰成功率**：human_1/human_4 设置下的成功率与步骤分；
6. **未见物体成功率**：unseen_object 设置；
7. **延迟**：p50/p95 单步/动作块推理延迟、有效控制频率；
8. **校准**：进度 critic 的共形覆盖率、OOD 检测 AUROC；
9. **算力**：每 episode 慢模型调用次数、GPU 秒数。

### 9.4 协议

- 32 任务 × 5 设置 × 10 episodes = 1600 episodes/方法；真机 G1，官方远程评测流程；
- 3 个随机种子；报告均值 ± 95% CI；配对 Wilcoxon 检验，显著性 $p<0.05$；
- 先跑 8 个 hard 任务（T05/T09/T10/T12/T14/T16/T28/T29）做快速迭代，再全量；
- 消融在 8 个代表性任务上跑，完整系统在全量上跑；
- 所有仿真数据在真机抽检 10%；抽检失败率超过 20% 的任务回退到真机数据。

### 9.5 预期结果（目标，非保证）

| 指标 | UnifoLM-WLA-1.0 基线（估计） | RAPID-OP 目标 |
|---|---|---|
| 平均成功率 | 10–20% | +10–15 个百分点 |
| 平均步骤分 | 25–40 | +20–30 分 |
| human 干扰下步骤分 | 明显下降 | 相对基线 +30% 以上 |
| 恢复成功率 | 无显式恢复 | 50–70% |
| p95 反应延迟 | 受慢模型限制 | <100ms（快控制器路径） |

## 10. 风险与缓解

| 风险 | 描述 | 缓解 | 残余风险 |
|---|---|---|---|
| 规则未知 | 仿真/外部权重/primitive 是否允许未核实 | 先按乐观假设做，保留纯官方数据 fallback；手册可访问后立即核验 | 若禁止仿真，RDE 数据量下降 |
| sim2real gap | 变形体/接触任务仿真不可信 | gap 加权、真机抽检、按任务分层 | 高 gap 任务仍依赖真机 |
| 进度伪标签噪声 | 子目标边界错，critic 学偏 | VLM + 变化点 + DTW + 人工抽检；共形校准；滞回 | 边界模糊任务（叠毛巾）误差较大 |
| 恢复误触发 | 把正常波动当回滚，破坏进度 | 连续 $N_{roll}$ 帧确认；恢复前 critic 复验；失败 $M_{rec}$ 次转 SECURE | 可能损失少量时间 |
| 延迟不达标 | 6B 模型 p95 超预算 | 双系统、异步、投机块、蒸馏、TensorRT | 极端网络抖动 |
| 单模型约束 | 规则要求单一神经网络 | primitive/检测器蒸馏进快控制器；保持同一接口 | 蒸馏损失 |
| 人类干扰对抗 | 人手快速拿走物体/回滚 | YIELD + 重估 + 恢复；live-flight 微调 | 物体被拿走且不在场景时只能保分 |
| 榜单不可信 | 页面为随机占位榜单 | 不以榜单数字为目标；以官方 rubric 与真机复现为准 | 无法提前知道对手真实水平 |

## 11. 来源（检索日期 2026-12-22）

1. UniBot World Challenge, Challenges 页面（32 任务、32k episodes、169h、5 类泛化、提交方式）：https://unibot.unitree.com/challenges.html
2. 官方逐任务 rubric，例如 T06：https://unibot.unitree.com/tasks_v2/color_arrangement/info.json；T01：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json；T16：https://unibot.unitree.com/tasks_v2/fold_towel/info.json（T01–T32 均已核验）
3. 官方排行榜页（“coming soon”遮罩；源码注释为 “real, randomly-generated leaderboard”，故不引用具体分数）：https://unibot.unitree.com/leaderboard.html
4. 提交模板与策略接口：https://github.com/unitreerobotics/unibot_submission
5. 数据集集合：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
6. UnifoLM-WLA：https://github.com/unitreerobotics/unifolm-wla；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
7. MolmoAct：https://arxiv.org/abs/2508.07917
8. WALL-OSS-0.5：https://arxiv.org/abs/2605.30877
9. DreamZero：https://arxiv.org/abs/2602.15922
10. GigaBrain-0：https://arxiv.org/abs/2510.19430
11. GR00T N1.5：https://github.com/NVIDIA/Isaac-GR00T
12. 参赛者证据：https://github.com/palontologist/unibot-muscle-memory；https://huggingface.co/palontologist/found34-muscle-memory；https://huggingface.co/datasets/21givenchy/found34-unibot-live-flights
13. 参赛手册（当前不可访问，待核验）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（中文）；https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh（英文）

## 12. 结论与一句话下注

RAPID-OP 不把希望押在“更大的 VLA”上，而是把官方 rubric 变成在线可估计的密集进度信号：RPD 让模型知道“现在拿到多少分、下一步该做什么”，RDE 让模型见过“被人类回滚后如何恢复”，LADS 让慢语义与快接触控制各司其职，VAMC 用 valence/arousal 决定继续、恢复、重规划还是保分。四者共同优化**步骤分**这一比赛真正的密集目标。

**一句话下注：先用 rubric 进度 + 恢复数据 + 双系统把步骤分抬到基线的 1.5–2 倍，再在此基础上把整任务成功率推过 30%；如果只能做一个模块，先做 RPD。**
<!-- ARTIFACT:END -->
