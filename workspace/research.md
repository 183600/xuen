<!-- IDEA:START -->
# 8. 灵感延伸 II：演示数据 × 在线学习 × 视觉-语言-动作模型

> 本轮灵感词：**演示数据、在线学习、视觉-语言-动作模型（VLA）**。继承 I-20 GMP-VLA 全部模块，不做推倒重来。本轮回答的问题是：**I-20 的经验刮取只喂了"外围小模块"，VLA 主干这个最大容量的组件为什么还在"饿着"，怎么喂，怎么喂得安全。**

## 8.0 研究者手记：为什么这三个词是乘法而不是加法

- 单看「演示数据」：常规做法是行为克隆预训练——但 I-19/I-20 的 VLA 已经预训练过了，再堆 BC 数据边际收益低。
- 单看「在线学习」：常规做法是试错微调——但 1 kHz 实时环路里做梯度更新既慢又危险（灾难性遗忘、向失败漂移，I-20 已在风险条目里点名）。
- 单看「VLA」：I-20 的 VLA 只是"推理机"，输入增广（ψ、形态 one-hot）已是它的能力上限。
- 乘法出现在交叉点：**检索是一种零梯度的在线学习**（写一条记忆 = 一次"参数更新"，查一次表 = 一次"前向推理"），而 VLA 是条件生成模型，天然适合"上下文注入"式的检索增强。三者合成本轮新方案：**把演示数据做成非参数记忆库（演示数据），用检索即时注入 VLA 解码（VLA），用集间自模仿把记忆蒸馏回权重（在线学习）**——两条学习通道：零梯度通道即时生效，小梯度通道慢速精炼，故障互相隔离。

## 8.1 直觉与动机

I-20 的 ExperienceScraper 收集了 (o, μ, a, r, o′, done) 五元组，但只用于三类轻量参数微调：几何基元权重、形态先验、韵律-意图头。占模型容量 95% 以上的 VLA 主干从未从任何一条比赛轨迹学到东西。原因有二：(a) VLA 微调慢且贵，只能离线做；(b) 直接在比赛数据上微调有遗忘与漂移风险。

换一个视角：**学习不一定非要改权重**。人类选手赛前看一遍演示视频，比赛时"想起"某个类似场景怎么处理——这是检索，不是梯度。桌面 32 项任务结构高度重复（抓取-搬运-放置的变体），"当前观测"与"历史成功轨迹片段"的相似性是结构性的，因此**把成功片段的相对动作增量搬运到当前状态**是一个可检验的强先验（§8.2 命题 P1）。

同时，「演示数据」不限于赛中积累：赛事允许远程 API 与仿真遥操，赛前可低成本生成约 2000 条覆盖 32 任务 × 5 类泛化的成功演示。这批数据若只做 BC 预训练是"一次性资产"；做成检索记忆库则是"可检索资产"——且非参数记忆**不会被任何梯度更新破坏**，天然是参数化模型的安全网。

## 8.2 形式化定义

（符号继承 I-20：o 观测、ℓ 语言指令、μ 形态、ψ 韵律嵌入、τ 扭矩、ℳ_cand 候选形态集。新增符号：）

- **演示记忆库** ℳ = {(k_i, v_i, m_i)}_{i=1}^{N}，N ≤ N_max = 10⁵：
  - 键 k_i = f_enc(o_i, ℓ_i) ∈ S^{d-1}（d=256，L2 归一化）：观测-指令联合嵌入，取 VLA 视觉主干 [CLS] 特征与语言嵌入的拼接投影，**不引入新的大模型**；
  - 值 v_i = [δa_i^{(0)}, …, δa_i^{(H−1)}] ∈ ℝ^{H×12}，H=8：H 步**相对动作增量** δa^{(h)} = a_{t+h} − a_t，再除以动作空间对角尺度 σ_a 归一化到无量纲（相对增量平移不变，是检索可跨状态迁移的关键）；
  - 元数据 m_i = (task_id, μ_i, 成功标记, 时间戳, 域标签, 局部回报 R_loc)。
- **检索分布**：给定当前键 k，N_K(k) = top-K 邻居（K=8），
  w_i = softmax( kᵀk_i / τ_ret )，τ_ret = 0.07（验证集上校准的温度）。
