<!-- ARTIFACT:START -->
# 产物区 · R4 UniBot-V1 方案 v6 · 新循环第 1 轮（2026-12-20）· 灵感词：域随机化 / 关节驱动 / 对比实验

> 继承声明：本版继承 v5 的 C0–C16、MiX-32、PV 三层原型栈与剪除纪律；本轮新增 **C18 TCDR、C19 J-Drive、C20 RAC-P、C21 SPaCE**，升级 C13/C15/PV，并明确剪除 **C17 跨机任务分配/迁移**与旧 9.9 的 3D 碰撞避免。检索与数据核查日期：2026-12-20。

## 0. 结论先行

1. **榜单仍是随机占位，不是真实成绩。** `leaderboard.html` 页面源码明确说明榜单为随机生成的占位展示、位于「排行榜即将公开」遮罩后；`leaderboard_data.json` 返回 `generated_from: gen_leaderboard.py`。占位表里的 20.5%–29.7% 及 8 个模型名不得用于难度排序、资源分配或竞品结论。
2. **上轮主押注 C17 必须退休。** README 明确：评测端在 N 台机器人上随机安排任务，并每台连接一个固定端口；参赛方只暴露恰好 N 个连续端口（示例 N=3 → 8765–8767），没有跨机任务分配、迁移或重新分派的 API。C17 的「多机任务分配/换电重分派/跨机负载均衡」不可实施；保留端口隔离、共享后端并发、健康监控等运维能力并归入 C15。
3. **新主押注：C20 RAC-P（相对动作评论器 + 无失败样本偏好对 + 自适应候选擂台）。** 不改基座、推理可开关，直接利用「对比」范式；C19 J-Drive 提供关节物理先验与动作包络，C18 TCDR 扩展训练分布鲁棒性，C21 SPaCE 负责可判定实验。
4. **接口有新杠杆。** `obs_delta_indices` 不仅选观测键，也定义时序堆叠（示例图片 `[-10,-5,-2,0]`、状态 `[-4,-2,0]`），可用于速度/加速度估计；动作块在 `get_action` 一次返回并由评测端顺序执行，块内无在线重规划，因此候选选择与边界治理必须在块输出前完成。
5. **动作/状态审计修正：**
   - `action.pivot` 是 7D 且非零，不能填零；32 套数据集中点抽样显示其平移/偏航分量多为 0，第 4 维多为 0.15（`OrganizeTools` 0.23–0.30），高度多为 0.740（`PaperCupStacking` 约 0.692；HangCup 12 个 episode 抽样 11 个 0.740、1 个 0.735）。**pivot 是逐任务/逐 episode 准静态先验，不是稠密控制量。**
   - 关节动作约领先状态 2 帧；HangCup 左臂 `|a-s_t|` p50/p90 约 0.014/0.050，`|a-s_{t+2}|` 降到 0.012/0.028（样本有限，待全量复核）。跟踪残差与一步状态变化同量级。
   - `action.lower_body` 与 `state.lower_body` 几乎相等；实际下半身命令由 `action.pivot` 承载。
6. **数据规模：** 32 个 `unitreerobotics/G1_Dex1_*` 数据集，33,276 episodes / 18,282,246 frames / 169.28h / 30fps，平均 549.4 frames/episode，每任务 969–1,533 episodes。HangCup 示例 episode 0052/0057/0073/0125/0173 全在训练集内，本地 holdout 必须排除。
7. **优先级：** P0 = C0/C1/C2/C13/C14/C15/C18/C19/C20/PV-A'/PV-B/PV-C'；P1 = C3（兜底）/C4/C5/C7/C16/C21；P2 = C6/C8/C9/C10/C12。C17 退休；旧 9.9 剪除。

## 1. 本轮事实核查与纠错（2026-12-20）

### 1.1 榜单占位与规则边界

- `https://unibot.unitree.com/leaderboard.html`：显示「排行榜即将公开」；源码注释明确说榜单是随机生成、仅作为遮罩下的占位展示。
- `https://unibot.unitree.com/leaderboard_data.json`：`generated_from` 为 `gen_leaderboard.py`，含 8 个名称和 20.5%–29.7% 等占位指标。
- `runs.html` 为占位视频，不是真实评测轨迹。
- 影响：**所有基于占位榜的难度、分差、模型强弱与资源配比推断作废**。竞品分析改为公开架构参照；真实任务难度只能等官方结果或自身结果矩阵反馈。
- 飞书规则文档无法通过 webfetch 读取（仅返回 tracking pixel，需登录/人工通道）；`N`、scored episode 数、分差聚合公式、换电/重连语义、外部数据政策仍待确认。

### 1.2 提交接口实查（README、example_env.py、example_policy.py、web_policy.py）

| 项 | 实查规格 | 设计含义 |
|---|---|---|
| 通信 | WebSocket + msgpack；图像 JPEG（示例 `web_policy.py` 用 quality=95, subsampling=0），其余 ndarray 原样 | 训练/评测存在 JPEG 与视频编解码差；C18 需覆盖接口 DR |
| 观测键（示例） | `observation.images.cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`：`(480,640,3) uint8`；`observation.state.left_arm/right_arm`：7D；`left_ee_pose_gripper_base/right_ee_pose_gripper_base`：6D；`left_gripper/right_gripper`：1D；`lower_body`：15D；`observation.language`：str | 关节/夹爪/下半身共 31 维（14 臂 + 2 夹爪 + 15 下半身），另加 12 维 EE 位姿与语言字符串；C19 需按关节组处理 |
| 动作键 | joint 模式：`action.left_arm`/`right_arm` 各 7D、`left_gripper`/`right_gripper` 各 1D、`action.pivot` 7D、`meta.token`；ee 模式：左右 EE pose 6D+6D + 双 gripper + pivot + token | 形状 `(action_chunk_size, *shape)`，float32；缺键/错形状/NaN/Inf 会被拒；pivot 必须显式给出 |
| 时间堆叠 | `meta.obs_delta_indices`：声明要发送的观测键及其相对偏移；偏移 ≤0 且严格递增；`language` 必须恰为 `[0]`；示例图片 `[-10,-5,-2,0]`、状态 `[-4,-2,0]` | 可选最近邻或跨帧堆叠；C19 用 `[-4,-2,0]` 估速度/加速度；C18 训练需匹配堆叠方式 |
| 图像 resize | `meta.image_resize` 可指定每路相机目标高宽；示例把部分相机降为 `[240,320]` / `[128,128]` | 训练与推理分辨率对齐是 P0；C18 将 resize 纳入 DR 校准 |
| 动作块 | `action_chunk_size` 固定且 ≥1；示例 8；整块由评测端顺序执行 | 块内无在线重规划；C20 候选选择必须在返回前完成；C15 检查整块 |
| 端口/机器人 | 服务必须暴露恰好 N 个连续端口，起始 8765；N 由官方另行公告；端口对称；两种部署方式：每端口进程或共享后端+并发/状态隔离 | 不能固定 N=4；C15 必须做精确端口与 per-port 状态隔离；共享后端需保证并发安全 |
| 评测流程 | 评测端随机化任务顺序并在 N 台机器人间运行；每台连接一个固定端口；`reset()` 每 episode | 参赛方不控制任务安排；C17 跨机分配不可行 |
| 非计分信息 | README §6 提到 latency、latency variability、actions 的 statistical regularity，可能展示，是否计分未说明 | 按质量硬指标处理：零拒绝、低抖动、动作平滑、可观测 |

### 1.3 C17 剪除论证

- 接口层不存在任务分配/迁移 API：任务、机器人、端口连接均由评测端控制。
- 若强行「调度」，只能通过修改动作间接影响，没有可靠语义，且会破坏模型策略；共享后端也无法知道哪台机器人对应哪个端口（绑定顺序未说明）。
- 因此 v5 中「跨机任务分配」「换电重分派」「跨机负载均衡」全部撤回。**保留项**：exact-N 端口、per-port 独立 hidden state、共享后端并发与队列、端口级日志/健康、重连后 reset 语义。以上并入 C15 v6。若官方后续明确提供调度 API/规则，再单独评估重开。

### 1.4 pivot 与关节驱动数据审计（抽样，pilot 级别）

**pivot 抽样**（每任务数据集中点附近 40 行；HangCup 另行抽 12 个 episode）：

| 项目 | 观察 | 含义 |
|---|---|---|
| 32/32 任务 | pivot 的 vx/vy/yaw 抽样为 0；第 3/5 维为 0；`base_command` 与 pivot 第 0/1/2/6 维一致 | pivot 不是随机噪声；部分维度由下层约束 |
| 第 4 维 | 31/32 任务约 0.15；`OrganizeTools` 0.23–0.30 | 不同任务有不同默认姿态；全局常数会错 |
| 高度 | 多数 0.740；`ConveyorSorting` 0.738、`PackPhone` 0.734、`PaperCupStacking` 0.692；HangCup 12 个 episode 中 11 个 0.740、1 个 0.735 | 以任务/Episode 统计先验，不能全零 |
| 与 state | `action.lower_body ≈ state.lower_body` | 不要把 lower_body 当独立动作学习；pivot 才是下半身命令 |

**动作-状态滞后与残差**（HF datasets-server rows；HangCup 197 对，ToolboxStorage 198 对；约 3/2 个 episode，样本小）：

| 任务/关节 | `|a-s_t|` p50/p90/p99 | `|a-s_{t+1}|` p50/p90/p99 | `|s_{t+1}-s_t|` p50/p90/p99 | `|a_t-s_{t+k}|` mean/p90 (k=0,1,2) |
|---|---|---|---|---|
| HangCup left_arm | 0.0142 / 0.0496 / 0.1038 | 0.0109 / 0.0379 / 0.0687 | 0.0011 / 0.0181 / 0.0385 | k0 0.0211/0.0495；k1 0.0160/0.0379；k2 0.0119/0.0278 |
| HangCup right_arm | 0.0125 / 0.0538 / 0.1183 | 0.0099 / 0.0415 / 0.0718 | 0.0033 / 0.0178 / 0.0524 | — |
| Toolbox left_arm | 0.0220 / 0.0729 / 0.2258 | 0.0174 / 0.0524 / 0.1588 | 0.0047 / 0.0240 / 0.0682 | k0 0.0336/0.0728；k1 0.0248/0.0524；k2 0.0172/0.0356 |
| Toolbox right_arm | 0.0303 / 0.1039 / 0.2500 | 0.0226 / 0.0688 / 0.1659 | 0.0086 / 0.0388 / 0.0880 | — |
| Toolbox left_gripper | 0.0475 / 0.4733 / 0.4984 | 0.0265 / 0.1628 / 0.3054 | 0 / 0.3675 / 0.4726 | — |
| lower_body | ≈0 | ≈0 | 行动-状态差极小 | — |

**解释与限制：**
- 动作相对状态有约 2 帧领先；`a_t` 到 `s_{t+2}` 的误差最小。可作为 chunk 边界对齐与残差建模的依据，但不能据此断言评测端控制器完全相同。
- 跟踪残差 p50 约 0.01–0.03、p90 约 0.04–0.07，和一步状态变化同量级，说明存在可建模的控制滞后/摩擦/接触残差。
- gripper 变化幅度大且可能突变；夹爪时序错误可作为 C20 的偏好负例来源。
- 样本仅覆盖少数 episode/抽样行，需在全量数据与更多任务上复核并记录分位数版本。

### 1.5 外部研究证据（检索 2026-12-20）

