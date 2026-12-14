# 产物区 · PROGRESS-UNIBOT v22 · STEP-CREDIT × METRIC-3D × RECONFIGURABLE-BASE（创新点清单 v13）

> v21 的主张是"证据质量"（Ghost-Torque + Stereo3D）。v22 复核官方榜单后发现：**头部方案之间的差距（29.7 vs 20.5）远小于"人人都做不到的那部分"**；而官方在 `tasks_v2/*/info.json` 里把**计分步骤**和**人类干扰剧本**逐条写了出来。本轮据此把主押注从"感知证据"换成"**计分结构 + 交互结构**"：新增 **I52 Step-Credit VLA**（官方步骤编译进 checkpoint + 指令路由 + 步骤验证/重做）、**I53 Affordance-Point 3D**（钩/口/盖/铰链的米制 3D 定位）、**I54 Reconfigurable Base**（`action.pivot` 底座重构与底座扰动重锚）、**I56 ONI-R**（官方干扰注记重放数据引擎）、**I55 IMP**（以运动签名替代人脸的意图代理）；同时把 **I50 升级为 Metric3D**（官方双目标定已公布）、**I48 降级为第三阶段**、**I49 并入 I52**、**基座重定向到 UnifoLM-WLA-1.0**（Apache-2.0，且其训练混合已包含 UnifoLM_G1_Dex1 + UnifoLM_WBT）。外部信息全部注明链接与检索日期（均为 2026-12-14）。

---

## 0. 方案概览

### 0.1 一句话

**在同一个 checkpoint 内，把官方计分步骤编译成"可路由、可验证、可重做"的任务计划（I52），用官方双目标定把微特征对准做成米制 3D（I53），把官方唯一合法的下半身通道 `action.pivot` 当作可重构底座来扩可达域并抗底座扰动（I54），用官方 `human_*_note` 当作干扰剧本批量造数据（I56）。**

### 0.2 参赛边界内的执行栈（v22 增量标注）

```text
离线阶段
  ├─ [新] 官方 32 份 info.json → 编译表：每任务 K 步(step text, 分值, 目标物, 后置条件判据, 目标 3D 模板)
  ├─ [新] ONI-R：按 62 条 human_*_note 生成扰动脚本（仿真批量 + 真机遥操作复刻）
  ├─ [新] 步骤标注三层：人工子集 + 官方步骤文本 + 几何/光流弱标签（夹爪事件 + 物体运动）
  ├─ [新] Affordance-Point 弱标签：ER-1 点预测 → 关键点伪标签 → 蒸馏小头
  ├─ [新] RWC 仿真：MuJoCo G1 + 升降旋转底座 → (可达性, 视角) 重构样本
  ├─ 官方 32 个 G1_Dex1_* 数据集（LeRobot v3.0, 30fps, Apache-2.0, 含 camera_params）
  ├─ [剪] WBT-SMPL 独立预训练 → 已被 WLA-1.0 训练混合吸收（见 §2.7）
  └─ 同一 checkpoint 的辅助头：
       ├─ router（指令 → task_id + 置信度）
       ├─ progress（每步达成概率 p_k）+ verifier（后置条件成立与否）
       ├─ affordance-point（当前步目标特征 3D）
       ├─ [v21·I50'] Metric3D（官方标定 + FK 校验）
       └─ [v21·I48·降级] GTO 事件（握持/接触确认，保护已得分）

评测阶段（每机器人一个端口，端口间 episode 状态严格隔离）
  evaluator → WS 8765..8765+N-1 → per-port adapter（shape/dtype/token/时间戳/延迟分桶）
  → 同一 G1 generalist checkpoint（6B 基座 + 上述辅助头 + MMDiT flow 动作专家）
      ├─ 动作专家：动作 chunk（horizon 由接口 action_chunk_size 截断）
      ├─ I52：router → 步骤计划 → progress/verifier → 步骤条件动作 → 撤销则重做（限次）
      ├─ I53/I50'：3D 目标点 + 度量深度 → 抓取/插入/挂接的闭合对准
      ├─ I54：探针门控的底座重构（yaw/height）+ 底座扰动后的视觉重锚
      ├─ 动作整流：关节限位、速度/加速度、工作空间钳制、pivot 安全域
      └─ 审计摘要（不保存原始图像）
```

### 0.3 "单模型"边界（明确声明）

- 在线动作只来自**同一个 checkpoint 的同一个动作专家**，输入为 (指令, 步骤 token, 目标 3D, 深度)。
- "任务路由"是**网络内部的条件化**（router 输出 task embedding + 步骤 token），**不是多模型调度**；编译表是静态数据（类似 prompt 模板），不是第二个模型。
- 辅助头（router/progress/verifier/point/depth/GTO）共享主干或以轻量旁路挂在同一服务进程内，属于"同一模型的不同头"，与 v21 的"单模型"口径一致。
- 若组委会采更严解释（一切辅助头都必须并入同一端到端 checkpoint），备用方案：把 progress/verifier/point/depth 蒸馏为 action expert 的条件输入（FiLM 调制），服务面只暴露一个 checkpoint 的前向。

### 0.4 相对 v21 的四个结构性变化

| 变化 | v21 | v22 | 依据 |
|---|---|---|---|
| 主押注 | 证据质量（GTO + Stereo3D） | **计分结构 + 交互结构（SC-VLA）** | 榜单分解：步骤分≈1.34×成功率；官方步骤表与干扰剧本公开 [S30][S34] |
| 基座 | UnifoLM-VLA-0（NC，待书面确认） | **UnifoLM-WLA-1.0（Apache-2.0，6B，训练混合已含 G1_Dex1 + WBT）** | [S38][S39][S46] |
| 深度 | 自标定 λ=fB（必需） | **官方 K/R/T 已知，自标定降级为在线校验** | [S35] |
| 可执行性 | 默认训练/评测动作空间一致 | **新增"不可执行动作掩码"**：`action.action_d435`（头相机 pan/tilt）、`action.lower_body`（腿+腰）在线不可下发 | [S37] vs [S36] |

---

## 1. 事实底座（v22；检索日期 2026-12-14）

v21 的 F25–F33 继续有效（榜单 UI Coming Soon、观测目录无力/音频/时间戳、N 连续端口、§6 可信度条款、32 个数据集公开 Apache-2.0/30fps、无 effort/torque/velocity、头部双目 rectified）。本轮新增：