- **检索先验动作（残差注入形式）**：
  â_t = a_VLA(o_t, ℓ; θ) + γ_ret · g_t · Σ_{i∈N_K} w_i · T_{i→t}(σ_a ⊙ v_i)，
  其中 T 是增量传输算子：平移分量直接搬运（相对增量平移不变）；旋转分量仅当 m_i.μ = μ_t 时以 R_{i→t}·δR·R_{i→t}ᵀ 传输，否则置零。γ_ret ∈ [0, 0.3]，g_t ∈ [0,1] 为门控（见下）。
- **门控**：g_t = max_i w_i · 𝟙[top1 任务匹配] · 𝟙[H(w) ≤ H_max]。任一条件不满足则 g_t = 0，退化为纯 VLA。
- **命题 P1（检索有效性条件，可检验）**：若演示键分布 P_demo 与评测键分布 P_eval 的 1-Wasserstein 距离 W₁ ≤ δ，且"最优动作增量对观测键"满足 Lipschitz 常数 L，则 top-1 检索增量与最优增量的期望误差 ≤ L·δ。该命题给出明确的数据需求（演示必须做域随机化以压低 W₁），并直接引出本轮最大风险。
- **双通道在线学习**：
  - 通道 A（零梯度，边缘，毫秒级）：成功轨迹片段**即写即用**——写入 ℳ 为 O(log N)，下一控制周期即可被检索；
  - 通道 B（小梯度，云端，集间级）：θ ← θ − η∇[L_SIL + β_KD·L_KD + λ_EWC·L_EWC]，其中
    L_SIL = −𝔼_{(o,a)∼D_SIL}[ŵ·log π_θ(a|o)]，ŵ = norm(clip(R(ξ) − R̄_task, 0))（优势加权自模仿，只模仿高于该任务历史均值的轨迹）；
    L_KD = 𝔼_o[KL(π_{θ₀}(·|o) ‖ π_θ(·|o))]（冻结锚点蒸馏，防遗忘主防线）；
    L_EWC = ½ Σ_j F_j (θ_j − θ_{0,j})²（Fisher 加权二次锚，兜底）。
  - **失败轨迹不进任何梯度**，只更新任务难度统计（供 I-20 商业模型的 ω_crit 与记忆驱逐优先级）——直接回应 I-20 风险条目"向失败方向漂移"。

## 8.3 三个原子操作（本轮算法的全部接口）

1. `RAM-Write(ξ, R)`：若 R(ξ) ≥ R_th 且 FSM 双确认（S_COMPLETE 力矩收敛 ∧ 视觉复核）→ 滑窗(stride=2, 窗长 H)切段 → 归一化 → 去重(余弦>0.999 且同任务跳过) → 写入 + 索引 add。O(log N)。
2. `RAM-Retrieve(o_t, ℓ)`：编码键 → top-K → softmax 权重 → 门控 → 增量传输。O(√N·d)，< 1 ms。
3. `SIL-Step(D_SIL)`：云端 L40S，每 episode ≤ 60 步（批 128），8–15 s，含更新后留出任务回归测试，掉点 > 1 pp 自动回滚 θ₀。

## 8.4 与 I-20 的最小侵入式接口

- **FSM**：不新增状态、不改状态集。S_PLAN 内部加 retrieve 子步（fuse → retrieve → gate → plan）；S_COMPLETE 判定升级为双确认，同时作为记忆写入许可。
- **商业模型调度**：成功率先验改为检索命中率加权：p̂(task) = p_base + η_ret·hit_rate(task)，hit_rate 用 EMA 维护；ρ 随成功经验自适应上升，与 I-20 的"利润率"语义一致。
- **经验刮取**：ExperienceScraper 的原有几何/形态/韵律更新**全部保留**；add_experience 命中成功时同步调用 RAM-Write——原模块升级为"参数通道 + 记忆通道"双出口，而非替换。

## 8.5 已知风险（直觉层，详细对策见产物区）

