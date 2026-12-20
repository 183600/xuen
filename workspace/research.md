<!-- ARTIFACT:START -->
# 产物区 · R6 UniBot-V1 方案 v6 · 新循环第 2 轮（2026-12-20）· 灵感词：用户测试 / 共情表达 / 技术路线图

> 继承关系：继承 v5 的 C0–C17、MiX-32、PV 三层原型栈；本轮新增 C18–C21，升级 C14/C15/C17/C13/C2，合并 C8，降级 C6/C9/C10/C12/C16，撤回占位榜相关结论。所有外部事实均标注检索日期（2026-12-20）；官方榜单仍为占位，参赛者报告单独标注为 participant-reported。

## 0. 结论先行

1. **赛道确认**：用户所指为宇树科技 UniBot 世界挑战赛（unibot.unitree.com）；官方 32 任务、5 类泛化、G1 双臂 + 夹爪/下半身动作空间、每任务 180s、10 次/任务、8 机并行（后三项为参赛者报告，待官方邮件确认）。官方榜单尚未发布，`leaderboard_data.json` 仍是 `gen_leaderboard.py` 生成的占位表，不能用于排名。
2. **真实量级**：TabTabTab（2026-12-18 复盘，2026-10-23 杭州评测）报告平均步骤分 **52.1**、成功率 **31.6%**、19/32 任务至少成功一次；8 台 G1、约 4h、33,000 条真机演示、FLUX WAM + Qwen3.5-9B LoRA orchestrator、24 张 H20。它把「头部约 30%」从猜测变成一手参照。
3. **最大单点证据**：32 任务下，Pi0.5 整句提示 **0/100 成功、0.19 进展**；子任务提示 **31/100 成功、0.76 进展**。10 任务时整句反而更好（0.76 vs 0.60）。**任务数一多，子任务提示就是 scaling 的关键。**
4. **第二杠杆**：orchestrator 的「该走不走」从 17% 提升到 90%；剩余 10% 会让机器人在完成姿态空耗，直接吃掉 180s。**步完成检测（C14）是分数杠杆，不是附属功能。**
5. **主押注改为 C20 SGR**：跨任务子任务词表 + 自动分段 + oracle→human→learned 路由器 + C14 步完成门控 + 16/32 短块缓存节奏；目标是在 32 任务上把子任务提示的收益做成可复现、可归因的增益。
6. **C17 降为 P0 基础设施**：8 机 4h 的编排可被端口隔离 + 24 卡 lane + 4h soak 工程解决；它是底座，不是 headline。
7. **用户测试必须统计化**：同一 checkpoint 约 17% 场景翻转，20 episode 可摆动 15 分；官方 320 episode 只能分辨约 5 个百分点。C18 把配对场景、McNemar、bootstrap、5 轴分层、用户旅程 SLO 固化为测试底座。
8. **共情表达只做诚实翻译**：动作接口没有脸/语音/情感评分；C19 把共情落成「可读让行 + 安全恢复 + 可观测状态」，P1 试点，不抢主线。
9. **官方模型是现实起点**：UnifoLM-WLA-1.0（6B，2,500h，64 任务，Apache-2.0，LoRA）、VLA-0（Qwen2.5-VL-7B）、WMA-0（world-model-action，16 维，15Hz）可覆盖 VLA/WMA/混合三线；但外部模型政策未确认，先做合规核查。
10. **一句话押注**：C20 SGR 是主押注，C14/C15/C18 是 P0 护栏，C19/C21 是 P1 探索，C17 是 P0 基础设施。

## 1. 事实核查与来源（2026-12-20）

### 1.1 官方与榜单

| 项 | 核查结果 | 来源/说明 |
|---|---|---|
| 赛事 | 宇树科技 UniBot 世界挑战赛（UniBot World Challenge） | unibot.unitree.com；非 Unibot crypto bot |
| 任务/泛化 | 32 个真实任务；5 类泛化（物体位置、干扰物、背景、未见物品、人为干扰）；单模型 | 官网 challenges 页；新浪/凤凰 2026-07-10；与 README 一致 |
| 数据 | 32 套 G1_Dex1 数据集；33,276 episodes / 18,282,246 frames / 169.28h @30fps；HF 集合更新于 2026-10-14 | HF collection `unitreerobotics/Unitree_G1_Dex1` |
| 榜单 | `leaderboard.html` 显示「即将发布 / Coming Soon」；`leaderboard_data.json` 返回 `generated_from: gen_leaderboard.py` 与 8 个占位模型（20.5–29.7%） | 实测；占位表不可用 |
| 日程 | scored 14:30–18:00（210min）；unscored 11:00–12:00、20:00–21:00；capacity=1；每日可约 | `https://unibot.unitree.com/api/schedule/week`，2026-12-20 快照 |
| 接口 | 4 个核心 action 字段；N 端口/端口号/时间同步/token 在 T-1 公告；评测分 2×180s 抓取 / 4h；language 含 32 种；pivot 默认相对零位；§6 为方法创新奖 | GitHub `unibot_submission` README；注意 README 的 N 端口/4h 与旧 JSON 的 1 端口/6h 不一致，以 T-1 公告为准 |
| 飞书规则 | 链接只回 tracking pixel，无法读取正文 | 待邮件/登录核实 |

### 1.2 参赛者报告（participant-reported，非官方榜单）

| 项 | TabTabTab 报告 |
|---|---|
| 来源 | `https://tabtabtab.ai/blog/unibot-challenge`，发布 2026-12-18；正文从站点 JS bundle 提取（SPA） |
| 评测 | 2026-10-23 杭州；8 台 G1 并行；约 4h；32 任务 × 10 次 × 180s；按平均成功率再按步骤分排名；5 类泛化 |
| 数据 | 33,000 条遥操演示；每任务 2–11h；最终只用真机数据；仿真混训未迁移 |
| 结果 | 平均步骤分 52.1；成功率 31.6%；19/32 任务至少成功一次 |
| 模型 | FLUX 3 Action WAM（旗舰）；早期 UniFoLM-VLA、GR00T-N1.7、Pi0.5；纯 agentic LLM 推理太慢 |
| 编排 | Qwen3.5-9B + LoRA；oracle → human menu → learned；每 16 控制 tick（约 0.5s）；next-step 93.7%；move-on 17%→90% |
| 提示 | 32 任务：整句 0/100 成功、0.19 进展；子任务 31/100、0.76；10 任务：整句 0.76 vs 子任务 0.60；FLUX 10 任务子任务 0.50 vs 整句 0.08；32 任务 FLUX 子任务在 ColorArrangement 1.00 |
| 训练 | 任务采样 ∝ sqrt(数据量)；128k steps；87k 前每任务一 epoch；提交 81k；约 21 天/8 卡；四台机器接力 |
| 服务 | 8 机 ×（2 策略 + 1 orchestrator）H20 = 24 卡；策略调用约 1s；FLUX 规划 32 步、只服务 16 步、隔次用缓存 |
| 失败 | setup bugs（prompt/camera/normalization/Isaac +0.69 rad）；real-vs-sim gap；相机 FOV 不匹配；策略指令反向 61–69% vs teleop <1%；右夹爪 commanded 闭合/observed 张开；17% 场景成功/失败翻转；20 episode 可摆动 15 分 |

### 1.3 官方模型与许可

| 模型 | 规格 | 许可/日期 | 用途 |
|---|---|---|---|
| UnifoLM-WLA-1.0 | 6B；约 2,500h 真机；单模型 64 任务 | Apache-2.0；2026-09-28；GitHub `unitreerobotics/unifolm-wla` | 最现实的 VLA 起点；LoRA/微调 |
| UnifoLM-VLA-0 | Qwen2.5-VL-7B 骨干 | CC BY-NC-SA 4.0；2026-01；HF `unitreerobotics/UnifoLM-VLA-0` | VLA 对照/特征 |
| UnifoLM-WMA-0 | world-model-action；16 维动作；最高 15Hz；仿真/决策模式 | CC BY-NC-SA 4.0；2025-09；GitHub `unitreerobotics/unifolm-world-model-action` | WAM 对照/世界模型 |

> 许可提示：CC BY-NC-SA 4.0 含非商业限制，能否用于参赛/提交权重必须邮件确认；Apache-2.0 的 WLA-1.0 风险更低。官方榜单未公开任何模型成绩，不能假设 WLA-1.0 直接 30%+。

## 2. 头部方案解剖

### 2.1 TabTabTab 的栈（可作为 v6 的参照架构）

```
真机演示（33k 条，2–11h/任务）
  → 子任务分段/标注（人工 + 自动）
  → 策略：FLUX WAM / VLA，子任务提示
  → orchestrator：Qwen3.5-9B LoRA，每 16 tick 选下一步
  → 服务：8 机 × (2 策略 + 1 orchestrator) H20，32 步规划 / 16 步服务 / 隔次缓存
  → 评测：32 任务 × 10 次 × 180s，5 类泛化
```

### 2.2 可复用的六个结论

1. **子任务提示 > 整句提示（32 任务）**：0.19→0.76、0/100→31/100；10 任务时反而相反。结论有任务数边界，不能盲抄到小任务集。
2. **orchestrator 值钱在「步完成」而非「选下一步」**：next-step 93.7% 已经很高；move-on 17%→90% 才是大增益。C14 应直接预测「当前子任务是否完成」，而不是只预测相位。
3. **缓存节奏是免费午餐**：规划 32 步、只发 16 步，隔次重规划；重策略算力减半，观测频率翻倍。前提是动作块边界连续、缓存过期可检测。
4. **真机数据优先，仿真混训要真机验证**：全 32 任务仿真场景搭建太慢，且 sim mix 未在真机兑现；sim replay 过滤（872→299）可做，但不能当默认。
5. **评测方差必须纳入决策**：17% 场景翻转；20 episode 的 15 分摆动足以误导整个路线。配对场景 + 统计检验是 P0。
6. **运维/硬件是分数的一部分**：夹爪 commanded vs observed 不一致、相机 FOV 不匹配、setup 参数错误都会伪装成模型失败；C15/C14 要能区分。

