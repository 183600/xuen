<!-- ARTIFACT:START -->
# 产物区 · R4 UniBot-V1 方案 v6 · 新循环第 1 轮（2026-12-20）· 灵感词：**指令泛化 / 研究空白 / 具身智能**

> **继承声明**：继承 R4 v4 的 C0–C16、MiX-32、PV 三层原型栈与剪除纪律；吸收上一版 v5 的 C17/C16 教训，本轮根据官方手册、TabTabTab 真实报告、任务卡与 2026 年文献，新增 **C18–C22**，降级 **C17→C17-L**、**C16→C16-U**，撤回跨机任务分配/换电重分派/电池能量 tie-break。
>
> **合规声明**：官方要求「单一模型完成全部 32 任务，不得按任务混用多个模型」。本方案的 C18 脚本层是**任务无关的规则/控制器**，C20 的文本增广与 C22 的扰动生成是训练数据层，不按任务切换策略权重；若官方认定文本分类器/编排器属于第二模型，则回退为字符串匹配 + 规则脚本，不提交多模型编排。

## 0. 结论先行

1. **官方榜单仍是占位**：`leaderboard.html` 为 Coming Soon；`leaderboard_data.json` 的 `generated_from` 为 `gen_leaderboard.py`，8 个模型与 20.5%–29.7% 均为占位随机数。所有基于占位榜的竞品/难度结论继续撤回。
2. **公开真实锚点**：TabTabTab（2026-12-18）自报 31.6% overall success、52.1 average task progress；8 台 G1、约 4h、2026-10-23 杭州；10 runs × 180s、5 类泛化 ×2；33k 遥操作演示。它是自报数据，不是官方榜单，但可用于量级判断。
3. **主押注改为 C18 SCRIPTS**：32 任务时 whole-task prompt 0.19 progress、0/100 success；subtask prompt 0.76 progress、31/100 success；10 任务时 whole-task 反而更好（0.76 vs 0.60）。语言→子任务接口是 32 任务的第一瓶颈。
4. **C19 CHUNK-V 是零训练倍增器**：声明 16 步虚拟 chunk、缓存模型原生 32 步计划、每 0.5s 重看一次；TabTabTab 已用同一技巧把 orchestrator 的观察频率提高一倍。
5. **C21 PGM 是步骤分安全网**：Syringe 失败案例中夹爪被命令闭合但观测一直张开，策略未察觉；规则版监测可在接触阶段触发重抓，零训练、低误报。
6. **C20 PIT / C22 TCGA 是泛化补强**：5 条官方改写 + 定向扰动；文献报告改述可造成 22–52pp 下降，物体级词汇变化是主因；但先做离线/held-out，不直接上 scored。
7. **C17/C16 纠错**：参赛方不控制任务分配、换电与电池；只负责恰好 N 个端口、8 路并发、4h 稳定、P99 延迟、重连恢复。C17 降为 C17-L（服务舰队），C16 降为 C16-U（uptime/latency/soak）。
8. **优先级**：P0 = C0/C1/C2/C3/C14/C15/C17-L/C18/C19/C13 v3/PV；P1 = C4–C8/C16-U/C20/C21/C22；P2 = C9/C10/C12。任何机制未过 debug/矩阵正信号，不进 scored 主线。

## 1. 事实核查与纠错（2026-12-20）

### 1.1 榜单：占位 + 真实公开锚点

- `https://unibot.unitree.com/leaderboard.html`：显示「即将发布 Coming Soon」；榜单数据在遮罩后。
- `https://unibot.unitree.com/leaderboard_data.json`：`generated_from: gen_leaderboard.py`；8 个占位名称与 20.5%–29.7% 占位指标。
- TabTabTab（`https://tabtabtab.ai/blog/unibot-challenge`，2026-12-18）：31.6% success、52.1 progress；8 台 G1 并行约 4h；2026-10-23 杭州；每任务 10 runs × 180s；5 类泛化（位置/干扰物/背景/未见物体/人为干扰）各 2 次；33,000 条遥操作演示，每任务 2–11h。
- **结论**：占位数值全部撤回；31.6% 只作公开量级锚点，不作精确竞品对比；真实难度仍以官方榜单/自身矩阵为准。

### 1.2 官方规则（Feishu 英文手册，经 r.jina.ai 读取）

- 32 个桌面操作任务，覆盖抓取/放置/双手协调；单一模型完成全部任务；**不得按任务混用多个模型**；不限架构（World Models、VLAs、hybrid 均可）。
- 参赛方自行部署推理服务；平台只远程调用 API；**不提供算力**；评测全自动。
- 每任务执行 **10 次**；5 类泛化各出现 **2 次**；排名按 32 任务平均成功率 → 同分看平均步骤分 → 再同分看提交时间。
- 单任务测试通道（unscored）不计入 leaderboard；只提交部分任务不参与排名。
- **合规含义**：C18 的脚本/规则层必须任务无关；不得为不同任务加载不同策略权重；文本分类器/编排器是否算「第二模型」需邮件确认，默认用规则/字符串匹配回退。

### 1.3 评测协议重构

| 项 | 事实（来源） | 设计含义 |
|---|---|---|
| 任务数 | 32（官方 challenges 页） | 单一策略；脚本/任务卡需覆盖 32 任务 |
| 每任务 runs | 10 = 5 类泛化 ×2（官方手册） | 噪声大；步骤分决定同分排序 |
| 单次时长 | 180s（TabTabTab，自报） | 超时/重试预算有限；不能无限重试 |
| 机器人 | 8 台并行（TabTabTab，自报） | 服务按 8 端口设计；4h 并发 |
| 总时长 | 约 4h（TabTabTab，自报） | 4h soak；换电/重连/热稳定 |
| 排名 | 成功率 → 步骤分 → 提交时间（官方手册） | 部分分有价值；不要因一步失败早停 |
| 时段 | scored 14:30–18:00 210min；unscored 11:00–12:00、20:00–21:00 各 60min；capacity=1（schedule API） | 以提交前 API 为准；T-1 重抓 |
| 网络测试 | 测试日前一天 20:00 北京时间前完成（官方） | 列入 T-1 checklist；错过联系支持 |

### 1.4 任务卡：官方评分步 + 泛化备注

`tasks_v2/<slug>/info.json` 的可用字段：

```json
{
  "task_id": "T01",
  "slug": "hang_the_cup",
  "difficulty": "Easy",
  "score_steps": [
    {"en": "grab the cup handle", "zh": "抓住杯把", "score": 50},
    {"en": "hang the cup on the marked spot", "zh": "把杯子挂到标记位", "score": 50}
  ],
  "generalization": {
    "unseen_object_3": "...",
    "human_1_note": "...",
    "human_4_note": "..."
  },
  "episodes": ["0052", "0057", "0073", "0125", "0173"]
}
```

已验证 3 例：

| 任务 | 难度 | 评分步 | 泛化备注示例 |
|---|---|---|---|
| HangCup（T01，`hang_the_cup`） | Easy | 抓杯把 50；挂到标记位 50 | unseen_object_3：缺红杯和塑料架；human_1：杯子向后；human_4：杯子向右；示例 0052/0057/0073/0125/0173 |
| ColorArrangement（T06，`color_arrangement`） | Easy | 3 步 30/30/40 | unseen_object_3：只有塑料块；human_1：绿块向右；human_4：红块向前 |
| OrganizeTools（T15，`organize_tools`） | Medium | 4 步各 25 | human_1：钳子向左；human_4：螺丝刀向右 |

- **用途**：C18 脚本编译；C22 定向增广；C8 prompt；C14 相位标签；C13 采样。
- **待补**：其余 29 个任务卡；`syringe_water_transfer` 返回 404，真实 slug 待查；完整 condition 列表待结果 viewer/邮件确认。
- **风险**：`score_steps` 不一定是严格时序（ColorArrangement 是物体级步骤，顺序可换）；脚本必须是「待办集合 + 可选顺序」。

### 1.5 数据与接口事实（继承 R4 + 本轮复核）

