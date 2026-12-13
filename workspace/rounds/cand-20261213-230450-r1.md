# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。
<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v21 · SENSING×VOICE：GHOST-TORQUE + STEREO3D + 同源预训练（创新点清单 v12）

> 本产物区继承 v20 的 HARP/HCAE/UniDeploy 骨架与"官方 API 边界内才能参赛"的硬约束，本轮不新增治理层，而是给 v20 承认的短板——证据质量——补物理底座。新增 **I48 Ghost-Torque**（力矩传感灵感的换轨落地）、**I50 Stereo3D**（校正双目 + FK 尺度自标定，I37 升格）、**I49 Speak-Back**（语音合成灵感的换轨落地）、**I51 Homestead**（WBT-SMPL 同本体预训练），并把基线重定向到组织方自家 UnifoLM-VLA-0。I41–I47 逐条给升级注记；v20 的执行栈、部署面与 90 天路线继续有效，仅按本轮增量修订。事实来源与检索日期见 §10。

---

## 0. 方案概览

### 0.1 一句话

**在 v20"单 checkpoint 通才 + HARP 人优先恢复 + HCAE 风险受限动作 + UniDeploy 部署面"之上，本轮新增证据层：Ghost-Torque 观测头把位置流 + 自有动作历史换算成外力矩与接触事件（仿真力矩回放 + 真机 tau_est 双源监督），Stereo3D 用校正头双目 + 夹爪 FK 在线自标定尺度给出度量深度；训练侧前置 WBT-SMPL 同本体预训练；基座换用组织方自家 UnifoLM-VLA-0（许可确认后），语言条件用 TTS→ASR 回译增广。**

### 0.2 参赛边界内的执行栈（v21 增量标注）

```text
离线阶段
  ├─ [A0·新] UnifoLM_WBT_SMPL 语料（数百同本体任务，Apache-2.0）→ 同本体预训练
  ├─ 官方 32 个 G1_Dex1_* LeRobot v3.0 数据集 → 场景/物体/轨迹分组切分
  ├─ [新] MuJoCo G1 回放官方轨迹 → 精确关节力矩/接触力 → 接触·碰撞·滑移·人推标签
  ├─ [新·可选] 自采时段同步记录 G1 SDK2 tau_est → 仿真→真机标定
  ├─ [新] TTS→ASR 回译指令增广（I49）
  ├─ 人为干预恢复集 + 危险负例集 + 五类泛化压力集（v20 原有）
  └─ 同一 checkpoint 辅助头：progress / harm / intervention / OOD / recoverability
       + [新·I48] ghost-torque 观测头（τ̂_ext 回归 + 6 类接触事件概率）
       + [新·I50] 立体深度自标定（λ=fB）与 3D 特征

评测阶段（每机器人一个端口，端口间 episode 状态严格隔离）
  evaluator → WS 8765..8765+N-1 → per-port adapter（时间戳/shape/dtype/token 校验、延迟分桶）
  → 同一 G1 generalist checkpoint
      ├─ VLM + flow-matching action expert（唯一动作策略；基座 UnifoLM-VLA-0 或 WALL-OSS）
      ├─ 辅助头（v20 全部 + I48 GTO）
      ├─ [新·I50] Stereo3D：视差→λ 自标定深度→3D 目标跟踪/工作空间盒/障碍裕度
      ├─ HARP 状态机：EXECUTE / SUSPECT / YIELD / REACQUIRE / RESUME（证据向量换装）
      ├─ HCAE：group-conditional conformal risk upper bound
      ├─ 动作整流：关节限位、速度/加速度、[新·度量] workspace clamp、恢复裕度
      └─ 审计摘要（不保存原始图像）
```

### 0.3 "单模型"边界（不变）

在线动作只来自一个 checkpoint 的动作头；GTO/Stereo3D 是该 checkpoint 的辅助头与确定性运行时层。离线的 WBT 预训练、MuJoCo 回放、TTS 语料、教师模型只在训练期存在。若组委会对"单模型"有更严解释，按 v20 §0.3 备用方案合并进同一端到端 checkpoint。

---

## 1. 事实底座（v21）

v20 的 F12–F24 继续有效（榜单随机演示板不可当真实头部、任务带部分分、API 无力/触觉/深度/时间戳、N 端口与 §6 可信度条款、参考实现同步调用等）。本轮新增：

| 编号 | 已核实事实（检索 2026-12-13） | 对方案的约束 | 来源 |
|---|---|---|---|
| F25 | 榜单页与新增的运行记录页（runs.html）均显示 Coming Soon；`leaderboard_data.json` 本轮返回 HTML（HTTP 567），无法复核 v20 早间的随机生成器快照 | 公开渠道仍无真实头部方案证据；继续用"公开前沿候选"框架 | [S3][S21][S4] |
| F26 | `unibot_submission` 最后 push 2026-08-21；README 观测目录确认无 torque/velocity/timestamp/audio；`obs_delta_indices` 允许对 state 键做如 `[-10,-5,-2,0]` 的历史堆叠（不足时首帧填充） | I48 的输入约束与机会：位置历史可堆叠获取；图像历史同理 | [S7] |
| F27 | 官方 32 子数据集公开非 gated、Apache-2.0、LeRobot v3.0、30fps、AV1 480×640；HangCup 1043 episodes / 194,564 frames | 训练前按 repo revision 固定；许可链干净 | [S6] |
| F28 | 数据集 features 全部为位置/位姿类（arm 7+7、gripper、lower_body 15、legs 6+6、EE pose base/torso、torso、d435、waist 3、recomputed_ee_valid），**无 effort/torque/velocity**；README 明确 `head_stereo_left/right` 为 "Head stereo cameras (rectified)"；视频 `has_audio: false` | I48 必须以"离线外部力矩 + 在线位置流软观测"实现；I50 有校正双目依据；I49 无在线音频通道 | [S6] |
| F29 | UnifoLM-VLA-0：宇树开源 G1 VLA（权重 + 训练/推理代码，659 stars，2026-01-29 发布），宣称 2D/3D 空间语义增强、单策略 12 类操作；G1_CONSTANTS 含 NUM_ACTIONS_CHUNK/ACTION_DIM；server-side 推理 + unitree_deploy；许可 CC BY-NC-SA 4.0 | 成为基座首选候选；非商业许可用于挑战赛须书面确认 | [S22][S23] |
| F30 | UnifoLM-WMA-0：World-Model-Action 框架，world model 双用途（交互式仿真器生成数据 / 连接动作头策略增强）；-Dual 的 HF tag 为 Apache-2.0 但 README 写 CC BY-NC-SA（**冲突待甄别**）；-Base gated | 世界模型辅助/教师首选组织方实现，许可甄别前只用 MuJoCo | [S24][S25] |
| F31 | UnifoLM_WBT_SMPL 数据族 V3.0（Apache-2.0、公开、2026-12-12 更新）：数百个 G1 全身长程任务（Brainco/Inspire/Dex1 手），30fps，如 Pick_Up_Cushions 580 eps / 606,332 frames，含 robot_q_current[36]、hand_state[12] | I51 的 A0 预训练语料；跨手 embodiment 适配证据 | [S26][S27] |
| F32 | MuJoCo Menagerie 提供官方 unitree_g1 模型（g1.xml、g1_with_hands.xml、MJX 变体） | I48 标签源 1：力矩回放与接触注入 | [S28] |
| F33 | 参考实现细节：图像 JPEG q95 有损；msgpack + numpy hook；token 用 hmac.compare_digest 校验；本地 example_env.py 复刻评测端 shape/dtype 检查 | I50 需在 JPEG q95 下验证匹配鲁棒性；本地回归工具有效 | [S7] |