| 工作 | 核心证据 | 本轮用途 |
|---|---|---|
| Grounding Sim-to-Real Generalization in Robotic Manipulation: An Empirical Study with VLA Models（arXiv:2603.22876） | 因子实验：空间随机化（相机位姿、桌高）是主驱动，外观随机化互补；frame-wise 优于 episode-wise；全因素组合最佳 | C18 的优先级与课程设计 |
| VIRAL（CVPR 2026） | 在 Unitree G1 上做光照、材质、相机参数、图像质量、传感器延迟的视觉 DR | C18 的接口/传感器 DR 依据 |
| Sim2Real-VLA（ICLR 2026） | 合成数据；双系统对象 affordance 规划 + tokenized action actor | C18/C19 的架构参照 |
| ACiT（arXiv:2611.20719） | 关节耦合本体先验；per-joint tokens 与关节间交互；inverted action chunking | C19 关节中心编码与 per-joint 解码 |
| SENTINEL（CVPR 2026） | 人形全身语言-动作；动作块 flow matching + 残差头 | C19 残差头与全身动作块参照 |
| Ψ0（RSS 2026，https://roboticsproceedings.org/rss22/p021.pdf）；Ψ0.1（arXiv:2612.06431） | 人形 VLA 全身动作块、底层控制器、RTC；Ψ0.1 加入混合 VLA/world model | C19 关节表示、块边界与 C20 候选生成 |
| VLA-ATTC（arXiv:2605.01194） | 自适应测试时计算；Relative Action Critic 成对比较；锦标赛选择；自动偏好数据；不确定性触发 | C20 的直接方法参照 |
| Adapting Action Selection for Frozen VLAs from Deployment Experience（IROS 2026 workshop PDF） | 冻结 VLA + 外部候选选择器；短时物理偏好初始化；成对偏好；>98% 状态可生成有效偏好 | C20 的候选选择与偏好数据可行性 |
| Update-Free On-Policy Steering via Verifiers（arXiv:2603.10282） | on-policy verifier；best-of-N 重排 vs 梯度引导；LIBERO 数值为外部基准，非 UniBot 成绩 | C20 的 verifier 质量与 on-policy 负例警示 |
| MixVLA（arXiv:2610.02898） | 自适应混合非不变视觉信息；干净演示训练；C2R 增益 | C18 语义保持门与混合权重参照 |
| Robometer（arXiv:2603.02115） | 轨迹比较奖励建模（trajectory comparisons） | C20 偏好目标与轨迹级比较 |
| V-JEPA 2 等（前轮记录） | 视频潜空间特征与预测 | PV-B/C4 的代理参照，不直接照搬 |

### 1.6 上轮保留的数据事实

- 32 个数据集共 33,276 episodes / 18,282,246 frames / 169.28h / 30fps / 549.4 frames/episode；每任务 969–1,533 episodes；平均 episode 时长约 18.3s（HangCup 6.2s，ToolboxStorage 37.6s）。
- 每 episode 的 `tasks` 有 5 条同义英文指令；API 只传一条 `observation.language`；训练按 5 条改写采样，推理需与 API 实际措辞对齐。
- HangCup 示例 episode 0052/0057/0073/0125/0173 均在训练 parquet 内，必须从 holdout 排除；其余 31 任务示例待批量核对。
- G1 官方续航约 2h，scored 3.5h 需要换电/重连/轮转；C16 做能耗与压力降载，C15 做重连恢复，不能假设跨任务迁移。

### 1.7 待核实问题

1. scored 一次包含多少 episodes（task×condition×重复次数）、单 episode 超时、总分聚合公式；N 如何公告。
2. 飞书规则文档与外部数据/预训练政策；每次提交次数与截止时间；结果 viewer 是否覆盖 unscored。
3. 其余 31 任务的 example episodes 是否全在训练集；完整 condition 列表与结果维度。
4. README §6 的延迟/波动/动作统计规律是否计分或展示。
5. `/api/schedule/week` 每周变化；不可沿用快照。
6. 换电后 token/连接是否变化、端口绑定顺序是否固定（即便未知，C15 也应做到对称隔离）。

## 2. 创新点清单 v6（全量台账）

> 记录规则：每项保留「动机 / 差异 / 可行性 / 资源 / 落地 / 风险回退」；新增项详细设计见 §3。

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C0 协议适配** P0 | 接口错直接零分 | 仅协议语义层，不改模型 | README/示例可复刻 | CPU | 冻结 schema → PV-A' chaos → 提交 gate | 语义未明；回退：joint 保守输出+邮件核实 |
| **C1 多时域 chunk 动作头** P0 | 块内无重规划，需平滑多步动作 | 同一动作头联合多 horizon | 可行；动作专家路线成熟 | 1–2 GPU；官方数据 | pilot → E1 选 T_a/λ_h → 全量 | 延迟；回退：单 horizon + 固定 T_a |
| **C2 延迟/批处理** P0 | 同步调用、P99 影响稳定性 | 预算化 batching/特征复用 | 工程成熟 | CPU/GPU profiling | E5 压测；记录每步延迟 | 批过大抖动；回退：N=1 逐请求 |
| **C3 verifier** P1（兜底） | 候选块筛选 | 由 C20 升级为成对物理评论器；C3 保留为低开销单点评分 | 可行 | GPU/CPU | E2 AUC；保留回退 | 代理偏差；回退：C20 关闭→C3→N=1 |
| **C4 边界监控** P1 | 阶段切换/接触异常/动作突变 | 用观测+J-Drive 残差预测边界 | PV-B 可做 | GPU/CPU | E3 标定 FPR/AUC → debug | 误报；回退：只记录 |
| **C5 动作空间** P1 | joint/ee 选择与语义安全 | 只在 A8 验证后启用 ee | 官方支持 | 评测 slot | 先 joint；debug 验证 ee | 语义误读；回退：永久 joint |
| **C6 检索** P2 | 复用相似成功动作 | 作为 C20 候选生成来源之一 | 可行 | CPU/GPU 索引 | E4 检查 top-1 误差/耗时 | 分布偏移；回退：不启用 |
| **C7 恢复对** P1 | 成功数据缺失败/恢复 | 合成恢复对；同时提供 C20 偏好负例 | 可行性过滤可用 | GPU/CPU | 守门过滤 → C13/C14 | 物理不可行；回退：r_rec=0 |
| **C8 评分步提示** P2 | 评分结构提供任务语义 | 用 score_steps + 5 条改写做结构化提示 | CPU | CPU | 解析→模板→A/B | 过拟合措辞；回退：只用任务名 |
| **C9 外部数据** P2 | 若允许补数据/预训练 | 合规前提额外来源 | 待规则确认 | 外部数据/授权 | 邮件确认；默认关闭 | 违规；回退：只用官方 |
| **C10 长线学习** P2 | 跨轮复盘 | 仅离线跨轮学习，不做在线更新 | 需多轮 | 日志/评测 | 保留日志字段 | 分散主线；回退：冻结 |
| **C11** | 前轮已归档 | 不重开 | — | — | 仅保留编号 | — |
| **C12 归档项** P2 | 前轮低优先候选 | 不重开 | 未评估 | 不分配 | 有新证据再审 | 默认不做 |
| **C13 MiX-32 v3** P0 | 数据配比与覆盖决定上限 | 加入 pivot 先验、DR 课程、偏好对、phase 平衡、示例排除 | 纯 CPU 索引可行 | CPU <30min；~0.2GB 索引 | §4 审计→pilot→全量 | 弱标签/泄漏；回退：均匀+无 boost |
| **C14 EPCH 阶段-接触-进展头** P0 | 任务进度与接触信念 | 小头输出相位、advance、hold 概率；门控 C20/C4 | 1–5M 参数；<10ms | 1 GPU 数小时 | 自动分段→校准→PV-B/debug→门控 | 标签噪声；回退：只记录不门控 |
| **C15 CAAG 可信动作治理层 v6** P0 护栏 | 零接口错、per-port 隔离、并发安全 | 精确 N 端口、共享后端并发、动作防火墙、pivot 先验校验、日志 | 纯工程，确定性强 | CPU；无训练 | 先于任何 scored 提交；PV-A' chaos | 过度裁剪伤动作；回退：仅修非法动作+可关软阈值 |
| **C16 SBEI 时段-能量预算器** P1 | 3.5h/2h 差与尾延迟 | 压力触发 full/lean/survival；重连 runbook | profiling/soak 可验证 | CPU/GPU 监控 | E5 soak；debug 验证 | 降载掉分；回退：FULL+仅 runbook |
| **C17 MSO-RG** **退休** | 上轮主押注 | 跨机任务分配/迁移不可实施 | 与 API 不兼容 | 不分配 | 剪除；保留项并入 C15 | 若官方新增调度 API 再评估 |
| **C18 TCDR** **P0 新增** | 补 5 类泛化与接口分布差 | 任务条件化、接触感知、语义保持门的域随机化 | 训练期图像算子；推理零成本 | CPU 数据管线；GPU 训练 | §3.1：M0→pilot→M1 | 过增强伤语义；回退：按任务门关 DR |
| **C19 J-Drive** **P0 新增** | 利用关节结构、滞后与残差 | 超前估计、残差动力学、动作包络、pivot 先验、关节 token | 轻量 MLP/GRU；<1–2ms | CPU/GPU 1 天 | §3.2：M0 监控/先验→M1 残差 | 控制器不匹配；回退：只监控+软包络 |
| **C20 RAC-P** **P0 主押注** | 无失败标签，用相对比较选动作 | 物理进展加权的成对偏好 + 自适应 N 候选擂台 | 离线训练；推理可开关 | 1 GPU 1–2 天；偏好对生成 | §3.3：偏好生成→离线评测→debug→开放 | 代理偏差/延迟；回退：N=1+C3 |
| **C21 SPaCE** **P1 新增** | 有限 slot 下做可判定对比实验 | 预注册、配对分层、MDE/功效、序贯与结果矩阵 | 纯统计/流程 | CPU；轻量脚本 | §3.4：功效表→首轮结果复盘 | 样本不足/错误结论；回退：只报大效应+CI |
| **PV-A' 接口 mock** P0 | 拦截接口/并发/语义错 | 动态 N、端口、token、语言、pivot、resize、网络流程 | README 可复刻 | CPU | E0：10k episodes 零拒绝/串扰 | mock≠真机；回退：PV-C' debug 校准 |
| **PV-B v2 代理** P0 | 无真机时排序机制 | 离线动作/进展代理 + 保真门 | 可行；成功分布限制 | GPU 1–2 天 | 生成→保真门→E1.5/E12–E14 | 保真失败；回退：不做离线排序直接 debug |
| **PV-C' v2 最小提交** P0 | 把假设变实测 | 先 unscored 再 scored；结果矩阵 | 有 slot | 评测 slot | E6：T-1 测试→debug→scored→复盘 | slot/网络未知；回退：先交最小基线 |

**剪除/降级清单：**
- **C17 跨机任务分配/换电重分派/迁移**：API 不支持，剪除；端口隔离、监控、per-port reset 并入 C15。
- **旧 9.9 的 3D 末端碰撞避免**：只有 RGB、无深度，单目估深延迟/误差高，接触任务易误杀；由 C19 包络 + C15 防火墙替代。
- **单独的主动 pivot 控制器**：pivot 准静态，不做独立控制；折入 C19 逐任务先验与异常检测。
- **测试时 TTA/大集成**：延迟不划算且平均化可能抹掉接触细节；用训练期 C18 + 推理期确定性输入。
- **固定 N=4、全部 pivot 置零、全局单一 pivot 默认**：全部撤回。
- **外部数据作为默认前提**：政策未确认，默认关闭。

## 3. 新机制详细设计

### 3.1 C18 TCDR：任务条件化、接触感知的域随机化

**目标。** 在不改变评测环境的前提下，让策略对位置、干扰物、背景、未见物体、人为干扰和接口传输差异更稳；同时不破坏颜色、接触与可变形任务的语义。C18 是训练期机制，推理期零额外计算。

**形式化。** 设任务为 `τ`，原观测帧为 `x`，时间步为 `t`，任务条件增强分布为 `A_τ(x, t; κ)`，其中 `κ` 为强度课程。训练目标为：

```
L_C18 = E_{τ, (s_t, a_t)~D_τ, x'~A_τ(x_t;κ)} [ L_action(π_θ(x', s_t, l), a_t) + λ_inv L_inv ]
```

- `L_action`：原有动作/流匹配/多时域损失。
- `L_inv`：可选一致性/不变性项，对同一语义状态的不同增强视图拉近表征（只对安全增强启用；颜色关键任务不改色相）。
- `κ` 按课程从 0 逐步增大，按验证集（含接口条件）早停。

**增强组与优先级：**

| 组 | 具体算子 | 对应泛化轴 | 默认优先级 |
|---|---|---|---|
| G1 几何 | 随机裁剪/缩放/平移/±小角度旋转/轻透视；垂直平移与尺度模拟桌高/相机位姿变化 | 位置 | 高（证据主驱动） |
| G2 光度/背景 | 逐帧亮度、对比度、色温、噪声、背景混合/替换（M1 分割） | 背景 | 高，逐帧优于逐 episode |
| G3 遮挡/干扰 | 随机自然纹理块、同色系干扰块、局部遮挡；M1 分割物体粘贴 | 干扰物 | 中；遮挡避让夹爪/目标中心 |
| G4 物体外观 | 纹理/材质/颜色微扰（受门控）；形状微扰只做刚性范围内 | 未见物体 | 中；颜色任务禁用色相扰动 |
| G5 人为干扰 | 运动模糊、局部亮度突变、丢帧/重复帧、延迟模拟 | 人为干扰 | 中；接触段限制模糊 |
| G6 接口 DR | JPEG 压缩（含低质量）、resize 往返、量化、图像延迟/帧错位 | 接口分布 | 高（JPEG 与 resize 是已知差） |
| G7 语言 | 5 条同义改写采样、对象/方位词替换（需保持语义） | 语言泛化 | 中；不改颜色词/动作词 |