- 32 套数据集：33,276 episodes / 18,282,246 frames / 169.28h @30fps / 549.4 frames/ep；每任务 969–1,533 episodes；平均时长 6.2–37.6s（HangCup vs ToolboxStorage）。
- 每 episode 的 `tasks` 含 5 条同义改写（`@` 连接）；API 只传单个 language 字符串，需测试措辞鲁棒性。
- HangCup 示例 0052/0057/0073/0125/0173 在训练集内；holdout 必须排除官方示例。
- 观测：4 相机 480×640×3 uint8（`cam_left_high`/`cam_right_high`/`cam_left_wrist`/`cam_right_wrist`）；双臂 7D；`left/right_ee_pose_gripper_base` 6D；夹爪 1D；`lower_body` 15D；`observation.language` str。
- 动作：joint = 左臂 7 + 右臂 7 + 左夹爪 1 + 右夹爪 1 + `action.pivot` 7D + `meta.token`；ee = 左/右 EE 6D + 夹爪 1D + pivot + token。
- `action_chunk_size` 在握手时固定；`meta.token` 必须回填；`action.pivot` 非零（HangCup 高度约 0.654–0.74，部分 `angle_z` 可达 0.8），禁止默认全零。
- 延迟：TabTabTab policy 端到端约 1s；8 端口并发；每 0.5–1s 一次调用；服务部署在中国区（阿里云）以降低 RTT。

### 1.6 C17/C16 纠错（本轮最重要的减法）

| 旧项 | 问题 | 新定义 |
|---|---|---|
| **C17 MSO-RG** 跨机任务分配/换电重分派/负载均衡 | 参赛方不拥有机器人、任务顺序与换电；评测方调度；参赛方只暴露 N 个端口 | **C17-L 服务舰队**：恰好 N 端口、端口对称、per-port 状态隔离、8 路并发、健康/重连/日志；不做跨机分配 |
| **C16 SBEI** 机器人电池 2h vs 3.5h、能量感知 tie-break | 服务跑在云端 GPU；机器人电池是主办方运维；能量 tie-break 会牺牲任务分 | **C16-U uptime/latency/soak**：4h 压测、P99、内存/热、重连；撤回电池模型与能量排序 |
| 固定 N=4 / 3.5h | 真实报告为 8 机器人/4h；N 运行时公告 | 按 8 端口压测；N 从环境变量/公告读取；禁止硬编码 |

### 1.7 仍未知（最省核实路径）

1. N 的公告方式、端口绑定顺序、换电后 token/重连语义；4h 内是否换电。
2. 单一模型的合规边界：脚本/规则/文本分类器是否算第二模型。
3. 外部数据/预训练权重是否允许；提交次数/截止时间；unscored 是否开放结果 viewer。
4. 180s 单次超时、总分聚合公式、失败后是否继续下一步；10 runs 的具体 condition 组合。
5. Syringe 等缺失 slug；32 任务完整 `generalization` 字段。
6. 官方 baseline（UnifoLM-VLA-0/WLA-1.0）是否提供权重/推理接口。
- **路径**：邮件 `challenge_support@unitree.com`；T-1 网络测试；debug-first；不把未确认假设写死。

## 2. 创新点清单 v6（全量台账）

> 记录规则：每项保留「动机 / 与现有方案差异 / 技术可行性 / 所需资源 / 落地步骤 / 风险」。C0–C17 继承并更新；C18–C22 本轮新增；C17-L/C16-U 为降级重定义。

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C0 协议适配** P0 | 接口小错直接零分 | 只做协议语义层，不改模型 | README + 示例可复刻 | CPU | 冻结 schema → PV-A → 提交前 gate | A1/A2/A8 语义未知；回退：joint 保守输出 + 邮件 |
| **C1 多时域 chunk 动作头** P0 基础 | 一次输出整块，降低边界误差 | 同一动作头联合预测多 horizon | 公开 VLA/flow matching 可行 | 1–2 GPU；官方数据 | pilot 6 任务 → E1 选 T_a/λ_h → 全量 | 延迟/误差；回退：单 horizon + T_a=16 |
| **C2 延迟/批处理** P0 | 8 路并发下 P99/抖动 | 固定 batch/特征复用/精确预算；并入 C15/C16-U | 工程成熟 | CPU/GPU profiling | E5 压测；记录每步 latency | batch 过大/抖动；回退：逐请求 |
| **C3 verifier** P0 | 候选 chunk 间选更可能成功者 | 从候选评分改为 C14 门控的 N 候选筛选 | PV-B 离线排序可先验证 | GPU；PV-B 数据 | E2 AUC；高置信跳过、低置信全算 | 代理分布偏；回退：N=1 |
| **C4 边界监控** P1 | 检测阶段切换/接触失败 | 前后观测+动作预测边界；接收 C14 风险 | PV-B 可做 | GPU/CPU | E3 标定 FPR/AUC → debug | 误报/漏报；回退：只记录 |
| **C5 动作空间** P1 | joint/ee 选择与语义安全 | 仅在 A8 验证后启用 ee | 官方接口支持 | 评测 slot/邮件 | 先 joint；debug 验证 ee | ee 语义误读零分；回退：永久 joint |
| **C6 检索** P1 | 复用相似成功动作 | latent top-k 检索作为候选/提示 | 数据索引可构建 | CPU/内存 | E4 top-1 误差/耗时 | 分布偏移/延迟；回退：不启用 |
| **C7 恢复对** P1 | 成功演示缺失败/恢复样本 | 状态匹配合成恢复对 + 可行性过滤 | 缝合/过滤可行，但需 PV-B | GPU；CPU 索引 | 生成→守门→C14/C13 来源槽 | 物理不可行对；回退：r_rec=0 |
| **C8 评分步 prompt** P1 | 评分步提供任务语义 | **并入 C18**：score_steps 编译为脚本/prompt | 32 task info 可解析 | CPU | 解析任务卡→脚本表→A/B | 模板泄漏/措辞过拟合；回退：只用任务名 |
| **C9 外部数据** P2 | 若允许补数据/预训练 | 合规前提的额外来源 | 待规则确认 | 外部数据/授权 | 先邮件确认；默认关闭 | 违规风险；回退：只用官方 |
| **C10 长线学习** P2 | 跨轮持续改进 | 轮间离线复盘，不做在线更新 | 需多轮结果 | 日志/评测 | 本轮只保留日志字段 | 分散主线；回退：冻结 |
| **C12 归档项** P2 | R2 低优先候选；无新证据 | 继承 R2，不重开 | 未评估 | 不分配 | 仅保留编号 | 注意力分散；默认不做 |
| **C13 MiX-32 v3** P0 | 数据配比决定上限 | 子任务平衡采样 + 5 改写 + 排除示例 + sqrt 任务采样 | 纯 CPU 可落地 | CPU <30min；~0.2GB 索引 | 审计/索引→pilot→全量 | 相位弱标签/示例泄漏；回退：均匀+无 boost |
| **C14 EPCH** P0 组件 | 补「进行到哪/是否抓稳/能否推进」 | **降为 C18 进度头/门控**；不再单独主押注 | 弱监督可行；1–5M 小头；<10ms | 1 GPU 数小时–1天 | 自动分段→校准→PV-B/debug→C18 推进 | 标签噪声/过度自信；回退：只记录不门控 |
| **C15 CAAG** P0 护栏 | 零接口错、平滑、可观测、N 端口稳定 | preflight + 动作防火墙 + 8 端口隔离；v6 按 8 路压测 | 纯工程，确定性强 | CPU | schema/防火墙/端口/日志→PV-A→T-1 runbook | 过度裁剪伤动作；回退：仅修非法 |
| **C16-U uptime/latency** P1 | 4h 并发/尾延迟/重连 | **撤回电池能量模型**；只做 soak/延迟/重连/热/内存 | profiling + soak 可验证 | CPU/GPU 监控 | 4h soak→8 路 chaos→runbook | 降载掉分；回退：FULL，只保留监控 |
| **C17-L 服务舰队** P1 | 恰好 N 端口、8 路并发、状态隔离 | **撤回跨机分配/换电重分派**；端口对称、无机器人专属假设 | 纯工程 | CPU；PV-A 多端口 chaos | 预检→端口隔离→健康/重连→日志 | 端口/重连语义未知；回退：逐端口独立 |
| **C18 SCRIPTS** **P0 主押注** | 32 任务 whole 0/100 vs subtask 31/100；改述脆弱；score_steps 免费先验 | 任务卡编译为共享子任务脚本；单一策略吃子任务 prompt；轻量进度头推进；**不做重型 LLM orchestrator** | 32 卡可解析；5 改写可训练；规则/小头可行 | CPU 解析；1–2 GPU 微调；8 端口推理 | §3.1：解析→分段→分类器→训练→推理→E18 | 步骤非时序/误推进/分类错；回退：整条指令 |
| **C19 CHUNK-V** **P0 倍增器** | 原生 32 步太长，人为干扰反应慢 | 声明 16 步虚拟 chunk，缓存 32 步计划，隔次重查询 | 纯服务层；无训练 | CPU；少量代码 | §3.2：PlanCache→mock→E19→debug | 计划过期/切片不连续；回退：T_v=T_p |
| **C20 PIT** P1 | 改述 22–52pp 下降；物体词汇是主因 | 5 官方改写 + 生成改写 + language dropout + GSR-lite | 数据已有；LoRA 可行 | 1–2 GPU；CPU 文本增广 | §3.3：改写池→训练→held-out→E20 | 过增广/负样本伤语言；回退：只用官方 5 条 |
| **C21 PGM** P1 安全网 | 夹爪命令闭合但观测张开；滑移/卡死 | 本体感知规则 + 小分类器；C18 重试联动 | 规则版零训练；阈值可标定 | CPU；可选 1 GPU | §3.4：信号→状态机→校准→E21 | 误报打断成功抓取；回退：只记录 |
| **C22 TCGA** P1/P2 | 任务卡 generalization 是免费先验 | 解析备注→定向扰动课程；评估探针 + 训练增广 | 位置/背景/干扰物易；未见物体/人为难 | CPU；1–2 GPU | §3.5：解析→算子→课程→E22 | 过拟合备注/实际测试不同；回退：只做评估 |
| **C23 FAAG** P2 | Unitree 4-tap 滤波 0.4/0.3/0.2/0.1 | 训练/推理加滤波；惩罚高频抖动 | 几行代码 | CPU | §3.6：实现→消融→E23 | 过平滑/滤波不匹配；回退：仅日志 |
| **PV-A' 接口 mock** P0 | 本地拦截接口/并发/语义错 | 动态 N、8 端口、pivot/token/语言/网络 chaos | README 可复刻 | CPU | E0：10k episodes 零拒绝、零串扰 | mock≠真机；回退：PV-C debug |
| **PV-B latent 代理** P0 | 无真机时的低成本机制排序 | 前向 latent + 保真门，只排序不报绝对值 | 可行；成功分布限制明确 | GPU 1–2 天 | 训练→ε_f/cos>0.9 门→E1.5 | 保真门失败；回退：直接 debug |
| **PV-C' 最小提交** P0 | 把假设变实测；debug-first | 先 unscored 校准，再 scored；矩阵复盘 | 有 slot，capacity=1 | 评测 slot；C0+C1+C15 | E6：T-1 网络测试→debug→scored→复盘 | slot/网络/规则未知；回退：最小基线 |