- 键空间域偏移：评测域观测超出演示覆盖（光照/视角/纹理），检索退化为噪声 → 门控必须硬回退，且监控统计可能滞后于漂移；
- 记忆污染：奖励 hacking 或误判成功 → 坏片段入库 → 双确认写入 + 入库后召回质量抽检驱逐；
- 规则合规：若赛事禁止赛中更新权重，通道 B 关闭（通道 A 属推理时上下文注入，通常合规）；若连检索都被禁 → 整体退回 I-20。

**本轮最大风险（一句话）**：检索键空间的域偏移——当评测域观测与演示记忆键分布不一致时，检索先验从"提示"退化为"噪声"，若门控阈值校准不当，坏增量会经残差通道在 1 kHz 环路中直接污染扭矩输出。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · I-21 RAM-VLA（检索增强演示记忆 + 自模仿在线学习）完整设计 · 本轮（灵感驱动循环 R1，2026-12-19）· 灵感词：演示数据、在线学习、视觉-语言-动作模型

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 检索日期：2026-12-19
> 继承关系：I-21 建立在 I-20 GMP-VLA 之上，**保留 I-20 全部模块**（GMP-Map 深度语义几何、形态感知运动学/MPC、韵律意图先验、三元变分融合、商业模型调度、FSM 闭环、经验刮取在线精炼）。**新增：演示记忆库 ℳ、检索增强动作解码（残差注入 + 门控）、双通道在线学习（通道 A 零梯度记忆检索 + 通道 B 集间自模仿蒸馏）**。目标 32 任务成功率 ≥ 46.0%（I-20 目标 44.0%，含刮取累积 44.8%）。

## 0. 结论先行

1. 本轮主张：把"经验"从只喂外围小模块（I-20）升级为**双通道喂给 VLA 主干**——通道 A 非参数检索（即时、零梯度、不可被遗忘），通道 B 参数化自模仿（集间、云端、带锚点防遗忘）；收敛为 **I-21 RAM-VLA**；目标 ≥ **46.0%**（通道 A ≥ +0.8 pp，通道 B ≥ +0.4 pp）。
2. 为什么现在：I-20 的 ExperienceScraper 已在收集 (o, μ, a, r, done)，但 95% 容量的 VLA 主干没吃到任何经验；同时赛事允许远程 API，演示数据可在赛前低成本批量生成。**数据、算力、接口三者首次同时就位。**
3. 本轮 P0：记忆库与检索增强解码（通道 A）；P1：自模仿与锚点蒸馏（通道 B）、键空间分布偏移诊断。
4. 设计原则：**故障隔离**——通道 A/B 任一失效，系统退化为 I-20 行为而非崩溃；记忆库是不可被梯度破坏的非参数资产，是参数化模型的安全网。三层降级路径：I-21 full → 仅通道 A → I-20。

## 1. 符号表（增量，继承 I-20 全部符号）

| 符号 | 含义 | 维度/域 |
|---|---|---|
| o_t, ℓ | 第 t 步观测 / 语言指令 | - |
| k = f_enc(o, ℓ) | 检索键：VLA 视觉主干 [CLS] ⊕ 语言嵌入 → 投影 → L2 归一化 | S^{255} |
| a_t | 12-DoF 动作（继承 I-19/I-20 动作空间） | ℝ^{12} |
| δa^{(h)}_t = a_{t+h} − a_t | 相对动作增量 | ℝ^{12} |
| v = [δa^{(0..H−1)}] ⊘ σ_a | 值：H=8 步归一化增量块 | ℝ^{8×12} |
| ℳ = {(k_i, v_i, m_i)} | 演示记忆库；m_i = (task_id, μ, 成功, 时间戳, 域, R_loc) | N ≤ 10⁵ |
| w_i | 检索权重 softmax(kᵀk_i/τ_ret)，τ_ret=0.07 | Δ^8 |
| â_t | 检索增强动作（残差注入后） | ℝ^{12} |
| γ_ret | 残差注入强度 ∈ [0, 0.3] | - |
| g_t | 检索质量门控 ∈ [0,1] | - |
| R(ξ), R̄_task | 轨迹回报 / 任务历史均值回报 | ℝ |
| D_SIL | 自模仿数据集（仅成功轨迹片段） | - |
| θ₀, F | 冻结锚点权重快照 / Fisher 信息对角近似 | ℝ^{|θ|} |
| hit_rate(task) | 检索片段被采纳且任务成功的 EMA 频率 | [0,1] |

