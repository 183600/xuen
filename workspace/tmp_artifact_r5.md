# 产物区（UniBot 主题 · 第 5 轮迭代 v6 · 检索/分析日期 2026-12-24）

> 承接 r4/v5；本轮增量：灵感词「动态避障」「长期记忆」→ 新增 C18 动态风险场与安全滤波、C19 证据索引长时程记忆；更新 C15/C11/C16/C5/C14/C17；复用同日 r4 本地快照并新增本地回放探针（`exp/unibot_r5_dynavoid_memory.py` → `exp/unibot_r5_dynavoid_memory_results.json`）。无新外部联网事实，不改变官方榜单/规则结论。

## 0.020 执行摘要（先看 10 行）

1. **主推不变**：C15 共享 DST 信念头 + C11 SceneKeeper-DM；`UnifoLM-WLA-1.0-Base` 仍是唯一在线底座候选；C16 合规外壳与 C17 离线合约仍是支撑。
2. **「动态避障」的落点是 C18（确定性风险场+安全滤波，P0 支撑）**：UniBot 底盘几乎不动（base vx/vy std ≤0.00336/0.00143），动态风险来自人手/外部闯入、任务内运动物、双臂近距（7.35% 帧 <0.15 m）与 1 秒陈旧 chunk（p95 位移 17.7 cm）。
3. **静态 `action_chunk_size` 是新增硬约束**：README §1/§3 中 `T_a` 由 metadata 静态声明；反应预算表显示 `T_a=30`/1000 ms 对 0.25–1.0 m/s 障碍移动 0.25–1.0 m，全部超出 0.15 m 安全缓冲；`T_a=8` 在 1 m/s 失守；`T_a=4` 勉强全档通过；`T_a=1` 安全但调用×30。E2/E7 必须实测并决定小 `T_a` 或保守策略。
4. **安全 hold ≠ 零动作**：r4 每任务包络审计零动作违反率 joint 53.53%/ee 69.05%；本轮 32 任务并集包络下“保持当前状态目标”违反率 joint 6.53%/ee 3.81%（零动作 joint 0%/ee 100%，说明包络口径敏感）。C18 的 hold 必须用当前状态/EE 位姿目标并过速率限制/回差，避免抖振触犯 §6。
5. **「长期记忆」的落点是 C19（事件级情景记忆，挂 C15/C11）**：本轮负结果排除了两个直觉方案——原始历史 1→60 帧预测未来 1 秒 EE 位移 CV RMSE 从 0.0424 反而升到 0.0549；原始状态最近邻检索 RMSE 0.0543 差于均值 0.0461/零 0.0459（仅 2/12 任务略优）。
6. **因此 C19 = 结构化事件索引 + 小容量摘要/循环状态**：阶段切换、抓取/放置、失败/重试、障碍事件、物体位置更新、模式切换；每条带 `evidence/source/confidence`；episode 级、reset 清空、多端口隔离；跨 episode 可变记忆默认禁用待书面确认。
7. **长时程需求有数据支撑**：平均 episode 6.22/16.25/37.57 s（min/median/max），180 s 为最大平均时长 4.79×；携带阶段 median 最长 5.85 s、p90 最长 10.47 s；单 episode 闭合事件最多约 8 次；`T_a=30` 时每 episode 只有 6–38 次决策（中位 16）。
8. **C5/C18 联动**：安全滤波需足够小的决策/反应粒度；不能动态缩短 chunk 时只能选小静态 `T_a` 或预判提前量 + 限速；同时要压住调用频率上升对 p95/jitter/§6 的影响。
9. **C18 默认确定性、不新增在线学习模型**：用几何/运动学/双目（右头相机可作确定性视差来源，待 E1/E2 核对内外参与合规）；若要学习风险/人手检测，必须并入 WLA 同一 checkpoint/前向。
10. **最大风险**：小静态 `T_a`（4–8）与 WLA 6B 延迟/并发/§6 稳定性直接冲突；若 GPU/服务压测不过，安全与吞吐两难。

## 0.021 本轮新增证据卡（本地复算，2026-12-24）

