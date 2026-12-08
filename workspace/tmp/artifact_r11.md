# UB-V2-RL1 产物：SC2M-17（TEMPO-CUE-v11 / UniBot-V12-TRV）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v11**：Task-conditioned Multi-fidelity Evaluation with Tool Oracle, Mobile Manipulation & Battery Aware plus OOD Detection & Flow Matching, Depth Grounding, VLA Action Flow & Grasp Verification, Multi-Sensor Credibility Inference, Few-Shot Shrinkage Calibration & Safety-Gated Arbitration, **T**ri-mechanism **R**oadmap **V**erification with rigidity-decomposed point-cloud **R**egistration & grounded **V**QA；发布名 **UniBot-V12-TRV**（统一单模型系统第十二个版本化交付-三机制路线图验证版）。

继承 SC2M-16（TEMPO-CUE-v10 / UniBot-V11-MSC）全部资产：MSCI/FSC/SGL/GVM 力矩通道、DGM/VFA/GVM、BAM 投影 RLS、归因式 OOD、流质量门、四源融合（Def 31–36）与可信度融合（Def 37–41）全部服役；新增 **PRD 刚性分解配准器、GVQ 蒸馏验证问答头、VRM 验证路线图** 三个模块与 **融合 v3 机制分层修订**（P-36'）。PRD/GVQ 为事件级统计，VRM 为任务环级结构，推理期零额外梯度，1kHz 关节环零改动。

## 2. 符号定义（新增，继承符号同 SC2M-15 Def 31–36 与 SC2M-16 Def 37–41）

| 符号 | 含义 | 维度/域 |
|---|---|---|
| M = {OPT, SEM, CON, EXT} | 互证机制集：光学 / 语义 / 接触链 / 预言机 | — |
| OPT = {geo_diff, geo_rig}，CON = {tac, trq}，SEM = {sem}，EXT = {ext} | 机制内成员（CON 内相关性显式建模） | — |
| R_obj | 物体 ROI（DGM affordance + Scene-Ont 给出） | — |
| (R̂, t̂) ∈ SE(3) | PRD 配准估计的刚体变换（D_pre↾R_obj → D_post↾R_obj） | — |
| ρ_rig ∈ R≥0 | 非刚性残差 = 鲁棒核下最优刚体拟合后的 RMSE | — |
| r_in ∈ [0,1] | 内点率（弃答门） | — |
| ΔT_ee = T_ee(t)⁻¹·T_ee(t−Δ) | 末端运动学位移（编码器里程计，与深度失效机制物理独立） | SE(3) |
| d_exp = ΔT_ee·p̂_obj | 抓取成功时物体的期望位移 | R³ |
| κ_rig, κ_t, ρ_in | 刚性残差阈 / 运动学一致阈 / 内点弃答阈（FSC 标定） | R>0 |
| m_r = min((κ_rig−ρ_rig)/κ_rig, (κ_t−‖t̂−d_exp‖)/κ_t) | 双门 margin 统计量 | R |
| s_geo_rig = σ(w_r(m_r−θ_r)/σ̂_r) | 刚性分解通道评分；不收敛 ∨ r_in<ρ_in ∨ QM<0.6 → ⊥ | [0,1]∪{⊥} |
| q_contract | VRM 契约生成的验收问句（对象/效果/区域槽位） | — |
| (a_pre, a_post) ∈ {yes,no,unsure}² | GVQ pre/post 双问答案 | — |
| conf_vqa = softmax_{T_v} 最大概率 | GVQ 置信（温度 T_v 校准） | [0,1] |
| θ_ab | 弃答阈：conf_vqa < θ_ab 或双问方向不一致 → ⊥ | [0,1] |
| s_sem = conf_vqa·1[计票] | 语义通道评分；否则 ⊥ | [0,1]∪{⊥} |
| η ∈ R^15 | 校准参数向量（SC2M-16 的 10 维 + κ_rig, κ_t, ρ_in, T_v, θ_ab），按类索引，FSC 收缩 | — |
| VRM = (V, E, {C_k})，C_k = (P_pre_k, P_eff_k, M_k, ω_k) | 验证路线图：里程碑 DAG + 契约（前置/效果谓词、最小机制数、节点权重） | — |
| x^obj, Σ^obj | 物体位姿链状态（PRD ΔT̂ 级联）与协方差（锚点/重检测收缩） | SE(3), R^{6×6} |
| c_m = −(1/β)·log Σ_{j∈m} ũ_j e^{−βc_j}（β=4） | 机制可信度（成员 soft-min 悲观聚合） | [0.05,1] |
| ŝ_m = Σ_{j∈m, s_j≠⊥} ũ_j ŝ_j，ũ_j ∝ w_j^prior·c_j | 机制内评分聚合（全 ⊥ → 机制 ⊥ 不计票） | [0,1] |
| W_m ∝ w_m^prior·c_m；w^prior：w_OPT=w_geo+w_rig, w_SEM=FSC 标定, w_CON=w_tac+w_trq, w_EXT=w_ext | 机制间融合权重（单纯形归一） | — |
| σ̂² = Σ_m W_m²·σ̂_m²，σ̂_m² = Σ_{j∈m} ũ_j²σ_j²（σ_sem² += ε_cal²） | 融合方差（ε_cal 为 GVQ 校准误差膨胀项） | R≥0 |
| L=2 | 跨步矛盾触发时长（连续已确认节点数） | — |
| N | 空手锚点间隔（默认 10，R-T58/矛盾触发时自适应 → 5，继承） | — |

