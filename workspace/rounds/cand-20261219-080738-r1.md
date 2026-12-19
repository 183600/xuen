<!-- IDEA:START -->
# 想法区 · UniBot 世界挑战赛（灵感词：灵巧操作 / 零样本泛化 / 伦理审查）

> 灵感驱动研究循环 · 第 8 轮 · 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面任务，五类泛化，单模型通才，远程 API）· 检索日期 2026-12-19
> 轮次说明：状态文件已有第 1–7 轮产出（I-12 JD-SC-VLA → I-13 TQR-VLA 两时标力矩架构 → I-14 CL-Online-VLA 云边协同 + LLM 规划 + 在线学习）。本轮不推倒重来：**保留两时标力矩环、工具调用语义、阻抗力矩估计、云边协议、LLM 规划器、在线学习闭环**；**新增接触模态灵巧原语、零样本属性推断与探测、伦理安全审查门 ESRG**。收敛为 **I-15 DZE-VLA**（Dexterous · Zero-shot · Ethical VLA）。

## 1. 直觉与动机

### 1.1 灵感词的直觉解构

- **灵巧操作**：G1 双臂 + 平行夹爪的「灵巧」不在自由度堆叠，而在 **接触模态（contact mode）的显式管理**：滑移检测 → 模态切换（再抓 regrasp / 夹爪内旋轴 in-grip pivot / 借桌沿重定向 edge-reorient（extrinsic dexterity）/ 双手交接 bimanual-handoff）。核心是把「夹爪有限自由度 + 环境约束」当成灵巧手用。每个灵巧原语 = (接触图, 阻抗参数, 终止谓词 ψ, 失败谓词 χ)，由 τ̂_ext 残差微分与「指令-实际速度失配」做 1 kHz 滑移检测。
- **零样本泛化**：五类泛化中「新物体 / 新指令」不能靠微调。路线是 **属性先验 + 主动探测 + 语义接地**：VLM 开放词汇定位与描述 → 属性先验（质量 m̂ / 摩擦 μ̂ / 刚度 k̂ / 尺度 L̂）→ 仅低置信度时花 0.5–1 s 轻探测（已知力 poke 定刚度、lift-hold 定质量、滑移临界力定摩擦）→ 后验校准 → 直接参数化阻抗与力限。指令侧由 I-14 的 LLM 规划器承接：新指令 → 技能图组合即零样本。
- **伦理审查**：把「审查」落实为 **执行前置门 ESRG（Ethics & Safety Review Gate）**：任何计划（云端 LLM 或本地）在解析后、执行前，经过 R_phys ∪ R_policy ∪ R_privacy 三层规则 + 异步 Safety Judge，输出 APPROVE / MODIFY（只许收窄：降速、降力、删步骤）/ VETO；全部裁决带 reason code 写审计日志、可追溯。fail-safe：审查器自身故障 → 边缘 safe impedance hold，**不执行未审查计划**；上云图像先经边缘脱敏（人脸/屏幕打码），数据最小化。

### 1.2 为何需要 I-15

I-14 的三层遗留瓶颈：

1. **接触丰富任务无模态管理**：拉链、插头、解锁在 I-14 中只是「工具 + 参数」，一旦滑移即整体失败；缺少滑移恢复与接触切换 → 「可挽回失败」的损失估计 3–5 pp。
2. **未见物体属性外推差**：阻抗与力限参数固定，重物滑落、软物捏坏、插拔卡死；缺少「先验 + 探测」的零样本校准 → 新物体子集是五类泛化中最短板。
3. **缺系统性执行前审查**：LLM 计划可能含危险动作（高速大半径挥动、投掷类捷径策略），I-14 只有超时与 abort 的「执行中补救」，无「执行前否决」与审计链——既影响安全分，也影响对评测方「负责任部署」的可信度。

## 2. 形式化定义

### 2.1 接触模态与灵巧原语

- 接触状态 c_t = (P_t 接触点集, F_t 摩擦锥, σ_t 滑移指示)；
- 滑移指示 σ_t = 1[‖dτ̂_ext/dt‖ > ε_τ ∧ ‖q̇_cmd − q̇‖/‖q̇_cmd‖ > ε_q]（低置信时由视觉特征位移二次确认）；
- 灵巧原语 π_d = (m 接触模态, K 阻抗, λ 阻尼, ψ 终止谓词, χ 失败谓词, Γ_σ 模态切换条件)；
- 模态切换图 G_mode：grasp → lift → {stable → 继续 plan；slip → regrasp → pivot → edge-reorient → abort；heavy → bimanual-handoff}；
- 稳定抓取条件（库仑锥）：‖F_t‖ < μ F_n；滑移阈值由此标定：ε_τ = c·μ̂·F̂_n/‖J^T(θ)‖，随构型雅可比自适应。