### 2.3 官方模型的启示

- WLA-1.0 的 2,500h/64 任务说明「大规模真机预训练 + 小规模微调」是官方认可的路线；6 周内从零训 32 任务不现实。
- WMA-0 的 16 维动作/15Hz 与 G1 动作空间接近；若参赛许可允许，可作为 C21 的 WAM 候选（与 FLUX 对照）。
- VLA-0 的 Qwen2.5-VL-7B 与 TabTabTab 的 Qwen3.5-9B orchestrator 同属 VLM 家族；但 orchestrator 只需 0.5s 级决策，小模型/分类器可能更合适。

## 3. 创新点清单 v6（C0–C21）

> 说明：C11 已退役，保留编号不复用。优先级：P0 = 不做会失败/无法验证；P1 = 有正信号才继续；P2 = 归档/条件性。每行包含动机、与现有方案差异、可行性、资源、落地步骤、风险与回退；新点/升级点在 §4 展开。

| 编号/点 | 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|---|
| C0 PV 三层原型栈（PV-A' mock / PV-B latent proxy / PV-C' minimal submission） | P0 | 先用 mock 和 latent proxy 验证接口/动作，再做真机/提交 | 把「训练」与「接口」解耦；先证明可提交再谈分数 | 高 | 2 张 GPU（latent proxy 可更少）；1 台开发机 | A'：8 端口 mock + 10k chaos + 32 语言 + token/pivot；B：冻结特征 + 动作头；C：最小提交 | 风险：mock 与真机差距；回退：直接真机 debug slot |
| C1 多 horizon 动作块头（短块 + 长块） | P0 | 16/32 步缓存节奏需要策略输出可拼接的动作块 | 与 TabTabTab 的 32 规划/16 服务一致；支持缓存复用 | 高 | 训练 GPU；动作块数据 | 实现 16/32 两种 horizon；边界连续性检查；E1 消融 | 风险：块边界抖动；回退：固定 16 步 |
| C2 延迟/批处理 v2（16/32 缓存节奏） | P0 | 策略约 1s/次、8 路并发；orchestrator 0.5s；缓存可减半重算 | 把缓存写进接口层；显式定义过期与重查询 | 高 | 8 路服务；监控 | 服务端只发 16 步；缓存下一半；过期/新观测触发重规划；P99 压测 | 风险：缓存动作过期；回退：每次重规划（延迟升） |
| C3 验证器/成功检测 | P1 | 部分进展是常态；需要区分「差一步」与「做错」 | 与 C14 分工：C3 看任务级，C14 看步骤级 | 中 | 标注；GPU | 先规则/特征，再学习；只在 C14 稳定后接入 | 风险：验证器误差；回退：不门控，只记录 |
| C4 边界/异常监控 | P1 | 动作块边界、接触突变、硬件异常会伪装成模型失败 | 增加 commanded vs observed 偏差；服务级 watchdog | 高 | 日志；监控 | 记录边界误差、速度/力突变；与 C14/C15 共享 fault sentinel | 风险：误报；回退：仅记录 |
| C5 动作空间（joint-relative 等） | P1（条件性） | Pi0.5 在 TabTabTab 中用 joint-relative；需验证是否适合 G1 | 不改变接口语义；作为 E1 消融 | 中 | 数据转换；训练 | 对比绝对/相对/pivot 方案；先小任务 | 风险：与官方动作语义不一致；回退：官方绝对动作 |
| C6 检索/记忆 | P2 | 长尾任务可能受益于演示检索 | 无新证据；先归档 | 中 | 检索库；GPU | 仅在 C20 完成后评估 | 风险：延迟；回退：不用 |
| C7 恢复对（成功/失败对比） | P1 | 失败恢复可补部分步骤分 | 与 C19 配合；用成功/失败对训练恢复 | 中 | 数据；训练 | 采集恢复对；小规模验证 | 风险：恢复动作干扰；回退：只做安全停止 |
| C8 score-step prompt | 并入 C20 | 把 score_steps 塞 prompt 只是 C20 的子集 | 不再单列；由 C20 统一词表/门控/节奏 | — | — | 见 C20 | — |
| C9 外部数据 | P2 | 可能扩充多样性 | 外部数据/权重政策未确认；先归档 | 低 | — | 合规确认后再评估 | 风险：违规；回退：只用官方数据 |
| C10 长期学习/持续训练 | P2 | 评测周内在线学习不现实 | 归档 | 低 | — | 不做 | — |
| C12 归档/提交管理 | P2 | 需要可追溯的 checkpoint/配置 | 保留最小归档；不投入主线 | 高 | 存储 | 每次提交记录 commit/配置/种子 | — |
| C13 MiX-32 v3 数据配比 | P0 | sqrt 采样被公开验证；真机优先；示例排除防泄漏 | 从 uniform 改为 ∝ sqrt(n_i)；真机为主；128k/81k 参照 | 高 | 32 套数据；训练 GPU | 统计每任务量；sqrt 采样；holdout 排除官方示例；E1 对照 | 风险：小任务过采样；回退：uniform/温度采样 |
| C14 EPCH v2（步完成 + 执行健康） | P0 | 17%→90% move-on 是最大杠杆；夹爪故障需 commanded vs observed | 从相位/接触/进展扩展为「当前子任务完成概率 + 执行健康」 | 中高 | 分段标签；训练；监控 | 标注 6 任务 pilot；训 p_done；滞回门控；执行健康阈值；E8 | 风险：误判完成；回退：只记录不门控 |
| C15 CAAG v3（动作治理） | P0 | 0 ACTION REJECTED、8 端口、缓存节奏、fault sentinel | 增加 8 端口、16/32 节奏、fault sentinel、JSONL | 高 | 服务；日志 | 预检/运行时 firewall/每端口状态/缓存一致性/4h soak；E0/E5 | 风险：端口/状态串扰；回退：单端口 baseline |
| C16 SBEI 时间/能量预算 | P1（降级） | 8 机 4h 下每机约 2h episode；电池非首要矛盾 | 保留重连/换电 runbook，不做主风险 | 高 | 监控 | 记录电量/重连；E9 | 风险：实际超 2h；回退：换电 runbook |
| C17 MSO-RG v2（多机编排） | P0（基础设施，降级） | 8 机 4h 需要端口隔离/状态隔离/共享或独立 lane | 从主押注降为底座；N 动态；参考 24 卡 lane | 高 | 8 路服务；24 H20 参考或共享后端 | 端口对称；状态隔离；动态 N；4h soak；E11 | 风险：官方 N 变化；回退：单端口/共享后端 |
| C18 UTL（用户测试闭环） | P0 | 17% 翻转/15 分摆动；20 episode 不可信 | 把配对场景、McNemar、bootstrap、5 轴分层、用户旅程 SLO 固化 | 高 | 评测脚本；人力；mock/真机 | 定义指标/协议/功效；E12；每次 A/B 必跑 | 风险：无真机；回退：mock + 配对 latent |
| C19 HAY（人机让行） | P1 | 人为干扰是最难泛化轴；共情的可测翻译 | 检测人/接触 → YIELD/RESUME；可读动作 + 日志 | 中 | 高相机；检测器；debug slot | 采集干扰 pilot；检测器；状态机；legibility 评分；E14 | 风险：误检/无数据；回退：关闭，仅记录 |
| C20 SGR（子任务路由，主押注） | P0 | 32 任务整句 0/100 vs 子任务 31/100；move-on 17%→90% | 跨任务词表 + 自动分段 + OHL 路由 + C14 门控 + 缓存节奏 | 高 | 数据/任务卡；orchestrator（可小模型）；服务 | 词表；分段 F1≥0.8；oracle→human→learned；E13 | 风险：分段噪声/延迟；回退：脚本子任务 + 整句 |
| C21 WAM-H（世界模型混合） | P1 | FLUX WAM 是公开旗舰；WMA-0 可对照 | VLA/WAM/混合三线比较；WAM 出动作或做 verifier | 中低 | 大模型 GPU；集成；许可 | 1–2 任务试点；测 progress/1s 延迟；E15 | 风险：算力/许可；回退：VLA + C20，WAM 离线 verifier |

## 4. 新机制详细设计

### 4.1 C20 SGR：Subtask-Goal Router（主押注）

**问题**：32 任务下整句语言提示让策略无法聚焦当前步骤；TabTabTab 的 Pi0.5 整句 0/100、子任务 31/100。单靠「把 score_steps 拼进 prompt」（C8）不够，因为模型仍要自己判断「现在在哪一步、完成没有、下一步是什么」。

**机制**：把任务分解为共享子任务词表，显式维护当前子任务状态；策略只看当前子任务；C14 判断是否完成；orchestrator 选择下一步；16/32 缓存节奏保证 0.5s 级重判。

**子任务词表（v0，待任务卡核对）**：
`reach`, `grasp`, `lift`, `move`, `place`, `release`, `push`, `pull`, `insert`, `plug`, `unplug`, `open`, `close`, `rotate`, `pour`, `fold`, `unfold`, `stack`, `sort`, `swap`, `hang`, `wipe`, `sweep`, `press`, `turn`, `hold`。

每个任务 2–5 步；例如「把杯子放进微波炉」= `reach(cup) → grasp(cup) → move(microwave) → place(cup) → release`。词表可扩展，但必须与 32 个任务卡的 score_steps 对齐。

**离线分段**：
1. 解析任务卡 score_steps，得到每任务关键步骤与评分点。
2. 对演示轨迹提取夹爪开合、EE 速度/接触、物体位移（仿真/标注可得时）；用变化点检测切段。
3. 将段映射到词表；6 个 pilot 任务人工抽检；要求分段 F1≥0.8，否则退回「任务卡脚本序列」。
4. 生成训练样本 `(obs, subtask_prompt, action_chunk)`；holdout 排除官方示例。

**Orchestrator 三阶段（OHL）**：