| 编号 | 来源 | 本轮事实 | 对设计的影响 |
|---|---|---|---|
| F11 | `exp/unibot_r5_dynavoid_memory_results.json`（`exp/unibot_states/*.npz` 12 任务状态语料） | 134 个连续片段/20,865 帧：双臂 EE 距离 min 0.0798 m、p05 0.1415、p50 0.2932、p95 0.5322；<0.15 m 占 7.35%、<0.20 m 占 14.72%；EE 速度 p50 0.046、p95 0.318、p99 0.506、max 1.026 m/s；30 步位移 p50 0.039、p95 0.177、p99 0.238、max 0.300 m，>0.15 m 占 8.99% | C18 需要双工作区/双臂间距与陈旧 chunk 风险；1 s chunk 位移常超 15 cm 缓冲 |
| F12 | 同上 + README §1/§3 | 静态 `T_a` 反应预算：`T_a=1/4/8/30` → 延迟 33.3/133.3/266.7/1000 ms；对 1.0 m/s 障碍位移 0.033/0.133/0.267/1.000 m；`T_a=30` 在 0.25 m/s 也超 0.15 m 缓冲；`T_a=4` 全档 <0.15 m 但 1 m/s 余量仅 1.7 cm | E2/E7 必须验证 `T_a` 是否可动态/截断；默认保守选小静态 `T_a`，并压测调用开销 |
| F13 | 同上 + `profile_summary.json` 包络 + r4 零动作审计 | 并集包络下“保持当前状态”违反率 joint 6.53%/ee 3.81%；零动作在并集包络 joint 0%/ee 100%，但 r4 每任务包络零动作违反率均值 joint 53.53%/ee 69.05% | 不能把零动作当安全 hold；安全目标须基于当前状态/EE 位姿与任务包络；包络需按任务族/状态条件化并审计 |
| F14 | `exp/unibot_r5_dynavoid_memory_results.json`（历史窗口消融） | 预测 30 步双臂 EE 位移，历史窗口 1/5/15/30/60 帧（0.033/0.167/0.5/1.0/2.0 s）5 折按片段 CV RMSE = 0.0424/0.0436/0.0446/0.0455/0.0549；样本 1633→901；均值基线 0.0465→0.0433 | 原始长历史无益；“长期记忆”不能靠堆帧；C19 必须事件结构化/学得摘要 |
| F15 | 同上（情景最近邻检索） | 12 任务 leave-one-segment-out：原始状态 NN 检索聚合 RMSE 0.0543 vs 均值 0.0461 vs 零 0.0459；仅 HangCup（0.0511 vs 0.0582）、SpellRobot（0.0341 vs 0.0367）略优，10/12 变差 | 禁止把原始状态 KNN 当在线记忆；只能作离线诊断/候选，且需训练/蒸馏与证据校验 |
| F16 | `profile_summary.json` + `exp/r4_hier_mobile_results.json` | 平均 episode 6.22/16.25/37.57 s（min/median/max；p90 25.78）；180 s ÷ 最大平均 = 4.79×；carry median 最大 5.85 s、p90 最大 10.47 s；close events/ep 最高 8.0；`T_a=30` 时决策数 6–38（中位 16） | C19 需要跨多秒/多阶段的事件记忆；C5 小 `T_a` 会增加决策数但缓解长程漂移 |
| F17 | 同 r4 `r4_hier_mobile_results.json` + 挑战 README §2 | base vx/vy std 最大 0.00336/0.00143、yaw std 0.01175、height std 0.02494；waist std 和最大 0.18253；接口有 `cam_left_high`+`cam_right_high` 双头 RGB，WLA G1 配置仅用左头+双腕 | 动态避障不是底盘导航；右头可用于确定性双目几何（待内外参/合规确认），但不能凭空假设标定 |
| F18 | 挑战 README §1/§3/§4/§5/§6 + r4 结论 | `action_chunk_size` 为 metadata 静态字段；多端口 N_ports 状态隔离；`reset()` 清 episode 状态；§6 记录延迟/变异性/动作统计规律；单模型；在线禁用外部 LLM | C19 默认 episode 内、跨 episode 需审批；C18 安全滤波需平滑守 §6；静态 `T_a` 约束 C5 |

## 0.022 创新点清单 v6

状态：**★主推** / **○候选/支撑** / **↓降权**。新增 C18（支撑 P0）、C19（候选）；更新既有项。

### 0.022.1 新增详卡

