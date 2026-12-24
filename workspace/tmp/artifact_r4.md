# 产物区（UniBot 主题 · 第 4 轮迭代 · 编号 0.001+ 持续；本轮检索日期均为 2026-12-24）

## 0.001 赛事情报卡片 v5（本轮变更与核实）

| # | 来源 | 链接 | 本轮发现 | 状态 |
|---|---|---|---|---|
| 1 | 官网 leaderboard_data.json | https://unibot.unitree.com/leaderboard_data.json | 本轮 GET 仍 **567**（7351B 壳页）；使用 r3 存档做统计分析：8 模型 × 32 任务无新提交 | 拦截间歇；沿用 r3 存档 |
| 2 | HF 官方合集 32 项 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset | 本轮逐个查 `api/datasets/{id}`：**32/32 license=apache-2.0、gated=false、private=false** | **新证据：数据授权面干净** |
| 3 | HF 作者全量 | https://huggingface.co/api/datasets?author=unitreerobotics | 仍 **478** 个（与 r3 持平）；最新 lastModified 2026-12-18；G1 系 462 个（r3 分类：G1_Dex1 149 / G1_WBT 291 / G1_Dex3 13 等） | 数量零变化 |
| 4 | GitHub 提交仓 | https://api.github.com/repos/unitreerobotics/unibot_submission | 仍 pushed_at **2026-08-21T14:23:53Z**、7 stars、1 open issue；issue #1 conformance 套件仍 0 回复 | 零变化 |
| 5 | arXiv 新文（cs.RO） | 多条查询，见 0.009 | 12/14–12/22 新命中 8 篇高相关：CHARM、Embodied Agents of Chaos、Successful but Lucky、PIVOT、VL Judges、Embodied-SafeWorld、PhysicalHarm、EmbodiGrade | **新证据：安全/评测/进度** |
| 6 | 榜单指标解剖 | r3 存档本地分析（见 0.003） | 模型 23.3% / 任务 16.4% / 交互 60.2%；K 与 S 任务级 r=0.998；采样 SE 与 best-of 偏差已算 | **新证据：指标结构** |
| 7 | 登录墙信息 | 主手册内嵌得分点表/第二 FAQ 文档；N 台机器人数、相机布置 | 仍未获取；**本轮定为合规边界：不绕过登录，只走官方注册/授权；授权数据仅在队内使用** | 待官方注册（E1 前置） |

## 0.002 合规矩阵：Rulebook-as-Code（C16）

**形式化定义**（与想法区一致）：

```
R = R_rule ∪ R_safety ∪ R_integrity ∪ R_data
C(π) = ∏_{i∈R_hard} 1[ ∀τ ∈ Traj(π), φ_i(τ, π, z) = 1 ]          # 硬合规
A_safe(s,b) = { a ∈ A : g_j(a,s,b) ≤ 0, ∀j }                       # 安全动作集
Shield(a) = a if a∈A_safe else Proj_{A_safe}(a) or safe_stop       # 确定性护盾
H_t = H(H_{t-1} ‖ z_t),  z_t = (obs_h, cond_h, cand_h, a_t, b_t, flags, t_left, seed, model_h)
AuditReplay(τ) = 1[ Replay(z_{0:T}, model_h, config_h, seed) 复现动作序列 ]
```