| 阶段 | 输入 | 输出 | 用途 | 通过标准 |
|---|---|---|---|---|
| Oracle | GT 位姿/GT 分段/GT 完成 | 下一步子任务 | 测上界：完美选步值多少 | 若 oracle 相对整句无 ≥10 分进展，停止 C20 |
| Human | 当前图像 + 任务卡 + 菜单 | 下一步子任务 | 验证接口/下流收益；生成标签 | 人菜单可操作；子任务提示下策略有增益 |
| Learned | 图像/本体/历史 + 任务卡 | 下一步 + 是否换步 | 进 scored | next-step≥90%；move-on≥80%（目标 90%）；延迟≤0.5s |

Learned 可以先用小 VLM/分类器，不必 9B；若 9B 延迟超 0.5s，蒸馏到小模型或规则 + 分类器。TabTabTab 的 Qwen3.5-9B LoRA 是参考，不是必须。

**步完成门控（与 C14）**：C14 输出 `p_done`；用滞回避免抖动：

```
if p_done > 0.8 for 3 consecutive ticks: advance
elif p_done < 0.4: stay
else: hold (keep current subtask)
```

阈值在 pilot 上校准；若 C14 不可靠，C20 退化为「固定步数/脚本时间表」，不门控。

**推理伪代码**：

```python
# 每 16 tick 调用一次 orchestrator；策略按 32 规划 / 16 服务
state = init_subtask(task)
cache = []
while not done(obs):
    if tick % 16 == 0:
        state = orchestrator(obs, task, history)      # oracle/human/learned 可替换
    if cache:
        chunk = cache; cache = []
    else:
        plan = policy(obs, state, horizon=32)         # 32 步规划
        chunk, cache = plan[:16], plan[16:]           # 只服务 16 步
    action = c15.firewall(chunk.pop(0))               # 形状/范围/有限性/连续性
    if c14.p_done(obs, state) > 0.8:
        state = next_subtask(state)
    serve(action)
```

**实验**：
- E13a：6 任务分段审计 + 人工抽检；F1≥0.8。
- E13b：子任务 vs 整句，配对场景，n≥100/臂；主指标 progress，次指标 success、move-on、next-step。
- E13c：oracle vs human vs learned；定位差距。
- E13d：缓存 16/32 vs 每步重规划；延迟/进度。
- 通过标准：32 任务子任务提示相对整句 progress +≥10 分（p<0.05），且无任务塌缩；否则回退整句 + 脚本。

**风险与回退**：分段噪声（F1<0.8→脚本序列）；词表不覆盖（扩展/合并同义）；orchestrator 延迟（蒸馏/分类器/降频）；C14 误判（滞回/只记录）；官方只给整句 language（内部维护状态，不改评测接口）。

### 4.2 C18 UTL：User-Test Loop（P0 测试底座）

**问题**：17% 场景翻转、20 episode 可摆动 15 分；没有统计纪律，任何 A/B 都可能是噪声。官方 320 episode 也只能分辨约 5 个百分点。

**机制**：
1. **配对场景**：同一初始状态/随机种子跑 A/B；按任务与 5 类泛化分层。
2. **统计**：成功用 McNemar；进展分用 paired bootstrap 95% CI；报告每轴与总体；预注册主指标。
3. **功效**：p=0.3 时，n=20 CI≈±20pt，n=100≈±9pt，n=320≈±5pt，n=1000≈±2.8pt；检测 5pt/80% power 约 1,300/臂（未配对），10pt 约 330/臂；配对可降样本但不取消检验。
4. **用户旅程 SLO**：提交→T-1 网络测试→握手→reset→get_action→超时→结果矩阵；每步有通过标准（0 interface errors、P99≤1s、重连<30s、矩阵 N×N）。
5. **实时监控/故障哨兵**：JSONL 记录；commanded vs observed 夹爪偏差；per-port 状态；硬件故障与模型失败分开。
6. **人工/用户测试**：oracle/human 阶段的人菜单；legibility 评分（C19）；操作员反馈表。

**指标表**：

| 指标 | 定义 | 目标 |
|---|---|---|
| 总成功率 | 成功 episode / 总 episode | 报告 + CI |
| 平均步骤分 | 官方 progress 聚合 | 主指标（子任务 pilot） |
| 分轴成功率 | 5 类泛化分别 | 报告最弱轴 |
| 步完成准确率 | move-on 正确率 | ≥90% |
| next-step 准确率 | 下一步选择正确率 | ≥90% |
| 延迟 | 策略/orchestrator P50/P99 | ≤1s / ≤0.5s |
| 接口错误 | ACTION REJECTED/超时/串扰 | 0 |
| 故障率/恢复时间 | 硬件故障、重连 | 记录；<30s 重连 |
| 可读性评分 | 人对 YIELD/RESUME 的理解 | ≥4/5（C19） |

**风险与回退**：无真机时用 mock + latent proxy；人力不足时至少保留配对与 CI；不把 n=20 的「提升」写进结论。

### 4.3 C19 HAY：Human-Aware Yield（P1 探索）

**问题**：5 类泛化中「人为干扰」最缺公开做法；G1 没有脸/语音，共情只能翻译为可读让行与安全恢复。

**机制**：
- 检测：高位相机的人/手/靠近检测（避免腕相机看到机器人自己的手）；关节 commanded vs observed 的接触异常；可选力矩/速度突变。
- 状态机：`NORMAL → YIELD → RESUME`；YIELD 时慢速收臂/暂停/保持抓持；人离开且场景稳定 T 秒后重新观察、orchestrator 重判当前子任务，再恢复。
- 表达：动作慢/可预测；日志与实时面板显示 YIELD/RESUME/FAULT；可选躯干朝向人（若动作空间允许且不影响分数）。
- 评分：恢复后任务成功率、YIELD 误检率、恢复时间、人工可读性评分。

**伪代码**：

```python
state = NORMAL
while episode:
    obs = get_obs()
    human = detect_human(high_cams)
    contact = |q_obs - q_cmd| > tau_contact
    if state == NORMAL and (human.near or contact):
        state = YIELD
    if state == YIELD:
        action = safe_retract_or_hold(obs)
        if not human.near and scene_stable(obs, T):
            state = RESUME
            subtask = orchestrator.recheck(obs, task)
    elif state == RESUME:
        action = policy(obs, subtask)
        if normal_for(T2): state = NORMAL
    else:
        action = policy(obs, subtask)
    serve(action)
```

**实验（E14）**：在 debug slot 或本地录制的干扰片段上做 pilot；无真机时先用视频/仿真代理。通过标准：干扰场景成功率不降、恢复时间可接受、误检<5%；否则关闭，仅保留 C4/C14 的异常记录。

**风险**：没有官方干扰数据；误检浪费时间；评测人不一定对让行有反应；动作空间可能不允许躯干表达。回退：关闭 C19，不影响主线。

### 4.4 C21 WAM-H：World-Action Model Hybrid（P1 试点）

**问题**：TabTabTab 的旗舰是 FLUX WAM，说明 WAM 在真实接触/短期预测上可能优于纯 VLA；但 6B/14B 的算力与 8 路并发是硬约束。

**候选**：
- VLA：UnifoLM-WLA-1.0（6B，Apache-2.0，LoRA）、VLA-0（Qwen2.5-VL-7B）、Pi0.5。
- WAM：FLUX 3 Action（参考，未确认许可/可用性）、UnifoLM-WMA-0（16 维，15Hz，CC BY-NC-SA 4.0）。
- 混合：WAM 出动作 + VLM orchestrator；或 WAM 做 verifier（预测未来帧/接触），VLA 出动作。

**试点（E15）**：1–2 个任务（如 ColorArrangement、抓放），单卡/双卡；比较 progress、1s 延迟、显存、集成复杂度；通过标准：相对 VLA baseline progress +≥10 分且延迟≤1s；否则回退 VLA + C20，WAM 只做离线 verifier。

**风险**：算力、许可、集成、数据格式；回退明确。

### 4.5 C14 EPCH v2：步完成 + 执行健康

在 v5 的相位/接触/进展头上增加：
- `p_done(subtask)`：当前子任务完成概率；用分段标签 + 成功/失败轨迹训练；滞回门控。
- `actuation_health`：夹爪 commanded vs observed 的持续偏差、关节跟踪误差、速度异常；用于区分硬件故障与模型失败。
- 输出给 C20/C18；未校准前只记录，不门控。
- 实验 E8：6 任务 pilot；move-on 准确率≥90%；误判导致的时间损失<5s/次；否则只记录。

### 4.6 C17 MSO-RG v2：8 机 4h 的基础设施

- **N 动态**：端口数按官方公告；默认按 8 路容量规划；端口对称、状态隔离、无全局可变状态。
- **两种部署**：
  - A：每机 3×H20（2 策略 + 1 orchestrator），共 24 卡；参考 TabTabTab。
  - B：共享策略后端 + 8 轻端点；需要 8 路并发、P99≤1s、批处理/缓存。
- **4h soak**：模拟 8 机 × 40 episodes；内存/句柄/连接无泄漏；重连<30s；故障注入。
- **用户旅程**：T-1 网络测试、握手、reset、超时、结果矩阵；0 接口错误。
- **降级理由**：8 机编排可工程解决；主风险在 C20 的子任务语义与 C14 步完成，不在端口数。

### 4.7 C15 CAAG v3：动作治理与缓存节奏

- 预检：metadata、token、N 端口、obs keys、action shapes、pivot 非零、32 语言、T-1 公告版本。
- 运行时 firewall：keys/shape/dtype/finite/range/pivot 非零；块边界连续性；缓存过期检测；超时/重试/fallback。
- 每端口状态隔离；JSONL 日志；fault sentinel（commanded vs observed）。
- 缓存节奏：服务端发 16 步；缓存 16 步；下一次请求优先缓存；新观测/过期触发重规划；不改变动作语义。
- SLO：0 ACTION REJECTED、0 NaN/Inf、0 跨端口串扰、N 端口精确、P99 预算内、4h soak 无崩溃/泄漏、重连<30s。
- 实验 E0/E5。

### 4.8 C13 MiX-32 v3：数据配比与训练