| 编号 | 已核实事实 | 对方案的约束 | 来源 |
|---|---|---|---|
| F34 | `leaderboard_data.json` 返回**完整榜单 JSON**：8 个通才模型，specialist 为空；UI 仍显示 Coming Soon | "榜首<30%"已核实（29.7）；头部差距仅 9.2pp → 瓶颈是共享物理瓶颈 | [S30][S32] |
| F35 | 榜首 MolmoAct2 29.7/39.0；WALL-OSS-0.5 28.5/38.9；DreamZero 27.9/37.9；Spirit-v1.5 25.9/34.4；DM0 23.5/31.7；PI-0.5 22.8/30.6；GigaBrain-0 22.6/29.5；GR00T N1.5 20.5/28.1 | 基座选择必须以榜单为准：GR00T 退出基线；DreamZero 恢复为可选教师 | [S30] |
| F36 | **任务级解剖**（本轮离线核算）：场均 25.17/33.76；**逐任务最优路由上限 33.96/45.54**（比榜首 +4.26pp/+6.54pp）；全场失败任务 Plug In Ethernet 27.5、Unlock 28.2、Syringe 29.4；榜首最大缺口 Place Photo Frames −17.7、Disconnect Ethernet −12.1、Hang the Cup −11.1；**SS ≈ 1.34×SR**（256 格点均值） | 单 checkpoint 内做任务条件化的收益 > 任何通用能力增量；部分分是第二排名轴的真实货币 | [S30] |
| F37 | 官方 32 份 `info.json` 公开 **计分步骤**：每任务 2–5 步，分值模式 (50,50)×11、(30,30,40)×14、(25×4)×5、(20×5)×2；难度 Easy12/Medium12/Hard8；20/32 的首步为"抓/夹/挑/拿/开"类 | 计分步骤 = 一等监督信号与一等决策变量；首步达成是最高杠杆 | [S34] |
| F38 | 官方**泛化注记**：每任务 `human_1_note`/`human_4_note`（各 30/32）、`unseen_object_3`（23/32）；内容含位置移动、未见物品、**撤销机器人成果**（"折完把毛巾翻开""合上之后手动打开""拉上拉链之后拉开"）、**中途撤走**（"中途把锁拿走"）、**动底座**（T11/T25）、动态时序（T24） | 泛化 = "人类持续改写世界状态"；必须做步骤级验证与重做；干扰脚本可逐任务复刻 | [S34] |
| F39 | 官方数据集 `meta/info.json` 公开**头双目标定**：fx_L≈282.37/fx_R≈281.87、畸变、R、T（\|T\|≈58.257 mm）、`rectified: true`；腕部相机另有 color + ir1/ir2 内参 | 米制深度**无需自标定**；v21 的 R128 基本消解，新风险为评测机器人个体标定漂移 | [S35] |
| F40 | 官方数据集 `meta/stats.json`：`action.pivot`=[vx,vy,angle_z,0,0.15,0,height]，yaw∈[−0.8,0.8] rad（各任务不同），height∈[0.637,0.740] 且**下限随任务而异**（Bookshelf 0.637/Plates 0.696/Toolbox 0.700）；`action.base_command` 与其同源；`action.action_d435`、`action.lower_body` 在数据里变化但**在线不可下发**；评测端只校验 pivot 的形状/dtype | 底座是可旋转/可升降机构且**动作合法**；头相机与腰在评测时冻结 → 训练必须掩码不可执行通道 | [S36][S37] |
| F41 | **UnifoLM-WLA-1.0**：6B，Apache-2.0，公开未 gated，`config.yaml` 给出 QwenMMDiT / DiT-L / action_dim 54 / action_horizon 30 / num_inference_timesteps 4 / state_projector 120；`dataset_statistics.json` 的混合只有 `UnifoLM_G1_Dex1` 与 `UnifoLM_WBT` 两项，并附带逐维归一化统计 | 组织方 6B 基座已吸收挑战域 + WBT 语料 → **我们的 A0 预训练大部分可省**；但其动作空间 54 维必须**投影**到评测合法空间 | [S38][S39][S46] |
| F42 | **UnifoLM-ER-1-4B / ER-Flow**（Apache-2.0）：Qwen3-VL-4B 基座，5M+ 样本，含点预测/检测/2D 轨迹/3D 检测；ER-Flow 用光流提取动态区域并 VQ 离散化，预测"未来交互区域" | 可作**离线教师**：关键点伪标签 + 交互区域先验；仍维持"世界模型只离线用" | [S40][S41] |
| F43 | **HIW-500**（BitRobot×Unitree×HF，CC BY 4.0）：500+ 小时 G1 全身遥操作、真实家庭场景、头部立体 RGB + 腕部立体 IR、**161 个细粒度子任务标签 / 14.8 万条子任务标注**、含相机内外参 | 大规模**步骤级**预训练语料；同时再次证实"全链路无第三人称相机 ⇒ 无人脸通道" | [S42] |
| F44 | 新组织方数据集：`G1_Dex1_DiverseManip_{SingleArm,DualArm}_{256,128}`、单任务集（MountCamera 351 eps/389,708 frames；Stack_Block 690 eps 仿真，含 IR 与 rectified 头部双目及 camera_params） | ONI-R 与 RWC 仿真的资产/场景来源；Stack_Block 可直接做 sim 侧深度验证 | [S43][S44][S45] |

---

## 2. 创新点详细设计

## I52 Step-Credit VLA（SC-VLA）★本轮主押注

**动机**

三条证据同向：(i) 全表 256 个格点上 **步骤分 ≈ 1.34 × 成功率**，步骤分是第二排名的真实货币 [S30]；(ii) 官方把**每个任务的 2–5 个计分步骤与分值**公开写在 `info.json` 里 [S34]；(iii) 官方同时公开**人类会把成果撤销**的注记（"折完把毛巾翻开""合上之后手动打开""拉上拉链之后拉开""叠了第二个之后拿下第二个"）——一次性的 BC 策略执行完即默认世界未变，人一撤销就永久失分 [S34]。再加上逐任务最优路由的天花板 +4.26pp / +6.54pp（单 checkpoint 内可实现）[S30]，把"步骤"提升为第一类监督与决策变量，是当前信息优势最大、竞争最稀疏的方向。

**与现有方案的差异**

头部方案（MolmoAct2 / WALL-OSS-0.5 / DreamZero / Spirit-v1.5 / DM0 / PI-0.5 / GigaBrain-0 / GR00T N1.5）均为"指令 → 动作"的端到端映射 [S30]。SC-VLA 额外做四件没人做的事：
1. **指令路由**：把（可能被改写的）指令映射到 32 个任务 ID，路由到**编译进 checkpoint 的步骤计划**；
2. **步骤进度头**：输出每一步的达成概率 p_k，而不是只输出动作；
3. **步骤条件动作**：动作专家额外接受"步骤 token"，每一步有专门的行为先验（抓取类首步尤其）；
4. **后置条件验证 + 重做**：人撤销了成果时，回退到该步重做（限次）。

**【形式化】**

*步骤分解与期望得分。* 任务 t 的官方计分向量 \(\mathbf{w}_t=(w_1,\dots,w_K)\in\{20,25,30,40,50\}^K\)（K∈[2,5]），步序严格递进（先做 1 再做 2）。若步骤 k 的达成指示为 \(S_k\in\{0,1\}\)，则

\[
\mathrm{SS}_t=\sum_{k=1}^{K} w_k\prod_{j\le k} S_j,\qquad
\mathrm{SR}_t=\prod_{k=1}^{K}S_k .
\]

于是

\[
\mathbb E[\mathrm{SS}_t]=\sum_{k=1}^{K} w_k\,\Pr(S_1=\dots=S_k=1)=\sum_k w_k\,p_k^{\text{seq}}_k ,
\]

其中 \(p^{\text{seq}}_k=\Pr(S_j=1,\forall j\le k)\) 是**序贯达成概率**（不是各步独立相乘——失败会截断后续计分）。这给出明确的优化优先级：**先抬高首步达成率 \(p_1\)**（32 任务中 20 个首步是抓/夹/挑/拿/开这类高可学行为），再抬后续步的**条件**达成率。例：`(50,50)` 任务若 \(p_1=0.6\)、\(p_2|s_1=0.5\)，则 \(\mathbb E[\mathrm{SS}]=50\cdot0.6+50\cdot0.3=45\)，而 \(\mathrm{SR}=0.3\) —— **部分分是成功率的 1.5 倍**，先做首步的边际收益远高于追求完整成功。

*指令路由与编译表。* checkpoint 内置编译表 \(\mathcal P=\{(t,\{\text{step}_k\}_{k\le K_t})\}\)，来自官方 `info.json` [S34]。评测时只给一句静态指令，故需路由器：

\[
(t^\star,\;c)=\arg\max_{t\in\mathcal T}\ \mathrm{sim}\big(\phi(\ell),\psi(e_t)\big),\qquad c=\mathrm{sim}\big(\phi(\ell),\psi(e_{t^\star})\big),
\]

其中 \(\ell\) 为指令、\(\phi\) 为句向量、\(e_t\) 为任务句向量（由官方 `en_desc`/`en_name` + I49 改写体构成）。若 \(c<c_{\min}\) → **fallback**：使用通用三段式计划（reach → manipulate → verify）并关闭验证/重做，保证"路由错不比基线更糟"。