---

## 2. 创新点详细设计（本轮新增）

## I48 Ghost-Torque（GTO）：位置流外力矩软观测器 ★本轮主押注

**动机**

v20 的干预检测、危害估计、可恢复性全都缺少接触证据：官方观测无力矩、无速度，HARP 的 \(c^{contact}\) 只能靠动作—观测残差的朴素差分，HCAE 的 \(y_{harm}\) 标签只能靠规则与人工。但官方允许两件被低估的事：(1) `obs_delta_indices` 可以堆叠任意过去帧的位置观测；(2) 动作 chunk 是我们自己生成的——**指令位置序列完全已知**。对刚度位置控制的关节，"指令—实际"跟踪误差对自由运动误差模型的偏离是外力/接触的单调指示器；这是动量观测器思想在"只有位置流"约束下的可学适配 [M1][M2]。

**【形式化】**

真机动力学：\(M(q)\ddot q + C(q,\dot q)\dot q + g(q) = \tau + \tau_{ext}\)。
经典动量观测器取广义动量 \(p=M(q)\dot q\)，残差 \(\hat r\) 指数收敛于 \(\tau_{ext}\)。在线通路缺 \(\dot q\) 与 \(\tau\)，分两步适配：

**第一步（离线标签，有真值）**：在两个有力矩的来源上跑完整观测器——
- MuJoCo G1 回放官方轨迹并注入扰动（物体移动、人推臂、碰撞、滑移、负载突变），得到精确 \(\tau_{ext}(t)\)、接触点与接触力 [S28]；
- 真机自采时段记录 SDK2 `tau_est`，同一观测器得到真实 \(\hat\tau_{ext}\)，用于仿真→真机标定。

**第二步（在线 ghost，只有 API 观测）**：定义跟踪误差 \(e_t = a^{\text{cmd}}_t - q_t\)（指令来自我们返回的 chunk，实际位置来自 state 历史堆叠）。在自由运动下误差有确定模型：

\[
e^{free}_t = h_\phi(a_t,\; a_t - a_{t-1}),\qquad
\varepsilon_t = e_t - e^{free}_t .
\]

准静态刚度关系给出外力矩软测量：

\[
\hat\tau_{ext} = K_{eff}\,\varepsilon_t,\qquad
K_{eff} = \operatorname{diag}(k_j) \ \text{（仿真精确标定，真机自由空间 + 已知负载探针再缩放）}.
\]

事件头在滑动窗口上输出：

\[
\{\,p_{contact},\,p_{slip},\,p_{drop},\,p_{hold},\,p_{blocked},\,p_{push}\,\}
= \operatorname{softmax}\big(g_\psi(\hat\tau_{ext}[\,t-L:t\,],\; \dot a^{cmd},\; \Delta^{wrist},\; \Delta^{grip})\big),
\]

其中 \(\dot a^{cmd}\) 由我们自己的 chunk 差分给出（指令速度已知），\(\Delta^{wrist}\) 是腕部相机差分（辅助消歧）。所有事件阈值按任务组做 Mondrian 保形校准（复用 I42 基建）。

**三个直接消费者**：

1. **HARP**（I41）：证据向量 \(z^{int}\) 中的 \(c^{contact}\) 换成 GTO 事件——"人推臂"（\(p_{push}\)）、"持物被外力移动"（\(p_{hold}\) 且 \(\hat\tau_{ext}\) 突变）成为让行状态机的一级证据，不再依赖纯视觉差分。
2. **HCAE**（I42）：\(y_{harm}\) 标签获得物理真值源（回放注入 + 真机遥测）；在线 \(\hat r_{harm}\) 增加 GTO 特征；\(\epsilon_g\) 的保形校准从"规则标签"升级为"力矩标签"。
3. **RAR**（I43）：\(p_{hold}\)（握持签名：合爪瞬间 \(\varepsilon\) 的负载阶跃）确认"手里是否有东西"，让行时"不松开稳定抓持"从启发式变成有据决策。

**技术可行性**

高。动量观测器是成熟方法 [M1][M2]；本设计的风险在"无速度测量 + 30Hz 位置流 + 未知负载"的估计上限，由事件分类（而非精确力矩复现）兜底——不需要 \(\hat\tau_{ext}\) 准确到 N·m，只需要事件可分。腕部视觉差分与迟滞进一步压假阳性。

**所需资源**

- MuJoCo G1 + 官方 32 数据集轨迹回放（CPU 可跑，MJX 可加速）；扰动注入脚本约 1–2 周。
- 自采时段的 SDK2 tau_est 记录协议（与 HARP-Recovery 采集合并，零额外真机时间）。
- 训练：GTO 头为轻量 MLP/TCN，随主模型后训练完成；保形校准 CPU。
- 接口：推理时仅多一个头 + 状态历史（`obs_delta_indices` 已允许堆叠 state），无新观测键。

**落地步骤**