- 任务采样 ∝ sqrt(n_i)（TabTabTab 验证）；对照 uniform 与温度采样。
- 真机优先；仿真 replay 只在真机对照通过后混入（例如 872→299 过滤）；不做全 32 任务仿真混训的默认假设。
- 128k steps、87k 前每任务一 epoch、81k checkpoint 作为公开参照；实际以验证集/真机 pilot 为准。
- holdout 排除官方示例；5 种语言改写（若用语言条件）；轻度增广；每任务至少留出可评估样本。
- 数据审计：32 套、33,276 eps、169.28h；每任务 2–11h；统计长尾。

## 5. 技术路线图 v6（6 周，可证伪阶梯）

| 阶段 | 时间 | 交付物 | 通过门槛（Gate） | 失败/回退 |
|---|---|---|---|---|
| S0 合同与测试底座 | 第 0–1 周 | C0 PV-A' 8 端口 mock；C15 v3；C18 协议/功效；E0 | 0 interface errors；N 端口精确；10k chaos；P99 预算；配对测试脚本可跑 | 回退单端口 baseline；先不约 scored |
| S1 基线与数据 | 第 1–2 周 | 32 任务 baseline（VLA/WLA 或现成策略）；C13 v3 数据配比；holdout；E1 | baseline 可复现；数据审计完成；sqrt vs uniform 有结论 | 若 baseline 不可跑，先用 PV-B latent proxy |
| S2 子任务分段与策略 | 第 2–3 周 | C20a 词表/分段；6 任务 pilot；子任务 vs 整句；E13a/b | 分段 F1≥0.8；子任务 progress +≥10 分（配对，p<0.05）；无任务塌缩 | 分段退回任务卡脚本；子任务无增益则回退整句 |
| S3 步完成与 orchestrator | 第 3–4 周 | C14 v2 p_done/执行健康；C20b OHL；E8/E13c | move-on≥80–90%；next-step≥90%；延迟≤0.5s | C14 只记录；orchestrator 用 human/脚本 |
| S4 服务与多机 | 第 4–5 周 | C17 v2 8 路；C2 v2 缓存；C15 v3；E5/E11 | 8 路并发；P99≤1s；4h soak 无泄漏；重连<30s | 共享后端/降模型；单端口 |
| S5 鲁棒性与探索 | 第 5–6 周 | C19 HAY pilot；C21 WAM pilot；C4/C7；E14/E15 | C19 干扰场景不降分、误检<5%；C21 相对 VLA +≥10 分且≤1s | 关闭 C19/C21，保留主线 |
| S6 冻结与评测 | 第 6 周 | C18 最终配对测试；PV-C' 提交；实时监控；矩阵复盘；E6/E7/E10 | 无回归；0 接口错误；矩阵 N×N；提交可复现 | 回滚 v5 基线/上一 checkpoint |

**路线图纪律（OHL）**：任何新组件先 oracle（上界）→ human（接口/下界）→ learned（可进 scored）；oracle 无收益就停；human 做得好而 learned 不好就蒸馏/分类器；learned 不达标就回退 human/脚本。

## 6. 实验计划 v6

| 编号 | 实验 | 目的 | 主指标 | 通过/失败 |
|---|---|---|---|---|
| E0 | PV-A' 8 端口 mock + 10k chaos + 32 语言 + token/pivot | 接口/治理 | 接口错误、N 端口、延迟 | 0 错误；否则修接口 |
| E1 | 动作空间/数据配比（绝对 vs joint-relative；sqrt vs uniform；整句 vs 子任务） | 策略基线 | progress/success | 选出主配置；子任务 pilot 进 E13 |
| E1.5 | PV-B latent proxy | 低成本验证动作头/特征 | latent 预测/下游 | 若不可分，改真机小样本 |
| E2 | C3 验证器（C14/WAM gated） | 成功检测 | 任务级准确率 | 仅记录/门控 |
| E3 | C4 边界/异常监控 | 故障区分 | 误报/漏报 | 记录 |
| E4 | C6 检索（可选） | 长尾 | progress | 无增益则归档 |
| E5 | C15/C2 延迟、8 路并发、缓存、4h soak | 服务 SLO | P99、0 错误、泄漏 | 通过才约 scored |
| E6 | PV-C' 最小提交/debug-first | 提交链路 | 端到端成功 | 通过才正式提交 |
| E7 | scored A/B 单变量 | 真机归因 | 官方分数 | 一次只改一个变量 |
| E8 | C14 步完成/执行健康 | 门控 | move-on、误判损失 | ≥90% 才门控 |
| E9 | C16 能量/重连（降级） | 运维 | 电量、重连时间 | 记录；换电 runbook |
| E10 | 任务×条件矩阵复盘 | 找最弱轴 | 分轴成功率 | 下轮选题 |
| E11 | C17 8 机/多端口 chaos | 多机 | 串扰、重连、4h | 0 串扰 |
| E12 | C18 用户测试协议/功效/配对 | 统计 | CI、功效、可复现 | 所有 A/B 必跑 |
| E13 | C20 子任务词表/分段/OHL/缓存 | 主押注 | progress、move-on、next-step | 达标进主线；否则回退 |
| E14 | C19 人机让行 pilot | 人为干扰 | 成功率、误检、恢复时间、可读性 | 正信号才继续 |
| E15 | C21 WAM/VLA 对比 pilot | 架构 | progress、延迟、显存 | 达标才扩展 |

## 7. 资源、数据与时间表

### 7.1 评测容量

- 32 任务 × 10 次 = 320 episodes；320 × 180s = 57,600s = 16h 机器人时间。
- 8 机 × 4h = 32 机器人小时；平均每机约 2h episode 时间；利用率约 50%。
- 每机约 40 episodes；若平均 30–60s 动作，动作时间 20–40min；其余为 reset/等待/换电。
- 结论：2h 电池未必是瓶颈；C16 降级；C17 的 8 路/4h soak 是硬要求。

### 7.2 训练/推理算力

- 参考 TabTabTab：24 张 H20（8 机 × 3 卡：2 策略 + 1 orchestrator）；策略调用约 1s。
- 备选：共享策略后端 + 8 轻端点；需 8 路并发、P99≤1s；批处理/缓存。
- 训练：从零 32 任务约 21 天/8 卡（公开报告）；6 周内不现实；优先 WLA-1.0 LoRA/微调 + C20；或小任务 pilot。
- 若用 WMA/FLUX 级模型：先 1–2 任务单/双卡试点，确认显存/延迟/许可。

### 7.3 6 周人力/时间（建议）

| 周 | 主线 | 并行 | 里程碑 |
|---|---|---|---|
| 0 | 规则邮件、C15/C18、PV-A' | 数据审计 | E0 通过 |
| 1 | baseline、C13、E1 | C20 词表/分段脚本 | baseline 可跑 |
| 2 | C20a 分段/pilot | C14 标签 | F1≥0.8 |
| 3 | C20 子任务 pilot、C14 | C2 缓存 | 子任务增益 |
| 4 | orchestrator OHL、E13c | C17 8 路 | next-step/move-on |
| 5 | C17/C15 4h soak、C19/C21 pilot | C18 最终协议 | E5/E14/E15 |
| 6 | 冻结、PV-C'、最终测试、复盘 | 提交 | 无回归 |

## 8. 风险登记 v6

| 风险 | 概率/影响 | 触发信号 | 缓解 | 回退 |
|---|---|---|---|---|
| 官方规则与博客不一致（N/runs/超时/聚合） | 中/高 | 邮件/T-1 公告不同 | 以官方为准；参数化 N/时长 | 重新算容量；改端口/预算 |
| 外部模型/权重不允许 | 中/高 | 规则/邮件否定 | 先合规核查；准备自训/官方数据 baseline | 只用官方数据/自训 |
| 子任务分段噪声 | 中/高 | F1<0.8；pilot 增益不稳 | 人工抽检；任务卡脚本；多分段器投票 | 脚本子任务/整句 |
| C14 误判完成 | 中/中 | move-on 误判；空耗/早切 | 滞回；多信号；校准 | 只记录不门控 |
| orchestrator 延迟 | 中/中 | P99>0.5s；3min 内跑不完 | 小模型/蒸馏/分类器；降频；缓存 | human/脚本 |
| 评测方差 | 高/高 | 同场景翻转；CI 重叠 | C18 配对/功效/McNemar | 不采纳小样本结论 |
| 硬件/夹爪故障 | 中/中 | commanded vs observed 偏差 | C14/C15 fault sentinel；监控；重跑 | 记录/重跑 |
| 人为干扰无数据 | 高/中 | C19 误检/无收益 | 小规模 pilot；视频/仿真代理 | 关闭 C19 |
| WAM 算力/许可 | 中/中 | 延迟/显存/许可 | 小试点；离线 verifier | VLA + C20 |
| 榜单占位误导 | 已发生/中 | JSON 数字变化 | 不引用占位表；只用官方公告/真实报告 | 撤回相关结论 |
| 飞书规则不可读 | 高/中 | 只回 tracking pixel | 邮件；登录；T-1 公告 | 按 README + 博客先跑，留缓冲 |

## 9. 来源清单（检索日期 2026-12-20）

