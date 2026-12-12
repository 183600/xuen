# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# CARE-LOOP v1：面向 UniBot 32 任务的可恢复长程具身策略

> Compile · Assess · Repair · Empathize · LOOP
> 单一执行器 + 任务无关 supervisor + 离线 LLM 编译 + 本机封闭部署

## 0. 摘要

CARE-LOOP 是一个“通才 VLA + 轻量可靠性层”的方案：执行器只保留一个微调后的 VLA checkpoint，负责 32 个任务的语言条件动作生成；可靠性层不按任务训练策略，而是用**离线 LLM 编译的阶段图**做监控，用**VLA 内部信号**做失败前兆检测，用**共享的最小修复原语库**做恢复，用**可读的让行—恢复行为**处理人为干扰。LLM 不在运行时主循环里，云端不在部署链路里，原始图像不落盘。

核心判断：在成功率约 25% 的区间，最大的杠杆不是把单步策略再提高 1–2 个点，而是把“失败后整集归零”改成“失败后可恢复”。SAVER、Backtrack、VLA-FAIL、P²、阶段化协调等工作都支持这一判断；本方案把它们组合成一个符合“单一 policy / 每端口隔离 / 延迟可信”约束的系统。

---

## 1. 事实底座与硬约束

| 项目 | 事实 | 来源 | 状态 |
|---|---|---|---|
| 平台 | Unitree G1 人形；数据集命名含 Dex1 手 | [S1][S6] | 已核实 |
| 任务 | 32 项桌面操作，覆盖抓取、放置、插入、堆叠、折叠、倾倒等 | [S1][S5] | 已核实 |
| 数据 | 约 3.2 万–3.3 万条演示、169 小时、30fps；官方口径 32k，第三方统计 33,276 | [S1][S7] | 已核实 |
| 泛化轴 | 位置、干扰物、背景、未见物品、人为干扰 | [S1][S9] | 已核实（规则细节未公开） |
| 相机 | 评测端 4 路：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist` | [S4] | 已核实 |
| 数据集相机 | `head_stereo_left`、`head_stereo_right`、`wrist_left`、`wrist_right` | [S6] | 已核实 |
| 状态 | 23 维 proprio | [S4] | 已核实 |
| 动作 | joint 14 维或 EE 6D（0–1 归一化），两套互斥 | [S4] | 已核实 |
| 语言 | 观测中包含 language；支持 `obs_delta_indices`、`action_chunk_size`、`image_resize` | [S4] | 已核实 |
| 端口 | N 个端口，示例 N=3，确切 N 另行公布 | [S4] | 部分未知 |
| 状态隔离 | 每端口状态必须隔离、不得共享 | [S4] | 已核实 |
| 单策略 | 只允许单一 policy class，禁止按任务分别调优后组合 | [S4][S9] | 已核实 |
| 延迟 | 组织方参考延迟与动作统计判断结果可信度 | [S4] | 已核实 |
| 评分 | 平均成功率 + 步骤分；榜单先按成功率降序，再按步骤分降序 | [S3] | 已核实 |
| 力/触觉 | 公开 observation catalog 与数据集 features 未见 force/tactile 字段 | [S4][S6] | 已核实（公开接口） |
| 仿真 | 公开仓库只提供接口示例/校验，不提供 G1 桌面物理仿真 | [S4] | 已核实（公开仓库） |
| 榜单 | 页面是模糊 teaser；源码注释显示遮罩后为随机生成占位榜单；`leaderboard_data.json` 被 EdgeOne 拦截 | [S3] | 已核实 |
| 规则文档 | 飞书链接返回 `{"code":5,"message":"Login Required"}` | [S2] | 未核实 |
| 榜首成功率 | 用户转述“不到 30%” | 用户输入 | 工作假设 A1 |

### 设计含义

1. **不能按任务建模**：必须一个执行器 checkpoint 覆盖 32 个任务；所有任务差异只能通过语言、阶段图元数据和共享原语表达。
2. **不能跨端口共享状态**：不做跨端口联邦/在线共享；模型权重可以共享，但端口运行时状态必须隔离。
3. **不能依赖力/触觉**：所有接触判断只能来自视觉、proprio、动作序列和 VLA 内部表征。
4. **不能依赖仿真**：训练与校准必须能在离线数据 + 公开模型上完成；真机评测是唯一闭环。
5. **必须控制延迟**：主循环不能调用云端大模型；本地 VLM 只能异步、低频、触发式使用。
6. **相机是接口风险**：数据集与评测端的命名/视角不同，必须做视角对齐与腕部优先策略。
7. **步骤分是第二目标**：恢复会多花步数，必须设恢复预算与低步数优先策略。

---

## 2. 问题形式化

执行器是一个语言条件的动作 chunk 策略：

\[
\pi_\theta(a_{t:t+k} \mid o_t, l, c)
\]

其中 \(o_t\) 是四路图像 + 23 维 proprio + 动作历史，\(l\) 是语言指令，\(c\) 是相机 ID，\(k\) 是 chunk 长度。

阶段图是任务元数据：

\[
G_l = (V, E, \Phi, \Psi)
\]

- \(V\)：阶段集合（如 approach、contact、transport、release）。
- \(E\)：允许的阶段转移。
- \(\Phi\)：每个阶段的成功判据、最大步数、失败模式。
- \(\Psi\)：每个（阶段，失败模式）允许的修复原语。

Supervisor 是一个任务无关的控制器：

\[
S(o_t, h_t, G_l) \rightarrow \{\text{continue}, \text{repair}(p), \text{yield}, \text{reset}\}
\]

其中 \(h_t\) 是执行器隐藏状态，\(p\) 来自共享原语库。

优化目标：

\[
\max_\theta \; \mathbb{E}_{l \sim \mathcal{T}}[\mathrm{Success}] + \lambda \,\mathbb{E}[\mathrm{StepScore}]
\]

约束：

- 单一 policy class：执行器只有一个 checkpoint；supervisor 只做固定原语选择，不引入按任务训练的策略。
- 每端口状态隔离：运行时状态按端口分开；不做跨端口共享学习。
- 延迟：主循环 p95 目标 <200ms；异步 VLM 不阻塞动作。
- 隐私：本机推理；无云；无原始帧留存。

**合规性论证**：阶段图是任务元数据（类似语言指令的一部分），不是模型参数；修复原语是共享的固定运动模板，不是按任务训练的策略；supervisor 是规则/线性模型，不包含任务特定的动作生成。因此整个系统仍然是一个执行器 + 一个任务无关控制器，符合“单一 policy class”的公开表述。若规则方进一步限制阶段图，退回通用四阶段图（见 4.2）。

---

## 3. 核心洞察

### 3.1 长程成功率是乘积，恢复改变的是指数

10 个阶段、每阶段 90% → 34.9%；15 个阶段 → 20.6%。在 25% 基座上，1 个点的修复质量能放大 3 倍。恢复不是“锦上添花”，而是当前区间最高杠杆的变量。

### 3.2 失败在视觉显形之前，内部信号已经变了

VLA-FAIL 用 last-layer Mahalanobis distance（LLMD）+ action chunk consistency（ACC）做失败检测，不需要失败数据；P² 证明 VLA 内部线性探针可以竞争 VLM 监控器；SAVER 用诊断—恢复在不重训的情况下把 85.46% 提到 92.24%。这些证据支持“廉价内部信号 + 轻量修复”的路线。

### 3.3 LLM 更适合编译，不适合 30Hz 控制

阶段化协调（“Beyond Global Instructions”）在 RoboTwin 上把 GR00T N1.5 从 11.67 提到 23.00、π0.5 从 58 提到 67.6，说明“阶段感知”有价值；但运行时逐帧调用 LLM 会带来延迟、抖动和隐私问题。正确做法是**离线编译阶段图，运行时只跑探针**。

### 3.4 人扰轴奖励“可读的让行”，不是“僵硬地继续”

人为干扰（推/拍/挡）是分布偏移 + 安全事件。ExpressMM 与 Legible Shared Autonomy 都表明：可中断、可读的行为能提升协作与理解。功能性共情 = 提前撤退 + 清晰示意 + 从中断阶段恢复；不是拟人化表演。

### 3.5 隐私与隔离约束指向“封闭边缘”

FedVLA 等工作证明联邦 VLA 可行，但本赛明确每端口状态隔离、不得共享；因此跨端口联邦既无必要也不合规。隐私的正确落地是：本机推理、无云、无原始帧留存、只保留聚合指标。

---

## 4. 系统架构

### 4.1 执行器（唯一 policy）

| 候选 | 参数/数据 | 动作接口 | 优势 | 风险 | 角色 |
|---|---|---|---|---|---|
| UnifoLM-VLA-0 | 7B，Qwen2.5-VL，340h，action chunk | 连续动作 chunk | Unitree 原生、开源、12 任务单策略、LIBERO 98.7 | 7B 延迟/显存 | **主基座** |
| π0.5 | 约 3B 级，400h+ | 高层子任务 + action chunk | 开放世界泛化、co-training | 与 G1 动作空间对齐成本 | 备选/对照 |
| GR00T N1.5 | 3B，冻结 VLM，chunk 16 | 连续动作 chunk | 语言跟随 93.3%、生态成熟 | 人形动作适配 | 备选/对照 |
| UnifoLM-WLA-1.0 | 6B，2,500h，64 任务 | 连续动作 chunk | 更强基座 | 算力/延迟可能超预算 | 可选评估 |

**选择**：主基座用 UnifoLM-VLA-0；若显存/延迟不达标，用 LoRA + 量化；若动作空间对齐失败，退回 π0.5/GR00T N1.5 做对照。UnifoLM-WLA-1.0 只在算力允许时评估，不作为首轮依赖。

**动作空间**：

- 首选 joint 14 维：数据集动作直接监督，避免 EE 逆解与坐标约定误差；评测端也支持 joint。
- 备选 EE 6D（0–1 归一化）：跨任务泛化更直接，但需要把数据集 joint 动作转成 EE（需要 URDF/正运动学），且要确认 6D 姿态表示。
- 两套互斥；首轮只选一套，不做双头（避免被认定为多策略）。
- 训练前必须核对 joint 顺序、单位、绝对/增量、夹爪维度；这些在公开 README 中没有完全展开，需用示例数据 + 规则文档确认。

**Chunk 与延迟**：

- chunk = 16，overlap = 8；控制 30Hz，推理 3–5Hz。
- 目标 p95 <200ms；若实测 >100ms，引入 RTC/FlashVLA 风格的流式 chunk 拼接，避免 chunk 边界停顿。
- 延迟日志按端口记录 p50/p95/抖动；不做会引发尖峰的同步云端调用。

**相机与语言**：

- 腕部相机优先用于接触密集阶段；头部相机提供场景上下文。
- 每路相机加 camera ID embedding；训练时随机 dropout 一路相机，提升对评测端视角差异的鲁棒性。
- 正常执行只给任务语言指令；阶段提示只在恢复时使用（避免把阶段图变成运行时按任务调优）。
- 图像按评测端 `image_resize` 约定训练；避免长宽比失真。

**归一化**：

- 动作按维度 mean/std 归一化；推理后反归一化并 clip 到安全范围。
- 夹爪开合按数据集约定映射；训练时检查开合饱和比例。
- 观测 proprio 做同样的统计归一化；不用测试时自适应（避免规则风险）。

### 4.2 阶段图编译器（离线 LLM）

输入：任务名、语言指令、物体清单、演示关键帧、成功判据、安全约束。

输出：JSON 阶段图。

```json
{
  "task": "HangCup",
  "stages": [
    {
      "id": "approach",
      "goal": "move the gripper near the cup handle",
      "success": "gripper within 5cm of handle, aligned",
      "max_steps": 80,
      "failure_modes": ["missed_target", "collision"],
      "recoveries": ["REAPPROACH", "REOBSERVE"]
    },
    {
      "id": "grasp",
      "goal": "close the gripper on the handle",
      "success": "gripper closed and cup lifted 2cm",
      "max_steps": 60,
      "failure_modes": ["slip", "wrong_contact"],
      "recoveries": ["REGRASP", "REAPPROACH"]
    },
    {
      "id": "hang",
      "goal": "place the cup on the rack hook",
      "success": "cup hanging, robot released, cup stable 1s",
      "max_steps": 120,
      "failure_modes": ["misalignment", "drop"],
      "recoveries": ["REPLACE", "RESET"]
    }
  ],
  "invariants": ["cup upright before hang", "no collision with rack"],
  "human_policy": "yield_if_intrusion"
}
```

人工复核：32 个任务 × 约 30 分钟 = 16 小时；重点检查阶段边界、成功判据、失败模式与安全不变量。

验证：在留出演示上训练阶段探针，要求阶段分类 F1 ≥0.8；否则该任务的阶段图退回通用四阶段。

**合规 fallback**：若规则方认为“每任务阶段图”属于按任务调优，使用一个通用图：

```json
{
  "stages": ["approach", "contact", "transport", "release"],
  "failure_modes": ["missed_target", "slip", "misalignment", "drop", "collision", "human"],
  "recoveries": ["REOBSERVE", "REAPPROACH", "REGRASP", "REPLACE", "YIELD", "RESET"]
}
```

执行器不变，只是 supervisor 的监控粒度变粗；这仍然是一个 policy。

### 4.3 内省哨兵（Assess）

| 信号 | 计算 | 需要失败数据？ | 作用 |
|---|---|---|---|
| LLMD | 当前隐藏状态到“成功演示统计”的马氏距离，按阶段标准化 | 否（只用成功演示） | 检测 OOD/异常表征 |
| ACC | 相邻重叠 chunk 的动作差异 \( \|a_{t:t+k/2}-a_{t+k/2:t+k}\| \) | 否 | 检测动作不一致/犹豫 |
| Progress probe | 冻结 VLA 隐状态的线性探针，输出阶段概率与归一化进度 | 否（用阶段图标签） | 检测进度停滞 |
| Visual check | 物体存在/位姿、夹爪开合、工作空间占用 | 否 | 检测掉落/错位/遮挡 |
| Human detector | 人/手检测 + 工作空间重叠 + 朝机器人运动 | 否（零样本检测器） | 触发让行，不触发修复 |

融合：

\[
s_t = \sigma\left(w_0 + w_1 d_t + w_2 c_t + w_3 \,\mathrm{stall}_t + w_4 \,\mathrm{visual}_t + w_5 \,\mathrm{human}_t\right)
\]

**校准**：

- 负样本：成功演示片段。
- 正样本：合成扰动（动作噪声、图像遮挡、物体位移、相机偏移、人扰叠加）。
- 用 conformal prediction 选阈值，保证成功片段上的误报率 ≤5%（目标 ≤2%）。
- 触发条件：连续 2 个信号，或 1 个强信号 + 关键阶段；每集恢复预算 2 次，避免循环。
- 检测延迟目标：≤0.5s（30Hz 下 15 帧）。

**本地 VLM 验证器（可选）**：

- 只在触发时调用，最多 2Hz，异步；输入当前图像 + 阶段 + 失败模式列表；输出 JSON（failure_mode、suggested_primitive、confidence）。
- 模型：Qwen2.5-VL-3B 量化版，本机运行；超时/低置信度时回退到哨兵诊断。
- 作用：处理未知失败；不参与正常控制。

**为什么不需要失败数据**：LLMD/ACC/progress 都只用成功演示或阶段标签；合成扰动提供校准正样本；VLM 只标注少量片段用于验证。这避开了“比赛没有失败数据”的死结。

### 4.4 最小修复库（Repair）

| 原语 | 动作 | 适用 | 步数成本 | 风险 |
|---|---|---|---|---|
| REOBSERVE | 退到安全观察位姿，重新看场景 | 遮挡/不确定 | 10–20 | 低 |
| REAPPROACH | 沿接近轴后退 5–10cm，重新对齐 | 接近偏移/碰撞前兆 | 10–20 | 低 |
| REGRASP | 张开、后退、重新抓取 | 滑落/错抓 | 20–40 | 中 |
| REPLACE | 抬起、重新定位、放下 | 放置错位 | 20–40 | 中 |
| CLEAR | 把干扰物移到一旁（仅任务允许时） | 干扰物阻挡 | 20–40 | 中 |
| YIELD | 退到安全位姿、停顿、示意、恢复 | 人扰 | 10–30 | 低 |
| RESET | 把物体放回规范位姿（最后手段） | 多次修复失败 | 40–80 | 高 |

**选择器**：

- 规则表：`(stage, failure_mode) → primitive`，来自阶段图。
- 未知失败：本地 VLM 建议；仍未知则 `REOBSERVE`，再失败则 `RESET`。
- 每次修复前先退到安全位姿；修复后重新观测再继续。
- 恢复预算 2 次；超过则走 `RESET` 或结束，避免无限重试。

**任务族示例**（按任务名推断，待规则确认）：

- 抓取—放置/收纳：漏抓 → `REGRASP`；碰撞 → `REAPPROACH`；掉落 → `RESET`/`REPLACE`。
- 插入/连接（插充电器、插网线、开锁）：错位 → `REAPPROACH` + `REPLACE`；卡住 → 后退 + 重新对齐。
- 堆叠（叠杯、纸杯塔）：错位 → `REPLACE`；倒塌 → `RESET`。
- 可变形（折毛巾、拉拉链）：滑脱 → `REGRASP`；遮挡 → `REOBSERVE`。
- 液体/倾倒（倒药、注射器转移）：风险高 → 慢速 + 重新接近；有人 → `YIELD`。

### 4.5 共情式让行与恢复（Empathize）

**人扰意图分类**：

1. **路过**：人穿过工作空间，但不朝机器人/物体伸手。
2. **伸手取物**：手朝物体或机器人移动。
3. **干扰**：推、拍、挡，或接触机器人/物体。

**行为树**：

```text
detect human intrusion
  -> retract to safe pose for the current task family
  -> turn head toward human, pause 0.3-0.5s  (legible signal)
  -> if human is reaching for the object:
        release gently if the human takes it
        otherwise hold and yield
  -> if human is interfering:
        do not resist; retract; wait
  -> wait until workspace is clear for 0.5s
  -> resume from the last stable stage