*步骤进度与验证。* 辅助头输出 \(\hat p_k\in[0,1]\)（K 维）与 \(v_k\in\{0,1\}\)（后置条件验证），训练标签来自三层标注（§3）。步骤选择：

\[
k^\*=\min\{k:\ v_k=0\ \wedge\ \hat p_k<0.5\ \wedge\ \text{(可选重做预算未超)}\}
\]

即"第一个尚未被验证完成的步骤"；已完成步骤不重做，被撤销步骤（\(v_k\) 从 1 翻 0）允许**至多 2 次**重做。

*撤销检测。* 人撤销成果表现为"步骤 k 的后置条件从成立变为不成立"。后置条件判据按步骤类型实例化：挂杯→(杯把位置 ∈ 挂点邻域) ∧ (夹爪空)；拉链→(拉链头与起点距离 > 阈值) ∧ (包口闭合)；折叠→(轮廓高度/宽度比变化) ；底座扰动→(场景全局位移)。这些判据全部依赖 Metric3D 的度量坐标与视觉几何，不依赖人脸。

**技术可行性**

中高。难点是**步骤标签**：人工逐 episode 标注 2–5 步（32 任务 × 30–50 ep ≈ 1000–1600 ep，按 3 min/ep 约 50–80 h）+ 几何/光流弱标签扩量 + HIW-500 的 14.8 万子任务标注做阶段 A0 的步骤先验 [S43]。路由器可先用句向量最近邻 + 改写增强，必要时用 VLM 分类头。

**所需资源**

- 编译表：32 份 JSON 解析 + 人工校验（1 人日）。
- 步骤标注：1–2 人 × 2 周（可用 VLM 预标注 + 人工修 20%）。
- 训练：router/progress/verifier 均为轻量头（挂主干 hidden state，≤200M 参数）。
- 接口：新增头不改动作目录；动作空间 54→合法空间的投影见 §4。

**落地步骤**

1. W1：编译表落库；构建 32 任务 × (原句 + 20 改写) 的路由训练/验证集（held-out 改写）。
2. W2–3：步骤标注流水线（弱标签 → VLM 预标 → 人工抽检），产出 StepBank-v1。
3. W3–4：router + progress 头训练，离线评估路由准确率与 p_k AUROC（E74/E75）。
4. W4–5：动作专家接入步骤 token（FiLM / prefix），与 BC 基线做同数据对照。
5. W6–7：接入 verifier + 重做（先只在高价值且可判步骤上开：分值 ≥30 且判据可靠），限次与超时预算。
6. W8+：ONI-R 的"撤销类"剧本上做专项消融（E77）。

**风险**

- **R137（关键）**：步骤监督可能换来"更慢更啰嗦"。缓解：重做限次；验证只对高价值步骤开启；延迟分桶 + p99 门控（§6 §8）；新增模块可整体关闭以复现基线。
- **R138**：路由误判连坐。缓解：置信度门 + fallback + 路由准确率门控（E74）。
- **R141**：步骤标签噪声（弱标签错分步会直接教错进度头）。缓解：人工抽检 ≥20%，弱标签只用于"粗分段"，标签来源分层训练。

---

## I53 Affordance-Point 3D：微特征的米制定位

**动机**

全场公认做不好的三件事——Plug In Ethernet（最优 27.5）、Unlock（28.2）、Syringe Water Transfer（29.4）——以及榜首的三个最大缺口——Place Photo Frames（−17.7）、Disconnect Ethernet（−12.1）、Hang the Cup（−11.1）——**全部是"对准一个毫米级特征"**（网口、锁孔、注射嘴、挂点、支架、架上标记位）[S30][S34]。这类失败不是"看不懂任务"，而是"接近高度/角度差几毫米到几厘米"。而官方已公布双目标定 [S35]，米制深度**无需自标定**。

**【形式化】**

关键点头输出当前步目标特征在**头相机系**的 2D 关键点 \(u=(u,v)\)；由官方标定与视差得深度 \(Z=\lambda/d\)，\(\lambda=f_x B\approx 282.37\times0.058257\approx 16.45\ \mathrm{px\cdot m}\)（校准自 [S35]）。再经手眼标定（头相机系→基座系，名义 URDF + FK 修正）得到基座系 3D 点 \(\mathbf p_{base}\)，供 EE 闭合对准：

\[
\Delta \mathbf p = \mathbf p_{base}-\mathbf p_{ee},\qquad
\mathbf v = K_{\mathrm{grasp}}\,\Delta \mathbf p+\omega_{\mathrm{grasp}}(\Delta R),
\]

\(\mathbf v\) 作为动作专家的附加条件（把"该往哪走"显式写进状态，而不是让网络从像素里猜）。

**与现有方案的差异**

不做通用 3D 感知/点云，只做**每任务 1–3 个决定成败的小特征**（挂点、网口、盖螺纹、铰链、标记位）。标签用 ER-1 的点预测能力离线产出伪标签，再蒸馏到小关键点头 [S40][S41]——**用组织方公开模型做离线教师，在线不依赖它**。

**技术可行性**

中。瓶颈：伪标签质量（ER-1 的点预测是否落在 G1 视角的特征上需实测）、手腕相机遮挡（关键点常在桌面深处，只能靠头双目）。

**所需资源**：1 张 GPU 做伪标签生成（32 任务 × 各 200 帧 ≈ 6.4k 帧）；关键点头（HRNet/热图头 ≤ 50M）训练 1–2 天；Metric3D 推理 ≤30 ms（见 §6 误差预算）。

**落地步骤**：① 官方数据集上跑 ER-1 点预测，人工核 200 帧确定可用性；② 生成伪标签并人工修 10%；③ 训练关键点头；④ 与 Metric3D 合成 3D 点；⑤ 按任务逐个接入对准闭环（先 Plug In Ethernet / Unlock / Hang the Cup）；⑥ 每步过 E78。

**风险**：**R143** 伪标签系统性偏移（教师在 G1 视角失效）→ 缓解：人工核验门槛 + 关键点热图置信度门（低于阈值退回纯视觉抓取）。

---

## I54 Reconfigurable Base（RWC）：底座重构与底座扰动重锚

**动机**

在线动作目录里 `action.pivot[7]` 是**唯一**的下半身通道 [S37]；数据统计显示它**真的在动**：yaw 在各任务都有 ±0.8 rad 的行程，height 上限 0.740 恒定而**下限随任务不同**（Bookshelf 0.637 / Plates 0.696 / Toolbox 0.700 / FoldTowel 0.649）——采集者在按任务"调台面高度" [S36]。更关键的是官方泛化注记明写人类会"**动底座**"（T11 "抓取电池之前动底座"、T25 "放了第一个马上放第二个挪一下底座"）[S34]：底座是评测中被允许甚至被鼓励改变的对象。三条战术：

1. **可达域重构**：目标 3D 点在当前 (yaw, height) 下不可达或灵巧度差 → 重构底座把目标送进灵巧区；
2. **视角重构**：底座 yaw 旋转带动头部双目转向，等于免费换一个观测视角（双目标定已知，深度随视角变化仍成立）；
3. **扰动重锚**：底座被推歪后，基座系↔桌面系映射失效 → 视觉重定位桌面/关键物，重估变换并更新度量坐标系。

**【形式化】**

底座状态 \(b=(\theta,h)\)（yaw、height）。给定目标 3D 点 \(\mathbf p\)（§I53/I50'），以 G1 URDF + 底座变换构造可达性：

\[
(b^\*,h^\*)=\arg\min_{b\in\mathcal B_{\mathrm{safe}}}\Big[\underbrace{\max(0,\,m(b,\mathbf p))}_{\text{不可达惩罚}}+
\lambda_v\big(1-\mathrm{vis}(b,\mathbf p)\big)+\lambda_m\|\Delta b\|^2\Big],
\]