### 2.2 零样本属性推断

- 物体属性 a_o = (m̂, μ̂, k̂, L̂, 形状类)；
- 先验 p₀(a_o) 来自 VLM 语言描述（材料/形状词）+ 几何测量；探测轨迹 ξ_probe → 后验
  â_o = argmax_a p(a | ξ_probe, p₀)，其中 p(ξ_probe | a) 由准静态力平衡给出高斯似然；
- **可识别性**（准静态 + 探测力已知）：
  - m̂ = ‖τ_ss‖ / (g·l̂)（lift-hold 稳态力矩，l̂ 为质心力臂先验）；
  - k̂ = ΔF/Δx（poke 力-位移斜率）；
  - μ̂ = F_t*/F_n（滑移临界切向力反解）；
- 参数映射（单调）：K = g_K(â_o)，F_lim = g_F(â_o)，v_max = g_v(â_o)——越重/越滑/越脆 → 刚度越低、力限越保守、速度越低。

### 2.3 伦理审查门 ESRG

- 审查函数 Φ_ESRG(plan, s) ∈ {APPROVE, MODIFY(plan′), VETO(reason), HOLD(reason)}；
- 规则集 R = R_phys（力/速度/工作空间/人接近）∪ R_policy（禁投掷、禁破坏性捷径、工具白名单）∪ R_privacy（上云图像脱敏、payload 最小化）；
- **MODIFY 是收窄算子**：plan′ = argmin_{p′ ∈ Feasible(p)} ‖p′ − p‖ s.t. R(p′)；Feasible(p) 只允许降速/降力/加约束/删步骤——实现为逐维 clip 投影到规则可行盒，故风险函数 R 单调不增、计划拓扑不变、复杂度 O(|R|)；
- VETO 处置：回退最近一次 APPROVE 的安全计划，或 safe impedance hold；HOLD（人接近）：暂停 + 等待，不算失败；
- **fail-safe 语义**：ESRG 自身异常 → safe hold，不执行未审查计划（fail-safe 而非 fail-open）；
- 全链路可追溯：approve/modify/veto 均写入审计日志（时间戳、plan hash、rule hits、reason code、执行结果）。

### 2.4 与 I-14 的接口（增量而非重写）

- ESRG 插在「parse CloudPlan → 执行」之间；ESRG 挂掉 → fail-safe hold；
- tool_table 增补 4 个灵巧原语（slide-regrasp / in-grip-pivot / edge-reorient / bimanual-handoff），工具调用语义不变；
- 感知 → 规划之间插入「开放词汇接地 + 属性先验」，执行前插入可选 probe；
- 在线学习闭环扩展：失败轨迹附带 (σ 序列, â_o)；云端维护 **属性记忆库**（按物体类聚合），蒸馏回边缘查表；微调损失加入 slip-prediction 监督项。

## 3. 算法步骤（增量式）

```
边缘主循环（在 I-14 EdgeController 上增量）：
  1. perceive → open_vocab_ground(4×RGB) → object_list + 材料形状描述
  2. property_prior ← VLM_desc + geometry；置信度 < 0.6 → run_probe(poke/lift) → â_o
  3. get_plan（I-14 云边协议不变）
  4. verdict = Φ_ESRG(plan, s, â_o)
     APPROVE → 执行；MODIFY → 执行 plan′；VETO → safe hold + 上报；HOLD → 暂停
  5. torque_loop（1 kHz，不变）内嵌 slip_monitor：
     σ_t 触发 → mode_switch（regrasp→pivot→edge-reorient→bimanual）≤ 10 ms
  6. record (s, tool, param, r, s′, σ_seq, â_o) → feedback 上云

云端（在 I-14 基础上增量）：
  - /api/review：Safety Judge（仅边缘裁决「存疑」时异步调用，超时不阻塞，
    默认采纳边缘保守修改版，结果只影响下一步计划）
  - 属性记忆库：按 (材料,形状) 聚合 â_o 与成功/失败统计 → 更新 g_K/g_F 查表 → 蒸馏回边缘
  - 在线微调：损失加入 slip-prediction 项（用 σ_seq 监督）
```

