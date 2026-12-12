# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# U11 轮产物区：UniBot 参赛创新点清单 v11

## 0. 方案概览 v11

### 名称：**PROGRESS-UNIBOT v11 · RUNTIME-GUARD**

主干不变：UnifoLM-VLA-Base 底座（F80）+ U2 执行内核 + U3 策略件 + U4 VIGIL + U5 W1 FLEET-SERVE + U6 纵轴三件套 + U7 横轴先验 + U8 语义状态与交付层 + U9 评测孪生与离线编译 + U10 官方事件程序与几何重锚定（L19-L22 / PARG / KAMR / LOUO）。杠杆由二十二升为**二十六**（净增 4，剪 0——本轮剪枝对象均为"从未立项的诱惑"）：

| 杠杆 | 名称 | 状态 | 一句话 |
|---|---|---|---|
| L1-L7 | 标注/接口/现场/奖励/数据/策略/感知几何 | 继承 | U1-U4 定义 |
| L8-L18 | W1-W11 / T2 / ATTR-CF / DEX1-EXPAND | 继承 | U5-U10 定义（L20 本轮升级） |
| L19 | OFFICIAL-PERTURB | 继承 P0 | 85 条官方事件 = 唯一真源（本轮新增用途：通道 B 训练数据配方） |
| **L20** | **CHANGE-ANCHOR** | **U11 升级** | 检测段升级为**双通道**（A 场景 ⊕ B 策略）；分类器 5 类 → 5+1 类（+STALL） |
| L21 | RISK-SENS | U11 微扩 | 加 STALL 误报 / LOCK 误锁惩罚项 |
| L22 | VLM-REFERENT | 继承 | 置信度进入 L24 三源融合 |
| **L23** | **DUAL-PROBE** | **新增 P0** | VLA 内部张量（潜在层 probe + action-to-action attention 演化）= 免费失败检测信号 |
| **L24** | **AUTHORITY-SCHED** | **新增 P0** | 四态权威 {LOCK/NUDGE/OVERRIDE/HANDOFF}，不可逆步骤前锁定 |
| **L25** | **CALIBRATED-GATE** | **新增 P1** | VLA-Tug 式校准 + conformal 门限：误锚率 ≤3% 约束下的覆盖率 |
| **L26** | **RECOVERY-BANK** | **新增 P1** | 33,276 episodes 挖"失败→恢复"片段 → 恢复头（重做类事件的执行器） |

**优先级**：P0 = E-U10.1 三资产冻结 → E-U11.6 hook 合规 → E-U10.9 数据快照 → E-U8.4 协议自检 → E-U10.2 相机同一性 → E-U10.7/E-U10.8；P1 = E-U11.1 探针 v0 → E-U11.2 双通道消融 → E-U10.3 PARG → E-U11.3 权威调度 → E-U11.4 校准门 → E-U10.4/5/6 → E-U11.5 恢复银行 → E-U9.3 孪生 v0。

**本轮方向纠偏（一句话版）**：异常检测 = 双通道（外部场景 ⊕ 内部策略），不是"检测异常物体"；人机协作 = 干预后的权威重分配（四态），不是"与人协作"；VLA = 既是策略也是免费信号源，不是"只是底座"。

---

## 1. 事实卡 v11

### 1.1 本轮新核实（F103-F112，检索日期 2026-12-12）

| # | 事实 | 来源 |
|---|---|---|
| **F103** | Leaderboard/Runs 仍 Coming Soon 空表（连续第 3 轮无榜）；unibot_submission 7★/6 forks、pushed 2026-08-21、issues 0 → **头部方案分析不可执行** | unibot.unitree.com/leaderboard.html；api.github.com/repos/unitreerobotics/unibot_submission |
| **F104** | HF collection 仍 32 项（lastUpdated 2026-09-11）；T01 info.json 逐字段复验一致（generalization / score_steps / 5 视频 / Easy 标签）；ASSET_VERSION 仍 2026-07 → **官方资产未变更** | huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset；unibot.unitree.com/tasks_v2/hang_the_cup/info.json |
| **F105** | 官方仓库动态：`unifolm-decoupled-wbt`（G1 29-DoF 解耦全身遥操作，2026-12-11 新推，6★，描述含 "for AGI UnifoLM-WLA"）；`teleimager` 升至 67★；`unitree_robotskills` 升至 142★（17 技能不变）；`unifolm-vla` 659★（pushed 2026-01-29）、`unifolm-world-model-action` 1173★（pushed 2026-03-18）零变化 | api.github.com/orgs/unitreerobotics/repos?sort=pushed（2026-12-12） |
| **F106** | **TRACE（arXiv 2612.06941，2026-12-04）**：VLA action expert 的 **action-to-action attention**（chunk 内动作间依赖）的演化提供失败检测信号；明确批评外置 VLM 与重复采样两条路线的开销 | arxiv.org/abs/2612.06941 |
| **F107** | **VLA-Tug（arXiv 2611.08425，2026-11-05）**：VLA backbone 潜在层轻量探针做早期失败检测，**可校准**（可约束漏检率与误报率）、边缘可跑、推理开销极小 | arxiv.org/abs/2611.08425 |
| **F108** | **Backtrack（arXiv 2610.32941，2026-10-23）**：冻结 VLA + 小型失败预测头（只读内部表征 + outcome-labeled rollouts 训练）；失败概率超阈 → 暂停 + 回退重试；无需恢复演示/重训/独立模型 | arxiv.org/abs/2610.32941 |
| **F109** | **Dual-Channel Human Intervention Learning（arXiv 2612.05206，2026-12-03）**：冻结 VLA + 有界残差 actor + 排序 critic；人类干预可进入残差 actor / critic / 干预界三个位置；提出 **variable residual authority**（可变剩余权威） | arxiv.org/abs/2612.05206 |
| **F110** | **Belief-Based Geometric Policy Composition for Shared Autonomy（arXiv 2612.07790，2026-12-04）**：共享自治 = 信念估计 × 几何策略组合 | arxiv.org/abs/2612.07790 |
| **F111** | **SocialVLA（arXiv 2610.02360，2026-10-01）**：人类自发反应（语音/表情）→ 干预信号 → VLA hold；依赖音频与社交感知通道 | arxiv.org/abs/2610.02360 |
| **F112** | **StateWAM（arXiv 2612.11841，2026-12-06）**：世界动作模型的持久世界状态（3D voxel 状态更新 + 局部状态保留）；另见 P²（2610.31613 运行时监测）、KPE-AC（2612.10401 自适应 chunking）、GUIDER 2.0（2611.39597 切换感知意图推断） | arxiv.org/abs/2612.11841 等 |

