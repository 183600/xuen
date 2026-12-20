<!-- ARTIFACT:START -->
# 产物区 · UniBot-V1 方案 v5 · 新循环第 1 轮（2026-12-20）｜灵感词：用户画像 / 低成本方案 / 人机协作

> 继承声明：继承上轮 v4 的 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律；本轮不推倒重来，只做三件事：①以「三类用户画像」重排资源与验收；②把 C14 深化为双向阶段信念并新增 C17 HRI-R（边界级外源变化恢复）作为主押注；③新增 C18 低成本 24GB 基线栈与 C19 人审分诊，同时修剪 C5/C6/C8/C9/C10/C12 等低证据项。所有外部事实检索日期 **2026-12-20**，来源见 §11。

## 0. 结论先行

1. **排行榜仍不可用，竞品结论继续撤回。** `leaderboard.html` 源码注释明确说榜是随机生成的占位内容并置于「排行榜即将公开」遮罩后；`runs.html` 也显示「即将发布」。本轮不引用任何「榜首 29.7%」类数字；`runs.html` 预告的完整评测视频是将来的人审入口。
2. **主押注改为 EPCH-HRI 包：C14 v2 双向阶段信念 + C17 HRI-R 边界级外源变化恢复。** 任务卡证实「人为干扰」会移动目标，甚至拿掉已叠好的碗/已盖好的壳（进度可回退）；而这种恢复只能在 `get_action` 的 chunk 边界发生，因为 API 没有中途打断接口。
3. **用户画像决定资源分配：主画像是「低成本单人/小组参赛者」。** 该画像可能是 1×24GB GPU、无本地 G1、无 debug slot；因此方案必须单卡可跑、共享推理后端、不靠外部数据、不靠等 slot 才能提交。
4. **低成本基线 C18：** SmolVLA 类 450M（冻视觉塔 + ~100M flow-matching 动作专家）或冻结特征小动作头，4 相机 + 本体 + language → joint 23D chunk；N 个轻量端口共享 1 个推理后端；C14 1–5M；C17/C15 近 CPU 开销。单卡 24GB 是起点，不承诺 18M 帧全量快速收敛。
5. **接口校验精确化：** 本地 `example_env.py` 只强制 token、key 集合、ndarray、精确 shape `(T_a,...)`、`dtype=float32`；不校验 NaN/Inf/范围。因此「0 ACTION REJECTED」首要针对 token/key/shape/dtype/端口；有限性/范围/平滑是安全与可信度指标，不能混为一谈。
6. **人机协作的物理含义是「让行-重观察-重锚定」而非对话。** `get_action` 边界才发现外源变化；盲窗约 `T_a/f_ctrl + L_p99`。T_a=8 示例下约 0.27s（30Hz 假设）+ 推理时延；小 T_a 是 P3 用户的安全机制，但会增加网络调用与抖动风险，需 E5 压测。
7. **数据事实保持：** 32 任务 / 33,276 episodes / 18,282,246 frames / 169.28h @30fps；第三方估算 32 仓约 811GB、每仓约 25GB。低成本数据策略是 T0 CPU 画像审计 → T1 六任务 pilot → T2 全 32 任务分层采样；holdout 强制排除官方示例 episode。
8. **优先级：** P0 = C0/C1/C3/C4/C13/C14/C15/C17/C18 + PV 栈；P1 = C2/C7/C8/C16/C19；C5/C6/C9/C10/C12 归档或剪除；C16 的换电/重连 runbook 仍按 P0 运维执行。

## 1. 本轮事实核查表（2026-12-20）

| 项 | 实测结果 | 设计含义 |
|---|---|---|
| 赛事指向 | `challenges.html`：UniBot-V1，32 项 G1 桌面任务，32,000 演示 / 169h；规则链接指向飞书参赛手册 | 确认是宇树 UniBot-V1；规则正文仍不可直接抓取 |
| 排行榜 | `leaderboard.html` 页面源码注释：榜单是随机生成、置于 blur 遮罩；`leaderboard_data.json` 本轮请求 522；`runs.html` 显示「即将发布」 | 无真实分数/难度证据；不做竞品数值推断 |
| 运行记录 | `runs.html` 文案：每次运行可看完整评测视频，当前未发布 | 将来人审闭环的优先数据源；当前不依赖 |
| 时段 API | `/api/schedule/week`：2026-12-20 至 2027-01-02 每天 unscored 11:00–12:00、scored 14:30–18:00、unscored 20:00–21:00；capacity=1，booked=0 | 提交前重抓；scored 210min；debug 1h 不保证有 slot |
| 策略接口 | `metadata`（control_space、obs_delta_indices、image_resize、action_chunk_size、token）；`get_action(obs)`；`reset()` | 无跨 chunk 重规划、无 chunk 内打断、无 done 字段 |
| 观测 | 4 相机 480×640×3 uint8；左右臂关节 7；EE 位姿 6×2；gripper 1×2；lower_body 15；language str；`obs_delta_indices` 的 key 决定发送哪些 obs，值决定叠帧；language 必须 `[0]` | 通过声明最小观测子集省带宽；策略服务端可缓存历史做 C17 残差 |
| 动作 | joint：left/right_arm 各 7 + 两 gripper 各 1 + pivot 7 + meta.token；ee：左右 EE 位姿各 6 + gripper 2 + pivot 7 + token；shape `(T_a, D)`，float32 | pivot 非零；示例 env 不查范围/有限性，但物理安全和 §6 仍要求稳定 |
| 校验 | `example_env.py` 校验 token、必需/未知 key、ndarray、精确 shape、dtype；`validate_obs_delta_indices` 要求 offsets ≤0 严格递增、language=[0]；image_resize `[H,W]` 正整数且在 obs_delta_indices 中 | C15 的 0 拒绝目标锁定此契约；NaN/范围/连续性作为自有安全 SLO |
| N 端口 | README：N 由组委会另行通知；必须从 8765 起暴露恰好 N 个连续端口；允许多端口共享模型，但需并发与状态隔离 | 启动时读取 N、逐端口自检；禁止 N=4 硬编码；共享后端必须 per-port reset/状态表 |
| §6 可信度 | README：记录每步 latency、latency variability、action statistical regularity；可能随成绩展示 | C15 日志/平滑/延迟稳定是硬质量项；但默认只修非法，不重写合法动作 |
| 人干扰语义 | HangCup：杯子向后/向右；FruitCollection：水果向前/向右；PlugInEthernet：移开网线/移开插口；StackBowls：碗向下/叠好后拿下第二个；PackPhone：手机向上/外壳盖移开 | 人为扰动既移动又移除/撤销进度；C14 必须允许相位回退 |
| 数据规模 | 32 套 `G1_Dex1_*`；上轮 HF `meta/info.json` 合计 33,276 eps / 18,282,246 frames / 169.28h；第三方统计约 811GB、25GB/仓 | T0/T1/T2 数据分级；低配先不下载全量视频 |
| 外部方法 | SmolVLA：450M、开源社区数据、可在单张 24GB 微调，官方 20k steps/A100 约 4h 是 ~50 eps 量级示例；TRIP（2026-11）事件中断；CarryOn（2026-10）恢复层；AdaVLA/MOVE 执行时扰动 | 借思路不照搬：UniBot 无中途打断，TRIP 降级到 chunk 边界；SmolVLA 仅作低成本锚点，需适配验证 |

**重要推断边界**：任务卡的 `generalization` 字段是稀疏的（例如 PackPhone 没有 `unseen_object_3`，HangCup 有人干扰 note），不能据此断言每任务都有完整五轴；它只证明这些任务存在人干扰情形。全 32 卡的 condition 覆盖需脚本审计。

## 2. 用户画像卡（P1 主画像）