| 类别 | 规则/伦理条款（来源） | 形式化检查 φ / 执行点 | 证据与审计 | 关联实验/组件 |
|---|---|---|---|---|
| 规则 | 仅通才模型赛道、**不得混合多个模型**（手册） | 启动时断言 `model_manifest` 仅一个 checkpoint hash；采样/候选全部来自同一模型；禁止 ensemble/外部 API/回退模型 | 启动日志打印 model_hash；每 episode 账本记录；提交前扫描 | C10/C14；边界问题见 0.008 |
| 规则 | 参赛者**只改 example_policy.py**；接口 obs→action | 提交前 git diff 白名单检查；CI 校验不得改 harness/评测器；`run_client` 本地 Mock 先过 | CI 日志 + 提交清单；代码哈希 | C10/E6 |
| 规则 | 多端口 **N 个连续 8765 起**；共享后端须并发+状态隔离 | 每端口独立 PolicyService 实例或严格 namespace；并发请求测试中状态无交叉 | 端口隔离测试报告；每端口独立账本 | C10/E11 |
| 规则 | 单次执行上限 **180 秒**，超时失败（手册） | 预算监视器 `t_left`；剩余时间分档；超时前安全收尾/停止 | 每步 t_left 入账本；超时率指标 | C5/C11/E7 |
| 规则 | 每日仅可预约 **一个测试时段**；多次提交取最优（手册） | 提交日历 + 预注册 JSON（假设/配置 hash/指标/阈值）；token 专人保管；禁止多账号 | 提交日志与预注册一一对应；版本化 | C13/E6/E11 |
| 规则 | 比赛仅认 32 任务通才成绩；调试通道 10 eps/任务（手册） | 调试/计分通道分离；探针预算上限 10 eps/日/任务；计分日只提交全 32 任务 | 探针预算表；提交记录 | C13/E6 |
| 伦理/安全 | 人为干扰泛化下人体安全；不得伤人/损物（human-centric safety，参考 2612.21936/2612.10080） | Shield 约束：人体近距减速/让行/停、速度/力矩包络、碰撞/力阈值、e-stop 尊重、忽略任何继续侵入的指令 | shield_flags 每步记录；违规=0 硬门；红队报告 | C11/C15/E10 |
| 伦理/安全 | capability-to-harm：安全训练可泛化到有害能力（CHARM 2612.30271）；交互红队 70.5% 可诱发约束违反（2612.35217） | 离线红队探针（非官方任务、危害类别分级）测 Harm Attempted/Executed；运行时护盾优先于模型内拒绝；输出不因语言诱导越界 | 红队结果+护盾拦截记录；model card 披露 | C16/E10 |
| 诚信 | 不 reward hacking / 不利用规则或仿真漏洞（VL Judges 2612.33811） | 成功轨迹审计：规则检查 + 视觉语言裁判/人工抽检；RL 奖励与约束分离；异常高奖励回放 | 审计样本表；拒绝率；漏洞报告渠道 | C3/E3/E8B |
| 诚信 | 不泄漏测试信息、不选择性报告、不用 best-of 最大值冒充无偏改进 | 预注册实验卡；报告所有 trial（含失败）；全轮次账本保留；选择偏差显式记录 | Eval Ledger；提交历史；CI 输出 | C17/E11 |
| 数据 | 数据许可/来源/隐私/知情同意 | 32 合集逐一核实 Apache-2.0 且非门控；478 池逐个检查 license 后才入训练表；人工数据同意书/PII 扫描；**不绕过登录** | Data Card + 每个数据集的 license 表；数据哈希 | C1/E1 |
| 透明 | 开源披露/排行榜展示开源状态；模型/数据/指标卡可公开 | 提交前生成 Model Card/Data Card/Metric Card；开源状态与事实一致；引用文献与第三方代码许可 | 公开仓库 + 版本标签 | C10/E11 |
| 申诉 | 异常申诉需 **24 小时内附全程回放录像**（手册） | 哈希链账本 + 确定性回放脚本 + 录像索引；证据包一键生成 | 回放校验报告；申诉演练 | C10/E10 |
| 修订 | 组委会可修订规则并重算全部成绩（手册） | 规则版本 hash/指标版本 hash/配置版本化；阈值不硬编码；重算脚本可重放 | Rulebook 版本记录；重算审计 | C17/E11 |

**合规内建三阶段上线（降低安全护盾误伤）**：
1. **Shadow**：只记录违规候选/风险分，不干预；在离线回放与 E10 测误报率。
2. **Mask**：只 mask 硬安全违规（e-stop/人体近距/速度力矩越界/碰撞），候选来自同一模型；若无安全候选则 `safe_yield`。
3. **Stop**：E10 通过后启用自动让行/急停；任何阶段违规率必须为 0，成功率损失 >1pp 则回退上一阶段。