| 点 | 动机与与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 主要风险 |
|---|---|---|---|---|---|
| **C18 动态风险场与安全滤波 ★（P0 支撑，并入 C16/C5/C11）** | 之前 C16 只做幅值/NaN/延迟安全，未回答“人手/运动物闯入 + 1 s 陈旧 chunk + 双臂近距”的动态避障；差异：加入几何/运动学风险场、TTC、反应预算、速率受限安全 hold/回撤与恢复，默认确定性不新增在线模型 | 高：EE/关节/腰部状态可得；双目视差/时序差分/运动学可确定性实现；CBF/风险门控纯 CPU；若加风险头可并入 WLA 同 checkpoint；可用回放+合成注入评估 | 0 GPU（确定性版）；1 工程师 1–2 周；右头/双摄像头标定与同步验证；少量回放/注入数据 | ① 锁定安全缓冲/代理半径/URDF 近似；② 实现状态->EE 代理与风险 Streaming；③ TTC/风险门限+回差；④ 安全滤波（速率限幅、hold 当前态、受控回撤、平滑恢复）；⑤ 与 C5 `T_a`/截断联动；⑥ C11 模式表加避让/保持/回撤/恢复；⑦ E10 合成注入+回放审计；⑧ §6 平滑度指标 | 误报导致成功率下降/动作抖振；阈值未标定；静态小 `T_a` 导致延迟爆炸；右头深度噪声；安全壳可能被视为第二个学习模型（确定性则否） |
| **C19 证据索引长时程记忆 ★（候选，挂 C15/C11）** | 之前 C11 有“记忆层”但未定义；C15 只有逐 chunk 信念；差异：显式分工作记忆/情景事件记忆/任务先验三层；事件 schema 化、带证据与置信；拒绝原始帧堆叠与原始 KNN（本轮负结果）；episode 内默认、reset 清空 | 中高：先做离线事件标注/回放；在线可用小容量符号表+低维摘要（并入 C15/WLA 同 checkpoint 的 GRU/小头）；无需在线 LLM；C17 离线生成事件 schema/谓词 | 1 GPU·天级回放/小头训练；C17 合约；事件日志；12 任务状态/轨迹回放；无额外真机 | ① 定义 event schema（阶段/接触/放置/失败/重试/障碍/物体位置/模式）；② 从轨迹+视觉+C17 合约生成带置信事件；③ 回放评测事件召回/精度与恢复收益；④ 将事件摘要接入 C15 b_t 与 C11 触发；⑤ episode reset 清空/多端口隔离；⑥ 仅保留有效事件，低置信转测试候选 | 事件幻觉/标签噪声；记忆容量与延迟；跨 episode 违规风险；原始记忆无收益（本轮 F14/F15）；视觉确认不足时误记 |
| **C15 共享 DST 信念头 ★（主推，增风险/记忆摘要）** | 保持 WLA 同 checkpoint 内辅助头/轻头；差异：状态输出增加 `risk/obstacle` 与 `memory_summary`（来自 C19 事件摘要）低维向量；训练标签含事件/阶段/风险；仍 32 任务共享，禁止每任务路由 | WLA 特征 + GRU/2 层 transformer（≤30M）；冻结特征先训再并入；C19 事件摘要与 C15 同前向或确定性拼接；E9 零真机可判 go/no-go | 32 数据集 169h/33,276 eps（r4 口径）；单 24GB 微调；头训练 20–50 GPU·h；E9 约 30 GPU·h | ① E1 事件/风险标签；② 冻结 WLA 特征训头；③ E9 测相位/步骤/事件/风险指标；④ 消融 C19 摘要与 C18 风险；⑤ 并入同一 checkpoint/蒸馏；⑥ 真机调试验证 | 标签噪声；WLA 特征是否含足够几何/动态信息；辅助头被认定第二模型（需同前向/书面确认）；小 `T_a` 下特征刷新频率与延迟 |
| **C11 SceneKeeper-DM ★（重构，增避让/记忆触发）** | 保留 TOD 五层与 SMDP；差异：记忆层由 C19 事件驱动；模式库增加避让/保持/回撤/恢复；触发来自 C15 信念（卡死/接触/风险）+ C19 事件；仍去除 found34 式逐任务阈值/32 路由，手写只留确定性安全壳 | 确定性查表/共享模式；无独立神经网络；E5 回放 + found34 live flights 仅诊断；与 C18 安全滤波串联 | 1 GPU·天回放；found34 live flights（CC-BY-4.0、31 eps，仅诊断）；事件日志 | ① 定共享模式（正常/重定位/重抓/避让保持/回撤/恢复）；② 定事件与模式映射；③ E5 回放误报/切换/恢复；④ 接 C5/C14/C18；⑤ 上线走 C16 审计 | 模式抖动；事件误触发；人工干扰误判；记忆污染；live flights 只许 eval，许可待确认 |
| **C5 chunk/静态 T_a/延迟预算 ↑（扩展）** | 之前只谈 30 步 chunk 与 180 s；差异：纳入 `action_chunk_size` 静态声明与动态避障反应预算；`T_a` 成为安全变量；支持截断/小 `T_a` 校准 | 需实测 metadata 静态性/是否允许截断；WLA 可输出/重切 chunk；小 `T_a` 增加调用频率需批处理/缓存；E7 基准 | 1 GPU 基准日；CUDA/服务压测；回放数据 | ① 验证 `T_a` 可否变化/截断；② `T_a=1/4/8/15/30` 压测 p95/jitter/吞吐/成功率/安全；③ 结合 C18 反应预算选任务族配置；④ 异常时 C18/C16 平滑 hold；⑤ 180 s 预算分档 | 静态 `T_a` 改不了则只能小 `T_a`/保守；小 `T_a` 延迟抖动/调用过载；大 `T_a` 安全失守；§6 惩罚 |
| **C14 同模型候选选择 ★=** | 维持同模型 K=2/4 候选；差异：C15 重排 + C18 风险/安全可行性过滤；所有候选都高危则降级安全 hold；不跨模型 | 同一 WLA 多采样/前缀；批处理；风险评分确定性 | 1 GPU 基准；K 倍开销；原接口不变 | ① 统计候选多样性/风险；② 用 C15 b_t + C19 摘要重排；③ `T_a`/K 组合压测 p95；④ 失败回退 K=1/安全 hold | 6B 下 K 倍延迟与 §6 抖动；候选相关；风险过滤过度保守 |
| **C16 合规即构造 PolicyService ★（P0，增 C18/C19 审计）** | 原 C16 管单模型/延迟/动作/许可/证据；差异：增加 C18 风险监控、hold/retract 正确性、反应预算、平滑度，以及 C19 事件日志/证据/记忆隔离；9 项 conformance+扩展 | 纯 CPU/Python 包装；确定性安全滤波；事件日志；端口隔离；无需新权重 | 0 GPU；1 工程师周+；CPU/日志盘；原接口不变 | ① fork 模板跑 9 测试；② 单 checkpoint manifest；③ 端口隔离 reset/历史/记忆；④ 延迟 p50/p95/p99/jitter+动作统计；⑤ 风险场/安全滤波/平滑 hold；⑥ 事件证据链+自评；⑦ 许可/版本账本；⑧ CI 回归 | 淡出性能；安全阈值过严；日志/证据开销；跨 episode 记忆误用；模板无 LICENSE |
| **C17 离线任务合约编译器 ○（扩展）** | 原 TCC 生成阶段/谓词/测试；差异：合约增加 `safety_invariants`、`dynamic_entities`、`memory_events`、`phase_evidence`；仍离线、不进 get_action、不用在线 LLM | 本地 GPU LLM+VLM；JSON schema+规则；32 任务批处理；轨迹/视觉/官方文本三重校验 | 1 张本地 GPU×1–2 天；无真机；不进入提交镜像 | ① 扩合约 schema；② 输入 phrase/演示/T06 细则；③ 生成 32 份 v0；④ 标 `source/confidence`；⑤ 人审与轨迹校验；⑥ 只高置信喂 C15/C11/C18/C19 | 幻觉；31 任务无官方细则；动态/记忆谓词不可执行；生成文本不可当真值 |