| 维度 | **P1 低成本单人/小组参赛者（主）** | **P2 评测/运维/审核方** | **P3 桌面旁的人（人机共存）** |
|---|---|---|---|
| 目标 | 用最少 GPU/时间拿到可复现分数 | 稳定跑完 N 台机器人并保证结果可信 | 机器人安全地完成任务，不与人抢、不丢已得步骤 |
| 资源/处境 | 1×24GB GPU 或租单卡；1 名兼职人审；可能无 G1、无 debug slot；读 811GB 数据慢 | N 端口连接、token 检查、3.5h 时段、可能换电/重连 | 会移动/拿走目标；可能在机器人动作时进入工作区 |
| 核心痛点 | 追大模型/等 slot 导致零提交；接口错归零；数据 IO 大 | 端口串状态、异常时延/动作、重连后状态错乱 | 机器人按旧计划硬做、重复无效动作、碰撞/扰动 |
| 设计约束 | 单卡可训、共享推理、CPU mock、分层数据、6 任务 pilot | 精确 N 端口、per-port 隔离、token 双处一致、JSONL、重连握手 | 外源变化→hold/让行→重观察→重锚定；进度可回退；不指望 mid-chunk 打断 |
| 验收指标 | 单卡冒烟通过；T0/T1/T2 预算内；T-1 网络测试；首个 scored 有矩阵 | 10k chaos 0 拒绝/0 NaN（自有 SLO）/0 串扰；3.5h soak 无泄漏；P99 稳定 | 人干扰下不丢已完成步骤；误触发 hold 率低；不晃、不撞、不无限重试 |

**反画像**：8×H100 从头预训练 14B；本地有 G1 可随时真机调；debug slot 必有；测试时可人工遥操作；能看真实对手榜。若依赖任一反画像，方案直接降级。

## 3. 低成本方案 C18 · LC-Stack（24GB 起步的可复现栈）

### 3.1 资源档位（粗估，非承诺；以 E12 实测校准）

| 档 | 硬件/人 | 数据波次 | 能做什么 | 风险/回退 |
|---|---|---|---|---|
| **S 最低配** | 1×24GB GPU；1 名兼职人审；CPU 跑 C15/PV-A' | T0（全 32 卡+meta）→ T1（6 任务 pilot）→ T2 分层采样（每任务约 20–40% episodes，优先覆盖不同条件） | SmolVLA 类 450M 仅训动作专家/末层；C14 1–5M；C17 shadow；单机共享后端 | 24GB 全量训练时间可能 1–2 周；若 pilot 不达标，升级到 M 或退到冻结特征动作头 |
| **M 标准低配** | 1×A100 40/80GB 或租 4×L4；2–3 天人审余量 | T2 全 32 任务分层采样，较高分辨率/更多 episode | 450M 全量微调动作专家；或 3B 级 VLA LoRA | 仍可能不如大模型；但可在 scored 前拿到真实矩阵 |
| **L 宽裕** | 4–8×A100；全职人审 | 全量高分辨率/更多步数 | 3B+ VLA、更大 verifier | 不作为 P1 主画像假设；仅作升级路径 |

### 3.2 数据波次

- **T0（CPU-only，<30min 目标）**：32 个任务卡 + `meta/*.parquet` 审计：task_id、K_i、评分步文本与分值、difficulty、`generalization` 可见 keys/notes、5 条同义语言、官方示例 episodes、episode 数/帧数/时长、pivot/夹爪/动作统计先验；输出 `task_profile.json` 与示例泄漏审计。
- **T1（6 任务 pilot）**：HangCup（短、易、K=2）、FruitCollection（双物体、移物）、PlugInEthernet（K=3、插拔、移开线/口）、StackBowlsThree（堆叠、进度可被撤销）、PackPhone（K=3、盖子移除）、ToolboxStorage 或 FoldTowel（长时/可变形/多步）。每任务小规模下载、抽帧；先验预算 1–2 卡天，不承诺收敛。
- **T2（全 32 任务）**：每任务按 episode 分层（时长、阶段/夹爪分布、可见 condition 字段），保留接触/阶段边界帧；训练指令随机取 5 条之一，验证用 API 风格单句另设改写测试；**holdout 排除任务卡列出的官方示例 episode**（HangCup 5 个已确认在训练集内；其余 31 个用同一脚本核查）。外部数据默认关闭（C9 归档）。

### 3.3 模型与训练（S 档默认）

```
4 cameras (resize 256x256 / 240x320, test)
        + state (arm 7+7, EE 6+6, gripper 1+1, lower_body 15)
        + language (single instruction; 5 rewrites for train)
                │
        frozen small VLM (SmolVLM2-class / 450M total)
                │  pooled/patch features
        ├──> flow-matching action expert (~100M)
        │       └──> action chunk (T_a, 23) joint: 7+7+2+7
        │
        └──> C14 EPCH v2 (1–5M GRU/Transformer, <10ms)
                └──> φ phase, p_adv, p_hold, p_done, p_reg(derived)
                         │
                  C17 HRI-R at chunk boundary (rules + re-ground)
                         │
                  C15 guardrail/firewall → API (pivot 7 + meta.token)
```

- **默认 joint 控制空间**；ee 仅在 A8 被 debug/邮件验证后启用。动作形状与键严格按 README §3（joint: `action.left_arm/right_arm` (T,7), `action.left_gripper/right_gripper` (T,1), `action.pivot` (T,7), `meta.token`；不能多也不能少）。
- **训练配方**：VLM 冻结，先只训动作专家（flow matching，chunk 预测多 horizon 至少支持 T_a=8 与 16 的消融）；bf16/梯度检查点；若 24GB 仍紧，降 batch 或冻结更多层；LoRA 仅作可选。C14 单独训练、温度校准。
- **假设与失败门**：SmolVLA 社区数据以单臂 SO100 为主，迁移到 G1 双臂 4 相机 23D 动作存在域差；T1 pilot 只用来判断「是否学到有效行为」，不达标则升级 M 档或改用冻结视觉+动作头（C1 的旧基线），不把 18M 帧一次烧完。
- **算力口径**：官方 SmolVLA 页面称 20k steps 在单 A100 约 4h、且是约 50 episodes 级数据集示例；不能外推到 33,276 episodes / 18.28M 帧。我们的 T2 预计是「1×A100 数天」或「24GB 单卡 1–2 周」量级，属规划估计，必须由 E12 的 1 个 pilot 计时校准。

### 3.4 服务形态（共享推理 + 精确 N 端口）

```
Evaluator  ──ws──>  port 8765 frontend ─┐
           ──ws──>  port 8766 frontend ─┼──>  Dispatcher (batch/queue)
           ──ws──>  port 8765+N-1 ...  ─┘          │
                                                   ├─> shared model (C1/C18 + C14)
                                                   ├─> per-port Session: prev_chunk, obs cache, φ, hold, fallback
                                                   └─> C17/C15 per request
```

- 启动脚本从公告/环境变量读取 **N**，绑定 **恰好 N 个连续端口**（示例 N=3 → 8765–8767）；端口数不等或绑定失败 fail-fast。
- 每端口独立 `Session`：`reset()` 只清该端口；上一有效 chunk、pivot 先验、C14 信念、C17 hold 状态、语言/任务缓存、C15 回退状态；禁止跨端口共享可变状态。
- 共享后端并发处理，带每端口请求 deadline/超时；排队时 C15 先返回上一有效 chunk 的安全保持（仅在异常/超时），并记录 `fallback_count`；正常路径不降质。
- 重连/换电：连接断开后重新握手并校验 token；不要求评测端重启服务；按端口恢复会话；未知语义按「可能重连/可能重新 reset」实现。

### 3.5 低成本关键动作

1. **T_a 先取 8（示例值）而非追求大 chunk**：缩短人干扰盲窗与初次响应，代价是更多网络往返；E5 比较 T_a=8/16 的 P99 与 C17 触发收益。
2. **C17/C15 只在异常时用重计算**：正常步只做 O(1) 检查与小头；VLM 重定位只在 C17 事件发生时调用（每 episode 上限 2 次）。
3. **人审只审最不确定 5%**：每迭代 60–90min，不上全量标注。
4. **不下载全量视频先训练**：T0 先产出任务画像与审计；T1 只下 6 仓；T2 再分层。
5. **不把 `action.pivot` 归零**：从数据先验/上一有效 chunk 取；首 chunk 用任务/数据统计先验（上轮 HangCup 样本约 `[0,0,0,0,0.15,0,0.654–0.74]`，只作示例，正式按全量统计）。