**降级/剪除/撤回（v6 明确）**：
- 撤回：所有占位榜数值推断、竞品排名、难度排序；C17 跨机任务分配/换电重分派；C16 电池能量模型/能量 tie-break。
- 剪除：固定 N=4、3.5h 单机假设、pivot 默认全零、把示例 episode 当验证集、未经验证的 ee 上线、跨机共享原始动作状态、按任务切换模型权重。
- 继承削除：软自适应分块、自适应 N、步骤分头独立主押注、尾部专攻、跨 episode 记忆、路由/任务专攻。
- 不重开：C11（历史空号）。

## 3. 本轮新机制（完整设计）

### 3.1 C18 · SCRIPTS 子任务脚本编译（主押注）

**一句话**：把官方任务卡的 `score_steps` 编译成有限状态脚本；`reset()` 用整条指令识别任务，之后每次 `get_action` 只把「当前子任务的规范 prompt」喂给同一个策略；用轻量进度头/规则推进脚本，超时/失败则重试或跳过。它把「32 条长指令」变成「十几条共享短指令」，降低语言分布漂移与规划级失败。

**A. 数据结构**

```python
TaskScript = {
    "task_id": int,
    "slug": str,
    "instruction_variants": [str],      # 5 条官方改写 + 任务卡描述
    "steps": [ScriptStep],
    "fallback_prompt": str,             # 整条任务指令
    "ordering": "sequential" | "set",   # 物体级任务用 set
}

ScriptStep = {
    "step_id": int,
    "prompt_en": str,                   # 规范子任务 prompt
    "prompt_variants": [str],           # 生成改写
    "score": int,
    "phase": "grasp" | "move" | "place" | "hang" | "plug" | "open" | "verify",
    "target": str,                      # 物体/目标
    "destination": str | None,
    "completion": CompletionSpec,
    "timeout_s": float,
}

CompletionSpec = {
    "gripper_closed": bool | None,
    "object_in_hand": bool | None,
    "object_at_target": bool | None,
    "ee_near_target": float | None,     # 米
    "min_step_time_s": float,
}
```

**B. 任务卡编译（离线，CPU）**

1. 抓取 32 个 `tasks_v2/<slug>/info.json`；补全缺失 slug（Syringe 等）。
2. 每个 `score_steps` 生成规范 prompt：优先用官方英文；无英文时用模板翻译；统一动词/物体/目标格式（`grasp <object>`, `place <object> on <target>`, `hang <object> on <target>`, `plug <object> into <target>`）。
3. 生成 5–10 条子任务改写：同义动词、冠词/单复数、物体别名、目标方位改写；避免改变任务语义。
4. 标注 `ordering`：HangCup/OrganizeTools 等顺序任务为 `sequential`；ColorArrangement 等物体级任务为 `set`（待办集合，顺序可换）。
5. 人工抽检 5–8 个 pilot 任务；若 `score_steps` 与演示阶段对不上，降级为 2–3 个粗阶段。

**C. 训练期阶段对齐（弱监督）**

- 对每个 episode，检测夹爪命令/观测的闭合-张开事件，结合 EE 位移与腕部图像，切分为 `k` 个 grasp-place 周期。
- 若 `k == len(score_steps)`：按顺序对齐；若 `k < len`：合并相邻步；若 `k > len`：忽略多余周期或用均匀切分。
- 物体级任务：不强制顺序，按「当前已抓取物体」匹配对应 step；训练时随机采样一个待办 step 的 prompt。
- 每个 episode 训练样本混采：**70% 当前子任务 prompt、20% 整条指令、10% language dropout/通用 prompt**；保留整条指令能力，防止脚本失效时无退路。
- 可选：加一个 `step_index / total_steps` 的标量 embedding；只在任务 ID 高置信时使用，避免误识别时注入错误进度。

**D. 推理期任务识别**

```python
def reset(obs):
    lang = obs["observation.language"]
    task_id, conf = classify_task(lang, obs["images"])
    script = ScriptTable[task_id] if conf >= 0.80 else None
    state = ScriptState(script)
    return current_prompt(state, lang)

def get_action(obs):
    if state.script is None:
        return policy(obs, obs["observation.language"])   # 回退整条指令
    step = state.current_step()
    if monitor.done(obs, step) or state.elapsed > step.timeout_s:
        state.advance()
        if state.finished:
            return policy(obs, obs["observation.language"])
    if monitor.failed(obs, step):
        state.retry_or_skip()
    return policy(obs, state.prompt())
```

- **文本分类器**：冻结 sentence encoder + 32 类逻辑回归/最近邻；训练集 = 5 条官方改写 + 任务卡描述 + 生成改写；目标 32×5 改写准确率 >95%。
- **文本+视觉回退**：文本置信度 <0.80 时，用 CLIP 图像 embedding + 文本 embedding 的 32 类分类器；目标 >90%（重点区分 OrganizeTools/OrganizeStationery 等近义任务）。
- **最终回退**：字符串模糊匹配任务卡名称；仍低置信则用整条指令 + 通用脚本（不硬切换）。

**E. 进度头/完成检测**