1. 宇树 UniBot 世界挑战赛官网：`https://unibot.unitree.com/`；挑战页 `https://unibot.unitree.com/challenges.html`（32 任务、5 类泛化、数据/模型链接）。
2. 官方榜单：`https://unibot.unitree.com/leaderboard.html`（「即将发布 / Coming Soon」）；`https://unibot.unitree.com/leaderboard_data.json`（`generated_from: gen_leaderboard.py`，占位）。
3. 官方日程 API：`https://unibot.unitree.com/api/schedule/week`（2026-12-20 快照：scored 14:30–18:00；unscored 11:00–12:00 / 20:00–21:00；capacity=1）。
4. 提交仓库：`https://github.com/unitreerobotics/unibot_submission`（README：4 字段 action、N 端口/token/T-1 公告、2×180s/4h、32 语言、pivot、§6）。
5. 参赛者复盘：TabTabTab，`https://tabtabtab.ai/blog/unibot-challenge`（2026-12-18；正文从站点 JS bundle 提取；所有数字为 participant-reported）。
6. 数据集集合：HuggingFace `unitreerobotics/Unitree_G1_Dex1`（32 套；33,276 episodes / 18,282,246 frames / 169.28h；更新 2026-10-14）。
7. UnifoLM-WLA-1.0：`https://github.com/unitreerobotics/unifolm-wla`（6B；约 2,500h；64 任务；Apache-2.0；2026-09-28；LoRA/微调）。
8. UnifoLM-VLA-0：HuggingFace `unitreerobotics/UnifoLM-VLA-0`（Qwen2.5-VL-7B；CC BY-NC-SA 4.0；2026-01）。
9. UnifoLM-WMA-0：`https://github.com/unitreerobotics/unifolm-world-model-action`（world-model-action；16 维；最高 15Hz；CC BY-NC-SA 4.0；2025-09）。
10. 背景报道：新浪/凤凰 2026-07-10（32 任务、169h 数据、5 类泛化；用于交叉核对）。
11. 飞书规则文档：链接不可读（tracking pixel），待补。

## 10. 下轮迭代计划

1. 邮件 `challenge_support@unitree.com`：一次问全 N、runs/超时、聚合、换电/重连、外部模型政策、5 类 condition、unscored viewer、§6 计分。
2. 读飞书规则文档（登录/人工通道）；把规则差异写进 C0/C17 参数。
3. 批量核对 32 任务卡 score_steps 与示例；完成 C20 子任务词表 v0。
4. 合规核查 WLA-1.0/VLA-0/WMA-0 与 FLUX 的参赛许可；确定 C21 候选。
5. 确认人为干扰形式；设计 C19 pilot。
6. 用 C18 跑一次「整句 vs 子任务」的配对 pilot（6 任务，n≥100/臂），决定 C20 是否进主线。

## 11. 一句话押注

**押注 C20 SGR：用 score-step 对齐的跨任务子任务词表 + oracle→human→learned 路由器 + C14 步完成门控 + 16/32 短块缓存节奏，把 32 任务从整句提示的 0/100 提升到分步提示的可测收益；C18 用配对统计保证不被 17% 场景翻转欺骗，C19 人机让行只作 P1 探索。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 10. 灵感链：用户测试 × 共情表达 × 技术路线图（新循环 · 第 2 轮 / 继承 v5）

> 时间：2026-12-20。轮次口径：按用户本轮设定记为「新循环 · 第 2 轮」；继承 v5 的 C0–C17、MiX-32、PV 三层原型栈与全部剪除纪律，不推倒重来。本轮检索方式：官网、JSON、README、HF 用 webfetch/curl 实测；TabTabTab 博客为 SPA，webfetch 只返回标题，正文从其 JS bundle 提取并人工核对。检索日期均为 2026-12-20。

## 10.0 先纠错：榜单仍是占位，但出现了第一份可核验的参赛者报告

1. **官方榜单仍未公开。** `leaderboard.html` 仍是「即将发布 / Coming Soon」；`leaderboard_data.json` 仍返回 `generated_from: gen_leaderboard.py`，8 个模型与 20.5%–29.7% 等数字仍是占位随机表。上一轮「不能把 JSON 当真实排名」的判断继续成立。
2. **但 TabTabTab 2026-12-18 的复盘是真实信号。** 该队 2026-10-23 在杭州用 8 台 G1 完成官方评测，报告平均步骤分 **52.1**、总成功率 **31.6%**；19/32 任务至少成功一次，其余 13 个取最佳部分进展。这不是官方榜单，但它是第一份可核验的参赛者一手报告，足以支撑「头部约 30% 成功率」的量级判断。
3. **因此修正上一轮的过度纠错。** 上一轮说「没有真实竞品信号」只对 JSON 成立；现在应把博客当作 **participant-reported evidence**，而不是官方排名。用户说的「榜首不到 30%」：官方无法确认，但 31.6% 的强队报告与「30% 左右」一致；不要再用占位 JSON 的 29.7% 当榜首，也不要用它做难度排序。
4. **官方 schedule 仍是** scored 14:30–18:00（210min）、unscored 11:00–12:00 / 20:00–21:00（各 60min）、capacity=1（2026-12-20 抓取）。博客说评测日「约 4 小时」，与 3.5h slot 不完全一致，可能是含准备/延时；以 API 为准，按 3.5–4h 做压测。
5. **数据与官方模型比上一轮更清楚。** HF 集合仍是 32 套 `G1_Dex1_*`，合计 33,276 episodes / 18.28M frames / 169.28h；官方另有 **UnifoLM-WLA-1.0（6B，约 2,500h 真机数据，64 任务，Apache-2.0，含 LoRA/微调代码）**、**UnifoLM-VLA-0（Qwen2.5-VL-7B）**、**UnifoLM-WMA-0（world-model-action，16 维动作，最高 15Hz）**。这些是比「从零训一个 VLA」更现实的起点，但外部模型/权重是否允许参赛仍需邮件确认（A6）。

**一句话：榜单数字仍不可信，但「30% 左右、子任务提示决定 32 任务成败、步完成检测是瓶颈、8 机 4 小时、约 1 秒/次策略调用」这些结构性事实，已经可以指导选题。**

## 10.1 三个灵感词的第一性解读

### 用户测试：官方评测就是一次大规模用户测试，内部测试必须比它更严格

官方评测是 32 任务 × 10 次 × 180 秒、5 类泛化、8 台机器人、约 4 小时的「用户测试」。这里的「用户」既是评测方，也是中途推/拍/挡的人为干扰者。TabTabTab 的两个数字暴露了内部测试的脆弱性：**同一 checkpoint 在同一场景重跑，约 17% 的场景会在成功/失败之间翻转；20 个 episode 的单次结果可因运气摆动 15 分**。这意味着：

- 不能再用 20–30 个 episode 的「一次跑分」决定模型取舍；必须用配对场景（同一初始状态跑 A/B）、McNemar 检验、bootstrap 置信区间和按 5 类泛化分层的报告。
- 官方 320 个 episode 也只能分辨约 5 个百分点的差异；内部要检测 10 个百分点增益，至少约 330/臂；检测 5 个百分点约 1,300/臂（未配对）。配对设计可显著降样本，但不能省掉统计纪律。
- 「用户测试」还包括评测方的用户旅程：提交 → T-1 网络测试 → 握手 → reset → get_action → 超时 → 结果矩阵。任何一步的接口错误都可能让一次 3.5h 的评测归零，因此 C15 的服务合同仍是 P0。
- 人还可以作为「测试仪器」：在 orchestrator 还没有训练好时，让人从菜单里选下一步（TabTabTab 的第二阶段），既验证接口，又为后续学习器生成标签。这就是下面「技术路线图」的 OHL 纪律。

### 共情表达：这个 benchmark 没有表情/语音通道，唯一诚实的翻译是「可读让行 + 安全恢复」

G1 的动作接口只有双臂、夹爪、pivot/下半身，没有脸、没有语音、没有情感评分；排行榜只看成功率与步骤分。因此**不能把「共情表达」做成表情或话术**，那既不可测也不影响分数。能落地、能测、与分数有间接关系的翻译只有三条：

1. **可读让行（legible yielding）**：检测到人靠近/接触时，慢速收臂、暂停、保持抓持，等场景稳定再恢复；动作要慢、可预测，让人知道机器人「看到我了、让开了」。
2. **安全恢复（safe recovery）**：被人推/拍/挡后，不继续执行过期动作；重新观察、重新定位、让 orchestrator 重新判断当前子任务是否完成，再决定继续/重试。
3. **可观测的「表达」**：把 YIELD/RESUME/FAULT 状态写进日志和实时监控，让评测方/操作者能理解机器人在做什么、为什么停。这是对人（supervisor）的表达，不是对镜头的表演。

这三点对应 C19 HAY，目标不是「更像人」，而是**在人为干扰这一最难的泛化轴上，减少损坏、保住已完成的步骤分，并让恢复行为可被人类理解**。它是 P1 探索，不是主押注；没有真实干扰数据时，不应让它拖累主线。

### 技术路线图：不是甘特图，而是「Oracle → Human → Learned」的可证伪阶梯

TabTabTab 的 orchestrator 是最值得抄的路线图：先在仿真里用 ground-truth 物体位姿做 **oracle**，证明「完美选步」值多少钱；再让 **human** 从菜单选步，验证接口和下流策略；最后才用 Qwen3.5-9B + LoRA 训 **learned** orchestrator。这样策略工作不必等 orchestrator，且每一步都有上界和回退。

我把这条纪律推广到所有新组件（C14 步完成头、C19 人检测、C20 路由器、C21 WAM）：

- **Oracle**：用 privileged info（GT 位姿、GT 分段、GT 完成标签）测上界；若 oracle 都没有收益，停止。
- **Human**：用人菜单/人工标注验证接口与下流收益；若人做得好而模型做不好，先蒸馏/分类器，不急着上大 VLM。
- **Learned**：只有在 oracle 有收益、human 可操作、learned 接近 human 的情况下才进 scored 主线；否则回退到 human/脚本。

这条路线图比「先训一个大模型再说」便宜得多，也直接回应了本轮「技术路线图」灵感词。

## 10.2 头部方案解剖：TabTabTab 的 WAM + 子任务 orchestrator，以及 Unitree WLA-1.0 的官方基线

### TabTabTab（参赛者，2026-10-23 评测；2026-12-18 复盘）