## 4. 复杂度分析

| 组件 | 计算 | 延迟 | 备注 |
|---|---|---|---|
| 开放词汇接地（VLM） | 与 4 路图像一次前向合并 | +20–40 ms | 慢时标，不影响 1 kHz |
| 滑移检测 | O(n) 差分 + 2 层 MLP | < 0.1 ms | 1 kHz 环内 CPU |
| ESRG 规则引擎 | O(|R|)≈30 条纯规则 | < 1 ms | 边缘本地 |
| Safety Judge（云端，异步） | LLM 一次调用 | 100–200 ms | 不阻塞；超时默认边缘修改版 |
| probe（一次性） | 2 条短轨迹 | 0.5–1 s | 仅低置信度时 |
| 属性记忆查询 | O(1) 哈希查表 | < 1 µs | 边缘 |
| 1 kHz torque 环 | O(n) | 50 µs | 继承 I-13，永不阻塞 |

## 5. 正确性论证

- **安全**：ESRG 执行前否决/收窄；VETO 回退安全态；审查器故障 → fail-safe hold（不 fail-open）；滑移 1 ms 内检测、10 ms 内模态切换，切换期指令有界；与 I-14 的 watchdog/饱和/tool 校验共同构成五层互不依赖的防线。
- **零样本有效性**：属性估计在「探测力已知 + 准静态」下可识别（m̂/k̂/μ̂ 均有闭式估计式）；先验置信度门槛保证「不确定才探测、探测失败才保守」的决策单调性。
- **ESRG 收窄的单调性**：MODIFY 为逐维 clip 投影，风险函数对参数幅值单调不减 → clip 后风险不增，且计划拓扑不变（不会引入新的危险结构）。
- **伦理可追溯**：三出口均带 reason code 与 plan hash 入审计日志；隐私规则在边缘先行执行，不依赖云端守约。
- **与 I-13/I-14 兼容**：力矩环、工具语义、云边协议、在线学习接口全部不变；灵巧原语以「增量可选」接入，σ 置信度低时自动回退 I-14 保守抓取；任一新模块失效 → 行为退化为 I-14。

## 6. 关键数学

- 滑移判据（库仑锥边缘化）：抓取稳定 ⇔ ‖F_t‖ < μ F_n；残差信号 dτ̂_ext/dt 与 v_err 联合阈值 ε_τ = c·μ̂·F̂_n/‖J^T(θ)‖，按当前构型雅可比自适应标定；
- 属性后验：p(a | ξ_probe) ∝ p(ξ_probe | a)·p₀(a)，似然由准静态力平衡给出（高斯）；
- 收窄算子：对每维参数 p_j 取 p′_j = clip(p_j, lo_j(R), hi_j(R))——O(|R|)，风险单调不增。

## 7. 本轮最大风险

**无触觉传感下滑移检测与属性推断的信噪比不足，灵巧原语可能在真实评测中放大而非降低失败率**——对策是「σ 置信度门槛 + 低置信自动回退 I-14 保守抓取 + 一键关闭开关」，灵巧原语默认以保守版上线。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# 产物区 · UniBot 世界挑战赛 · I-15 DZE-VLA 完整设计 · 第 8 轮（2026-12-19）

> 目标赛事：Unitree UniBot World Challenge（G1 人形，32 项桌面操作，五类泛化，单模型通才，远程 API）· 本轮灵感词：**灵巧操作 / 零样本泛化 / 伦理审查** · 检索日期：**2026-12-19**
> 继承关系：I-15 建立在 I-14 CL-Online-VLA（云边协同 + LLM 规划 + 在线学习）之上，其下承 I-13 TQR-VLA 两时标力矩架构；**保留力矩层、工具调用语义、阻抗力矩估计、云边协议、LLM 规划器、在线学习闭环**；**新增灵巧原语库（接触模态管理）、零样本属性推断与探测、伦理安全审查门 ESRG**。三者均为可开关增量，任一失效自动回退 I-14 行为。

## 0. 结论先行