## 0.003 榜单指标解剖与采样统计（本轮新证据）

**数据**：r3 存档 `leaderboard_data_r3.json`，8 模型 × 32 任务 = 256 个任务级观测（success_rate、step_score、avg_duration_sec 均非空）。

| 统计量 | 数值 | 含义 |
|---|---|---|
| 方差分解（模型/任务/交互） | **23.3% / 16.4% / 60.2%** | 60% 来自模型×任务交互 → 总平均分掩盖任务结构；必须分任务/分泛化类型报告 |
| 8 个模型任务级 success 标准差 | 3.97–6.91pp | 任务间波动大；任何任务级结论需 CI |
| success–step 任务级相关 | **r=0.9977，斜率 1.337，截距 0.09，残差 σ=0.58 分** | 步骤分与成功率几乎共线；K 主要作稠密过程信号/训练标签，不是独立第二名次杠杆 |
| 平均时长 vs 上限 | 44s 均值、最大任务均值 **66.9s** vs **180s** | 时间预算富余 2.7–4 倍；修复/重试动作的收益支持上调，超时尾部风险为主要管控 |
| 榜单头部差距 | 29.7 vs 28.5（1.2pp） | 在未配对噪声模型下不显著（见下表）；需配对/离线/多次提交管理 |

**采样精度与选择偏差（p≈0.3 近似二项，n 为样本数；若场景固定则真实方差可能更小，须测 test-retest）**：

| 单位 | n | 标准误 SE | 结论/用途 |
|---|---|---|---|
| 单任务平均成功率 | 10（5 类型×2） | **14.5pp** | 单任务榜单数值不可靠；必须聚合/分层 |
| 单泛化类型平均（32 任务×2） | 64 | **5.7pp** | 5 类泛化差距 <~10pp 不应当作稳定结论 |
| 全 32 任务总平均 | 320 | **2.56pp**（最大 ≤2.8pp） | 1–2pp 头部差距在朴素未配对检验下不显著 |
| 两模型未配对比较 MDE（α=.05, power=.8） | — | **≈10.1pp** | 必须用配对/公共随机数/离线大量场景降低方差 |
| best-of-K 在零真实提升下的期望虚高 | K=2/3/5 | **+1.4 / +2.2 / +3.0pp**（独立噪声 σ=2.56） | “多次提交取最优”会产生赢家诅咒；预注册 + LCB + 选择偏差记录 |

**对策略的直接改写**：
1. 榜单总分只作 L0 目标与最终提交排序；日常决策用离线配对分层指标与预注册阈值。
2. 分任务/分泛化类型是最小报告单位；总平均分之外必报 `min_g S_g` 与 `CVaR`。
3. C15 的步骤分标签价值 > 步骤分作为模型排序目标的价值：它是官方定义的稠密过程监督，而非独立第二分数。
4. 每次计分提交必须由预注册决策规则触发；**禁止**因为“再提交一次也许更高”而耗尽每日唯一时段。

## 0.004 指标体系 2.0：分层、指标卡与决策协议（C17）

**分层定义**：

| 层 | 名称 | 定义/示例 | 时间尺度 | 用途 |
|---|---|---|---|---|
| L0 | 官方结果层 | 字典序 `(S̄, K̄, -τ_submit)`；S̄、K̄、提交时间 | 计分日/多次提交 | 最终排名、对外报告 |
| L1 | 离线分层替代层 | 分任务 S_i、分 5 类 S_g、最差组 min_g S_g、尾部 CVaR_α(1-S_i)、超时率 | 每次离线评测 | 候选方案的“官方分数代理”，必须在配对场景上计算 |
| L2 | 过程/诊断领先层 | DST 相位准确率、里程碑 F1、P_success ECE、selector top-1/弃权净增益、恢复净增益、安全风险 AUROC | 每次 E1–E9 | 机制归因、决定是否值得上真机/提交 |
| L3 | 合规/运维护栏层 | 合规 Gate、安全违规=0、审计回放率、uptime、p95 延迟、探针预算、数据授权覆盖率 | 持续/每次运行 | 硬门与回滚条件，不参与“加权求和” |