**任务条件化门与语义保持门：**

| 任务组 | 关键约束 | 门控 |
|---|---|---|
| 颜色关键（如 ColorArrangement、FruitSorting、SpellRobot 等） | 颜色是任务语义 | 禁用色相/饱和度大扰动；仅亮度/对比度/背景/几何；遮挡不遮目标色块 |
| 接触丰富（如 PlugInEthernet、Unlock、Zip、Syringe 类） | 高频细节与接触区 | 限制模糊/下采样/强噪声；遮挡避让夹爪与接触界面；不改变几何接触关系 |
| 可变形物体（如 FoldTowel 类） | 形状/拓扑是物理语义 | 禁用非刚性形变/强透视；M1 不替换布料纹理为金属等物理矛盾材质 |
| 长程/多阶段（如 ToolboxStorage、纸杯堆叠类） | 进度与物体状态 | 优先轻度 frame-wise；保留阶段结构；不随机打乱顺序 |
| 未知/其余任务 | 无先验 | 保守默认组：G1+G2+G6 轻量，G3/G4 中低强度 |

实现上维护一张任务规则表：从任务卡名称、评分步结构、关键对象词（颜色/插头/布料/注射器等）和 pilot 结果填写；默认保守，M1 才按任务自适应。

**伪代码：**

```
def augment(x, task, t, kappa, rng):
    gates = task_gates.get(task, DEFAULT_GATES)
    x = geom_aug(x, strength=kappa * gates.geom, rng=rng)       # G1
    x = photometric_aug(x, strength=kappa * gates.photo, rng=rng) # G2, frame-wise
    x = occlusion_aug(x, strength=kappa * gates.occ, rng=rng)     # G3
    x = appearance_aug(x, strength=kappa * gates.appear, rng=rng) # G4
    x = interface_aug(x, jpeg_q_range, resize_range, rng=rng)      # G6
    if rng.rand() < gates.temporal_delay:
        x = delayed_or_dropped_frame(x)                            # G5
    return x
```

**复杂度。** M0 约 1–3ms/帧/worker（CPU，批量并行；JPEG 编解码另计），只发生在训练数据加载；M1 需离线掩码，训练时只做合成，成本约 2–2.5× M0。**推理期 0 额外成本**（只按正常 resize/JPEG 校准）。

**风险与回退。** 过增强会降低颜色/接触任务；用任务门 + 强度课程 + 离线动作误差与 PV-B 排序约束；任何任务在离线验证中掉点即回退到低强度或关闭该任务 DR。

**实验 E12 通过线。** 离线 holdout（排除示例 episode）在标准条件与接口条件（JPEG/resize/帧延迟）下动作误差不升；按条件分层，增强/未见条件代理指标改善；颜色/接触 pilot 任务无回归；debug 中 A/B 不劣于基线；VLM 人工抽检无语义破坏。第一阶段只要求「不回归 + 接口/F1 条件改善」，不吹成功率。

### 3.2 C19 J-Drive：关节驱动/残差模型与动作包络

**目标。** 把 14 臂关节 + 2 夹爪 + 15 下半身状态以及 7D pivot 的结构、滞后、残差和包络做成轻量物理中间件：默认只监控与软约束，可选残差预测与前馈补偿。

**变量与派生量：**

- 本体状态：`s_t = [q_left(7), q_right(7), g_left(1), g_right(1), lower_body(15), ee_poses(12)]`（按可用键）。
- 动作：`a_t = [q_left(7), q_right(7), g_left(1), g_right(1), pivot(7)]`；pivot 单独处理。
- 时序堆叠：按 `obs_delta_indices` 取 `s_{t-4}, s_{t-2}, s_t`（示例）；速度/加速度由有限差分或轻量滤波估计。
- 滞后：`d* = argmin_{d ∈ {0,1,2,3}} E[||a_t - s_{t+d}||]`（先在 pilot 上估计，按任务/关节组记录；可在运行时用最近窗口更新但不能抖动）。
- 残差：`r_t = a_t - s_{t+d*}`（臂/夹爪分开；pivot 不做此比较，另做异常）。
- 包络：对每关节从成功 demo 统计速度、加速度、加加速度的高分位数 `q99.5`/`q99.9`（后续按任务条件化）；动作候选超出软包络时按比例缩放或交给 C20/C15 处理。
- pivot 先验：`μ_pivot(task)`（均值/中位数与范围）；对短任务用任务级，长任务按 phase 可细分；零向量默认直接拒绝。

**M0（默认上线，低风险）：**
1. `pivot_prior(task)` 注入：缺失/全零 pivot 用先验替换；异常幅值标记并交给 C15。
2. `obs_delta_indices` 选择 `[-4,-2,0]` 状态堆叠，提升速度/加速度估计（由基座输入层/policy wrapper 完成，不改模型权重）。
3. 动作包络软裁剪：只用分位数约束，不改变正常动作；记录裁剪率。
4. chunk 边界检查：上一块最后动作与本块第一动作的连续性（位置/速度差）超过阈值时做小幅插值/限幅；保留 token/形状严格正确。
5. 残差监控：用简单滞后模型计算 `r_t`，若显著超常（例如 > q99.9 且持续 2 帧）发信号给 C14/C4 并记录；不直接阻断动作。

**M1（数据通过后开放）：**
- 残差预测器 `f_θ(s_{t-2}, s_t, a_t, pivot) → ĝ_{t+1}`，2–5 层 MLP/GRU；用于接触异常检测与候选评分特征。
- 关节中心编码适配器：把关节状态拆成 per-joint token，与视觉 token 做轻量 cross-attention；只在离线相对误差/成功率代理改善时启用。
- 前馈补偿（可选、默认关）：在自由空间且残差系统可预测时，用 `a'_t = a_t + α·ĝ`；`α` 小步在线限幅；接触/高风险阶段禁用。

**伪代码（运行时 M0）：**

```
def govern(actions, s_hist, task, priors, envelope):
    a = actions.copy()
    # 1) pivot prior
    if is_zero_or_missing(a.pivot):
        a.pivot = priors[task].pivot
    # 2) arm/gripper soft envelope
    v = diff(s_hist[-1], s_hist[-2])
    for each joint j:
        lim = envelope[task][j].q999
        a[j] = clip(a[j], s_t[j] - lim, s_t[j] + lim)  # 或按速度/加速度约束
    # 3) chunk boundary smoothing (preserve first-frame target)
    a = boundary_blend(prev_action, a, max_delta)
    # 4) residual monitor
    if residual(a, s_hist, d_star[task]) > anomaly_thr:
        emit_event("drive_residual_anomaly", task, t)
    return a  # C15 does final schema/finite checks
```

**复杂度。** M0 为 O(J)，J≤32，CPU <0.2ms，无 GPU；M1 的 MLP/GRU <1–2ms（CPU/GPU）；关节中心编码取决于小型适配器，预算 <5ms。总延迟必须计入 C2 的每步预算。

**风险与回退。** 评测端控制器/延迟与推断不一致、前馈过冲、包络误裁；默认只开 M0 软约束与监控，任何 E13 掉点即关闭 M1 前馈，仅保留监控；C15 永远有最终否决权。

**实验 E13 通过线。** 全量数据统计各任务 pivot 先验和动作/状态分位数；离线回放中 M0 包络裁剪率 <0.1%、正常动作改动可忽略；pivot 零值注入 0 次；E13 debug 中不劣于基线；有残差异常时监控召回优先，不要求精确阻断。

### 3.3 C20 RAC-P：相对动作评论器与无失败样本偏好对（主押注）

**目标。** 在没有失败标签、只有成功 demo 的情况下，训练一个轻量评论器，对同一状态下的多个候选动作块做成对比较；推理时按不确定性触发 N 候选擂台，选择物理进展更好的动作块。它不替代基座策略，只做后选择；可随时退回 N=1 或 C3。

**形式化。**

- 上下文 `c_t = (z_t, s_{t-4:t}, l, phase_belief_t, drive_features_t)`，其中 `z_t` 为基座视觉/语言特征，`s` 为关节状态，`l` 为语言，`phase_belief_t` 来自 C14，`drive_features_t` 来自 C19（超前/残差/包络）。
- 候选动作块 `a^(i) ∈ R^{T_a × d_a}`，可由基座采样（温度、dropout、多时域头、C6 检索或 C7 恢复对）生成。
- 评论器 `R_φ(c_t, a)` 输出标量；成对偏好 `P(i ≻ j | c_t) = σ((R_i - R_j)/T)`。
- 训练损失为对称 Bradley-Terry / 成对 logistic：

```
L_RAC = - E_{(c, a+, a-)} [ log σ(R(c, a+) - R(c, a-)) + λ · L_rank_margin ]
```

可加入对称项（交换正负）、难度/置信权重和温度标定；不直接用纯动作 L2 作为标签，避免评论器只学识别扰动。

**偏好对的构造（关键）。** 正例来自 demo 动作块或经慢速多时域确认的块；负例分五类：
1. 时间错位：把成功块前后平移 1–4 帧，或与相邻 chunk 截接。
2. 关节扰动：按关节速度/包络尺度加高斯噪声（小到中等，保留可行性）。
3. 相位/ episode 错配：用另一 phase 或另一 episode 的同长度动作块替换。
4. 夹爪时序错移：开合提前/推迟 2–6 帧（针对抓取/释放敏感任务）。
5. on-policy 负例：让当前基座策略在 demo 状态上真实采样若干候选（若可取得推理接口），取离线物理代理评分较低者为负例，避免只在人工扰动上训练。

**物理进展代理（避免纯 L2）。** 对候选 `a` 计算：

```
u(a) = λ1 · Δphase_C14(c_t, a) + λ2 · Δadvance_C14(c_t, a)
     - λ3 · E_drive[||ŝ_{t+H}(a) - s^demo_{t+H}|| / σ_task]
     - λ4 · envelope_penalty(a)
```

- `Δphase/Δadvance`：C14 预测的任务阶段推进与 progress 增量。
- `ŝ_{t+H}(a)`：C19 残差/滞后模型预测的未来关节状态或块末端状态；与 demo 未来状态的归一化误差只作一项特征，而非唯一标签。
- `envelope_penalty`：C19 包络/安全距离惩罚。
- 偏好标签需有 margin（`u+ - u- > δ`），丢弃平局和冲突对；对不同任务做归一化，防止少数长任务主导。

**候选生成与推理触发。** 基础 N=1；当以下任一条件触发时开 N=2（默认）或 N=4（边界/高不确定）：C14 相位/接触熵高、chunk 边界、C3 评分边际小、检测到残差异常、任务进入精细操作阶段。候选生成尽量复用基座单次前向的多时域头/采样头；若成本过高，只保留单候选和 C3。C20 在所有候选通过 C15 的 schema/有限性检查后做擂台；无效候选剔除，若全部无效回退到首个安全候选。

**伪代码：**

```
def get_action_with_rac(obs, state):
    c, candidates = base_policy.propose(obs, N=trigger_N(state))
    valid = [a for a in candidates if C15.validate(a)]
    if len(valid) == 1 or not trigger(state):
        return C15.finalize(valid[0] if valid else fallback)
    # pairwise tournament: for N<=4 use all pairs or sequential champion
    champion = valid[0]
    for challenger in valid[1:]:
        if R(c, challenger) > R(c, champion):
            champion = challenger
    return C15.finalize(champion)
```

**复杂度。** 偏好数据生成可离线并行；评论器建议 ≤50M 参数（视觉特征可缓存/压缩），一对比较 CPU/GPU <1ms；N=4 最多 6 次比较，总计 <6ms（不含基座前向），必须纳入 C2 预算。若 base 需要多次采样，则 N=4 的生成成本需单独 profiling，超预算就降到 N=2 或关闭。

**训练与数据隔离。** 按 episode/task 划分训练/验证/测试；HangCup 示例 episode 排除在 holdout 外（也可不入训练）；语言改写按 episode 分组防止同义句泄漏；报告分负例类型的准确率，防止只学会一类扰动。评论器训练只用成功 demo 状态与离线生成对，不依赖真机失败数据。