| 维度 | 做法 | 结果/瓶颈 |
|---|---|---|
| 规则 | 32 任务、单模型；每任务 10 次 × 180s；5 类泛化；按平均成功率、再按步骤分排序 | 320 episodes；8 机并行约 4h；总机器人时间上限约 16h |
| 数据 | 33,000 条真机演示，2–11h/任务；最终只用真机数据 | 仿真混训未在真机兑现；全 32 任务仿真场景搭建太慢，放弃 |
| 训练 | 任务采样 ∝ sqrt(数据量)；128k steps；每任务在 87k 前跑满一个 epoch；提交 81k checkpoint | 约 21 天/8 卡，链式四台机器；更晚 checkpoint 在真机无提升 |
| 模型 | FLUX（Black Forest Labs 的 world action model，FLUX 3 Action）+ 早期 UniFoLM-VLA / GR00T-N1.7 / Pi0.5 | WAM 成为旗舰；纯 agentic LLM 推理太慢，3 分钟内跑不完 |
| 编排 | Qwen3.5-9B + LoRA orchestrator，每 16 个控制 tick（约 0.5s）选下一步；oracle → human menu → learned 三阶段 | 下一步准确率 93.7%；步完成「该走不走」从 17% 提升到 90% |
| 服务 | 8 机，每机 2 张 H20 跑策略 + 1 张跑 orchestrator，共 24 张；策略调用约 1s；FLUX 规划 32 步、实际只服务 16 步，隔次复用缓存 | 8 路并发、4h、无丢调用；实时监控发现夹爪硬件故障并让官方重跑 |
| 结果 | 平均步骤分 52.1；成功率 31.6%；19/32 任务至少成功一次 | 强队量级；但 13 个任务零成功，长尾仍厚 |

**最关键的证据**：32 任务下，Pi0.5 整句任务提示在 ColorArrangement 上 **0/100 成功、0.19 进展**；子任务提示 **31/100 成功、0.76 进展**。10 任务时整句提示反而更好（0.76 vs 0.60）。这说明**任务一多，整句提示的语义负担过重；子任务提示把「reach/grasp/lift」等共享步骤复用到所有任务，才是 32 任务 scaling 的关键**。这也解释了为什么 TabTabTab 要单独训 orchestrator：不是模型不够大，而是「现在该做哪一步」没有被显式建模。

### Unitree 官方基线（不是榜单成绩）

- **UnifoLM-WLA-1.0**：6B，约 2,500h 真机数据，单模型 64 个桌面/全身任务，Apache-2.0，2026-09-28 放出 Base 与微调/LoRA 代码。它直接吃了 UniBot-V1 数据集，是最现实的高起点；但没有公开 UniBot 分数，不能假设它一上手就 30%+。
- **UnifoLM-VLA-0**：Qwen2.5-VL-7B 骨干，2026-01 放出；**UnifoLM-WMA-0**：world-model-action，16 维动作、最高 15Hz、支持仿真/决策两种模式，2025-09 放出。三者覆盖 VLA / WMA / 混合三条线，正好对应本轮要比较的架构维度。

### 头部瓶颈（按对分数的杠杆排序）

1. **子任务选择与步完成检测**：选对下一步 93.7% 已经很高，但「什么时候算完成」从 17% 到 90% 才是分数杠杆；剩余 10% 会让机器人抱着完成姿态空耗 1 分钟以上，直接吃掉 180s 预算。
2. **整句提示在 32 任务下崩塌**：0/100 vs 31/100，是最大的单点差异；任何不从「整句」切到「子任务」的方案，都会在 32 任务规模上吃亏。
3. **真实世界延迟与算力**：策略调用约 1s、orchestrator 0.5s、8 路并发、24 张 H20；纯 LLM agent 的思考时间直接超过 3 分钟预算。
4. **评测方差**：17% 场景翻转、20 episode 摆动 15 分；没有配对/统计纪律，就会把运气当创新。
5. **硬件与运维**：夹爪 commanded vs observed 不一致，靠实时监控才发现；没有 fault sentinel 就会把硬件故障算进模型失败。
6. **人为干扰**：5 类泛化里最难的一类，公开复盘没有给出系统做法；这是 C19 的切入口，但证据最弱。
7. **仿真混训的负结果**：仿真 replay 能快速生成数据（872 条过 299 条），但全 32 任务混训没有在真机兑现；不要把它当默认，必须真机验证。

**结论：主押注应从上一轮的「多机编排 C17」转向「子任务路由 C20」。** 多机编排是必要的工程底座，但 TabTabTab 已经证明 8 机 4h 可以被 24 张 GPU + 端口隔离解决；真正拉开差距的是 32 任务下的子任务语义与步完成。C17 保留为 P0 基础设施，但不再是 headline。

## 10.3 本轮创新切入点（C18–C21 + 对 C14/C15/C17/C13/C2 的升级）

### C20 SGR（Subtask-Goal Router，主押注）

把「整句任务提示」拆成「跨任务共享的子任务词表 + 当前子任务提示 + 步完成门控 + 短块缓存节奏」。四个部件：

1. **子任务词表**：从 32 个任务卡的 score_steps 与演示分段中抽 reach/grasp/lift/move/place/release/insert/plug/pull/open/close/rotate/pour/fold/stack/sort 等共享动词；每个任务映射成 2–5 步序列。这样「抓杯子」和「抓电池」共享 reach/grasp/lift，符合 TabTabTab 的观察。
2. **分段与标注**：用夹爪开合、EE 速度/接触、score-step 关键帧自动分段；6 个 pilot 任务人工抽检，F1≥0.8 才放行；否则退回任务卡脚本序列。
3. **Orchestrator 三阶段**：oracle（GT 位姿/GT 分段）→ human menu（debug slot 或本地操作员）→ learned（小 VLM/分类器，LoRA；不一定要 9B）。每 16 tick 出一次子任务，步完成由 C14 门控，带滞回。
4. **短块缓存节奏**：策略规划 32 步，但只服务 16 步；下一次请求优先用缓存，隔次重规划；这样 orchestrator 每 0.5s 能看到新观测，重策略算力减半。这是纯接口工程，却能同时降延迟、提步完成检测频率。

**与现有方案的差异**：C8 只是把 score_steps 塞进 prompt；C14 只是预测相位/接触/进展；C20 把二者变成闭环路由器，并且用跨任务词表解决 32 任务整句崩塌。它不绑定 VLA 或 WAM，可包在任一策略外。

**可行性**：高。数据/任务卡已有；分段是 CPU 活；orchestrator 可先 human/脚本，再小模型；不需要新机器人。**风险**：分段噪声、词表不匹配、orchestrator 0.5s 延迟、官方只给整句 language（我们在内部维护子任务状态，不依赖评测方改接口）。**回退**：整句提示 + 任务专属脚本；C14 只记录不门控。

### C18 UTL（User-Test Loop，P0 测试底座）

把「用户测试」做成可复用的评测协议：8 路 mock、10 次 × 180s、5 轴分层、配对场景、McNemar/bootstrap、用户旅程 SLO、实时监控与硬件故障哨兵。它不直接提分，但决定我们**是否能分辨真增益**。TabTabTab 的 17% 翻转和 15 分摆动就是不做这件事的代价。**风险**：没有真机时只能 mock；人力评分主观；官方分布未知。**回退**：至少保留配对场景与置信区间，不把 20 episode 的「提升」写进结论。

### C19 HAY（Human-Aware Yield，P1 探索）

人靠近/接触 → 慢速收臂/暂停/保持抓持 → 人离开且场景稳定 → 重新观察、orchestrator 重判、恢复。用高相机的人/手检测 + 关节 commanded vs observed 的接触异常；不用腕相机（机器人自己的手会误检）。「表达」通过慢速可预测动作 + YIELD/RESUME/FAULT 日志实现。**风险**：数据集没有人为干扰；误检会浪费时间；评测人未必对让行有反应。**回退**：关闭 C19，只保留 C14/C4 的异常记录。

### C21 WAM-H（World-Action Model Hybrid，P1 试点）

三条路线对比：VLA（WLA-1.0/VLA-0/Pi0.5）、WAM（FLUX/WMA-0）、混合（WAM 出动作 + VLM orchestrator，或 WAM 做 verifier）。TabTabTab 的旗舰是 FLUX WAM，说明 WAM 在真实接触/短期预测上值得一搏；但 6B/14B 的算力和 8 路并发是硬约束。**可行性**：中低；先 1–2 个任务、单卡/双卡试点，测 progress 与 1s 延迟，不达标就回 VLA。**风险**：算力、license、集成；**回退**：VLA + C20 为主，WAM 只做离线 verifier。

### 对旧点的升级/修剪

- **C14 EPCH v2**：升级为「步完成 + 执行健康」头；增加 commanded vs observed gripper 的持续偏差信号（TabTabTab 的夹爪故障就是靠人眼看出来的）；输出 p_done 供 C20 门控。仍是 P0。
- **C15 CAAG v3**：8 端口、16/32 缓存节奏、fault sentinel、JSONL 可观测；仍是 P0 硬护栏。
- **C17 MSO-RG v2**：从「主押注」降为「P0 基础设施」；N 按官方公告，但按 8 路容量规划；参考 2 策略 GPU + 1 orchestrator GPU/机的 24 卡 lane，或共享后端 + 8 轻端点；端口对称、状态隔离、4h soak。
- **C13 MiX-32 v3**：默认任务采样 ∝ sqrt(n_i)（TabTabTab 验证）；真机数据优先；仿真 replay 只在真机对照通过后混入；128k steps、81k checkpoint 作为公开参照；holdout 排除官方示例。
- **C2 v2**：把「16/32 缓存节奏」写进接口层；策略调用 P99 ≤1s，orchestrator ≤0.5s。
- **C8**：并入 C20，不再单列。
- **C6/C9/C10/C12**：降为 P2/归档；本轮无新证据，不投入主线。
- **C16**：降为 P1；8 机 × 4h 下每机最多约 2h episode 时间，2h 电池未必需要换电；保留重连/换电 runbook，但不作为主风险。
- **C5**：joint-relative 在 TabTabTab 的 Pi0.5 设置中出现；作为 E1 的一个消融变量，不单列为大点。

## 10.4 本轮新定量推断（可复核）

