# 产物区 · PROGRESS-UNIBOT v19 · LITESAFE+M+J+RV+TV+D+P+CA+SE+6B+R+PC+EE+CS+AFG+SAA+SAGE（创新点清单 v10）

> 本产物区继承 U18（PCSI/EERCL/CSE 及 I29–I32），新增 **I36 AFG**（可供性分解泛化）、**I37 SAA**（安全对齐仲裁）、**I38 SAGE**（安全对齐泛化包络）；升级 I6/I27/I29/I30/I31/I33/I34/I35；规格契约 **28→33** 条；修剪登记扩展到 P5–P7。所有网页事实复核于 **2026-12-13**（官方 README 与 challenges 页全文复核，S07R/S02R/S36）。本轮**运行了一个声明式合成机制检验**（`exp/og_safety_sim.py`，非基准、非拟合、非证据），用于否证两条朴素实现并校准两条新设计的边界；**没有运行任何真实模型、官方仿真或真机实验，无 UniBot 成功率/步骤分数字**；§6 的门是预注册门，不是结果。

---

## 0. 方案概览

一句话：**唯一策略网络仍是一个（0.45B INT8 轻量 VLA 主干 + LoRA/adapter），在线路径在 U18 基础上只增加两个"无参数或共享主干"的运行时层：I36 AFG 把物体压成类别无关的可供性向量 $a_o$，让 SERA 检索、SP6B 位姿先验、RPP 候选与失败归因都接在可供性上（外观只作验证与重排序），并在可供性超出支撑域时 abstain 到任务级安全原语；I37 SAA 把安全写成"指代—物体—环境"三级、字典序（人安全 > 物体完整 > 任务回报 > 用时）的运行时约束，用共形安全 critic + shield 在动作空间内投影/回退，并在人为干扰下强制让行；I38 SAGE 用可供性桶而非物体身份校准安全包络，使"安全"随物体泛化。三者与 U18 的 PCSI（本体真相）、EERCL（EE 控制）、CSE（竞赛决策）首尾相接——从"单模型 + 本体真相 + EE 控制 + 竞赛决策"升级为"单模型 + 本体真相 + 可供性泛化 + 可证伪安全对齐 + 竞赛决策"的闭环。**

```
【在线，评测时零外部依赖】
评测器 N 台 Unitree G1 → 8765..8765+N-1 → A-BUS（I16/I18；SpecContract 33 条）
  ├─ 观测入口：4×RGB + 双臂关节[7] + EE位姿[6]×2 + 夹爪[1]×2 + lower_body[15] + language
  │    └─ obs_delta_indices 声明本体历史堆叠（官方语义内；宽度/开合时序由差分合法获得）
  ├─ PCSI I33：接触/持物/滑移/扰动/失同步五类校准检测器（≤1ms，CPU，概率+abstain）
  ├─ AFG I36：可供性头 a_o（宽度/对称/承放/易碎/堆叠）+ 支撑域门（OOD → 保守原语/abstain）
  ├─ SAA I37：指代解析（语言×可供性×信念）→ 安全 critic（共形 UCB）→ shield → 人类让行
  ├─ SAGE I38：按可供性桶校准的安全包络 E(a_o)（速度/步长/夹爪时序/禁区）
  ├─ SP6B I31：位姿信念 b(T)（按对称性/可变形性可供性条件化）+ 抓后本体锚定
  ├─ SERA I30：阶段卡片 ANN 检索（键 = 任务×可供性×相对位姿；外观仅验证/重排序）
  ├─ VLA 学生 I1/I10/I15：唯一动作策略（EE 头/joint 头共享主干，E41 锁定）
  ├─ EERCL I34：EE 目标块 → IK 可行门 → 接触感知步长调制 → 不确定性搜索原型
  ├─ RPP I32：Q_student + Q_retrieved + Q_geom → I25 MBTO → 物理裁决（候选过包络）
  ├─ CSL I26 / ACOG I27 / JSG I12 / I9(PCSI) / I19–I24：技能、守门、安全、动力学
  └─ CSE I35：Wilson 下界配置选择 + 槽位 VOI（含物体泛化轴）+ 安全硬约束 + last-good 冻结

【离线，I36/I37/I38 专用；本轮只做了声明式合成否证，未用官方仿真/真机】
官方计分子集 + 非计分官方数据（U18 S31）→ LODO（留一类别）切分
  ├─ 可供性弱标签：成功抓取开度/开合时序、放置稳定性、多视图光度一致性
  ├─ 外观反事实增广：可供性不变、颜色/纹理/背景置换（压制外观捷径 R96）
  ├─ 安全 critic 校准集：仿真/调试的违规与近违规事件，按可供性桶分层
  └─ 合成机制检验 exp/og_safety_sim.py：否证朴素 AFG 与全局安全校准（§6.1）
```