## 2. 算法设计

### 2.1 演示数据来源与记忆库构建（通道 A 之"写"）

三个来源，按优先级：
1. **赛前批量生成**（~2000 条）：仿真遥操 + I-20 MPC 引导的脚本策略，覆盖 32 任务 × 5 类泛化 × 域随机化（光照/纹理/视角/桌面杂物）——域随机化的目的唯一且明确：压低命题 P1 中的 W₁(P_demo, P_eval)；
2. **赛中即时**：FSM S_COMPLETE 双确认（力矩收敛 ∧ 视觉复核）的轨迹，自动写入；
3. **云端校准回传**：/api/gmp_update 的人工修正段（若有）。

**写入协议 RAM-Write(ξ, R)**（每条 R ≥ R_th 且双确认的轨迹）：
1. 滑窗切段：stride=2，窗长 H=8，得片段 {(k_t, v_t, m_t)}；
2. 归一化：v_t ⊘ σ_a（动作空间对角尺度）；
3. 去重：与库内 k 余弦 > 0.999 且同 task_id → 跳过（防单一场景刷库）；
4. 写入 + 索引 add：O(log N)，**即写即用**——下一控制周期即可被检索；
5. 容量管理：N_max=10⁵，按 score = d_task × recency 驱逐，其中 d_task = 1 − 历史成功率（难任务演示更稀缺更值钱，与 I-20 商业模型 ω_crit 语义对齐）。

### 2.2 检索增强动作解码（通道 A 之"读"）

â_t = a_VLA(o_t, ℓ; θ) + γ_ret · g_t · Σ_{i∈N_K(k_t)} w_i · T_{i→t}(σ_a ⊙ v_i)

- 传输算子 T：平移分量直接搬运（相对增量平移不变）；旋转分量仅当 m_i.μ = μ_t 时以 R_{i→t}·δR·R_{i→t}ᵀ 传输（R_{i→t} 来自形态匹配的相对旋转），否则该三维置零；
- 门控 g_t = max_i w_i · 𝟙[top1 task_id 匹配] · 𝟙[H(w) ≤ H_max]，H_max = 0.7·log 8；
- **关键安全接线**：â_t 不直接下发电机，而是替换 I-20 α-fusion 中的 τ_VLA 输入——τ_fused = α·τ_MPC + (1−α)·τ_VLA(â_t)，MPC 侧对总输出保留可行域投影否决权（关节限位/力矩界/自碰撞），检索残差**不绕过**该投影。

### 2.3 自模仿在线学习（通道 B，集间级，云端 L40S）

每 episode 结束（20–40 s 间隙）且 R(ξ) ≥ R_th 时，D_SIL ← D_SIL ∪ 片段(ξ)，随后至多一步：

θ ← θ − η∇[ L_SIL + β_KD·L_KD + λ_EWC·L_EWC ]

- L_SIL = −𝔼_{(o,a)∼D_SIL}[ŵ(o,a)·log π_θ(a|o)]，ŵ = norm(clip(R(ξ) − R̄_task, 0))：只模仿高于该任务历史均值的轨迹；
- L_KD = 𝔼_o[KL(π_{θ₀}(·|o) ‖ π_θ(·|o))]：锚点蒸馏，防遗忘主防线；
- L_EWC = ½ Σ_j F_j (θ_j − θ_{0,j})²：Fisher 加权二次锚，兜底；
- 超参：η=1e−5，批 128，每 episode ≤ 60 梯度步，8–15 s；更新后在 8 个留出任务上回归测试，任一掉点 > 1 pp → 自动回滚 θ₀；
- **失败轨迹不进梯度**，只更新任务难度统计与驱逐优先级。

### 2.4 双通道时间结构与故障隔离