## 4. 创新点清单 v5（全量台账）

### 4.1 P0（最小可提交系统与主押注）

| 点 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险/回退 |
|---|---|---|---|---|---|---|
| **C0 协议适配** | 接口/键/shape 小错直接归零 | 只做协议层，不改模型 | README+示例可复刻 | CPU | 冻结 schema → PV-A' → 每次提交前 gate | 语义 A1/A2/A8 未证；回退 joint 保守输出+邮件 |
| **C1 多时域 chunk 动作头** | 一次输出整块，减少块边界误差 | 在 C18 小 VLA/冻结特征上支持多 horizon 与 T_a 消融 | 公开 flow matching 路线可行 | 1×24GB 起 | T1 pilot 选 T_a/λ_h → T2 全量 | 24GB 欠拟合；回退动作头或升级 M 档 |
| **C3 verifier** | 在候选间选更可能成功者 | 由 C14 信念门控，高置信跳过候选 | PV-B/小样本离线可先验证 | 1 GPU；PV-B | 离线 AUC → 候选数消融 → debug | 代理分布偏；回退单候选固定策略 |
| **C4 边界/残差监控** | 发现阶段切换、滑落、外源变化 | 从「前后观测差异」升级为「自运动解释残差」；给 C17 供事件 | CPU/小视觉头可行 | CPU/GPU；无新数据 | E3 标定 FPR/AUC → shadow 日志 → 受控接管 | 误报；回退只记日志不触发 hold |
| **C13 MiX-32 v3** | 数据配比+任务画像决定上限 | 增加 T0 任务画像、human note、人审/条件覆盖、T0/T1/T2 预算；5 语言、示例排除 | 纯 CPU 可落地 | CPU <30min；~0.2GB 索引 | 审计脚本 → pilot 采样 → 全量分层 | 标签噪声/泄漏；回退均匀+无 boost |
| **C14 EPCH v2 双向阶段信念** | 补「任务到哪、抓稳否、是否会被撤销」的物理进度信念 | 不是 C3 候选评分/C4 纯异常/C8 文本；显式输出双向相位与 advance/hold/regress | 1–5M 小头；成功演示弱监督；<10ms | 1 GPU 数小时–1 天；人审抽检 | 自动分段 → 校准 → PV-B/debug → 门控 | 弱标签/无回退监督；回退仅记录不门控 |
| **C15 CAAG 可信动作治理层** | 0 拒绝、0 串扰、可观测、可恢复 | 外包 preflight + 动作防火墙 + exact-N 端口隔离 + JSONL | 纯 CPU 工程 | CPU；无训练 | §5 → 10k chaos → 3.5h soak → T-1 runbook | 过严裁剪伤动作；回退只保留 schema/token/pivot/finite 必需检查 |
| **C17 HRI-R 边界级外源变化恢复（主押注）** | 人干扰会移动/移除物体并撤销进度；API 无中途打断 | 不做人类检测器，做外源残差+安全保持+重锚定；把进度回退当一等情况 | 规则+小头+现有 VLM；无额外训练数据 | CPU；事件时 VLM；复用观测缓存 | C4 残差 → shadow 日志 → 安全 hold → 重锚定 → debug 验证 | 误触发/无真机数据；回退只记录+末段撤销锁存，不接管动作 |
| **C18 LC-Stack 低成本 24GB 基线** | P1 画像无大算力；811GB 数据/未知 N 成本高 | 明确 S/M/L 档位、VLM 冻结+小动作专家、共享后端、不靠外部数据 | SmolVLA 类单卡有公开依据；需 C18 适配验证 | 1×24GB 起；数据 T0/T1/T2 | 冒烟 → T1 pilot → T2 或升级 → 共享服务 | 域差/训练不足；回退冻结特征动作头或租 A100 |

### 4.2 P1（有证据后晋级）

| 点 | 动机 | 差异 | 可行性 | 资源 | 步骤 | 风险/回退 |
|---|---|---|---|---|---|---|
| **C2 延迟/批处理** | P99/抖动影响 §6 与时段 | 与 C18 共享后端、C15 超时回退合并；不重复实现 | 工程成熟 | CPU/GPU profiling | E5 压测 → 调 batch/队列 | 抖动；回退逐请求/N=1 |
| **C7 恢复对** | 成功演示无失败/恢复样本 | 合成恢复对+过滤后注入 r_rec，给 C14/C17 负例 | 需 PV-B/C17 过滤 | GPU/CPU | 生成→可行性过滤→小比例注入 | 物理不可行；回退 r_rec=0 |
| **C8 评分步 prompt** | 评分文本提供任务语义，支撑重锚定 | 结构解析 32 任务 K_i/谓词；作为 C14/C17 文本源 | CPU 可做 | CPU | 解析 → 模板 → A/B | 措辞过拟合；回退只用任务名 |
| **C16 SBEI 压力降载** | 3.5h/2h 电量与尾延迟 | 仅压力触发 full/lean/survival；换电/重连 runbook 为 P0 运维 | profiling/soak | CPU/GPU 监控 | 3.5h soak → 阈值标定 → 质量门 | 降载掉分；回退 M0/FULL，仅留 runbook |
| **C19 P-Triage 画像分诊 + 人审闭环** | 低成本人时/实验预算需纪律 | 以三画像约束实验；只看最差矩阵格/视频；小样本人审校准 C14/C17 | 纯流程/脚本 | 60–90min/迭代人时 + CPU | 画像卡 → 矩阵 top 失败格 → 10–20 视频 → 单变量实验 | 人审偏差；回退模板化 rubric+盲评 |

### 4.3 归档/剪除/撤回（v5）

| 项 | 处置 | 原因 |
|---|---|---|
| C5 ee 控制模式 | 条件归档 | A8 未证前只用 joint；debug/邮件证实后再单变量测试 |
| C6 检索候选 | 剪除 | 低成本画像下索引/延迟/分布风险不划算；仅保留为可选想法 |
| C9 外部数据 | 归档关闭 | 规则文档不可读，默认只用官方数据；未获书面确认不启用 |
| C10 长线在线学习 | 剪除 | 分散主线、评测期不可控；日志留给轮间离线复盘 |
| C12 历史归档项 | 保持归档 | 无新证据 |
| 固定 N=4 / pivot 全零 / 示例集当验证 | 永久剪除 | 与 README/数据冲突 |
| 占位榜的数值/难度排序/竞品结论 | 永久撤回 | 来源是 `gen_leaderboard.py` 随机占位（上轮核实，本轮 HTML 注释再确认） |

## 5. 机制详设

### 5.1 C14 v2 + C17 HRI-R（主押注包）

**定义**：对任务 i 的 K_i 个评分步，维持信念 `b_t(k)=P(φ_t=k|o_{1:t})`；输出：
- `p_adv = P(φ_{t+H}>φ_t | o_t)`：未来 H 步推进概率；
- `p_hold`：夹爪闭合且物体随末端稳定移动的持续抓持概率；
- `p_done`：当前物理状态满足最后评分步谓词的概率；
- `p_reg`：**运行时派生**的回退风险，不由成功演示监督（成功演示无回退），由外源事件 + 阶段后验坍塌/谓词失效触发。

**监督与训练**：只用成功演示。相位标签由任务卡 K_i、评分步文本、夹爪开合、EE 速度/加速度、腕部光流与阶段时长先验动态规划分段；6 个试点任务各抽 20–30 条人工抽检；标签平滑+温度缩放；损失为相位 CE + advance BCE + hold BCE（若 human note 无法在 demo 中支持 hold 标签则 hold 仅作辅助/门控降权）。`p_reg` 不设假标签。