1. MuJoCo 回放管线：官方轨迹 → 自由运动基线 \(\varepsilon^{free}\) 分布 → 扰动注入 → \(\tau_{ext}\) 真值对齐。
2. 标定 \(K_{eff}\)：按关节、按负载档（空/持典型物体）分别标定；真机遥测复核缩放。
3. 训练事件头；离线报告仿真 AUC 与真机遥测一致性。
4. 只读接入：GTO 先只写日志不进决策，跑 32 任务基线收集在线分布。
5. 按组保形阈值；先接入 RAR 的 \(p_{hold}\)（最低风险），再 HCAE，再 HARP 的 \(p_{push}/p_{hold}\)。
6. 每级过安全门（假让步率、p99、动作平滑）后才开放下一级。

**风险**

- **R127（关键）**：软传感器精度被高估（详见想法区 §5）。缓解：仿真真值 + 真机遥测双源校准；事件 AUC/覆盖不达标整体退回纯视觉证据。
- **R132**：位置流噪声/执行力差异使 \(\varepsilon\) 漂移。缓解：按端口/批次漂移监控（复用 I36）；阈值保形分组。
- **R133**：夹爪遮挡/自由空间样本不足导致 \(p_{hold}\) 不可靠。缓解：\(p_{hold}\) 仅作 tie-break 与让行约束，不单独驱动动作。

## I50 Stereo3D：校正双目 + FK 尺度自标定 ★本轮主押注

**动机**

v20 曾正确地拒绝"单目猜深度"（系统偏差不可控），但把"双目"也一并降级了——错在没注意到官方数据集 README 明确标注头双目为 **rectified** [S6]。评测端 `cam_left_high/cam_right_high` 与数据集 `head_stereo_left/right` 同为 480×640 四相机布局的对应位（W1 验证）。若评测时保持校正关系，在线深度从"猜"变成"算"，且尺度可以自标定。

**【形式化】**