\(m(b,\mathbf p)\) 为可达裕度（IK 残差/可操作度），\(\mathrm{vis}\) 为头双目中目标点的可见性（深度图遮挡计数），\(\Delta b\) 为重构代价（动作平滑/时长）。\(\mathcal B_{\mathrm{safe}}\) 由探针结果与限位决定。

**探针门控（必做，因语义未公开）**

| 探针 | 操作 | 判据 | 结论 |
|---|---|---|---|
| P1 | `angle_z` 施加 ±0.05 rad 持续 10 步 | 画面整体旋转量 / `observation.state.lower_body[12:15]`（腰）变化 | 腰 yaw 语义 or 底盘 yaw 语义 |
| P2 | `height` 施加 +0.02 | 桌面水平线/目标点竖直位移 | 升降通道是否生效 |
| P3 | 同时给 `lower_body` 通道 | 观测是否变化 | 确认 lower_body 在线不可控 |

- 若 P1 显示**腰**响应 → RWC 降级为"腰部重构"（幅度小、收益低），仍可服务可达性与视角，但**不用于大幅转向**；
- 若 P1 显示**底盘**响应 → 启用完整 RWC；
- 若两者都无响应 → RWC 整体关闭，pivot 始终输出安全默认值。

**安全默认值**（探针前必须输出）：`vx=vy=0, angle_z=0, height=0.7384`（HangCup 的 height 均值 0.7384）[S36]。

**与现有方案的差异**：头部方案几乎只用双臂；把 `action.pivot` 视为"可度量的重构自由度"并配探针、限幅、收益判据，是增量而非噱头。**它同时是一个"抗干扰"机制**（底座被推歪后能恢复），而不是只做"够得更远"。

**技术可行性**：中低（语义未公开是硬风险）。仿真侧可用 MuJoCo G1 + 自建升降旋转底座做 (b, 目标) 样本 [S28]；真机侧靠探针 + 少量试错。

**风险**：**R139**（关键）pivot 语义/限位未知，可能触发平台拒绝、抖动或被评审视为异常交互 → 缓解：默认关闭、探针优先、小幅低速、限速与限幅、失败即整体关闭；**R140** 底座被推歪的重锚失败 → 保守策略：检测到场景整体位移后先暂停动作、重定位，失败则保持当前姿态并等待（保步骤分不倒退）。

---

## I56 ONI-R（Official-Notes Interference Replay）：把官方干扰注记做成数据引擎

**动机**

F38 的 62 条 `human_*` 注记就是评测方的干扰剧本 [S34]，包含五类：位置移动、未见物品替换、**成果撤销**、中途撤走、**动底座**，外加动态时序（传送带）。常规做法是"随机加干扰物"，而 ONI-R 是**逐任务复刻剧本**。

**机制**

1. 解析 32 份 `info.json` → 每任务 0–2 条人类剧本 + 1 条未见物品描述；
2. 每条剧本编译成**可执行扰动脚本**（物体位姿偏移量、撤销动作、移除动作、底座位移、时序触发条件）；
3. 仿真侧：MuJoCo G1 + 官方轨迹回放 + 脚本注入（批量、可重复、可按分值权重采样）；真机侧：遥操作员按脚本执行（用于撤销/折叠/拉链等仿真保真度差的情形）；
4. 采样分布按**官方权重**倾斜（撤销类在官方注记中占比最高：折毛巾/文具盒/拉链/碗/药瓶盖等 ≥ 8 条）；
5. 每个扰动样本携带"被撤销的步骤 id"标签 → 直接训练 verifier 的撤销检测（§I52）。

**与现有方案的差异**：数据引擎的**任务清单来自官方**而非研究者猜测；这使 ONI-R 成为"按评测方剧本训练"的最短路径，且天然与步骤分对齐（撤销第 2 步直接损失该步分值）。

**技术可行性**：高（仿真侧 W1–W2 即可搭；真机侧依赖 HARP-Recovery 采集窗口）。

**风险**：**R142** 仿真对"撤销"类（折叠/拉链/盖子）物理保真度低 → 缓解：撤销类以真机为主、仿真只做粗扰；**R144** 扰动过强导致策略过度保守（遇人即停）→ 缓解：扰动采样带"无干预"对照，HARP 的让行阈值按组保形校准。

---

## I55 IMP（Intent-Motion Proxy）：用运动签名替代人脸

**动机与证据化关闭**

全链路无脸：评测只有 4 路机载相机 [S37]；官方数据无第三视角 [S6][S35]；组织方最新野外集 HIW-500 同样只有头/腕相机 [S43]；`human_*_note` 描述的是物体级扰动而非社交场景 [S34]。因此**"面部表情识别"不能作为在线输入**。

**机制（替代方案）**

- 在线特征：腕部/头相机中的**手部运动签名**（接近速度、轨迹平滑度/犹豫、撤回方向）、与目标的距离、GTO 接触事件强度、场景突变幅度；
- 标签：ONI-R 自采数据中标注"干预类型（移动/撤销/撤走/动底座）× 意图强度（快/慢、持续/一次性）"；若自采时用第三视角录像且画面含人脸，可用 FER 作为**可选弱标签**（仅辅助，不进主干）；
- 消费方：HARP 让行/恢复/重做决策的附加特征；不影响主线。

**风险**：**R145** 行为特征与 GTO/视觉特征高度相关，收益边际；缓解：硬门控——E80 消融 <1pp 即删除。

---

## I50' Metric3D（v21·I50 升级）：官方标定 → 自标定降级为校验

- **变化**：官方 `meta/info.json` 已给出 K_L/K_R、畸变、R、T（baseline 58.257 mm）、`rectified: true` [S35]，故 \(Z=fB/d\) 的 \(\lambda\approx16.45\ \mathrm{px\cdot m}\) **已知**；v21 的"FK 自标定"从**必需**降为**在线校验**（验证评测机器人个体标定漂移）。
- **保留的消费者**：工作空间钳制、障碍裕度、目标 3D 跟踪（I53）、底座可达性判定（I54）。
- **新风险 R141'（标定漂移）**：评测机器人若为不同个体/装配，\(\lambda\) 与外参会偏 → 在线用"夹爪可见点 + FK"做尺度校验，若与官方标定偏差 >10% 则整体降级为单目深度估计，并记录审计。

## I48' Ghost-Torque（降级为第三阶段）

榜单证据显示失败模式集中在**对准/时序/被撤销**，而非接触检测 [S30]；且 GTO 依赖位置流残差，精度上限受执行器差异影响（R127 未解）。故 v22 把 GTO 从"主押注"降为**第三阶段**，保留两项用途：(a) **握持确认 → 保护已得分步骤**（避免松手丢掉已完成步骤的分值）；(b) HARP 的接触证据。其 MuJoCo 扰动注入管线仍可复用为 ONI-R 的物理扰动生成器。

## I49' Speak-Back（并入 I52）

TTS→ASR 回译改写的真正价值在 v22 变成**保证指令路由在措辞变化下不炸**（而非泛化动作模型）：路由训练集直接用改写体构造，held-out 改写即路由鲁棒性测试（E74）；动作模型的措辞鲁棒性作为次级消融。

## I46'' 基座重定向（v22 修订）