- 规则信号：夹爪闭合/张开、腕部图像中物体存在/消失、EE 到目标距离、目标区域占用、步耗时。
- C14 EPCH：输出 `phase`、`p_adv`、`p_hold`；校准后用于推进/重试；`p_adv > τ_adv` 连续 3 帧或规则触发才推进。
- 推进策略：`min_step_time_s` 内不推进；超时 `timeout_s` 后强制推进并记录；失败则重试（最多 2 次），再失败则跳过到下一个待办 step。
- 关键指标：**误推进率**（成功演示中提前推进的比例）<10%；**漏推进率**（完成后仍停留）<15%；两者都影响步骤分。

**F. 实验与通过线（E18）**

| 实验 | 内容 | 通过线 |
|---|---|---|
| E18.1 | 32 任务卡解析 + 5–8 pilot 自动分段 + 人工抽检 | 解析 32/32；分段准确率 ≥80% |
| E18.2 | 指令分类 32×5 改写 + 近义任务混淆矩阵 | 准确率 ≥95%；近义任务 ≥90% |
| E18.3 | pilot 离线策略对照：整条指令 vs 子任务 prompt vs oracle 脚本 | 子任务 ≥ 整条 +5pp（成功率或步骤分），至少 2/5 任务 |
| E18.4 | debug 2–3 任务真机对照；记录误推进/漏推进 | 误推进 <10%；无回归；有正信号才进 scored |
| E18.5 | 32 任务全量（若算力允许）：whole vs subtask | 复现 TabTabTab 方向；否则回退 |

**G. 风险与回退**

- `score_steps` 非严格时序 → `ordering=set`，待办集合 + 场景选择；不硬编码顺序。
- 步骤完成检测不可靠 → 保守阈值 + 超时 + 人工抽检；先只对 5–8 个步骤清晰的任务启用。
- 任务 ID 分类错 → 文本+视觉 + 置信度阈值 + 整条指令回退；绝不低置信硬切换。
- 策略忽略子任务 prompt → 训练混采 70/20/10；加 prompt adapter；离线先验证。
- 合规风险 → 脚本/规则任务无关；不按任务加载不同策略权重；文本分类器若被认定为第二模型，回退字符串匹配。
- **Kill switch**：任一 pilot 任务回归 >3pp，或误推进 >15%，关闭 C18，回退整条指令 + C19/C21。

### 3.2 C19 · CHUNK-V 虚拟分块与重规划节奏

**一句话**：把 API 的 `action_chunk_size` 当作「服务层虚拟 chunk」，与模型原生计划长度解耦；缓存模型一次生成的 32 步计划，每次只返回 16 步，隔次重查询，从而在不改模型的情况下把重规划/观察频率提高一倍。

**A. 设计**

- 握手时声明 `T_v`（8 或 16）；模型原生 `T_p`（25/32）。
- 每端口维护 `PlanCache`：`plan`、`plan_age`、`plan_start_obs`、`plan_id`。
- `get_action`：
  - 若 cache 为空/耗尽/过期/观测突变 → 调模型生成 `T_p` 步；
  - 返回 `plan[age:age+T_v]`；`age += T_v`；
  - 观测突变检测：图像 embedding 余弦 <0.90、夹爪状态变化、EE 位移 >2cm、token 变化 → 立即失效。
- 缓存命中时延迟 <1ms；模型调用只在每 `T_p/T_v` 次发生，降低平均 GPU 负载与 P99。

```python
class PlanCache:
    def __init__(self, T_v, T_p, stale_fn):
        self.T_v, self.T_p, self.stale_fn = T_v, T_p, stale_fn
        self.plan, self.age, self.start_obs = None, 0, None

    def get_action(self, obs, policy):
        if (self.plan is None or self.age >= self.T_p
                or self.stale_fn(obs, self.start_obs)):
            self.plan = policy.plan(obs)
            self.age, self.start_obs = 0, obs
        chunk = self.plan[self.age:self.age + self.T_v]
        self.age += self.T_v
        return chunk
```

**B. 实验与通过线（E19）**

- E19.1：mock 30Hz、8 端口、4h；`T_v=8/16` vs `T_p=25/32`；记录 cache hit、P50/P99、动作连续性。
- E19.2：人为扰动注入（移动物体/遮挡/推机器人）；测重规划延迟与恢复成功率。
- E19.3：debug 2–3 任务；`T_v=8/16/32` 对照。
- 通过线：P99 在预算内；cache hit >50%；无块边界跳变；人为扰动恢复不劣于基线；任务成功率无回归。
- 回退：`T_v=T_p`（不虚拟化），只保留日志。

**C. 风险**

- 计划过期 → 观测突变失效 + 最大计划年龄上限；不要盲信缓存。
- 切片不连续 → 同一计划切片天然连续；重规划时用 C15 边界短斜坡。
- 评测端可能预取/重复调用 → 以 token+step 计数幂等；重复请求返回同一 slice。
- 模型计划不是时间序列（扩散采样）→ 先验证模型输出语义；不满足则不做切片。

### 3.3 C20 · PIT 改写不变训练

**一句话**：用官方 5 条改写 + 生成改写做训练期随机采样，加 language dropout 与轻量语义重绑定（GSR-lite），降低「换一种说法就掉 20–50 分」的脆弱性。

**A. 数据**

- 官方 5 条改写（每 episode `tasks` 字段）为核心；每条任务再生成 10–20 条：动词同义、冠词/单复数、物体别名、目标方位、语序。
- 物体级词汇变体是重点（LIBERO-Para 主因）：`cup/mug`, `block/brick`, `pliers/pincers`, `screwdriver/tool` 等；避免改变任务语义。
- 负样本：5–10% 用「另一任务的指令」做 wrong-instruction 对比，配 contrastive loss；比例小，防止模型学会忽略语言。

**B. 训练**

- 每 episode 随机采一条改写；10% language dropout（空/通用 prompt）；70/20/10 混采（子任务/整条/通用）与 C18 共用。
- GSR-lite：冻结 sentence encoder 的文本 embedding，经 cross-attention adapter 与视觉特征融合后再进动作头；adapter 重新初始化、只在官方成功演示上训练。相比全 GSR（重初始化动作专家），更省算力。
- 评估：held-out 改写（训练未见）、物体词汇变体、wrong-instruction probe（指令错时成功率应显著下降，说明模型真的用语言）。

**C. 实验与通过线（E20）**

- E20.1：held-out 改写下降 <10pp（文献 22–52pp）；canonical 无回归。
- E20.2：物体词汇变体下降 <10pp；近义任务混淆不升高。
- E20.3：wrong-instruction probe 成功率下降 ≥15pp（语言依赖有意义，不是盲操作）。
- 回退：只用官方 5 条改写，不做生成增广/负样本。

**D. 风险**

- 过增广 → 只把官方 5 条作为核心，生成改写仅占 30–50%。
- 负样本伤语言 → 负样本 ≤10%，且只做辅助 loss；监控 canonical。
- 官方测试可能只用规范指令 → C20 的收益可能小于文献；先做 held-out，不直接上 scored。

### 3.4 C21 · PGM 本体感知抓取监测

**一句话**：用「命令夹爪闭合 vs 观测夹爪位置/EE 运动/腕部图像」检测抓取失败、滑移、卡死；在接触阶段触发重抓/重试，避免像 Syringe 案例那样「一直命令闭合但物体没抓住」还继续执行。

**A. 失败签名**

| 签名 | 条件 | 动作 |
|---|---|---|
| 闭合失败 | `g_cmd=close` 且 `g_obs` 连续 N 帧仍 > 阈值 | 重抓（开→退→再接近） |
| 滑移 | `g_obs` 闭合但腕部图像物体位移与 EE 不一致 | 减速/重抓 |
| 卡死 | EE 速度≈0 且策略持续命令运动 N 帧 | 后退/重试 |
| 超时 | 当前 step 超过 `timeout_s` 且无进展 | 重试或跳过 |

**B. 状态机**

```text
IDLE -> APPROACH -> CLOSE -> VERIFY -> LIFT -> MOVE -> PLACE -> VERIFY
          ^                      |
          |------ RETRY <--------|
```

- 重试：开夹爪 → 后退 2–5cm → 小扰动（±1–2cm/±5°）→ 再接近；最多 2 次。
- 仍失败：标记该 step 失败，跳到下一个待办 step（保步骤分）；记录失败类型供离线复盘。
- 校准：在成功演示上统计 `g_obs` 的 1/99 分位，设保守阈值；要求成功演示误报 <5%。