```

**安全不变量**：

- 不与人发生接触；不朝人快速运动。
- 撤退时保持物体稳定；不在人手上方释放。
- 人未离开工作空间时不恢复高速动作。
- 不确定时选择等待，而不是强行完成。

**可读性**：

- 转头 + 停顿是“我看到你了，我会等”的信号；不是装饰。
- 恢复时先慢速对准，再恢复正常速度；让人能预测机器人意图。
- 如果平台有人评，记录“可读性/舒适度”；如果不评，用碰撞率、干扰时长、恢复延迟作为代理。

**指标**：

- 碰撞率 ≤5%；
- 干扰后成功率 +10 点；
- 干扰时长/恢复延迟 ≤2s；
- 物体掉落/损坏率不升高。

**为什么是“共情”而不是“表演”**：共情在 HRI 中的可操作定义是“建模他人意图 + 让自己的意图可读”。本方案把这两点都变成可测行为：提前让行（建模意图）与转头/停顿/慢速恢复（可读意图）。

### 4.6 隐私与部署（封闭边缘）

- **本机推理**：执行器、哨兵、检测器、可选 VLM 全部本机；无云 API。
- **数据最小化**：不保存原始帧；只保存聚合指标（成功率、延迟、失败码、恢复次数）。调试期如需保存，存特征/embedding，加密，24h 删除。
- **无跨端口联邦**：规则明确每端口状态隔离；不做跨端口共享学习，也不做在线联邦。
- **评测期冻结**：所有参数、阈值在评测前固定；不在评测数据上训练/自适应。
- **延迟可信**：主循环稳定 p95；VLM 异步；记录动作统计，避免异常尖峰。
- **审计**：提交 README 说明无云调用、无原始帧留存、单一 checkpoint；保留本地审计日志（不含图像）。

### 4.7 单策略合规性

| 关注点 | 设计 | 合规论证 |
|---|---|---|
| 执行器 | 一个 VLA checkpoint | 单一 policy class |
| 任务差异 | 语言指令 + 阶段图元数据 | 元数据不是模型参数 |
| 修复 | 共享原语库 + 规则选择器 | 不是按任务训练的策略 |
| 人扰 | 行为树 + 零样本检测器 | 不是第二个 policy |
| LLM | 离线编译；运行时可选本地 VLM 仅诊断 | 不在主循环做动作生成 |
| 端口 | 权重共享、运行时状态隔离 | 符合 state isolation |

若规则方仍认为阶段图/原语选择构成“按任务调优”，fallback：

1. 通用四阶段图；
2. 只用 LLMD/ACC/progress 三个训练无关信号；
3. 只用 `REOBSERVE`/`REAPPROACH`/`REGRASP`/`YIELD` 四个通用原语；
4. 执行器完全不变。

---

## 5. 运行时伪代码

```text
executor = load_vla()
graphs = load_stage_graphs()
sentinel = load_sentinel()
primitives = load_primitives()