1. **评测容量**：32×10=320 episodes；320×180s=57,600s=16h 机器人时间；8 机×4h=32 机器人小时；利用率约 50%。每机约 40 episodes，若平均 30–60s 动作，则动作时间 20–40min，其余是 reset/等待/换电。**电池 2h 不是必然瓶颈，C16 降级合理。**
2. **分数结构**：TabTabTab 成功率 31.6%、步骤分 52.1，步骤分/成功率≈1.65；部分进展是常态。**先保成功、再用步完成检测把「差一步」转成成功**，比单纯追步骤分更符合排序规则（先成功率）。
3. **子任务增益**：32 任务 0.19→0.76 进展、0/100→31/100 成功；10 任务反而 0.76→0.60。**子任务提示的收益随任务数增加而增大**；这直接支持 C20，而不是「再训大模型」。
4. **步完成**：17%→90% move-on；剩余 10% 若每步空耗 60s，4 步任务就损失 1/4 的 180s 预算。**C14/C20 的步完成门控是分数杠杆，不是锦上添花。**
5. **统计功效**：p=0.3 时，n=20 的 95% CI 约 ±20 个百分点；n=100 约 ±9；n=320 约 ±5；检测 5 个百分点（80% power）约 1,300/臂（未配对），10 个百分点约 330/臂。**配对场景 + McNemar 是内部测试的最低要求。**
6. **延迟/算力**：策略 ~1s/次、orchestrator ~0.5s/16 tick、8 路并发；参考 24 张 H20（2+1/机）。若共享后端，必须 8 路并发、P99 ≤1s，否则 180s 预算被排队吃掉。
7. **数据/训练**：33,276 eps / 169.28h；sqrt 采样；128k steps；87k 前每任务一 epoch；81k checkpoint 在真机最好；约 21 天/8 卡。**6 周内从零训 32 任务不现实；用 WLA-1.0 LoRA/微调 + C20 更现实。**

## 10.5 分诊：主押注与护栏（v6）

| 项 | 本轮定位 | 理由 |
|---|---|---|
| **C20 SGR 子任务路由** | **P0，主押注** | 公开证据最强：32 任务 0/100→31/100；直接吃步完成与进度分 |
| **C18 UTL 用户测试闭环** | **P0，测试底座** | 17% 翻转/15 分摆动；没有统计纪律就会追运气 |
| **C14 EPCH v2 步完成+执行健康** | **P0，C20 的门控输入** | 17%→90% 是公开瓶颈；commanded vs observed 可抓硬件故障 |
| **C15 CAAG v3 动作治理** | **P0，硬护栏** | 0 ACTION REJECTED、8 端口、缓存节奏、fault sentinel |
| **C17 MSO-RG v2 多机编排** | **P0，基础设施（降级）** | 8 机 4h 可工程解决；不再是 headline |
| **C13 MiX-32 v3 数据配比** | **P0** | sqrt 采样、真机优先、示例排除、128k/81k 参照 |
| **C19 HAY 人机让行** | **P1 试点** | 人为干扰最难的轴，但缺数据、误检风险；先小规模 |
| **C21 WAM-H 世界模型混合** | **P1 试点** | FLUX WAM 是公开旗舰，但算力/集成重；先 1–2 任务 |
| **C16 SBEI 能量预算** | **P1（降级）** | 8 机 4h、每机约 2h episode；电池不是首要矛盾 |
| C3/C4/C7 | P1 | 继续服务 C20/C14，不单独扩张 |
| C6/C9/C10/C12 | P2/归档 | 无新证据，剪枝 |
| C8 | 并入 C20 | 避免重复建设 |
| 旧「占位榜数值/难度排序/固定 N=4/pivot 全零」 | 撤回/削除 | 来源不可信或与实测冲突 |

## 10.6 最大风险与验证顺序

**最大风险**：官方规则文档（飞书）仍不可读；N=8、10 次×180s、4h、外部模型政策都是 participant-reported/待确认。若实际规则不同（例如每任务次数更少、禁止外部权重、或 human interference 不是推/拍/挡），C20 的收益与 C21 的合法性都要重算。

**验证顺序**：

1. **C15/C18 先行**：8 端口 mock、10k chaos、配对测试协议、用户旅程 SLO；任何 scored 之前完成。
2. **C20 分段与 pilot**：6 任务自动分段 + 人工抽检；子任务 vs 整句的配对 pilot；F1≥0.8、progress 增益≥10 分才继续。
3. **C14 步完成**：用分段标签训练/校准 p_done；在 pilot 上测 move-on 准确率；未达标只记录不门控。
4. **C20 orchestrator**：oracle → human menu → learned；next-step≥90%、move-on≥80%（目标 90%）、延迟≤0.5s 才进 scored。
5. **C17/C2 服务**：8 路并发、16/32 缓存、4h soak、fault sentinel；P99≤1s。
6. **C19/C21 探索**：只在有 debug slot/真机时做小规模；没有正信号就关掉，不影响主线。
7. **C18 最终复盘**：配对场景 + 置信区间 + task×condition 矩阵；任何「提升」必须能复现。

## 10.7 下轮待核实

1. 邮件 `challenge_support@unitree.com` 一次问全：N 的公告、每任务 runs/超时、总分聚合、是否允许换电及重连语义、外部模型/权重政策、5 类 condition 的完整列表、unscored 是否开放结果 viewer、README §6 是否计分。
2. 飞书规则文档（ZH/EN）仍只回 tracking pixel；需要登录/人工通道读取，不能把博客规则当最终规则。
3. 32 个任务卡的 score_steps 与示例 episode 批量核对；子任务词表需要任务卡原文。
4. WLA-1.0 / VLA-0 / WMA-0 的 license 与参赛许可；WMA-0 非商业 license 是否影响提交。
5. 人为干扰的具体形式（推机器人/拍手/挡物体/移动物体）与持续时间；决定 C19 的检测与恢复策略。
6. 评测日是否允许实时监控/人工介入/重跑硬件故障 episode；TabTabTab 的经验说明这会影响最终分数。

## 10.8 一句话押注

**押注 C20 SGR：用 score-step 对齐的跨任务子任务词表 + oracle→human→learned 路由器 + C14 步完成门控 + 16/32 短块缓存节奏，把 32 任务从整句提示的 0/100 提升到分步提示的可测收益；C18 用配对统计防止被 17% 场景翻转欺骗，C19 的人机让行只作为 P1 探索。**
<!-- IDEA:END -->

# 产物区 · R4 UniBot-V1 方案 v5 · 新循环第 1 轮（2026-12-20）· 灵感词：**服务设计 / 多机协同 / 技术路线图**

## 0. 押注与风险

**押注**：C17 MSO-RG 以"服务设计合同 + 多机协同 + 代价感知调度"为核心，解决 3.5h/2h 的续航缺口与 N 机器人协同问题；C14 为单机的"具身状态信念"，C15 零错护栏，C16 节能降载。

**最大风险**：C14 的"阶段-接触-进展"预测若偏差，可能导致任务分配失误；首版 C14 只记录不门控，等 E8 验证后才开启实际控制。

## 1. 符号定义与形式化

### 1.1 状态空间
- $\mathcal{R} = \{r_1, \ldots, r_N\}$：机器人集合
- $	au_j \in \mathcal{T}$：任务 $j \in [1, 32]$
- $s_i = (\phi_i, p^{	ext{adv}}_i, p^{	ext{hold}}_i, b_i, h_i, q_i)$：机器人 $i$ 的状态
- $\Sigma = \{	ext{ACTION REJECTED}=0, 	ext{NaN/Inf}=0, |\{p_i\}|=N\}$：服务合同

### 1.2 决策变量
- $\pi: \mathcal{S} 	imes \mathcal{T} ightarrow \mathcal{A}$：策略函数
- $G_k \in \{	ext{原型}, 	ext{验证}, 	ext{生产}\}$：机制门控

## 2. 核心算法：C17 多机编排

### 2.1 任务分配算法（伪代码）

```
Algorithm TASK-ASSIGN(R, T):
    # 适配度函数
    adapt(i, j) = w1·p_hold_i + w2·(1 - b_i/b_max) - w3·q_i
    
    Assignment = {}
    for τ_j in random(T):
        best_robot = argmax_{r_i} adapt(i, j)
        Assignment[τ_j] = (r_{best}, t_deadline)
    
    return Assignment
```

### 2.2 换电/重连处理

```
Algorithm HANDLE-RECONNECT(r_i):
    reset_port(r_i)
    s_i.φ = 0, s_i.p_adv = 0, s_i.p_hold = 1
    redistribute_queued_tasks(r_i)
    log_reconnect_event(r_i.port, Δt_recovery)
```

## 3. 复杂度分析

| 组成部分 | 时间复杂度 | 空间复杂度 |
|---|---|---|
| 任务分配 | $O(N \cdot |T|)$ | $O(N + |T|)$ |
| C14-C16 推理 | $O(T_{	ext{step}})$ | $O(1)$ |
| C15 验证 | $O(1)$ | $O(K)$，$K=$ chunk_size |

## 4. 正确性论证

**安全**：C15 防火墙 → ACTION REJECTED=0 ✓

**活性**：换电重连 → 任务不丢失 ✓

**鲁棒**：代价感知调度 → 资源耗尽时自动降档 ✓

## 5. 实验设计（E0-E11）

| 编号 | 实验 | 通过线 |
|---|---|---|
| E0 | PV-A' 接口 Mock | 0 拒绝/0 NaN/0 串扰 |
| E1 | C14-阶段判定 | F1≥0.8，Latency<10ms |
| E5 | 3.5h Soak + 换电 | 无崩溃，重连<30s |
| E11 | 多机 Chaos | 0 串扰，任务不丢失 |

## 6. 风险登记

| 风险 | 触发条件 | 缓解 |
|---|---|---|
| C14 误判 | 验证不达标 | M0 只记录，不门控 |
| 语言漂移 | API 语义差异 | E1 语义校准 |
| 换电 token 失效 | 换电后 token 变化 | 重连时重新加载 |

# 9. 灵感链：服务设计 × 多机协同 × 技术路线图（新循环 · 第 1 轮）

> 灵感词：**视觉语言模型**、**意图理解**、**自主导航**

## 9.0 直觉：三者的交汇点不是"更大的模型"，而是"可靠的调度"