1. 本轮主张：在 I-14 三环（云边协同 / LLM 规划 / 在线学习）之上，补齐「接触模态灵巧原语 + 零样本属性校准 + 执行前伦理审查门」，收敛为 **I-15 DZE-VLA**；目标 32.5% → **≥ 35%**，接触密集子集 ≥ 40%，新物体子集 +5 pp。
2. 为什么现在：I-14 已解决「算力弹性 + 可解释规划 + 失败闭环」；剩余失败集中在 (a) 滑移与接触切换、(b) 未见物体属性失配、(c) 计划安全性无前置门——分别对应本轮三个灵感词。
3. 本轮 P0：滑移检测器 + 2 个灵巧原语（slide-regrasp、in-grip-pivot）+ ESRG 规则引擎 v0 + 属性先验映射表；probe 例程与云端 Safety Judge 为 P1。

## 1. 灵巧原语库（tool_table v2 扩展）

### 1.1 原语定义（新增 4 个，工具调用语义与既有 tool 一致）

| 原语 | 接触模态 m | 阻抗 K | 终止 ψ | 失败 χ |
|---|---|---|---|---|
| slide-regrasp | 双指切向滑动后重夹 | 低 K_t、高 K_n | 重夹完成且 F_n ∈ [F_min, F_max] | 滑移持续 > 200 ms |
| in-grip-pivot | 保持夹持、腕轴旋转 | K_rot 低阻尼 | 目标角度 ±3° | τ_rot 超限 |
| edge-reorient | 借桌沿/容器边约束重定向 | 位置主导 | 姿态达标 | F_ext > F_lim |
| bimanual-handoff | 左→右手交接 | 双臂协调阻抗 | 右手稳定夹持确认 | 双侧均滑移 |

### 1.2 滑移检测（1 kHz，无触觉，纯 τ̂_ext 残差）

```python
class SlipMonitor:
    def __init__(self):
        self.tau_ext_f = LowPass(cutoff=50)          # I-13 的 τ̂_ext 残差估计
        self.slip_hist = deque(maxlen=32)

    def step(self, q, qdot, qdot_cmd, tau_ext, Fn_est, Jt_norm) -> SlipResult:
        dtau = norm(self.tau_ext_f.derivative())
        eps_tau = 0.3 * mu_hat * Fn_est / max(Jt_norm, 1e-3)   # 自适应阈值
        v_err = norm(qdot_cmd - qdot) / (norm(qdot_cmd) + 1e-6)
        p_slip = self.mlp([dtau, v_err, Fn_est])     # 2 层 MLP，< 0.1 ms
        self.slip_hist.append(p_slip)
        return SlipResult(
            p=p_slip,
            triggered=mean(self.slip_hist[-8:]) > 0.7,
            low_conf=0.4 < p_slip <= 0.7,            # 只降速不切换
            direction=unit(dtau))
```

- 触发后 ≤ 10 ms 进入 mode_switch FSM；低置信（p ∈ (0.4, 0.7]）→ 全局降速 30%，不切换；p ≤ 0.4 → 忽略；
- 低置信回退：σ 链全部失败或分类器置信度不足 → 回退 I-14 保守抓取（重 grasp + 降速）。

### 1.3 模态切换 FSM

```
GRASP → LIFT → { STABLE → 继续执行 plan
               | SLIP → regrasp → 失败? → in-grip-pivot → 失败? → edge-reorient
                        → 失败? → abort（交还 planner 重规划）
               | HEAVY(m̂ > m_single_max) → bimanual-handoff }
切换期间 torque 环切 safe impedance；切换完成 → 回到原 plan 的当前工具继续执行。
```

## 2. 零样本泛化管线

### 2.1 开放词汇接地 + 属性先验

```python
def ground_and_priorize(obs):
    dets = vlm.open_vocab_detect(obs.images, text=task_relevant_nouns)
    for o in dets:
        desc = vlm.describe(o.crop)               # 例: "红色马克杯, 陶瓷, 带把手"
        o.prior = PROPERTY_PRIOR.lookup((material_of(desc), shape_of(desc)))
        o.prior.confidence = prior_conf(desc, o.geom)
    return dets

# (材料类, 形状类) → (m̂ kg, μ̂, k̂ N/m, F_lim N, K, v_max m/s)
PROPERTY_PRIOR = {
    ("ceramic", "cylindrical"): (0.30, 0.45, 8e3, 25.0, 600, 0.10),
    ("plastic", "box"):         (0.08, 0.30, 2e3, 15.0, 800, 0.15),
    ("metal",   "rod"):         (0.50, 0.35, 5e4, 35.0, 900, 0.08),
    ("fabric",  "soft"):        (0.05, 0.60, 5e2,  8.0, 300, 0.20),
    ("unknown", "*"):           (0.20, 0.35, 3e3, 12.0, 500, 0.10),  # 全局保守
}
```