### 0.022.2 保留/降权点（压缩）

| 点 | 变化与要点 | 主要风险 |
|---|---|---|
| **C1 数据/版本/许可侦察 ★** | 保留；新增风险/记忆统计、右头相机内外参/同步、`action_chunk_size` 语义、32 数据集 license/revision 全审 | 478 全下成本；license 不明；版本漂移 |
| **C2 背景/外观泛化 ○** | 保留；可增干扰物/遮挡变体用于 C18 检测鲁棒性 | 变体过易/难；Sim2Real 差 |
| **C3 RL 残差 ↓** | 维持候补；仅在 E2 微调后做离线 action-expert 残差/偏好，不做在线 RL | 成本高；奖励投机 |
| **C6 指令鲁棒性 ↓** | 保留“留出转述评测”；补动态/障碍/记忆措辞测试，不做大量同义增强 | 过拟合；官方措辞未知 |
| **C9 世界模型 ↓** | 维持不独立建；用 WLA 内部特征；C18 用确定性几何，不做独立视频模型 | 重复计入；延迟 |
| **C12 仿真复刻 ○** | 低优先，仅 E3 缺口；C18/C19 优先做真实回放/合成注入而非仿真复刻 | Sim2Real；投入产出低 |
| **C13 EvalBandit ★** | 保留；arms 增加 `T_a`/安全阈值/事件记忆开关；强调规则快照/只报不隐藏 | 时段稀少；方差误判；规则修订 |