## 3. 形式化定义

### 定义 42（PRD 刚性分解配准器）
```
输入：D_pre, D_post 的 ROI 子云 P_pre, P_post（voxel 0.02, n_max=300，继承 P_sub 管线）
初值：T_0 = ΔT_ee 施加于 p̂_obj（运动学初值；编码器误差与深度失效机制物理独立）
鲁棒配准：Geman-McClure 核 point-to-plane ICP，≤20 次迭代，KD-tree 邻域
输出：(R̂, t̂, ρ_rig, r_in)；ρ_rig = 收敛后残差的鲁棒 RMSE，r_in = 内点占比
双门统计量：
  刚性门：ρ_rig ≤ κ_rig（κ_rig 由 F57 回放成功事件残差分布 + F59 伪影负样本标定，≈3σ_D）
  运动学门：‖t̂ − d_exp‖ ≤ κ_t（κ_t 由 F57 标定；编码器误差与深度误差独立 → 联合假阳 ≤ α_r²）
评分：m_r = min(双门 margin)；s_geo_rig = σ(w_r·(m_r − θ_r)/σ̂_r)
弃答纪律：ICP 不收敛 ∨ r_in < ρ_in ∨ QM < 0.6 → s_geo_rig = ⊥，geo 通道 = Def 34 差分（零等价）
机制归属：OPT = {geo_diff, geo_rig}，机制内按 ũ_j 加权并联
物理依据：抓取成功 ⇒ 物体随末端刚体运动（A8）；深度伪影（透明洞/飞点/标定漂）⇒ 残差场非刚性
或变换与运动学矛盾——「几何虚假自信」在表示层被判死，不再依赖闩锁事后拦截（R-T51 下沉）
```