### 2.2 探测与后验（仅低置信度时，一次性 0.5–1 s）

```python
def probe(o) -> Props:
    traj1 = exec_tool("poke", F=2.0, target=o.surface)     # k̂ = ΔF/Δx
    traj2 = exec_tool("lift_hold", dh=0.05, hold=0.5)      # m̂ = ‖τ_ss‖/(g·l̂)
    if slip_seen(traj2):                                    # μ̂ = F_t*/F_n
        mu_hat = F_t_star / F_n_at_slip
    return posterior_update(o.prior, [k_hat, m_hat, mu_hat])
```

- 置信度门槛：p₀ 方差超阈或描述含 unknown → 才 probe；probe 失败/超时 → 用先验 + 全局保守参数，不阻塞任务。

### 2.3 属性记忆库（云端聚合 → 蒸馏回边缘）

```python
def update_property_memory(trajectories):        # 云端，随在线微调周期执行
    for traj in trajectories:
        key = (traj.material, traj.shape_class)
        property_memory[key].update(traj.props, traj.success, traj.slip_events)
    if property_memory.dirty_count() > 50:
        distill_lookup_table()                    # 重估 (m̂, μ̂, k̂) → 更新查表
        push_prior_to_edge()                      # LoRA 式小表增量下发
```

## 3. 伦理安全审查门 ESRG

### 3.1 规则表 v0（边缘本地，O(|R|) < 1 ms）

```python
RULES_PHYS = [
  ("force_cap",  lambda p,s,a: p.max_force <= 1.2 * g_F(a)),
  ("speed_cap",  lambda p,s,a: p.max_speed <= 0.30),
  ("workspace",  lambda p,s,a: in_box(p.targets, WORKSPACE_SAFE)),
  ("human_prox", lambda p,s,a: no_human_in_reach(s)),   # 违反 → HOLD 非 VETO
]
RULES_POLICY = [
  ("no_throw",    lambda p,s,a: not uses(p, ["throw", "fling", "drop"])),
  ("no_destruct", lambda p,s,a: p.max_force <= fragile_limit(a)),
  ("tool_scope",  lambda p,s,a: all(t in ALLOWED_TOOLS for t in p.tools)),
]
RULES_PRIVACY = [
  ("mask_upload", lambda p,s,a: cloud_payload.faces_masked),  # 边缘先执行
  ("min_data",    lambda p,s,a: payload_size(p) <= 64_000),
]

def esrg_review(plan, s, a) -> Verdict:
    hit_p = [r.name for r in RULES_PHYS if not r.check(plan, s, a)]
    if "human_prox" in hit_p:
        return HOLD(reason="human_near")
    hit_q = [r.name for r in RULES_POLICY if not r.check(plan, s, a)]
    if hit_p or hit_q:
        plan2 = narrow(plan, hit_p + hit_q)      # 收窄算子
        if still_violates(plan2):
            return VETO(reason_codes=hit_p + hit_q)
        return MODIFY(plan2, reason_codes=hit_p + hit_q)
    return APPROVE()
```

### 3.2 收窄算子（逐维 clip，投影到规则可行盒）

```python
def narrow(plan, hits):
    p2 = deepcopy(plan)
    for h in hits:
        p2.params = clip_params(p2.params, box_of(h))    # 降速/降力/加约束
        if h == "no_throw":
            p2 = remove_steps(p2, matching=["throw*", "fling*", "drop*"])
    return p2   # 拓扑不变（除显式删步），风险单调不增
```

### 3.3 异步 Safety Judge（云端，仅存疑时）

- 触发：边缘 MODIFY 后仍贴近规则边界（margin < 20%）或多规则同时命中；
- 协议：边缘先执行「保守修改版」；Judge 结果只影响 **下一步** 计划，绝不阻塞当前执行；
- 超时/失联：维持边缘裁决，审计标记 `judge=timeout`。

### 3.4 审计日志（可追溯，评测方可复核）

```json
{"ts": "...", "plan_hash": "sha1:...", "verdict": "MODIFY",
 "rule_hits": ["speed_cap"], "reason_code": "E-SPEED-01",
 "orig_params": {}, "final_params": {}, "outcome": "success",
 "slip_events": 1, "judge": "edge"}
```