### 1.2 继承

F1-F102 全部继承（U10 的 85 事件 / 94 得分点 / 3200 分 / 8 采集单元 / 97 `_rec` 教师集 / 160 指令串 / 特权模态表 / PARG-KAMR 几何栈维持不变）。**本轮无推翻项**（F104 复验确认）。

---

## 2. 本轮完成的核查实验（E-U11.0：文献证据链 + 资产复验）

### 2.1 方法

1) arXiv API 三组检索（VLA×failure/anomaly、VLA×uncertainty、human intervention/shared autonomy×manipulation，按提交日期倒序各取前 8）；2) 六篇关键文献摘要精读（F106-F112）；3) 官方四资产复验（leaderboard / repo / collection / T01 info.json）；4) org 61 仓库 pushed 排序扫描。

### 2.2 文献证据链汇总（三词 → 三杠杆）

| 文献 | 与 UniBot 的关系 | 采纳 | 剪 |
|---|---|---|---|
| TRACE 2612.06941 | action-to-action attention 演化 = 失败信号；零额外开销 | 通道 B 实现之一 | 外置 VLM 检测、重复采样 |
| VLA-Tug 2611.08425 | 潜在层探针 + 校准 | 通道 B 实现之二 + L25 校准方法 | — |
| Backtrack 2610.32941 | 冻结 VLA 失败头 + 回退 | 失败头训练法（outcome-labeled）| checkpoint-rollback 部署（观测实时流不可重放） |
| 2612.05206 | 冻结 VLA + 残差 + 可变剩余权威 | L24 权威调度的理论骨架 | 在线干预收集（评测期无训练/无真人） |
| 2612.07790 | 信念 × 几何组合 | L24 的三源融合结构 | — |
| SocialVLA 2610.02360 | 人类反应→干预信号 | — | **整条**（协议无音频/表情通道） |
| StateWAM 2612.11841 | 持久世界状态 | 离线孪生内可用其思想 | 在线持久状态（场景被官方主动破坏） |
| P² 2610.31613 | 轻量运行时监测 | 通道 B 的工程参考 | — |

---

## 3. L23 DUAL-PROBE 详设（双通道异常检测）

### 3.1 系统框图（在 U10 §3.1 基础上升级）

```
obs(4×RGB + EE pose + gripper + lower_body + language)
   │
   ├─(主路, 每步)──────────────────────────────────────────► VLA 策略 → action chunk
   │                                                            │
   │                                            ┌───────────────┤ 内部张量（零拷贝）
   │                                            ▼               │
   │                                   ┌─ 通道 B(内部, 每步) ──┐ │
   │                                   │ B1 潜在层 probe        │ │
   │                                   │ B2 att 演化(TRACE)     │ │
   │                                   └──→ p_fail, stall? ─────┤
   │                                                             ▼
   └─(旁路, 1–2 Hz, 端口隔离)──► 通道 A(外部, U10 原样) ──► 融合分类器(5+1 类)
            homography/光流/实例差分                        │
                                                    ┌───────┴────────┐
                                                    ▼                ▼
                                            translate/revert/   STALL(策略自身失败)
                                            remove/topology/        │
                                            dynamic                 ▼
                                                    │          重试当前步(L26 恢复头)
                                                    ▼
                                            L24 权威调度 → U2 执行内核
```

### 3.2 通道 B 实现（伪代码）