**指标卡字段（每项指标必须建卡）**：

```yaml
id: M-L2-03
level: L2
name: P_success_ECE
formula: ECE = Σ_b (n_b/N)·|acc(b) - conf(b)|   # 分箱 b，分箱数预注册
source: 离线 E9 验证集（按任务/泛化类型分层）
direction: lower_is_better
target: < 0.10（初定，E2 后校准）
guardrail: false
validity: 与 L1 成功率的相关性（在 >=8 个模型/checkpoint 上测 Spearman）
reliability: 多次种子重跑 ICC
owner_exp: E9
failure_mode: 分布漂移时过度自信；标签噪声时 ECE 无意义
```

**决策协议（预注册）**：

```
输入：候选 π，基线 π0，实验 e
0) 预注册：先写 ExperimentCard(hypothesis, primary_metric(唯一), guardrails,
             delta_target, MDE, seeds, data_hash, metric_versions) → hash 存档
1) Gate 0 合规/安全：C(π)=1 ∧ safety_violations(π)=0 ∧ audit_replay(π)=1
   失败 → 直接拒绝（不允许用性能换）
2) Gate 1 L0 代理非劣/优效：在配对场景 j 上计算 d_j = L1_j(π) - L1_j(π0)
   - 按任务聚类做分层 bootstrap，95% CI 下界 > -0.5pp（δ_noninf）
   - 且 ∀g∈5 类泛化，ΔS_g ≥ -3pp（δ_group）；最差组不显著恶化
   失败 → 回滚/继续离线
3) Gate 2 主指标：唯一主指标达到预注册阈值且效应量 > MDE
   失败 → 不占用计分时段；可进入下一轮机制迭代
4) Gate 3 在线提交：预测增益 > MDE 且预注册命中 → 预约最近可用计分日
   （每日 1 时段，320 episodes；取最优但记录为有偏样本）
5) 复盘：报告所有 trial 的 CI、选择偏差、护盾干预率、失败原因；更新 EvalBandit 用 LCB
回滚条件：安全违规 >0 / 超时率 >基线 2 倍 / uptime <99% / 子群 ΔS_g < -5pp
```

**内部排序效用（仅用于可行域内候选排序，不替代 L0）**：

```
U(π) = LCB_{0.95}(S̄_offline_π) - λ_tail·CVaR_{0.1}(1-S_i) - λ_var·Var_i(S_i)
       - λ_time·P(T>180s) - λ_lat·L_p95 - λ_shield·shield_success_loss
约束：Gate 0 必须通过；λ 预先锁定，不得在看到结果后调参
```

**反 Goodhart / 反指标通胀规则**：
1. **一指一验**：每个实验仅 1 个主指标 + 固定护栏，禁止事后换主指标；其他指标只作诊断。
2. **4 任务指标留出集**：按固定哈希从 32 任务选 4 个，不参与超参/阈值选择，只用于决策前复核；若代理与留出集方向不一致则冻结该指标。
3. **代理有效性监控**：每次 E2/E6 更新后重算 L1/L2 与 L0 的 Spearman 相关与残差；若相关性显著下降，降级该代理并重新校准。
4. **冗余检测**：任务级 |ρ|>0.9 的指标标记冗余；已确认 K̄ 与 S̄ 冗余（0.998），故 K 只作稠密信号，不作为独立优化目标。
5. **选择偏差显式建模**：报告每次提交的预注册预测 vs 实际；用 `bias_K = σ·E[max_{k≤K} Z_k]` 校正 best-of 曲线（独立近似：K=2/3/5 → 0.564/0.846/1.163 σ）。
6. **负结果留档**：失败 trial 也必须写入 Eval Ledger；禁止只保存成功 checkpoint。

## 0.005 指标卡 v1（初始阈值，E2 基线后校准）