**C. 实验与通过线（E21）**

- E21.1：成功演示离线回放，误报率 <5%。
- E21.2：人为诱导失败（夹爪被挡/物体滑/目标偏移），重试成功率 ≥30%。
- E21.3：debug 1–2 个接触密集任务（HangCup/Plug/Syringe）；步骤分不回归。
- 回退：只记录不干预；或只对 pilot 任务启用。

**D. 风险**

- 误报打断成功抓取 → 连续帧确认 + 保守阈值 + 只在接触阶段触发。
- 重试浪费 180s → 每次重试预算 ≤5s，最多 2 次；超时直接跳过。
- 无 torque/高噪声 → 只用夹爪位置 + EE + 腕部图像；不依赖未提供的信号。

### 3.5 C22 · TCGA 任务卡定向增广

**一句话**：把 32 张任务卡的 `generalization` 备注解析成「条件类型 → 扰动算子」表，用于评估探针与训练增广；先做位置/背景/干扰物，再做未见物体/人为干扰。

**A. 解析**

```text
task_id, condition_type, condition_id, note_zh, note_en, operator
T01, unseen_object, 3, "缺红杯和塑料架", ..., remove_object/red_cup; remove_object/plastic_rack
T01, human, 1, "杯子向后", ..., shift_object/cup/back
T06, human, 1, "绿块向右", ..., shift_object/green_block/right
```

**B. 算子**

- 位置：平移/旋转目标物体（±5–20cm，±15–45°）。
- 干扰物：加入无关物体（不同颜色/形状），不遮挡目标。
- 背景：换桌布颜色/纹理/光照。
- 未见物体：替换为目标类别的不同实例（颜色/材质/尺寸）或移除道具。
- 人为干扰：脚本化移动物体/遮挡相机/轻推机器人；优先在 sim 或 debug 做。

**C. 课程**

1. 位置 + 背景（最容易，先做）。
2. 干扰物（中等）。
3. 未见物体（难，依赖开放词汇 grounding）。
4. 人为干扰（最难，需恢复策略/C21）。

**D. 实验与通过线（E22）**

- E22.1：held-out 位置/背景变体，成功率提升 ≥5pp 或不回归。
- E22.2：干扰物/未见物体探针，错误类型可解释；不要求立刻提升。
- E22.3：人为干扰只做评估，不直接训练（除非有真实恢复数据）。
- 回退：只把任务卡备注当评估探针，不做训练增广；避免过拟合公开备注。

**E. 风险**

- 实际测试变体与备注不同 → 备注只做「方向」，不做精确复制；用 held-out 验证。
- sim-to-real 不迁移（TabTabTab 实测 sim 数据在真机无增益）→ 优先真实数据 + 语言/位置/背景增广；不把 sim 当主训练源。
- 人为干扰数据难采集 → 用 C21 规则恢复 + 评估探针，不强行造数据。

### 3.6 C23 · FAAG 滤波感知动作生成（可选）

- Unitree 遥操作代码对命令做 4-tap 滑动平均（0.4/0.3/0.2/0.1）；policy 输出有 7–15Hz 抖动，被滤波器掩盖。
- 实现：训练/推理对动作 chunk 应用同一滤波器（或可微近似）；加高频惩罚；评估动作方向反转率与成功率。
- 通过线：动作更平滑、成功率不回归；否则只保留日志。
- 风险：过平滑接触动作；滤波器与评测端不一致；只作为诊断/后处理，不作为主押注。

## 4. 继承机制更新

| 机制 | v6 状态 | 说明 |
|---|---|---|
| C14 EPCH | **P0 组件** | 作为 C18 的进度头/门控；保留 E8 校准；不再单独主押注 |
| C15 CAAG | **P0 护栏** | 按 8 端口压测；per-port 状态隔离；动作防火墙；4h soak |
| C16 SBEI → **C16-U** | P1 运维 | 只做 uptime/latency/soak/重连；撤回电池能量模型与 tie-break |
| C17 MSO-RG → **C17-L** | P1 服务舰队 | 恰好 N 端口、8 路并发、健康/日志；撤回跨机分配/换电重分派 |
| C13 MiX-32 → **v3** | P0 数据 | 子任务平衡采样；5 改写；排除示例；sqrt 任务采样；169.28h 预算 |
| C1 动作头 | P0 基础 | 保留多时域 chunk；与 C19 的虚拟 chunk 解耦 |
| C3 verifier | P0 | 接收 C14 门控；C18 子任务置信度可作额外特征 |
| C4 边界监控 | P1 | 与 C21 合并接触失败检测；避免重复实现 |
| C5 ee 模式 | P1 | 仅 A8 验证后启用；默认 joint |
| C6 检索 | P1 | 不抢主线；C18 稳定后再评估 |
| C7 恢复对 | P1 | 为 C21 提供失败/恢复样本；无真实失败数据时先规则 |
| C8 评分步 prompt | **并入 C18** | 不再单独维护模板；任务卡编译统一入口 |
| C9/C10/C12 | P2 归档 | 外部数据/长期/低优先；本轮不投入 |

## 5. 架构（v6）

```text
language + 4 cameras
        |
        v
[TaskID: 冻结文本编码器 + 可选 CLIP] --低置信--> [整条指令回退]
        |
        v
[ScriptTable: 32 张任务卡 score_steps] -> current subtask prompt
        |
        v
[Single Policy: UnifoLM-VLA-0 / pi0.5 / FLUX] -> [PlanCache C19: 32-step plan, 16-step serve]
        |
        v
[ActionFirewall C15: schema/token/shape/range/boundary] -> port i (i=1..N)
        |
        v
[ProgressMonitor C14 + C21] -> advance / retry / skip -> next subtask prompt
        |
        v
[JSONL logs: task_id, step_id, prompt, latency, cache_hit, advance_reason, retry, fallback]
```

- 8 端口并行；每端口独立状态（plan cache、script state、monitor、previous chunk、pivot prior）。
- `reset(port)` 只清该端口；重连按当前 token 重新握手；不跨端口共享原始动作/视觉状态。
- 4h soak：模拟换电/断连 2–5min，检查端口重绑、token 重校验、内存/延迟恢复。

## 6. 实验计划 v6

| 编号 | 目标 | 方法 | 通过线 | 成本 |
|---|---|---|---|---|
| E0 | 协议/端口 mock | PV-A：10k episodes、8 端口、交错 reset、断连、pivot/token/语言 chaos | 0 ACTION REJECTED；0 串扰；恰好 N 端口 | CPU 1–2 天 |
| E1 | 动作头 pilot | 6 任务；多时域 vs 单 horizon；T_a/λ_h | 成功率/步骤分不回归；延迟可控 | 1–2 GPU 数天 |
| E2 | verifier | PV-B 离线排序；AUC/校准 | AUC ≥0.7；高置信跳过不降分 | 1 GPU 1–2 天 |
| E3 | 边界/接触 | 成功/失败演示回放；FPR/AUC | FPR <10%；边界误差可接受 | CPU/GPU 1 天 |
| E5 | 8 端口 4h soak | mock 8 路、重连、热/内存 | 无 OOM/崩溃；P99 在预算内；重连 <30s | CPU 1 天 |
| E8 | C14 校准 | 5–8 pilot 自动分段 + 人工抽检 | 相位/advance 校准；误推进 <10% | 1 GPU 数小时 |
| E18 | C18 主实验 | 任务卡编译、分类器、子任务 prompt 对照 | 分类 >95%；子任务 ≥ 整条 +5pp（≥2/5 任务） | 1–2 GPU + debug |
| E19 | C19 虚拟分块 | mock 30Hz；T_v=8/16 vs 32；扰动注入 | P99 达标；cache hit >50%；恢复不劣 | CPU + debug |
| E20 | C20 改写训练 | held-out 改写/物体词汇/wrong-instruction | 下降 <10pp；canonical 不回归 | 1–2 GPU |
| E21 | C21 抓取监测 | 成功回放误报；诱导失败重试 | 误报 <5%；重试成功 ≥30% | CPU + debug |
| E22 | C22 定向增广 | 位置/背景/干扰物/未见物体探针 | 位置/背景 +5pp 或不回归 | CPU/GPU |
| E23 | C23 滤波 | 4-tap 滤波消融 | 平滑提升；成功率不回归 | CPU |
| E24 | 测量协议 | 配对场景、bootstrap CI、最小可检测效应 | 10 runs 下不追 <10pp；100 eps 分辨 ~12pp | CPU |
| E25 | WAM vs VLA | 3–4 任务 pilot：UnifoLM-VLA-0 vs FLUX/UnifoLM-WLA-1.0 | 按 progress/GPU-hour/延迟选主策略 | 1–2 GPU 数天 |