```python
# ---- B1: 潜在层失败探针（VLA-Tug 式，L25 校准） ----
class LatentProbe(nn.Module):
    """只读底座内部张量；训练数据 = 孪生注入 perturb_program 的 rollout
       （失败前 T_k 步标 1，正常段标 0；VLA-Tug 用 pre-failure 段监督）"""
    def __init__(self, dim_hidden):
        super().__init__()
        self.head = nn.Sequential(nn.Linear(dim_hidden, 128), nn.GELU(),
                                  nn.Linear(128, 2))   # p_fail, p_stall
    def forward(self, h_last):        # h_last: backbone 最后一层 hidden state（零拷贝）
        return self.head(h_last)

# ---- B2: action-to-action attention 演化（TRACE 式） ----
class AttentionEvolutionMonitor:
    """对每个 chunk 记录 action expert 的 A2A 注意力矩阵；跨 chunk 追踪其演化。
       正常执行: 相邻 chunk 的注意力结构平稳漂移; 失败前: 结构突变/发散"""
    def score(self, A_t, A_prev) -> float:
        # 行随机化后算 JS 散度（对 chunk 长度差鲁棒）
        P, Q = row_norm(A_t), row_norm(A_prev)
        return js_divergence(P, Q)          # 与 p_fail 融合：z-score > τ → 异常

# ---- 融合：通道 A/B → 5+1 类 ----
class FusionClassifier:
    """输入：通道 A 事件(可能为空) + 通道 B 信号(每步) + 账本状态
       输出：Event(kind ∈ {translate,revert,remove,topology,dynamic,STALL}, conf)"""
    def classify(self, evA, sigB, ledger):
        if evA and evA.kind != "NONE" and sigB.p_fail < .5:
            return evA                                  # 世界变了，策略未觉 → 黄金重锚定窗
        if evA is None and sigB.p_fail > self.tau_fail:
            return Event(kind="STALL", conf=sigB.p_fail)  # 策略自己不对劲 → 重试，不重锚
        if evA and sigB.p_fail > .5:
            return evA.with_boost(sigB)                 # 双确认 → 提升置信度
        return Event(kind="NONE")
```

### 3.3 归因矩阵（B41 的判定表，E-U11.2 的期望输出）

| | 通道 A 报警 | 通道 A 静默 |
|---|---|---|
| **通道 B 报警** | 双确认：世界变了且策略已受影响 → 重锚定 + 检查账本一致性 | 策略自身失败（STALL）→ 重试/恢复头，禁止重锚定 |
| **通道 B 静默** | **黄金重锚定窗口**：干预刚发生、策略尚未偏离 → 立即 NUDGE/OVERRIDE | 正常执行 |

---

## 4. L24 AUTHORITY-SCHED 详设（四态权威调度）

### 4.1 数学形式化

设三源置信度：$c_A$（通道 A 事件置信）、$c_B$（通道 B 信号置信）、$c_V$（VLM 指称置信）；融合置信 $c = c_A^{w_A} c_B^{w_B} c_V^{w_V}$（对数域加权，权重由 E-U11.2 消融定）。权威态映射：

```
LOCK     : 不可逆步骤（I_risk(step)=1）且 存在未消化事件(c_A>c_A^thr 或 STALL 活跃)
NUDGE    : c ∈ [c_lo, c_hi) 且非 LOCK   → 有界修正注入（U10 原案：≤3cm, ≤2cm/s, τ=0.3s）
OVERRIDE : c ≥ c_hi 且事件类别 ∈ {translate, dynamic} → 接管当前 chunk（渐变实现）
HANDOFF  : c < c_lo 或融合失败           → 交还原策略（含 U10 的"低置信不锚定"）
```

不可逆步骤集合 $I_risk$ 由 rubric.json 的 94 得分点离线标注：动作含"合上/锁上/拉上/插上/盖上"且其撤销破坏已完成状态（初版覆盖 T09/T12/T19/T26/T28/T29 等 14 个任务的末端得分点，E-U11.3 前人工确认）。

### 4.2 OVERRIDE 的平滑实现（B43 合规关键）

```python
class AuthorityScheduler:
    def __call__(self, a_main, a_anchor, c, state) -> np.ndarray:
        if state.mode == "LOCK":
            return self.strip_irreversible(a_main)   # 拆掉 chunk 末尾不可逆动作，其余照发
        if state.mode == "OVERRIDE":
            # 渐变系数 ρ(t) 从 0 单调升到 1（时间常数 τ=0.3s，与 NUDGE 一致）——
            # 动作轨迹连续，一阶差分有界（§6 动作规律性）
            ρ = 1 - np.exp(-state.t_override / self.tau)
            return (1-ρ)*a_main + ρ*a_anchor
        if state.mode == "NUDGE":
            return a_main + self.bounded_delta(state)   # U10 限幅限速低通
        return a_main                                    # HANDOFF
```

### 4.3 与 2612.05206 的对照

| 2612.05206（在线干预学习） | L24（评测期） |
|---|---|
| 干预来自真人 | 干预来自官方评测者（已发生，由通道 A/B 检测） |
| 干预进入残差 actor/critic/bound | 离线版：perturb_program 合成干预 → 恢复头（L26）与融合权重训练 |
| variable residual authority | 四态权威（LOCK 为新增，服务 revert 教训） |

---

## 5. L25 CALIBRATED-GATE 详设（B40 的工程化）

**目标**：在"误锚率 ≤3%"约束下最大化锚定覆盖率。

**方法**：
1. **探针校准**（VLA-Tug 式）：在孪生合成集上画校准曲线，若欠校准做 Platt/温度缩放；直接设定 FPR 约束（如 FPR≤2%）反解阈值；
2. **锚点误差 conformal 校准**：PARG 位置误差 + VLM 指称正确性的联合分数 $s = \|\Delta p\|/\sigma_{PARG} + \lambda \cdot (1-c_V)$，在保留集上取 97% 分位数 $\hat q$；部署时 $s \le \hat q$ 才允许注入；
3. **输出物**：覆盖率-误锚率曲线（E-U11.4），运营点选在误锚率 3% 对应覆盖率的最大值。