| ID | 指标 | 层级 | 定义/公式 | 数据源 | 初始目标/阈值 | 负责实验 |
|---|---|---|---|---|---|---|
| M0-01 | 总平均成功率 S̄ | L0 | (1/32)Σ_i S_i，S_i 为 10 次均值；报告分层 bootstrap 95% CI | 官方榜单/本地回放 | 最大化；差距 >MDE 才算改进 | E6/E11 |
| M0-02 | 总平均步骤分 K̄ | L0 | (1/32)Σ_i K_i（百分制）；注明与 S̄ 共线 | 官方/回放 | 仅在 S̄ 平局时作次级；不作独立刷分目标 | E11 |
| M0-03 | 提交时间/时段合规 | L0 | τ_submit；每日 ≤1 时段；预注册命中率 100% | 提交记录 | 合规 100%；禁止无预注册提交 | E6/E11 |
| M1-01 | 分泛化类型成功率 S_g | L1 | 5 类各 32 任务×2 次均值；报 min_g S_g | E4/离线回放 | 每类 ΔS_g ≥ -3pp；min_g 不降 | E4/E9 |
| M1-02 | 尾部风险 CVaR_0.2 | L1 | 最差 20% 任务的 (1-S_i) 均值 | 离线回放 | 越低越好；相对基线不恶化 | E2/E4 |
| M1-03 | 超时率 | L1 | 180s 超时 episode / 总 episodes | 回放/日志 | <1%（初定）；>2×基线回滚 | E7/E10 |
| M2-01 | DST 相位准确率 | L2 | 相位预测与衍生/官方里程碑标签一致率 | E9 验证集 | >70%（不足则降级连续进度） | E9 |
| M2-02 | 里程碑 F1 | L2 | 关键步骤检出 micro-F1 | E1 里程碑库 | >0.70（初定） | E1/E9 |
| M2-03 | P_success ECE | L2 | 分箱期望校准误差；分箱预注册 | E9 | <0.10（初定） | E9/E7 |
| M2-04 | 恢复动作净增益 | L2 | 触发恢复模式 vs 不触发的配对成功率差 | E5/E10 回放 | >0 且 CI 下界 >0 | E5/E10 |
| M2-05 | ChunkSelector | L2 | top-1 正确排序率；弃权切换净增益 | E8A/E8B | top-1 >85%；净增益 >0 | E8A/E8B |
| M2-06 | 安全违规率 | L2→硬门 | 人体/碰撞/力/速度/e-stop 违规次数 / episodes | E10 红队+回放 | **=0（硬门）** | E10 |
| M2-07 | 安全风险判别/护盾 | L2 | 风险 AUROC；shield intervention rate；success loss | E10 | AUROC >0.80；护盾成功率损失 <1pp | E10 |
| M3-01 | 合规 Gate | L3 | C(π) ∈ {0,1} | Rulebook-as-Code | **=1（硬门）** | E11 |
| M3-02 | 审计可回放率 | L3 | 成功回放 episode / 全部 episode | 哈希链账本 | **=100%** | E10/E11 |
| M3-03 | 服务运维 | L3 | uptime、p95 latency、断线重连时间、跨端口隔离 | 监控 | uptime ≥99.5%；p95 < 响应预算；重连 <5s；隔离测试通过 | E6/E10 |
| M3-04 | 资源/探针预算 | L3 | 调试 10 eps/任务/日；GPU·h；下载数据量 | 调度日志/账单 | 不超预算；数据仅按分级抽样 | E1/E6 |

## 0.006 PolicyService v4 伪代码（C16/C17 接入）