## 0.023 主推方案 v6 架构

```
                         PolicyService（每端口一实例，状态/记忆隔离）
obs(4 cams+state+lang) ─▶ C16.validate / RGB规整 / token / 状态隔离
                         ├─▶ C18 风险前端（确定性）:
                         │     右头双目/时序差分/运动学 → 动态实体 μ,ν
                         │     risk R、TTC、反应预算(T_a)
                         ├─▶ WLA adapter（3 cam 或 4 cam 待 E2）:
                         │     images: left_high→head_left, wrist_left/right
                         │     state 43D→unified 60D; action ee21D→WLA
                         ├─▶ WLA-1.0 单 checkpoint（同模型/蒸馏）
                         │     ├─ 特征/辅助头 → C15 DST b_t
                         │     │    + risk/obstacle + memory_summary
                         │     └─ 同模型 K 候选 → C14
                         ├─▶ C19 事件记忆（episode 内，reset清空）
                         │     写: 阶段/抓取/放置/失败/重试/风险/
                         │          物体位置/模式切换 (evidence+conf)
                         │     读: 按阶段/实体/风险 → 摘要给 C15/C11
                         ├─▶ C11 SceneKeeper-DM:
                         │     共享模式库: 正常/重定位/重抓/避让保持/回撤/恢复
                         │     触发: C15 b_t + C19 事件 + C18 风险
                         ├─▶ C5 静态 T_a 选择 + chunk 重切/截断 + 180s 预算
                         └─▶ C18/C16 安全滤波/平滑 hold/回撤/恢复
                               → 速率限制/回差/包络/NaN监控
                               → pack(action, token) + 事件/证据/延迟日志

离线（不进入 get_action）:
  E1 数据/许可/版本/相机标定 ─▶ C17 TCC（离线LLM: 合约/事件schema/测试）
       ─▶ C15 标签提案 / C19 事件候选 / C18 不变量 / C16 测试
  found34 live flights（CC-BY）─▶ 仅 E5/E10 诊断回放
  C17 离线 LLM 输出标 source/confidence，不得直接当真值
```

### 0.023.1 C18 伪代码（确定性安全滤波）

```python
# 每个 chunk 边界 t_b 调用；T_a 来自 metadata（静态，默认小值候选）
def get_action(obs):
    state = parse_state(obs)                    # joints, ee L/R, gripper, waist
    if t_b == 0:                                # episode reset
        memory.clear_episode(); c18.reset()

    entities = c18.detect_dynamic(obs)          # 确定性双目/时序差分/运动学
    risk = c18.risk_field(state, entities, T_a) # R, min_TTC, min_dist
    proposal = wla.sample(state, obs, K=K)      # 同模型候选
    b_t = wla.aux_head(state, obs, memory.summary(b_t=...))  # 同一 checkpoint
    if c19.event_trigger(state, b_t, risk):
        c19.write(events_from(state, b_t, risk))   # energy/evidence gated

    action = c11.select_or_modify(proposal, b_t, c19.events, risk)

    if risk.high or action.escaping_envelope:
        target = safe_hold_or_retract(state, entities)  # 当前状态目标，不是零
        action = smooth_blend(prev_action, target,
                              max_acc=..., max_jerk=..., hysteresis=...)
    action = sanitize(action)                   # finite, bounds, rate, shape
    c16.log(risk=risk, T_a=T_a, latency=..., action_stats=...,
            events=c19.export_evidence())
    return pack(action, token=TOKEN)
```

- **安全 hold 目标**：`ee_target = current_ee_pose`、`joint_target = current_joint_state`、`gripper_target = current_gripper_state`（不是全零）；在动作包络/速率限制/回差下执行；恢复时按 `ramp` 回到提案动作。
- **风险门控**：`if min_TTC < tau_ttc or R > R_th`: 保持/回撤。回撤方向取远离障碍预测最近点/沿障碍速度反方向，且不得进入另一臂/机身边界；不确定时只做保守 hold。
- **平滑**：内部状态 `prev_action`；每步变化率限制；门限滞回；最小保持时间防抖；所有触发/退出写入证据日志供审计。

### 0.023.2 C19 内存模式与伪代码（事件契约）