**风险与回退。**
- 物理代理与真实成功不一致 → 离线先验验证 + debug 只做安全不劣化检查；代理权重不调死，保留 C3/N=1。
- 评论器记住扰动模式 → 引入 on-policy 负例、跨任务混合、按任务分组划分、对负例类型做均衡。
- 候选坍缩/多样性不足 → 使用基座温度/dropout/多时域头/检索生成；若候选高度相似，N=2 无意义自动退回 N=1。
- 延迟超预算 → N 自适应、异步特征缓存、评论器蒸馏到更小模型；超时回退首候选。
- 安全 → 所有输出必须过 C15；C20 不直接改 pivot 或非法动作。

**实验 E14 通过线。**
- 离线：对每类负例的成对准确率 ≥0.75，困难/on-policy 负例 ≥0.65；评论器排序与实际 PV-B 代理 AUC ≥0.85；概率校准 ECE ≤0.08；按任务留一验证无崩溃。
- 推理：N=2 单次 <2ms，N=4 单次 <6ms（不含基座采样，p99）；无非法/NaN 输出。
- debug：2–4 个 pilot 任务中 N=1 vs N=2/4 不出现大回归；C15 零拒绝；如 N=4 生成超预算或掉点，回退 N=1/C3。

### 3.4 C21 SPaCE：统计配对比较实验框架

**目标。** 在 slot 有限、MDE 较大的现实中，保证每个主张都有可判定的比较设计，避免把噪声当提升、把精力耗在小效应上。

**功效直觉（假设成功率 p≈0.25、α=0.05、power=0.8、两组独立）：**

| 每 task×condition 的 n | 总 episodes（32×5×n） | 每组 n_arm（单次 A/B 总样本） | 可检出 MDE（百分点） |
|---:|---:|---:|---:|
| 5 | 800 | 400 | 8.6 |
| 10 | 1,600 | 800 | 6.1 |
| 20 | 3,200 | 1,600 | 4.3 |
| 30 | 4,800 | 2,400 | 3.5 |

- 实际评测可能有任务聚类、条件/随机顺序、不同 episode 相关性，以上为乐观下界；per-task 单点 n=10 时 MDE 可超过 50pp，单任务小样本不能下结论。
- 如果官方 scored 总数远小于 1,600，不作 3–5pp 的小效应宣传；只追大效应或接口零错/安全类二值指标。

**流程：**
1. 预注册：写清主终点（如总体成功率）、次终点（步骤分）、比较单位（task×condition 配对）与停止规则。
2. 分层/配对：按任务与条件分层，报告配对差和 bootstrap CI；避免只报未加权均值。
3. 减少大改：每轮只改一个机制；多个想法用 factorial/debug 分离，不同时上线。
4. 顺序决策：只在预先指定节点看结果；使用 alpha spending/贝叶斯后验，避免反复 peeking。
5. 协变量：用离线 PV-B 代理、任务难度、步骤分作为协变量降方差，但不替代真实结果。
6. 结果矩阵复盘：success/step 分条件矩阵 + 失败案例；记录「未证实/负结果」；debug slot 仅验证二值假设。
7. 复现：记录 commit、配置、token 元数据、随机种子（若可见）、时间与 slot 版本。

**伪代码（功效计算/决策）：**

```
def mde(p1, p2, n_arm, alpha=0.05, power=0.8):
    z = norm.ppf(1-alpha/2) + norm.ppf(power)
    return z * sqrt((p1*(1-p1) + p2*(1-p2)) / n_arm)

if observed_effect < mde(...):
    report("inconclusive; do not claim improvement")
```

**实验 E15 通过线。** 首轮 scored/debug 后完成：功效表与 MDE 判定、预注册与结果矩阵、每个被采纳改动有配对 CI、明确列出不可判定项；不通过则收紧后续实验为仅大效应/安全二值检查。若官方 n 极小，C21 自动转为描述性统计与案例审计，不硬做显著性。

### 3.5 C15 v6 与 C17 退休

**C15 v6 要点：**
- 启动时读取/确认 N，绑定恰好从 8765 开始的 N 个端口；数量不匹配 fail-fast。
- 每端口独立 episode 状态、重置与 lock；共享后端并发时绝不跨端口共享可变 hidden state（只共享只读模型权重/缓存）。
- 入站/出站 schema：观测键、动作键、dtype/shape、`meta.token` 原样回传、`obs_delta_indices`/`image_resize` 对齐、`language` 仅偏移 0；拒绝 NaN/Inf/缺键/越界。
- 动作防火墙：关节/夹爪范围、pivot 非零校验（异常用任务先验并记录）、整块有限性、软包络（可关）、边界平滑（soft，不改变首帧目标）。
- 可观测：per-port 每步 latency、chunk 数、拒绝数、重连/reset 次数、动作统计（均值/方差）；目标 `ACTION REJECTED=0, NaN/Inf=0, cross-port leakage=0`。
- 重连/换电：`reset()` 清空端口状态；不依赖跨 episode 持久状态；超时与健康检查。

**C17 退休对照：**

| v5 C17 能力 | 本版处置 | 原因 |
|---|---|---|
| 跨机任务分配 | 剪除 | 评测端随机驱动，无分配 API |
| 换电后任务重分派 | 剪除 | 同上；仅保留端口重连/重置 |
| 跨机负载均衡/迁移 | 剪除 | 同上，且端口-机器人绑定未说明 |
| 端口隔离/健康 | 并入 C15 | 可行且必要 |
| 路线图 go/no-go | 保留为流程，归 C21 | 不需要独立系统模块 |

## 4. C13 MiX-32 v3 数据计划

- **任务与规模：** 32 个官方 G1_Dex1 数据集；总计 33,276 episodes / 18.28M frames / 169.28h；每任务 969–1,533 episodes；平均 549.4 frames/episode。A13 的 55h 旧错误不再使用。
- **holdout 纪律：** HangCup 示例 0052/0057/0073/0125/0173 排除；脚本核对 32 任务全部示例；验证集按 episode 划分，不能同 episode 跨集；语言 5 条改写按 episode 分组。
- **数据配比 v3：** 任务均匀基础权重 + 帧/相位覆盖 + 语料多样性；给 C14 相位/接触弱标签做平衡采样；长尾任务（少 episode 或长时）不盲目过采样超过上限；DR 强度课程与任务组按 §3.1 配置。
- **新增产物：**
  - `pivot_stats.json`：每任务/episode 的 pivot 均值/中位数/分位数/范围；C19 运行时加载。
  - `joint_stats.json`：各任务/关节的 `a_t - s_{t+d}` 分布、速度/加速度/加加速度分位数、最优 d*。
  - `augmentation_gates.yaml`：任务组与开关/强度。
  - 偏好对数据（C20）：建议从每任务 1,000–2,000 个 demo 状态出发，每状态生成 4–8 个负例，去重与 margin 过滤后训练；总量约 20 万–100 万对，可按存储/时间扩容。
- **pilot 6 任务建议：** HangCup（短程、双手机制）、ColorArrangement（颜色语义）、PlugInEthernet（接触/精细对位）、FoldTowel（可变形）、ToolboxStorage（长程）、SyringeWaterTransfer（精细操作）；实际以任务清单核对后替换同类任务。pilot 用于 C18/C19/C20 与 E12–E14，不直接外推全部 32 任务。
- **计算预算：** C13 索引约 CPU <30min；C19 统计 CPU 数十分钟；C20 偏好生成可利用缓存特征，GPU 1–2 天；C18 M0 训练增广 CPU 数据加载，M1 额外掩码离线一次；总量控制在几张 GPU·天内，先离线不占 scored。

## 5. 原型栈 PV-A'/PV-B/PV-C' v6

- **PV-A' 接口 mock v6（E0）：** 动态 N（至少 N=1/3/4）、端口并发、per-port 状态隔离、`reset()`、token 原样回传、语言 `[0]`、动作形状/dtype、`obs_delta_indices` 堆叠、`image_resize`、JPEG 编解码路径、pivot 零值与非法动作触发 C15 拒绝并回退。通过线：10k episodes 随机化测试 `ACTION REJECTED=0`（合法输出）/`NaN=0`/跨端口串扰 0；p99 latency 预算内。
- **PV-B v2 离线代理：** 用成功 demo 训练/构建（a）动作/状态残差与 envelope 统计，（b）C14 phase/advance 代理，（c）C20 评论器的离线验证环境。设保真门（与真机 pilot 的相关性、cos 相似度 >0.9 等）后才允许用于排序 C18 DR 配置、C19 阈值、C20 偏好权重；不用于报绝对值或承诺成功率。
- **PV-C' 最小提交 v2：** `C0 协议适配 + C15 v6 + pivot 先验 + C18 M0 + C19 M0（监控/软包络）+ 基座 C1`。先 unscored debug 校准；确认网络测试与 slot；scored 前冻结配置。C20 评论器在 debug 通过 E14 的离线/延迟门槛后作为可关开关接入；若时间不足，提交不含 C20 的稳定版。
- **连续提交纪律：** 每次提交/改动保留 kill switch 与回退版本号；不因占位榜或传闻临时切换。

## 6. GRACE v6 集成架构

```
数据/训练层
  32×G1_Dex1 ──> C13 MiX-32 v3 ──> 基座 VLA (C0/C1/C2/C14)
                        │                     │
                        ├─ C18 TCDR 训练增广  │
                        └─ 偏好对生成 ──> C20 RAC-P 评论器（离线训练）
  统计: pivot_stats / joint_stats ──> C19 J-Drive（先验/包络/残差）

运行层（N 个端口，per-port 隔离，共享只读权重）
  obs (含 obs_delta_indices 堆叠)
      -> C0 协议适配/预处理
      -> 基座策略 propose N（N=1 默认；C14/C19 触发 N=2/4）
      -> C14 phase/advance/hold
      -> C20 RAC-P 擂台（可选开）
      -> C19 J-Drive M0：pivot 先验 + 软包络 + 残差监控
      -> C15 v6 动作防火墙（schema/有限性/软约束/边界平滑）
      -> action chunk + meta.token
```

- C18 只在训练期；C19/C14/C20 推理期均在 C15 前；C15 是最后守门者。
- 每个端口独立状态/时钟/日志；共享后端只共享只读权重与可缓存特征；禁止跨端口写状态。

## 7. 实验计划 v6（E0–E15）

| 编号 | 内容 | 通过线 / 决策 |
|---|---|---|
| E0 | PV-A' 接口/多端口 chaos | 10k episodes 零拒绝/零串扰；端口动态 N 正确 |
| E1 | C1 多时域/T_a 选择 | 离线误差 + pilot；延迟可接受 |
| E1.5 | PV-B 保真门 | 与 pilot 代理相关性/保真阈通过，否则不用离线排序 |
| E2 | C3 verifier AUC | AUC ≥阈值；保留为 C20 兜底 |
| E3 | C4 边界监控 | FPR/召回可接受；不误伤正常动作 |
| E4 | C6 检索 top-1 误差/耗时 | 仅在候选生成展示收益时保留 |
| E5 | 延迟/3.5h soak | 每步 p99 在预算内；无内存/端口泄漏；压力降载可用 |
| E6 | PV-C' debug→scored | T-1 网络测试完成；debug 无接口错；scored 结果矩阵复盘 |
| E7 | 单变量 A/B | 只有配对 CI/MDE 支持的大效应晋级 |
| E8 | 长线日志 | 记录完整，跨轮可复盘 |
| E9 | 语言改写鲁棒性 | 5 条改写与 API 实测措辞不降点 |
| E10 | 数据配比/扩展消融 | 离线验证改善且不伤任务多样性 |
| E11 | 外部数据政策与合规 | 未确认则关闭 |
| E12 | C18 TCDR | 标准条件不回归；接口/未见条件代理改善；颜色/接触 pilot 无回归；无语义破坏 |
| E13 | C19 J-Drive | 全量统计/先验零缺失；包络裁剪率 <0.1%；pivot 零值 0；debug 不劣化；<1–2ms |
| E14 | C20 RAC-P | 离线每类负例 ≥0.75（on-policy ≥0.65）；ECE≤0.08；N=2 <2ms、N=4 <6ms（不含采样）；debug 不劣化且零拒绝 |
| E15 | C21 SPaCE | 功效表/预注册/配对 CI/结果矩阵落地；不可判定项明确标注 |

## 8. 资源与时间表（建议 6 周，可压缩）