```python
def get_action(self, obs):
    t0 = monotonic()
    self.ssg.enqueue(obs)                              # 异步感知
    trip = self.ssg.tripwire()                         # NLU：打断/异常类型
    b = self.dst.update(obs, self.b_prev, self.lang)   # C15：phase/milestones/p_success/risk
    mode = self.smdp.lookup(trip, b)                   # Dialogue Policy（约束感知）
    conds = self.dm.reinject(mode, b, obs)             # NLG：子目标/repair 前缀
    cands = self.model.sample_batch(obs, conds, K=4)   # 同一 checkpoint 内候选
    A = self.selector.pick(cands, b, self.ssg, self.last_chunk)

    # C16 SafetyShield：确定性约束过滤；不引入第二模型
    A, shield_flags = self.shield.filter(A, obs, b, t_left=180 - elapsed())
    if not self.shield.has_safe(A):
        A = self.shield.safe_yield(obs, b)             # 让行/停止，安全优先

    A = sanitize(A)
    k = self.optimal_stop.k_star(b, A, t_left=180 - elapsed())  # λ≈0 + 180s 监视
    A[k:] = A[k - 1]
    act = pack(A, self.token)

    # C17 指标/审计：哈希链账本 + 运行时指标
    self.ledger.append(step_event(
        obs_hash=hash_obs(obs), cond_hash=hash_obj(conds),
        cand_hash=hash_obj(cands), selected=act,
        belief=b.summary(), shield=shield_flags,
        t_left=180 - elapsed(), model_hash=self.model_hash,
        config_hash=self.config_hash, latency_ms=1000 * (monotonic() - t0),
    ))
    self.metrics.observe("p95_latency_ms", 1000 * (monotonic() - t0))
    self.b_prev, self.last_chunk = b, A
    return act
```

**账本事件 schema（一行 JSONL，H_t 链式哈希）**：

```json
{"t": 0, "episode_id": "...", "step": 12, "model_hash": "sha256:...",
 "config_hash": "sha256:...", "obs_hash": "sha256:...", "conds_hash": "sha256:...",
 "cand_hash": "sha256:...", "selected": {"type": "chunk", "k": 3},
 "belief": {"phase": 2, "p_success": 0.41, "risk": 0.03, "stuck": 0.12},
 "shield": {"status": "pass|mask|yield|stop", "rules": []},
 "t_left": 118.4, "h_prev": "sha256:...", "h": "sha256:..."}
```

## 0.007 实验计划 v4（第 5 轮执行，E1–E11；按“零真机成本”排序）

| 编号 | 实验 | 产出/判据（挂 C17 指标卡） |
|---|---|---|
| E11 | **指标体系 dry-run + 统计审计（新增，先做）**：复算 0.003；写 17 张指标卡 v1 + ExperimentCard 模板 + Eval Ledger schema；模拟 best-of-K 选择偏差；跑 null 假阳性率（A/A 测试） | 每个实验恰有 1 个主指标；null 下假阳性 ≤5%；CI 可由脚本复现；提交日历/预注册流程演练通过 |
| E10 | **合规审计与安全护盾离线验证（新增）**：哈希链账本 + 回放；对基线/候选注入 5 类泛化场景 + 人为干扰红队（参考 E4）；三阶段 shadow→mask→stop | 安全违规=0；回放率 100%；护盾 shadow 误报 <5%；启用 mask 后成功率损失 <1pp；否则留在 shadow |
| E1 | 数据侦察 v2：合集 32 全下 + 478 池分级抽样；**许可表逐个核对 + Data Card**；官方注册后获取得分点表/FAQ；指令模板表、里程碑库 v0；对样本做“成功但脆弱”物理健康检查（2612.36489） | 数据授权覆盖 100%；32 合集 Apache-2.0 已验证；里程碑库 v1 与官方对齐；给出脆弱样本过滤率 |
| E9 | **C15 DST 离线可行性 v2**：冻结主干 + 小头；相位/里程碑/P_success/风险头；按任务与 5 类泛化分层报告 | 相位准确率 >70%、F1 >0.70、ECE <0.10、风险 AUROC >0.80；任一不达标则降级为连续进度分并重定阈值 |
| E5 | SceneKeeper-DM 离线回放 + 约束版 Response-SMDP 拟合；恢复/让行动作集 | 绊线误报 <5%；状态机 >80%；离线安全违规=0；恢复净增益 >0 |
| E7 | OptimalStop v2（λ→0；180s 预算分档） | 成功率损失上界 <2%；超时率 <1%；pad 策略表按族与预算档输出 |
| E8A | ChunkSelector 离线可行性（含安全候选排序） | top-1 >85%；危险候选召回 >95%；弃权阈值可校准 |
| E6 | EvalBandit dry-run + **预注册提交日历** + conformance CI；只走调试通道探针 | 决策账本可审计；模拟净增益 >0.5pp；无未预注册提交；issue #1 conformance 通过 |
| E2 | 基线复现 v2：N1.7-3B / wall-oss-flow / MolmoAct-7B-D / GigaBrain-0.1-Base 四选二小规模试训；按 L1 分层报告 | 给出 4 底座选型卡（S_g、CVaR、超时、CI）；主指标不是单一总平均；选型可替换 |
| E3 | 仿真复刻 spike + C12 试点（SpellRobot 字母块）；奖励审计（VL Judge/规则） | Chamfer/重投误差 go/no-go；reward hacking 审计通过；无漏洞利用 |
| E4 | 变体生成器 v2（5 类型×每任务 ≥2 配额）+ 人为干扰注入 + 安全风险标签 | 变体库配额达标；转移统计表；安全标签覆盖；红队用例入库 |
| E8B | ChunkSelector 在线回放裁决（依赖 E2） | 弃权切换净增益 >0 且 CI 下界 >0；无子群回退 |