**C17 外源变化判定（边界级）**：每个 `get_action` 开头用服务端缓存的上一观测/上一动作与本步观测计算：
1. **外源视觉/状态残差**：目标/末端区域的变化超过「上一 chunk 动作可解释」的预测阈值，且机器人自身运动能量低（或夹爪闭合但物体消失/位移）；
2. **进度谓词翻转**：按 C8 评分步文本重查时，已完成谓词由真变假（例如碗被拿走、盖子被移开）；
3. 触发后进入 `HOLD`，不立刻判任务失败；连续 `M` 个边界稳定后重锚定并恢复。

**伪代码（服务端每端口 Session）**：

```python
def get_action(obs):
    hist = session.push(obs)                  # per-port cache; reset() clears it
    phi, p_adv, p_hold, p_done = c14(hist)    # <10 ms small head
    ev = c17.detect(hist, prev_action, phi, score_steps)  # residual + predicate flips

    if session.mode == "HOLD":
        if ev.stable_m > M and session.cooldown == 0:
            phi = c14.reanchor(hist, language, score_steps)  # allow regression
            session.mode = "NORMAL"
            session.cooldown = K
            log("hri_resume", phi, ev)
        else:
            return c15.guard(safe_hold(session.prev_valid, gripper_hold=True,
                                       pivot_prior=session.pivot_prior,
                                       ramp=True))
    if ev.trigger and session.cooldown == 0:
        session.mode = "HOLD"
        session.events += 1
        session.cooldown = K
        log("hri_hold", ev.reason, ev.residual, phi)
        return c15.guard(safe_hold(session.prev_valid, gripper_hold=True,
                                   pivot_prior=session.pivot_prior,
                                   ramp=True))

    # normal path: C14 gates C3 verifier and informs C1
    return c15.guard(normal_policy(hist, phi, p_adv, p_hold, p_done,
                                   verifier_gate=p_adv, done_lock=p_done))
```

**安全保持规则**：重复上一有效 chunk 的末步位姿/关节（保持夹爪开合，不清空夹爪，不输出零 pivot）；若与当前步跳变超过数据高分位，做短斜坡；不用全零 stub。`HOLD` 不是永久放弃：若 `M` 个边界稳定且目标可重定位 → 重锚定；若目标被拿走/不可达或次数上限达 2 → 停止无效重试，保留已完成评分步，由 C1 做低扰动收尾（不假设有 done 信号）。

**与 C14/C3/C4 的关系**：C4 做异常分数（快，规则/小头）；C14 做任务进度（慢一点，校准）；C17 是行动层（hold/re-anchor）；C3 只在 normal 路径被 C14 门控；C17 事件优先级高于 C3。

**盲窗与 T_a**：`τ_blind ≤ T_a/f_ctrl + L_p99 + τ_infer`。T_a 是全局 metadata，不随 episode 变；因此把 T_a=8 作为人干扰响应的默认候选（示例 env 的示例值），与 T_a=16 做 E5/E11 对比；`f_ctrl` 未确认前不把 0.27s 当事实，只作为按 30Hz 假设的规划数。

**验收（E11，阈值先标定后启用）**：
- PV-A' 注入状态/观测跳变（非物理）：触发事件、进入 hold、恢复；nominal 路径误触发率初始目标 ≤1 次/50 chunks（可调）；
- 有 debug 时：在带 `human_*_note` 的 2–4 个任务（优先 HangCup/FruitCollection/PlugInEthernet/StackBowls/PackPhone）跑 C17 开关对照；至少一个任务在进度回退/恢复时间上改善且无成功率回归；
- 若无 debug 或未达标：C17 **shadow 模式**（只记录不接管），保留 C14 门控与 C15 安全壳，不阻塞 scored 提交。

### 5.2 C15 动作治理层（按本轮校验事实修订）

**Preflight 契约（以 README/example_env 为准）**：
1. `metadata`：`control_space ∈ {joint, ee}`；`obs_delta_indices` 非空映射，key 属于观测目录，offsets 为 ≤0 的严格递增 int 列表，`observation.language` 必须 `[0]`；`image_resize` 的 key 属于图像且已在 obs_delta_indices 中，value 为 `[H,W]` 正整数；`action_chunk_size` 为正 int；`token` 与环境变量一致。
2. 观测叠帧：shape = `(len(offsets), *per_frame_shape)`，历史不足用第一帧补齐；图像 resize 用 `cv2.resize(frame, (W,H))`；只声明最小需要的 obs 以省带宽。
3. 动作：joint 必须恰好含 `action.left_arm (T,7)`、`action.right_arm (T,7)`、`action.left_gripper (T,1)`、`action.right_gripper (T,1)`、`action.pivot (T,7)`、`meta.token`；ee 必须恰好含 `action.left_ee_pose_gripper_base (T,6)`、`action.right_ee_pose_gripper_base (T,6)`、gripper 2、pivot 7、`meta.token`；全部 ndarray、float32、无缺 key/多 key；token 每步携带。
4. 启动：读 N、绑定恰好 N 个连续端口（示例 N=3 → 8765–8767）；逐端口握手/健康检查；失败 fail-fast；N 变更只重绑端口。

**运行期防火墙（每次返回前）**：
- 必检：token、key 集合、shape、dtype、有限性；不修改任何合法动作。
- `pivot`：从任务/数据统计先验或上一有效 chunk 继承，禁止无校准零向量（仅当官方/任务数据明确验证零合法时才允许）。
- 极端值：对超训练分位/物理范围的数值做硬限幅与替换，不整体平滑；块边界跳变超过 p99.9 才做 1–2 步短斜坡（可开关，先离线/ PV-C' 消融）。
- 非法回退：上一有效 chunk 的末步安全保持 + pivot 先验 + 原夹爪开合；首 chunk 用数据先验安全姿态；记录 `fallback_count`、`reject_reason`、`jump`。
- 日志：JSONL 每端口：ts、port、chunk_idx、latency_ms、reject_reason、fallback、phase_conf、p_adv、p_hold、events、action jump；token 只存 hash/后四位，不落明文。
- `reset(port)` 仅清该端口状态；重连重新握手 token；不把旧端口状态带入新 episode。

**SLO**：PV-A' 10k 随机 episode + chaos：0 ACTION REJECTED、0 跨端口串扰、恰好 N 端口、0 非有限值/缺失 key（自有目标）；3.5h soak 无崩溃/无单调泄漏；nominal `fallback_count=0`；P99 latency 由 E5 实测预算（不拍脑袋）；`§6` 的动作统计规律（跳变/离群）保持在数据高分位内；任何平滑/限幅可一键关闭。

**边界说明**：示例 env 不校验有限性/范围，所以不要把 NaN/范围写成「必然 ACTION REJECTED」；它们仍是物理安全与 §6 可信度项，C15 仍拦截并记为自有安全事件。

### 5.3 C18 低成本栈落地清单

- **观测声明**：language `[0]`；`cam_left_high`、`cam_right_high`、`cam_left_wrist`、`cam_right_wrist` 各 `[0]`（先低分辨率 resize `[240,320]` 或 `[256,256]` 测试）；state 左右臂 `[-2,0]`（或 `[0]` 起，E5 权衡带宽）、EE pose `[-2,0]`、gripper `[-2,0]`、lower_body `[0]`；服务端缓存逐端口历史给 C17。
- **动作声明**：`control_space="joint"`；`action_chunk_size=8`（初始候选）；所有 action float32，形状按 §5.2；pivot 由数据统计先验与上一有效 chunk 管理。
- **训练步骤**：T0 审计 → T1 六任务小试（先只训动作专家；监控 loss/token 化动作误差、离线 chunk 误差、夹爪闭合时序）→ 若 pilot 有正信号再 T2 分层全量；C14 可先于/并行于 C1 训练（用现有视频/特征做分段，之后接入策略特征）。
- **计算预算记录**：每次实验记录 GPU 型号/显存峰值/每 1k step 时间/数据加载耗时/每 chunk 推理延迟/每端口内存；先跑 24GB 的 1k-step 冒烟，不通过则直接换 M 档或改用冻结特征小头，避免盲烧周期。
- **共享后端验收**：N=3（及配置值）并发交错请求下无跨端口状态污染、无互相阻塞超时；每端口 reset 后历史清空；单端口异常不影响其他端口；重连后按新握手恢复。