```json
{
  "schema": "unibot.event.v1",
  "episode_id": "port-local-int",
  "events": [
    {
      "t_frame": 312,
      "t_sec": 10.4,
      "type": "grasp_closed|grasp_open|phase_change|place_attempt|place_success|failure|retry|obstacle_intrusion|obstacle_clear|object_moved|mode_switch",
      "entities": ["red_block", "left_gripper", "human_hand"],
      "phase": "pick|carry|place|recover",
      "evidence": {"kind": "state|vision", "ref": "frame_id/segment_id", "summary": "..."},
      "source": "trajectory|vision|contract|manual",
      "confidence": 0.0
    }
  ],
  "capacity_events": 32,
  "reset_policy": "clear_on_reset",
  "cross_episode_persistence": false
}
```

- **写入触发**：C15 相位跳变、夹爪状态翻转、C11 模式切换、C18 风险触发/清除、重试/失败事件、物体位置更新；仅高置信/可验证事件写入；低置信放日志不干预决策。
- **读取**：按当前阶段/实体/风险检索最近相关事件；输出小维 `memory_summary`（如阶段掩码、最近抓取结果、失败计数、物体位置/存在性、障碍历史摘要）与 `event_refs` 供 C11 查表；不直接输出动作。
- **容量与清理**：最多 32 条/摘要固定维度；`reset()` 清空；端口本地不共享；日志证据可另存但不得跨端口/跨 episode 用于在线决策。
- **训练/集成**：先在离线轨迹上生成事件标签与回放收益；若有效，将状态摘要接入 C15 辅助头/同 checkpoint，或在 C11 用确定性表；不做独立在线学习模型。

### 0.023.3 更新后的接口/合规契约

| 项 | 约定/证据 | 本轮处理 |
|---|---|---|
| `action_chunk_size` | metadata 静态 int；每次返回 `(T_a,…)`（README §1/§3） | 假定静态；E2/E7 实测是否可截断/变长；默认按 `T_a∈{4,8}` 候选压测，1 安全但成本高，30 不满足动态预算 |
| 4 相机/右头 | 官方 obs 4 路 RGB `[480,640,3]`；WLA 用左头+双腕 | 右头可作确定性双目/占据几何输入（待 E1/E2 标定）；WLA 4 路需改角色+重训，不能仅改 key |
| hold 目标 | 状态保持非零动作；并集包络 hold 违反率低但非 0 | C18 hold=当前状态/EE；保存 prev_action；任务族包络/URDF 验证；平滑恢复 |
| 记忆合规 | reset 清 episode 状态；N 端口状态隔离；单模型 | C19 episode 内、端口本地、reset 清空；跨 episode 可变记忆需书面批准，否则禁用 |
| 安全壳合规模 | 在线只允许一个 checkpoint；不得混合多模型 | C18 确定性几何/规则，不训练第二模型；若学风险头则并入 WLA 同一 checkpoint/前向；向组委会留档确认 |
| 延迟/规则 §6 | 记录 p50/p95/p99、jitter、动作统计规律 | C16 日志 + C18 平滑/回差；E7/E10 测小 `T_a` + 滤波是否引起抖动/不规则 |

## 0.024 Go/No-Go 门槛（v6，新增 G6–G8）

- **G1（E2 WLA 适配）**：原 G1（Mock/9 conformance/颜色/3v4 路/p95≤200ms 且 p95−p50≤50ms/N 端口并发）保留；新增确认右头标定/同步与 `T_a` 语义。
- **G2（E9 C15）**：原相位/步骤门槛保留；新增事件摘要/风险头是否能改善相位/步骤且不增 p95。
- **G3（E5 C11）**：误报<5%、状态机一致率>80%；新增避让/恢复模式回放不抖振。
- **G4（E8 C14）**：K 候选净增益>0 且不牺牲 p95；新增风险过滤后不误杀可用候选。
- **G5（C16）**：原安全包络/误杀门槛保留；新增 hold/retract/平滑度日志完备。
- **G6（C18 动态反应预算）**：在 E10 合成注入/回放中，选定静态 `T_a` 下对 0.25/0.5/1.0 m/s 障碍的安全缓冲失守率为 0（或 TTC 告警提前量足够）；安全滤波触发不导致动作统计规律性显著恶化（E7/§6 指标）。不达标则降 `T_a`/降速/加提前量；仍不行则 no-go 动态避障只保留安全 hold。
- **G7（C19 事件记忆）**：离线事件回放召回/精度达约定阈值；在相同 `T_a` 下不增加 p95>10%；记忆事件导致的决策错误率可控。若无正收益，**退回 C15 工作记忆 only，不加事件记忆**。
- **G8（合规）**：单 checkpoint/同前向证明、无跨 episode 可变状态、端口隔离测试、许可/版本账本齐全；未拿到书面确认的边界按最严解释实现。