```python
def conformal_gate(scores_val, labels_err, alpha=0.03):
    """labels_err: 验证集每个候选锚点的真实误差是否超限（0/1）"""
    bad = scores_val[labels_err == 1]          # 误差超限的分数分布
    if len(bad) == 0: return np.inf
    return np.quantile(bad, 1 - alpha)         # 阈值：只放行低于它的锚点
```

---

## 6. L26 RECOVERY-BANK 详设（恢复片段挖掘）

**动机**：官方 85 事件中 revert(7) + remove(2) + topology(2) + dynamic(2) + STALL 响应都需要"重做/恢复"能力；33,276 episodes 的演示数据里蕴含大量未标注的"一次不成→调整→成功"段。

**挖掘启发式**（对每集的步骤头分数序列 $s_k(t)$ 与 EE 轨迹 $p_{ee}(t)$）：

```python
def mine_recovery_spans(episode, step_scores, ee_traj):
    spans = []
    for k in range(1, K):                       # 第 k 步
        seg = step_scores[k]
        # 模式：分数先升后跌（未达成）→ EE 出现回退/绕行 → 分数再升（达成）
        dips = local_minima_below(seg, thr=0.3) # 未达成段
        for d in dips:
            if seg[d.end] >= 0.9 and travel_ratio(ee_traj[d], 'retrace') > 0.2:
                spans.append(Span(k, d.start, seg_end(k), label="retry"))
    return spans
```

- 人工核验 200 条（目标精度 ≥85%）→ 训练**恢复头**：输入 =（账本状态, 当前观测, 失败步骤 id），输出 = 该步重做动作（与主策略同构，但以"该步得分点"为条件）；
- 触发：通道 B STALL（重试当前步）或通道 A revert/remove（账本回退后重做该步）；
- 若挖掘产量不足（<3k 段），退回孪生合成：在孪生中注入 perturb_program + 随机初始失败（物体位姿扰动），rollout 主策略收集恢复段。

---

## 7. 实验设计 v11（新增 E-U11.x；E-U1.x–E-U10.x 继承）

| 编号 | 实验 | 判定门 |
|---|---|---|
| **E-U11.6** | **hook 合规与延迟**：在 UnifoLM-VLA 推理代码中挂潜在层/注意力读出，测 get_action 延迟分布与动作输出不变性 | 协议字段逐项不变；延迟 p99 ≤ 基线+10%；hook 关闭时输出逐位一致 |
| **E-U11.1** | **通道 B 探针 v0**：孪生（注入 85 事件 + 随机失败）合成 (前失败段, 标签) → 训 B1+B2 → 真实回放验证 | 回放 AUC ≥0.80；提前量 ≥3 步；ECE ≤0.05；B40 相关的 FPR@recall0.9 ≤5% |
| **E-U11.2** | **双通道消融**：{仅A, 仅B, A+B} × 官方事件 mix（48/7/2/2/2 + 23 unseen + 无事件基线）各 200 eps | A+B 事件级 F1 ≥ max(仅A, 仅B)+5pp；归因混淆矩阵产出；translate 子集步骤分 +≥8pp（对齐 E-U10.5 门） |
| **E-U11.3** | **权威调度**：四态 vs U10 二态；14 个不可逆任务最后一步的 LOCK 消融；OVERRIDE 平滑度（一阶差分方差） | revert 事件损失避免率 ≥50%；LOCK 误锁率 ≤2%；OVERRIDE 一阶差分方差不高于 NUDGE |
| **E-U11.4** | **校准门**：conformal 阈值 → 覆盖率-误锚率曲线 | 误锚率 ≤3% 下覆盖率 ≥60%；校准曲线 ECE ≤0.05 |
| **E-U11.5** | **恢复银行**：启发式挖掘 → 200 条人工核验 → 恢复头训练 → 11 条重做事件重做成功率 | 挖掘精度 ≥85%；重做成功率 ≥ 基线重试 +10pp |
| E-U10.1/2/3/4/5/6/7/8/9 | 继承 U10（三资产冻结 / 相机同一性 / PARG / 检测分类 / 重锚定消融 / VLM 选型 / 动作规律性 / LOUO / 数据快照） | 同 U10 §8 |
| E-U8.x / E-U9.x | 继承 U8-U9 | 同前 |

**止损点**：E-U11.6 若 hook 导致延迟超限或输出不可复现 ⇒ 通道 B 降频为事件触发（仅通道 A 报警后读一次内部信号做归因确认），即"双通道"退为"单通道 + 内部复核"；E-U11.1 若回放 AUC <0.7 ⇒ 通道 B 冻结，资源回注通道 A/PARG；E-U11.5 若挖掘精度 <70% ⇒ 恢复头改孪生合成纯来源。

---

## 8. 风险登记簿 v11（增量）

| ID | 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|---|
| **R59** | 双通道归因混淆（B41）：STALL 误判为外部事件 → 错误重锚定 | 步骤分倒退 | 中 | 归因矩阵硬规则（§3.3）+ E-U11.2 混淆矩阵验收 |
| **R60** | hook 不可用或超限（B42） | 通道 B 整体不可行 | 低-中 | E-U11.6 前置；降级路径已定（事件触发式内部复核） |
| **R61** | OVERRIDE 破坏动作规律性（B43，§6 红线） | 延迟/规律性被展示扣分 | 中 | 渐变实现 + E-U11.3 一阶差分验收 + W9 开关可整体关闭 |
| **R62** | 孪生-真实差距传导到探针（B44） | 探针在真机失灵 | 中 | 探针只读内部张量（不读像素）；回放验证门；L25 校准约束 FPR |
| **R63** | 恢复片段挖掘噪声大 | 恢复头学坏 | 中 | 人工核验门 + 孪生合成备份源 |
| R52-R58 | 继承 U10 | — | — | 同 U10 |
| R47-R51 / R39-R46 / R25-R37 / R1-R24 | 继承 U9 / U8 / U6-U7 / U2-U5 | — | — | 同前 |