### 5.4 C19 P-Triage（人与实验预算）

**每次迭代固定动作**：
1. 用画像卡检查本次实验服务谁（P1 成本/P2 可靠性/P3 人干扰），不服务任何画像的实验不做；
2. 训练/评测后只看 `profile.html` 的 task×condition 结果矩阵，取最差 3 个格；若 `runs.html` 视频开放，抽 10–20 条失败/异常视频；
3. 人审 60–90min，给失败打 3 类：接口/状态、语义/定位、物理/恢复；更新 C19 台账；
4. 下轮最多开 2 个新机制、只做单变量；任何机制无正信号即回退（C14/C17 回退到日志模式）。

**人审抽检样本**：C14 pilot 分段每任务 20–30 条；只抽模型最不确定的 5%（阶段边界/夹爪翻转/外源事件前后）；保留 `task_id, episode, t_start, t_end, label, reviewer, note`，不把未审核段当金标。

### 5.5 C13 v3 任务画像 schema（CPU-only）

```json
{
  "task_id": "T01",
  "slug": "hang_the_cup",
  "difficulty": "Easy",
  "K": 2,
  "score_steps": [{"zh": "抓住杯把", "score": 50}, {"zh": "挂到杯架标记位置上", "score": 50}],
  "language_variants": ["...5句..."],
  "generalization_visible": {"unseen_object_3": "...", "human_1_note": "...", "human_4_note": "..."},
  "example_episodes": ["episode_0052", "..."],
  "stats": {"episodes": 1043, "frames": 0, "fps": 30, "pivot_quantiles": {}, "gripper_quantiles": {}},
  "holdout_excludes_examples": true,
  "notes": "human_4 may undo progress; condition list incomplete in public card"
}
```

用途：C14 的 K_i 与评分步语义、C17 的谓词重查模板、C13 的分层采样与 holdout 排除、C18 的 pivot/动作安全先验、C19 的失败归因。**不把 `generalization` 稀疏字段假装成完整五轴列表**；缺的 condition 由官方规则/邮件/结果矩阵补。

## 6. 原型栈更新：PV-A' / PV-B / PV-C'

- **PV-A' 接口 mock（P0）**：在 R3/R4 基础上加：exact-N 动态端口、per-port reset 串扰、共享后端并发、token 篡改/缺失、全部 action key 集合/shape/dtype、pivot 全零/越界、NaN/Inf、观测叠帧/补齐、language 非 `[0]`、image_resize 非法、块边界大跳变、连接断连重连、C17 外源事件注入（状态/观测阶跃，仅测状态机不宣称物理真实）。通过线：0 ACTION REJECTED、0 非有限值（自有 SLO）、0 串扰、恰好 N 端口、nominal fallback=0。
- **PV-B latent 代理（P0，仅 C3/C13）**：继承冻结特征 + `(z_t,a,s_t)→z_{t+k}` 与保真门（`ε_f=1.5cm`、latent cos>0.9）；只做变体排序，不报绝对成功率；**不用于给 C17 人干扰背书**（成功数据无外源扰动），C17 只能靠 PV-A' 状态注入 + debug/视频。
- **PV-C' 最小提交（P0，debug-first）**：C0 + C18 最小策略 + C13 v3 默认配比 + C15 CAAG；C14 默认 M0 门控（可关）；C17 默认 shadow（可开）。若抢到 unscored：优先选带 `human_*_note` 的 2–4 个任务，验证接口/pivot/相机映射/语言/C14/C17 开关；若无 slot：PV-A' + 本地 mock 过门后直接首个 scored 最小提交，不等待。scored 结束后立即看 task×condition 矩阵与视频（若开放），形成 E10 复盘。

## 7. 实验计划 v5

| ID | 内容 | 通过线 | 依赖/备注 |
|---|---|---|---|
| E0=PV-A' | 上述接口/并发/chaos/动态 N | 0 拒绝、0 串扰、恰好 N 端口、nominal fallback=0 | 任何提交前；CPU |
| E1 | C13 v3 任务画像+示例排除+5 语言；C1/C18 T1 pilot | 审计通过；pilot 学到可测进展；不泄漏示例 | T0 先跑；T1 1–2 卡天 |
| E1.5=PV-B | 保真门 + C3/C13 排序 | 门通过后才用代理排序；不用于 C17 | 1 GPU；分布限制声明 |
| E2 | C3 verifier（C14 门控）AUC/候选增益 | AUC 提升且不增 P99 | 高置信跳过、低置信全算 |
| E3 | C4 外源/边界残差 FPR/AUC | FPR 初始目标 <5%、AUC>0.8（数据标定） | PV-B + 注入测试；C17 前置 |
| E5 | C15/C18 服务压测 + 3.5h soak + 105min 断电/重连 | 无崩溃/泄漏；P99 稳定；重连 <30s 恢复；N 端口正确 | 模拟换电 2–5min；T_a=8/16 对比 |
| E6=PV-C' | debug-first 首提交 | A1/A2/A4/A8 有实测结论；0 接口错；拿到矩阵 | T-1 网络测试；slot capacity=1 |
| E7 | scored 单变量 A/B（C14/C17/配比） | 相对基线正收益且可复现；否则回退 | 每轮只一个变量 |
| E8=C14 v2 | 离线阶段 F1/advance AUC/ECE/延迟 + pilot | 边界 F1≥0.8；advance AUC≥0.85；ECE≤0.1；<10ms；无回归 | 6 任务 pilot + 人审抽检 |
| E9=C16 | 压力降载质量门 + 换电 runbook | 延迟压力缓解且步骤分损失可接受；否则关闭 M1/M2 | 只压力触发，不先验降质 |
| E10 | 结果矩阵/视频复盘 | 每个最差 task×condition 有结论与下一修复项 | 每次 scored/debug |
| **E11=C17** | 外源事件 shadow→受控 hold/re-anchor；PV-A' 注入 + debug 人干扰任务 | nominal 误触发 ≤初始阈值；人干扰任务进度保持/恢复改善且无成功率回归；否则仅 shadow | 依赖 C4/C14/C8；无真机人干扰不清高 |
| **E12=C18** | 24GB 冒烟、T1 计时、共享后端 N 并发、内存/显存 | 24GB 可前向/反传；N 并发无串扰；P99 在 E5 预算；记录每 step 成本 | 与 E1/E5 合并执行；不达标升级 M 档 |

## 8. 资源与 6 周计划（按 P1 低成本画像；实际按 slot 调整）

- **资源口径**：C13 T0 审计 CPU <30min；PV-A'/C15 纯 CPU；C14 单卡数小时–1 天；C18 T1 pilot 1–2 卡天，T2 估计单 A100 数天或 24GB 1–2 周（待 E12 校准）；评测 slot 以 API 为准；T-1 20:00 北京时间前必须完成网络测试（微信/Discord），错过立即联系官方补救。
- **Week 1**：邮件问全规则（episode 数、超时、聚合、N、换电/重连、外部数据、unscored viewer、§6 是否计分）；C15/PV-A'；全 32 任务 T0 画像与示例审计；T-1 日历提醒。
- **Week 2**：C18 24GB 冒烟；T1 六任务小试；C14 分段器+人审抽检；PV-B 训练/保真门；C17 规则原型（shadow）。
- **Week 3**：E8 校准；E0/E3/E12；C18 训练；若有 debug slot，优先安排带 human note 的任务；否则准备首个 scored 最小提交。
- **Week 4**：C3/C4/C17 接入；E11 shadow/受控测试；E5 3.5h soak + 换电重连；结果矩阵复盘。
- **Week 5**：E7 单变量 scored；若回归则回退 C14/C17 到日志/关闭；T2 全量或升级 M 档；C16 压测。
- **Week 6**：最终 scored 固化（token 当前值、配置冻结、kill switch 明确）；C15 全程监控；视频/矩阵复盘；准备回退版本（C14 关闭、C17 shadow、C16 FULL、joint 保守配置）。
- **4 周压缩版**：Week1 只做 T0+C15+PV-A'；Week2 T1+C14 分段+C17 shadow；Week3 首 scored；Week4 单变量+复盘；放弃 T2 全量，接受低分基线先保提交。