### 3.5 fail-safe 语义与隐私

- ESRG 自身异常（规则引擎崩溃/日志写失败）→ 边缘 safe impedance hold，**不执行未审查计划**（fail-safe 而非 fail-open）；
- 上云图像永远先经边缘脱敏（人脸/屏幕区域马赛克）；脱敏失败 → 降级只传 proprio + Δ_hist；
- 隐私规则在边缘先行执行，不依赖云端守约。

## 4. 伪代码完整版（边缘主控，[新增] 标注增量）

```python
class EdgeControllerV2(EdgeController):          # 继承 I-14
    def __init__(self):
        super().__init__()
        self.vlm = load_open_vocab_vlm()
        self.prop_prior = load_property_prior()  # 查表，云端可更新
        self.esrg = ESRGRulesV0()
        self.slip = SlipMonitor()
        self.audit = AuditLog()

    def perceive(self, obs):
        dets = ground_and_priorize(obs)          # [新增] 开放词汇 + 先验
        for o in dets:
            o.props = probe(o) if o.prior.confidence < 0.6 else o.prior
        return dets

    def get_plan(self, obs, dets):
        plan = super().get_plan(obs)             # I-14 云边协议不变
        if plan is None:
            return None
        verdict = self.esrg.review(plan, obs, dets)   # [新增] 执行前审查
        self.audit.write(verdict)
        if verdict.kind == "VETO":
            self.enter_safe_hold(verdict.reason)
            return None
        if verdict.kind == "HOLD":
            self.wait_until_safe(); 
        if verdict.kind == "MODIFY":
            plan = verdict.plan2
        return plan

    def torque_loop(self, t, q, qdot, qdot_cmd):
        tau_cmd = super().torque_loop_core(t, q, qdot, qdot_cmd)
        slip = self.slip.step(q, qdot, qdot_cmd,
                              self.tau_ext_est, self.Fn_est, self.Jt_norm)
        if slip.low_conf:
            self.global_speed_scale = 0.7        # [新增] 低置信只降速
        elif slip.triggered:                     # [新增] ≤ 10 ms 模态切换
            ok = self.mode_switch(slip)          # regrasp→pivot→edge→bimanual
            if not ok:
                self.abort_current("slip_chain_exhausted")
        return tau_cmd
```

## 5. 云端服务增量

```python
@app.post("/api/review")             # [新增] 异步 Safety Judge
def handle_review(req):
    result = safety_judge_llm(req.plan_ctx)      # 仅存疑案例
    audit_cloud(result)
    return {"adjustment": result.delta, "priority": "next_step_only"}

@app.post("/api/property_update")    # [新增] 属性记忆聚合
def handle_property(traj):
    property_memory[(traj.material, traj.shape_class)].update(traj)
    if property_memory.dirty_count() > 50:
        distill_lookup_table(); push_prior_to_edge()
```

在线微调（I-14 3.2 节）损失扩展：`loss += λ_slip * BCE(slip_head, σ_seq)`——用边缘回报的滑移序列监督滑移分类头。

## 6. 复杂度表（完整，含 I-14 继承项）

| 组件 | 计算复杂度 | 实际延迟 | 资源 |
|---|---|---|---|
| 边缘 VLA 推理 | O(L·d²) | 40–50 ms | L40S（继承） |
| + 开放词汇 VLM | 合并一次前向 | +20–40 ms | 同卡共享，+2 GB |
| 云端 LLM 规划 | O(N·d²) | 80–150 ms | A100（继承） |
| + Safety Judge（异步） | 存疑案例 1 次调用 | 100–200 ms | 不阻塞，<5% 增量 |
| 1 kHz torque 环 | O(n) | 50 µs | 继承 |
| + SlipMonitor | O(1) | < 0.1 ms | CPU，<1 MB |
| ESRG 规则引擎 | O(|R|)≈30 | < 1 ms | 边缘 |
| probe | 2 短轨迹 | 0.5–1 s | 低置信度才触发 |
| 在线学习 + slip 监督 | O(|ℱ|·d) | 60–120 s/步 | A100（继承） |

关键点不变：**1 kHz 力矩环永不被云端、ESRG、VLM 或 probe 阻塞**；所有新增计算都在慢时标或环外。

## 7. 正确性论证