| 角色 | v21 | v22 | 理由 |
|---|---|---|---|
| 主基座 | UnifoLM-VLA-0（CC BY-NC-SA，待书面确认） | **UnifoLM-WLA-1.0（6B, Apache-2.0）** | 榜单生态最强基座；Apache-2.0 消除 R130；训练混合已含 `UnifoLM_G1_Dex1` + `UnifoLM_WBT` [S38][S39][S41][S46] |
| 轻基座 | WALL-OSS-4B | **WALL-OSS-0.5（榜二, 3B）** | 榜二实测 28.5/38.9，是最省算力的强对照 [S30] |
| 复现上限 | GR00T N1.5 对照 | **MolmoAct2（榜一, 29.7/39.0）** | 必须复现榜一，否则无法判断 SC-VLA 是否真的超过"最强公开方案" [S30] |
| 可选教师 | 已移除 DreamZero | **恢复 DreamZero（榜三 27.9/37.9）** | 按榜单证据纠正 U21 判断；仅作离线教师，许可需注意 |
| 离线世界模型 | WMA-0（待甄别） | **ER-Flow（Apache-2.0）** | 动态区域预测可作"交互区域"先验；仍只离线用 [S40][S42] |
| 感知教师 | — | **UnifoLM-ER-1-4B（Apache-2.0）** | 点预测/检测/轨迹预测，用于 I53 伪标签 [S41] |

**动作空间投影（工程必做）**：WLA-1.0 `config.yaml` 给出 `action_dim=54, action_horizon=30, num_inference_timesteps=4, state_projector input_dim=120` [S39]。评测接口只接受 `left_arm/right_arm(7) + gripper(1+1) + pivot(7)`（或 EE 6+6）[S37]，故需：(a) 54→合法维度的**通道映射表**（由官方数据键位 + 代码核对确定，W1 交付，逐维单测）；(b) horizon 30 → 接口 `action_chunk_size`（建议 8–16）并做**重规划频率**扫描；(c) `num_inference_timesteps=4` 是低延迟流解码，利于 §6 延迟预算。

## I51' Homestead → A0+（阶段合并，剪枝独立 WBT 预训练）

WLA-1.0 的 `dataset_statistics.json` 显示其训练混合已包含 `UnifoLM_WBT` 与 `UnifoLM_G1_Dex1` [S39]——**v21 计划的独立 WBT-SMPL 阶段预训练已被上游吸收**，故 v22 把它从"独立阶段"降为"可选补充微调"（省 2–3 周算力），转而把 A0 预训练用在 **HIW-500 的子任务标注**（步骤级先验，v21 没用上的新语料）[S43]。

---

## 3. 数据方案（v22）

| 数据集 | 规模 | 内容 | 服务 |
|---|---:|---|---|
| （官方）32× G1_Dex1_* | 32 任务 ≈ 32k ep / 169 h | 位置类通道 + 头双目（校正）+ 腕部；含 camera_params | I52/I53/I50' 基础 |
| （新）StepBank-v1 | 1000–1600 ep（人工标注）+ 全量弱标签 | 每帧的步骤 id、步骤达成、二值撤销标记 | I52 |
| （新）ONI-R-Sim | 32 任务 × 62 剧本 × N 变体（目标 6–10k ep） | 官方剧本的仿真复刻；带"被撤销步骤 id" | I52/I56/I55 |
| （新）ONI-R-Real | 200–400 ep（遥操作员按剧本执行） | 撤销/折叠/拉链等仿真保真度差的类别 | I52/I56 |
| （新）RWC-Sim | MuJoCo G1 + 升降旋转底座，2–5k ep | (base yaw,height) × 目标可达性/可见性标签 | I54 |
| （新）Affordance-Point | 6.4k 帧伪标签 + 1.2k 帧人工修 | 关键点 2D + 3D（Metric3D 合成） | I53 |
| （新）RouterSet | 32 × (1 原句 + 20 改写) = 672 条 | 路由训练 + held-out 改写测试 | I52 |
| （外部）HIW-500 | 500+ h，14.8 万子任务标注 | 步骤级预训练（身体/长程/野外场景） | I52 A0+ |
| （沿用）HARP-Recovery / Harm-Negatives | v20/v21 | 人为干扰与危险负例 | I41–I43 |

---

## 4. 训练策略（v22）

```text
A0' [新·精简]  步骤级预训练：HIW-500 子任务标注（14.8 万条）→ 步骤 token 与进度先验（省掉独立 WBT 阶段）
A0  [沿用]     官方 32 任务 BC（以 WLA-1.0 为主基座，WALL-OSS-0.5 为轻对照）
A1  [新]       步骤监督：StepBank-v1（人工 + 弱标签）+ router 训练（改写增强）
A2  [新]       辅助多头：progress / verifier / affordance-point / Metric3D 自校验
A3  [新]       动作专家接入步骤 token（FiLM/prefix）与目标 3D 条件；重做策略（RL-free：示范回放 + 条件生成）
A4  [新]       ONI-R 联合训练：撤销检测 + 让行/重做策略（对抗样本、扰动强度分层）
A5  [沿用]     校准与部署：分组保形（GTO 阈值、让行阈值）、pivot 探针与限幅、延迟分桶
```

损失：

\[
\mathcal L_{v22}=\mathcal L_{\text{flow}}+\lambda_s\mathcal L_{\text{step-seq}}+\lambda_v\mathcal L_{\text{verifier}}+\lambda_a\mathcal L_{\text{point}}+\lambda_d\mathcal L_{\text{depth-cons}}+\lambda_g\mathcal L_{\text{gto}}+\lambda_r\mathcal L_{\text{router}},
\]

其中 \(\mathcal L_{\text{step-seq}}\) 用**序贯达成**标签（不是逐帧独立多标签），与 §I52 的期望得分分解一致；\(\mathcal L_{\text{verifier}}\) 的撤销样本权重更高（官方注记里撤销类占比最高）。

**动作空间与掩码（工程硬要求）**

1. **不可执行通道掩码**：训练时把 `action.action_d435`（头相机 pan/tilt）与 `action.lower_body`（腿+腰）在损失中**降权为 0**，并把其状态变化作为**不可控扰动**做鲁棒化（让策略对头相机/腰的偏移不敏感）；评测期只输出合法通道 [S37][S36]。
2. **54 维 → 合法维投影**：按官方键位建立映射表并逐维单测（均值/方差/量纲对齐用 `dataset_statistics.json` 的逐维归一化统计做交叉验证）[S39]。
3. **pivot 输出策略**：探针通过前输出安全默认；通过后按 RWC 的限速限幅输出。

---

## 5. 运行伪代码（v22）

```python
class Policy:
    # ---- 初始化：编译表、路由头、进度头、验证头、点头、深度、RWC 探针状态 ----
    def get_action(self, obs):
        t0 = monotonic_ns()
        s = self.sessions[self.port_id]          # 端口级 episode 状态隔离
        s.push(obs)                               # 评测端按 obs_delta_indices 堆叠后的历史

        lang = obs["observation.language"]

        # (1) 指令路由 → 任务 ID + 置信度（编译表在 checkpoint 内）
        tid, conf = self.router(lang, s.lang_hist)
        plan = self.step_table[tid] if (tid is not None and conf >= self.route_min) else GENERIC_PLAN
        routed = plan is not GENERIC_PLAN

        # (2) 步骤进度 + 后置条件验证（含"撤销"翻转检测）
        feat = self.encode(obs, s)                       # 主干视觉+本体特征
        pk = self.progress_head(feat, plan)              # [K] 每步达成概率
        vk = self.verifier(feat, plan, s.credit_ledger)  # [K] 后置条件是否仍成立
        k = self.choose_step(pk, vk, plan, s.redo_budget)  # 第一个未完成步；允许至多 2 次重做

        # (3) 当前步目标特征 3D（Metric3D + affordance-point）
        depth = self.depth(obs) if self.metric3d_ok else None
        pt3 = self.point_head(obs, plan.target_spec[k], depth)   # 基座系 3D 点（含置信度）

        # (4) 动作：唯一动作专家，条件 = (指令, 步骤 token, 目标 3D, 深度)
        chunk = self.model.predict(
            images=obs_images, state=obs_state, lang=lang,
            step_token=plan.tokens[k], point=pt3, depth=depth,
            redo=(s.redo_count[k] > 0),
        )

        # (5) 可重构底座（探针门控；未通过则输出安全默认）
        pivot = self.rwc.command(chunk=chunk, pt3=pt3, depth=depth, plan=plan,
                                 probe_ok=self.probe_state.ok)

        # (6) 整流与校验
        chunk = self.kinematic.sanitize(chunk, depth=depth, plan=plan)
        self.validator.validate(chunk, self.metadata)    # shape/dtype/token/限位
        s.cmd_hist.append(chunk)                          # 供 GTO/残差观测使用
        self.audit.record(task=tid, step=k, p=pk.tolist(), v=vk.tolist(),
                          pivot=pivot[:3].tolist(), latency_ns=monotonic_ns() - t0)
        return {
            "meta.token": self.token,
            "action.left_gripper":  chunk.left_gripper.astype(np.float32),
            "action.right_gripper": chunk.right_gripper.astype(np.float32),
            "action.pivot":         pivot.astype(np.float32),
            "action.left_arm":      chunk.left_arm.astype(np.float32),
            "action.right_arm":     chunk.right_arm.astype(np.float32),
        }
```