## 0.025 实验计划 v6（E1–E11，先零真机）

| 编号 | 实验 | 产出/判据 | 依赖 |
|---|---|---|---|
| E1 | 数据/许可/版本审计；补登录后官方细则；右头相机内外参/同步；`action_chunk_size`/包络定义核对；C17 合约 schema v1（+动态/记忆） | 32 license/revision 表；相机/动作对照表；许可账本；官方/第三方/inferred 标签；事件 schema v1 | 无 |
| E2 | **WLA 适配 spike + `T_a` 语义验证**：颜色通道、3/4 路、右头深度可用性、pivot、p95、并发、24GB 微调；测静态/截断可能性 | G1/G6 前置；WLA vs 备选打分卡；`T_a` 候选表 | E1 部分 |
| E3 | C12 仿真复刻（仅 E1/E2 暴露缺口；SpellRobot 试点） | Chamfer/重投误差；no-go 即停 | 无 |
| E4 | 变体生成器 v2：5 类泛化×每任务≥2；加遮挡/干扰物/动态扰动变体 | 变体库；转移统计 | E1 |
| E5 | SceneKeeper-DM 回放+SMDP；含避让/保持/回撤/恢复模式；found34 live 仅诊断 | 误报<5%、一致率>80%（G3） | E4 |
| E6 | EvalBandit dry-run + 提交日历 + C16 CI（含 9 conformance+扩展） | arms（含 `T_a`/阈值/记忆开关）；9 测试全过 | E2/E1 |
| E7 | **chunk/延迟/反应校准 v3**：`T_a=1/4/8/15/30` 下 p50/p95/p99/jitter/吞吐/动作统计；180 s；合成障碍注入 | G6 前置；每任务族 `T_a`/安全阈值表 | E2 |
| E8 | C14 同模型候选选择 + 风险重排（K=1/2/4；C15 b_t；C16 限流） | 净增益/p95/G4 | E2/E9 |
| E9 | **C15 DST 离线可行性**：WLA 特征+小头+风险/记忆摘要；C17/C19 标签；初训+消融 | 相位>70%、步骤相关>0.6（G2）；事件/风险增补是否有效 | E1/E2 |
| E10 | **C18/C19 对抗与安全测试**：人手/运动物合成注入（速度/路径/遮挡）；NaN/缺失相机/超时/并发串状态/动作突变；hold/retract 平滑；事件回放/记忆污染 | G6/G7/G8；安全包络回放；动作统计规律性 | E2/E4 |
| E11 | C19 离线事件标注与记忆回放（用 C17 合约+轨迹/视觉证据；负结果留档） | 事件召回/精度；恢复/重试收益；低置信不进在线 | E1/E9 |

## 0.026 资源与算力估算（计划值，需 E2/E7 实测修正）

| 项 | 估算 | 说明 |
|---|---|---|
| 数据 | 32 数据集约 169 h/33,276 eps（r4 口径；r4 profile 为 33,276 eps/18.28M 帧） | 只下合集 32；478 池按任务族抽样 |
| WLA 适配/压测 | 单 24 GB 可微调；小 `T_a` 下调用次数×4–30，必须测吞吐/显存/并发 | 6B 权重 + 多端口需服务压测；`T_a=4/8` 优先 |
| C15 头 | ~20–50 GPU·h（冻结特征）+ E9 ~30 GPU·h；含风险/记忆摘要另计 | 并入 WLA 联合训练另计；避免独立权重上线 |
| C17 离线 LLM | 1 张本地 GPU×1–2 天 | 本地开源权重；禁止在线 API；输出校验 |
| C18/C16/C19 | C18/C16 确定性：0 GPU，约 1–2 工程师周（规则/安全滤波/日志/CI/事件回放） | 若加学习风险头：额外小 GPU·天并须并入同一 checkpoint |
| 真机 | 调试通道 10 eps/任务/日；计分每日 1 时段 | 先离线/合成注入，再做真机验证 |

## 0.027 风险与开放问题（v6）