**执行顺序**：E0/E5 → E18.1/E18.2 → E19 → E18.3/E18.4 → E21 → E20/E22 → E25 → E1/E2/E3 补强。任何一项未过线，不进入下一阶段。

## 7. 资源与时间表 v6（6 周，按实际 slot 调整）

| 周 | 工作 | 产出 |
|---|---|---|
| W1 | 32 任务卡抓取/解析；Syringe slug；邮件合规/外部数据/N/换电；E0 mock | TaskScript 表 v0；合规答复；8 端口 mock |
| W2 | C15/C17-L 8 端口隔离/4h soak；C13 v3 数据索引；E5 | 服务合同；数据采样器；soak 报告 |
| W3 | C18 分段/分类器/子任务 prompt 训练；E18.1/E18.2 | 分类器 >95%；pilot 脚本 |
| W4 | C19 PlanCache；C21 规则监测；E19/E21 | 虚拟分块；抓取监测；mock 报告 |
| W5 | C18 pilot debug；C20 改写池；C22 探针；E18.3/E18.4/E20/E22 | debug 矩阵；改写/增广报告 |
| W6 | 冻结配置；T-1 网络测试；scored；matrix review；v7 | 提交与复盘 |

**算力预算（自备）**：
- 训练：1–2 台 8×H100 数天（LoRA/部分微调）；若预算不足，先 4×H100 + 6 任务 pilot。
- 推理：8 端口 × 1–2 张 H20（policy）+ 1–2 张（脚本/监测/分类器）；目标 ≤10–18 张 H20。TabTabTab 的 24 张 H20 是上限参照，不是最低要求。
- 部署：中国区云（阿里云/同等）降低 RTT；8 端口 + 健康检查；4h soak。
- 成本参照：TabTabTab 128k steps/21 天/8×H100 约 $6,700；本方案用 LoRA/更少步数，目标显著低于该值。

## 8. 风险登记 v6

| 风险 | 概率 | 影响 | 缓解 | 回退 |
|---|---|---|---|---|
| C18 步骤误推进 | 高 | 高 | 保守阈值、超时、人工抽检、只启用 pilot | 整条指令 |
| `score_steps` 非时序 | 中 | 中 | `ordering=set`；待办集合 | 粗阶段/整条指令 |
| 任务 ID 分类错 | 中 | 高 | 文本+视觉、置信度、模糊匹配 | 整条指令 |
| C19 计划过期 | 中 | 中 | 观测突变失效、最大年龄 | T_v=T_p |
| C21 误报 | 中 | 中 | 连续帧、接触阶段、保守阈值 | 只记录 |
| C20 过增广 | 中 | 中 | 官方 5 条为核心；负样本 ≤10% | 只用官方 5 条 |
| C22 过拟合备注 | 中 | 低 | 只做方向；held-out；只评估 | 不做训练增广 |
| 8 端口状态串扰 | 低 | 高 | per-port 状态、锁/进程隔离、chaos | 逐端口独立 |
| 4h 热/内存/重连 | 中 | 高 | soak、监控、重连 runbook | 重启/降载 |
| 相机不匹配 | 中 | 高 | 真实数据、相机增广、debug 校验 | 不改相机假设 |
| sim-to-real 不迁移 | 高 | 中 | 真实数据为主；sim 只做增广 | 不用 sim 主训练 |
| 10 runs 噪声 | 高 | 中 | 配对场景、CI、最小可检测效应 | 不追小差异 |
| 合规（多模型） | 中 | 高 | 单策略；规则脚本；邮件确认 | 字符串匹配/纯规则 |
| 延迟超预算 | 中 | 高 | C19 缓存、批处理、8 端口压测 | 降 T_v/减候选 |

## 9. 来源清单（检索日期 2026-12-20）

**官方/赛事**
- `https://unibot.unitree.com/challenges.html`：32 tasks / 32000 episodes / 169 hours。
- `https://unibot.unitree.com/leaderboard.html`：Coming Soon（占位）。
- `https://unibot.unitree.com/leaderboard_data.json`：`generated_from: gen_leaderboard.py`；占位数据。
- `https://unibot.unitree.com/api/schedule/week`：scored 14:30–18:00 210min；unscored 11:00–12:00、20:00–21:00 各 60min；capacity=1。
- `https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json`；`.../color_arrangement/info.json`；`.../organize_tools/info.json`：score_steps/generalization。
- `https://github.com/unitreerobotics/unibot_submission`：README + `example/example_env.py`（4 相机/双臂/EE/夹爪/lower_body/language；joint/ee 动作；chunk/token）。
- Feishu 英文手册：`https://r.jina.ai/https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh`（10 runs、5 类 ×2、排名、单模型、远程 API、自部署）。
- 飞书任务描述 wiki：`https://scnhkkqlu12w.feishu.cn/wiki/XoHWwZq3Hi4yVlkX22ucWrmunOg`（表格，需登录/CAPTCHA，未完整读取）。

**真实报告/数据**
- TabTabTab：`https://tabtabtab.ai/blog/unibot-challenge`（2026-12-18；31.6%/52.1；8 G1/4h；10×180s；FLUX+Qwen；24 H20；4-tap 滤波；17% 翻转；训练配方）。
- HF 数据集集合：`https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset`（32 套；R4 审计 33,276 episodes/18.28M frames/169.28h）。
- UnifoLM-VLA-0：`https://unigen-x.github.io/unifolm-vla.github.io`；`https://github.com/unitreerobotics/unifolm-vla`（Qwen2.5-VL-7B；340h；12 类任务单策略；LIBERO 98.7）。
- UnifoLM-WLA-1.0：Unitree 开源页/项目页（R4 检索来源：unitree.com/cn/mobile/opensource、physicalfleet、aigc.news；6B；2,500h；64 任务；待本轮确认权重/具体 URL 与接口）。

**文献**
- LIBERO-Para：`https://aclanthology.org/2026.emnlp-main.101.pdf`；arXiv 2603.28301（22–52pp；物体词汇主因；80–96% 规划级；PRIDE）。
- `Paraphrase Consensus Is Not Self-Consistency`：`https://arxiv.org/abs/2610.19438`（OpenVLA -38 分；LoRA 后 +2.0；test-time 共识无效）。
- GSR：`https://arxiv.org/abs/2608.02497`（重初始化动作专家 + 独立任务语义；LIBERO-Para +44.6%；π0.5 PRIDE 70.4）。
- `When Does Language Matter?`：`https://aclanthology.org/2026.acl-long.2066/`；arXiv 2606.11906（多语言 30–50% 下降；逐步语言敏感）。
- `Bring the Apple, Not the Sofa`：EACL SRW 2026（人类改写 -20%；无关上下文 -50%；ACL Anthology，具体 URL 待补）。
- `Robust Skills, Brittle Grounding`：`https://arxiv.org/abs/2602.24143`（held-out 物体-位置配对 44%→0%）。
- IndustrialVLA-Bench：`https://arxiv.org/abs/2609.25562`（UnifoLM-VLA-0 改述 -15.67pp；π0.5 -25.19pp）。

**说明**：官方榜单仍为占位；TabTabTab 数字为自报；任务卡只验证 3/32；Syringe slug 未取得；所有未确认项在 §1.7 列出。

## 10. 下轮迭代计划（v7 输入）