```python
class RWC:
    """可重构底座：探针 → 安全默认 → 限幅重构 → 扰动重锚。"""
    SAFE = np.array([0, 0, 0, 0, 0.15, 0, 0.7384], dtype=np.float32)   # 数据集安全默认 [S36]

    def command(self, chunk, pt3, depth, plan, probe_ok):
        if not probe_ok:
            return self.SAFE.copy()
        b = self.current_base()                    # (theta, h) 估计
        if self.base_disturbed():                  # 场景全局位移检测
            self.reanchor()                        # 视觉重定位 → 更新度量坐标系
            return self.SAFE.copy()                # 重锚期间不动作
        b_star = self.optimize(b, pt3, depth)      # §I54 目标函数
        return self.clip_and_rate(b_star, b)       # 限速限幅

    def probe(self):                              # 首次评测时段执行一次
        # P1: angle_z ±0.05 × 10 步 → 看画面旋转/腰关节变化
        # P2: height +0.02 → 看桌面竖直位移
        # P3: lower_body 写入 → 确认不可控
        return ProbeResult(kind="base_yaw" | "waist_yaw" | "none")
```

---

## 6. 推导

**(D1) 步骤分的最优投入顺序。** 由 \(\mathbb E[\mathrm{SS}_t]=\sum_k w_k p^{\text{seq}}_k\) 与 \(\mathbb E[\mathrm{SR}_t]=p^{\text{seq}}_K\)：在一个 `(30,30,40)` 任务上，若把首步概率从 0.5 提到 0.7（其余条件概率不变），则
\(\Delta \mathbb E[\mathrm{SS}]=30\times0.2\times(1+0.5\times0.5+0.5\times0.5\times0.5)\approx 30\times0.2\times1.75=10.5\) 分，而把末步条件概率从 0.4 提到 0.6 只带来 \(40\times0.5\times0.5\times0.2=2.0\) 分。**结论：首步（抓/开）优先。** 这也解释了为什么"抓取类首步"是 32 个任务里 20 个的共同入口，值得专门建模与专门验收。

**(D2) 米制深度的误差预算（用官方标定实算）。** \(f_x=282.37\) px，\(B=58.257\) mm ⇒ \(\lambda=f_xB=16.45\ \mathrm{px\cdot m}\)。视差误差 \(\sigma_d=0.25\) px 时：

\[
\sigma_Z=\frac{Z^2\sigma_d}{\lambda}
\]

| Z (m) | 视差 d (px) | \(\sigma_Z\) (mm) |
|---:|---:|---:|
| 0.4 | 41.1 | 2.4 |
| 0.6 | 27.4 | 5.5 |
| 1.0 | 16.4 | 15.2 |

桌面任务工作距离 0.4–0.8 m ⇒ 标称 2–9 mm 精度，**足以支撑 I53 的亚厘米级对准**；但 JPEG q95 与弱纹理会抬高 \(\sigma_d\)（E69 专项测量，若 \(\sigma_d>0.5\) px 则 0.8 m 处退化到 >19 mm，届时 I53 需依赖近距离腕部相机或降低精度目标）。

**(D3) 任务路由的天花板与可行收益。** 逐任务最优路由上限 33.96/45.54，榜首 29.70/39.00（+4.26/+6.54）[S30]。若路由器准确率 \(a\) 正确、否则回退基线（假设基线等价榜首），期望成功率 ≈ \(a\times\)（路由收益）+（1−a）\(\times\)（0）：

\[
\Delta \mathrm{SR}\approx a\times 4.26\text{pp}
\]

⇒ 要拿到一半收益需 \(a\approx 50\%\)，要拿到 80% 需 \(a\approx 75\%\)。**因此路由器的门槛必须设成硬门（E74：held-out 改写上 ≥90% 才启用路由增强），否则 SC-VLA 的理论收益会被路由误差吞掉。** 这直接决定了 R138 的严重性。

**(D4) 底座重构的可行域。** 关节臂 + 固定站位时，桌面远端目标常落在肩部可达角之外；底座 yaw 每转 \(\Delta\theta\)，目标方位角变化 \(\Delta\theta\)，配合 head 双目的水平视场（头双目基线 58.257 mm、焦距 282.37 px ⇒ 水平 FOV ≈ 2·atan(320/282.37) ≈ 97°）[S35]，**旋转底座同时改变可达角与观测角**，两者叠加是 RWC 的主要收益来源；反之 height 通道（0.637–0.740，即约 10 cm 行程）主要改善垂直可达与遮挡。数据里"下限随任务而异"（Bookshelf 0.637 最低）[S36] 提示高/低目标场景确实用到了这段行程。

---

## 7. 正确性与退化论证

**能保证**
- 全部新增能力都在官方观测目录内实现（RGB 4 路 + 位置/EE/夹爪 + 语言），不引入任何越权输入；动作输出严格限于官方动作目录 [S37]。
- SC-VLA / I53 / I54 / I56 均可**整体关闭**并退化为 v21 状态（BC + HARP 纯视觉证据 + 硬限位 + pivot 安全默认）；关闭后可用同一批种子复现基线。
- 编译表、路由、步骤标签均可溯源到官方 JSON 与自采标注，无隐性来源。

**不能保证**
- 路由在完全改写的指令下可能失效（E74 门控 + fallback）。
- `action.pivot` 的评测期语义未经证实；RWC 在探针通过前不启用。
- 官方标定到评测机器人的个体漂移未知（在线 FK 校验 + 降级）。
- 步骤监督的净收益需在同基线、同数据的对照下证明（E76），否则不能作为主押注提交。

---

## 8. 实验设计 E-U22（预注册）

| 门 | 指标 | 预注册目标 | 不达标处置 |
|---|---|---|---|
| E74 | 指令路由：held-out 改写 top-1 准确率 / 置信度校准 | top-1 ≥ 90%，ECE ≤ 0.05；低于阈值则关闭路由增强 | 关闭路由，SC-VLA 退回通用计划 |
| E75 | 步骤进度：逐步 AUROC / 序贯达成 AUROC | 逐步 AUROC ≥ 0.85；序贯 ≥ 0.80 | 只保留首步头（收益最大处，见 D1） |
| E76 | 端到端（32 任务 + 5 类泛化）：BC vs +SC-VLA vs +SC-VLA+Point | 平均步骤分 **+3pp**、平均成功率 **+2pp**（对同基线 BC）；最差任务不回退 | 未达标则仅保留 I49+I51，SC-VLA 降级 |
| E77 | 撤销类专项（ONI-R undo 子集）：撤销后步骤分保留率 | 保留率 ≥ +8pp vs BC；重做次数 ≤2/步 | 关闭重做（只保留验证） |
| E78 | Affordance-Point：关键点误差（头相机 px / 3D mm）与三项失败任务收益 | 头相机 ≤ 8 px / ≤ 15 mm；Plug In Ethernet、Unlock、Place Photo Frames 各 +5pp | 保留点预测但禁用 3D 硬对准 |
| E79 | RWC：探针判定、限幅合规率、重构收益、扰动恢复率 | 探针判定唯一；限幅违规 0；可达受限任务 +2pp；底座扰动恢复 ≥ 70% | 整体关闭 RWC |
| E80 | IMP 消融 | 相对无 IMP 的步骤分 < +1pp 即删除 | 删除 I55 |
| E81 | 延迟与交互规律性（§6 公开展示项） | p99 延迟相对 BC 不劣化 > 15%；动作统计规律性无退化 | 降低分辨率/关闭深度/减小组数 |
| E82 | 许可与来源回归 | WLA-1.0/ER（Apache-2.0）、HIW-500（CC BY 4.0）、官方数据（Apache-2.0）、MIT/MuJoCo 组件清单 100% 可溯 | 不合规组件不进提交链 |