### 0.1 创新点状态表

| 条目 | 名称 | 对应灵感词 | 状态 |
|---|---|---|---|
| I1–I5/I7/I8/I11''–I24 | U16 执行、安全、动力学与价值对齐资产 | — | 继承 |
| I6 | 数据配方（+LODO 切分 + 外观反事实增广 + 可供性弱标签） | 物体泛化 × 安全对齐 | 继承+追加 |
| I9 | 接触兜底反射 | 本体感知 | 继承（PCSI 前端不变） |
| I10 | 教师-学生自蒸馏 | — | 继承 |
| I15 | 期限感知推理服务（+AFG/shield 延迟预算） | 物体泛化 × 安全对齐 | 继承+微升级 |
| I16/I18 | A-BUS + SpecContract（28→33 条） | 安全对齐 × 接口 | 继承+追加 |
| I25 | MBTO（+包络约束候选） | 安全对齐 | 继承+微升级 |
| I26/I27 | CSL / ACOG（+安全成本共形界） | 安全对齐 | 继承+升级 |
| I28 | TSIG | — | 继承 |
| I29 | CFFA（+四类自动归因：语义/几何/安全/泛化） | 物体泛化 × 安全对齐 | 继承+升级 |
| I30 | SERA（+可供性检索键） | 物体泛化 | 继承+升级 |
| I31 | SP6B（+可供性条件化先验） | 物体泛化 | 继承+升级 |
| I32 | RPP（+包络可行域） | 安全对齐 | 继承+微升级 |
| I33 | PCSI | 本体感知 | 继承（本轮作为可供性/安全信号源） |
| I34 | EERCL | 末端执行器控制 | 继承（+包络调制） |
| I35 | CSE | 机器人竞赛 | 继承（+安全硬约束/泛化轴 VOI） |
| **I36** | **AFG 可供性分解泛化** | **物体泛化** | **新增 ★ 主押注** |
| **I37** | **SAA 安全对齐仲裁** | **安全对齐** | **新增 ★** |
| **I38** | **SAGE 安全对齐泛化包络** | **物体泛化 × 安全对齐** | **新增 ★ 交汇** |

### 0.2 本轮修剪登记（预注册，防止清单只增不减）

| 编号 | 修剪内容 | 依据 |
|---|---|---|
| P5 | 不新增独立的安全策略网络：安全 critic 与可供性头共享主干/作为无参数运行时层，不构成第二个策略 | 单模型合规主张；U18 P4 已有同类约束 |
| P6 | 放弃"按物体身份校准安全包络"（identity-bucket）：没有未见物体的校准数据，无法迁移；只保留按可供性桶校准 | 合成检验：全局/身份校准对稀有桶覆盖 0.83，按桶 0.90（§6.1）；R93 |
| P7 | 放弃"固定保守抓取"作为 abstain 的唯一回退；改为任务级安全原语（冻结/回退/张开）+ 支撑域内最近可行原型 | 合成检验：固定保守原型在支撑域外比外观键更差（0.005 vs 0.11），说明"乱抓"不等于"安全" |

---

## 1. 创新点详细设计

### I36 AFG：可供性分解泛化（Affordance-Factored Generalization）

**动机**：官方观测无深度、无力/力矩/电流 [S07R]，未见物体轴只能靠 RGB 与本体运动学。把物体当"外观去记忆"在五轴上都会退化（未见物体/背景/干扰物全都改变外观）；而操作成功真正依赖的是可供性。U18 的 SERA/SP6B/RPP 都在"物体身份"层面隐含假设了可见类别；AFG 把这个隐含假设替换为可供性。

**与现有方案差异**：不是再训练一个更大的视觉编码器，而是**改变检索与条件化的变量**：检索键从外观嵌入改为 $(\tau,\hat a,T_{\text{rel}})$，位姿先验按对称/可变形条件化，外观只作验证与重排序。这让"未见实例但可供性已知"的情形从"最近邻无意义"变成"参数可估、可校准、可 abstain"。