## 9. 风险登记 v5（增量；继承上轮 §9）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| 把占位榜当真实竞品（历史已发生） | 已发生/高 | 只看公开架构与自己的矩阵/视频；引用必标来源 | 任何占位数字不得进入决策 |
| C17 误触发/无真机人干扰数据 | 中高/高 | 先 shadow；安全保持不判失败；冷却/上限；只在事件时调 VLM；数据卡只证明存在性 | 退回只记录+末段撤销锁存；不接管动作 |
| C14 弱标签/阶段回退无监督 | 中高/高 | 校准 ECE、温度缩放、高阈值 abstain；p_reg 不假装监督；人审 top-5% | 关闭 C14 门控，回到 C1+C3+C4 |
| C18 小 VLA 域差/24GB 欠拟合 | 中高/中 | T1 pilot 先行；只训动作专家；分层采样；E12 实测计时；升级 M 档 | 冻结特征小动作头或租单卡 A100；不烧全量 |
| C15 过严裁剪/平滑伤动作 | 中/高 | 默认只修非法；分位阈值可关；先 PV-A'/debug 消融 | 仅保留 schema/token/shape/dtype/finite/pivot 必检 |
| 3.5h/2h 换电/重连状态错乱 | 中/高 | per-port Session、重连重握手、E5 模拟 105min 断电 2–5min | 任何 episode 可重来；不依赖持久状态 |
| N 公告晚/端口不匹配 | 中/中 | 参数化启动；恰好 N 端口自检；N 变更只重绑 | fail-fast，不半残启动 |
| 示例 episode 泄漏 | 已确认 HangCup/中 | T0 脚本全 32 排查；holdout 排除；示例视频不当验证 | 审计失败则重划 holdout |
| T-1 网络测试错过 | 中/高 | 日历+提前联系 WeChat/Discord；T-1 前本地测试 | 立即联系官方补救；未确认不把 slot 当就绪 |
| 规则/外部数据不明 | 中/中 | 默认只用官方数据；邮件书面确认 | 未确认不启用 C9 |
| 结果 viewer 对 unscored 不开放 | 低/中 | 不依赖 debug；用 scored 首个矩阵 | debug 仅本地 PV-A'/PV-B |

## 10. 待核实问题（最省路径）

1. 邮件 `challenge_support@unitree.com` 一次问全：scored 评测 episode 数/重复次数、单 episode 超时、总分聚合公式、N 何时/如何公告、允许换电/重连语义、外部数据/预训练政策、32 任务完整 condition 列表、unscored 是否开放结果 viewer/video、README §6 指标是否影响成绩或只展示。
2. 飞书规则文档 ZH/EN 仍不可直接读取（本轮未视为已读）；需登录/人工通道或邮件确认。
3. 全 32 任务卡 `generalization` 字段脚本审计：哪些任务有人干扰 note、哪些任务列出五轴、condition 与结果矩阵维度是否一一对应。
4. `runs.html` 何时开放完整评测视频；`details.html` 是否对参赛者开放历史运行详情。
5. 控制频率 `f_ctrl`（是否 30Hz）、相机左右/高低映射 A2、pivot 语义 A1、ee 语义 A8：通过邮件 + debug 验证，未证前 joint + 安全先验。
6. 每次提交前重抓 `/api/schedule/week`；T-1 网络测试预约流程以官方回复为准。

## 11. 来源清单（全部检索日期 2026-12-20）

- 赛事主页/挑战页：`https://unibot.unitree.com/`；`https://unibot.unitree.com/challenges.html`（32 任务、32,000 演示、169h；参赛流程；任务清单 `TASKS` 与 `tasks_v2/<slug>/info.json` 加载逻辑）。
- 排行榜：`https://unibot.unitree.com/leaderboard.html`（源码注释：随机生成占位榜单、blur 遮罩、即将公开）；`https://unibot.unitree.com/leaderboard_data.json`（本轮 HTTP 522；上轮曾见 `generated_from: gen_leaderboard.py`）。
- 运行记录：`https://unibot.unitree.com/runs.html`（「即将发布」；将提供完整评测视频）。
- 个人主页/结果：`https://unibot.unitree.com/profile.html`（scored/unscored、管理员批准、结果矩阵/视频浏览器）。
- 时段 API：`https://unibot.unitree.com/api/schedule/week`（2026-12-20 抓取：2026-12-20 至 2027-01-02；scored 14:30–18:00；unscored 11:00–12:00 / 20:00–21:00；capacity=1）。
- 提交 README/代码：`https://github.com/unitreerobotics/unibot_submission`；`https://github.com/unitreerobotics/unibot_submission/blob/main/README.md`；`https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_env.py`；`.../run_server.py`；`.../run_client.py`。
- 任务卡（人干扰/评分步/示例）：`https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json`；`.../fruit_basket_collection/info.json`；`.../plug_in_ethernet/info.json`；`.../stack_bowls_three/info.json`；`.../pack_iphone/info.json`（均 2026-12-20 抓取）。
- 数据集：`https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`；`https://huggingface.co/unitreerobotics`；第三方规模统计 `https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge`（约 811GB、25GB/仓，第三方估算）。
- 规则文档（本轮不可直接读）：中文 `https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh`；英文 `https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`。
- SmolVLA：`https://huggingface.co/lerobot/smolvla_base`；`https://huggingface.co/docs/lerobot/smolvla`；论文 `https://arxiv.org/abs/2506.01844`（450M、单 GPU 可微调、20k steps/A100 ~4h 的约数示例）。
- 外部人机协作/扰动参考（非 UniBot 成绩）：TRIP `https://arxiv.org/html/2611.27182`（2026-11，事件驱动中断，RoboHD）；CarryOn `https://arxiv.org/abs/2610.21453`（2026-10，恢复层/反思，LIBERO 等）；AdaVLA/MOVE `https://ieeexplore.ieee.org/document/11829743`（执行时扰动，2026-12）；ANCHOR `https://arxiv.org/abs/2604.25323`（层级恢复）。
- 说明：以上外部工作均只作方法参照，不是 UniBot-V1 排名/成绩；规则、N、换电、外部数据等以官方登录页面/邮件回复为准。

## 12. 一句话押注 + 当前最大风险

**押注：C17 HRI-R + C14 v2——用双向阶段信念在 chunk 边界识别外源变化、安全保持并重锚定，让低成本单卡方案在人为干扰下守住已完成步骤与安全；C15 零错接口与 C18 共享小 VLA 保成本底线。**

**最大风险：C17 没有真实人干扰训练数据、只能靠残差/谓词/规则，可能在正常接触或滑落时误触发 hold；因此首版默认 shadow 日志、可关闭，只有 PV-C' 人干扰任务出现正信号才接管动作，否则退回 C14/C15/C18 基线。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 研究循环 · 新循环第 1 轮（2026-12-20）｜灵感词：用户画像 · 低成本方案 · 人机协作

> 继承声明：本轮继承上轮方案 v4 的 C0–C16、MiX-32 与 PV 三层原型栈，不推倒重来；只在新事实下深化、加点和修剪。检索方式：官网/任务卡/API/README/示例代码用 webfetch 实测，外部论文与模型用 websearch 交叉核对；所有外部信息均在行内给出链接与检索日期，完整来源清单见产物区 §11。早期 curl 仍被站点以 HTTP 567 的人机验证拦截，因此本地脚本无法直接抓取任务 JSON。

## 0. 先确认赛事与纠错：本轮六个硬事实