1. 抓取 32/32 任务卡，补 Syringe 等缺失 slug；建立 `TaskScript` 全表；人工抽检 8 个 pilot。
2. 邮件确认：单一模型合规边界（脚本/分类器/编排器）、外部数据/预训练权重、N/端口顺序/换电 token、提交次数/截止时间、180s 超时/聚合公式、unscored viewer。
3. E18.1/E18.2：32×5 改写分类器；5–8 pilot 分段；若分类 <95% 或分段 <80%，先修数据/规则，不训练策略。
4. E19 mock：8 端口/30Hz/4h；T_v=8/16；扰动注入；确定 P99 预算。
5. E21 校准：成功演示误报率；Syringe/HangCup 接触阶段；重试预算。
6. E25：3–4 任务 pilot 比较 UnifoLM-VLA-0 vs FLUX/UnifoLM-WLA-1.0；按 progress/GPU-hour/延迟决定主策略；若 WAM 明显更优，C18 仍适用（子任务 prompt 条件化）。
7. 根据 debug/矩阵结果更新 v7：保留有效机制，剪除无信号项，冻结提交配置。

## 11. 一句话押注 + 当前方案最大风险

**押注 C18 SCRIPTS：把官方 32 张任务卡的 `score_steps` 编译成共享子任务脚本，用规范子任务 prompt 条件化单一策略，用轻量进度头推进脚本；C19 虚拟分块把重规划压到 0.5s 级，C21 本体感知抓取监测兜住接触失败。**

**当前方案最大风险**：`score_steps` 不严格时序、步骤完成检测不可靠；脚本误推进会锁死错误子任务，反而低于整条指令基线。首版只对 5–8 个步骤清晰的 pilot 任务启用脚本，其余回退整条指令；所有推进带超时/重试/回退，未过 debug 矩阵不进 scored。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 10. 灵感链：指令泛化 × 研究空白 × 具身智能（新循环 · 第 1 轮 / 继承 R4 v4，产出 v6）

> 时间：2026-12-20。本轮灵感词：**指令泛化 / 研究空白 / 具身智能**。继承 R4 v4 的 C0–C16、MiX-32、PV 三层原型栈与剪除纪律，并吸收上一版 v5 的 C17/C16 教训：根据本轮新证据对 C17/C16 做**降级与纠错**，新增 C18–C22。检索方式：官网与 JSON 用 webfetch（curl 被 WAF 567 拦截）；飞书英文手册用 r.jina.ai 读取；任务卡用 `tasks_v2/<slug>/info.json`；真实参赛报告用 TabTabTab（2026-12-18）；文献用 ACL Anthology / arXiv。

## 10.0 本轮三个核心判断（先纠错）

1. **官方榜单仍是占位，但公开真实锚点出现了。** 2026-12-20 实测 `leaderboard.html` 仍是「即将发布 Coming Soon」；`leaderboard_data.json` 的 `generated_from` 为 `gen_leaderboard.py`，8 个模型名和 20.5%–29.7% 是占位随机数，不能作为竞品/难度证据。与此同时，TabTabTab 在 2026-12-18 发布了真实参赛报告：31.6% overall success、52.1 average task progress，8 台 G1 并行约 4h，2026-10-23 杭州。这个数字是自报的、非官方，但它是目前唯一可复核的公开真实锚点；「榜首不到 30%」只能说与 31.6% 大致同量级，不能精确引用。
2. **32 任务下，瓶颈从「动作头」转向「语言→子任务接口」。** TabTabTab 的对照实验：32 任务时 whole-task prompt 0.19 progress、0/100 success；subtask prompt 0.76 progress、31/100 success；10 任务时 whole-task 反而更好（0.76 vs 0.60）。这说明任务一多，整条指令承载了太多语义，策略需要在「当前该做哪一步」上得到更短的提示。学术侧同向：LIBERO-Para 报告改述导致 22–52pp 下降，物体级词汇变化是主因，80–96% 失败是规划级轨迹发散；`Paraphrase Consensus Is Not Self-Consistency` 报告 OpenVLA 改述后 -38 分；`Robust Skills, Brittle Grounding` 报告 held-out 物体-位置配对下指令条件成功率从 44% 掉到 0%。这不是「再训大模型」能自动解决的，而是接口、监督与评测共同造成的结构性缺口。
3. **参赛方不控制任务分配与换电，C17/C16 必须纠错。** 官方手册明确：参赛方只暴露远程 API，评测方拥有机器人、任务顺序与时段；参赛方不执行模型代码、不获得算力。因此 C17 的「跨机任务分配、换电重分派、负载均衡」不是参赛方能实现的；C16 的「机器人电池 2h vs 3.5h」也不是参赛方服务的能量约束（服务跑在云端 GPU）。正确的多机问题是：**恰好 N 个端口、每端口状态隔离、8 路并发、4h 稳定、P99 延迟可控、重连可恢复**。C17 降级为 C17-L（N 端口服务舰队），C16 降级为 C16-U（uptime/latency/soak）；跨机任务分配与电池重分派撤回。

## 10.1 我本轮做了什么（检索路径）

- **官网**：`challenges.html`（32 tasks / 32000 episodes / 169 hours）、`leaderboard.html`（Coming Soon）、`leaderboard_data.json`（占位）、`/api/schedule/week`（scored 14:30–18:00 210min；unscored 11:00–12:00、20:00–21:00 各 60min；capacity=1）。
- **规则**：飞书英文手册 `ZNHIdaGx0oPOlBxNVxkcswqqnnh` 经 r.jina.ai 读取；确认 10 runs/task、5 类泛化 ×2、按平均成功率排名、同分看步骤分、再同分看提交时间；单一模型、远程 API、自部署、不提供算力；单任务测试通道不计分。
- **任务卡**：`tasks_v2/hang_the_cup/info.json`、`color_arrangement/info.json`、`organize_tools/info.json`；确认 `score_steps` 与 `generalization` 字段。Syringe slug 未找到（`syringe_water_transfer` 404），待补。
- **接口**：GitHub `unitreerobotics/unibot_submission` 的 `example/example_env.py`；4 相机 480×640×3、双臂 7D、EE 6D、夹爪 1D、lower_body 15D、language str；joint/ee 两套动作；`action_chunk_size` 握手固定；`meta.token`。
- **数据**：HF `unitreerobotics/unibot-v1-challenge-dataset` 32 套；R4 已审计 33,276 episodes / 18,282,246 frames / 169.28h / 549.4 frames/ep；每任务 5 条同义改写（`@` 连接）；HangCup 示例 0052/0057/0073/0125/0173 在训练集内，holdout 必须排除。
- **真实报告**：TabTabTab（2026-12-18），8 机器人/4h/10×180s/5 类泛化；FLUX 3 Action + Qwen3.5-9B LoRA orchestrator；24 H20 GPU；policy 调用约 1s；orchestrator 93.7% next-step、完成检测 17%→90%；32→16 step 缓存技巧；4-tap 滤波 0.4/0.3/0.2/0.1；17% 场景翻转；100 episodes 才能分辨约 12pp；128k steps/21 天/8×H100/$6,700；81k checkpoint；sqrt 采样；sim 数据在真机不迁移；相机不匹配几乎不可用。
- **文献**：LIBERO-Para（EMNLP 2026）、`Paraphrase Consensus Is Not Self-Consistency`（arXiv 2610.19438）、GSR（arXiv 2608.02497）、`When Does Language Matter?`（ACL 2026）、`Bring the Apple, Not the Sofa`（EACL SRW 2026）、`Robust Skills, Brittle Grounding`（arXiv 2602.24143）、IndustrialVLA-Bench（arXiv 2609.25562）。
- **开源参照**：UnifoLM-VLA-0（Qwen2.5-VL-7B，340h 真机，12 类任务单策略）、UnifoLM-WLA-1.0（6B，2,500h，64 任务；官方 WAM 候选，需确认权重/接口）。

## 10.2 评测协议重构（把「10 runs」落成可设计的东西）

- 每任务 10 次独立执行；5 类泛化各出现 2 次：物体位置、干扰物、背景、未见物体、人为干扰。
- 排名：32 任务平均成功率 → 同分看平均步骤分 → 再同分看提交时间。
- 真实执行：8 台 G1 并行，约 4h；每次 180s；32×10=320 次执行；这是 TabTabTab 的自报，不是官方数字，但和官方 10 runs/5 类 ×2 一致。
- 设计含义：
  - 单次失败不要紧，**步骤分**决定同分排序；策略要「能做多少做多少」，不要因为一步失败就停。
  - 人为干扰是 2/10，且最难；恢复/重试机制的价值高于再训一个更大的模型。
  - 10 次/任务的噪声很大；内部实验必须配对场景 + 置信区间，不能追 <10pp 的差异。
  - 8 路并发、4h、每 0.5–1s 一次调用：服务层必须按 8 端口设计，而不是 N=3 的示例。