---

## 9. U12 轮待办（优先级）

1. **E-U11.6** hook 合规与延迟（P0，通道 B 存废判定）；
2. **E-U10.1** 三资产冻结 + **E-U10.9** 数据快照 diff（decoupled-wbt 之后的新数据，P0）；
3. **E-U8.4** 协议自检 + **E-U8.2** 官方成功口径（P0）；
4. **E-U10.2** 相机同一性/自标定（P0，几何路线存废）→ **E-U10.7** 动作规律性 → **E-U10.8** LOUO 首跑（P0）；
5. **E-U11.1** 通道 B 探针 v0 → **E-U11.2** 双通道消融（P1 主线）；
6. **E-U10.3** PARG v0 → **E-U11.3** 权威调度 → **E-U11.4** 校准门 → **E-U11.5** 恢复银行（P1）；
7. **E-U9.3** 孪生 v0（升级为通道 B 数据工厂）、E-U9.5/E-U9.6、E-U8.3 步骤头、E-U8.9 回撤检测、W7 记忆库 v0、Stage-A（P1/P2）。

---

## 10. U11 一句话押注

**本轮最值得押注的是 L23 DUAL-PROBE（外部场景异常 ⊕ 内部策略异常）：TRACE/VLA-Tug/Backtrack 三篇 2026 下半年工作共同证明 VLA 的内部张量（潜在层 + action-to-action attention）就是免费的失败检测信号，不需要外置 VLM、不需要重复采样、几乎零延迟——把它接进 U10 的 CHANGE-ANCHOR 形成双通道，用同一个 5+1 类分类器和同一套权威调度执行，补上"场景没变但策略失败"与"策略还没表现失败但世界已变"两类盲区；训练数据由孪生按官方 85 事件程序合成，零真机依赖、零协议违规。**

**当前方案最大风险**：双通道归因混淆（R59）与 OVERRIDE 的动作规律性合规（R61）——两者都有机器可判的验收门（E-U11.2 混淆矩阵、E-U11.3 一阶差分方差），且 W8/W9 的 P0 交付（三资产、协议自检、路由表、异常防火墙）与 L23/L24 完全解耦，可独立提测。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# U11 轮想法区：UniBot 参赛创新点 · 灵感循环第 11 轮

**灵感词**：异常检测、人机协作、VLA
**谱系定位**：U1 感知地基（SC2M）→ U2 执行内核（I2/I9/I10）→ U3 元层审计与策略件（I12-I15/M1 探针）→ U4 感知几何层（VIGIL）→ U5 基础设施杠杆（W1 FLEET-SERVE / W2 底盘纪律 / W3 几何奖励）→ U6 纵轴三件套（W4 TWIN-LOOP / W5 EMBED-EXEC / W6 TOOL-API）→ U7 横轴先验层（W7 OBJECT-BRIDGE / T2 两阶段课程）→ U8 语义状态与交付层（W8 RUBRIC-LEDGER / W9 MVP-SLICE / ATTR-CF）→ U9 评测孪生与离线编译（W10 REHEARSE-TWIN / W11 LLM-COMPILE / DEX1-EXPAND）→ U10 官方事件程序与几何重锚定（L19 OFFICIAL-PERTURB / L20 CHANGE-ANCHOR / L21 RISK-SENS / L22 VLM-REFERENT / PARG / KAMR / LOUO）。任务书称"第 1 轮"，但状态文件谱系已到 U10 且 U10 §7 留有 U11 待办，按"每轮深化与修剪、不推倒重来"的纪律，本轮记为 **U11 轮**。

**本轮主线一句话**：把 U10 的"单通道外部场景检测"升级为**双通道异常检测**（外部场景异常 ⊕ 内部策略异常，后者几乎零开销），并把"限幅限速平滑"形式化为**四态权威调度**——VLA 底座不只是策略，还是免费的失败检测信号源。

---

## 0. 检索纪律与名称消歧

每轮先搜索核实，本轮检索日期 **2026-12-12**（UTC）。五件事先行：

1. **名称消歧（例行复验）**：任务书三项特征（32 项桌面任务、Unitree G1 + Dex1、`unibot.unitree.com` + `unitreerobotics/unibot-v1-challenge` 数据集）仍唯一指向「宇树科技 UniBot 世界挑战赛」（U10 F102 已全库消歧，本轮不重复展开）。
2. **榜单/头部方案**：Leaderboard 与 Runs 两页**仍为 Coming Soon 空表**（连续第 3 轮无榜）；提交仓库 7★/6 forks、pushed 2026-08-21 不变、issues 0；HF collection 仍 32 项（lastUpdated 2026-09-11）。**"榜首成功率不到 30%"这一模板假设仍无榜可证**，"分析榜单头部方案"继续不可执行，继续用官方资产级替代分析。
3. **协议复验**：`unibot_submission` README 零变化（F93/F96 维持）。
4. **官方资产复验**：T01 `tasks_v2/hang_the_cup/info.json` 逐字段与 U10 记录一致（generalization 对象、score_steps、5 段示例视频、难度标签），**资产未变更**；ASSET_VERSION 仍 2026-07。
5. **官方仓库动态**：`unifolm-decoupled-wbt`（G1 29-DoF 解耦全身遥操作，2026-12-11 新推，6★）与 `teleimager`（多相机图像服务，67★）说明官方在**扩建采集管线**（新数据可能还在增加 ⇒ 数据面快照 diff 维持 P0）；`unifolm-vla`（659★）/`unifolm-world-model-action`（1173★）零变化；`unitree_robotskills` 142★，17 技能清单不变（仍无 3D 定位技能，F101 维持）。