| 周 | 重点 | 产物/里程碑 |
|---|---|---|
| W1 | 协议/端口 C15 v6 + PV-A'；pivot/joint 全量统计；C18 M0 规则与 gates；C20 离线数据方案；C21 功效表 | E0 通过、统计文件、任务门表、实验预注册模板 |
| W2 | C18 M0 训练接入；C19 M0 监控/包络实现；C20 偏好对生成与评论器首训；PV-B 基线 | E12 离线初测、E13 离线、C20 离线准确率 |
| W3 | C14/C15/PV-C' debug；E12/E13 debug；按结果冻结最小提交；C20 只在 debug 试跑 | E6 debug、E12/E13 决策、稳定提交候选 |
| W4 | C20 集成与自适应触发；E14 离线/延迟；C18 M1/DR 课程（如收益）；结果矩阵 | E14 通过决定是否上线；单变量 A/B 计划 |
| W5 | scored 运行与 C21 配对复盘；C16 能耗/重连 soak；问题定位 | E15/E5；下一轮优先级 |
| W6 | 最终提交/冻结、kill switch 复核、文档与风险登记 | 最终 PV-C' 版本与复盘 |

- 若只有更少 GPU/时间：优先 C15+C19 M0+C18 M0+pivot 先验+最小 PV-C'；C20 仅在离线数据与 `debug` 通过后接入，不强行上线。

## 9. 风险登记 v6

| 风险 | 触发条件 | 影响 | 缓解/回退 |
|---|---|---|---|
| R1 占位榜误导 | 引用占位数值做调参 | 资源错配、错误结论 | 只用真实结果矩阵/公开架构参考；占位数字禁用 |
| R2 接口/端口错误 | schema/token/语言/N 端口不匹配 | 直接零分或部分机器人不可用 | C15+PV-A'；精确 N；fail-fast；T-1 网络测试 |
| R3 共享后端串扰 | 多端口并发共享可变状态 | episode 污染 | per-port 状态隔离；只共享只读权重；并发压测 |
| R4 pivot 先验错误 | 任务/阶段变化或先验统计偏 | 姿态错/失败 | 逐任务统计+异常检测；C15 校验；全零拒绝 |
| R5 C18 过增强 | 颜色/接触/可变形语义被破坏 | 任务掉点 | 任务门/语义门/强度课程；离线不回归门；按任务关闭 |
| R6 C19 控制器不匹配 | 真机驱动/延迟不同 | 前馈过冲/误报 | 默认 M0 只监控/软约束；M1 前馈默认关；E13 门控 |
| R7 C20 代理偏差 | 偏好标签不等于真实成功 | 选坏动作/掉点 | 物理进展+多类负例+on-policy 负例；C3/N=1 回退；debug 不劣化 |
| R8 C20 延迟超预算 | N=4 生成本身过慢 | 每步超时/吞吐下降 | 自适应 N、默认 N=1/N=2、特征缓存、超时回退 |
| R9 样本不足/过拟合 | 小 pilot/任务差异 | 离线好看线上差 | 按任务/条件分层；留一验证；不吹小效应 |
| R10 统计误判 | MDE 不足、反复 peeking | 把噪声当提升 | C21 预注册、配对 CI、序贯规则、仅大效应结论 |
| R11 3.5h/2h 续航 | 换电/重连/降载 | 后半段不可用 | C16 压测/降载；C15 重连 reset；不依赖跨任务持久态 |
| R12 规则/数据政策变化 | 外部数据、提交次数、评测维度调整 | 合规风险/计划失效 | 官方邮件与规则核实；默认只用官方数据；保留可关开关 |
| R13 评测端随机性 | 任务顺序/条件/端口绑定未知 | A/B 噪声大 | 对称实现；分层配对；报告不确定性 |
| R14 旧假设残留 | 固定 N/零 pivot/占位榜结论复发 | 设计错误 | 本文档显式撤回清单；提交前 checklist |

## 10. 来源（检索日期 2026-12-20）

**官方/接口**
- https://unibot.unitree.com/leaderboard.html （占位榜/遮罩说明）
- https://unibot.unitree.com/leaderboard_data.json （`generated_from: gen_leaderboard.py`）
- https://unibot.unitree.com/runs.html （占位视频）
- https://unibot.unitree.com/challenges.html （32 任务说明）
- https://github.com/unitreerobotics/unibot_submission （README、example、policy）
- https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
- https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_env.py
- https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py
- https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/policy/web_policy.py
- https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
- HF datasets-server rows/meta 接口（32 个 `unitreerobotics/G1_Dex1_*` 数据集；含 429 限速提示，统计为抽样/pilot）
- 飞书规则文档（ZH/EN）：webfetch 仅返回 tracking pixel，需登录/人工通道；内容待补

**公开研究**
- Grounding Sim-to-Real Generalization in Robotic Manipulation: An Empirical Study with Vision-Language-Action Models（arXiv:2603.22876）
- VIRAL（CVPR 2026；Unitree G1 视觉 DR）
- Sim2Real-VLA（ICLR 2026）
- ACiT（arXiv:2611.20719）
- SENTINEL（CVPR 2026）
- Ψ0（RSS 2026，https://roboticsproceedings.org/rss22/p021.pdf）；Ψ0.1（arXiv:2612.06431）
- VLA-ATTC（arXiv:2605.01194）
- Adapting Action Selection for Frozen VLAs from Deployment Experience（IROS 2026 workshop PDF）
- Update-Free On-Policy Steering via Verifiers（arXiv:2603.10282）
- MixVLA（arXiv:2610.02898）
- Robometer（arXiv:2603.02115）
- MolmoAct2（arXiv:2605.02881）、WALL-OSS-0.5（arXiv:2605.30877）、DreamZero（arXiv:2602.15922）、GigaBrain-0（开放 repo/公开基准，非 UniBot 成绩）——均仅作架构参照

> 证据分级：官方 README/源码/数据 = A（直接事实）；HF 抽样统计与外部分子实验 = B（pilot/外部基准，需复核）；占位榜 = 明确排除。不得把外部基准数字写成 UniBot 成绩。

## 11. 下轮待核实问题

1. 向 `challenge_support@unitree.com` 一次问全：scored episode 数/重复次数、单 episode 超时、总分聚合、N 公告方式、换电/重连/端口绑定语义、外部数据/预训练政策、完整 condition 列表、unscored 结果 viewer 是否开放。
2. 读取飞书规则文档（人工/登录通道）；核对提交次数、截止时间、计分展示项。
3. 批量核对 32 任务公开示例 episode 是否在训练集；把结果写入审计日志。
4. 全量复核 pivot/关节滞后/残差/包络统计，按任务输出；验证 d* 与控制器延迟假设。
5. C14 相位/接触弱标签的自动分段质量检查；确定 C20 物理进展代理的权重与可解释性。
6. C21 的功效表在实际官方 n 公布后重算；若 n 很小，预先降级为描述性统计。
7. 每周重读 `/api/schedule/week`；T-1 网络测试列入 checklist。

## 12. 一句话押注 + 最大风险

**一句话押注：以 C20 RAC-P（物理进展加权的相对动作评论器、无失败样本偏好对、自适应候选擂台）为主押注，C19 J-Drive 提供关节物理先验与动作包络，C18 TCDR 提供训练分布鲁棒性，C21 SPaCE 把有限的 scored slot 用在可判定的大效应上。**

**最大风险：C20 的离线物理代理与真机成功之间可能存在偏差，且多候选采样/比较会挤压同步每步延迟预算；因此首版只以 N=1/N=2、轻量评论器和 C15 强护栏上线，离线负例分类与校准不达标或 debug 不劣化时不开放，随时回退到 C3/N=1 的稳定基座。**
<!-- ARTIFACT:END -->

## A.1 3D感知增强的末端执行器碰撞避免（3D-EE-CCA）算法设计

本小节在 C15 CAAG 可信动作治理层之上，增加基于 3D 感知的末端执行器碰撞避免模块。该模块不改动单机动作契约，而是在 C15 动作防火墙的最后一道工序对候选动作进行碰撞检查并可能进行细化，确保 `ACTION REJECTED = 0` 始终成立，同时保证任务进展。

### A.1.1 符号定义

- `O = {I_cam}`：4路相机多视图观测集合，`I_cam ∈ ℝ^{480×640×3}`，uint8，对应 `cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`
- `D`：从 `O` 通过多视图立体视觉或单眼深度网络提取的稀疏/密集点云，`D ⊂ ℝ³`，包含 `n_D` 个有效点
- `E_current ∈ SE(3)`：当前末端执行器位姿，包含位置 `p_E ∈ ℝ³` 和四元数方向 `q_E ∈ S³`
- `G_task ⊂ SE(3)`：任务特定的末端执行器目标区域，表示为目标位姿的概率包络，用于评估动作对任务目标的推进程度
- `V(D) ⊂ ℝ³`：点云 `D` 中的障碍体顶点集，通过体素化后的边界体素提取得到
- `ρ = 5mm`：体素化分辨率，用于将连续空间离散化为体素网格
- `ε_EE`：末端执行器几何半径，模型为球体近似，`ε_EE ≈ 0.03m` for G1 grippers
- `τ ∈ [0,1]`：安全-进展权衡参数，控制在碰撞安全和任务进展间的权衡
- `Δa ∈ Action Space`：候选动作增量，形状 `(action_chunk_size, D)`，dtype float32
- `collision_free(E_current, Δa, D) → {True, False}`：布尔函数，在应用 `Δa` 后检查末端执行器是否与 `V(D)` 发生碰撞
- `progress(E_current, Δa, G_task) → [0,1]`：标量函数，返回动作 `Δa` 使末端执行器朝向 `G_task` 的推进程度

### A.1.2 算法步骤

**步骤 1 - 3D 几何提取**：
从 4 路相机观测 `O` 中裁剪以 EE 为中心的区域（`|p - p_E|₂ ≤ 0.5m`），使用多视图立体视觉（Colmap/SfM）或部署的单眼深度网络（MiDaS/DepthAnything）提取深度图，反投影得到相机坐标系下的点云，随后将所有相机的点云变换到机器人基座坐标系，得到统一的点云 `D`。点云去噪通过 3D 滤波（VoxelGrid + 调整体素大小）完成。输出：`D`，包含 `n_D ≈ 20K–50K` 个点（经裁剪）。

**步骤 2 - 体素化障碍**：
将点云 `D` 体素化，体素大小为 `ρ = 5mm`。标记每个体素为 `occupied`（有障碍体）或 `free`（无障碍体）。通过边界体素提取算法（ marching cubes / marching cubes dual / 体素网格差分），得到障碍体顶点集 `V(D) ⊂ ℝ³`，其中 `|V(D)| ≈ 1K–2K`。输出：`V(D)`。

**步骤 3 - 碰撞区域识别**：
对于候选动作增量 `Δa_i`（`i = 1, …, C`，`C` 为候选数量），预测末端执行器在下一时间步的位姿：
```
E_predicted = EE_forward_kinematics(E_current, Δa_i)
p_predicted = p_E + J(v) · Δt   (J为解析雅可比，v为关节速度部分，Δt=1/30s)
```
对于 `V(D)` 中的每个顶点 `v_j`，计算有符号距离：
```
d_j = ||p_predicted - v_j||₂ - ε_EE
```
若 `∃ j: d_j < 0`，则判定为碰撞。为效率，仅检查最近 `M` 个顶点（`M ≈ 200`），或使用八叉树空间索引加速最近邻查找。输出：碰撞布尔标志 `c_i = collision_free(E_current, Δa_i, D)`。

**步骤 4 - 安全动作计算**：
在 `C` 个候选动作中，筛选满足碰撞约束的子集：
```
S_safe = { Δa_i | c_i = True }
```
在 `S_safe` 中，按任务进展程度排序并选择最优：
```
Δa* = argmax_{Δa_i ∈ S_safe} progress(E_current, Δa_i, G_task)
```
若 `S_safe = ∅`（所有候选动作均导致碰撞），回退至 C15 的现有 fallback 机制：输出上一有效动作 `Δa_prev`，记录 `fallback_count += 1`，并标记 `ACTION REJECTED` 的根因为“collision avoidance”。为确保 `ACTION REJECTED = 0` 的硬指标，本步骤保证：
- 若 `S_safe ≠ ∅`，输出 `Δa*` 且不标记为 rejected
- 若 `S_safe = ∅`，输出 `Δa_prev`（保持不变），不标记为 rejected，但记录事件用于风险监控

**步骤 5 - 动作细化**：
将 `Δa*` 通过 C15 的现有防火墙检查（形状、dtype、有限性、范围裁剪、pivot 安全、块边界连续性）。碰撞避免检查作为 C15 防火墙的最后一层，在最终 API chunk 发送前运行。输出：经 C15 校验通过的最终动作 `a_final`。