### 定义 43（GVQ 蒸馏验证问答头——SEM 语义机制）
```
离线（F61 蒸馏窗口，不计分）：VLM teacher 在每任务类 ≤500 组验收 QA 上生成闭集答案与置信；
  student = 共享 trunk（RGB 编码器 + lang_emb 已存在）上的 1.2M 参数闭集头 {yes,no,unsure}，
  蒸馏损失 = KL(teacher‖student) + 交叉熵；离线一次，推理期零梯度（单模型纪律保持）
在线（事件级，≤1Hz）：
  问题：q_contract 由所在 VRM 节点契约生成（「{对象} 是否已 {效果}？」）
  双问门：I_pre 与 I_post 各答一次；计票 ⟺ a_pre/a_post 与期望方向一致（pre 期望 no、post 期望 yes）
    且 conf_vqa ≥ θ_ab；任一 unsure 或方向不符 → s_sem = ⊥（单帧幻觉攻击需同时骗过两帧且方向相反）
  评分：s_sem = conf_vqa·1[计票]
校准：温度 T_v 与弃答阈 θ_ab 入 FSC 扩项（η ∈ R^15），伪标签门（tac×trq 一致）不变；
  选择性预测保证弃答外校准（A7：ECE ≤ ε_cal），σ_sem² += ε_cal² 膨胀入 LCB（命题 8 继承）
机制归属：SEM = {sem}；与 OPT 失效负相关（透明物体深度失效而 RGB 完好，F61）、与 CON 失效机制无关
```

### 定义 44（VRM 验证路线图）
```
结构：VRM = (V, E, {C_k})；节点 = 里程碑（planner 的 Pi 分组），|V| ≤ 8；
  契约 C_k = (P_pre_k, P_eff_k, M_k, ω_k) 由 F62 模板槽填充自动生成（对象/效果/区域）；
  M_k = 节点确认所需最小机制数（默认 2，高危节点 3 → 强制 ext）
节点状态机：open → confirmed（≥M_k 机制一致 ∧ p̂_k ≥ θ_conf）/ failed（p_safe_k < θ_fail）；软契约允许跳过
位姿链：x^obj_{k+1} = x^obj_k ⊕ ΔT̂_k（PRD 级联），Σ^obj 累积 Σ_T；
  空手锚点 / GVQ 指点 / 深度重检测时 Σ^obj 收缩（矛盾被掩盖概率 q_p ≤ 0.15，F57 标定）
跨步矛盾检验：P_pre_{k+1}(x^obj) ∧ ¬P_eff_k(x^obj) 持续 L=2 个已确认节点
  → 全线 c×0.5、强制 TOC 兜底、锚点间隔 N:10→5（继承 R-T58 自适应）——慢漂移路径级现形（命题 14）
重规划迁移：LOCAL_REPLAN 时保留已确认边界（F63 部分得分不丢），丢弃未确认证据，重建后缀 DAG
计分对齐（F63）：任务分 = Σ confirmed ω_k；自报接受 ≤10% 抽查预言机复核（按节点不确定性
  重要性采样），虚报扣 3 倍——诚实性由「证据契约 + 抽查」双保险
```