## 10.3 任务卡是免费的结构化先验

- 任务卡 `info.json` 同时给出 `score_steps`（官方评分步）与 `generalization`（测试条件备注）。这等于官方把「任务分解 + 测试扰动」写在了公开 JSON 里。
- 已验证 3 例：
  - HangCup T01 Easy：grab cup handle 50 / hang on marked spot 50；unseen_object_3 缺红杯和塑料架；human_1 杯子向后；human_4 杯子向右；示例 0052/0057/0073/0125/0173。
  - ColorArrangement T06 Easy：3 步 30/30/40；unseen_object_3 只有塑料块；human_1 绿块向右；human_4 红块向前。
  - OrganizeTools T15 Medium：4 步 25×4；human_1 钳子向左；human_4 螺丝刀向右。
- 研究空白：大多数参赛者把任务卡只当「任务名/难度」，没有把 `score_steps` 编译成策略条件，也没有把 `generalization` 备注变成定向增广。C18/C22 就是吃这个先验。
- 风险：`score_steps` 不一定是严格时序（ColorArrangement 是物体级步骤，顺序可换）；脚本必须是「待办集合 + 可选顺序」，不是硬编码队列。

## 10.4 新假设：语言→子任务接口是 32 任务的第一瓶颈

**假设 H1**：在 32 任务、单一策略、10×180s 的设置下，把整条任务指令替换为「当前评分步的规范子任务 prompt」，并让策略在子任务间切换，能显著提高步骤分与成功率；其收益大于再训一个更大的 VLA。

**证据**：
- TabTabTab 32 任务 whole 0/100 vs subtask 31/100；10 任务 whole 0.76 vs 0.60（说明收益来自任务数/语义负载，不是子任务本身魔法）。
- LIBERO-Para 的失败主要是规划级（80–96%），物体级词汇变化是主因；改述不是简单的语言噪声。
- GSR 说明「独立任务语义 + 视觉重绑定」有效（LIBERO-Para 最高 +44.6%，π0.5 GSR PRIDE 70.4）。
- IndustrialVLA-Bench 报告 UnifoLM-VLA-0 改述下降 15.67pp、π0.5 下降 25.19pp；连强模型也不稳。

**机制**：C18 SCRIPTS = 任务卡编译 + 指令分类 + 子任务 prompt + 轻量进度头 + 超时/重试；C19 CHUNK-V = 虚拟分块/重规划节奏；C20 PIT = 改写不变训练；C21 PGM = 本体感知抓取监测；C22 TCGA = 任务卡定向增广。

**可证伪**：
- 如果 C18 在 5–8 个 pilot 任务上不能比整条指令基线高 ≥5pp（或步骤分高 ≥5），则 H1 不成立，回退整条指令 + C19/C21。
- 如果 C18 只在 pilot 上有效、32 任务上无效，则说明收益来自任务数，需要 C20/C22 补泛化，或改用「整条指令 + 轻量进度头」。
- 如果 C18 的步骤完成检测误判率 >15%，则脚本推进不可靠，先只做「整条指令 + 子任务提示作为辅助输入」，不做硬切换。

## 10.5 分诊：主押注与护栏（v6）

| 项 | 定位 | 理由 |
|---|---|---|
| **C18 SCRIPTS** | **P0 主押注** | 直接吃官方 score_steps；有 32 任务 whole/subtask 的真实对照；低成本、可证伪 |
| **C19 CHUNK-V** | **P0 工程倍增器** | 不改模型；把重规划节奏压到 0.5s 级；提升人为干扰反应；TabTabTab 已验证 32→16 缓存 |
| **C20 PIT** | **P1 训练配方** | 改写鲁棒性是 2/10 条件；文献强支持；与 C18 互补 |
| **C21 PGM** | **P1 安全网** | 抓取失败/滑移/卡死是步骤分杀手；规则版零训练；与 C18 重试联动 |
| **C22 TCGA** | **P1/P2 增广** | 任务卡 generalization 是免费先验；但可能过拟合备注，先做评估探针 |
| **C14 EPCH** | **P0 组件** | 降为 C18 的进度头/门控；不再单独主押注 |
| **C15 CAAG** | **P0 硬护栏** | 零接口错、N 端口隔离、动作防火墙；先于任何提交 |
| **C16-U** | **P1 运维** | 4h soak/延迟/重连；撤回电池能量 tie-break |
| **C17-L** | **P1 服务舰队** | 恰好 N 端口、8 路并发、状态隔离；撤回跨机任务分配/换电重分派 |
| C13 MiX-32 v3 | P0 数据 | 子任务平衡采样 + 5 改写 + 排除示例；相位标签由 C18 反哺 |
| C0/C1/C2/C3/C4/C8 | 继承 P0/P1 | C1 动作头；C3 verifier；C4 边界；C8 与 C18 合并为任务卡编译 |
| C5/C6/C7 | 继承 P1 | ee 模式需 A8 验证；检索/恢复对不抢主线 |
| C9/C10/C12 | P2 归档 | 外部数据/长期项/低优先；本轮不投入 |
| 旧「跨机任务分配/换电重分派/电池能量」 | **撤回/降级** | 参赛方不控制调度与电池；官方手册明确远程 API/自部署 |
| 旧「固定 N=4/3.5h」 | **削除** | 真实 8 机器人/4h；N 运行时读取；按 8 端口压测 |

## 10.6 最大风险与验证顺序

**最大风险**：C18 的脚本推进错误——`score_steps` 不严格时序、步骤完成检测不可靠；一旦误判，策略会被锁在错误子任务上，反而低于整条指令基线。C21 的误报也可能打断成功抓取。

**顺序纪律**：
1. **C15/C17-L/PV-A'**：0 ACTION REJECTED、0 串扰、恰好 N 端口、8 路并发、4h soak；这是提交门槛。
2. **C18 离线**：32 任务卡解析 → 5–8 个 pilot 的自动分段/人工抽检 → 指令分类 32×5 改写 >95% → 子任务 prompt 训练/推理对照；无 ≥5pp 增益则回退。
3. **C19**：mock 30Hz + 人为扰动注入；T_v=8/16 vs 32；P99/连续性/恢复时间；无回归才上线。
4. **C21**：成功演示上的误报率 <5%；debug 上抓取失败重试；与 C18 超时联动。
5. **C20/C22**：先离线/held-out 改写与扰动，后 debug；不通过不上 scored。
6. 所有机制只在 PV-C' debug/矩阵有正信号后进 scored；任何回归回滚整条指令基线。

## 10.7 下轮待核实问题

1. 官方 32 任务完整 `generalization` 字段与 condition 列表；Syringe 等缺失 slug；结果查看器的 task×condition 维度。
2. N 的公告方式、端口绑定顺序、换电后 token/重连语义；4h 内是否换电。
3. 单一模型的合规边界：规则文本禁止「按任务混用多模型」；规则/脚本/文本分类器是否算第二模型？需邮件确认；C18 优先用规则/冻结文本编码器，避免按任务切换策略权重。
4. 外部数据/预训练模型/开源权重是否允许；提交次数/截止时间；unscored 是否开放结果 viewer。
5. 180s 单次超时、总分聚合公式、失败后是否继续下一步；10 runs 的具体 condition 组合是否公开。
6. 官方是否提供 baseline（UnifoLM-VLA-0/WLA-1.0）与推理接口；能否复用其权重。

## 10.8 一句话押注

**押注 C18 SCRIPTS：把官方 32 张任务卡的 `score_steps` 编译成共享子任务脚本，用规范子任务 prompt 条件化单一策略，用轻量进度头推进脚本；C19 虚拟分块把重规划压到 0.5s 级，C21 本体感知抓取监测兜住接触失败。**

**最大风险：`score_steps` 不严格时序、步骤完成检测不可靠；脚本误推进会锁死错误子任务。首版只对 5–8 个步骤清晰的 pilot 任务启用脚本，其余回退整条指令；所有推进带超时/重试/回退，未过 debug 矩阵不进 scored。**
<!-- IDEA:END -->