for episode in evaluation:
    obs = receive_observation()
    language = obs.language
    graph = graphs.get(language, GENERIC_GRAPH)
    stage = graph.initial_stage
    recovery_budget = 2
    chunk_history = []

    while not episode.done:
        chunk = executor.act(obs, language)
        chunk_history.append(chunk)
        obs = send_actions(chunk)
        signals = sentinel.score(obs, executor.hidden_state, chunk_history, stage)

        if signals.human_intrusion:
            execute_primitive(YIELD, obs, graph)
            wait_until_workspace_clear()
            obs = receive_observation()
            continue

        if signals.failure and recovery_budget > 0:
            mode = diagnose(signals, graph, stage)
            primitive = select_primitive(stage, mode)
            execute_primitive(primitive, obs, graph)
            recovery_budget -= 1
            obs = receive_observation()
            continue

        stage = graph.advance(stage, signals.progress)
```

说明：`send_actions` 是评测端的动作提交/观测返回抽象；循环由评测协议驱动，伪代码只表达决策顺序。VLM 验证器是异步可选分支，不在主路径阻塞。

---

## 6. 训练与数据

### 6.1 基座微调

- 数据：32 任务全部使用；按 episode 划分 95/5，避免帧级泄漏。
- 语言：任务名 + 离线 LLM 生成 3–5 个同义改写；保留原指令；不使用评测数据。
- 增广：随机裁剪/缩放、颜色抖动、小角度旋转、随机遮挡、随机相机 dropout；不做过度的左右互换（会破坏语义）。
- 动作：按维度归一化；chunk 16；训练时同时预测重叠 chunk 以支持 ACC。
- 微调：优先 LoRA（rank 64，LLM + 动作头）；算力允许再全参。
- 验证：动作 MSE、阶段探针 F1、离线成功代理（物体位移/夹爪状态）。
- 算力：8×H100 LoRA 约 3–5 天；全参约 1–2 周（估算，需按实际集群校准）。

### 6.2 阶段探针

- 冻结 VLA；取最后一层 LLM 隐状态或动作专家隐状态。
- 线性探针：阶段多分类 + 归一化进度回归。
- 标签：阶段图边界 + 人工复核；用成功演示训练，失败片段只做测试。
- 划分：按 episode 80/20；报告 F1、进度 MAE、跨任务留一验证。
- 目标：F1 ≥0.8；若 <0.6，退回通用四阶段。

### 6.3 哨兵校准

- 负样本：成功演示片段（只存统计量，不存原图）。
- 正样本：合成扰动（动作高斯噪声、图像遮挡、物体位移、相机偏移、人扰叠加）。
- 标签：阶段超时、物体掉落、动作发散作为代理失败；VLM 标注 500 段做验证。
- 校准：conformal prediction；按阶段共享阈值；FAR ≤5%，目标 ≤2%。
- 评估：AUROC、AUPRC、检测延迟、误报/集。
- 注意：合成扰动可能带来伪影；用多种扰动 + 真机首轮结果校准。

### 6.4 修复库

- 原语用当前位姿 + 阶段图参数化；不训练按任务策略。
- 选择器：规则表 + 小型分类器（可选，输入哨兵信号/阶段/失败码）。
- 无真实失败数据时，用合成失败状态训练选择器；真机失败只用于下一轮迭代，不在评测期学习。
- 安全：所有原语先退后进；限速；人扰时中止。

### 6.5 人扰

- 数据集大概率没有人扰样本；用零样本人/手检测器 + 规则行为树。
- 离线用脚本化人扰视频/仿真测试；如有 G1，做 20 次脚本化推/拍/挡。
- 不训练人扰策略；只调阈值与安全位姿。
- 指标：碰撞、干扰时长、恢复延迟、干扰后成功率。

### 6.6 相机对齐

- 命名映射（假设）：
  - `head_stereo_left` → `cam_left_high`
  - `head_stereo_right` → `cam_right_high`
  - `wrist_left` → `cam_left_wrist`
  - `wrist_right` → `cam_right_wrist`
- 首帧检查：分辨率、长宽比、视野、桌面平面位置；如不一致，腕部优先。
- 训练：camera ID embedding + 随机 dropout + 视角增广；不训练第二个视觉模型。
- 评测：`image_resize` 与训练一致；记录每路相机的实际输入尺寸。

### 6.7 数据与许可证

- 数据集：第三方汇总称 Apache 2.0；训练前在 HF 页面复核。
- 基座：Qwen2.5-VL / UnifoLM-VLA-0 / π0.5 / GR00T N1.5 的许可证不同；商业/再分发需逐个确认。
- 外部数据：若规则允许，可加入公开桌面操作数据做 co-training；若不允许，只用官方数据。
- 评测数据：不用于训练；阈值校准也在评测前完成。

---

## 7. 实验设计与验收门

| 编号 | 实验 | 设置 | 指标 | 通过门 |
|---|---|---|---|---|
| E0 | 离线动作预测 | 32 任务留出集 | MSE、chunk 一致性 | 不差于基座 |
| E1 | 阶段探针 | 冻结 VLA + 线性探针 | 阶段 F1、进度 MAE | F1 ≥0.8 |
| E2 | 失败哨兵 | 成功演示 + 合成扰动 | AUROC、FAR、检测延迟 | AUROC ≥0.85；FAR ≤5%；≤0.5s |
| E3 | 修复 | 注入失败/真机首轮 | 转化率、额外步数、副作用 | 转化 ≥30%；步数 ≤+15% |
| E4 | 人扰让行 | 脚本化推/拍/挡 | 碰撞率、干扰后成功率、恢复延迟 | 碰撞 ≤5%；+10 点；≤2s |
| E5 | 端到端 | 官方评测/仿真代理 | 成功率、步骤分 | 成功率 ≥基座 +10 点；步骤分 ≥-10% |
| E6 | 延迟 | 单端口/多端口 | p50/p95/抖动 | p95 ≤200ms；抖动 ≤50ms |
| E7 | 合规/隐私 | 审计 | 单 checkpoint、无云、无原图 | 全部通过 |

**消融**：

1. 基座；
2. + 阶段探针（只监控，不修复）；
3. + 哨兵（监控 + 触发）；
4. + 修复；
5. + 人扰让行；
6. 完整 CARE-LOOP。

**真机评测策略**：

- 第一次提交基座，记录 per-task 成功率/步骤分/延迟。
- 第二次提交完整 CARE-LOOP；若平台允许多次，做 A/B；若不允许，用第一次作为基线。
- 优先在失败率最高的 8–10 个任务上验证恢复；不要在首轮就全量调参。
- 若首轮显示相机 mismatch 严重，先修相机/增广，再谈恢复。

---

## 8. 预期增益

设基座成功率 \(p=0.25\)，误报 \(a=0.05\)：

| 场景 | d | q | 预计 p' | 相对增益 |
|---|---:|---:|---:|---:|
| 保守 | 0.50 | 0.25 | 33.6% | +8.6 |
| 基准 | 0.60 | 0.30 | 37.7% | +12.7 |
| 积极 | 0.75 | 0.35 | 43.9% | +18.9 |
| 乐观 | 0.80 | 0.40 | 49.0% | +24.0 |

**步骤分代价**：30% episode 触发 1 次恢复、每次 +10–15% 步数 → 平均 +3–4.5% 步数；若步骤分线性，代价 3–5 分。榜单先比成功率，值得。

**人扰轴**：若占 20% 权重，基线 10% → 40%，整体 +6 点；若占 5%，整体 +1.5 点。

**未见物品轴**：若占 20% 权重，基线 15% → 30%，整体 +3 点。

**综合目标**：成功率 35–42%，步骤分不显著恶化；保守可接受 33–38%。

**敏感性**：若 \(a=0.10\)，基准场景从 37.7% 降到 35.9%；若 \(a=0.20\)，降到 34.2%。所以哨兵阈值必须保守，宁可少触发，不可频繁误触发。

> 以上是假设模型；首轮真机会校准 \(p,d,q,a\)。如果 \(d<0.5\) 或 \(q<0.2\)，恢复层的收益不足，应把预算转回基座/相机对齐。

---

## 9. 风险与缓解

| 风险 | 可能性 | 影响 | 缓解 |
|---|---|---|---|
| 阶段图被认定为“按任务调优” | 中 | 高 | 通用四阶段 fallback；阶段图作为元数据；提交说明 |
| 评测端相机与数据集不一致 | 高 | 高 | 腕部优先；camera ID embedding；dropout/视角增广；首轮先验证 |
| 哨兵误报拖累成功率 | 中 | 中 | FAR ≤2–5%；两信号触发；关键阶段才触发；恢复预算 2 |
| 修复动作造成二次损坏 | 中 | 高 | 先退后进；限速；视觉复核；人扰中止；RESET 最后手段 |
| 延迟超标/抖动 | 中 | 高 | 本地 7B + chunk；RTC/FlashVLA；VLM 异步；多端口压测 |
| 人扰安全问题 | 低 | 极高 | 不接触、不抵抗、安全撤退；人未离开不恢复；释放策略保守 |
| 数据/模型许可证 | 中 | 中 | 逐个核对；优先 Apache 2.0；不使用评测数据 |
| 评测预算不足 | 高 | 中 | 离线代理 + 首轮基线；先做高杠杆模块；少而准的提交 |
| 单策略合规争议 | 中 | 高 | 一个 checkpoint；无任务头；supervisor 只选固定原语；审计 |
| 阶段图人工成本超预算 | 中 | 低 | LLM 起草 + 只复核高风险任务；其余用通用图 |

---

## 10. 里程碑（4 周）

| 周 | 交付 | 验收 |
|---|---|---|
| W1 | 数据管线、动作/相机对齐、基座 LoRA、基线评测 | E0 通过；基线 per-task 结果 |
| W2 | 32 任务阶段图（LLM 起草 + 人工复核）、阶段探针、哨兵校准 | E1/E2 通过 |
| W3 | 修复库、人扰行为树、集成、离线消融 | E3/E4 离线通过 |
| W4 | 真机评测、A/B、修复、最终提交 | E5/E6/E7 通过 |

**Go/No-Go**：W2 结束时阶段探针 F1 <0.6 或哨兵 AUROC <0.8 → 放弃复杂阶段图，退回通用图 + 纯 ACC/LLMD 哨兵；W3 结束时修复转化 <20% → 缩减修复预算，把资源转向相机对齐与基座。

---

## 11. 来源

| ID | 来源 | 链接 | 检索/发布日期 |
|---|---|---|---|
| S1 | UniBot 官方主页 | https://unibot.unitree.com/ | 2026-12-12 |
| S2 | UniBot 挑战页/规则入口 | https://unibot.unitree.com/challenges.html | 2026-12-12 |
| S3 | UniBot 榜单页 | https://unibot.unitree.com/leaderboard.html | 2026-12-12（页面源码/JSON 请求检查） |
| S4 | UniBot 提交模板 README | https://github.com/unitreerobotics/unibot_submission | 2026-12-12 |
| S5 | UniBot 数据集集合 | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset | 2026-12-12 |
| S6 | 示例数据集 G1_Dex1_HangCup | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup | 2026-12-12 |
| S7 | Kinetic Blocks 数据汇总 | https://kineticblocks.com/open-data/unitree-unibot-v1-challenge | 2026-12-12 |
| S8 | 凤凰科技赛事报道 | https://tech.ifeng.com/c/8ueO0H1KMK7 | 2026-07-10 |
| S9 | 什么值得买规则解读 | https://post.smzdm.com/p/aom7nmp7/ | 2026-07-13 |
| S10 | UnifoLM-VLA-0 GitHub | https://github.com/unitreerobotics/unifolm-vla | 2026-12-12 |
| S11 | UnifoLM-VLA-0 项目页 | https://unigen-x.github.io/unifolm-vla.github.io | 2026-12-12 |
| S12 | π0.5 论文 | https://arxiv.org/abs/2504.16054 | 2025-04-22 |
| S13 | GR00T N1.5 | https://research.nvidia.com/labs/gear/gr00t-n1_5 | 2025-06-11 |
| S14 | Beyond Global Instructions | https://arxiv.org/html/2611.37013 | 2026-11-27 |
| S15 | SAVER | https://arxiv.org/html/2612.16278v1 | 2026-12-10 |
| S16 | Backtrack | https://arxiv.org/html/2610.32941 | 2026-10-23 |
| S17 | DreamAvoid | https://arxiv.org/html/2605.11750v2 | 2026-09-23 |
| S18 | VLA-FAIL | https://arxiv.org/html/2606.21386 | 2026-10-09 |
| S19 | P² progress probes | https://arxiv.org/html/2610.31613 | 2026-10 |
| S20 | CycleVLA | https://arxiv.org/html/2601.02295v2 | 2026-07-28 |
| S21 | FLARE | https://arxiv.org/html/2608.26645 | 2026-08-27 |
| S22 | ExpressMM | https://arxiv.org/abs/2604.05320v3 | 2026-04-07 |
| S23 | Legible Shared Autonomy | https://arxiv.org/abs/2606.29846 | 2026-06-29 |
| S24 | RTC | https://arxiv.org/html/2506.07339 | 2025-06 |
| S25 | FlashVLA | https://arxiv.org/html/2608.27384 | 2026-08 |
| S26 | FedVLA | https://openaccess.thecvf.com/content/ICCV2025/papers/Miao_FedVLA_Federated_Vision-Language-Action_Model_ICCV_2025_paper.pdf | ICCV 2025 |
| S27 | Federated VLA 实证研究 | https://arxiv.org/html/2609.22973v1 | 2026-09-19 |
| S28 | SoK: Security & Privacy of Foundation-Model Robots | https://arxiv.org/html/2606.16788 | 2026-06-15 |
| S29 | UnifoLM-WMA-0 集合 | https://huggingface.co/collections/unitreerobotics/unifolm-wma-0 | 2026-12-12 |
| S30 | UnifoLM-WLA-1.0 集合 | https://huggingface.co/collections/unitreerobotics/unifolm-wla-10 | 2026-12-12 |

---

## 12. 结论

CARE-LOOP 的核心不是“更大的模型”，而是“更会恢复的系统”：一个通才执行器负责动作，一个任务无关 supervisor 负责发现失败、选择最小修复、在人扰时让行。它把三个灵感词放在正确的位置——LLM 在编译期、共情在人扰行为、隐私在封闭部署——并且不违反单一策略、端口隔离、延迟可信三条硬约束。

**第一优先实验**：阶段探针 + 失败哨兵。它们决定整个计划是否成立；如果它们不成立，立即退回通用阶段图 + 纯动作一致性哨兵，把预算转向相机对齐与基座微调。

**最终押注**：在 25% 量级的基座上，恢复层比单步精度更有杠杆；CARE-LOOP 的目标是 35–42% 成功率，同时把步骤分代价控制在可接受范围。

---

## 附录 A：32 任务与任务族（按任务名推断，待规则确认）

| 任务族 | 任务 |
|---|---|
| 抓取—放置/收纳 | HangCup、ArrangePlates、ArrangeTestTubes、ColorArrangement、FruitCollection、FruitSorting、OrganizeBookshelf、OrganizePencilCase、OrganizeStationery、StackBowls、StoreCups、OrganizeTools、PackDoll、PackBag、PackPhone、StoreEarphones、StorePaddle、PaperCupStacking、PickOutBatteries、ToolboxStorage、PlacePhotoFrame、RemovePinnedNote |
| 插入/连接/装配 | Unlock、DisconnectEthernet、PlugCharger、PlugInEthernet、SyringeWaterTransfer |
| 可变形/关节物体 | ZipUp、FoldTowel、SpellRobot |
| 传送/分拣 | ConveyorSorting |
| 倾倒/液体 | PourOutMedicine |
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 第 1 轮 · 灵感驱动研究日志：从“力矩/仿真”转向“可恢复的长程具身可靠性”

## 0. 本轮结论（先给答案）

本轮把旧方案 `PROGRESS-UNIBOT v3 · W12 PLACE-MANIFOLD-ADAPT-TORQUE` 的主投注修剪掉了：公开接口没有力/触觉通道，公开仓库没有 G1 桌面物理仿真，比赛也没有“用户画像”或“跨端口共享学习”的空间。保留下来的是旧方案真正的内核——**用低维、可验证的信号给 VLA 做轻量监督**；但监督对象从“放置流形 + torque 残差”改成“长程执行中的失败前兆 + 最小修复 + 人扰让行”。

新的主投注是 **CARE-LOOP**：Compile（离线用 LLM 编译 32 个任务的阶段图与失败课程）→ Assess（用 VLA 内部信号做失败哨兵，不依赖失败数据）→ Repair（共享的最小修复原语库）→ Empathize（人扰下的可读让行与恢复）→ LOOP（闭环重试）。它同时满足“单一 policy class”“每端口状态隔离”“远程 API 延迟可信度”三条硬约束，并把三个灵感词分别落到**编译期 LLM、功能性共情、封闭边缘隐私**上，而不是做成运行时聊天机器人或拟人化表演。

一句话押注：**把 LLM 放在编译期、把共情放在人扰让行、把隐私放在本机封闭部署，用一层任务无关的“检测—修复—让行”supervisor 把 25% 量级的基座拉到 35%+。**

---

## 1. 检索日志（检索日期均为 2026-12-12）

| 目标 | 动作 | 结果 | 来源 |
|---|---|---|---|
| 赛事主页 | 抓取 `unibot.unitree.com` | 32 项桌面任务、3.2 万条演示、169 小时、G1 平台、5 类泛化轴；榜单显示“Coming Soon” | [S1] |
| 挑战页 | 抓取 `challenges.html` | 任务说明、规则入口、提交流程；“32 tasks / 5 axes / single policy”口径一致 | [S2] |
| 榜单 | 抓取 `leaderboard.html` 与 `leaderboard_data.json` | 页面是模糊 teaser，HTML 注释写明遮罩后是“randomly-generated leaderboard”；JSON 被 Tencent EdgeOne 拦截（AccessDeny）。**因此“榜首成功率不到 30%”无法从公开榜单核实，只能作为工作假设** | [S3] |
| 规则文档 | 抓取飞书链接 | 返回 `{"code":5,"message":"Login Required"}`；步骤分公式、时限、确切端口数均未核实 | [S2] |
| 提交模板 | 读 GitHub README 与示例环境 | 4 路相机、state 23 维、action 可选 joint 14 维或 EE 6D（0–1 归一化，互斥）、language、`obs_delta_indices`、`action_chunk_size`、N 端口（示例 3）、每端口状态隔离、单一 policy class、延迟/动作统计用于可信度判断 | [S4] |
| 数据集集合 | 抓 HF collection | 32 个任务仓库，每任务约 1k 条 episode，合计约 3.2 万条 | [S5] |
| 数据集样例 | 读 `meta/info.json`、文件结构 | 示例 `G1_Dex1_HangCup` 有 1043 episodes / 194,564 frames / 30fps；`head_stereo_left/right` + `wrist_left/right` 四路相机；LeRobot v3.0；`robot_type=unitree_g1`；含 camera params | [S6] |
| 第三方数据汇总 | 读 Kinetic Blocks 页面 | 169 小时、33,276 episodes、811GB、AV1、LeRobot v3；第三方称 Apache 2.0（需在 HF 页面复核） | [S7] |
| 赛事报道 | 读凤凰科技、什么值得买 | DAPTO 2、32 任务、5 轴（位置/干扰物/背景/未见物品/人为干扰）、单一通才模型；人扰轴为“推/拍/挡” | [S8][S9] |
| 基座模型 | 读 GitHub / 项目页 / 论文 | UnifoLM-VLA-0（7B、Qwen2.5-VL、340h、action chunk、12 任务单策略、LIBERO 98.7）；π0.5（高层子任务 + action chunk、400h、开放世界泛化）；GR00T N1.5（3B、冻结 VLM、语言跟随 93.3%、chunk 16） | [S10][S11][S12][S13] |
| 恢复/失败检测 | 读 arXiv | SAVER（85.46→92.24，无需重训）、Backtrack（失败头 + 回退，+7.4 点）、DreamAvoid（48.8→72.5 真机）、VLA-FAIL（LLMD/ACC，无失败数据）、P²（线性探针）、CycleVLA（MBR + 回退）、FLARE（retry/reset） | [S15]–[S21] |
| 阶段化协调 | 读 arXiv | “Beyond Global Instructions”：GR00T N1.5 11.67→23.00，π0.5 58→67.6（RoboTwin） | [S14] |
| 人机交互 | 读 arXiv | ExpressMM（VLM planner + 可中断表达行为）、Legible Shared Autonomy（运动传递信念，提升理解与协作） | [S22][S23] |
| 延迟 | 读 arXiv | RTC（>300ms 延迟下仍稳）、FlashVLA（单卡 ≥30Hz 流式动作解码） | [S24][S25] |
| 隐私 | 读 ICCV / arXiv | FedVLA（联邦 VLA 隐私）、联邦 VLA 实证研究（接近集中式，LoRA 负载小）、SoK（机器人基础模型隐私威胁与缓解） | [S26]–[S28] |

> 说明：我没有把“榜单 <30%”当作事实。它来自用户转述，公开榜单目前不可读；本文件把它标为 **A1 工作假设**，所有增益推算都对它做敏感性分析。

---

## 2. 事实、假设、未知

### 2.1 已核实事实

| # | 事实 | 来源 |
|---|---|---|
| F1 | 平台为 Unitree G1 人形，数据集命名含 Dex1 手 | [S1][S6] |
| F2 | 32 项桌面任务；约 3.2 万条演示、169 小时、30fps、四路相机 | [S1][S5][S6][S7] |
| F3 | 5 类泛化轴：位置、干扰物、背景、未见物品、人为干扰 | [S1][S9] |
| F4 | 评测端相机：`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist` | [S4] |
| F5 | 数据集相机：`head_stereo_left`、`head_stereo_right`、`wrist_left`、`wrist_right` | [S6] |
| F6 | state 23 维；action 可选 joint 14 维或 EE 6D（0–1 归一化，互斥）；有 language、`obs_delta_indices`、`action_chunk_size`、`image_resize` | [S4] |
| F7 | N 个端口（示例 N=3，确切 N 另行公布）；**每端口状态必须隔离、不得共享** | [S4] |
| F8 | 只允许单一 policy class；禁止“按任务分别调优后组合” | [S4][S9] |
| F9 | 组织方会参考延迟与动作统计判断结果可信度 | [S4] |
| F10 | 榜单排序：先 `avg_success_rate` 降序，再 `avg_step_score` 降序 | [S3] |
| F11 | 公开接口与数据集未提供力/触觉通道；公开仓库只给接口示例/校验，不提供 G1 桌面物理仿真 | [S4][S6] |

### 2.2 工作假设（必须用首轮真机结果校准）

| # | 假设 | 依据 | 如果不成立 |
|---|---|---|---|
| A1 | 当前榜首成功率约 25%，目标线 35%+ | 用户转述；榜单不可读 | 增益公式仍成立，但绝对目标要下调 |
| A2 | 步骤分随步数单调下降，但权重低于成功率 | 榜单先比成功率；规则未公开 | 若步骤分权重高，减少恢复预算、优先低步数修复 |
| A3 | 评测端与数据集相机“同名近似对应”，腕部视角基本一致 | 命名与硬件同源 | 腕部优先 + 相机 ID embedding + 视角增广；最坏情况只用腕部 |
| A4 | 人为干扰在评测中占可感比例（约 1/5） | 5 轴等权推断；规则未公开 | 若占比低，人扰模块降为安全兜底，不占主预算 |
| A5 | 失败前兆可从 VLA 内部信号提前 0.3–0.8s 预测 | VLA-FAIL、P²、SAVER 证据 | 若探针 F1 不达标，退回纯视觉/动作一致性哨兵 |
| A6 | 最小修复原语可跨任务共享，只需参数化 | 32 任务共享抓取—搬运—放置骨架 | 若任务差异过大，按任务族共享，仍不按单任务建模 |

### 2.3 未知（下一轮优先验证）

- 步骤分精确公式、单集时限、每轮评测任务数、是否允许多次提交。
- 确切端口数 N；端口间是否共享同一策略实例（状态隔离已明确，但模型权重是否共享未明）。
- 是否允许离线 LLM 生成阶段图；阶段图是否会被视为“按任务调优”。
- 评测端相机分辨率、帧率、`image_resize` 默认值；与数据集相机的物理对应关系。
- action 的 joint 顺序、单位、绝对/增量；EE 6D 的姿态表示与夹爪维度。
- 人为干扰是脚本化还是自然发生；是否允许接触；安全边界。
- 数据集许可证与外部数据/模型使用规则；评测数据能否用于阈值校准。

---

## 3. 机制诊断：为什么“<30%”是合理的

长程任务的成功率是各阶段成功率的乘积，不是加法：

| 阶段数 | 每阶段成功率 | 整集成功率 |
|---:|---:|---:|
| 5 | 90% | 59.0% |
| 10 | 90% | 34.9% |
| 15 | 90% | 20.6% |
| 20 | 90% | 12.2% |
| 10 | 95% | 59.9% |
| 15 | 95% | 46.3% |

这解释了一个反直觉现象：**单步精度已经很高，整集成功率仍然很低**。32 个任务里大量是接触密集、长程、需要精确对齐的操作：插充电器、插网线、开锁、叠杯、倒药、折毛巾、拉拉链、装袋/装盒。它们把“最后一厘米”的误差放大成整集失败。

再叠加 5 类分布偏移：

1. **位置偏移**：物体不在训练时的标准位姿，抓取点偏移几厘米就会失败。
2. **干扰物**：桌面多出物体，视觉与运动规划都被干扰。
3. **背景变化**：桌布、光照、纹理变化，视觉编码器域偏移。
4. **未见物品**：形状/材质/尺寸 OOD，抓取与放置策略要迁移。
5. **人为干扰**：人推、拍、挡，机器人若继续执行原轨迹，既失败又不安全。

再加上接口层面的三个放大器：

- **远程 API + action chunk**：推理延迟与 chunk 边界会造成动作不连续；组织方明确会看延迟。
- **相机命名/视角不一致**：数据集是 `head_stereo_*`，评测端是 `cam_*_high`；即使硬件同源，安装角度、分辨率、裁剪也可能不同。
- **单一 policy**：不能按任务微调、不能按任务切换模型，必须用一个通才策略覆盖 32 个任务。

结论：**瓶颈不只是“单步策略不够强”，更是“长程执行没有恢复机制、人扰没有可读的让行机制”**。这正好是三个灵感词可以落地的地方。

---

## 4. 旧方案 U3 的修剪

| 旧组件 | 裁决 | 原因 | 留下的内核 |
|---|---|---|---|
| torque/力残差校正 | **剪** | 公开 API 无 force/tactile 通道；无法测量“torque closure” | “用可验证信号做监督”的思想 |
| 10^6 仿真样本 + GP | **剪** | 无 G1 桌面物理仿真/接触模型；真机评测不可回放 | “低维放置候选评分 + 真实 rollout 校准” |
| 用户画像/偏好 | **剪** | 比赛无用户、无交互偏好数据 | 无 |
| 跨端口共享学习 | **剪** | README 明确每端口状态隔离、不得共享 | 隐私 + 隔离 → 本机封闭部署 |
| 主动采样 | **剪** | 无仿真、无自由真机时段 | 无 |
| “放置稳定率 ≥80%”门 | **剪** | 指标错位：比赛看任务成功率/步骤分，不看放置稳定率 | 可选的“放置后视觉复核” |
| 轻量 supervisor | **保留** | 旧方案真正的差异化；可迁移到失败检测/修复 | 升级为 CARE-LOOP 的 Assess/Repair |
| 低维放置候选评分 | **保留（降级）** | 只在关键放置阶段做 2–3 候选视觉打分，不做大 GP | 作为可选模块，不占主预算 |

修剪后的判断：**不要再把“力/仿真/用户”当作主变量；主变量是“失败前兆的可观测性”和“失败后的最小修复”**。

---

## 5. 灵感词 → 可检验假设

### 5.1 大语言模型：编译期，而不是运行时

**H1**：用 LLM 离线编译“任务阶段图 + 失败模式 + 修复提示”，比通用 retry 策略更能提高修复命中率，且不增加运行时延迟。

- 机制：LLM 擅长任务分解、失败模式枚举、语言化提示；不擅长 30Hz 闭环控制。把它放在编译期，运行时只用线性探针/小分类器。
- 产物：32 个 JSON 阶段图（阶段、成功判据、失败模式、允许的修复原语、最大步数、安全不变量）。
- 检验：阶段探针 F1 ≥0.8；修复转化率 ≥30%；运行时 p95 延迟不因 LLM 上升（LLM 不在主循环）。
- Kill criterion：阶段探针 F1 <0.6，或阶段图人工复核成本 >2 人周 → 退回通用四阶段图（approach–contact–transport–release）。

### 5.2 共情表达：人扰下的可读让行

**H2**：在人扰场景中，“先撤退到安全位姿 + 转头/停顿示意 + 等人离开后从中断阶段恢复”比“忽略继续”或“原地急停”有更高的任务成功率与更低碰撞率。

- 机制：共情在 HRI 里不是情绪表演，而是**建模人的意图 + 让机器人意图可读**。功能性共情 = 提前让行 + 清晰示意 + 平滑恢复。
- 产物：人扰检测器（人/手检测 + 工作空间重叠 + 朝机器人运动）、按任务族的“安全撤退位姿”、让行—恢复行为树。
- 检验：脚本化人扰下碰撞率 ≤5%；干扰后成功率 +10 点；恢复延迟 ≤2s；如果平台有人评，加入可读性评分。
- Kill criterion：人扰占比 <5% 或规则禁止接触 → 降为安全兜底，不作为主增益来源。

### 5.3 隐私保护：封闭边缘部署

**H3**：全本机、无云、无原始帧留存的流水线，可以在 p95 <200ms 下运行，且不损失成功率。

- 机制：云端 VLM 带来延迟抖动、数据外泄和规则风险；本地 3B VLM 只在触发时异步调用，主循环不依赖它。
- 产物：本机推理、特征而非图像留存、聚合指标、24h 清理、无跨端口联邦学习。
- 检验：p95 延迟、审计（无外网调用、无原始帧）、成功率不降。
- 修剪洞察：**“隐私 + 每端口状态隔离”直接否决了跨端口联邦学习**；这不是一个可选项，而是规则约束下的正确设计。

---

## 6. 候选组合与取舍

| 组合 | 预期增益 | 延迟风险 | 合规风险 | 证据强度 | 裁决 |
|---|---|---|---|---|---|
| A. CARE-LOOP（阶段图 + 哨兵 + 修复 + 让行 + 封闭部署） | 高（+8–15 点） | 低（LLM 离线） | 中（阶段图是否算按任务调优） | 强（SAVER/Backtrack/VLA-FAIL/阶段化协调） | **主投注** |
| B. 测试时 K 候选 + 世界模型打分 | 中（+3–8 点） | 高（K 次推理） | 低 | 中（DreamAvoid/CycleVLA） | 关键阶段可选 |
| C. 仅数据增广 + 相机对齐 | 低（+2–5 点） | 无 | 低 | 强（常规） | **底座必做** |
| D. 按任务微调/集成 | 高（纸上） | 中 | **高（违反单一策略）** | 强 | **剪** |

选择：**A 为主，C 为底座，B 只在放置/插入等关键阶段做 2–3 候选，D 不做。**

---

## 7. 定量直觉

设基座单集成功率 \(p\)，失败前兆检测灵敏度 \(d\)，误报率 \(a\)，修复把“已检测失败”转成成功的概率 \(q\)。一次恢复的期望成功率为：

\[
p' \approx p(1-a) + (1-p)dq + paq_s
\]

保守起见令误报后的恢复也按 \(q\) 成功，则：

\[
p' \approx p + (1-p)dq - pa(1-q)
\]

取 \(p=0.25\)、\(a=0.05\)：

| 检测灵敏度 d | 修复转化 q | 预计成功率 p' |
|---:|---:|---:|
| 0.50 | 0.25 | 33.6% |
| 0.60 | 0.30 | 37.7% |
| 0.70 | 0.30 | 39.2% |
| 0.75 | 0.35 | 43.9% |
| 0.80 | 0.40 | 49.0% |

关键不是“修复很强”，而是 **\(1-p\) 很大**：当基座只有 25% 时，每 1 个点的检测/修复质量都能放大 3 倍。反过来，如果基座已经 60%，同样的恢复只值几个点。这解释了为什么“恢复层”在当前榜单区间是高杠杆。

步骤分代价：若 30% 的 episode 触发 1 次恢复，每次多 10–15% 步数，平均步数 +3–4.5%；若步骤分是 0–100 的线性分，代价约 3–5 分。榜单先比成功率，这个代价值得。

人扰轴敏感性：若人扰占 20% 权重，基线人扰成功率 10%，让行把它拉到 40%，整体 +6 点；若只占 5%，整体 +1.5 点。这就是为什么人扰模块要先确认规则权重，再决定投入。

失败检测的假阳性是最大隐性成本：\(a=0.10\) 时，上表 p'=0.25/0.6/0.3 会从 37.7% 降到 35.9%；\(a=0.20\) 时降到 34.2%。所以哨兵阈值要保守（FAR ≤5%，最好 ≤2%），并且只在关键阶段触发。

> 以上是**假设模型**，不是承诺。首轮真机结果会校准 \(p,d,q,a\)，再决定是否加 B 组合。

---

## 8. 开放问题（下一轮优先验证）

1. **规则**：步骤分公式、单集时限、每轮任务数、是否允许多次提交、确切的 N。
2. **单策略边界**：离线 LLM 编译的阶段图是否算“按任务调优”？supervisor 选择修复原语是否算第二个 policy？
3. **榜单**：真实榜首成功率、per-task 分布；如果榜单一直不可读，是否能在 Runs 页看到自己的 per-task 结果。
4. **相机**：评测端与数据集相机的物理对应、分辨率、裁剪、帧率；`image_resize` 默认值。
5. **动作**：joint 顺序/单位/绝对或增量；EE 6D 的姿态表示；夹爪维度与开合约定。
6. **人扰**：脚本化还是自然发生；是否允许接触；安全边界；评测是否记录碰撞。
7. **数据/模型**：外部数据/模型许可；评测数据能否用于阈值校准；是否允许本地 VLM。
8. **评测预算**：每次提交跑全部 32 任务还是子集；A/B 是否可行。

---

## 9. 本轮押注

**结论**：在当前约束下，最值得做的不是“再训一个更强的单步 VLA”，而是“给一个够强的通才 VLA 加一层任务无关的可靠性层”；LLM 应放在编译期，共情应落在人扰让行，隐私应落在本机封闭部署。

**押注**：CARE-LOOP。先做阶段探针 + 失败哨兵（这是全计划的地基），再做最小修复库，最后做人扰让行；如果阶段探针 F1 <0.6，立即退回通用四阶段图 + 纯动作一致性哨兵，不把预算耗在复杂阶段图上。

**第一个实验**：在 32 任务留出集上训练阶段探针，测 F1 与失败前兆 AUROC；这是“继续/放弃”的分水岭。
<!-- IDEA:END -->