## 1. 本轮最贵的一课：三个词各自的"最贵误读"与合法身份

### 1.1 「异常检测」：误读——以为是"检测图像里的异常物体"

U10 的 L20 已含一个启发式检测器（homography 残差 + 光流 + 实例差分），但它只是**单通道**：只能发现"世界被改了"，发现不了"策略自己不对劲"。本轮把异常检测的正式方法论接入，得到**双通道**：

- **通道 A（外部 · 场景异常）**：U10 检测器原样保留。信号源 = 图像/几何。它回答"**世界被改了吗**"。
- **通道 B（内部 · 策略异常）**：读 VLA 底座自己的内部表征，回答"**执行还健康吗**"。三种实现（均有 2026 下半年文献实证）：
  - **潜在层探针**（VLA-Tug, arXiv 2611.08425）：在 VLA backbone 潜在层上训一个轻量线性/MLP 探针，输出失败概率，且**可校准**（能约束漏检率/误报率）——直接服务 U10 的 B40（误锚比不锚更糟）；
  - **注意力演化**（TRACE, arXiv 2612.06941）：VLA action expert 的 **action-to-action attention**（chunk 内部动作间依赖）的演化本身就是失败信号——不需要外置 VLM、不需要重复采样、**零额外传感器**；
  - **失败预测头 + 回退**（Backtrack, arXiv 2610.32941）：小头读冻结 VLA 现有内部表征预测"本集会失败"，超过阈值则暂停+回退——但其"回到旧观测重试"在评测协议里**不可行**（观测是实时流，不能重放），平移为"账本回退 + 恢复动作"（见 L26）。

⇒ **两通道互补而非冗余**：场景被平移后，策略可能仍在执行旧计划（外显失败要等几百 ms 后才出现），内部探针会在动作-计划不一致时**先报警**；反之，抓取动作本身错误（场景没变）只有通道 B 能发现。通道 B 的关键优势是**几乎零开销**（复用底座内部张量，一个小头）——部分化解 U10 的 R55（旁路延迟拖累主路）。

### 1.2 「人机协作」：误读——以为是"人和机器人协作完成任务"

在 UniBot 里，人类的**唯一在场方式是干扰者**：85 条官方事件里 61 条是人为干预（78.7% 平移 / 11.5% 回撤 / 10% 长尾），没有 handover、没有语音指令、没有意图沟通（协议也无音频流）。所以人机协作文献里的"意图推断/共享控制"要**降维**使用：

- **干预者的意图是先验已知的**：官方原文写明了"哪个物体、往哪个方向、在哪个时刻"（U10 的 perturb_program）。机器人不需要推断意图，只需要**检测已发生的干预并响应**。GUIDER 2.0 式的意图推断在这里退化为"方向估计"。
- **合法身份：干预响应 = 单步权威重分配问题**。借 Dual-Channel Human Intervention Learning（arXiv 2612.05206，冻结 VLA + 残差策略 + **可变剩余权威**）与 Belief-Based Geometric Policy Composition（arXiv 2612.07790，信念 × 几何策略组合）的框架，把 U10 的"限幅/限速/平滑 + 置信度门"形式化为**四态权威调度器**（L24）：LOCK（不可逆步骤前锁定）/ NUDGE（有界微调）/ OVERRIDE（接管当前 chunk，且必须平滑渐变）/ HANDOFF（交还原策略）。U10 只有"注入 or 不注入"两个状态，U11 的四态补上了最重要的一个：**不可逆步骤前的事件未消化锁定**——直接对应 7 条 revert 事件的教训（合盖/上锁/拉链做完再被撤销，损失整条后续链）。
- **训练侧的正确用法**：2612.05206 是"在线收集人类干预做 RL"——评测期无训练、无真人，故只能**离线模拟**：用 perturb_program 在孪生/回放里注入干预，训练"干预响应残差头"。SocialVLA（arXiv 2610.02360）的人类反应感知（音频/表情/停止短语）**剪**：协议无音频流，人类干预者不与机器人交互。

### 1.3 「VLA」：误读——以为 VLA 只是"策略底座"

U10 已定底座 UnifoLM-VLA-Base（Qwen2.5-VL 主干 + action expert，F80）。本轮的增量认知是：**VLA 内部张量是免费的异常检测信号源**。三篇文献（2611.08425 / 2612.06941 / 2610.32941）共同证明：失败信号不需要外部 VLM 或重复采样，就在 backbone 潜在层与 action expert 注意力里。对选手侧部署而言 hook 可得性无障碍（模型权重与推理代码都在选手自己手里，协议只约束返回动作与延迟）。这一条把"VLA 灵感词"从架构选型问题转化为**信号工程问题**。

⇒ 三词交汇命题：**异常检测提供"发现问题"的双通道，人机协作提供"响应问题"的权威调度，VLA 提供"信号源"与"执行器"——三者合起来，把 U10 的 L20 从"重锚定模块"升格为"运行时守护层"（runtime guard）。**