| | 通道 A（记忆检索） | 通道 B（自模仿蒸馏） |
|---|---|---|
| 梯度 | 无 | 有（小步长 + 双锚） |
| 生效延迟 | 0（下一控制周期） | 1 episode（8–15 s） |
| 运行位置 | 边缘 CPU/GPU | 云端 L40S |
| 失效后果 | 退化为纯 VLA（=I-20） | 检索路径不受影响 |
| 被污染后果 | 门控 + 召回抽检驱逐 | 留出回归 + 回滚 θ₀ 快照 |

### 2.5 与 I-20 的集成点（最小侵入）

- **FSM**：状态集 S 与转移函数 Δ 不变；S_PLAN 内部子步序 fuse → **retrieve** → gate → plan；S_COMPLETE 判定升级为双确认（力矩收敛 ∧ 视觉复核），双确认同时是 RAM-Write 的许可信号；
- **商业模型**：ρ 中的成功概率先验 p_base 替换为 p̂ = p_base + η_ret·hit_rate(task)，hit_rate 用 EMA(α=0.1) 维护——检索命中的任务利润率上升，难任务在积累经验后自然前移；
- **经验刮取**：ExperienceScraper 的几何/形态/韵律更新规则**原样保留**（I-20 §7.3），仅 add_experience 在成功分支同步调用 RAM-Write；原"每 N=5 轮轻量微调"继续执行。两套更新互不覆盖：更新对象不相交（前者是基元权重/先验，后者是记忆库与 VLA 权重）。

### 2.6 完整控制器伪代码