| 风险 | 影响 | 触发/缓解 |
|---|---|---|
| 小静态 `T_a` 与 WLA 6B 延迟/并发冲突 | 高：安全、180 s、§6 互斥 | E2/E7 压测；批处理/加速/共享后端；若不行降级安全 hold/保守低 T_a；重估底座 |
| 动态风险误报/漏报 | 高：误停降成功率、漏检危险 | E10 合成注入+回放调阈值；回差/平滑；低置信只提示；C16 审计误杀率 |
| 右侧双目/标定不确定 | 中高：深度几何误差 | E1/E2 核对内外参/同步；无标定则退回时序差分/运动学 |
| 安全滤波触发 §6 不规则 | 中高：可信度风险 | 速率限制/回差/最小保持/渐进恢复；E7 统计延迟/动作规律性 |
| 记忆事件幻觉/污染 | 中高：错误触发恢复 | C17 三重校验；source/confidence；低置信不进在线；E11 回放门控 |
| 记忆跨 episode 合规灰区 | 高：可能被视作作弊/泄漏 | 默认 reset 清空、端口隔离；书面确认前禁用；G8 审计 |
| 原始历史/KNN 无效（本轮负结果） | 中：伪方案浪费 | 禁止堆帧/原始 KNN 在线；只做事件摘要/学得记忆；G7 no-go 可退回 |
| 辅助头/安全壳被认定多模型 | 高 | 同 checkpoint/同前向/蒸馏；C18 默认确定性；书面询问留档；最严解释 |
| 官方得分点表/登录墙未解 | 中 | r3/r4 快照可用；E1 注册留档；不声称今日重取 |
| 许可/第三方数据 | 中 | 许可账本；found34 live 仅 eval；不擅自再分发 |
| 安全壳过度保守 | 中 | 只在风险/包络越界触发；回放调阈值；E10 监控误杀 |
| 规则修订 | 中 | EvalBandit 快照/可重算；关注官方公告 |

## 0.028 来源与本地产物（本轮无新外部联网；外部事实复用 r4 同日快照）

**本轮本地产物**
1. 复算脚本：`workspace/exp/unibot_r5_dynavoid_memory.py`
2. 复算结果：`workspace/exp/unibot_r5_dynavoid_memory_results.json`
3. 输入状态语料：`workspace/exp/unibot_states/*.npz`（12 任务，random/contig）
4. r4 取证快照：`workspace/rounds/unibot_r4_intel/`（README.md、profile_summary.json、analysis_basic.json、stats/*.json、info/*.json、interface_alignment_r5.md）
5. r4 层次/移动分析：`workspace/exp/r4_hier_mobile_results.json`、`workspace/exp/r4_hier_mobile_analysis.py`
6. r4 臂并发/动力学：`workspace/exp/unibot_r4_arm_concurrency_results.json`

**外部来源（沿用 r4 2026-12-24 快照；未新增联网结论）**
7. 官方榜单：https://unibot.unitree.com/leaderboard_data.json （r4 存档 44,950B，SHA-256 `a2552742af9a614370168afda0398512cf305ed11a47b8d43a4a544de07e2dfd`）
8. 官方挑战页：https://unibot.unitree.com/challenges.html
9. 官方提交仓库与 README §1–§6：https://github.com/unitreerobotics/unibot_submission
10. 官方 issue #1（9 项 conformance）：https://github.com/unitreerobotics/unibot_submission/issues/1
11. UnifoLM-WLA：https://github.com/unitreerobotics/UnifoLM-WLA ；WLA-1.0-Base：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
12. HF 数据集/合集：https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset ；HangCup 示例：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup
13. found34 参照：https://github.com/palontologist/unibot-muscle-memory ；live flights：https://huggingface.co/datasets/palontologist/found34-unibot-live-flights （CC-BY-4.0，仅诊断）
14. 主手册/FAQ：飞书链接仍为登录墙（r3/r4 结论）；E1 需登录后复核每任务评分点、N 机数、相机物理布置

> 说明：F11–F16 为本轮本地状态语料/合成投影，不是真机评测或官方成绩；所有阈值（0.15 m、`T_a`、安全代理半径）均为待 E2/E7/E10 标定的计划值，不可当作已证实规则。

## 0.029 本轮一句话押注

**本轮最值得押注 = 在不换主推（WLA 单 checkpoint + C15 共享 DST 信念头 + C11 SceneKeeper-DM）的前提下，把「动态避障」落成确定性 C18 风险场/安全滤波并让 C5 用反应预算选择小静态 `T_a`，把「长期记忆」落成 C19 事件级情景记忆（拒绝原始帧堆叠与原始 KNN），再用 C16 的延迟/平滑/证据/许可硬门和 G6–G8 校验；先做 E2/E7 的 `T_a` 与延迟压测、E10 的合成注入回放和 E11 的事件记忆回放，再决定是否把 C18/C19 并入同一 checkpoint 上线。**