## 2. 本轮的结构性发现（带数字）

1. **官方事件 = 外部异常的权威分布**：85 条事件（23 unseen + 61 human）是通道 A 的天然标注集与回归基准（U10 F91/F92 维持，78.7% translate / 11.5% revert / 10% 长尾）。
2. **通道 B 无官方数据但有官方代理**：官方数据 33,276 episodes 全部是成功采集（演示），**没有失败轨迹**——通道 B 的训练数据只能来自：(a) 孪生回放中注入 perturb_program 后的 rollout（主源）；(b) 32 挑战集内 episode 的"步骤间停滞段"（弱正样本）；(c) 线下自采（若可）。
3. **不可逆步骤的官方清单可精确枚举**：从 94 个得分点里，动作不可逆（合上/锁上/拉上/插上/盖上后，撤销会破坏已完成状态）的得分点集中在 T05（拔网线为可逆但插装类不可逆）/T09/T12（上锁）/T19（拉链）/T26（插网线）/T28/T29（合盖）等约 **14 个任务**；对这 14 个任务的最后一步，LOCK 态有明确收益。
4. **恢复片段是未开采资产**：33,276 episodes 里存在大量"一次未成功→调整→成功"的段落（episode 长度极差 25 倍、OrganizeTools 最长 2396 帧≈80s，U10 F99/§6.3），其中蕴含官方未显式标注的**重试/恢复行为**——这是 revert/remove/topology 共 11 条非平移事件（重做类）的天然语料（L26）。
5. **`unifolm-decoupled-wbt`（12-11 新推）是官方采集管线扩建的信号**：新采集数据可能继续进入 HF 库 ⇒ E-U10.9 数据面快照 diff 维持 P0，且**新数据若带 `_rec` 立体，T-TEACH 几何教师层会继续变大**（当前 97 集）。
6. **延迟预算再分配**：通道 B（内部探针）≈ 每步一次小头前向（<2ms 量级）+ 一次 attention 读出；通道 A（外部检测）按 U10 设计 1–2 Hz 旁路。双通道总预算仍远低于 §6 红线，但**必须先跑 E-U11.6 的 hook 合规测量**再定频。

## 3. 四个新杠杆（继承 22 个，只做接线）

- **L23 DUAL-PROBE（双通道异常检测，本轮主创新）**：通道 A（U10 场景检测器）⊕ 通道 B（VLA 内部探针：潜在层 probe + action-to-action attention 演化）→ 共享 5 类分类器（translate/revert/remove/topology/dynamic）→ 共享重锚定/回退执行器。通道 B 新增第 6 类内部事件标签 **STALL（策略停滞/抓空）**，它不属于官方 5 类外部事件，但触发"重试当前步"而非重锚定。
- **L24 AUTHORITY-SCHED（四态权威调度）**：三源置信度（通道 A、通道 B、VLM 指称）经融合 → 权威态 {LOCK / NUDGE / OVERRIDE / HANDOFF}；LOCK 在不可逆步骤前且存在未消化事件时生效；OVERRIDE 从主策略动作**平滑渐变**到锚定动作（满足 §6 动作规律性）；NUDGE = U10 的限幅（≤3cm）限速（≤2cm/s）低通（τ≈0.3s）。
- **L25 CALIBRATED-GATE（校准门）**：把 U10 的"置信度阈值"升级为**有统计保证的门**：VLA-Tug 式探针校准（漏检/误报率可指定）+ conformal 校准（对锚点误差分布给覆盖保证）；输出"误锚率 ≤3% 约束下的最大锚定覆盖率"曲线（B40 的工程化）。
- **L26 RECOVERY-BANK（恢复银行）**：从 33,276 episodes 半自动挖掘"失败→调整→成功"片段（启发式：EE 轨迹回退 + 步骤头分数先降后升且终点达成），人工核验 200 条后，微调"恢复头"：输入 = 账本 + 当前观测，输出 = 该步的重做动作（服务 11 条非平移事件的重做需求 + 通道 B 的 STALL 响应）。

## 4. 与存量组件的接线（增量，不推倒）

| 组件 | 本轮修改 |
|---|---|
| **L20 CHANGE-ANCHOR** | 检测段升级为双通道（A 场景 + B 策略）；分类器加第 6 类 STALL；其余不动 |
| **L21 RISK-SENS** | 目标函数加项：STALL 误报率与 LOCK 误锁率的惩罚项（守护层自身的代价内部化） |
| **L22 VLM-REFERENT** | 不变；其置信度进入 L24 的三源融合 |
| **U2 执行内核** | 动作输出前插入 L24 权威调度器（LOCK 可 veto 整个 chunk 的最后不可逆动作） |
| **W8 RUBRIC-LEDGER** | 账本新增"权威日志"：每步记录权威态与触发源（离线审计用）；回撤检测复用通道 B 的 revert 类输出 |
| **W9 MVP-SLICE** | 新增特性开关：`dual_probe` / `authority_lock` / `calibrated_gate` / `recovery_bank` 四个独立开关，可单独关闭回退 |
| **W10 REHEARSE-TWIN** | 孪生新增"通道 B 训练数据生产"：注入 perturb_program 后 rollout，自动产出 (失败前片段, 标签) 对 |
| **W1 FLEET-SERVE** | 通道 B 探针与权威调度器随权重服务共享，每端口独立状态（与 U10 端口隔离一致） |
| **U4 VIGIL** | 不变（几何栈）；通道 A 检测器继续由其供几何先验 |
| **评测口径** | 新增：守护层消融的分层报告（事件 mix 分桶：translate 48 / revert 7 / 长尾 4 / unseen 23 / 无事件基线） |