```python
class DemoMemory:
    """演示记忆库：非参数资产，任何梯度更新都不可触碰"""

    def __init__(self, dim_key=256, dim_val=8*12, capacity=100_000,
                 tau_ret=0.07, top_k=8, dedup_cos=0.999, gamma_max=0.3):
        self.keys = np.zeros((0, dim_key), dtype=np.float32)   # L2 归一化
        self.vals = np.zeros((0, dim_val), dtype=np.float32)   # 归一化增量块
        self.meta = []                                          # task_id, morph, ts, domain, R_loc
        self.capacity, self.tau_ret, self.top_k = capacity, tau_ret, top_k
        self.dedup_cos = dedup_cos
        self.task_stats = defaultdict(lambda: {'n': 0, 'succ': 0})  # 供 d_task 与商业模型

    def write(self, k: np.ndarray, v: np.ndarray, meta: dict) -> bool:
        if self.keys.shape[0]:
            # 去重：同任务且键几乎相同 -> 跳过（防单一场景刷库）
            same_task = np.array([m['task_id'] == meta['task_id'] for m in self.meta])
            if same_task.any() and (self.keys[same_task] @ k).max() > self.dedup_cos:
                return False
        if len(self.meta) >= self.capacity:
            self._evict_one()          # 按 score = d_task * recency 驱逐
        self.keys = np.vstack([self.keys, k[None]])
        self.vals = np.vstack([self.vals, v.ravel()[None]])
        self.meta.append(meta)
        self.task_stats[meta['task_id']]['n'] += 1
        return True  # O(log N)（生产实现换 FAISS IndexIVFFlat，写入即生效）

    def retrieve(self, k: np.ndarray, current_task_id: int, mu_t: int,
                 R_rel=None) -> Tuple[np.ndarray, float, dict]:
        """返回 (残差增量块, 门控 g, 调试信息)；K=8"""
        n = self.keys.shape[0]
        if n == 0:
            return np.zeros((8, 12)), 0.0, {'reason': 'empty'}
        sims = self.keys @ k                    # 生产实现: FAISS IVF, O(sqrt(N)*d)
        idx = np.argpartition(-sims, self.top_k)[:self.top_k]
        w = softmax(sims[idx] / self.tau_ret)
        # ---- 门控：质量三条件，任一不满足则硬回退（g=0）----
        top1_match = self.meta[idx[0]]['task_id'] == current_task_id
        entropy = -(w * np.log(w + 1e-10)).sum()
        g = float(w.max()) if (top1_match and entropy <= 0.7 * np.log(self.top_k)) else 0.0
        # ---- 增量传输：平移直搬，旋转按形态匹配传输 ----
        v_agg = np.tensordot(w, self.vals[idx], axes=(0, 0)).reshape(8, 12)
        for j, i in enumerate(idx):
            if self.meta[i]['morph'] != mu_t:
                v_agg[j, 3:6] = 0.0             # 旋转分量：形态不一致则置零
            elif R_rel is not None:
                v_agg[j, 3:6] = R_rel @ v_agg[j, 3:6] @ R_rel.T
        info = {'hit_task': top1_match, 'w_max': float(w.max()), 'entropy': float(entropy)}
        return v_agg, g, info


class SelfImitationTrainer:
    """通道 B：集间级自模仿 + 双锚防遗忘（云端 L40S）"""

    def __init__(self, theta0_snapshot, fisher_diag=None,
                 eta=1e-5, beta_kd=1.0, lam_ewc=0.5, holdout_tasks=8):
        self.theta0 = theta0_snapshot        # 冻结锚点（赛前权重快照）
        self.F = fisher_diag                 # Fisher 对角近似，无则退化为 L2 锚
        self.holdout = holdout_tasks

    def step(self, model, sil_batch) -> dict:
        w = self._adv_w(sil_batch)                       # 优势加权，clip 下限 0
        loss_sil = -(w * model.logprob(sil_batch)).mean()
        loss_kd = kl_div(model.policy, frozen(self.theta0), sil_batch.observations)
        anchor = self.F if self.F is not None else 1.0
        loss_ewc = 0.5 * (anchor * (model.params - self.theta0) ** 2).sum()
        loss = loss_sil + self.beta_kd * loss_kd + self.lam_ewc * loss_ewc
        pre = eval_holdout(model, self.holdout)
        grad_step(model, loss, self.eta)     # ≤ 60 步/episode，批 128，8-15 s
        post = eval_holdout(model, self.holdout)
        if post < pre - 1.0:                 # 留出任务掉点 > 1 pp -> 回滚
            model.params = self.theta0.copy()
            return {'rolled_back': True, 'pre': pre, 'post': post}
        return {'rolled_back': False, 'pre': pre, 'post': post}

    @staticmethod
    def _adv_w(batch) -> np.ndarray:
        # 只模仿高于该任务历史均值的轨迹（clip 下限 0，归一化）
        r_bar = task_mean_return[batch.task_ids]
        w = np.clip(batch.returns - r_bar, 0.0, None)
        return w / (w.max() + 1e-8)


class RAMVLAMapController(GMPMapController):   # 继承 I-20 全部模块
    def __init__(self):
        super().__init__()
        self.demo_memory = DemoMemory()
        self.sil_trainer = SelfImitationTrainer(theta0_snapshot=load_vla_snapshot())
        self.gamma_ret = 0.2                 # 残差注入强度
        self.eta_ret = 0.15                  # hit_rate 对利润率先验的提升系数
        self.last_R = None

    def plan_trajectory(self, t, q, qdot, task_desc, images, depth, audio_chunk, **kw):
        # ===== 1-4. 感知 / 商业模型调度 / 三元变分融合 / 形态联合优化：与 I-20 完全一致 =====
        fused, best_morph, task_id = self._i20_pipeline(t, q, qdot, task_desc,
                                                        images, depth, audio_chunk)

        # ===== 5. VLA 解码 + 检索增强（NEW，替换 I-20 第 5 步的 VLA 输入）=====
        a_vla = self.vla_model.inference(self._i20_vla_obs(q, qdot, fused, task_desc))
        k_t = self.vla_model.key_encode(images[0], task_desc)   # 复用主干特征, <1 ms
        v_res, g, ret_info = self.demo_memory.retrieve(
            k_t, task_id, mu_t=int(fused['morph_idx']),
            R_rel=self._relative_rotation(fused['geom_mean']))
        a_vla_aug = a_vla + self.gamma_ret * g * (self.sigma_a * v_res).sum(axis=0)
        # a_vla_aug 仍走 I-20 alpha-fusion + MPC 可行域投影，检索残差不绕过安全否决权
        tau_base = super().torque_loop(t, q, qdot, best_morph)
        alpha = self._fusion_alpha(fused)
        tau_fused = alpha * tau_base + (1 - alpha) * self._vla_to_tau(a_vla_aug)

        # ===== 6. 商业模型：利润率先验加入检索命中率（NEW）=====
        stats = self.demo_memory.task_stats[task_id]
        hit_rate = stats['succ'] / max(stats['n'], 1)
        p_hat = self.task_base_prob(task_id) + self.eta_ret * hit_rate
        # p_hat 送回 I-20 BusinessModelIncentive 的 rho 计算（接口不变）

        # ===== 7. episode 结束：双确认写入 + 触发通道 B（NEW）=====
        if self.last_R is not None and self.last_R >= self.R_th and self._fsm_double_confirmed():
            for seg in self._segment_last_episode(stride=2, H=8):
                self.demo_memory.write(seg.k, seg.v, seg.meta)
            self._schedule_cloud_sil()       # 异步，不阻塞实时环路
        return tau_fused, {'alpha': alpha, 'morph': best_morph,
                           'gate_g': g, 'retrieval': ret_info, 'p_hat': p_hat}
```