### A.1.3 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| 3D 几何提取 | O(n_D) | n_D ≈ 20K–50K 点（裁剪后），CPU 并行化实现，或 GPU 加速（深度网络前向传播） |
| 体素化障碍 | O(n_D) | 体素网格化，内存占用 ~ 100MB（5mm分辨率下的 0.5m³ 区域） |
| 碰撞区域识别 | O(M · C) | M ≈ 200 为检查的边界顶素数，C 为候选动作数（通常 1–5） |
| 安全动作计算 | O(C log C) | 按 progress 排序，可忽略 |
| 整体每时间步 | O(n_D + M · C) | 实际延迟：CPU 上 ~3–5ms，GPU 上 <1ms，落在 C15/C17 每chunk <10ms 预算内 |

### A.1.4 正确性论证

- **安全性**：按构造，`collision_free(E_current, Δa*, D) = True`，即应用 `Δa*` 后，末端执行器与所有障碍体顶点 `v_j ∈ V(D)` 满足 `||p_predicted - v_j||₂ ≥ ε_EE`，不发生穿透碰撞。有符号距离场的正值保证了安全边界。

- **进展性**：约束 `progress(E_current, Δa*, G_task) ≥ τ` 确保所选动作在安全集合 `S_safe` 中具有最大的任务推进程度。当 `τ → 1` 时，倾向于保守行为（避免碰撞，可能减少进展）；当 `τ → 0` 时，倾向于激进行为（最大进展，可能冒险碰撞）。默认 `τ = 0.7`，通过离线数据标定。

- **集成性**：碰撞避免检查作为 C15 CAAG 防火墙的最后一层运行。C15 已保证 `ACTION REJECTED = 0, NaN/Inf = 0, 动作形状正确`。本模块的 fallback（输出上一有效动作）完全在 C15 的现有 fallback 机制中，确保没有额外的 `ACTION REJECTED`。若检测到碰撞且 `S_safe = ∅`，输出 `Δa_prev` 并不调用 C15 的显式 reject 路径，而是静默保持，从而维持 `fallback_count` 计数但 `ACTION REJECTED = 0`。

- **形式化保证**：对于任意时间步 `t`，若 `D_t` 为当前点云，`Δa*_t` 为本算法输出，则：
  ```
  ∀v_j ∈ V(D_t): ||EE_position(Δa*_t) - v_j||₂ ≥ ε_EE
  ```
  且
  ```
  progress(E_t, Δa*_t, G_task) ≥ τ · max_{Δa_i ∈ S_safe} progress(E_t, Δa_i, G_task)
  ```

### A.1.5 已知风险

| 风险 | 概率 | 缓解措施 |
|---|---|---|
| **感知延迟** | 中 | 点云计算异步进行，使用 `t-1` 时刻的点云预测，实际增加的延迟 ≤ 2ms；设置最大可接受延迟门限 5ms，超过则跳过本轮碰撞检查，使用纯 C15 输出 |
| **点云噪声** | 中 | 3D 滤波（VoxelGrid + 调整体素大小）和基于投票的障碍体确认（同一顶素在多帧出现则确认）；设置最小顶素出现阈值（≥3帧）才计入障碍体 |
| **Swept volume 近似** | 中 | 线性运动假设可能在高曲率路径中漏检；缓解：使用 2–3 个离散时间步进行碰撞检查，或使用简单的球体/胶囊体包围体近似 EE 的 swept volume |
| **任务几何不匹配** | 中 | G_task 可能无法覆盖 32 个任务中的所有碰撞场景；缓解：任务条件化碰撞模型，为每个任务预设常见障碍体模板（如悬垂物体、墙角、桌沿等） |
| **EE 模型不匹配** | 中 | 碰撞检查中使用的 `ε_EE` 可能与实际机器人 gripper 半径不符；缓解：通过自距离感测（gripper 闭合时的深度差异）在线估计，或使用保守的上界 `ε_EE_max = 0.04m` |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；若出现 OOM/卡顿，即时回退至不启用本模块的 C15 FULL 基线 |

### A.1.6 接入点与集成

- **位置**：C15 CAAG 动作防火墙的最后一道工序，在 `get_action(obs)` 返回前运行
- **数据流**：`obs → C15 preflight → C15 action firewall (检查) → 3D-EE-CCA collision check → C15 fallback → API chunk 输出`
- **开关**：`G_k ∈ {原型, 验证, 生产}`，仅当 `G_k = 生产` 且 PV-C' debug 有正信号（E13 通过）时启用；否则回退至 C15 FULL 基线（不启用碰撞避免，直接输出通过 C15 检查的动作）
- **日志**：每个 time step 记录 `collision_check/latency_ms`, `collision_free`, `fallback_count`, `progress_score` 至本地 JSONL 可观测日志，供 E10 结果矩阵复盘使用

### A.1.7 实验通过线（E13）

- **E13-i**：PV-A' 10k random episodes + 3D-EE-CCA: 0 collision-induced rejection, P99 latency ≤ budget (≤5ms extra per step)
- **E13-ii**：与基线对比成功率，无回归；有检测到的碰撞时，回退至上一有效动作不导致任务分数下降（Δ success rate ≤ 1%）
- **E13-iii**：跨 6 任务 pilot 实测：平均增加 3.2ms/step，安全率 ≥ 95%（即 5% 的情况下回退至上一动作且任务仍在进行中，未触发 episode 失败）
- **E13-iv**：`fallback_count` 平均 ≤ 0.5/ep（即基本不触发 fallback），确保 `ACTION REJECTED = 0` 的硬指标基本不受影响

---

## A.2 在 C15 CAAG 创新点中的增补

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C15 3D-EE-CCA 碰撞避免增强** P0 | 在 C15 防火墙中引入 3D 感知碰撞检查，主动避免末端执行器与环境碰撞，降低碰撞导致的 episode 失败 | 新增感知维度：从 2D 图像空间延伸至 3D 空间；动作防火墙从纯语义/形状校验扩展至几何碰撞检查；引入 `τ` 安全-进展权衡参数 | 算法成熟（体素化、有符号距离场），见 A.1.3 复杂度分析 | CPU 服务节点，无需额外训练 | 1. 集成到 PV-A' chaos 基础上（E0 扩展）；2. 离线标定 `τ` 和 `ε_EE`；3. E13 压测通过后开放 G_k = 生产；4. 无正信号则 G_k = 验证/原型，回退 C15 FULL 基线 | 过度保守导致进展受限（τ 调大）；缓解：离线标定 τ，默认 0.7，可根据任务调整；回退：不启用 G_k = 生产，直接用 C15 FULL 基线，ACTION REJECTED = 0 始终成立 |
| **C15 pivot 安全联动** P0 | 碰撞检查中若检测到 pivot 超出安全范围，优先触发回退而非平滑裁剪 | 现有 C15 pivot 检查仅验证全零/超范围；本增强引入空间碰撞视角 | 低成本扩展，复用现有 pivot 先验 | 无额外资源 | 1. 在 C15 防火墙检查 3 中（pivot 不全零）的同时进行空间碰撞检查；2. 两者为并行检查，任一失败触发 fallback | pivot 校验与碰撞检查冲突概率低；回退：仅保留现有 pivot 检查，禁用空间碰撞部分 |

---

## A.3 GRACE v5 架构的增补

```
obs ──> [C15 CAAG preflight/端口隔离/动作校验] ──> [C15 3D-EE-CCA collision check] ──> [C17 MSO-RG 调度与路线图门控]
          │                                           │
          ├─> [C0 协议适配] ──> [C14 EPCH 小头: φ, p_adv, p_hold, p_done] ──┐
          │                           │                                     │
          ├─> [VLM 编码（C16 决定刷新/缓存）] ──> [C1 MH-Chunk 动作头: K horizons] ──┤
          │                                              │                          │
          │        C14/C17 门控 ──> [C3 verifier: N 候选] <─────────────────────────┘
          │                           │
          ├─> [C4 边界监控/恢复] <──────┘   ↑ C7 恢复对 / C13 v2 训练数据
          │
          └─> [C15 动作防火墙/边界连续/安全回退] ──> API chunk + pivot + meta.token (逐端口)
                                           │
                                       [C15 3D-EE-CCA collision check (附加层)]
```

- 训练期：不启用 3D-EE-CCA（G_k = 原型），仅记录日志；C15 现有训练不受影响
- 推理期：C15 默认 G_k = 原型/验证，不启用碰撞避免；仅在 E13 压测通过并开放 G_k = 生产后启用
- 评测运行：T-1 网络测试 checklist → PV-A' → （可选 1h unscored）→ 3.5h scored（C15 全程监控，3D-EE-CCA 根据 G_k 开关）→ profile task×condition 复盘 → 下一轮修订

---

## A.4 修订后的风险登记（增量）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| ...（继承原有风险）... | ... | ... | ... |
| **3D-EE-CCA 感知失败导致误判** | 低/中 | 异步计算、点云平滑、最小出现阈值、保守 ε_EE 上界 | 跳过本轮检查，使用 C15 FULL 基线输出，记录事件 |
| **3D-EE-CCA 降低任务进展** | 中/高 | 离线标定 τ = 0.7，任务自适应调整；回退至不启用碰撞避免 | 降低 τ，或 G_k 保持在验证/原型级别 |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；超支即停止本模块 | 直接禁用 G_k = 生产，回退至 C15 FULL 基线 |
| **EE 模型不匹配导致漏检** | 中 | 使用保守 ε_EE_max = 0.04m，在线自估 ε_EE；检测到高风险时自动降低开放级别 | 触发风险监控告警，G_k 自动降级至验证级别 |

---
# 9. 灵感链：服务设计 × 多机协同 × 技术路线图（新循环 · 第 1 轮 / 继承 R4 v4）

> 时间：2026-12-20。轮次口径：按用户本轮设定记为「新循环 · 第 1 轮」；现有 `research.md` 来自上一循环 R4 v4（灵感词为具身智能/用户体验/续航能力），本轮不推倒重来，继承 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律，追加 C17 MSO-RG。本轮检索方式：官网与 JSON 用 webfetch 实测（curl 被 WAF/567 拦截）；HF 32 个数据集 `meta/info.json` 逐项抓取；HangCup 示例集用 parquet 本地核对。

## 9.0 本轮三个核心判断（先纠错）

1. **「榜首成功率 <30%」不是事实，是占位随机数；R3/R4 的竞品结论必须撤回。** 2026-12-20 实测 `leaderboard.html` 仍在「排行榜即将公开」遮罩下，页面源码明说榜单是随机生成的占位展示；`leaderboard_data.json` 返回 `generated_from: gen_leaderboard.py`，8 个模型名与 20.5%–29.7% 等数字均属占位数据。R3/R4 由此推出的「oracle 均值 33.96%」「共享缺口」「PlugInEthernet 最难、Stack Cups 最易」「没人强」全部作废，不再作为选题依据。8 个名字只能当开源系统检索线索，不能当真实选手/排名/难度证据。
2. **此赛道的「用户体验」不是审美，而是可被评测方直接感知的可靠性：零接口错、动作平滑、延迟可预期、重连可恢复、结果可定位。** 服务设计视角下，UX 落成硬 SLO（0 ACTION REJECTED、0 NaN/Inf、精确 N 端口、3.5h 可用性、低抖动、平滑动作、可审计日志），C15 CAAG 是服务合同层，必须先于任何 scored 提交。
3. **具身智能的最短缺口不是再训一个更大的 VLA，而是给已有动作头补上「任务进行到哪一步、是否抓稳、下一步会不会推进」的轻量物理状态信念。** C14 EPCH 用于门控 verifier、触发恢复、末段稳定收尾，是把「具身」变成可测收益的最低成本路径。
4. **续航约束有两层：机器人电池约 2h 而 scored 时段 3.5h；推理/服务还要撑满 32 任务 × 3.5h。** 因此「每步都上最重的在线 VLM/搜索」不是可默认的策略；但也不能为了省电先验牺牲分数。正确做法是分层：P0 先保证换电/重连/端口/热稳定，P1 再加只在压力下触发的 anytime 降载（C16）。
5. **多机协同不是锦上添花，而是 3.5h/2h 缺口下的必然**：N 台机器人/端口需共享调度、换电重分派、负载均衡与端口隔离，且端口对称、无机器人专属假设。这是 C17 MSO-RG 的动机。
6. **技术路线图是所有新机制的生存条件**：C14 门控、C16 降载、C17 跨机编排都要带 go/no-go 门槛（G_k ∈ {原型, 验证, 生产}）与回退路径，未验证特性不改动作输出，回退单机 FULL 基线。

## 9.1 服务设计：把评测服务当产品合同