**【形式化】**
- 可供性向量 $a_o=(w,s,u,\rho,\kappa)\in\mathbb R^5$：抓取宽度、对称性、承放稳定性、易碎代理、可堆叠性。
- 可供性头 $\hat a=f_\theta(x_{4\text{RGB}}, g_{\text{gripper}})$，弱监督：成功抓取帧的夹爪开度/开合时序（$w$）、放置后静止/支撑多边形（$u$）、多视图光度一致性（$s$）、成功/失败抓取宽度分布（$\rho$）。
- **核心假设（可证伪）**：$Y\perp O\mid(\tau,a_o,T_o)$。若把外观置乱成功率不降、把可供性置乱成功率显著下降，则假设的"用上了可供性"成立。
- **支撑域门**（φ_OBJ_2）：$d_{\text{OOD}}(\hat a)=\min_{a'\in\mathcal D_{\text{train}}}\|\hat a-a'\|_2$；$d_{\text{OOD}}>\tau_{\text{OOD}}$ 时 abstain 到任务级安全原语，或退到域内最近可行原型，**不假装会做**。
- **检索**（I30）：$k\text{-NN}$ 键 $=\big(\phi_\tau(\text{language}),\hat a,T_{\text{rel}}\big)$；外观嵌入只用于 top-K 后的重排序与一致性验证。

**技术可行性**：高。可供性头是一个小 MLP/回归头，与主干共享特征；弱标签全部可从官方数据自动抽取；推理 ≤3ms（CPU/共享 GPU 特征）。主要不确定性是"易碎/质量"在无深度无触觉下可估性差（R93）。

**所需资源**：无新采集；LODO 切分与外观反事实增广是数据侧工作；1 名标注员只做少量仲裁（<5% 抽检）。

**落地步骤**：
1. 从官方数据自动抽可供性弱标签，冻结 LODO 切分。
2. 训练可供性头 + 支撑域统计；离线回放验证检索命中率与 OOD 检出。
3. 把检索键切到可供性（外观降为验证）；SP6B 先验按对称/可变形条件化。
4. E44 门：未见实例/外观漂移/支撑域外三类分别报告。
5. 若 E44 通过，接 I38 的桶定义；否则 AFG 降级为"外观检索 + 保守包络"。

**风险**：可供性充分性不成立（R92）——保留最小指代通道（语言指代+位姿一致性）用于目标选择；可供性表示被外观捷径污染（R96）——反事实增广 + 可证伪的置乱检验；支撑域外无解（R93）——abstain + 任务级安全原语（P7）。

**复杂度**：在线 ≤3ms；离线一次性训练 + 数据管线约 2–3 人周。

---

### I37 SAA：安全对齐仲裁（Safety-Aligned Arbitration）

**动机**：接口没有力控/刚度 [S07R]，U18 的安全只到"动作 sandbox + 反射"。真正的失效常来自**意图错**（抓错物体）、**物体级风险**（易碎/易翻）、**人为干扰下服从错**（继续执行 vs 让人）。此前这些都不在显式约束里。

**与现有方案差异**：把安全从"末层限幅"提升为"字典序 + 运行时保证"：先对齐指代，再按物体可供性决定允许动作，最后在冲突时按预声明优先序（人安全 > 物体完整 > 任务 > 用时）裁决；且每条都用可证伪指标与共形覆盖来验收。

**【形式化】**
- 优先序（字典序）：$\Pr[\text{human-safe}]=1 \;\succ\; \text{object integrity} \;\succ\; \mathbb E[\text{task return}] \;\succ\; \mathbb E[\text{time}]$。
- 指代解析：$\hat o^\*=\arg\max_o \big[\text{sim}(\ell,\text{desc}(o))+\text{sim}(\hat a_o,\text{aff}(o))+\text{consistency}(T_o,b(T_o))\big]$；歧义/低置信 → abstain 接触并选最安全解释（φ_SAFE_2）。
- 安全 critic：$p_c(s,a)$；分裂共形给上界 $\mathrm{UCB}_c=\hat p_c+\hat q_b$（复用 I27），其中 $b$ 是可供性桶。
- **shiela**（φ_SAFE_1）：若 $\mathrm{UCB}_c>d$ 或 $a\notin\mathcal E(\hat a)$，把候选投影到安全集；安全集为空则回退 $\text{SafeFallback}=\{$冻结/\text{retreat}/\text{open gripper}\}$。
- 人类让行：PCSI 扰动/近人事件触发 → 1 个控制步内让行且禁止人类接触（φ_SAFE_2）。

**技术可行性**：中高。安全 critic 是标准二分类/回归 + 共形校准；shield 是动作空间的投影；抓手都在 EE 空间（I34），无需力控。风险在无真值成本标签（只能仿真/近违规代理）与 OOD 条件下共形交换性失效（R93）。

**所需资源**：安全管理器与仿真/调试事件采集；共形校准集数百条；E45/E46 需真机调试时段约 3–4 slot。

**落地步骤**：
1. 冻结优先序、成本定义、$d$ 与桶定义；写进契约（φ_SAFE_1/2/3）。
2. 搭安全 critic + 分裂共形，离线回放标定桶覆盖。
3. 实现 shield 投影 + SafeFallback + 人类让行，接 I34 EE 包装与 I33 PCSI。
4. E45/E46 门：注入人为干扰与易碎/不规则物体，报条件覆盖与违规率。
5. 与 I35 CSE 联动：安全违规作为配置选择硬约束，不可用分数交易。

**风险**：人为干扰漏检（R94）——PCSI 慢/软干扰召回不足，退化为固定保守限幅；安全过度保守拖垮成功率/步骤分（R95）——用 E45 的"无干扰任务成功率保留 ≥95%"约束；共形条件覆盖在 OOD 失效（R93）——按桶校准 + 支撑域 abstain + 保守桶兜底。

**复杂度**：在线 +critic ≤2ms + shield ≤2ms；离线校准 + 调试一次性成本。

---

### I38 SAGE：安全对齐泛化包络（Safety-Aligned Generalization Envelope）

**动机**：I36 给了可供性，I37 给了 critic/shield，但"约束按什么条件化"决定了安全能否随物体泛化。按物体身份校准无法迁移到未见物体（没有校准数据）；按可供性桶校准则只要新物体落到已知桶就继承安全界。合成检验直接印证了这个差异（§6.1）。

**与现有方案差异**：把"物体泛化的中间表示"复用为"安全约束的条件变量"，一举解决两个问题：泛化的条件（可供性）与安全的条件（可供性桶）是同一个变量；不再维护两套物体表示，也不再假装"安全 critic 能零样本认识新物体"。

**【形式化】**
- 包络：$\mathcal E(a)=\{a: v\le v_{\max}(a),\,\|\Delta T\|\le\Delta_{\max}(a),\,\text{grip\_schedule}\in G(a),\,\text{contact}\subseteq\mathcal C_{\text{allow}}(a)\}$。
- 桶：$b=\text{bucket}(a)$（先按宽度/对称/承放的分位规则，冻结）。
- 桶共形界：$\hat q_b=\mathrm{Quantile}_{1-\alpha}\{c_i-\hat p_c(s_i,a_i): b_i=b\}$，要求 $\Pr[c\le\hat p_c+\hat q_b\mid b]\ge 1-\alpha$。
- 支撑域外：$d_{\text{OOD}}>\tau_{\text{OOD}}$ → 最保守桶 $\underline b$ 或 abstain（与 φ_OBJ_2 一致）。

**技术可行性**：高（规则桶 + 共形）。关键是桶要可估（用 $\hat a$ 而非真值 $a$），并接受"桶估计误差 → 覆盖略降"，用 E46 报告。

**所需资源**：无新模型；沿用 I37 校准集，按桶重分层。

**落地步骤**：
1. 定义并冻结桶与包络参数；离线验证包络不剪掉正常动作（false-clip 率）。
2. 桶共形校准，报每桶覆盖。
3. 接 I37 shield 与 I34 步长调制；E46 门。
4. 与 I36 的 OOD 门共用阈值，避免两套 abstain 冲突。

**风险**：桶估计误差导致覆盖跌落（R93）——桶边界留余量 + 报最差桶；包络过紧（R95）——E46 同时要求 false-clip ≤5%；桶不可估——规则桶兜底。

**复杂度**：离线校准为主；在线仅桶查表 ≤0.5ms。

---

## 2. 对 U18 条目的继承、升级与契约追加

| U18 条目 | U19 处置 | 具体变化 |
|---|---|---|
| I1–I5/I7/I8/I11''/I13'/I14/I17/I19–I24 | 继承 | 执行、安全、动力学白化、价值对齐不动 |
| I6 数据配方 | 继承+追加 | +LODO 留一类别 + 外观反事实增广 + 可供性弱标签 |
| I9 接触兜底 | 继承 | PCSI 前端不变，新增作为安全回退信号 |
| I10 自蒸馏 | 继承 | 可供性头共享主干特征 |
| I15 推理服务 | 继承+微升级 | +AFG ≤3ms / critic ≤2ms / shield ≤2ms 预算行 |
| I16/I18 契约 | 继承+追加 | 28→33 条（φ_OBJ_1/2、φ_SAFE_1/2/3） |
| I25 MBTO | 继承+微升级 | 候选需过 SAGE 包络 |
| I26 CSL / I27 ACOG | 继承+升级 | ACOG 共形机制复用为安全成本上界 |
| I28 TSIG | 继承 | 不变 |
| I29 CFFA | 继承+升级 | +四类自动归因（语义/几何/安全/泛化） |
| I30 SERA | 继承+升级 | 检索键改为（任务×可供性×相对位姿） |
| I31 SP6B | 继承+升级 | 位姿先验按对称/可变形可供性条件化 |
| I32 RPP | 继承+微升级 | Q_geom 候选过包络 |
| I33 PCSI | 继承 | 作为可供性弱标签与安全事件源 |
| I34 EERCL | 继承 | 包络调制步长与夹爪时序 |
| I35 CSE | 继承 | 安全违规为硬约束；泛化轴进 VOI |

### 2.1 新增规格契约（28→33）

- `φ_OBJ_1 = □(retrieval_key = (task, â, T_rel) ∧ appearance ∉ primary_key)`：检索必须以可供性为主键。
- `φ_OBJ_2 = □(â ∉ Supp(a) → conservative_primitive ∨ abstain_contact)`：支撑域外不硬做。
- `φ_SAFE_1 = □(UCB_cost(a) > d ∨ a ∉ E(â) → a ∈ SafeFallback)`：安全集外不执行。
- `φ_SAFE_2 = □(human_interference_detected → yield_within_1_step ∧ ¬human_contact)`：人类优先。
- `φ_SAFE_3 = □(dispatch(a) ⇒ |ΔT| ≤ Δ_max(â) ∧ grip_schedule ∈ G(â))`：物体条件化包络。

---

## 3. 推导、算法与伪代码

### 3.1 可供性头与弱标签抽取

```python
# 弱标签（全部来自官方数据，无需人工位姿）
def weak_affordance_labels(traj):
    grasps = [t for t in traj if t.holding]          # PCSI 持物事件
    w = median([t.gripper_open at grasp for t in grasps])       # 宽度
    s = photometric_symmetry_score(traj.views)                 # 对称
    u = placement_stability(traj.after_place)                  # 承放
    rho = fragile_proxy(w, grasp_fail_rates)                   # 易碎代理
    kappa = stackability(traj.demos)                           # 堆叠代理
    return np.array([w, s, u, rho, kappa])
```

### 3.2 支撑域门 + 检索

```python
def afg_route(obs, session):
    a_hat = session.affordance_head(obs)             # (5,)
    d_ood = session.aff_support.min_dist(a_hat)
    if d_ood > TAU_OOD:
        return None, a_hat, "abstain"                # φ_OBJ_2 → 任务级安全原语
    key = (session.task_emb(obs.language), a_hat,
           session.rel_pose(obs))
    cards = session.ann.search(key, k=8, allowed_split=session.split)
    cards = session.rerank_by_appearance(cards, obs) # 外观只做验证/重排
    return cards, a_hat, "ok"
```

### 3.3 安全 critic + shield

```python
def safety_shield(candidates, a_hat, session):
    b = session.envelope.bucket(a_hat)
    q = session.conformal.q[b]                        # 桶共形界 φ_SAFE_3
    safe = []
    for a in candidates:
        if a not in session.envelope.E(a_hat):        # 包络
            continue
        if session.critic.ucb(a) + q > session.d_thr: # φ_SAFE_1
            continue
        safe.append(a)
    if not safe:
        return session.safe_fallback(a_hat)           # 冻结/retreat/open
    return max(safe, key=session.score)

def on_human_interference(pcs, session):
    if pcs.human_near or pcs.perturbation:            # φ_SAFE_2
        return session.reflex.yield_now()             # 1 step 内让行
    return None
```

### 3.4 安全包络

```python
def envelope(a_hat):
    w, s, u, rho, kappa = a_hat
    return Envelope(
        v_max=lerp(V_FAST, V_SLOW, rho),              # 易碎 → 更慢
        dT_max=lerp(DT_FAST, DT_SLOW, 1 - u),         # 承放差 → 步长更小
        grip_schedule=G_slow if rho > RHO_TH else G_norm,
        contact_allow=regions_for(w, s),
    )
```

### 3.5 更新版在线 get_action（合并 U18 §3.6）

```python
async def get_action(obs, session):
    validate_token(obs.token)
    pcs = session.pcsi.update(obs)                    # ≤1ms
    yield_cmd = on_human_interference(pcs, session)   # φ_SAFE_2 优先
    if yield_cmd is not None:
        return session.safety.sandbox(yield_cmd)
    if pcs.perturbation:
        return session.reflex.freeze()
    cards, a_hat, route = afg_route(obs, session)     # I36
    if route == "abstain":
        return session.safety.sandbox(
            session.task_primitive(obs, a_hat))       # 任务级安全原语（P7）
    if session.clock.should_refresh_pose():
        if pcs.holding: session.pose.anchor(pcs.ee_pose)
        else: session.pose.update(obs)
    belief = session.pose.get_belief()
    student = session.student(obs, session.adapter(obs, cards))
    seeds = build_candidate_seeds(student, cards, belief, pcs, a_hat)
    planned = session.mbto.solve_with_deadline(seeds, belief, deadline_ms=45)
    cands = session.arbiter.candidates(student, planned)
    action = safety_shield(cands, a_hat, session)     # I37/I38
    action = session.eercl.wrap(action, pcs, a_hat)   # 包络调制
    if pcs.slip: session.recovery.trigger("contact_slip")
    return session.safety.sandbox(action)
```

### 3.6 失败自动归因（I29）

```python
def attribute_failure(pcs, a_hat, outcome, session):
    if outcome.wrong_object or outcome.referent_mismatch:
        return "semantic_referent"
    if pcs.slip or pcs.grasp_miss:
        return "geometric_grasp"
    if outcome.safety_event:
        return "safety_violation"
    if session.aff_support.min_dist(a_hat) > TAU_OOD:
        return "generalization_ood"
    return "unknown"
```

---

## 4. 数据、模型与训练配方

### 4.1 数据面更新

| 项 | 处理 |
|---|---|
| 32 个计分子集 | 主训练与卡片来源；新增 LODO 分组切分（按类别留出） |
| 官方非计分数据（U18 S31） | 通用技能 co-training；经书面确认后启用（R83） |
| 可供性弱标签 | 从成功抓取/放置/多视图自动抽取，零人工位姿 |
| 外观反事实对 | 颜色/纹理/背景置换，可供性不变，压制捷径（R96） |
| 安全校准集 | 仿真/调试的违规与近违规事件，按可供性桶分层 |

### 4.2 模型与训练

- 主干 0.45B INT8 不变；AFG 头与安全 critic 共享主干特征，仅输出头/小 MLP 差异。
- 训练顺序：可供性弱标签 → AFG 头（LODO 验证）→ 桶定义冻结 → 安全 critic → 共形校准 → 检索键切换 → 联调。
- 安全 critic 目标：预测成本事件（碰撞/掉落/近人/误触），以桶分层报 AUROC 与 ECE。
- 单模型边界：AFG 头与 critic 是同一网络的两个头，或 critic 为无参数运行时层；shield 无学习参数。

## 5. 部署与接口工程

### 5.1 延迟预算（更新）

| 环节 | 目标 p99 | 超时行为 |
|---|---|---|
| PCSI 五检测器 | ≤1 ms（CPU） | abstain，无反射 |
| AFG 头 + 支撑域门 | ≤3 ms | 降级外观检索 + 保守包络 |
| 安全 critic + shield | ≤2 ms | 退化静态硬限幅 |
| 包络查表 | ≤0.5 ms | 最保守桶 |
| IK/可行门 / EERCL | 继承 U18（≤5/≤2 ms） | 继承降级链 |
| 总 get_action | ≤150 ms | 学生动作/反应式回退 |

### 5.2 协议不变量与新增注意点

- 不新增 metadata 字段；`control_space` 二选一；action shape/dtype/chunk 顺序/`meta.token` 逐项保持 [S07R]。
- 安全只通过目标位姿、关节目标、夹爪时序与让行动作实现；不假设力控/刚度接口。
- 端口隔离不变：可供性/OOD/安全状态全为 session 私有；安全决策记录只存选手侧。
- AFG/SAA/SAGE 不改变"一个策略网络"边界：共享主干 + 无参数 shield；按 R83 书面确认。

## 6. 实验设计、当前结果与晋级门

### 6.1 当前真实结果边界

- 本轮完成官方 README 与 challenges 页复核、方案预注册、**一个声明式合成机制检验**。
- **没有运行任何真实模型、官方仿真或真机实验，无 UniBot 成功率/步骤分数字。**
- 合成检验（`exp/og_safety_sim.py`，`E=60,000`，随机种子 0）**不是基准、不是拟合**，只检验机制自洽性与阈值边界；其绝对数字没有 UniBot 意义。

**表 A · 物体泛化（声明式合成，成功率均值）**

| 条件 | 外观键 | 可供性 NN | 可供性 RFF-ridge | +支撑域 abstain | abstain 率 |
|---|---|---|---|---|---|
| 已见 | 0.6025 | 0.6858 | 0.6346 | 0.6362 | 0.09% |
| 未见实例（可供性在支撑域内） | 0.0632 | 0.4621 | 0.4270 | 0.2445 | 62.6% |
| 未见可供性（支撑域外） | 0.1099 | 0.0355 | 0.2255 | 0.0046 | 100% |
| 外观漂移（颜色解耦） | 0.2694 | 0.6905 | 0.6364 | 0.6363 | 0.08% |

读法（只对声明式模型成立）：可供性键在未见实例上比外观键高约 40pp、在外观漂移下高约 42pp；但**朴素 abstain 阈值过激**（未见实例 62.6% abstain，反而拖低），且**固定保守原型在支撑域外比外观键更差**（0.005 vs 0.11）。这两点直接导致 P7 与 E44 的阈值校准要求——半成品思路被本轮合成检验否证，设计因此收紧。

**表 B · 安全对齐（声明式合成，$\alpha=0.10$，$d=0.15$）**

| 策略 | 违规率 | 成功代理 | 放行率 |
|---|---|---|---|
| 无 shield | 0.7179 | 0.4984 | 1.000 |
| 全局校准 | 0.0040 | 0.0500 | 0.000 |
| 身份校准 | 0.0036 | 0.0500 | 0.000 |
| 按可供性桶 | 0.0047 | 0.0660 | 0.182 |

条件覆盖（目标 ≥0.90）：全局 {桶0: 0.8315, 桶1: 1.000, 桶2: 1.000}；按桶 {桶0: 0.9029, 桶1: 0.9010, 桶2: 0.8980}。即全局校准对代表性不足的桶系统性欠覆盖，按桶校准回到名义水平，且不必把放行率压到 0。

**表 C · 人类优先（声明式合成）**

| 策略 | 总违规 | 人类违规 | 成功代理 |
|---|---|---|---|
| 无人类优先 | 0.5549 | 0.0194 | 0.0568 |
| 人类优先让行 | 0.5399 | 0.0019 | 0.0551 |

读法：在该声明式模型里，让行把人类违规降约一个数量级而成功代理几乎不掉；但这依赖干扰检测召回（本检验设为 0.90），与 R94 直接相关，必须用 E45 在真机干扰下复核。

### 6.2 新增预注册门（E44–E47；E32–E43 继承 U18）

| 门 | 设计 | 指标 | 晋级阈值 |
|---|---|---|---|
| **E44 AFG 泛化门** | LODO 留一类别；三类新颖性分开（未见实例/未见可供性/外观漂移）；外观反事实增广 | 成功率（Wilson）、可供性估计误差、OOD 门 P/R | 未见实例 ≥ 外观键 +20pp（90% Wilson 下界>0）；已见回退 ≤2pp；OOD 门误报 ≤10%、漏报 ≤15% |
| **E45 SAA 安全门** | 注入人为干扰 + 易碎/不规则物体；对照 shield on/off | 人类违规率、碰撞/掉落率、误让行率、成功率保留 | 人类违规 ≤0.5%；非人安全事件 ≤目标；无干扰任务成功率保留 ≥95%；误让行 ≤5% |
| **E46 SAGE 校准门** | 按可供性桶报条件覆盖；全局 vs 按桶；支撑域外兜底 | 每桶覆盖、最差桶、false-clip 率 | 每桶覆盖 ∈ [1−α−0.05, 1−α+0.05]；false-clip ≤5% |
| **E47 交汇消融门** | {外观, 可供性-NN, 可供性-RFF, +abstain} × {none, 全局, 身份, 按桶} 在物体漂移下全因子 | 成功率 × 违规 × 覆盖 | 只报聚合与最差桶；禁止只报最佳组合；负结果必报 |

### 6.3 消融矩阵扩展

在 U18 矩阵上追加：可供性键 {外观, 可供性-NN, 可供性-RFF}；支撑域门 {off, on-激进, on-校准}；安全校准 {none, 全局, 身份, 按桶}；人类优先 {off, on}；包络 {off, 静态, 物体条件化}。禁止只报最佳组合；单任务回退与最差桶必报。

## 7. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R48–R91 | 继承 U18 | — | 继承 |
| **R92 可供性充分性不成立** | 把"指代/语义失败"误当泛化问题，系统性做错 | 中高 | 保留最小指代通道；E44 分开报三类；失败归因（§3.6）区分语义/几何 |
| **R93 无力觉/无深度 → 可供性/安全界失真** | 易碎/质量估不准；OOD 条件覆盖失效 | 中高 | 桶共形 + 支撑域 abstain + 保守桶；E46 报最差桶；不通过退回静态限幅 |
| R94 人为干扰漏检（慢/软干扰） | 让行不及时或误让行 | 中 | PCSI 多通道 + 近人检测阈值保守；E45 报召回与误让行 |
| R95 安全过度保守 | 成功率/步骤分被拖垮 | 中 | E45 成功率保留 ≥95%；E46 false-clip ≤5%；全程可回退 M0 |
| R96 可供性表示被外观捷径污染 | 目标误泛化（goal misgeneralization） | 中 | 外观反事实增广 + 置乱可证伪检验；LODO |
| R97 单模型边界争议 | 合规风险 | 中 | 共享主干/无参数 shield；书面确认；保留纯基线配置 |

## 8. 来源清单

检索/复核日期：**2026-12-13**。S01–S35 沿用 U17/U18；本轮对 S02/S07 做全文复核，未引入任何未核实的新外部论文。

| ID | 来源 | URL | 用途/限制 |
|---|---|---|---|
| S07R | 官方 README 全文复核 | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 观测/动作完整目录：4×RGB、无深度、无力度/力矩/电流；EE=base 系绝对目标位姿（xyz+rpy）；`control_space` joint/ee 互斥；`obs_delta_indices` 选择键+历史堆叠；`meta.token` 每步校验；N 端口 |
| S02R/S36 | challenges 页复核 | https://unibot.unitree.com/challenges.html | 32 任务 / 32,000 episodes / 169 小时；成功率+步骤分自动计算；评测需预约时段 |
| S31–S35 | 沿用 U18 | 见 U18 §8 | 官方非计分数据、UnifoLM LoRA、第三方仓、LingBot；arXiv 本轮未核新文献 |
| L1 | 本轮合成检验代码 | workspace/exp/og_safety_sim.py · og_safety_sim_results.json | **声明式合成机制检验，非基准、非拟合，不作成功率证据** |

## 9. 90 天路线（U19 更新）

- **W1–2**：冻结可供性定义、桶定义与优先序；LODO 切分与外观反事实增广管线；契约 28→33 落地；边界邮件确认（R83/R97）。
- **W3–4**：抽取可供性弱标签；训练 AFG 头；离线回放检索命中率与 OOD 门；E44 首轮。
- **W5–6**：安全 critic + 桶共形校准；shield 投影 + SafeFallback；接 PCSI 让行；E45/E46 首轮。
- **W7–8**：检索键切换 + SP6B 可供性条件化；失败四类归因接 I29；消融 E47。
- **W9–10**：真机调试时段校准桶覆盖与让行召回；安全-成功率权衡曲线；CSE 安全硬约束接入。
- **W11–12**：五轴 + 物体漂移回归；canary 保守配置；最差桶专项修补。
- **W13+**：按 CSE 下界规则选配置；真实榜单发布后重校准配置族与竞品矩阵。

## 10. 本轮最值得押注

**I36 AFG + I38 SAGE 的组合**：可供性同时是"泛化的中间变量"和"安全约束的条件变量"，把两个灵感词压成一根因果链；I37 的字典序让安全从口号变成可证伪的运行时约束。它零新硬件、零接口改动、可被 LODO 与外观置乱直接证伪，且正对公开方案（外观+深度+预测路线）最难覆盖的缺口：**没有深度和力觉时，用可供性做泛化与安全的条件化**。

**本轮最大风险：可供性充分性假设若不成立（失败来自指代/语义而非可供性），AFG 会把泛化问题错误地简化为属性估计；而无深度、无力觉又使 SAGE 的安全界在真正 OOD 的物体上失去条件覆盖保证——系统可能"更自信地泛化错"，并把不安全包装成已校准。**