### 2.7 云端服务增量

```python
@app.post("/api/ram_sync")
def handle_ram_sync(edge_memories: List[dict]):
    """边缘记忆库双向聚合：云侧去重合并 -> 按 d_task*recency 裁剪 -> 下推"""
    merged = cloud_memory.merge_dedup(edge_memories, cos_thresh=0.999)
    cloud_memory.rebalance(capacity=100_000)
    return {"n_prims": cloud_memory.size(), "pushback": cloud_memory.export_top(50_000)}

@app.post("/api/sil_step")
def handle_sil_step(episodes: List[dict]):
    """通道 B：集间自模仿 + KD/EWC，更新后回归测试，掉点自动回滚"""
    result = sil_trainer.step(cloud_vla, to_sil_batch(episodes))
    return {"sil": result, "theta_version": cloud_vla.version}

@app.post("/api/ram_status")
def handle_ram_status():
    return {"mem_size": edge_memory.size(),
            "hit_rate_by_task": edge_memory.hit_rates(),
            "gate_open_ratio": edge_memory.gate_open_ratio_ema(),
            "sil_last": sil_trainer.last_result}
```

## 3. 复杂度表（增量，I-20 实时预算 95 ms 之上）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| 键编码 f_enc（复用主干 [CLS] + 投影） | O(1)（增量） | < 1 ms | L40S |
| FAISS IVF 检索 top-K（N=10⁵, d=256, nprobe=8） | O(√N·d) | 0.3–0.8 ms | CPU/GPU |
| 增量传输 + 门控 + 残差合成 | O(K·H·12) | < 0.1 ms | CPU |
| 记忆写入（含去重查询 + 索引 add） | O(log N) | < 1 ms | CPU |
| 记忆库内存 | N_max × (256+96)×4B | ≈ 140 MB | RAM |
| 通道 B：SIL+KD 每 episode（≤60 步 × 批 128） | 8–15 s | 集间 | L40S（云端） |
| **实时总增量** | - | **≤ 2 ms** | - |

I-21 实时预算 ≤ 97 ms，不触碰 1 kHz torque 环路（检索与规划同频 100 Hz，残差在周期间保持）。

## 4. 正确性论证

1. **通道 A 有界性与"最坏不劣化"**：|γ_ret·g_t·Σw_i·T(v_i)| ≤ γ_max·‖σ_a‖∞（g ≤ 1，w 为凸组合，v 有界），注入后仍经 α-fusion 与 MPC 可行域投影 → 输出扭矩恒在可行域；检索全错时 g → 0，系统精确退化为 I-20 行为，**不存在比 I-20 更差的输出路径**。
2. **通道 B 单调改进性**（SIL 论证，Oh et al. 2018 的直接应用）：clip(R−R̄, 0) 保证仅当被模仿轨迹回报高于当前策略期望时施力，此时优势加权克隆的一阶方向单调增加期望回报；L_KD + L_EWC 把 θ 约束在 θ₀ 的信任域内（‖θ−θ₀‖² 受 λ_EWC 控制），故 π_θ 对 π_{θ₀} 的 KL 有上界，遗忘可控；留出回归 + 快照回滚是工程兜底。
3. **检索有效性条件**（命题 P1 的应用）：W₁(P_demo, P_eval) ≤ δ 时 top-1 增量期望误差 ≤ L·δ → 域随机化演示生成是压低 δ 的手段，且 δ 可离线测（键空间分布诊断图），不是空口断言。
4. **写入防污染**：双确认（力矩收敛 ∧ 独立视觉复核，两者用异构模型以降低相关误判）才写库；入库后抽检——片段被检索到的 episode 若成功率低于库均值 20% → 驱逐；去重阈值防单一场景刷库。
5. **故障隔离**：通道 A/B 更新对象不相交（记忆库 vs VLA 权重），任一失效或被污染，另一通道与 I-20 原有路径不受影响；云侧断网时通道 A 独立工作；规则禁止赛中改权重时通道 B 关闭而通道 A（推理时上下文注入）通常合规——三层降级路径成立。