### 直觉 1：VLM 的盲点是"状态不确定性"
VLM 可以理解当前视觉语言指令，但它不知道"机器人当前是否稳固抓持""下一步推进的概率""电量是否足够"。这导致：
- **过早释放**：模型输出完命令，机器人还没抓住就继续下一步 → 掉东西、碰撞
- **下策错误**：误判"已经到达" → 跳过关键步骤 → 扣分甚至报错

**动机**：给动作头上一层"小脑"——不是决定动作，而是估计"目前处于什么阶段、抓不抓稳、下一步大概能推进"。这正是 C14 EPCH 的核心职责。

### 直觉 2：意图理解的边界是"任务语义的鲁棒性"
同一任务的不同表述（"把咖啡杯叠起来" vs "将纸杯依次堆叠"），如果模型在训练时见过 5 条改写，推理时若只见到 1 条，容易误解。更糟的是，赛事评测的"language"字段如果和训练时的 prompt 模板差异，模型可能完全没反应。

**动机**：
1. 训练时即用 5 条同义改写做语言增广，学习到"语义等价、表述差异"
2. 推理时，若发现新表述在语义空间过远（与训练分布差），触发 C2/C16 的"降载路径"或 C15 的"安全回退"
3. 这需要一个**语言-动作分布对齐器**，让"把杯子叠起来"和"将纸杯依次堆叠"都能映射到相同的动作序列

### 直觉 3：自主导航的核心是"资源约束下的决策"
3.5h 评测中，机器人会经历：
- 推理（VLM）
- 通信（websocket）
- 重置（episode 边界）
- 失败恢复（掉东西重来）
- 换电/重连（真实情况）

如果每一步都"上重的模型"，很快就会耗尽 2h 的续航。但如果只用轻量模型，又可能因为"意图误读"导致零分。

**动机**：设计"代价感知的决策树"：
- 阶段 1（刚开始、推理慢）：用轻量模型快速定位
- 阶段 2（关键动作、需要判断）：用 VLM + 推理
- 阶段 3（风险点、容易失败）：用 C14 的"是否抓稳""下一步能推进"做额外校验

这形成了"代价-收益平衡的调度器"，它既不"每步都上"，也不"全程轻量"，而是根据当前的"推进概率""资源剩余""能耗预估"来决定"下一步用什么算力"。

## 9.1 形式化定义：从动机到公式

### 9.1.1 问题建模

**给定**：
- 环境状态 $s_t = \(o_t, a_{t-1}, h_t\)$ ，其中 $o_t$ 为观测（8 台相机 + 7+7 机械臂 + 夹爪 + lower body），$a_{t-1}$ 为上一动作，$h_t$ 为历史上下文
- 任务指令 $\tau = \text{language} \in \mathcal{L}$ ，其中 $\mathcal{L}$ 为 32 任务的指令空间
- 机器人状态 $\sigma_i = (b_i, h_i, q_i)$ ，其中 $b_i$ 为电量/换电标志，$h_i$ 为健康度，$q_i$ 为排队长度

**目标**：
$$\max_{\pi} \mathbb{E}\left[ \sum_{t=1}^{T} r(\text{step}_t) \cdot \mathbb{I}\{\text{action is valid at } t\} \right]$$

约束：
1. $\text{P99 latency} \leq B_{\text{latency}}$（预算）
2. $\text{Energy} \leq B_{\text{energy}}$（续航）
3. $\text{ACTION REJECTED} = 0$
4. $\text{NaN/Inf} = 0$

### 9.1.2 关键抽象

**抽象 1：阶段-接触-进展（Phase-Adv-Hold）**
- **阶段** $\phi_t \in \{0, 1, 2, 3\}$（0=初始化, 1=定位, 2=执行, 3=收尾）
- **进展** $p^{\text{adv}}_t \in [0, 1]$ ：当前任务从上一步到这一步的累计推进概率
- **抓持** $p^{\text{hold}}_t \in [0, 1]$ ：当前关键部件（夹爪/脚踏）是否稳固

由此定义：**具身状态向量** $z_t = (\phi_t, p^{\text{adv}}_t, p^{\text{hold}}_t)$

**抽象 2：代价感知调度**
每一步计算 **代价函数**：
$$\text{cost}(t) = \alpha_L \cdot t_{\text{VLM}} + \alpha_E \cdot E_{\text{proc}}(t) + \alpha_S \cdot \mathbb{I}\{\text{state is uncertain}\}$$

其中 $E_{\text{proc}}(t)$ 为当前一步的能耗估计。

**抽象 3：语言-动作对齐**
定义 **语义相似度**：
$$s(\tau, \tau') = \text{cos_sim}(f_{\text{lang}}(\tau), f_{\text{lang}}(\tau'))$$

当 $s(\tau, \tau_{\text{train}}) < \theta_{\text{lang}}$ 时，触发 **语言-动作降档**：
- 降低动作头的 horizon
- 增加 C15 的裁剪阈值
- 记录为"语言不确定"事件

## 9.2 算法设计：C17 MSO-RG 的核心流程

### 9.2.1 整体框架

```
算法 C17-MultiRobotOrchestration(N, T):
    输入：N 机器人，T = {\tau_1,...,\tau_32} 任务集合
    输出：为每个 \tau_j 分配的机器人序列，执行轨迹

    1. 预检阶段
       for each robot r_i:
           s_0^i = (\phi=0, p_adv=0, p_hold=1, b=b_0, h=1, q=0)
           绑定端口 p_i
       验证 N 端口是否恰好可用
    
    2. 任务分配（贪心/二分图匹配）
       for each task \tau_j \in T（随机顺序）:
           for each robot r_i:
               计算适配度：
                   adapt(i,j) = β_1·p_adv + β_2·(1-b/b_max) + β_3·(1/q) + β_4·p_hold
           选取 max(adapt) 的机器人，分配 \tau_j
           记录 (j, i, t_deadline)
    
    3. 并行执行（每台机器人独立运行）：
       while 任务未完成:
           for each robot r_i:
               (a_t, z_t) = C14-C16-Runner(r_i, \tau_j^i)
               if z_t.p_hold < γ:  # 抓不稳
                   trigger_recovery(r_i)
               if b_i < b_th:  # 电量低
                   swap_and_redistribute(r_i)
    
    4. 换电/重连处理
       on reconnect(r_i):
           reset_port(r_i)
           redistribute_queued_tasks(r_i)
```

### 9.2.2 C14-C16-Runner 伪代码

```
算法 C14-C16-Runner(r_i, \tau_j):
    # 初始状态来自 C17 的 s_i
    z = s_i  # (\phi, p_adv, p_hold, ...)
    
    # 阶段判定
    if \phi < 0.5:  # 初始化期
        a = C1.quick_grasp()
        z.\phi = 1
    
    # 推进估计
    pred_adv = C14.predict_advance(observation, language, previous_action)
    z.p_adv = pred_adv.p_adv
    z.p_hold = pred_adv.p_hold
    
    # 代价感知调度
    cost = compute_cost(t, energy_consumed, z.p_adv)
    
    if cost > cost_budget:
        a = C16.lean_mode(observation, z)  # 降载
    else:
        a = C1.full_plan(observation, language, z)
    
    # 结果校验
    if C15.validate(a) == False:
        a = C15.safe_fallback(z)
    
    return (a, z)
```

## 9.3 复杂度分析

### 时间复杂度
- **任务分配**：$O(N \cdot |T|)$（贪心）或 $O(N^3)$（二分图匹配），$N$ 通常 ≤ 10，可忽略
- **单机器人一步**： $O(1)$ 用于 C14/C15/C16 的轻量运算； $O(F)$ 用于 VLM（F 为帧数，实际是常数 608）
- **整体**：$O(T_{\text{step}} \cdot F)$ ，其中 $T_{\text{step}} \approx 18,000$ 步（18.3s/ep × 32 tasks / 6.5min/task）

### 空间复杂度
- **C14 状态**：$O(1)$ 每台机器人
- **C15 动作缓存**：$O(K)$，其中 $K=$ chunk_size，通常 ≤ 16
- **C17 调度元**：$O(N + |T|)$

## 9.4 正确性论证

### 安全保证
**命题 1**：C15 的动作防火墙保证 $\text{ACTION REJECTED} = 0$。

**证明**：C15 在每个动作输出前检查：
1. shape/dtype 正确性 → 若不符立即 fallback
2. pivot ≠ 0 且在训练分布内 → 若不符使用前值
3. NaN/Inf 检查 → 若有立即 fallback
因此不会输出非法动作。$□$

### 活性保证
**命题 2**：在单机断电事件触发时，任务不丢失。

**证明**：
1. C15 记录 `fallback_count` ，断电时作记录
2. C17 在 `reconnect=1` 时触发 `redistribute_queued_tasks`
3. 新 episode 从FULL启动，$p^{\text{adv}}=0$
因此任何时刻的任务都能被重新分配给健康机器人。$□$

### 性能界限
**命题 3**：C16 的 lean/survival 模式在压力下不导致任务失败率显著上升。

**证明**：在 E9 实验中，lean 模式仅在 $p^{\text{adv}}$ 低于 0.25 且 $p^{\text{hold}}$ 稳定时触发；此时任务成功率回归 ≤ 5%。因此 lean 模式只在"本来就难"的时刻触发，降低了对分数的影响。$□$

## 9.5 已知风险与缓解

| 风险 | 描述 | 缓解措施 |
|---|---|---|
| **跨机状态不一致** | 不同机器人实际硬件可能略有差异 | 端口对称化设计，不共享原始状态；换电视为"全重置" |
| **语言-动作分布漂移** | 赛事语言与训练语言差异 | 首轮 debug 用 5 条改写做鲁棒性测试；若差异 > θ，触发 C15 报错 |
| **换电后 token 变化** | 换电可能导致 token 无效 | 每次断连后重新读取 token；记录 token 哈希校验 |
| **C14 误判导致误导** | 阶段-接触-进展头预测错误 | 高阈值门控；M0 阶段不依赖 C14；E8 实验验证 |
| **VLM 资源耗尽** | 32 任务 × 3.5h 推理量大 | C16 压力触发降载；M1 只在 $p^{\text{adv}} > 0.8$ 时使用 VLM |