## 5. 瓶颈假设更新（H-2 v11）

| 编号 | 更新 |
|---|---|
| **B41（新）** | 双通道归因混淆：通道 B 报警但通道 A 无事件 ⇒ 策略自身失败（STALL，走重试），不应重锚定；通道 A 报警但通道 B 未报警 ⇒ 世界变了但策略还没反应（黄金重锚定窗口）。混淆矩阵是 E-U11.2 的核心交付 |
| **B42（新）** | 通道 B 依赖底座内部 hook；选手自部署 ⇒ hook 可得，但需确认协议对 get_action 内部额外计算无限制（只约束返回动作与延迟）⇒ E-U11.6 前置合规检查 |
| **B43（新）** | OVERRIDE 态若硬切换会破坏动作统计规律性（§6 红线）⇒ OVERRIDE 必须实现为对主策略动作的**渐变修正**（时间常数与 NUDGE 一致），E-U11.3 验收 |
| **B44（新）** | 通道 B 训练数据全靠孪生合成 ⇒ 孪生-真实差距会传导到探针；缓解：探针只读内部张量（不读像素），对渲染差距天然鲁棒；仍需 E-U11.1 的真实回放验证 |
| B36-B40 | 维持 U10（重锚定集中性 / 无深度 / raw stereo / 平面先验 / 误锚风险） |
| B30-B35 | 维持 U10（B35 已解除、B31 已降级、B30 部分缓解） |
| B1-B29 | 维持 U1-U9 |

## 6. 剪枝与留枝（U11 版）

- **新增剪枝（4 条）**：
  1. **人类反应感知（SocialVLA 式：音频/表情/停止短语）** → 剪。理由：协议无音频流、无对话通道；干预者不与机器人交互；头相机主拍桌面。
  2. **Backtrack 式 checkpoint-rollback 部署（回到旧观测重试）** → 剪。理由：评测观测是实时流，不可重放；平移为 L26 的"账本回退 + 恢复动作"。
  3. **在线干预学习 / 评测期 RL（2612.05206 的在线用法）** → 剪。理由：评测期无训练、无真人干预；干预只能离线由 perturb_program 模拟。
  4. **StateWAM 式在线持久世界状态** → 剪（重申 U10 的在线建图禁令）。理由：场景被官方主动破坏，持久状态必然过期；合法状态只有"账本 + 单事件锚点"，事件后即刷新。
- **维持剪枝**：U10 五条（在线 ICP / 自训单目深度 / 广谱增广当泛化 / VLM 在线规划 / 32 任务专家）+ U9 五条 + U8 五条。
- **新增留枝**：L23 DUAL-PROBE（P0，主创新）、L24 AUTHORITY-SCHED（P0，合规关键）、L25 CALIBRATED-GATE（P1）、L26 RECOVERY-BANK（P1）、通道 B 训练数据孪生管线（P1）。

## 7. U12 轮待办（合并 U8-U11 结转）

1. **E-U11.6 内部 hook 合规与延迟测量**（P0，决定通道 B 频率与形态）；
2. **E-U11.1 通道 B 探针 v0**（P1）：潜在层 probe + attention 演化头，孪生合成数据训练 → 回放验证 AUC / 提前量 / ECE；
3. **E-U11.2 双通道消融**（P1）：{仅A, 仅B, A+B} × 官方事件 mix → 事件 F1 + 归因混淆矩阵 + 期望步骤分；
4. **E-U11.3 权威调度四态 vs 二态**（P1）：重点看 14 个不可逆任务最后一步的 LOCK 收益与 OVERRIDE 平滑度；
5. **E-U11.4 校准门**（P1）：误锚率 ≤3% 约束下的覆盖率曲线（B40 工程化）；
6. **E-U11.5 恢复银行挖掘**（P1）：启发式挖掘 + 200 条人工核验 + 恢复头在 11 条重做事件上的成功率；
7. **U10 结转 P0**：E-U10.1 三资产冻结、E-U10.9 数据面快照 diff（decoupled-wbt 之后新数据）、E-U10.2 相机同一性/自标定、E-U10.7 动作规律性合规、E-U10.8 LOUO 首跑；
8. **U8/U9 结转**：E-U8.4 协议自检、E-U8.2 官方成功口径、E-U9.3 孪生 v0（升级为通道 B 数据工厂）、E-U9.5/E-U9.6、E-U8.3 步骤头、E-U8.9 回撤检测、W7 记忆库 v0、Stage-A。

## 8. U11 一句话押注

**本轮最值得押注的是 L23 DUAL-PROBE（外部场景异常 ⊕ 内部策略异常）：TRACE/VLA-Tug/Backtrack 三篇 2026 下半年工作共同证明 VLA 的内部张量（潜在层 + action-to-action attention）就是免费的失败检测信号，不需要外置 VLM、不需要重复采样、几乎零延迟——把它接进 U10 的 CHANGE-ANCHOR 形成双通道，用同一个 5+1 类分类器和同一套权威调度执行，补上"场景没变但策略失败"与"策略还没表现失败但世界已变"两类盲区；训练数据由孪生按官方 85 事件程序合成，零真机依赖、零协议违规。**

<!-- IDEA:END -->