### 定义 45（验证融合 v3：机制分层 + 双层 fail-safe，含零等价）
```
层内（机制内）：ŝ_m = Σ_{j∈m, s_j≠⊥} ũ_j ŝ_j，ũ_j ∝ w_j^prior·c_j（继承 Def 37 可信度）；
  全成员 ⊥ → 机制 ⊥（不计票）
机制可信度：c_m = soft-min_{j∈m} c_j = −(1/β)·log Σ_{j∈m} ũ_j e^{−β c_j}（β=4）——
  悲观聚合：CON 内任一成员被链路漂移污染 → 整个机制降权（相关性显式建模，不重复计票）
层间（机制间）：W_m ∝ w_m^prior·c_m 单纯形归一；p̂ = Σ_m W_m ŝ_m
方差：σ̂² = Σ_m W_m²·σ̂_m²，σ̂_m² = Σ_{j∈m} ũ_j² σ_j²（σ_sem² += ε_cal²）；
  p_safe = clip(p̂ − 1.64σ̂, 0, 1)（Def 40 LCB/物理分歧闩锁/生存吸收态原样继承，输入升级为机制层）
零等价命题：PRD 关（geo_rig≡⊥）∧ GVQ 关（sem≡⊥）∧ VRM 关 ∧ c≡1 ∧ m≡1 ∧ b̂≡0 ∧ K=0 时，
  M 退化为 {OPT={geo_diff}, CON={tac,trq}, EXT}；代数：w_OPT=w_geo，w_CON=w_tac+w_trq，
  层内 ŝ_CON = (w_tac·ŝ_tac + w_trq·ŝ_trq)/(w_tac+w_trq)，故
  p̂ = w_geo·ŝ_geo + (w_tac+w_trq)·ŝ_CON + w_ext·ŝ_ext ≡ Σ_j w_j·ŝ_j（归一后与 Def 35/41 逐点相同）
  —— 回归测试 C47 的构造性基础；PRD 单独弃答时 geo 逐位等价 Def 34
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，v12 增量三处）
```python
def task_loop_v12():
    D, QM = read_depth_aligned()                                  # F55，继承
    phi_depth, H_map, normals, afford = dgm_forward(D)            # 继承 Def 31
    P_sub = voxel_subsample(D, res=0.02, n_max=300)
    ood_class = attribute_ood(d_rgb, d_depth)                     # 继承 Def 32
    xi, f_joint, force_cons, E_pct, bam_ood = bam_step_projected_rls()   # 继承 Def 36
    omega_flow = flow_quality_gate(recon_err)                     # 继承 P-32'
    tau_eff, eta_eff = terrain_and_check(phi_rgb, phi_tactile, d_depth)  # TAM 继承

    msci = msci_read()                                            # 继承（只读可信度状态）
    eta_c = fsc_get_or_adapt(task_class)                          # 继承（η ∈ R^15 扩项）
    vrm = vrm_build_or_migrate(Pi, F62_templates, confirmed_frontier)    # NEW①：DAG + 契约
    x_obj, Sig_obj = prd_pose_chain_update(vrm, msci.anchors)     # NEW②：位姿链传播/收缩
    if vrm.contradiction(x_obj, L=2):                             # NEW③：跨步矛盾
        msci.latch_all(G=5); force_toc(); anchor_interval = 5
    delta_geo = gamma_geo_max * QM * msci.c_m["OPT"]              # 机制级可信度进先验

    gq = [grasp_quality(g, normals, base_pose) for g in topK(afford, 5)] \
         if current_op.type == "grasp" and QM >= 0.6 else None
    is_sparse_prime = geometric_sparse(scene_ont, gq, phi_rgb) * zeta(tau_eff)
    beta_verify = (0.9*(1 - is_sparse_prime) + 0.1*is_sparse_prime) * eta_eff * xi

    Pi, budget = planner_task_distilled(lang_emb, scene_ont, M_adj, is_sparse_prime,
                                        beta_verify, xi, gamma_est, Q_obs_val, E_budget,
                                        p_safe_cap=msci.p_safe, eta=eta_c,
                                        roadmap=vrm, x_obj=x_obj, ood_class, gq)  # 契约进规划器
    mobile_queue = []
    for op in Pi:
        op_m = mobile_primitive_plan_v10(op, H_map, P_sub, tau_eff, E_budget, ood_class)  # 继承
        if op_m.type in ("grasp", "insert", "place"):
            c = build_condition(lang_emb, scene_ont, phi_fused, op_emb(op), E_pct, ood_class)
            chunk = vfa_sample(v_theta, c, warm_start=prev_chunk_tail)                    # 继承 Def 33
            op_m.action_chunk = chunk if vfa_gate(chunk, gops_nominal(op),
                                                 omega_flow, QM, ood_class) else gops_nominal(op)
        mobile_queue.append(op_m)
    skill_queue.push(mobile_queue, budget)
    if episode_step % anchor_interval == 0 and anchor_budget > 0:
        empty_hand_anchor()                                           # 继承 Def 38（F60 预算内）