校正对：同扫描线对应 \((u,v)\leftrightarrow(u',v)\)，视差 \(d=u-u'\)，深度 \(z=\lambda/d\)，\(\lambda=fB\) 未知（内外参不对参赛方公开）。

**尺度自标定（在线递归最小二乘）**：夹爪在头双目中可见时，FK 给出夹爪参考点的基座系 3D 位置 \(X_{fk}=FK(q_{arm}, q_{waist})\)（`observation.state.*_ee_pose_gripper_base` 直接提供 [S7]），检测给出像素 \((u,v)\) 与视差 \(d\)。头相机外参 \(T_{bc}\) 取 URDF 名义值 + 腰部状态修正，剩余自由度只有 \(\lambda\)：

\[
\hat\lambda = \arg\min_\lambda \sum_{i}\big\|\, z_\lambda(u_i,v_i,d_i)\cdot \Pi_{T_{bc}} - X^{i}_{fk} \,\big\|^2,\qquad
z_\lambda = \lambda / d .
\]

递归更新（指数遗忘 LS），要求跨 episode 的 \(\hat\lambda\) 变异系数 ≤5% 才启用度量模式（E69）。

**四个消费者**：

1. **度量工作空间钳制**：EE 目标轨迹限制在任务族 3D 盒内（桌面高度由平面拟合 + \(\hat\lambda\) 得到），I42 的 \(A_{kinematic}\) 从关节限位升级为度量约束。
2. **障碍裕度**：深度图最近障碍点距离作为 \(\hat r_{harm}\) 特征。
3. **HARP 重获**：目标物体 3D 跟踪（深度变化对"人移动目标"比 RGB 差分更稳、对光照更不敏感）。
4. **抓取细化**：EE 控制空间下直接精修接近高度/深度；joint 空间下经 IK proxy 折算。

**技术可行性**

中高。匹配器选型：240×320 下采样 + 轻量 SGBM 起步（JPEG q95 下先验证），不达标再上小模型（IGEV/RAFT-Stereo 蒸馏版）；延迟预算 ≤30ms GPU。全部本地计算，无新观测键、无新接口要求。

**所需资源**

- W1 极线验证脚本（对 4 路评测图像做水平极线残差直方图）。
- 标定与匹配：1 张 GPU 即可；数据集侧先用 head_stereo 对做离线管线验证。
- 无需真机（验证用本地 client + 已有数据）。

**落地步骤**

1. 数据集侧：head_stereo 对上建 SGBM/轻量匹配 + 桌面平面拟合，验证 3D 桌高一致性。
2. 评测侧极线测试（拿到测试时段后第一时间）；不过则 I50 整体降级为"数据集侧预标定 + 评测端单目"，不做半吊子深度。
3. \(\hat\lambda\) 自标定与稳定性门（CV≤5%）。
4. 逐个接入：工作空间钳制 → 障碍裕度特征 → HARP 重获 → EE 抓取细化。
5. 每步过 E69/E70 消融与延迟门。

**风险**

- **R128**：评测端双目未保持校正/基线过小/曝光不同步 → 降级链预置（见步骤 2），绝不用不可靠深度做硬约束。
- **R135**：JPEG q95 压缩破坏视差一致性。缓解：下采样 + 平滑窗口 + 亚像素精化；E69 专项测量。

## I49 Speak-Back：TTS→ASR 回译语言增广

**动机**

通才赛道动作模型对指令模板过拟合是隐性失分点；30 个任务的 `human_*_note` 说明人为干扰场景的指令/语境存在措辞变化（v20 F14）。而在线通路无音频、语言是 episode 级静态 str [S7]，因此语音合成只能在离线语料引擎上落地。

**机制**

1. LLM 对 32 条任务指令 + 人为干扰说明做结构化改写（同义、口语化、限定词增删、语序变换）；
2. 多音色 TTS 合成语音；
3. ASR 回译；
4. **回译过滤器**：仅保留语义等价（嵌入相似度 + 关键名词/动词保留）且"说得出口"的改写体——TTS→ASR 往返天然过滤掉生造词与拗口句式；
5. 句法簇均衡采样（防某类句式主导），原句保留为 held-out 语言测试（E72）。

**差异**：常规 VLA 语言增广是纯文本 LLM 改写；回译过滤增加"可发音性/自然度"约束，且多音色 TTS 隐式引入表达风格多样性。资源近乎零（TTS/ASR API 或开源模型）。

**风险**

- **R131**：改写引入语义漂移（如 "pour" → "spill"）。缓解：关键动词/宾语白名单校验；嵌入阈值；人工抽检 5%。

## I51 Homestead：WBT-SMPL 同本体预训练

**动机**

通才赛平均成功率被最弱任务拖死。官方 32 任务约 33k episodes；而 UnifoLM_WBT_SMPL 数据族（Apache-2.0、公开、30fps、LeRobot v3.0）提供数百个 G1 全身长程任务、含多种末端（Brainco/Inspire/Dex1），2026-12-12 仍在更新 V3.0 [S26][S27]。这是当前最大规模的同本体公开操作语料。

**机制**

- **Stage A0**：在 WBT-SMPL 上做 next-action-chunk 预训练（映射到挑战赛 schema：arm 7+7 从 robot_q_current 对应索引、gripper 从 hand_state、腰腿从 lower_body；键位映射 W1 用统计对齐验证）。
- 跨手 embodiment embedding（I24 落地证据）：Brainco/Inspire/Dex1 数据条件化训练，挑战赛用 Dex1。
- 之后按 v20 四阶段（BC → 辅助头 → 恢复/反事实 → 校准/部署）不变。

**风险**

- **R129**：WBT 域偏移（家庭/仓储场景、脑机手）可能带偏挑战域。缓解：A0 与直接 FT 做 E71 消融；A0 数据与 32 任务数据按 1:1 混合下限防灾难遗忘。
- **R136**：键位映射错误。缓解：映射单元测试 + 与官方 README 逐键核对 [S6][S27]。

## I46'（修订）UniDistill/基线重定向

| 角色 | v20 | v21 修订 | 理由 |
|---|---|---|---|
| 基座 A | MolmoAct2-5B | **UnifoLM-VLA-0**（CC BY-NC-SA，书面确认后） | 同本体（G1）、同 chunk 范式（G1_CONSTANTS）、同 server-side 部署、官方 2D/3D 空间预训练主张 [S22][S23] |
| 基座 B | WALL-OSS-4B | **WALL-OSS-4B（不变，Apache 保底）** | 许可干净；工程成熟 [S9][S18] |
| 研究对照 | GR00T N1.5-3B | 保留（非商业许可确认后） | 轻量流匹配对照 [S11] |
| 离线教师 | MolmoAct2/WALL-OSS/DreamZero | MolmoAct2/WALL-OSS；**DreamZero 移除**（CC-BY-NC + 14B + 7Hz 成本/许可双劣）；教师软目标过滤协议不变 | v20 R120/R122 |
| 世界模型 | 通用（未指定实现） | **UnifoLM-WMA-0-Dual**（许可甄别通过后）→ 离线合成数据与辅助损失；甄别前用 MuJoCo | 组织方自家、G1 域内 [S24][S25] |

**I41–I47 升级注记**（详细设计同 v20）：I41 证据换装 + 3D 重获；I42 标签双源 + 度量约束；I43 握持签名；I44 不变；I45 增 UnifoLM/WMA 许可甄别与 TTS 语料来源；I47 不变。

---

## 3. 数据方案（v21 增量）

| 数据集 | 目标规模 | 内容 | 服务 |
|---|---:|---|---|
| （A0）WBT-SMPL | 数百任务全量（按 revision 固定） | 同本体 next-chunk 预训练 | I51 |
| （新）GTO-Sim | 官方 32 任务轨迹全量回放 + 扰动注入 | \(\tau_{ext}\) 真值、接触/滑移/碰撞/人推事件 | I48 |
| （新）GTO-Real | 自采时段同步 tau_est（与 HARP-Recovery 合并采集） | 仿真→真机标定 | I48 |
| （新）Speak-Paraphrase | 32×(50–100) 改写体（回译过滤后） | 语言条件增广 + held-out | I49 |
| HARP-Recovery / Harm-Negatives / Generalization-5 / Deadline-Action | 同 v20 | 不变 | I41–I44/I47 |

---

## 4. 训练策略（v21：插入 Stage A0）

```text
A0 [新] WBT-SMPL 同本体预训练（next-action-chunk；跨手 embedding）
A1  官方 32 任务 BC（v20 Stage A，joint/ee 消融、chunk sweep 不变）
A2  辅助多任务训练（v20 Stage B + GTO 头）
A3  恢复与反事实增强（v20 Stage C；反事实负例优先取自 GTO-Sim 回放）
A4  校准与部署（v20 Stage D；GTO/Stereo3D 阈值一并冻结）
```

损失（v21 增量）：\(\mathcal L_{v21} = \mathcal L_{v20} + w_g\mathcal L_{gto} + w_s\mathcal L_{stereo\text{-}aux}\)，其中 \(\mathcal L_{gto}\) 为 \(\hat\tau_{ext}\) 回归（仿真/真机标签）+ 事件交叉熵；\(\mathcal L_{stereo\text{-}aux}\) 为可选的深度一致性辅助项（仅当 I50 启用）。

---

## 5. 运行伪代码（v21：GTO/Stereo3D 接线）

```python
def get_action(self, obs):
    t_receive = monotonic_ns()
    s = self.sessions[self.port_id]              # 端口隔离（v20 I47）
    s.update(obs)                                # 堆叠 q/grip/图像历史（README 允许）

    depth = None
    if s.stereo_ok:                              # I50：极线测试通过 + λ 稳定才启用
        depth = self.stereo.depth(obs)           # 240x320 轻量匹配, ≤30ms, 失败自动降级
    gto = self.gto.observe(                      # I48：只用位置流 + 自有命令 + 夹爪指令
        q_hist=s.q_hist, cmd_hist=s.cmd_hist, grip=s.grip_cmd,
    )                                            # → τ̂_ext + {contact,slip,drop,hold,blocked,push}

    ev = Evidence(vis=s.vis_diff, depth=depth, gto=gto,
                  lang=obs["observation.language"])
    p_int = self.model.intervention_head(ev)     # v20 I41, 证据升级
    if s.harp.should_yield(p_int, gto.p_push, gto.p_hold):
        chunk = self.recovery.hold_or_reacquire(ev)        # YIELD/REACQUIRE：保抓持、3D 重获
    else:
        cand = self.model.predict(ev, mode=self.budget.mode)
        chunk = self.risk.project(cand, ev, group=s.calib_group)   # v20 I42 HCAE

    chunk = self.kinematic.sanitize(chunk, depth=depth)    # 度量 workspace clamp（I50 启用时）
    s.cmd_hist.append(chunk)                     # 供下一步 GTO 使用
    self.validator.validate(chunk, self.metadata)          # v20 I18（shape/dtype/token/限位）
    self.audit.record(action_hash=hash_bytes(chunk), risk=s.last_risk,
                      gto_events=gto.events, latency_ns=monotonic_ns() - t_receive,
                      state=s.harp.state)                  # 不保存原始图像
    return {"meta.token": self.token,
            "action.left_gripper":  chunk.left_gripper.astype(np.float32),
            "action.right_gripper": chunk.right_gripper.astype(np.float32),
            "action.pivot":         chunk.pivot.astype(np.float32),
            "action.left_arm":      chunk.left_arm.astype(np.float32),
            "action.right_arm":     chunk.right_arm.astype(np.float32)}
```

（`ee` 控制空间时返回 `action.*_ee_pose_gripper_base`，规范同 v20 §6。）

---

## 6. 正确性与退化论证（v21 增量）

**能保证**：GTO/Stereo3D 全部在"位置 + RGB + 自有动作"的官方观测内实现，无任何越权输入；两者均为可整体关闭的辅助证据，关闭后系统退化为 v20 状态（BC + HARP 纯视觉证据 + 硬限位）；\(\hat\tau_{ext}\) 不宣称复现真实力矩，只宣称事件级判别（保形校准后的事件覆盖）。

**不能保证**：无速度/力测量下 \(\hat\tau_{ext}\) 的绝对精度；评测端双目校正性未验证前不启用度量模式；WBT-SMPL 预训练对 32 任务的迁移收益（E71 消融后才可宣称）；UnifoLM 许可甄别前不进入提交链。

---

## 7. 实验设计 E-U21（预注册；v20 E54–E66 继续有效）

| 门 | 指标 | 预注册目标 |
|---|---|---|
| E67 | GTO 仿真校准：MuJoCo 回放上 \(\hat\tau_{ext}\) 误差、6 事件 AUC | 事件 AUC ≥0.90（sim）；\(\varepsilon^{free}\) 分布拟合报告 |
| E68 | GTO 真机遥测一致性：hold/drop/push 事件 F1、自由运动假阳率 | hold F1≥0.85；push 召回≥0.90 且假阳≤5%；不达标整体退回 |
| E69 | Stereo3D：极线残差、\(\hat\lambda\) 跨 episode CV、JPEG q95 鲁棒性、钳制违规 | \(\hat\lambda\) CV≤5%；度量 clamp 违规 0；不达标降级 |
| E70 | 端到端消融：BC vs +GTO vs +Stereo vs +两者（32 任务 + 五类泛化轴） | 平均步骤分 +3pp（对 v20 BC）；最差任务不回退；人为干扰轴恢复成功率 +5pp |
| E71 | WBT 预训练：A0+FT vs 直接 FT（平均、最差任务、跨手） | 平均 +2pp 或剪除；最差任务 +5pp 视为强信号 |
| E72 | 语言增广：原句 held-out 语言测试成功率 | 未见措辞成功率损失 ≤2pp（对照无增广基线） |
| E73 | 许可/甄别回归：UnifoLM NC 条款书面确认、WMA-0 Dual 许可裁定、manifest 哈希 | 100% 一致方可进提交链 |

---

## 8. 风险登记（v21 增量；R107–R126 同 v20）

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R127 GTO 精度高估（关键） | HARP/HCAE 被不准信号带偏 | 中高 | 双源校准 + 组保形 + 整体退回纯视觉 |
| R128 评测端双目不校正 | I50 失效 | 中 | W1 极线测试前置；降级链预置 |
| R129 WBT 域偏移 | 预训练负迁移 | 中 | E71 消融 + 混合下限 |
| R130 UnifoLM NC 条款 | 基座不可用 | 中 | WALL-OSS Apache 保底；报名时书面确认 |
| R131 TTS 改写语义漂移 | 语言条件被污染 | 低中 | 回译过滤 + 白名单 + 人工抽检 |
| R132 位置流噪声/漂移 | GTO 阈值失效 | 中 | 漂移监控 + 重新保形 |
| R133 握持签名不可靠 | RAR 误判 | 中 | 仅 tie-break；不单独驱动动作 |
| R134 工期膨胀（4 个新点） | 90 天交不出 | 中 | 每点独立进入门（E67–E72），不达标即剪；I49/I51 可与既有阶段并行 |
| R135 JPEG q95 破坏视差 | I50 匹配质量 | 低中 | 下采样 + 亚像素精化 + E69 专项 |
| R136 WBT 键位映射错误 | A0 数据损坏 | 中 | 映射单元测试 + 官方 README 逐键核对 |

---

## 9. 90 天路线（v21 修订）

- **W1–2**：v20 W1–2 全部（规则登录复核、数据 revision 固定、group split、BC 基线、chunk sweep）**+ 极线验证脚本（本地数据先跑）+ MuJoCo G1 回放管线 + WBT 键位映射验证 + UnifoLM 许可书面确认发起**。
- **W3–4**：基线 A/B 改为 **UnifoLM-VLA-0（若许可过）vs WALL-OSS**；GTO-Sim 标签生成与 \(K_{eff}\) 标定；HARP-Recovery 采集（合并 tau_est 记录）；TTS 语料生成。
- **W5–6**：v20 W5–6（辅助头、分组保形）**+ GTO 事件头（E67）+ \(\hat\lambda\) 自标定（E69 本地部分）+ A0 预训练（若算力允许，否则 W7–8）**。
- **W7–8**：HARP/HCAE 接入（v20）**+ GTO 按级接入（RAR→HCAE→HARP，E68）+ Stereo3D 按级接入（clamp→裕度→重获）**。
- **W9–10**：v20 W9–10（N 端口/治理/soak）不变；E70–E73 消融补齐。
- **W11–12**：真机 32 任务端到端 + 五类泛化；按 E64/E70 预注册门决定提交内容。
- **W13+**：剪除未达标新点（每个都是可整体关闭的开关）；若 WMA-0 许可甄别通过且 E71 域内收益成立，评估其离线合成数据。

---

## 10. 来源（检索日期均为 2026-12-13）

- [S1]–[S7] 同 v20（本轮复核 S3/S4/S5/S7；S7 仓库 pushed 2026-08-21）：unibot.unitree.com 首页/challenges/leaderboard/leaderboard_data.json/tasks_v2 示例、HF collection 与 G1_Dex1_HangCup（info.json/README：rectified stereo、has_audio=false、无 torque）、github.com/unitreerobotics/unibot_submission（README 观测/动作目录、N 端口、§6、example_env.py、web_policy.py）
- [S9] WALL-OSS 模型卡：https://huggingface.co/x-square-robot/wall-oss-flow
- [S11] GR00T N1.5-3B 模型卡：https://huggingface.co/nvidia/GR00T-N1.5-3B
- [S16] DreamZero-DROID 模型卡：https://huggingface.co/GEAR-Dreams/DreamZero-DROID
- [S18] WALL-OSS 代码：https://github.com/X-Square-Robot/wall-x
- [S21] 运行记录页：https://unibot.unitree.com/runs.html
- [S22] UnifoLM-VLA-Base 模型卡（CC BY-NC-SA 4.0）：https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base
- [S23] unifolm-vla 仓库：https://github.com/unitreerobotics/unifolm-vla
- [S24] UnifoLM-WMA-0-Dual 模型卡（tag Apache-2.0 / README CC BY-NC-SA 冲突）：https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Dual
- [S25] unifolm-world-model-action 仓库（unitree_deploy）：https://github.com/unitreerobotics/unifolm-world-model-action
- [S26] UnifoLM_WBT_SMPL_Dataset V3.0 collection：https://huggingface.co/api/collections/unitreerobotics/unifolm-wbt-smpl-dataset-v30-6b1a144e15b8dddf45816f8b
- [S27] G1_WBT_SMPL_Brainco_Pick_Up_Cushions（meta/info.json）：https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Brainco_Pick_Up_Cushions
- [S28] MuJoCo Menagerie unitree_g1：https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1
- [M1] A. De Luca, F. Mattone, "Actuator failure detection and isolation using generalized momenta", ICRA 2003
- [M2] A. De Luca, A. Albu-Schaffer, S. Haddadin, G. Hirzinger, "Collision detection and safe reaction with the DLR-III lightweight manipulator arm", IROS 2006

---

## 11. 本轮结论

**最值得押注 I48 Ghost-Torque + I50 Stereo3D：二者在官方"位置 + RGB"贫观测上重建有物理依据的接触与深度证据，同时喂饱 v20 的三个主押注项（HARP/HCAE/RAR）；每个都是可整体关闭、可证伪、可降级的开关——I49 与 I51 是低成本增益项，UnifoLM-VLA-0 基座在许可书面确认后替换跨家基线。**
<!-- ARTIFACT:END -->
<!-- IDEA:START -->
# 想法区 · U21（灵感词：力矩传感 / 语音合成 / UniBot世界挑战赛）

> 本轮接续 U20 的 HARP+HCAE 主线，但不再往上堆治理层，而是修 U20 自己承认的短板：**证据质量**。U20 的干预检测 \(p_{int}\)、危害 \(\hat r_{harm}\)、可恢复 \(\widehat Q_{rec}\) 全部建立在"RGB 时序差分 + 位置残差"的朴素证据上；本轮两个灵感词恰好都指向"更硬的物理证据"。联网核证后结论清晰：**官方在线通路（评测 API 与公开数据集）既无力矩也无音频**，所以两个灵感词都必须换轨——「力矩传感」变成"离线力矩监督 + 在线位置流软观测器"（I48 Ghost-Torque），「语音合成」变成"语言条件增广的 TTS→ASR 回译引擎"（I49 Speak-Back）并把语音输出归档。同时本轮挖到三个改变基线与数据选择的生态事实：宇树自家 **UnifoLM-VLA-0 / UnifoLM-WMA-0** 开源模型族、数百任务的 **WBT-SMPL** 公开同本体语料、以及**头双目相机是校正立体对**这一被 U20 低估的事实。

## 0. 本轮联网复核（检索日期 2026-12-13）

- 榜单页 leaderboard.html 与新增的运行记录页 **runs.html 均仍显示 Coming Soon** [S3][S21]。
- `leaderboard_data.json` 本轮返回 SPA HTML 而非 JSON（HTTP 567），无法复核 U20 早间记录的"随机生成器"快照；两种情况含义一致：**公开渠道没有真实榜单、没有真实头部方案**。"榜首成功率不到 30%"继续仅作待复核线索，不作为已核实事实。
- `unibot_submission` 仓库最后 push 为 2026-08-21；README 观测目录、N 连续端口规则、§6 交互可信度条款与 U20 记录完全一致 [S7]。
- `tasks_v2/*/info.json` 本轮被 WAF 拦截（HTTP 567），任务得分点与泛化字段事实沿用 U20 同日早间快照 [S5]。
- 新核实证据见产物区 F25–F33 与 §6 来源。

## 1. 两个灵感词的核证与换轨

### 1.1 「力矩传感」：三处都没有力矩，但三条路都能造出力矩

核证（三条通路逐一查证）：

1. 评测 API 观测目录只有 4×RGB、双臂 7+7、EE 位姿 6+6、夹爪 1+1、下身 15 与语言字符串；**无 torque、无 velocity、无 timestamp、无音频** [S7]。
2. 官方 32 子数据集（LeRobot v3.0，Apache-2.0，30fps）的 features 同样只有位置类通道（arm/gripper/lower_body/legs/EE pose/torso/d435/waist），**无 effort/torque** [S6]。
3. 数据集视频显式 `has_audio: false`。

但"没有力矩传感器"不等于"没有力矩信息"，三条路可以把它造出来：

1. **自采数据时**：G1 经 Unitree SDK2 低层接口可读每关节 tau_est。参赛队为 HARP-Recovery 本来就要自采真人干扰数据，力矩遥测是顺手记录的零边际成本信号。
2. **仿真中**：MuJoCo Menagerie 提供官方 unitree_g1 模型（g1.xml、g1_with_hands.xml、MJX 变体），回放官方轨迹可得到精确关节力矩与接触力 [S28]。
3. **在线 API 上**：拿不到力矩，但拿得到**自己发过的位置指令**（动作 chunk 是我们自己生成的）与**回传的位置观测**（`obs_delta_indices` 允许对 state 做如 `[-10,-5,-2,0]` 的历史堆叠 [S7]）。对刚度位置控制的关节，跟踪误差对"自由运动误差模型"的偏离是外部力/接触的单调指示器——这正是动量观测器（De Luca 系广义动量残差方法 [M1][M2]）思想的降维适配。

因此「力矩传感」的正确打开方式不是宣称在线力控（U20 已归档 I34/I35 在线版，且这一归档本轮再次被确认正确），而是：

> **离线**用真机 tau_est 遥测 + MuJoCo 力矩回放制造带力矩真值的接触/碰撞/滑移/负载突变/人推标签；**在线**训练一个只吃"位置流 + 自有动作历史 + 夹爪指令"的 Ghost-Torque 观测头，输出外部力矩估计与接触事件概率，喂给 HARP 的证据向量、HCAE 的风险特征与 RAR 的抓持确认。

这直接修复 U20 最薄弱的两处：R111（风险标签一致性——现在有物理真值来源）与 HARP 证据向量里最勉强的 \(c^{contact}\) 项（从"动作—观测残差的朴素差分"升级为"仿真标定的外力矩软测量"）。

### 1.2 「语音合成」：音频通道不存在，于是只做离线语料引擎

核证：`observation.language` 是 episode 级静态 str（README 原文 "unchanged throughout"，且明确该键无时间轴）；观测目录无麦克风键；动作通道无音频；数据集视频 `has_audio: false` [S7][S6]。因此：

- **在线语音输出归档**：让行时播报"我让你先"没有任何合法通道——策略服务只能返回动作 chunk，无机器人侧控制权，且 §6 可信度条款下任何带外行为都是风险。除非规则手册明示允许机器人本机扬声器，否则不做。
- **语音合成真正能落地的位置是离线语言条件增广**：LLM 改写 32 条任务指令 → TTS 合成多音色语音 → ASR 回译 → 只保留回译稳定（"说得出口、听得回来"）的改写体 → 语言条件增广 + 指令句法簇均衡。针对通才赛的隐性失分点：动作模型对指令模板措辞过拟合，措辞一变成功率塌方。
- 次要用途（工程不记分）：部署面运维面板的语音播报，帮助人在长评测中注意 fallback 触发。归为工具，不算创新点。

### 1.3 「UniBot世界挑战赛」：生态三新发现改变基线与数据

1. **UnifoLM-VLA-0**：宇树自开源的 G1 VLA（权重 + 训练/推理代码 + `unitree_deploy` 部署栈，GitHub 659 stars），官方宣称深度融合文本指令与 2D/3D 空间细节、单策略完成 12 类操作；许可 **CC BY-NC-SA 4.0** [S22][S23]。同本体、同 chunk 训练范式（G1_CONSTANTS 中 NUM_ACTIONS_CHUNK）、同 server-side 推理形态——比跨家 VLA 移植（MolmoAct2/WALL-OSS）更顺。非商业许可用于挑战赛大概率可行，但须在报名时书面确认"第三方/组织方模型权重"条款。
2. **UnifoLM-WMA-0**：宇树开源 World-Model-Action 框架——world model 双用途：(a) 交互式仿真器生成合成数据，(b) 连接动作头做策略增强（预测未来交互优化决策）[S24][S25]。-Dual 变体 HF 标签 Apache-2.0 但 README 写 CC BY-NC-SA，**需甄别**；-Base gated。这正好是 U20"世界模型只做离线教师/辅助损失"判断的现成实现，且是组织方自家技术栈。
3. **WBT-SMPL 语料族**：数百个 G1 全身长程任务（Brainco/Inspire/Dex1 多种手），Apache-2.0 公开、LeRobot v3.0、30fps，V3.0 集合 2026-12-12 仍在更新 [S26][S27]——同本体预训练语料比挑战赛 32 任务大约一个量级，是通才赛道"平均成功率由最弱任务决定"这一结构性问题的最直接数据解法。
4. **头双目是校正立体对**：数据集 README 明确 `head_stereo_left/right` 为 "Head stereo cameras (rectified)" [S6]；评测端对应 `cam_left_high/cam_right_high`（同为 480×640）。若评测时保持校正关系（W1 用极线水平性测试验证），在线就有"接近度量"的深度可用——U20 降级的 I37 Geo-Anchor 从"单目猜深度（有系统偏差，不押注）"升格为"校正双目 + FK 尺度自标定（可验证）"，这是本轮最重要的旧点升格。

## 2. 本轮主假设：证据升级对 GTO × Stereo3D + 同源预训练

### 2.1 I48 Ghost-Torque：把"没有的传感器"蒸馏进"有的观测"

U20 的辅助头都在"猜"接触与风险，GTO 让它们"算"：跟踪误差残差经仿真标定的有效刚度映射就是外力矩的软测量；接触/滑移/掉落/负载突变/人推全部变成有物理依据的信号，且完全在 API 允许范围内（位置 + 自有动作 + 夹爪指令）。它同时是 HARP 的证据升级、HCAE 的标签升级、RAR 的执行升级——一个点喂三个 U20 主押注项，这是本轮把它列为第一优先的原因。形式化与降级链见产物区 §2.1。

### 2.2 I50 Stereo3D：从"2.5D 感知"升到"度量 3D"

校正立体给出视差，夹爪 FK 给出在线尺度真值，一次递归最小二乘就能自标定 \(\lambda = fB\)。桌面任务最关键的几何——桌面高度、物体间距、抓取高度、障碍裕度——全部获得度量约束。HARP 重获目标（3D 跟踪）、HCAE 工作空间钳制（度量盒）、RAR 可恢复判定（可达性 proxy 从像素级升到米制）同时受益。验证成本极低：一次极线测试即可证伪/证实，失败自动降级回 v20 的单目策略。

### 2.3 I51 同源预训练：WBT-SMPL 语料

通才赛平均成功率被最弱任务拖死；数百同本体任务的两阶段预训练（先 WBT-SMPL 后 32 挑战任务）是当前性价比最高的数据动作，同时为 I24 本体适配（跨 Brainco/Inspire/Dex1 手）提供真实证据。

### 2.4 I49 Speak-Back：小而稳的语言增广

TTS→ASR 回译过滤保证改写"像人话"；句法簇均衡防模板过拟合；原句保留作 held-out 语言测试。资源近乎零、风险近乎零，与 HARP 的人为干扰说明文本（30 个任务的 `human_*_note`）联合改写，覆盖泛化轴上的语言变化。

## 3. 继承与修剪（相对 U20）

| U20 条目 | U21 处置 | 理由 |
|---|---|---|
| I41 HARP | 保留升级 | 证据向量 \(z^{int}\) 换装：GTO 事件 + Stereo3D 变化检测替代朴素视觉差分 |
| I42 HCAE | 保留升级 | 风险标签新增两个物理真值来源（MuJoCo 力矩回放、真机 tau_est），直修 R111 |
| I43 RAR | 保留升级 | 抓持状态由 GTO 握持签名确认，"保住已得分"有硬证据 |
| I44 GC-Fair | 保留 | 不变 |
| I45 P3-Gov | 保留升级 | 新增 UnifoLM NC 许可确认、WMA-0 许可冲突甄别、TTS 语料来源记录 |
| I46 UniDistill | 重定向 | 教师/基座从 MolmoAct2/WALL-OSS 优先改为 UnifoLM-VLA-0（同本体）+ WALL-OSS（Apache 保底）；DreamZero 从教师列表移除 |
| I47 UniDeploy | 保留 | 不变 |
| I37 Geo-Anchor | **升格为 I50** | 从"单目猜深度"升格为"校正双目 + FK 尺度自标定"，重新进入主押注 |
| I34/I35 在线力/接触 | 部分复活 | 仅复活为 I48 的离线标签与在线软观测器，不宣称机器人侧力控 |
| I29–I32 世界模型层 | 维持离线 | 教师首选换为组织方自家 WMA-0（许可甄别后），与 U20"在线过重"判断一致 |
| I12 JSG、I38 LA-Tube、I39 预算等 | 维持 U20 处置 | 无新证据需要变更 |
| 在线语音输出（本轮灵感） | **归档** | 无通道；§6 可信度风险 |
| I48 / I49 / I50 / I51 | **新增** | 见产物区 §2 |

## 4. 创新点优先级

| 优先级 | 创新 | 预期榜单作用 | 依据强度 | 主要不确定性 |
|---|---|---|---|---|
| 1 | I48 Ghost-Torque | 高：HARP/HCAE/RAR 三处证据基座 | 高（动量观测器是成熟方法；位置流适配是明确工程问题） | 无速度测量的估计上限、位置流噪声 |
| 2 | I50 Stereo3D | 高：抓取精度、重获、裕度 | 中高（校正对声明已核实；评测端保持性待 W1 验证） | 评测端是否仍校正、JPEG q95 对匹配影响 |
| 3 | I51 WBT 预训练 | 中高 | 高（语料公开、同本体、持续更新） | 键位映射、跨手域偏移 |
| 4 | I46' UnifoLM 基线 | 中高 | 高（同本体 + 同部署形态） | CC BY-NC-SA 条款 |
| 5 | I49 Speak-Back | 低中 | 中（成熟技巧） | 收益可能不显著 |
| 6 | U20 保留项（HARP/HCAE/RAR/GC-Fair/UniDeploy 等） | — | — | — |

## 5. 本轮最大风险

**R127（关键）——"软传感器"的精度被高估。** GTO 从位置差分恢复力矩，天然损失了速度测量与真实关节力矩；噪声、执行器差异、未知负载全部进残差。若在标签阶段高估它，HARP/HCAE 会被一个不准的信号带偏，且这种偏差在保形校准里表现为"组内覆盖看似达标、组间漂移"。对策：GTO 所有输出必须先过"仿真真值—真机遥测"两层校准与按组保形阈值；事件 AUC/覆盖率不达标就整体退回纯视觉证据，绝不硬塞进决策链。I50 同理：极线测试不过就整体降级，不做半吊子深度。

## 6. 来源（检索日期均为 2026-12-13）

- [S1] 官网首页：https://unibot.unitree.com/
- [S2] 任务与参赛方式：https://unibot.unitree.com/challenges.html
- [S3] 榜单页（本轮复核，仍 Coming Soon）：https://unibot.unitree.com/leaderboard.html
- [S4] leaderboard_data.json（本轮返回 HTML/567）：https://unibot.unitree.com/leaderboard_data.json
- [S5] 任务 JSON（本轮 567；事实沿用 U20 同日早间快照）：https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json
- [S6] 官方 HF collection（32 个 G1_Dex1_* 子集）及 HangCup README/meta：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset-6a3138a00ea492d60df023c8 、https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
- [S7] 官方提交仓库（pushed 2026-08-21）README/example_env/web_policy：https://github.com/unitreerobotics/unibot_submission
- [S21] 运行记录页（新增导航项，仍 Coming Soon）：https://unibot.unitree.com/runs.html
- [S22] UnifoLM-VLA-Base 模型卡（CC BY-NC-SA 4.0）：https://huggingface.co/unitreerobotics/UnifoLM-VLA-Base
- [S23] unifolm-vla 代码仓库（659 stars，含 G1 常量与部署）：https://github.com/unitreerobotics/unifolm-vla
- [S24] UnifoLM-WMA-0-Dual 模型卡（tag Apache-2.0 / README CC BY-NC-SA 冲突待甄别）：https://huggingface.co/unitreerobotics/UnifoLM-WMA-0-Dual
- [S25] unifolm-world-model-action 仓库（含 unitree_deploy）：https://github.com/unitreerobotics/unifolm-world-model-action
- [S26] UnifoLM_WBT_SMPL_Dataset V3.0 collection（2026-12-12 更新）：https://huggingface.co/api/collections/unitreerobotics/unifolm-wbt-smpl-dataset-v30-6b1a144e15b8dddf45816f8b
- [S27] G1_WBT_SMPL_Brainco_Pick_Up_Cushions meta（580 eps/606,332 frames/30fps/robot_q_current[36]）：https://huggingface.co/datasets/unitreerobotics/G1_WBT_SMPL_Brainco_Pick_Up_Cushions
- [S28] MuJoCo Menagerie unitree_g1（g1.xml/g1_with_hands.xml/MJX）：https://github.com/google-deepmind/mujoco_menagerie/tree/main/unitree_g1
- [M1] A. De Luca, F. Mattone, "Actuator failure detection and isolation using generalized momenta", ICRA 2003（广义动量残差方法）
- [M2] A. De Luca, A. Albu-Schaffer, S. Haddadin, G. Hirzinger, "Collision detection and safe reaction with the DLR-III lightweight manipulator arm", IROS 2006（动量观测器碰撞检测）

**本轮最值得押注的一句话：I48 Ghost-Torque + I50 Stereo3D——在官方"位置 + RGB"的贫观测上重建有物理依据的接触与深度证据，这恰是 U20 的 HARP/HCAE 能否从"看起来严谨"变成"真的能拿分"的分水岭。**
<!-- IDEA:END -->