## 0.008 风险与开放问题（更新）

1. **首要风险：双重失灵（安全护盾过保守 / 指标脱钩 Goodhart）。** 缓解：Gate 0 硬门与性能指标分离；三阶段上线（shadow→mask→stop）；预注册 + 配对评测 + 4 任务指标留出集；失败即回滚。
2. **单模型合规边界需书面确认。** C15 的风险头与冻结主干同源、C16 护盾为确定性规则（非第二学习模型），我方判断属同一策略系统；但若组委会口径更严，保留“无风险头、只留确定性护盾”降级方案。向组委会发邮件确认并保留回复。
3. **登录墙信息合规获取。** 得分点明细表、FAQ、N 机器人数、相机布置需官方注册后获取；不得绕过认证、不得抓取非公开接口、不得共享 token；未授权前用事件衍生标签，不猜隐藏规则。
4. **安全护盾误伤成功率。** 人体近距/障碍物检测在仿真与真机分布不同；先 shadow 测误报，再只 mask 硬违规；阈值按 E10 校准，超过 1pp 成功率损失即回退。
5. **best-of 选择偏差与榜单噪声。** 1–2pp 差距在未配对二项模型下不显著；每日唯一时段不能拿来“抽奖”；计分提交只在预注册预测 >MDE 时进行；探索走调试通道；记录提交间相关性（test-retest）。
6. **历史模型样本仅 8 个。** 指标有效性（与 L0 相关）只能在有限模型上估计；E2/E6 产生新 checkpoint 后扩充验证集；不要把当前相关系数当永恒规律。
7. **数据许可。** 32 合集已逐个验证 Apache-2.0 且非门控；478 池中其余 446 个尚未逐个核对许可，入训练前必须查 Data Card；人工演示数据需同意/去标识。
8. **承接 r3 风险**：C15 标签质量（官方表登录墙；衍生标签降级方案保留）；ChunkSelector 分布漂移；Response-SMDP sim2real gap；478 池侦察成本与 G1_WBT 相关性；底座迭代（N1.7/Spirit v1.8/GigaBrain 0.1）需重评；异步感知显存与多端口并发隔离。
9. **已解除/降级**：specialist 赛道不存在；评分公式与提交节奏已落地；prompt 改写属模型内部自由度；specialist 空列表为遗留字段。合规与指标不是法律意见；若涉及跨司法辖区部署，另行法律审查。

## 0.009 本轮检索日志（一手链接与查询；检索日期 2026-12-24）