```

### 技能环（100Hz，事件驱动验证管线）
```python
def verification_event_v12(op, vrm_node):
    s = {}
    ok_rig, s["geo_rig"] = prd_rigidity(D_pre_roi, D_post_roi, dT_ee, eta_c)  # NEW Def 42
    if op.type == "grasp" and base_stationary(min_frames=2) and QM >= 0.6:
        s["geo"] = p_succ(depth_differencing(D_pre, D_post, T_odom))          # Def 34 继承
    s["sem"] = gvq_dual_question(I_pre, I_post, vrm_node.q_contract,
                                 T_v, theta_ab)                               # NEW Def 43
    s["tac"] = tactile_score(F_profile, F_min, F_max, eta_c)                  # Def 38 继承
    s["trq"] = trq_signature(tau_window_0p5s, b_hat_tau, eta_c)               # Def 38 继承
    trigger_ext = (n_mech_avail(s) < vrm_node.M_k or msci.consensus_disagree()
                   or msci.latched or vrm.contradiction)                      # 配额再降 ≥20%
    s["ext"] = toc_verify(...) if trigger_ext else None

    for j in members(s):                                                      # Def 37 继承
        msci.innovation_test(j, clip(s[j] - msci.b[j], 0, 1))
    p_hat, p_safe = mechanism_fuse_v3(s, msci.c)                  # Def 45：双层融合 + LCB
    vrm_node.account(p_hat, p_safe, x_obj)                        # Def 44：契约记账 + 矛盾检验

    update_verify(op, p_hat * (1 - ux.uncertainty_bud))           # E_score 口径（继承）
    budget -= (op.limit - op.verify)
    if p_safe < op.safe * eta_eff * xi or msci.survival_mode:
        return LOCAL_REPLAN                                       # 触发 vrm.migrate(frontier)
    if chunk_dev_monitor() > tau_dev:
        return CHUNK_TRUNCATE_AND_FALLBACK                        # 继承
    return DONE

def empty_hand_anchor():                                          # 继承 + 位姿链收缩
    lift_no_payload(T_w=0.5)
    b_hat_tau = 0.5*b_hat_tau + 0.5*torque_residual()
    Sig_obj *= 0.7                                                # NEW：锚点收缩位姿协方差
    anchor_budget -= 1                                            # F60：每回合 ≤3 次