1. **确认对象是宇树 UniBot-V1，不是同名别的项目。** `challenges.html` 写明 32 项 G1 桌面任务、32,000 演示、169 小时；公开任务清单为 `tasks_v2/<slug>/info.json`（`https://unibot.unitree.com/challenges.html`，2026-12-20）。
2. **排行榜依然不可用作竞品证据。** `leaderboard.html` 的 HTML 注释明确写：真实榜单数据是随机生成的，放在模糊层后作为「排行榜即将公开」的占位背景；`runs.html` 也显示「即将发布」。因此任何「榜首 29.7%」「某模型强/弱」的论断仍不能进入研究依据；上轮已撤回的数值结论继续保持撤回。`runs.html` 预告将来可看「每次运行的完整评测视频」，这是未来最有价值的人审反馈来源，但当前没有数据（`https://unibot.unitree.com/leaderboard.html`、`/runs.html`，2026-12-20）。
3. **接口校验比我们此前写得更精确。** 读 `example/example_env.py`：本地桩实际强制校验的是 token、必需/未知 key 集合、`np.ndarray`、精确 shape `(T_a, ...)`、`dtype == float32`；**桩并不检查 NaN/Inf、范围或连续性**。README 说本地桩与生产用同一套校验，因此「零 ACTION REJECTED」的首要靶点是 **token/key/shape/dtype/端口**；数值有限性和动作范围仍是物理安全与 §6 可信度问题，不能混称为「一定会被拒」（`https://github.com/unitreerobotics/unibot_submission/blob/main/example/example_env.py`，2026-12-20）。
4. **API 没有跨 chunk 的在线重规划，也没有 chunk 中途打断接口。** `get_action(obs)` 返回整块 action，评测端按序执行完整 chunk。README §6 记录每步时延、时延波动与动作统计规律并可能对外展示。这意味着任何「人在中途干扰后立刻停」的想法（如 TRIP 式事件中断）在 UniBot 里只能在 **chunk 边界**生效；响应盲窗约 `T_a / f_ctrl + L_p99`，`f_ctrl` 仍待确认（`https://github.com/unitreerobotics/unibot_submission`，2026-12-20）。
5. **任务卡里的「人为干扰」会移动目标，也会撤销已完成步骤。** 实测五张卡：HangCup「杯子向后/向右」；FruitCollection「水果向前/向右」；PlugInEthernet「把网线移开/把插口移开」；StackBowls「把粉色碗向下移动 / 叠了第二个之后拿下第二个」；PackPhone「手机向上移动 / 外壳盖移开」。这直接推翻「任务进度只会前进」的隐含假设，C14 必须改成双向相位信念，恢复要能识别进度回退（`https://unibot.unitree.com/tasks_v2/<slug>/info.json`，2026-12-20；卡片见文末）。
6. **时段与数据规模保持稳定。** `/api/schedule/week` 返回 2026-12-20 至 2027-01-02 每天 unscored 11:00–12:00、scored 14:30–18:00、unscored 20:00–21:00，均 `capacity=1`、`booked=0`（提交前需重抓）。官方 32 套 HF 数据集上轮已核对为 33,276 episodes / 18,282,246 frames / 169.28h @30fps；第三方页面估算 32 仓约 811GB、每仓约 25GB，视频解码与训练 IO 对低成本选手是真实门槛（`https://unibot.unitree.com/api/schedule/week`，2026-12-20；`https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge`，2026-12-20，第三方统计）。

## 1. 用户画像：先问「谁在用这套系统」

这里不把「用户画像」理解成推荐系统里的个人标签，而是**三类真实利益相关者的约束画像**。画像不是为了抒情，而是为了把资源从「不服务任何人的大模型军备竞赛」里拿回来。

| 画像 | 真实处境 | 最痛的点 | 直接设计约束 |
|---|---|---|---|
| **P1 低成本单人/小组参赛者（主画像）** | 可能没有 G1、没有 debug slot、只有 1×24GB GPU；要读 32 仓约 811GB 数据；T-1 还要做网络测试 | 算力/IO/调试机会都少；很容易把时间烧在追 14B 模型或等 slot | 单卡可训/可服、共享后端、先 CPU 仿真与 6 任务 pilot；不依赖 debug slot 才能提交 |
| **P2 评测/运维/审核方** | 同时连 N 台机器人、N 个端口；记录 token、shape、时延、动作规律；可能现场换电/重连 | 任何端口串状态、异常时延、越界动作都会让结果不可信 | 恰好 N 个端口、per-port 状态隔离、token 双处一致、JSONL 可审计、重连可恢复 |
| **P3 桌面旁的人（人机共存用户）** | 会在机器人工作时移动/拿走物体，甚至撤销已完成步骤；也可能只是靠近工作区 | 机器人可能对人固执重放旧计划、撞到人或把已得分弄丢 | 识别「外源状态变化」→ 安全保持/退让 → 重观察与重锚定；进度可回退；不假定人类是静态障碍物 |

**反画像（明确不做）**：不在本轮假设「能拿到真实榜单对手数据」「能在测试时调用人工遥操作」「能在线向评测方要额外信息」「有 8×H100 做 14B 从头预训练」。这些假设都会把方案带偏。

画像还揭示一个容易被忽视的 UX 事实：对 P1 来说，**最省钱的提升往往来自接口与恢复正确性，而不是更大模型**；对 P3 来说，**一次错误的固执重放比一次慢动作更糟**；对 P2 来说，**可解释日志比离线精度更能建立结果可信度**。这三者在本轮收敛到同一处：边界级的外源变化恢复。

## 2. 低成本方案：从预算反推架构，而不是从模型往下砍

### 2.1 成本分解

- **数据成本**：32 仓约 811GB、18.28M 帧、AV1 视频；单机全量下载、解码、索引会吃掉大量时间。低成本不是「不看数据」，而是分波次：先用 `meta/*.parquet` 和任务卡做全 32 任务的 **CPU-only 画像/审计/索引**（不碰视频）；再选 6 个 pilot 任务（覆盖抓取、双手、插拔、可变形物体）做小规模训练和分段抽检；最后才对全量做分层采样训练。
- **训练成本**：低成本的可行锚点是 SmolVLA 类小 VLA（450M，视觉语言骨干冻结 + 约 100M flow-matching 动作专家，公开资料称可在单张 24GB 卡上微调；官方给出的 4h/A100 是 20k steps 的约数，不等于 18M 帧全量收敛，必须当作小额试跑而非承诺）。我们把它作为 **C18 低成本基线档**：4 相机 + 本体状态 + language → chunk 动作（joint 模式 23D = 双臂 7+7 + 夹爪 2 + pivot 7）。若单卡 24GB 装不下或迁移效果差，回退到「冻结视觉特征 + 更小动作头」或租单张 A100 做一次全量微调。
- **推理成本**：N 未知，可能是 3 或更多；不能默认「每端口一份模型」。README 明确允许共享后端，但要求并发不互堵、每端口 `reset`/历史严格隔离。因此低成本服务应是 **N 个轻量 websocket 前端 + 1 个共享推理后端 + per-port session 表**，而不是 N 份模型显存。C14/C17/C19 主要是 CPU/小头开销，C15 几乎纯 CPU，能把 GPU 留给动作策略。
- **人的成本**：人审是稀缺资源。只让人类看「模型最不确定的 5%」片段（阶段边界、抓持翻转、异常恢复），不做全量标注；单任务 20–30 条片段抽检即可校准 C14，1–2 小时可完成。

### 2.2 低成本路线（C18 LC-Stack）

优先级不是「先训出最强的」，而是「先把可复现的低成本闭环跑通，再用数据/小头补短板」：

1. **C15/接口先行**（CPU，零训练）：先保证 0 拒绝、0 串扰、精确 N 端口、可重连、可观测；
2. **C13 任务画像 + 数据分级**（CPU）：全 32 任务的任务卡/评分步/人干扰 note/示例 episode/数据统计一次审计；训练采用 6 任务 pilot → 全量分层采样；
3. **C1/C18 小 VLA 或冻结特征动作头**（1×24GB 起）：先跑通 joint 模式，ee 模式仅作待证假设；
4. **C14 v2（1–5M 小头）**：复用动作/VLM 特征，输出双向阶段信念与抓持概率，<10ms；
5. **C17 HRI-R（规则+小头，无额外训练数据）** 与 **C19 人审分诊**：只在有边界事件或有不确定片段时消耗计算与人的时间。