### 8.2 本轮已完成的离线核算结果（真实输出）

**(1) 榜单全表解剖**（源：[S30]，脚本按 8 模型 × 32 任务重算）：

| 任务 | 场均SR | 最优SR | 最差SR | 榜首SR | 榜首SS | 场均SS | 最优模型 |
|---|---:|---:|---:|---:|---:|---:|---|
| Plug In Ethernet | 17.7 | 27.5 | 9.2 | 27.5 | 36.2 | 23.7 | MolmoAct2 |
| Unlock | 20.1 | 28.2 | 6.3 | 23.5 | 30.9 | 26.9 | PI-0.5 |
| Spell robot | 21.8 | 34.0 | 14.4 | 28.6 | 37.6 | 29.3 | WALL-OSS-0.5 |
| Organize Stationery | 22.5 | 33.1 | 9.1 | 30.9 | 40.6 | 30.1 | WALL-OSS-0.5 |
| Open Pill Bottle | 22.7 | 30.1 | 11.7 | 28.6 | 37.5 | 30.5 | WALL-OSS-0.5 |
| Hang the Cup | 23.0 | 38.4 | 9.0 | 27.3 | 35.8 | 30.8 | DreamZero |
| Pick Out Battery | 23.3 | 30.0 | 16.2 | 23.5 | 30.8 | 31.2 | Spirit-v1.5 |
| Zip Up | 23.4 | 33.4 | 13.6 | 33.4 | 43.9 | 31.3 | MolmoAct2 |
| Pack Phone | 23.9 | 31.9 | 16.9 | 27.4 | 36.0 | 32.1 | DreamZero |
| Organize Pencil Case | 24.1 | 30.3 | 12.9 | 24.9 | 32.8 | 32.4 | DreamZero |
| Fold Towel | 24.1 | 32.1 | 16.7 | 27.2 | 35.7 | 32.3 | WALL-OSS-0.5 |
| Stack Bowls | 24.1 | 36.3 | 11.3 | 29.3 | 38.5 | 32.3 | Spirit-v1.5 |
| Arrange Test Tubes | 24.1 | 34.4 | 14.7 | 28.9 | 38.0 | 32.4 | WALL-OSS-0.5 |
| Syringe Water Transfer | 24.6 | 29.4 | 19.0 | 27.9 | 36.6 | 32.9 | PI-0.5 |
| Pack Bag | 25.3 | 31.4 | 16.4 | 28.8 | 37.8 | 33.9 | DM0 |
| Plug Charger | 25.6 | 38.2 | 16.5 | 30.5 | 40.1 | 34.3 | WALL-OSS-0.5 |
| Store Racket | 25.6 | 34.2 | 20.3 | 28.5 | 37.4 | 34.3 | DreamZero |
| Toolbox Storage | 25.8 | 30.7 | 22.8 | 30.7 | 40.3 | 34.6 | MolmoAct2 |
| Clear Plates | 25.9 | 34.4 | 18.1 | 32.7 | 43.0 | 34.8 | GR00T N1.5 |
| Organize Tools | 25.9 | 37.2 | 19.1 | 37.2 | 48.9 | 34.7 | MolmoAct2 |
| Pack the Doll | 26.1 | 37.0 | 15.3 | 37.0 | 48.6 | 35.0 | MolmoAct2 |
| Organize Bookshelf | 26.6 | 33.0 | 19.8 | 33.0 | 43.4 | 35.7 | MolmoAct2 |
| Disconnect Ethernet | 26.8 | 33.4 | 21.3 | 21.3 | 28.0 | 36.0 | Spirit-v1.5 |
| Fruit Sorting | 27.0 | 35.5 | 18.2 | 31.8 | 41.7 | 36.2 | DreamZero |
| Color Arrangement | 27.1 | 37.3 | 11.4 | 37.3 | 49.0 | 36.3 | MolmoAct2 |
| Remove Pinned Note | 27.3 | 40.3 | 13.3 | 33.8 | 44.3 | 36.7 | WALL-OSS-0.5 |
| Fruit Basket Collection | 27.8 | 32.4 | 23.6 | 27.9 | 36.6 | 37.3 | DM0 |
| Store Earphones | 27.9 | 32.3 | 23.3 | 27.7 | 36.4 | 37.4 | Spirit-v1.5 |
| Place Photo Frames | 28.0 | 42.0 | 17.6 | 24.3 | 31.9 | 37.5 | DreamZero |
| Paper Cup Stacking | 28.0 | 35.3 | 18.0 | 35.3 | 46.3 | 37.6 | MolmoAct2 |
| Conveyor Food Sorting | 29.1 | 37.5 | 17.1 | 32.3 | 42.4 | 39.0 | GigaBrain-0 |
| Stack Cups | 30.3 | 35.5 | 19.9 | 31.4 | 41.3 | 40.6 | Spirit-v1.5 |

汇总：场均 25.17/33.76；榜首 29.70/39.00；**逐任务最优路由 33.96/45.54**（+4.26pp/+6.54pp）；SS/SR ≈ 1.341。

**(2) 官方数据集动作统计**（源：[S36]，6 个任务）：

| 数据集 | pivot yaw 范围 | pivot height 范围 | d435 pitch 均值±std | 腰 pitch 范围 |
|---|---|---|---|---|
| OrganizeBookshelf | [−0.44, 0.80] | [0.637, 0.740] | 0.995±0.017 | [0.068, 0.207] |
| PlugInEthernet | [−0.80, 0.80] | [0.663, 0.740] | 0.995±0.015 | [0.075, 0.194] |
| FoldTowel | [−0.75, 0.80] | [0.649, 0.740] | 0.971±0.050 | [0.008, 0.210] |
| ToolboxStorage | [−0.80, 0.80] | [0.700, 0.740] | 0.981±0.014 | [0.060, 0.189] |
| ZipUp | [−0.00, 0.76] | [0.644, 0.740] | 1.013±0.015 | [0.055, 0.212] |
| ArrangePlates | [−0.00, 0.80] | [0.696, 0.740] | 1.014±0.010 | [0.023, 0.216] |

结论：yaw 在所有任务都有行程；height 下限**随任务而异**（0.637–0.700）⇒ 底座是按任务调节的真实机构；d435 与腰在数据里变化但在线不可下发 ⇒ 需不可执行通道掩码。

**(3) 双目标定实算**（源：[S35]）：\(f_x=282.37/281.87\) px，\(R\) 近单位阵（偏差 <0.01），\(T=[-58.2526,-0.1675,0.5786]\) mm ⇒ \(\lambda\approx16.45\ \mathrm{px\cdot m}\)；深度误差预算见 D2。

**(4) 任务结构核算**（源：[S34]）：32 任务 = 11×(50,50) + 14×(30,30,40) + 5×(25×4) + 2×(20×5)；难度 12/12/8；30/32 任务有人类剧本（2 任务为空）、23/32 有未见物品注记；撤销类剧本 ≥ 8 条。