## 5. 实验设计

### 5.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | 检索命中率（留出法：屏蔽目标任务演示，top-K 内含同任务片段比例） | ≥ 85% |
| Offline | 键空间分布诊断：W₁(P_demo, P_eval) | ≤ δ*（由 L 与容许误差反推） |
| Offline | 通道 B 离线不劣化：加 KD 后留出任务性能 | ≥ 基线 − 0.5 pp |
| Sim | RAM 开/关端到端对比（各 500 ep） | 开 ≥ 关 + 1.5 pp |
| Sim | 学习曲线斜率（每 200 ep） | ≥ +0.15 pp/200ep |
| Sim | 门控回退测试（故意注入 30% 噪声片段） | 成功率降幅 ≤ 0.5 pp |
| Eval | 官方 32 任务 | **≥ 46.0%** |
| Eval | 1000 ep 长评估（通道 A+B 累积） | ≥ 46.8% |

### 5.2 消融

| 变体 | 预期 | 目的 |
|---|---|---|
| I-20 full（基线） | ~44.8% | 参照 |
| I-21 仅通道 B（无检索） | ~45.2% | 隔离自模仿价值 |
| I-21 仅通道 A（无 SIL） | ~45.6% | 隔离检索价值 |
| I-21 w/o KD 锚点 | 先升后崩 | 验证防遗忘必要性 |
| I-21 w/o 门控 | 低于 full | 验证门控价值 |
| I-21 w/o 双确认写入 | 污染后下滑 | 验证写入协议价值 |
| I-21 full | **≥ 46.0%** | 主张 |
| I-21 full + 1000 ep | ≥ 46.8% | 累积效应 |

### 5.3 风险开关

- 在线检索命中率（EMA）< 60% → 通道 A 硬关闭（g 恒置零）；
- 键编码延迟 > 2 ms → 降频至 100 Hz，残差在周期间保持；
- 通道 B 留出掉点 > 1 pp → 自动回滚 θ₀ 并禁用本 episode 更新；
- 记忆污染抽检：召回片段关联 episode 成功率 < 库均值 80% → 驱逐该片段；
- 云端断连 > 5 min → 通道 B 冻结，通道 A 照常（本地库仍可写可读）。

## 6. 已知风险

- **键空间域偏移（最大风险，见 §7）**：评测域观测漂移出演示覆盖 → 检索退化为噪声；对策：域随机化演示生成 + 命中率在线监控硬回退；
- **视觉复核器误判**：双确认的两个条件若使用同源模型则相关性高 → 复核器与主判定异构；
- **规则合规不确定性**：赛中权重更新是否被允许尚未确认 → 通道 B 可整体关闭，三层降级路径已备；
- **通道 B 算力竞争**：云端 SIL 与 VLA 推理共享 L40S → SIL 限频每 episode 一次、限 60 步，且可降至隔 episode 一次。

## 7. 本轮最大风险（一句话）

**检索键空间的域偏移是渐进的**：当评测域观测缓慢漂移出演示记忆的键分布覆盖时，在线命中率统计会滞后于真实分布漂移，门控在"命中率仍有 61%"的表象下持续放行已退化为噪声的检索先验，坏增量经残差通道污染扭矩输出，而系统在监控统计上看起来一切正常。
<!-- ARTIFACT:END -->