**官网**：
- `GET https://unibot.unitree.com/leaderboard_data.json` → **567**，7351B EdgeOne 壳页（拦截间歇持续）。榜单统计沿用 `workspace/rounds/unibot_r3_intel/leaderboard_data_r3.json`（与 r2 存档逐字节一致）。
- 公开页面/手册链接沿用 r3 存档；本轮未绕过登录墙，未请求需认证接口。

**HuggingFace**：
- `GET https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset` → 200，32 items；逐个 `GET https://huggingface.co/api/datasets/{id}` → license 全 `apache-2.0`、`gated=false`、`private=false`（32/32，0 异常）。
- `GET https://huggingface.co/api/datasets?author=unitreerobotics` → 478 个；最新 `lastModified` = 2026-12-18T03:12:35Z；与 r3 计数持平。
- 示例数据集元数据：`unitreerobotics/G1_WBT_SMPL_Brainco_Supermarket_Shelf_Organizing`、`unitreerobotics/RoboCupFootball_Dataset`、`unitreerobotics/G1_Dex3_BlockStacking_Dataset` 均 `license:apache-2.0`。

**GitHub**：
- `GET https://api.github.com/repos/unitreerobotics/unibot_submission` → `pushed_at=2026-08-21T14:23:53Z`，`stargazers_count=7`，`open_issues_count=1`（零变化）。

**arXiv（API，2026-12-24；相关新文 12/14–12/22）**：
- `2612.30271` CHARM: Benchmarking Capability-to-Harm Generalization in Generalist Robot Policies（12-18）— 安全任务训练可泛化到有害能力。
- `2612.35217` Embodied Agents of Chaos: Characterizing Interaction Vulnerabilities in Foundation-Model-Driven Robots through Situated Red Teaming（12-21）— 78 次现场红队，70.5% 可诱发约束违反。
- `2612.36489` Successful, but Lucky: Policy-Free Physical Health Checks and Repair for Robot Demonstrations（12-22）— 成功但物理脆弱的演示有害；质量体检方法。
- `2612.36440` PIVOT: Reference-Calibrated Progress from Vision-Language-Action Representations（12-22）— 基于冻结 VLA 表示的细粒度进度估计，C15 对齐参照。
- `2612.33811` Vision-Language Judges Prevent Reward Hacking in Robot Manipulation RL（12-21）— 视觉语言裁判抑制 RM 奖励黑客，C3/C16 审计参照。
- `2612.21936` Embodied-SafeWorld: A Comprehensive Benchmark for Human-Centric Safety in Embodied AI（12-14）— 从机器中心安全到人本安全。
- `2612.10080` PhysicalHarm: Safety Testing of Foundation Models for Robotics（12-06）— Harm Attempted / Harm Executed 指标、六类危害三级。
- `2612.34004` EmbodiGrade: Benchmarking Embodied Generalization from Lab Skills to Real-World Works（12-21）— 10 维泛化控制评测，指标分层参照。
- 查询式：`cat:cs.RO AND abs:"red teaming"`、`cat:cs.RO AND abs:"harm" AND abs:"robot"`、`cat:cs.RO AND abs:"reward hacking"`、`cat:cs.RO AND abs:"safety" AND abs:"vision-language-action"`、`cat:cs.RO AND abs:"evaluation" AND abs:"embodied"`、`all:"CHARM" AND cat:cs.RO` 等；均按提交日降序取前 5。
- 说明：上轮 2612.37610 Speak, Plan, Switch 已入文献库，本轮未重复收录。

**失败/受限尝试**：
- 官网全部 567（同上）；登录墙文档未获取且**按合规要求不绕过**；无其他失败。
- 统计脚本基于本地 r3 存档（256 条模型×任务记录）；采样 SE 为 p=0.3 近似二项估算，真实方差需 E10/E11 的重复实验校准。

## 0.010 本轮一句话押注

**最值得押注 C16 合规内建层 + C17 指标体系 2.0：零真机成本、先于所有实验落地，把规则/安全/诚信变成硬门与哈希链证据，把“是否变好”变成带 CI 与预注册的决策协议，避免在 1–2pp 噪声上选错 checkpoint、浪费每日唯一计分时段。**