### 2.3 一个被低估的低成本权衡：chunk 长度就是「人的响应盲窗」

`action_chunk_size=T_a` 固定，API 无中途打断，因此人对物体动手后，机器人最晚要等当前 chunk 执行完才会重新观察。若控制频率约 30Hz（A5 未确认），`T_a=8` 的盲窗约 0.27s，`T_a=16` 约 0.53s，`T_a=50` 约 1.67s；再加一次推理时延 `L_p99`。所以低成本方案不应盲目追大 `T_a` 省网络往返：**在 P3 人为干扰场景，较小的 `T_a`（示例值 8）本身就是安全机制**；但要同时承担更多网络调用、时延抖动风险，需要 E5 压测确认。这个权衡比「把模型再缩小 10%」更直接地影响人机协作体验。

## 3. 人机协作：把「人」当作会改变世界的协作者，而非背景噪声

### 3.1 赛题里的合作不是「人手把手教」，而是「人会在场并扰动」

五泛化轴中「人为干扰」并非静态背景，而是对象位移/移除/进度撤销。于是「人机协作」在本赛的落点不是遥操作，也不是多模态对话，而是：

- 机器人要能判断**世界变了，而且不是我刚才的动作造成的**；
- 在无法中途打断的接口下，最安全的协作是 **先让（hold/withdraw）→ 等场景稳定 → 重定位/重确认进度 → 再继续**；
- 如果人撤掉了已经叠好的碗，机器人要接受「当前步骤回到未完成」，不能按原计划硬做完剩余步骤。

### 3.2 C17 HRI-R：边界级外源变化恢复

核心不是训练一个「人类检测器」，而是检测**外源变化残差**：用上一 chunk 的自己动作/夹爪状态与视觉/本体变化预测对比；若机器人几乎未动而目标区域发生大变化、或夹爪闭合却物体消失、或阶段谓词由真变假，就判为 `event=exogenous`。这同时覆盖人手移动、抓持滑落、物体被拿走，不需要在真机上先收集大量人干扰数据。

恢复流程（只在 `get_action` 边界执行）：① 触发后输出安全保持 chunk（保持上一有效关节/EE 与夹爪开合、pivot 不用零向量、不跳变）；② 连续 M 个边界观测稳定后，用 C8 的评分步文本 + 当前图像重新定位目标；③ 用 C14 双向信念重算阶段（允许回退），若目标不可达/被拿走则停止无效重试并保留已完成得分；④ 以新状态重新调用 C1/C3。整个过程有冷却与每 episode 次数上限，防止抖动式「发现异常→停→再发现」循环。

### 3.3 与外部人机协作工作的关系

- **TRIP**（arXiv 2611.27182，2026-11）用事件驱动 tripwire 在策略调用中途打断，这是很好的思想，但 UniBot 没有 chunk 内中断接口，不能直接照搬；我们只借「事件触发、先停住再重规划」的结构，把它降级到 chunk 边界，并用 `T_a` 控制盲窗。
- **CarryOn**（arXiv 2610.21453，2026-10）的恢复技能库与反思回路说明「恢复」应是独立于 VLA 的可靠层；我们采纳「可恢复层外包」思想，但用 C17 的轻规则 + C14 信念替代其重型 VLM/反思调用，符合低成本画像。
- **AdaVLA / MOVE**（执行时目标移动鲁棒性）提示要显式建模动态场景；我们的低成本版本不是改主干加 token，而是把动态变化当作触发信号与重锚定事件，避免为此重训大模型。

### 3.4 人的回路：C19 分诊与「看视频」而非「猜榜单」

上轮已确认 `profile.html` 有 task×condition 结果矩阵和视频浏览器；本轮新增看到 `runs.html` 将提供逐次运行完整视频（当前「即将发布」）。因此人审流程应是：**先看结果矩阵找最差 task×condition → 再看少量视频归档失败模式 → 只对失败模式对应的机制做单变量实验**。C19 用一张「画像-问题-实验」表管住实验预算：每个 P1 周期最多开 2 个新机制，P3 人干扰恢复只在有视频/真机证据时升级。人不是标注机器，而是校准者与裁判。

## 4. 对 C14 的深化：相位信念必须双向

任务卡证据（StackBowls 拿掉第二个碗、PackPhone 移开外壳盖、PlugInEthernet 移开网线/插口）说明阶段不是单调递增。把 C14 v2 定义为：

- 输出 `P(φ_t)`、`p_adv=P(φ_{t+H}>φ_t)`、`p_hold`、`p_done`，并增加 `p_reg`（进度回退风险）；
- **训练仍只用成功演示**得到前进/保持弱监督；`p_reg` 不假装有监督标签，而是运行时由「视觉阶段谓词/目标消失 + 外源残差」触发的后验修正项；
- 一旦 C17 触发重锚定，用新观测重新计算 `P(φ)`，允许大幅回退；若回退后的步骤对象已不存在，C17 停止重试，避免把有限时段烧在不可完成任务上；
- 末段 `p_done` 高且无外源事件时输出低扰动稳定收尾；若 `p_done` 因外源事件坍塌，撤销末段锁存。

这样 C14 不再只是「选动作的 verifier 门控」，而成为 **C17 的进度内核**；C17 成为 C14 在 API 边界上的行动化。

## 5. 本轮清单修剪（先剪再押）

- **新增**：C17 HRI-R（边界级外源变化恢复，P0 主押注，与 C14 v2 合并为 EPCH-HRI 包）；C18 LC-Stack（24GB 低成本基线，P0/P1）；C19 P-Triage（画像分诊 + 小样本人审闭环，P1 方法项）。
- **深化**：C14→v2 双向相位；C15 纠偏校验范围；C13→v3 加入任务画像/人干扰 note/数据分级；C16 保留换电/重连 runbook，降载算法仍 P1。
- **降级/剪除**：C5（ee 模式，A8 未证前不启动）、C6（检索，低优先级剪除）、C9（外部数据，规则不明默认关闭）、C10（长线在线学习，剪除）、C12（历史归档）；C2 并入 C15/C18 服务实现，C8 并入 C14/C17 的重锚定文本来源，不再单列大项。
- **保持撤回**：占位榜的全部数字、难度排序、竞品结论；固定 N=4、pivot 全零、示例 episode 当验证集。

## 6. 风险与下轮优先核实

1. **C17 误触发风险**：正常接触/滑落也可能触发 hold，若阈值过松会浪费步数；缓解=只触发安全保持与重观察（不直接判失败）、冷却/次数上限、在 PV-A'/PV-C' 中先只记录不接管，证明收益后再启用。
2. **无真机人干扰训练数据**：C17 只能靠规则/残差/重锚定，不能声称已学会人类意图；必须在任务卡 human_* 条件或 debug 录像中验证，否则只保留为安全日志与撤销锁存。
3. **低成本 VLA 迁移风险**：SmolVLA 类社区数据以单臂为主，迁移到 G1 双臂 4 相机可能不如 3B+ 模型；用 C18 做基线、保留升级到更大开源 VLA 的接口，不在首轮押上全部时间。
4. **规则/设备问题**：scored episode 数、单 episode 超时、总分公式、N 公告、换电重连语义、外部数据政策仍未确认，继续走 `challenge_support@unitree.com` 与 T-1 网络测试清单。
5. **下轮最值得补的数据**：32 任务卡 `generalization` 字段全量核查（人干扰 note 覆盖多少任务、五轴是否每任务齐全）、`runs.html` 是否开放视频、以及在 1h unscored 中优先选带 `human_*_note` 的任务做 C17 开关对照。

**一句话押注：押注 C17 HRI-R——用 C14 v2 的双向阶段信念在 chunk 边界识别外源变化、安全保持并重锚定，把低成本单卡方案在人为干扰下最易丢的已完成步骤与安全性守住；C15 零错接口做外壳、C18 小 VLA/共享后端守住成本。**
<!-- IDEA:END -->