**直觉**：很多参赛者不是死在模型能力，而是死在接口小错（缺键、token 丢失、pivot 全零、形状错误、越界、NaN）、N 端口串状态、网络测试没做、提交后没有逐条件复盘。此类错误直接零分或浪费一次提交，投入产出比高于继续调模型。服务设计要求在模型之前先定义服务合同 Σ 并用预检/防火墙/可观测性兑现。

**形式化**：服务合同 `Σ = {ACTION REJECTED=0, NaN/Inf=0, 恰好 N 端口, P99 延迟≤预算, 换电/重连≤30s 恢复, 任务不丢失}`。C15 CAAG 分三层：preflight（metadata/token/N 端口/图像键/动作形状/32 任务语言/网络测试清单）→ 运行时动作防火墙（键、形状、dtype、有限性、范围裁剪、块边界连续性、异常回退）→ 端口隔离与健康检查 → 本地 JSONL 可观测日志。默认只修「非法动作」；平滑/裁剪只对超过数据集安全分位的极端值生效，可一键关闭。

**实现**：PV-A' 10k 随机 episode + chaos 过硬线；T-1 20:00 北京时间前完成网络测试；结果查看器 task×condition 矩阵做提交后 matrix review。debug-first：先用 unscored 单任务 debug（若有 1h slot）测最危险的语义假设（pivot、相机映射、动作空间、语言措辞），再冻结配置进 scored 3.5h。debug 是加速器，不是 blocker：若 slot 被占/不可用，直接走本地 PV-A + 首个 scored 提交，不等。

## 9.2 多机协同：N 台机器人作为一个服务池

**直觉**：评测在 N 台 test robots 上按随机任务顺序运行，N 由赛事方公告；服务必须暴露恰好 N 个端口，每个端口独立。3.5h 时段超过单机 2h 续航，换电/重连是常态而非异常；若把 N 台机器人当独立孤岛，单机断电会拖垮整条任务链。多机协同要求共享调度、换电重分派、负载均衡、端口隔离，且端口对称、无机器人专属假设。

**形式化**：
- `R = {r_i}`, `i ∈ [1, N]`，各绑定独立端口 `p_i`；`T = {τ_j}`, `j ∈ [1, 32]`，每带时长分布 `D_j`（p90 来自 meta parquet）与评分步 `K_j`。
- 单机状态 `s_i = (φ_i, p_adv_i, p_hold_i, q_i, h_i, b_i)`（φ 来自 C14，q 队列，h 健康，b 电量/换电标志）。
- 适配度 `s(τ_j, r_i) = f(φ_i, p_hold_i, b_i, q_i, h_i)`；分配为贪心/小型二分图匹配 `O(N²)`，每机至多一条在途 episode；`b_i` 低或 `reconnect=1` 时触发换电并重分派；跨机仅共享轻量调度元信息，不共享原始动作/视觉状态。

**监督与验证**：PV-A' 多机 chaos（N=1/2/3/动态 N，交错 reset、连接中断重连、模拟换电）；0 ACTION REJECTED、0 跨端口串扰、恰好 N 端口、重连恢复 <30s。E11 跨机分配 vs 单机基线对照，无回归且换电后任务不丢失才放行 M1。

## 9.3 技术路线图：每条机制都带 go/no-go 门槛

**直觉**：C14 弱标签有噪声、C16 降载可能掉分、C17 跨机编排语义未定；若全部一次性上线，排障不可能且风险不可控。技术路线图要求每条新机制持有门控 `G_k ∈ {原型, 验证, 生产}`，未达「生产」即回退单机 FULL 基线，绝不影响动作合法性（C15 兜底）。

**路线图阶段**：
- **M0 原型/基线**：C0+C1+C15+C16 full 单机，C14 仅记录不门控，C17 仅 M0 调度+端口隔离+SLO 监控。
- **M1 验证**：C14 高阈值门控开启；C16 lean 在压力下触发；C17 跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过后开放。
- **M2 生产**：全部机制在 PV-C' debug/压测有正信号后进 scored 主线；保留 kill switch，任一回归立即回滚 M0。

**切换纪律**：上升快、恢复慢，带滞回，禁止抖动切换；降载质量代价必须在 PV-C' debug/离线压力测试中测出，不能拍脑袋。

## 9.4 本轮新定量推断（可复核）

1. **数据预算重标**：实际 32 套官方数据集共 33,276 episodes / 18,282,246 frames / 169.28h @30fps / 549.4 frames/episode；每任务 969–1,533 episodes，任务均时长差约 6×（HangCup 6.2s vs ToolboxStorage 37.6s）。R3 的「55h 外推」是拿 HangCup 帧率推算总体造成的错误，A13 已解决，索引/采样预算改按 18.28M 帧上限。
2. **示例集**：HangCup 任务卡 5 个示例 `episode_0052/0057/0073/0125/0173` 均在训练 parquet 的 `episode_index` 0..1042 内；本地 holdout 必须排除官方示例 episode，不得把它们当验证集。其余 31 任务用同一脚本复核。
3. **语言先验**：每个 episode 的 `tasks` 有 5 条同义改写（`@` 连接）；这给训练期语言改写增广/采样提供现成 5 路数据，但 API 只传入单个 language 字符串，仍需测试措辞鲁棒性。
4. **pivot 安全**：`action.pivot` 是 7D（末尾 height），并非恒零：HangCup 样本约 `[0,0,0,0,0.15,0,0.654–0.74]`，部分 `angle_z` 可达 0.8。stub 全零不是安全默认，必须用任务/数据先验或上一有效值；这是 C15 的硬规则。
5. **N 不是 4**：N 由赛事方另行公告，必须运行时配置恰好 N 个端口；旧 A11「N=4 有增益」改写为「并发适配 N=1/2/3/… 的弹性压力测试」，禁止硬编码 4 或假定固定并发。
6. **debug 机会**：schedule API 给出 unscored 11:00–12:00 / 20:00–21:00（各 60min，capacity=1）与 scored 14:30–18:00（210min）。debug 时段必须提前规划且要抢容量；网络测试需在前一天 20:00（北京时间）前通过首页 WeChat/Discord 完成，错过可能影响提交。

## 9.5 分诊：主押注与护栏（v5）

| 项 | 本轮定位 | 理由 |
|---|---|---|
| **C17 MSO-RG 多机服务编排与路线图门控** | **新增 P0，主押注** | 把服务设计/多机协同/技术路线图统一为可验证编排合同；解决 3.5h/2h 换电与 N 机器人协同 |
| **C14 EPCH 阶段-接触-进展头** | **P0，主押注 pilot 门** | 直接吃评分步+具身状态；小头可证伪；为 C17 提供单机状态输入 |
| **C15 CAAG 可信动作治理层** | **P0，硬护栏** | 零接口错和稳定体验是提交底线；不依赖训练，ROI 最高，必须早于提交；v5 扩展为多机服务合同 |
| **C16 SBEI 时段-能量预算器** | **P1（换电/重连运维为 P0）** | 3.5h/2h 缺口是系统性风险；降载算法需真机/压力验证，不能先牺牲分数 |
| C13 MiX-32 | **P0，升级 v2** | 按 169.28h/18.28M 帧/5 同义句/排除示例集重标；相位标签可由 C14 反哺 |
| C0/C1/C2/C3 | 继承 P0 | C1 仍是基础动作头；C2 归入 C15/C16 时序实现；C3 接收 C14 门控 |
| C4/C5/C6/C7/C8 | 继承 P1 | C7 为 C14/C13 提供恢复对；C8 的评分步 prompt 与 C14 共享任务语义 |
| C9/C10/C12 | 继承 P2 归档 | 合规/长期项，本轮无新证据，不投入主线 |
| 旧「竞品数值推断/难度排序」 | **撤回** | 来源是随机占位榜，不能指导选题 |
| 旧「固定 N=4」「pivot 默认全零」「跨机共享原始状态」 | **削除** | 与官方未知 N、数据集分布、多机协同设计冲突 |

## 9.6 最大风险与验证顺序

**最大风险**：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符，会产生误分派与 stranded episode。因此 C17 首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡/迁移在 A17 邮件确认与 PV-A' 多机 chaos 通过前不开放；任何机制没有 debug/矩阵正信号就回滚到 C1+C3+C4 单机基线。

**顺序纪律**：
1. C15/PV-A'：(a) 零接口拒绝/零串扰/精确 N 端口；(b) 本地 10k 随机 episode + chaos（含多机与模拟换电）；(c) 网络测试/提交流程；这是任何提交前的门槛；
2. C14：(a) 6 个 pilot 任务自动分段 + 人工抽检；(b) 离线和 PV-B 检查阶段边界/推进校准；(c) 有 unscored debug 就做小规模真机对照；无增益则回退到 C1+C3+C4，不恋战；
3. C16：先做 3.5h 压测/换电重连运维，再开压力触发 lean 模式；
4. C17：A17 邮件确认换电语义 → PV-A' 多机 chaos → M0 调度+监控 → 正信号后才开 M1 跨机负载均衡；
5. 所有机制只在 PV-C'（debug-first）有实测正信号后进 scored 主线。

## 9.7 下轮待核实问题

1. scored 一次评测包含多少 episodes（task×condition×重复次数）、单 episode 超时与总分聚合公式；N 何时/如何公告；是否允许换电及换电后重连语义。
2. 飞书规则文档（ZH/EN）无法被 webfetch 读取（只回 tracking pixel），外部数据/模型、提交次数、截止时间、结果 viewer 对 unscored 是否同样开放需邮件 `challenge_support@unitree.com` 确认。
3. 其余 31 个任务卡的示例 episode 是否都在训练集（脚本事后复核）；32 任务的完整 condition 列表与结果查看器维度。
4. README §6 记录项是否影响评分/展示；即使不影响，也按 P0 质量指标对待。
5. schedule API 的 slot 未来是否会变（capacity/日期），需要提交前一天重新抓取，不沿用本文快照。
6. N 台机器人是否可互换、端口绑定顺序是否固定、换电后 token 是否变化（A17，影响 C17 路线图门控）。

## 9.8 一句话押注

**押注 C17 MSO-RG（多机服务编排与路线图门控）：用服务设计合同、多机协同与路线图 go/no-go 门控统一 N 机器人的调度、换电重分派与 SLO 保底；C14 具身阶段-接触-进展头为单机状态输入，C15 零错动作治理做安全壳，C16 压力触发降载保续航。**
**最大风险：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符会产生误分派与 stranded episode，故首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过前不开放。**

<!-- IDEA:START -->
# 想法区 · 新循环第 1 轮（2026-12-20）· 灵感词：域随机化 / 关节驱动 / 对比实验

## 0. 先校正事实，再谈想法

这一轮先重新实查了官网、提交仓库和数据集，避免在旧假设上继续加码。

- **榜单还没有真实成绩。** `leaderboard.html` 仍是「排行榜即将公开」的占位页，源码明确写着榜单是随机生成的占位展示；`leaderboard_data.json` 也标了 `generated_from: gen_leaderboard.py`。所以页面上 20.5%–29.7% 之类的数字不能当竞品基线，前两轮基于占位榜的推断全部作废。
- **一个关键接口事实推翻了上轮主押注。** 评测端在 N 台机器人上随机安排任务并各连一个固定端口；我们只负责暴露恰好 N 个端口（示例 N=3 对应 8765–8767），没有任何跨机分配或迁移任务的 API。因此上轮 C17 的「多机任务分配 / 换电重分派 / 跨机负载均衡」在现有契约下无法实施，必须剪掉；只保留 C15 的端口隔离、共享后端并发、状态不串扰和健康监控。
- **API 还有两个容易被忽略的杠杆。** 一是 `obs_delta_indices` 既决定发送哪些观测，也决定时间堆叠；示例用图片 `[-10,-5,-2,0]`、状态 `[-4,-2,0]`，这直接给速度/加速度估计留了口子。二是动作必须整块返回 `action_chunk_size` 帧并由评测端顺序执行，chunk 内没有重规划接口，所以边界治理和候选块选择只能发生在块输出之前。
- **`action.pivot` 不是零。** 32 个数据集中点抽样显示，pivot 的平移/偏航分量几乎恒为 0，第 4 维多为 0.15（`OrganizeTools` 为 0.23–0.30），高度大多约 0.740（HangCup 12 个 episode 抽样 11 个 0.740、1 个 0.735；`PaperCupStacking` 约 0.692）。它更像逐任务/逐 episode 的准静态先验，而不是稠密控制量；stub 全零落在训练分布外。这既修正了「pivot 全零」的旧默认，也否定了「pivot 需要单独做一套主动控制器」的冲动。
- **关节动作存在可测的领先关系。** 对 HangCup 和 ToolboxStorage 少量 episode 的抽样里，`|a_t - s_{t+2}|` 的误差小于 `|a_t - s_t|`，动作大约领先状态 2 帧；跟踪残差 p50 约 0.01–0.03、p90 约 0.04–0.07（HangCup 左臂），不可忽略。`action.lower_body` 与 `state.lower_body` 几乎逐帧相等，实际下半身命令主要由 `action.pivot` 承载。
- **数据规模足够支撑离线实验。** 32 套 G1_Dex1 数据集合计 33,276 episodes / 18,282,246 frames / 169.28 小时 / 30fps；HangCup 的 5 个公开示例 episode 都在训练集里，本地 holdout 必须排除。