---

## 9. 风险登记（v22 增量；R107–R136 同 v21）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R137 步骤监督换来更慢更啰嗦（关键） | §6 延迟/规律性被扣分，净收益为负 | 中高 | 重做限次；验证只对高价值步骤；p99 门控（E81）；模块可整体关闭 |
| R138 路由误判连坐 | SC-VLA 用错步骤计划，比基线更差 | 中 | 置信度门 + fallback + E74 硬门（≥90% 才启用） |
| R139 pivot 语义未知/限位（关键） | 无效重构、平台异常、观感负面 | 中高 | 探针门控；默认安全值；限速限幅；失败整体关闭 |
| R140 底座扰动重锚失败 | 步骤分倒退 | 中 | 检测到位移先停后重锚；失败保持姿态等待（保分不倒退） |
| R141 步骤标签噪声 | 进度头教错 | 中高 | 人工抽检 ≥20%；弱标签只做粗分段；分层标签权重 |
| R142 撤销类仿真保真度低 | ONI-R-Sim 分布失真 | 中 | 撤销类以真机为主；仿真只做粗扰；两域分别评估 |
| R143 affordance 伪标签偏移 | 关键点系统性错 | 中 | 人工核验门槛 + 热图置信度门 + 退回纯视觉抓取 |
| R144 扰动过强 → 过度保守 | 遇人即停，吞吐下降 | 中 | 无干预对照样本；让行阈值按组保形；E76/E77 双门 |
| R145 IMP 边际收益低 | 占用工期无收益 | 中高 | E80 <1pp 即删；不占主线资源 |
| R146 基座模型与评测接口的动作空间不匹配 | 投影错误 → 动作尺度错 | 中 | 54→合法通道映射逐维单测；用 `dataset_statistics.json` 交叉验证归一化；投影前后动作分布 KL 检验 |
| R147 头/腰冻结导致分布偏移 | 数据里有的自由度评测时不可用 | 高 | 不可执行通道掩码 + 状态扰动鲁棒化；主动做"头相机偏转 ±10°"增强 |

---

## 10. 90 天路线（v22 修订）

- **W1–2**：规则/口径复核（榜单、32 份 JSON 全量入库）；数据 revision 固定；**WLA-1.0 权重与代码可用性核验**（config 54 维通道分解、动作专家接口、推理延迟实测）；**动作空间投影表 + 单测**；编译表 v1；基线复现 MolmoAct2/榜一水平（WALL-OSS-0.5 轻基座先跑）；router 数据集与基线（句向量最近邻）。
- **W3–4**：StepBank-v1 标注流水线启动（弱标签 → VLM 预标 → 人工）；Metric3D 管线（官方标定 + FK 校验 + q95 鲁棒性实测）；ER-1 点预测可用性抽检（200 帧）。
- **W5–6**：router/progress/verifier 头训练（E74/E75）；动作专家接入步骤 token；ONI-R-Sim 第一版（10 个任务 × 剧本）；RWC 仿真环境（MuJoCo + 底座）。
- **W7–8**：Affordance-Point 训练与 3D 合成；接入三项失败任务（E78）；ONI-R-Real 采集窗口；RWC 探针脚本与安全门（E79）。
- **W9–10**：端到端消融（E76/E77/E80/E81）；延迟分桶与动作规律性回归；部署面（N 端口、状态隔离、token、审计）。
- **W11–12**：真机 32 任务 + 五类泛化复测；按预注册门决定提交内容（SC-VLA/Point/RWC/ONI-R 各自可开关）。
- **W13+**：按门剪枝；补 WBT/DiverseManip/HIW-500 的增量微调；整理可复现实验记录与许可清单（E82）。

---

## 11. 来源（检索日期均为 2026-12-14；其余沿用 U21 同日记录）

- [S30] 榜单数据（8 个通才模型全表）：https://unibot.unitree.com/leaderboard_data.json
- [S31] 任务与参赛方式（32 任务 / 32000 episodes / 169 h / 规则手册入口）：https://unibot.unitree.com/challenges.html
- [S32] 榜单页（UI 仍 Coming Soon）：https://unibot.unitree.com/leaderboard.html
- [S33] 运行记录页：https://unibot.unitree.com/runs.html
- [S34] 官方任务 JSON（32 份；含 `score_steps`、`generalization`、难度、示例视频索引）：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json （其余 31 份同目录，slug 清单见官网 challenges.html 内联 `TASKS` 数组）
- [S35] 官方数据集 meta/info.json（head_stereo K/畸变/R/T/rectified；wrist color+ir 内参）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/info.json
- [S36] 官方数据集 meta/stats.json（action.pivot / base_command / action_d435 / lower_body / d435 统计）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/resolve/main/meta/stats.json （另 5 任务同路径）
- [S37] 官方提交仓库（README EN/ZH；example/example_policy.py、example/example_env.py、example/run_client.py、policy/）：https://github.com/unitreerobotics/unibot_submission
- [S38] UnifoLM-WLA-1.0 项目页（6B、~2500h、64 任务、ER-Flow + MMDiT flow 动作专家、头/腕相机输入）：https://unigen-x.github.io/unifolm-wla.github.io/
- [S39] UnifoLM-WLA-1.0-Base（Apache-2.0，未 gated；config.yaml：action_dim 54 / horizon 30 / DiT-L / 4 步推理；dataset_statistics.json：混合 UnifoLM_G1_Dex1 + UnifoLM_WBT）：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
- [S40] UnifoLM-ER-Flow（Apache-2.0；动态区域预测 + RVQ 离散动作）：https://huggingface.co/unitreerobotics/UnifoLM-ER-Flow
- [S41] UnifoLM-ER-1（Apache-2.0；Qwen3-VL-4B；点预测/检测/2D 轨迹/3D 检测）：https://huggingface.co/unitreerobotics/UnifoLM-ER-1
- [S42] HIW-500（BitRobot×Unitree×HF；500+h；161 子任务标签；CC BY 4.0）：https://bitrobot-foundation.github.io/humanoids-in-the-wild-500-hours/ ；https://huggingface.co/datasets/BitRobot/HIW-500-LeRobot
- [S43] G1_Dex1_DiverseManip（单臂/双臂 128/256）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_DiverseManip_DualArm_256x256
- [S44] G1_Dex1_Stack_Block（仿真，含 IR 与 rectified 头部双目及 camera_params）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_Stack_Block
- [S45] G1_Dex1_MountCamera_Dataset（351 eps / 389,708 frames）：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_MountCamera_Dataset
- [S46] 组织方模型与数据集清单 API：https://huggingface.co/api/models?author=unitreerobotics ；https://github.com/unitreerobotics/unifolm-wla （290 stars, pushed 2026-09-29）
- 继承（2026-12-13）：[S1]-[S7] 官网/HF collection/G1_Dex1_HangCup README/提交仓库；[S22][S23] UnifoLM-VLA-0（CC BY-NC-SA）；[S24][S25] UnifoLM-WMA-0；[S26][S27] WBT-SMPL；[S28] MuJoCo Menagerie unitree_g1；[M1][M2] 动量观测器。

---

## 12. 本轮结论

**最值得押注 I52 Step-Credit VLA：把官方 `info.json` 里的计分步骤编译进 checkpoint（指令路由 + 步骤进度 + 后置条件验证/重做），因为步骤分就是这场的真实货币（SS≈1.34×SR、逐任务最优路由 +4.26pp），而"人把机器人做完的事撤销"是官方亲自写下的干扰剧本；I53（官方标定支撑的米制微特征对准）负责撬动三个全场失败任务，I54（`action.pivot` 底座重构与底座扰动重锚）作为探针门控的增量，I56（官方干扰剧本重放）负责泛化轴的数据供给。**