```

### 关节环（1kHz，零改动）
PRD/GVQ 均为事件级（≤1Hz），力矩签名聚合在技能环 100Hz（继承）；配准/VQA/深度差分禁入 1kHz 环，三环延迟纪律不变。

## 5. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| PRD 配准 + 双门 | 0.4–1.2ms/事件（300 点 × ≤20 迭代 + KD-tree；运动学初值收敛快） | O(P_sub + KD-tree) ≈ 0.3MB | 事件级 ≤1Hz；弃答 O(1) |
| GVQ 双问 | 2×2.5ms = 5ms/事件 | 头参数 1.2M int8 ≈ 1.2MB | 事件级 ≤1Hz；离线蒸馏 0.5 GPU·天 |
| VRM 契约/传播/矛盾 | O(|V|) ≤ 8 一次性 + O(1)/事件 | O(|V|·|C|) 可忽略 | 任务环级；重规划迁移 O(|V|) |
| 融合 v3 | O(|J| + |M|) ≤ 10 次比较，≤0.05ms/事件 | O(|J|) | 事件级 |
| MSCI/FSC/SGL/GVM | 继承（合计 ≤0.1ms/事件） | 继承 | η 扩项至 R^15 |
| 任务环增量 | +0.8ms ≪ 100ms 预算 | +1.5MB | DAG/位姿链只读为主 |
| 技能环增量 | ≤6ms/事件（事件触发） | — | 事件率 ≤1Hz，预算充裕 |
| **关节环** | **零改动（≤0.85ms p99 保持）** | — | 配准/VQA/签名禁入，纪律保持 |

## 6. 正确性论证（命题级，含假设与论证边界）

**假设声明**：(A4′)（弱化）通道噪声在给定隐变量 p* 条件下 sub-Gaussian 且偏置校正后无偏；**机制间**条件独立（OPT/SEM/CON/EXT 四机制间），机制内相关性显式建模（CON 内 tac/trq 允许相关）——A4 从通道级弱化到机制级（诚实化而非放松）；(A5) 验证事件间独立（继承）；(A6) 元先验可辨识（继承，η 扩项后留一类交叉验证复核）；(A7) GVQ 选择性校准：弃答外温度校准误差 ECE ≤ ε_cal（F61 蒸馏留出集验证）；(A8) 刚性先验：抓取成功事件中物体在验证窗内做刚体运动（非刚性形变幅度 ≤ κ_rig 对应量级）。

**命题 11（机制级检出界——修复被相关性击穿的防线）**：设 CON 机制整体被同链路慢漂移污染（ŝ_tac, ŝ_trq 同向偏置 ≥ Δ）。由 (A4′)，OPT 与 SEM 无偏且机制间独立，各以概率 ≥ 1−δ（δ ≤ 0.2，F57/F61 标定）给出分歧证据（OPT：刚性门或运动学门 reject；SEM：双问门低分），ext 因配额不计入界。单事件未检出概率 ≤ δ² ≤ 0.04；由 (A5)，连续 W₁=3 个被污染事件内未进入 suspect 的概率 ≤ δ⁶ ≤ 6.4×10⁻⁵。**对照 SC2M-16**：其名义界 q³ ≤ 5.1×10⁻⁴ 把 tac/trq 当独立通道计票；接触链塌缩场景下有效异机制证词仅 geo（ext 配额门），真实 3 事件漏检 ≈ δ³ ≈ 8×10⁻³——TRV 不是「多一个通道」，是把界从被相关性击穿状态恢复到机制级平台。经验检验即 C43。**边界**：A4′ 仍要求 OPT/SEM/CON 机制间独立——同源物理成因（R-T64）同时欺骗多机制时失效，由 EXT 抽查与生存吸收态兜底。

**命题 12（刚性检验的分离界）**：由 (A8)，成功事件的 ρ_rig ~ sub-Gaussian(σ_rig)；伪影事件的非刚性幅度 ≥ a_art。取 κ_rig ∈ (3σ_rig, a_art)（F57 成功残差分布 + F59 伪影负样本标定，双端可分时存在），则：P(伪影被拒) ≥ 1 − α_r、P(成功被拒) ≤ α_r（α_r ≤ 0.05，标定保证）；运动学门的误差源（编码器/标定）与深度残差独立，联合假阳 ≤ α_r² ≤ 2.5×10⁻³。透明洞等致内点不足的场景走弃答（r_in < ρ_in → ⊥）——**弃答纪律保证「无证词」优于「伪证词」**，此时 geo 逐位退回差分（零等价）。经验检验 C44。**边界**：a_art 与 3σ_rig 不可分（伪影幅度与噪声同量级）时检验退化，仅剩运动学单门；κ_rig 标定依赖 F59 负样本覆盖伪影类型。

**命题 13（GVQ 选择性校准与幻觉门）**：由 (A7)，弃答外 s_sem 校准误差 ≤ ε_cal；σ_sem² += ε_cal² 膨胀入 σ̂ 后，命题 8 的 LCB 覆盖在含 SEM 融合下保持（P(p_safe ≤ p*) ≥ 95%）。双问门：单帧幻觉攻击需同时使 pre/post 两帧答案与期望方向一致地错误，对抗子集上拦截率 ≥ 1 − η_hall（C45 验证 η_hall ≤ 0.15）；双帧一致的对抗攻击归入 R-T64 同因欺骗。**边界**：teacher 盲点被蒸馏原样继承（student 不可能比 teacher 更懂接地），ε_cal 只覆盖答案层；弃答率上升即通道静默退化，由 C45 弃答率 ≤20% 门监控。

**命题 14（路线图跨步一致性）**：设某机制慢漂移使节点效果谓词虚高，而位姿链 x^obj 无偏或锚点有界（Σ^obj 增长被锚点间隔 N ≤ 10 与 PRD 噪声约束，矛盾被掩盖概率 q_p ≤ 0.15，F57 回放标定）。则子节点前置 P_pre_{k+1}(x^obj) 与父节点效果 P_eff_k(x^obj) 的矛盾在 ≤ L=2 个后续已确认节点内以概率 ≥ 1 − q_p² ≥ 97.7% 触发——慢漂移从「逐事件可伪装」（只依赖事件噪声独立性 A5）变为「路径级留痕」（几何簿记，不依赖事件噪声独立性）。经验检验 C46。**边界**：x^obj 本身被漂移污染（配准与漂移同源）时检验失效，归入 R-T64；重规划迁移错误由 C46 迁移正确率 ≥98% 门监控。

**命题 15（双层降权单调性）**：层间 p̂ = Σ_m W_m ŝ_m 与命题 7 同构：Δp̂ = (W′_m − W_m)(ŝ_m − p̂_{−m})，乐观机制失声只压低 p̂。层内 ŝ_m = Σ ũ_j ŝ_j 同构：成员 c_j 下降使权重向层内共识转移，ŝ_m 只向共识移动；机制可信度 soft-min 保证成员污染单调压低 c_m。故命题 7 的 fail-safe 方向性（可信度塌缩方向上安全输出只降不升）在两层各自成立，且层内悲观聚合使 CON 整体（而非单通道）对链路漂移负责。证毕（两行代数）。

**命题 16（零等价回退）**：由 Def 45 构造性陈述：PRD 关 ∧ GVQ 关 ∧ VRM 关 ∧ c≡1 ∧ m≡1 ∧ b̂≡0 ∧ K=0 时，w_OPT=w_geo、w_CON=w_tac+w_trq 且层内权重继承 Def 35 相对权重，归一后 p̂、σ̂、p_safe 与 Def 35/41 逐点相同；PRD 单独弃答时 geo 通道逐位等价 Def 34。全部失效回退链：UniBot-V12-TRV → UniBot-V11-MSC → UniBot-V10-DGV 等价行为。证毕（构造）。

**论证边界声明**：命题 11/12/13/14 分别依赖 A4′/A8/A7/(A8+锚点纪律)，其经验检验器为 C43/C44/C45/C46；「多机制同因欺骗」场景（R-T64）是全部概率界的公共盲区，即本轮最大风险。

## 7. 实验设计（MDE E73–E78 + 消融）

**消融组**（全部在 C48 全链路子集上运行）：
- A11 −GVQ（SEM 摘除）：预期接触链漂移场景检出界从 δ² 恶化回 δ（C43 漏检率回升）——验证语义机制价值；
- A12 −PRD（geo 退回差分）：预期透明/高反子集虚假高分回升至 SC2M-16 水平——验证刚性分解价值；
- A13 −VRM（事件孤岛）：预期位姿链慢漂移漏检、F63 部分得分与抽查差异扩大——验证路线图价值；
- A14 机制内聚合方式：soft-min vs 算术平均 vs Def-41 加权平均——链路漂移场景下 CON 降权速度与误杀率的权衡曲线；
- A15 抽查率 ∈ {5%, 10%, 20%}：F63 诚实性兜底与预言机预算的权衡。

**主实验**：E78 全链路五重扰动（长尾物体 + 透明/高反 + 接触链漂移 + OOD + 长任务），总分 +≥8% vs UniBot-V11-MSC；30min 长任务两场（完成率 ≥ 90%、电量耗尽 ≤ 1 次，继承口径）。

**校准实验**：F61 蒸馏留出集验证 ε_cal 与弃答率-准确率曲线（按类分层防泄漏）；F59 伪影负样本标定 κ_rig/κ_t/ρ_in（成功残差分布 vs 伪影幅度的双端可分性检验）；η 扩项后元先验留一类交叉验证（A6 复核）；Σ^obj 传播的 q_p 标定（F57 回放）。

## 8. 风险表与回退链

R-T1–R-T60 全部继承（缓解与回退同 SC2M-16）；新增 R-T61–R-T64 见想法区第 6 节。回退链增量（挂在 SC2M-16 链末级之前）：PRD 失效 → geo 退回 Def 34 差分（逐位等价）；GVQ 失效（弃答率 >40% 或 ECE 超差）→ SEM 摘除、机制归一；VRM 失效（迁移错误率 >2% 或模板缺失）→ 事件级验证；融合 v3 异常 → 退回 Def 41 单层融合；任何末级失效 → 退回 UniBot-V11-MSC → … → UniBot-V10-DGV 等价行为。所有回退均为**零等价回退**（行为退化为上一版本本，不引入新故障模式）。

## 9. 本轮最大风险

**一句话**：当对抗性纹理（骗 GVQ 双问）、透明/高反材质（同时废掉 PRD 刚性门与差分门）、接触链温漂（骗 tac/trq）由同一物理场景同源诱发时，OPT/SEM/CON 三机制相关失效、全部概率界的机制独立性前提（A4′）被击穿，互证退化为单一 EXT 抽查（F63 ≤10%，采样保证而非逐事件保证）加生存吸收态，且 GVQ 蒸馏会把 teacher 的系统性盲点原样继承、其校准只覆盖答案层不覆盖接地层——这是无保证的最后一道兜底。

## 10. 版本一致性

| 元件 | 版本 Hash | 变更 |
|---|---|---|
| 参数集 | UniBot-V11-MSC 基础 + η 扩项(R^15) hash + GVQ 头 hash + VRM 契约模板 hash | +1.5MB（GVQ 头 int8 1.2MB + 配准缓冲 0.3MB）；推理期零梯度 |
| PRD 刚性分解配准器 | 新建 | F61 接入；运动学初值鲁棒 ICP；双门 margin；弃答纪律零等价退差分 |
| GVQ 蒸馏验证问答头 | 新建 | F61 蒸馏窗口；1.2M 闭集头；双问方向门；温度/弃答阈入 FSC |
| VRM 验证路线图 | 新建 | F62 模板契约；位姿链传播/收缩；跨步矛盾检验；重规划迁移；F63 部分得分对齐 |
| 验证融合 | 修订 | Def 41 单层单纯形 → Def 45 机制分层（零等价回退内建；命题 11 检出界按机制数重立） |
| MSCI/FSC/SGL/GVM 力矩通道 | 继承 | 输入扩项（c_m/η 扩项/vrm 状态），hash 增量；SGL LCB/闩锁/生存吸收态原样 |
| TOC 工具调用预言机 | 修订 | 触发条件改写：机制数 < M_k ∨ 共识分歧 ∨ 闩锁 ∨ 路线图矛盾（配额再降 ≥20%）；+F63 抽查模式（不确定性重要性采样） |
| TAM/VE/IL/MMP/DGM/VFA/BAM/归因 OOD/流质量门 | 继承 | 特征输入扩项（ŝ_m/c_m/x^obj），hash 增量 |
| 全身 CBF-QP | 继承 | 零改动 |
| PEER Ledger | 扩展 | C43–C48 / E73–E78 |

---

**结论**：本轮以「点云配准」把几何证据从差分标量升级为刚性/非刚性分解（双门分离界 + 弃答纪律 + 零等价退回差分）、「视觉问答」立起与光学失效负相关、与接触链无关的语义机制（蒸馏闭集头 + 双问门 + 选择性校准入 FSC）、「技术路线图」把验证重组为里程碑 DAG 证据契约与跨步一致性（位姿链簿记使慢漂移路径级留痕 + F63 部分得分对齐），融合层同步升级为机制分层（A4′），把上轮被 tac/trq 相关性击穿的检出界恢复到机制级平台；全部概率界的公共盲区已显式登记为本轮最大风险。

**本轮最大风险一句话**：当对抗性纹理（骗 GVQ 双问）、透明/高反材质（同时废掉 PRD 刚性门与差分门）、接触链温漂（骗 tac/trq）由同一物理场景同源诱发时，OPT/SEM/CON 三机制相关失效、互证退化为单一 EXT 抽查（F63 ≤10%，采样保证而非逐事件保证）加生存吸收态，且 GVQ 蒸馏会把 teacher 的系统性盲点原样继承、其校准只覆盖答案层不覆盖接地层——这是无保证的最后一道兜底。