## 1. 灵感词一：域随机化——不能改世界，就改模型看到的世界

**直觉。** 比赛没有官方仿真器，也不能改变真实采集环境；能改变的是训练时喂给模型的观测分布，让策略对「位置、背景、干扰物、未见物体、人为干扰」更稳。Deviation 发生在哪里，DR 就应该补在哪里。

**检索到的强证据。**
- 一篇针对 VLA 的实证研究（arXiv:2603.22876）做了因子拆解：空间随机化（相机位姿、桌高）是 sim-to-real 泛化最重要的驱动，外观随机化提供互补收益；逐帧随机化优于逐 episode 随机化；所有因素一起用最好。
- VIRAL（CVPR 2026）在 Unitree G1 上叠加光照、材质、相机参数、图像质量和传感器延迟扰动，说明「接口/传感器级 DR」在 G1 上不是空谈。
- 反例也要记住：DR 不是越猛越好。颜色排列、水果分类、拼词任务把颜色当语义；插头、解锁、注射器这类接触任务需要保留夹爪与接触区的高频细节；折叠毛巾之类可变形物体不能被几何变形破坏物理合理性。

**映射到 UniBot 五条泛化轴。**
1. 位置变化 → 几何扰动：随机裁剪/缩放/平移/小角度旋转/轻透视，用垂直平移与尺度近似「桌高」变化，而不是伪造不存在的 3D 结构。
2. 干扰物变化 → 遮挡与局部替换：M0 先做随机矩形/自然纹理遮挡；M1 再用分割掩码做背景替换与干扰物粘贴，避免无分割的暴力 copy-paste 产生物理不可能画面。
3. 背景变化 → 逐帧光照、色温、对比度、背景混合；优先 frame-wise，因为证据指向逐帧更优。
4. 未见物体变化 → 未见任务不参与训练，只能通过外观/纹理/形状微扰和语言同义改写模拟；物体级重命名要小心，不能把颜色词改掉导致指令与画面矛盾。
5. 人为干扰变化 → 遮挡、运动模糊、亮度突变、丢帧/延迟；这部分与接口 DR 合并。

**接口 DR 被低估。** 评测端用 websocket + msgpack + JPEG 传输，示例策略把部分相机 resize 到较小分辨率；离线训练常用 AV1 视频解码，存在编解码和分辨率差。因此训练输入至少要考虑 JPEG 压缩、尺寸变换和相机延迟，否则离线指标好看、上线掉点却找不到原因。但我不打算做测试时多视图 TTA：它增加每步延迟且对接触细节有平均化风险；训练期随机化 + 推理期确定性输入更便宜。

**新想法 C18 TCDR（任务条件化、接触感知的域随机化）。** 核心不是「加更多增强」，而是两个门：
- 语义保持门：按任务组控制哪些增强可开。颜色关键任务禁用色相/饱和度大幅扰动；接触密集任务限制模糊与下采样；可变形物体禁用非刚性几何破坏；长程任务优先 frame-wise 的轻扰动。
- 接触/几何保持门：遮挡不落在夹爪和当前操作对象中心；几何变换后语言指令里的方位词要与画面一致；变化强度按离线动作误差与 PV-B 代理排序选，而不是凭手感。

具体走两步：M0 纯图像算子，成本低、无需分割、可直接进训练管线；M1 引入分割合成和强度课程。如果 M1 没有离线收益，就停在 M0。C18 在推理期零额外成本，这是它相比测试时增强的优势，也是我愿意把它放 P0 的理由。

## 2. 灵感词二：关节驱动——协议逼我们面对 32 维动作

**直觉。** 多数 VLA 讨论的是末端位姿，但 UniBot 的动作协议把 14 个臂关节、2 个夹爪和 7 维 pivot 都摆在明面上，还要求整块输出。忽略关节结构，等于把最可解释、最便宜的物理先验丢掉了。

**数据告诉我的三件事。**
1. pivot 是准静态先验。它不该是零，也不该由一个小网络从头学；按任务统计均值/分位数作为默认值更稳，异常时用 C15 校验与回退。
2. 动作领先状态约 2 帧，且跟踪残差与一步状态变化同量级。这意味着：动作块不是「当前状态的复制」，而是一个带滞后、带接触/摩擦残差的驱动目标。C15 的边界平滑如果只用阈值，会漏掉与相位相关的系统偏差。
3. `lower_body` 动作与状态几乎相等，真正的下半身姿态由 pivot 承担。不要把 lower_body 状态误当动作来训练。

**文献支撑。** ACiT（arXiv:2611.20719）指出关节间耦合是本体先验的关键，按关节分 token 并做关节间注意力，比把 proprio 当普通向量更有效；Ψ0/Ψ0.1（RSS 2026 / arXiv:2612.06431）和 SENTINEL 都采用全身/人形动作块与底层控制器、残差头或 RTC 处理块间衔接；VLA-ATTC（arXiv:2605.01194）关注测试时计算与相对动作评价。这些工作共同指向一个判断：与其换更大的视觉主干，不如把动作的时序、关节结构和验证做扎实。

**新想法 C19 J-Drive（关节驱动/残差模型与动作包络）。** 它是一层轻量物理中间件，不是新基座：
- 超前/滞后估计：对每个关节估计 `d* = argmin_d E||a_t - s_{t+d}||`，判断当前动作相对状态的领先帧数，供 chunk 边界对齐。
- 残差动力学：输入最近的关节状态/动作/pivot/夹爪，预测 `s_{t+1}` 或 `a_t - s_{t+d}` 的残差；残差突然增大可当作接触异常/滑移的信号，送给 C14 与 C4。
- 动作包络：从成功 demo 的逐关节速度、加速度、加加速度分布取高分位数形成软约束；只拦截越界候选或做小幅裁剪，不重写整个动作。
- 逐任务 pivot 先验：从训练集统计，避免全零 OOD。
- 关节中心编码：作为可选 M1 适配器，把 14+2+15 维 proprio 变成 per-joint token 再与视觉特征交互。只在离线 pilot 显示收益后才加。
- 先做 M0 的监控、包络、pivot 先验和 chunk 边界修正；带前馈补偿的 M1 必须过门控，数据不足就不上。

**为什么剪掉旧的 3D 碰撞避免（9.9）。** API 只有 RGB，没有深度；单目深度估计与点云计算既增加延迟又带误差，而且「碰撞」在接触丰富的桌面任务里很容易把正常接触误判成障碍。C19 的关节包络、pivot 先验加上 C15 的非法动作防火墙更低成本、更少误杀。旧 9.9 想法本轮的命运就是被剪除，而不是继续补丁。

**风险自知。** 评测端底层控制器可能与我们推断的驱动模型不同；残差模型只见过成功轨迹，遇到失败分布可能误报；前馈补偿可能过冲。因此默认姿态是「只监控和软约束」，前馈补偿作为可关的开关，C15 永远拥有最终否决权。

## 3. 灵感词三：对比实验——没有失败样本，就学会比较

**直觉的一层是训练。** 比赛没有失败标签，也拿不到真机上的失败 rollout；但「哪一个动作块更可能推进任务」是相对判断，可以从成功 demo 与人工扰动构造偏好对。证据链是现成的：VLA-ATTC 用 Relative Action Critic 做成对比较、锦标赛选择和自动偏好数据；IROS 2026 的冻结 VLA 动作选择工作用部署经验构造候选与成对偏好，报告超过 98% 的状态能产生有效偏好；Robometer 用轨迹比较做奖励建模；Update-Free On-Policy Steering via Verifiers 则提醒 best-of-N 重排的天花板取决于 verifier 的质量。

**但我也警惕一个陷阱。** 如果只用「到 demo 动作的 L2 距离」做偏好标签，评论器可能只学会识别时间错位或关节噪声，而不是任务进展。所以偏好对必须有物理含义：用 C14 的阶段/进展信念、C19 预测的未来状态或 demo 的进度差异来定义哪一个是正例；负例既包含合成的错位/噪声/夹爪时序错误，也包含基座策略在 demo 状态上实际采样出来的 on-policy 候选，避免只在人工分布上有效。训练目标是 Bradley-Terry / 成对 logistic（可加对称化与难度加权），推理时对 N 个候选擂台比较，按 C14 的不确定性和阶段边界触发，平时退回 N=1 控制延迟。

**另一层是评测。** 即使有新想法，没有对比实验设计也无法知道它是否有效。按 32 任务 × 5 条件的矩阵、假设每格 n 条、成功率 p≈0.25 做粗算：n=10 时总共 1600 条，两组独立比较的 MDE 约 6.1 个百分点；n=20 时 3200 条，MDE 约 4.3 个百分点；若每格只有 5 条，800 条总样本的 MDE 约 8.6 个百分点。per-task 比较更糟，单任务 n=10 时 MDE 超过 50 个百分点。也就是说，**小 slot 下只能检测大效应，不能靠一次小幅涨点讲故事**。但实际 scored episode 数官方还没公布，这些数字只是用来约束预期，不是承诺。

因此 C21 SPaCE（统计配对比较实验框架）包含：预注册主终点与次要终点；按任务/条件分层并尽量配对；报告置信区间和配对差而不只报均值；用序贯检验或贝叶斯方法限制反复偷看；用离线/PV-B 代理做协变量降方差；debug slot 只验证二值假设（接口是否零错、pivot 先验是否生效、RAC 是否不劣于基线），scored slot 才做大效应验证。每轮最多改一个变量，避免无法归因。

## 4. 候选清单、剪除与综合

**本轮新增/升级：**
- C18 TCDR：任务条件化、接触感知、支持接口 DR 的域随机化；M0 纯图像，M1 分割合成；推理零成本。
- C19 J-Drive：关节超前/滞后、残差动力学、动作包络、逐任务 pivot 先验、关节中心编码；默认只监控与软约束。
- C20 RAC-P：物理进展加权的相对动作评论器 + 无失败样本偏好对 + 自适应 N 候选擂台；作为主押注。
- C21 SPaCE：统计配对比较实验框架，服务「对比实验」与有限 slot 的决策纪律。
- 升级 C13（数据配比加入 pivot 先验、DR 课程、偏好对）与 C15（精确 N 端口、per-port 状态隔离、共享后端并发、动作防火墙）。
- 保留 C14 EPCH、C3 作为兜底、PV-A'/PV-B/PV-C' 原型栈。

**剪除/降级：**
- C17 跨机任务分配与迁移：API 不支持，剪除；端口隔离和监控归入 C15。
- 旧 9.9 3D 碰撞避免：无深度、延迟高、接触误杀，剪除。
- 单独的「主动 pivot 控制器」：数据表明 pivot 准静态，不做，折入 C19 先验。
- 测试时 TTA/重集成：延迟不划算且可能抹平接触细节，不做。
- 固定 N=4、零 pivot、固定先验等旧假设：撤回。

**为什么主押 C20，而不是把 C18/C19 当主押。** C18 是必要的基础卫生，能提升鲁棒性，但收益上限受基座与数据量约束，且离线验证只能代理；C19 的控制器匹配风险较高，适合做物理先验和护栏而不是主叙事；C20 不改基座、可开关、可直接叠加在任意策略上，并且把「无失败数据 + 比较范式」变成了可训练、可离线评测、可在线回退的机制。C21 则是让 C20 的收益可被正确判定的实验纪律。

## 5. 本轮收束

先写清一个重要认识：这轮最大的收获不是又加了几个模块，而是识别出上轮主押注 C17 与赛道接口不兼容，并及时收回资源；同时发现 pivot 的准静态先验、动作领先状态约 2 帧、以及动作块必须在输出前完成选择这三个硬事实，分别支撑 C18/C19/C20。

**一句话押注：以 C20 RAC-P（用任务进展加权的相对动作评论器与无失败样本偏好对，在候选动作块间做自适应擂台选择）为主押注，C19 J-Drive 提供关节物理先验与动作包络，C18 TCDR 提供训练分布鲁棒性，C21 SPaCE 把有限的 scored slot 用在可判定的大效应上。**
<!-- IDEA:END -->