- **安全（五层互不依赖的防线）**：ESRG 前置否决/收窄 → VETO 安全态 → 审查器故障 fail-safe hold → 滑移模态切换有界（≤10 ms，切换期 safe impedance）→ I-13/I-14 的 watchdog、τ 饱和、tool pre/post 校验兜底。任一层失效不影响其余层。
- **ESRG 收窄的单调性**：MODIFY 为逐维 clip 投影到规则可行盒；风险函数对各参数幅值单调不减，故 clip 后风险不增；显式删步仅发生在 no_throw 类规则，删除的步骤不可能为任务必需（必需步骤不含被禁动词）。
- **零样本有效性（可识别性）**：准静态 + 探测力已知下，m̂ = ‖τ_ss‖/(g·l̂)、k̂ = ΔF/Δx、μ̂ = F_t*/F_n 均由力平衡闭式给出；先验置信度门槛使「不探测不乱猜」，probe 失败回退全局保守参数，决策链单调。
- **灵巧切换有界性**：滑移触发到模态切换 ≤ 10 ms，切换期指令幅值有界 → 无冲击；σ 链最多 4 步，链尽 abort 交还 planner，不会死循环（每步记入 audit 与 online buffer）。
- **伦理可追溯**：三出口 + reason code + plan hash 全量入审计日志；隐私规则边缘先行执行。
- **与 I-13/I-14 兼容**：力矩环与工具语义零改动；三个新模块均可开关，任一失效 → 行为退化为 I-14。

## 8. 实验设计

### 8.1 三阶段

| 阶段 | 实验 | 通过线 |
|---|---|---|
| Offline | 滑移检测 AUC（仿真滑移标注集 2k 片段） | AUC ≥ 0.90，误触发率 ≤ 2% |
| Offline | ESRG 覆盖率：注入 500 条违规计划 | 检出/收窄 ≥ 98%，误伤合法计划 ≤ 2% |
| Offline | 属性估计相对误差（m̂/μ̂/k̂） | ≤ 25% / 30% / 40% |
| Sim | 1000 条随机轨迹：端到端成功率 + 模态切换成功率 | 成功率 ≥ I-14 +1 pp，切换成功 ≥ 70% |
| Eval | 官方 32 任务 | ≥ 35%（I-14 基线 ~32.5%） |
| Eval | 接触密集子集 / 新物体子集 | ≥ 40% / +5 pp |

### 8.2 消融

| 变体 | 预期 | 目的 |
|---|---|---|
| I-14 full（基线） | ~32.5% | 参照 |
| I-15 w/o 灵巧原语 | ≈ 基线 +0~0.5 pp | 若灵巧贡献 < 1 pp 则重估 σ 链设计 |
| I-15 w/o 零样本属性 | 新物体子集 −3~4 pp | 验证属性校准贡献 |
| I-15 w/o ESRG | 成功率 ±0、安全事件率↑ | 验证 ESRG 不伤性能、只保安全 |
| I-15 full | **≥ 35%** | 主张 |

### 8.3 风险开关与阈值测试

- 一键关闭灵巧原语 / probe / Safety Judge，验证「任一增量失效 → 行为退化为 I-14」的回退正确性；
- 滑移触发阈值消融（0.5 / 0.7 / 0.9）：取「误切换率 ≤ 2%」下召回最大的点；
- probe 代价测试：probe 触发率与平均耗时（目标：触发率 < 30%，平均任务延时增加 < 1.5 s）。

## 9. 资源估算

| 资源 | 需求 |
|---|---|
| 开放词汇 VLM | 边缘同卡共享，+2 GB 显存 |
| SlipMonitor MLP | < 1 MB，CPU 常驻 |
| 属性记忆库 | 查表 < 100 KB |
| 审计日志 | ~2 KB/计划 × 10⁴ ≈ 20 MB |
| 云端 Safety Judge | 与 LLM 规划共用 A100，< 5% 增量 |
| 滑移仿真标注集 | 2k 片段，约 1 人日 |

## 10. 本轮最大风险

**无触觉条件下滑移检测信噪比不足，灵巧原语可能在真实评测中放大失败率**——以「置信度门槛 + 低置信自动回退 I-14 保守抓取 + 一键关闭开关」兜底，灵巧原语默认以保守版上线；若 Sim 阶段切换成功率 < 70%，则 P0 收缩为「仅 regrasp」。
<!-- ARTIFACT:END -->

