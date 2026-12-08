# 玄 · 

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->
# UB-V2-RL1 参赛创新研究（灵感循环 · 单模型多任务 / 数据标注 / 推理延迟）· session r9 · 第 10 轮

**本轮随机灵感词**：机械臂抓取、VLA、深度相机
**上一轮基础**：SC2M-14（TEMPO-CUE-v8 / UniBot-V9-OOD）——TOC 工具调用预言机、MMP 移动操作原语、BAM 电池管理模块、OOD 检测协同层、流匹配桥接层全部上线；TAM/VE/IL 及底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承。本轮**不推倒重来**：UniBot-V9-OOD 最大的自报风险是 **BAM 能量模型在线校准与流修正同步失效导致能量耗尽**（RLS 发散 + 流网络收敛慢），且上轮结论明确承诺「后续轮聚焦 RLS 发散检测与流网络鲁棒性深化」——本轮灵感词必须以此为主轴接线，同时顺手修复上轮两处形式缺陷（verify_fused 权重重叠、BAM 无界乘性更新）。

## 0. 继承声明：上一轮遗留问题 → 本轮灵感词的接法

| SC2M-14 遗留 | 上轮自报风险 | 本轮接法 |
|---|---|---|
| RLS 无界乘性更新（k_scale 复合累积、可能发散） | 第 9 轮最大风险主因 | 「机械臂抓取」+ 继承义务：**投影 RLS 修复**——信任域投影 Π_TR + 泄漏回厂标 + 发散冻结（连续 3 次创新范数超 3×EWMA 即冻结参数、标记 bam_ood、启用保守下界）；**能量辨识从「无界乘性」升级为「有界投影」**。 |
| 流网络鲁棒性（R-T49 时间渐进门过弱） | R-T49 | 「VLA」：流网络从「旁路修正」晋升为「主动作生成器」→ 鲁棒性成硬需求——**流质量门 ω_flow 重构**：held-out 噪声种子重构误差在线评估，ω_flow = σ(η·(recon_ref − recon)/recon_ref)，失效即退回 GOPS 专家原语；**流启动从「时间渐进」升级为「质量感知」**。 |
| OOD 统一熔断误杀（R-T50/C28）+ 检测延迟（R-T48/B27） | R-T48、R-T50 | 「深度相机」：深度对光照/纹理天然不变 → **归因式 OOD**——d_rgb 与 d_depth 双通道漂移统计把 OOD 三分为 {正常, 外观 OOD, 场景 OOD}：外观 OOD 只降权 RGB、依深度继续（不熔断），场景 OOD 才走全局熔断；**熔断从「一刀切」升级为「归因式分级响应」**，σ_domain 在源头（几何不变量）下降。 |
| TOC 外部工具依赖、超时与能量成本（R-T44/R-T47） | R-T44、R-T47 | 「机械臂抓取」：抓取前后深度差分 = **免工具自监督验证 verify_geo**——grasp 类原语优先消耗本地几何证据，TOC 配额保留给真正稀疏场景，从源头削减耦合循环的燃料；**验证从「外部预言机依赖」升级为「本地几何证据优先 + 外部兜底」**。 |
| IL 示范分布偏差（R-T43/B23）与生成式动作安全 | R-T43 | 「VLA」：条件流匹配动作头（VFA）以示范分布为训练目标，DAGGER 在线纠偏直接进入训练集；动作分块（chunk=0.8s）降低重规划频率 → 能量双省；生成式头残差监控 + 全身 CBF-QP 终审兜底；**执行从「原语检索」升级为「专家检索 + 生成式补全」双轨**。 |
| VE 域漂移根因（R-T42/B22） | R-T42 | 「深度相机」：φ_depth 与光照解耦，MMP 重定位需求下降 → 能量再省；新增 RGB-D 外参漂移风险（R-T52）由平面拟合自检兜底。 |

一句话：UniBot-V10-DGV 以「深度相机」做几何接地与 OOD 归因分流、「VLA」做语言-视觉-动作流匹配动作头（上轮旁路流的正式转正）、「机械臂抓取」做几何自监督抓取验证，同步兑现上轮 RLS 发散检测与流鲁棒性两项承诺，把最大风险从「能量模型同步失效」迁移为「深度系统性失真导致的虚假几何自信」。

## 1. 赛事核实增量 v15（2026-12-24，继承 F1–F54）

| # | 本轮新增事实 | 与本轮的关联 |
|---|---|---|
| F55 | **RGB-D 对齐深度流**：评测环境提供与 RGB 时间戳对齐的深度图 D ∈ R^{H×W}（30fps，延迟 ≤ 33ms），并暴露深度质量指标 `QM_depth → [0,1]`（有效像素率 × 空洞边缘完整度） | DGM 感知入口；GVM 几何验证证据源；OOD 归因第二通道 |
| F56 | **动作分块接口**：策略允许以 chunk（horizon ≤ 0.8s，≤ 8 步 @10Hz）为单位下发名义轨迹，chunk 间与 chunk 内逐步均须经全身 CBF-QP 投影后执行 | VFA 动作头的执行契约；重规划频率下降反哺 BAM 能量 |
| F57 | **抓取子任务真值回放**：评测器对 grasp 类原语提供事后 success 标签回放（不可实时获取，仅用于离线校准 GVM 阈值与 PEER 审计） | GVM 判定门 C33 的校准通道 |

## 2. 痛点继承与新瓶颈

| 瓶颈 | 继承自 | 本轮刻画 |
|---|---|---|
| B18–B29 | R-T38–R-T50 | 全部继承；其中 B22（域漂移）、B24（外部知识缺失）、B27（OOD 延迟）、B29（协同失效）本轮由深度归因与几何验证进一步缓解。 |
| **B30 深度长尾失效**（新） | — | 透明/反光/吸光物体、粉尘与强逆光导致深度空洞或系统性偏差；若 QM_depth 漏检（有效率高但几何系统偏差），verify_geo 给出虚假高分——**「眼见未必为实」**。 |
| **B31 RGB-D 外参漂移**（新） | — | MMP 基座移动后 RGB-D 外参漂移 → 深度-RGB 错位 → 抓取位姿系统性偏移；需平面拟合在线自检。 |
| **B32 生成式动作越界**（新） | — | VLA 生成式头可能输出示范支撑集之外的动作，与 GOPS 专家原语冲突；需残差监控 + CBF-QP 终审。 |
| **B33 双路验证冲突**（新） | — | verify_geo（本地几何）与 verify_ext（外部预言机）结论冲突时无仲裁规则，可能互相污染 verify_fused；需触觉第三方仲裁。 |

## 3. 灵感词交叉分析（直觉 → 形式化雏形）

### 灵感 1「深度相机」→ DGM 深度几何模块 + 归因式 OOD（几何接地层）

**直觉**：上轮 OOD 熔断的唯一证据是 RGB 特征漂移 σ_domain_ood，光照变化与真实场景变化无法区分——要么误杀（C28 风险），要么漏杀（R-T48）。深度相机给出一个与外观解耦的通道：光照/纹理变化时 d_depth ≈ 0 而 d_rgb 飙升（外观 OOD，可继续任务），真实场景变化时两者同时上升（场景 OOD，须熔断）。深度同时贡献三件副产品：高度图抓取 affordance、障碍物点云（CBF-QP 主动集更小、更省算力=省电）、抓取前后差分验证。

**形式化雏形**：

```
φ_depth = g_ψ(D) ∈ R^32                    # 轻量 4 层 CNN，0.4ms @10Hz
d_rgb   = EWMA(‖φ_rgb − φ̄_rgb,ref‖ / (‖φ̄_rgb,ref‖+eps))
d_depth = EWMA(‖φ_depth − φ̄_depth,ref‖ / (‖φ̄_depth,ref‖+eps))
ood_class = normal          if d_rgb ≤ τ_rgb ∧ d_depth ≤ τ_d
          = appearance_OOD  if d_rgb > τ_rgb ∧ d_depth ≤ τ_d    # 降权RGB，不熔断
          = scene_OOD       if d_depth > τ_d ∨ (d_rgb > τ_rgb ∧ d_depth > 0.8·τ_d)  # 全局熔断
φ̄_ref 仅在 normal 时更新（防参考库被漂移污染）
```

**复杂度**：编码 0.4ms、归因 O(1)，均在任务环（深度 33ms 延迟 > 1ms 关节环预算，**严禁进 1kHz 融合环**）。

### 灵感 2「VLA」→ VFA 流匹配动作头（语言-视觉-动作生成层）

**直觉**：上轮流匹配只做旁路（初始化/预测/能量修正），而现代 VLA（如 π0 类）恰用流匹配直接生成动作块——这是现成的统一点：把上轮 P-32 流桥接层升级为主动作头，语言 lang_emb、场景 scene_ont、原语嵌入 op_emb、能量状态与 OOD 类别全部作为条件 token，示范分布 D+D_flow+DAGGER 纠偏即训练目标。单模型多任务约束下不引入大模型，只做小型条件流头（3×256 MLP，4 步 Euler），分块 0.8s 下发，重规划频率骤降（能量侧收益），GOPS 原语保留为专家轨与回退轨。

**形式化雏形**：

```
c = [lang_emb; scene_ont_emb; φ_fused_task; op_emb(π_i); E_state; onehot(ood_class)]
a^{(j)} = a^{(j-1)} + (1/4)·v_θ(a^{(j-1)}, j/4, c),  j = 1..4   # 4 步 Euler
chunk A = {a_1..a_8} @10Hz（horizon 0.8s，F56）
L_CF = E_{s,a_s,c}‖v_θ(a_s, s, c) − (a_1 − a_0)‖²,  a_0~N(0,I)（链式 warm-start：a_0~上块末态+0.05ε）, a_1~D_train
dev = max_k‖a_k − a_k^gops‖ / scale        # 专家残差
A 采纳 ⟺ ω_flow ≥ 0.5 ∧ QM_depth ≥ 0.6 ∧ ood_class ≠ scene ∧ dev ≤ 0.15，否则回退 GOPS 名义轨
```

**复杂度**：0.3ms/chunk @10Hz（任务环），训练离线 O(N×T×d)。

### 灵感 3「机械臂抓取」→ GVM 抓取验证模块（几何自监督验证层）

**直觉**：B24「闭门造车」的本质是验证证据全部依赖内部统计或外部工具。抓取任务有个免费真值探针：物体被拿走后，抓取区域深度必然变化。抓取前后各取一帧深度（基座静止 ≥2 帧时），里程计补偿对齐后做 ROI 差分，即可得到免工具、毫秒级的自监督成功概率 verify_geo。GQ（对趾分数+力封闭裕度+可达性−能耗）同时为规划器提供候选剪枝与 is_sparse 的几何支撑度。

**形式化雏形**：

```
GQ(g_i) = α1·antipodal(g_i, n) + α2·FC_margin(g_i) + α3·reach(g_i, base) − α4·energy_cost(g_i)
ΔD = D_post∘T_odom^{-1} − D_pre              # 基座静止≥2帧才计算，否则延迟重试
p_succ = σ(w1·mean_ROI(‖ΔD‖) − w2·hole_growth − θ_geo) → verify_geo
仲裁：|verify_geo − verify_ext| > 0.4 → 触觉终裁（抓持力廓形持续 200ms ∈ [F_min,F_max]）
QM_depth < 0.6 → verify_geo 无效（δ_geo=0）
```

**复杂度**：候选评分 0.3ms、差分 0.1ms，均按需触发。

## 4. 统一命题（SC2M-15 / TEMPO-CUE-v9 / UniBot-V10-DGV）

$$\boxed{\text{SCB-Sparse-Material 一个模型} \xrightarrow{\ \text{AFW+SRA 一种监督}\ } \text{三头+JIC+观测器角色} \xrightarrow{\ \text{GOPS+MMP 原语 + TAM + VE + IL + TOC + VEX-T + UX + BAM(投影RLS) + 归因式OOD + 流桥接(质量门) + DGM 深度几何 + VFA 流动作头 + GVM 抓取验证}\ } \text{几何接地·语言接地·生成式动作·自监督验证·有界能量辨识·10Hz/100Hz/1kHz 三环闭环}}$$

七句话：**感知层**新增 **DGM 深度几何模块**——φ_depth/高度图/法线/点云四产物，OOD 从 RGB 单证据升级为 RGB-深度双通道三分类归因，深度不进 1kHz 环（延迟纪律）、只进任务/技能环；**规划层**继承 HDP-M，**新增 GVM 几何先验**——GQ 候选剪枝、is_sparse 几何支撑度、能耗预算 chunk 级硬约束；**执行层**新增 **VFA 流匹配动作头**——chunk=0.8s 分块下发、专家残差监控、CBF-QP 终审，重规划频率下降反哺 BAM；**验证层**升级为**四源单纯形加权**——verify_raw/ψ(ux)/verify_ext/verify_geo 凸组合恒有界（修复上轮 Def 26 权重重叠缺陷），冲突时触觉仲裁；**能量层**BAM 修复——投影 RLS（信任域+泄漏+发散冻结），参数漂移恒有界 ‖k−k₀‖ ≤ ρ；**流层**P-32 升级——质量感知门 ω_flow 重构误差门控，流失效即整体回退 GOPS+IL；**交付**UniBot-V10-DGV 版本化，DGM/VFA/GVM 仅离线 hash 增量，推理期零额外梯度。

## 5. 组件设计（继承映射 + 本轮增量）

| 组件 | 动机 | 一句话设计 | 资源（增量） |
|---|---|---|---|
| P-33 DGM 深度几何模块 | B22、B30、F55 | φ_depth + 高度图 affordance + 体素点云主动集；d_rgb/d_depth 归因三分类；QM_depth 门控一切深度下游 | 0.4 人周 + 0.5 GPU·1 天 |
| P-34 VFA 流匹配动作头 | B23、B32、F56 | 条件流匹配 chunk 生成（4 步 Euler）；链式 warm-start；专家残差门 + CBF-QP 终审；离线 CFM 训练吸收 D+D_flow+DAGGER | 0.5 人周 + 1 GPU·2 天 |
| P-35 GVM 抓取验证模块 | B24、B33、F57 | GQ 评分剪枝 + 抓取前后深度差分 verify_geo + 触觉仲裁 + QM_depth 门控 | 0.3 人周 + 0 GPU（纯几何+统计） |
| P-30' BAM 投影 RLS 修复 | 上轮最大风险 | 信任域投影 + 泄漏回厂标 + 发散冻结；取代无界 k_scale 乘性更新 | 0.1 人周 + 0 GPU |
| P-31' OOD 归因式升级 | R-T48/R-T50、C28 | 三分类 {normal, appearance, scene}：外观 OOD 降权不熔断、场景 OOD 全局熔断；趋势预测收窄至场景通道 | 0.1 人周 + 0 GPU |
| P-32' 流质量门升级 | R-T49 | ω_flow = σ(η·(recon_ref−recon)/recon_ref)，held-out 种子重构误差在线评估；失效回退固定示范 | 0.1 人周 + 0 GPU |
| P-25~P-29 继承 | — | TAM/VE/IL/TOC/MMP 全部服役，参数仅 hash 增量；TOC 配额因 verify_geo 分流而下降 | 0 |

**零等价回退链**（在 SC2M-14 链上追加）：DGM 失效（QM_depth 持续 < 0.6）→ 退回 RGB-only，归因式退化为上轮统一熔断；VFA 失效（残差超限/流质量门关闭）→ 退回 GOPS+IL 原语检索；GVM 失效 → 退回 TOC-only 验证（γ 路径不变）；投影 RLS 冻结 → 保守下界 + 每 5 分钟重试解冻，再失败退回固定 k₀；全部失效 → 退回 UniBot-V9-OOD 等价行为。

## 6. 风险表（继承 + 升级）

| 编号 | 继承 | 风险 | 缓解 | 回退 |
|---|---|---|---|---|
| R-T1–R-T50 | 同 SC2M-14 | 同前 | 继承 | 继承 |
| R-T51 | 新 | **深度长尾失效**：透明/反光/吸光物体深度空洞或系统偏差，verify_geo 虚假高分 | QM_depth 门控（<0.6 即 δ_geo=0）+ hole_growth 反向惩罚 + TOC 配额保留 | 退回 RGB+TOC 模式 |
| R-T52 | 新 | **RGB-D 外参漂移**：基座移动后深度-RGB 错位，抓取位姿系统偏移 | 桌面/地标平面拟合在线自检；错位 > 2cm → 深度-only 几何（不依赖 RGB 对齐） | 退回深度-only 或 RGB-only |
| R-T53 | 新 | **VFA 生成式越界动作**：输出示范支撑集外动作 | 专家残差门 dev ≤ 0.15 + chunk 边界可达性检查 + CBF-QP 逐步终审 + chunk 截断 | 退回 GOPS 原语 |
| R-T54 | 新 | **双路验证冲突**：verify_geo 与 verify_ext 结论相反 | 冲突即触发触觉第三方仲裁；冲突率 > 15%/回合 → PEER 告警并降 δ_geo | 退回 verify_ext-only |
| R-T55 | 新 | **深度差分误判**：物体滑动而非抓起、遮挡伪影 → 假阳/假阴 | 基座静止 ≥2 帧约束 + 触觉确认门（力廓形 200ms）+ F57 真值回放离线校准阈值 | 退回 verify_ext |
| R-T56 | 新 | **投影 RLS 冻结期过长**：发散冻结后能量模型停留在旧参数 | 冻结期启用保守下界 E_est = E_meas − 2σ_E；每 5 分钟带新数据重试解冻 | 退回固定 k₀ 厂标参数 |

## 7. PEER Ledger 扩展（C1–C30 继承 + C31–C36 新增）

| ID | 陈述 | 主检验 MDE | 复现通道（票 2） | 对抗子集（票 3） | 判定门 | 状态 | rebuttal 回退 |
|---|---|---|---|---|---|---|---|
| C31 | **归因式 OOD 降误杀**：appearance-only OOD 场景下误熔断次数 = 0（上轮统一熔断基线 FPR ≤ 5%），且 verify_fused 保持 ≥ 95% 非 OOD 水平 | E61 | 归因 OOD 子集 | 光照/纹理扰动 ×2（几何不变） | 误熔断 = 0 ∧ verify_fused ≥ 95% 基线 | pending | 退回统一熔断 |
| C32 | **VFA 动作头长尾增益**：长尾抓取类任务成功率 ≥ GOPS-only +8%，且 CBF-QP 拦截率 ≤ 2% | E62 | VFA 子集 | 长尾物体 ×3 扰动 + chunk horizon ×1.5 | 成功率 +≥8% ∧ 拦截率 ≤ 2% | pending | 退回 GOPS+IL |
| C33 | **GVM 几何验证可信**：verify_geo 与 F57 真值 AUC ≥ 0.9，且 TOC 外部调用次数 ↓ ≥ 40% | E63 | GVM 子集 | 透明/反光物体 ×2 + 滑动干扰 | AUC ≥ 0.9 ∧ tool_calls ↓ ≥ 40% | pending | 退回 TOC-only |
| C34 | **投影 RLS 有界收敛**：30 分钟实机运行 ‖k−k₀‖ ≤ ρ 恒成立，能量估计偏差 ≤ 10%（优于上轮 15% 门） | E64 | BAM 投影 RLS 子集 | 功率漂移 ×1.5 lasting 20min + 阶跃扰动 | ‖k−k₀‖ ≤ ρ ∧ 偏差 ≤ 10% | pending | 退回固定 k₀ |
| C35 | **全链路 UniBot-V10-DGV 总分 +≥12% vs UniBot-V9-OOD**（E_score 权重 30% + OOD 加分 5% + chunk 能量收益） | E65 | 全链路子集 | 长尾+域漂移+长任务+OOD+深度失效五重扰动 | 总分 +≥12% ∧ C31–C34 通过 | pending | 退回 UniBot-V9-OOD |
| C36 | **深度失效降级有效**：透明/反光子集 QM_depth 门控触发率 ≥ 95%，退回 RGB+TOC 模式任务完成率 ≥ 85% | E66 | 深度降级子集 | 深度失效 ×2 物体类 + 外参扰动 | 触发率 ≥ 95% ∧ 完成率 ≥ 85% | pending | 退回 UniBot-V9-OOD |

## 8. 伪代码摘要（简版，完整版见产物区）

```python
def task_loop_v10():
    D, QM = read_depth_aligned()                      # F55
    phi_depth, H_map, normals, afford = dgm_forward(D)     # 0.4+0.5ms
    P_sub = voxel_subsample(D, 0.02, n_max=300)            # → CBF-QP 缓存
    ood_class = attribute_ood(d_rgb, d_depth)              # 三分类归因
    xi, f_joint, fc, E_pct, bam_ood = bam_step_projected_rls()
    omega_flow = flow_quality_gate(recon_err)              # 重构误差门
    if op.type == "grasp" and QM >= 0.6:
        gq = [grasp_quality(g, normals, base) for g in topK(afford, 5)]
    delta_geo = gamma_geo_max * QM * (ood_class == "appearance")
    Pi, budget = planner_task_distilled(..., gq, delta_geo, ood_class, E_budget)
    for op in Pi:
        chunk = vfa_sample(v_theta, build_condition(..., ood_class), warm_start=prev_tail)
        op.action_chunk = chunk if vfa_gate(chunk, gops(op), omega_flow, QM, ood_class) else gops(op)
    skill_queue.push([mobile_plan(op) for op in Pi], budget)
```

## 9. 复杂度总结（简版）

关节环不变 ≤0.85ms p99（深度禁入，QP 主动集改读缓存反而更小）；任务环新增 ≈1.8ms ≪ 100ms 预算；空间 +1.5MB。明细见产物区第 5 节。

## 10. 结论

**结论**：本轮以「深度相机」为几何接地与 OOD 归因分流、「VLA」为流匹配动作头（上轮旁路流的正式转正）、「机械臂抓取」为自监督几何验证，同步兑现上轮「RLS 发散检测 + 流网络鲁棒性」两项承诺，并修复 verify_fused 权重重叠与 BAM 无界乘性更新两处形式缺陷，构建 UniBot-V10-DGV；最大风险迁移为深度系统性失真导致的虚假几何自信，下一轮可聚焦「触觉-深度-力矩多传感器互证的可信度推理」深化。

**本轮最大风险一句话**：深度相机在透明/反光物体与 RGB-D 外参漂移双重失效叠加时，若 QM_depth 漏检（有效率高但几何系统性偏差），DGM 归因会把 scene-OOD 误判为 appearance-OOD，verify_geo 输出虚假高分而熔断被「深度看似稳定」抑制，系统带错误几何继续抓取；唯一兜底是触觉确认门 + TOC 配额保留的双保险，但这依赖触觉通道本身未漂移。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V2-RL1 产物：SC2M-15（TEMPO-CUE-v9 / UniBot-V10-DGV）完整算法设计

## 1. 算法名称
**TEMPO-CUE-v9**：Task-conditioned Multi-fidelity Evaluation with **T**ool **O**racle, **M**obile **M**anipulation & **B**attery **A**ware plus **O**OD **D**etection & **F**low **M**atching, **D**epth **G**rounding, **V**LA **A**ction Flow & **G**rasp **V**erification；发布名 **UniBot-V10-DGV**（统一单模型系统第十个版本化交付-深度接地 VLA 版）。

继承 SC2M-14（TEMPO-CUE-v8 / UniBot-V9-OOD）：TOC/MMP/BAM/OOD 协同层/流桥接层全部升级；TAM/VE/IL 及底盘 AFW+SRA、SCB-Sparse-Material、Scene-Ont-Stage、JIC、JOE-SPAC、LAX+CBF、SDL、UGS、VSEC-G、PEER、CDR 全部继承；新增 **DGM 深度几何模块、VFA 流匹配动作头、GVM 抓取验证模块**，并完成 **BAM 投影 RLS 修复、OOD 归因式升级、流质量门升级** 三个存量模块改造。DGM/VFA/GVM 仅离线参数 hash 增量，推理期零额外梯度。

## 2. 符号定义（新增，继承符号同 SC2M-14 Def 26–30）

| 符号 | 含义 | 维度/域 |
|---|---|---|
| D ∈ R^{H×W} | 与 RGB 时间戳对齐的深度图（F55），30fps，延迟 ≤ 33ms | [0, D_max] |
| QM_depth ∈ [0,1] | 深度质量 = 有效像素率 × (1−空洞边缘占比)，评测器暴露（F55） | [0,1] |
| φ_depth ∈ R^32 | 深度编码特征 g_ψ(D)，4 层 CNN stride 4 | R^32 |
| H_map, n | ROI 高度图（5×5 中值滤波）与法线 n = ∇H_map/‖∇H_map‖ | — |
| P_sub ⊂ R^3 | 体素（2cm）下采样点云，剔除桌面平面内点，N ≤ 300 | — |
| d_rgb, d_depth ∈ R≥0 | RGB/深度特征漂移统计（EWMA α=0.1，参考库 φ̄_ref 为滑动指数均值） | — |
| ood_class ∈ {normal, appearance, scene} | 归因式 OOD 三分类 | — |
| c ∈ R^{d_c} | VFA 条件 token = [lang_emb; scene_ont_emb; φ_fused_task; op_emb(π_i); E_state; onehot(ood_class)] | R^{d_c} |
| v_θ(a, s, c) | 条件流速度场（3×256 MLP），s ∈ [0,1] | R^{n_a} |
| A = {a_k}_{k=1..8} | 动作块，K=8 @10Hz，horizon 0.8s（F56） | R^{8×n_a} |
| dev | 专家残差 = max_k ‖a_k − a_k^gops‖ / scale，门限 τ_dev = 0.15 | — |
| ω_flow ∈ [0,1] | 流质量门（P-32'）：ω_flow = σ(η·(recon_ref − recon)/recon_ref)，recon 为 held-out 种子重构误差 | [0,1] |
| {g_i}_{i=1..5} | 抓取候选（affordance top-K_g） | SE(3) |
| GQ(g_i) | 抓取质量 = α1·antipodal + α2·FC_margin + α3·reach − α4·energy_cost | [0,1] |
| ΔD | 抓取前后 ROI 深度差分（里程计补偿对齐） | R^{h×w} |
| verify_geo ∈ [0,1] | 几何自监督验证 p_succ = σ(w1·mean_ROI(‖ΔD‖) − w2·hole_growth − θ_geo) | [0,1] |
| δ_geo ∈ [0, γ_geo_max] | verify_geo 融合权重 = γ_geo_max·QM_depth·𝟙[无冲突∧静止约束满足] | — |
| k = (k_compute, k_act, k_base, k_sensors) | BAM 能耗模型参数；k₀ 厂标；ρ 信任域半径；η_l = 10⁻³ 泄漏 | R^4 |
| e_t, λ_rl = 0.995 | RLS 创新 e_t = P_meas − Φ_t^T k；遗忘因子 | — |
| w_raw, w_ux, w_ext, w_geo | 四源验证权重（单纯形，Σ = 1） | [0,1] |

## 3. 形式化定义

### 定义 31（DGM 深度几何模块）
```
φ_depth = g_ψ(D)                                          # 0.4ms @10Hz
H_map(x,y) = median_{5×5}(D | ROI)，n = ∇H_map/‖∇H_map‖
A_g = softmax_θa([H_map; n; φ_depth ⊕ per-pixel feat])     # 抓取 affordance 图
P_sub = voxel_grid(D, 2cm) − 桌面平面内点 → CBF-QP 主动障碍集
        （任务环更新，关节环只读缓存：深度 33ms 延迟禁止入 1kHz 环）

d_rgb   = EWMA_0.1(‖φ_rgb − φ̄_rgb,ref‖ / (‖φ̄_rgb,ref‖+eps))
d_depth = EWMA_0.1(‖φ_depth − φ̄_depth,ref‖ / (‖φ̄_depth,ref‖+eps))
φ̄_ref ← (1−β_ref)·φ̄_ref + β_ref·φ    仅当 ood_class = normal 时更新（防参考库污染）
```

### 定义 32（归因式 OOD 协同层，升级 Def 29）
```
ood_class(d_rgb, d_depth):
  normal     ⟺ d_rgb ≤ τ_rgb ∧ d_depth ≤ τ_d
  appearance ⟺ d_rgb > τ_rgb ∧ d_depth ≤ τ_d            # 光照/纹理：几何未变
  scene      ⟺ d_depth > τ_d ∨ (d_rgb > τ_rgb ∧ d_depth > 0.8·τ_d)

响应分级：
  appearance: vision_state RGB 分支乘 λ_appear = max(0.2, 1 − d_rgb)；深度分支升权 ∝ QM_depth；
              不熔断、TOC 触发阈值不变、δ_geo 上调 ×1.2（深度是唯一可信目击者）
  scene:      沿用 SC2M-14 全局熔断：ω_ood = 1，生存模式（固定基座、禁工具调用、ξ=1、η=1）
趋势预测（继承 R-T48 缓解）：d_depth 流趋势预测提前 τ=3 回合预警，
双重确认（连续 5 帧）后才允许 normal → scene 升级
```

### 定义 33（VFA 流匹配动作头，含专家残差门）
```
条件：c = [lang_emb; scene_ont_emb; φ_fused_task; op_emb(π_i); E_state; onehot(ood_class)]
采样：a^{(0)} ~ N(0, I)；链式 warm-start：若上一 chunk 链活，a^{(0)} = a_8^{prev} + 0.05·ε
     for j = 1..4:  a^{(j)} = a^{(j-1)} + (1/4)·v_θ(a^{(j-1)}, j/4, c)
     A = {a_k} 解码自 a^{(4)} 分块读出层
训练（离线）：L_CF = E_{s~U(0,1), a_s, c}‖v_θ(a_s, s, c) − (a_1 − a_0)‖²
     a_1 ~ D_train = D ∪ D_flow ∪ DAGGER 纠偏集（继承 P-10/P-32 全部资产）
推理门：采纳 A ⟺ (ω_flow ≥ 0.5) ∧ (QM_depth ≥ 0.6) ∧ (ood_class ≠ scene) ∧ (dev ≤ 0.15)
     ∧ chunk 边界可达性：‖a_1 − q_current‖ ≤ v_max·Δt
安全：A 每一步仍经全身 CBF-QP 投影执行（终审不变，继承 LAX+CBF 前向不变性）
失败即整块截断并回退 GOPS 名义轨 a^gops（专家轨恒并行可用的保守设计）
```

### 定义 34（GVM 抓取验证模块）
```
候选与剪枝：{g_i} = topK_{K_g=5}(A_g)
GQ(g_i) = α1·antipodal(g_i, n) + α2·FC_margin(g_i) + α3·reach(g_i, base_pose) − α4·energy_cost(g_i)
→ 规划器重排/剪枝 & is_sparse 几何支撑度（is_sparse ← 1 − geometric_support(scene_ont, gq, φ_rgb)）

差分验证（grasp 类原语专属，事件触发）：
  D_pre  = 取帧 @ 抓取逼近完成、基座静止 ≥ 2 帧、QM_depth ≥ 0.6
  D_post = 取帧 @ 提升后 200ms、同样约束
  对齐：ΔD = D_post∘T_odom^{-1} − D_pre
  p_succ = σ(w1·mean_ROI(‖ΔD‖) − w2·hole_growth − θ_geo)；θ_geo 由 F57 真值回放离线校准
  约束不满足（基座运动/深度质量低）→ 本回合 verify_geo 无效（δ_geo = 0），延迟重试

仲裁：|verify_geo − verify_ext| > 0.4 → 触觉终裁（抓持力廓形持续 200ms ∈ [F_min, F_max]），
      败方权重清零；冲突率 > 15%/回合 → PEER 告警并降 δ_geo
```

### 定义 35（四源验证融合——单纯形归一，修复 Def 26 缺陷）
```
源信号 s ∈ {raw, ux, ext, geo}：
  w_raw = β_eff，w_ext = γ_eff，w_geo = δ_geo
  w_ux = 1 − w_raw − w_ext − w_geo
  若 w_ux < 0.05：全部非 ux 权重按 0.95/(w_raw+w_ext+w_geo) 等比缩放（保持 Σ = 1）
verify_fused = Σ_j w_j·s_j ∈ [0,1]        # 单纯形上的凸组合，恒有界
β_verify_final = w_raw + w_ext            # 规划器输入口径不变
（修复说明：SC2M-14 Def 26 中 β·raw + (1−β)·ux + γ·ext 的 γ 与 (1−β) 权重重叠，
 凸组合和可 > 1；本定义结构性排除该缺陷。）
```

### 定义 36（BAM 投影 RLS，修复上轮无界乘性更新）
```
线性模型：P_meas ≈ Φ_t^T k，Φ_t = [f_joint, mean_i|τ_i·ω_i|, ‖v_base‖, 1]^T
RLS（λ_rl = 0.995）：
  K_t = P_{t-1}Φ_t / (λ_rl + Φ_t^T P_{t-1} Φ_t)
  k ← k + K_t·e_t，  P ← (P − K_tΦ_t^T P)/λ_rl
信任域投影：若 ‖k − k₀‖₂ > ρ：k ← k₀ + ρ·(k − k₀)/‖k − k₀‖
泄漏：k ← (1−η_l)·k + η_l·k₀，η_l = 10⁻³
发散冻结：连续 3 次更新 ‖k_t − k_{t-1}‖ > 3·EWMA(‖Δk‖) 或 EWMA(|e|) 连续 5 次上升
          → 冻结 k、bam_ood = 1、启用保守下界 E_est = E_meas − 2σ_E；每 5 分钟重试解冻
流修正项 flow_energy_bias 仅在 ω_flow ≥ 0.5 且未冻结时叠加，输出限幅 |Δk| ≤ 0.01·k₀
（上轮 k_scale = 1 + 0.01·error/P 的复合乘性更新误差随步数无界累积，为最大风险主因；
 本定义整体替换之。ξ(E) 阶梯、f_joint 平滑、低电量强制保守、bam_ood 退 ξ=1 路径全部保留。）
```

## 4. 算法步骤（伪代码）

### 任务环（10Hz，新增 DGM + VFA + GVM 先验 + 归因 OOD + 投影 RLS）
```python
def task_loop_v10():
    D, QM = read_depth_aligned()                      # F55，33ms 延迟容忍
    phi_depth, H_map, normals, afford = dgm_forward(D)     # 0.4 + 0.5ms
    P_sub = voxel_subsample(D, res=0.02, n_max=300)        # 0.2ms → CBF-QP 主动集（缓存）
    d_rgb, d_depth = drift_stats(phi_rgb, phi_depth)       # EWMA + 参考库（仅 normal 更新）
    ood_class = attribute_ood(d_rgb, d_depth)              # Def 32 三分类

    xi, f_joint, force_cons, E_pct, bam_ood = bam_step_projected_rls()   # Def 36
    omega_flow = flow_quality_gate(recon_err)              # P-32'：重构误差门控

    tau = classify_terrain(phi_rgb, phi_tactile)
    tam_ood = tam_consistency_check(phi_rgb, phi_tactile, d_depth)
    tau_eff, eta_eff = tam_effective(tau, tam_ood)

    gq = None
    if current_op.type == "grasp" and QM >= 0.6:
        grasp_cands = topK(afford, 5)
        gq = [grasp_quality(g, normals, base_pose) for g in grasp_cands]   # 0.3ms
    is_sparse_prime = geometric_sparse(scene_ont, gq, phi_rgb) * zeta(tau_eff)

    beta_verify = (0.9*(1 - is_sparse_prime) + 0.1*is_sparse_prime) * eta_eff * xi

    # verify_geo 权重预备（差分在技能环事件触发）
    delta_geo = gamma_geo_max * QM * (ood_class == "appearance") * 1.2 if ood_class == "appearance" \
                else gamma_geo_max * QM

    if mmp_enabled and E_pct > 20 and ood_class != "scene":
        base_target = base_replan(H_map, P_sub, tau_eff)   # 高度图改善 Q_obs 与可达性
    else:
        base_target = base_current

    E_budget = E_remaining * 0.8
    Pi, budget = planner_task_distilled(lang_emb, scene_ont, M_adj, is_sparse_prime,
                                        beta_verify, xi, gamma_est, Q_obs_val,
                                        E_budget, ood_class, gq)

    mobile_queue = []
    for op in Pi:
        op_m = mobile_primitive_plan_v10(op, H_map, P_sub, tau_eff, E_budget, ood_class)
        if op_m.type in ("grasp", "insert", "place"):
            c = build_condition(lang_emb, scene_ont, phi_fused, op_emb(op), E_pct, ood_class)
            chunk = vfa_sample(v_theta, c, warm_start=prev_chunk_tail)
            op_m.action_chunk = chunk if vfa_gate(chunk, gops_nominal(op),
                                                 omega_flow, QM, ood_class) \
                                else gops_nominal(op)      # 专家轨回退
        mobile_queue.append(op_m)
    skill_queue.push(mobile_queue, budget)
```

### 技能环（100Hz，增量：chunk 插补执行 + 差分验证 + 四源融合）
```python
def execute_skill_v10(op_mobile, budget):
    # chunk 执行：每 100ms 取 chunk 下一动作作为名义轨，逐 10ms 插补（F56 契约）
    nominal = next_chunk_action(op_mobile.action_chunk)
    verify_raw = run_exec(nominal, ctx)

    # 抓取事件钩子：逼近完成 / 提升后两个事件点触发差分
    verify_geo = None
    if op_mobile.type == "grasp" and grasp_event == "post_lift" \
            and base_stationary(min_frames=2) and QM >= 0.6:
        delta_D = depth_differencing(D_pre, D_post, T_odom)        # 0.1ms
        verify_geo = p_succ(delta_D)                               # Def 34

    # TOC：配额因 verify_geo 分流而下降（仅高稀疏度或无本地证据时调用）
    verify_ext = None
    if need_external_verify(is_sparse_prime, verify_geo is None):
        gamma, verify_ext = tool_oracle_verify(...)                # 继承 Def 26（50ms 硬截止）

    # 冲突仲裁：触觉第三方终裁，败方权重清零
    if verify_geo is not None and verify_ext is not None and abs(verify_geo - verify_ext) > 0.4:
        verify_geo = tactile_arbitration(F_profile, duration=200ms)
        verify_ext = None

    # 四源单纯形融合（Def 35）
    verify_fused = simplex_fuse(verify_raw, psi(ux_feature), verify_ext, verify_geo,
                                w_raw=beta_eff, w_ext=gamma_eff, w_geo=delta_geo)

    update_verify(op_mobile, verify_fused * (1 - ux.uncertainty_bud))
    budget -= (op_mobile.limit - op_mobile.verify)

    if budget < 0 or verify_fused < op_mobile.safe * eta_eff * xi or ood_class == "scene":
        return LOCAL_REPLAN
    if chunk_dev_monitor() > tau_dev:
        return CHUNK_TRUNCATE_AND_FALLBACK        # 截断 chunk，回退 GOPS 名义轨
    return DONE
```

### 关节环（1kHz，与 SC2M-14 一致，仅两处输入变化）
深度 33ms 延迟禁止入环（三环纪律不变）。变化 ①：CBF-QP 主动障碍集改读任务环缓存的 P_sub（主动集更小，0.2ms → 0.12ms 典型）；变化 ②：ω_ood 语义细化为 ood_class——scene 才触发触觉-only 降级，appearance 只降 RGB 分支权重 λ_appear，融合环其余逻辑（四模态熵加权、TAM 调制、BAM 频率控制、CBF-QP 求解）原样继承。

### BAM 步骤（bam_step_projected_rls）
Def 36 的每 10s 一次 RLS + 信任域投影 + 泄漏 + 发散检测；发散冻结期输出保守下界 E_est = E_meas − 2σ_E，规划器按下界做能量约束（宁可保守不可断电）；其余（ξ(E) 阶梯、f_joint 一阶平滑、低电量强制保守、bam_ood 退 ξ=1）与 SC2M-14 完全一致。

## 5. 复杂度分析

| 模块 | 时间复杂度 | 空间复杂度 | 备注 |
|---|---|---|---|
| φ_depth 编码（4 层 CNN） | 0.4ms | 64KB 激活 | 任务环 |
| 深度几何（高度图/法线/affordance） | 0.5ms | 0.5MB | 任务环 |
| 体素下采样 + 平面剔除 | 0.2ms | 3.6KB（N≤300） | 任务环；关节环读缓存 |
| 归因 OOD | O(1) | O(1) | 任务环 |
| VFA chunk 生成（4 步 × MLP 3×256） | 0.3ms/chunk | 1MB 参数 | 任务环；离线训练 O(N·T·d) |
| GVM 候选评分 | 0.3ms（按需） | O(K_g) | 任务环，grasp 类触发 |
| 深度差分 verify_geo | 0.1ms（按需） | O(ROI) | 技能环事件触发 |
| 投影 RLS | O(1)（每 10s） | O(16) | 替换原乘性更新 |
| CBF-QP（P_sub 主动集） | 0.2→0.12ms 典型 | 1KB | 关节环，反而更快 |
| **关节环总计** | **≤0.85ms p99（不升反降）** | <15KB | 深度禁入，纪律保持 |
| **任务环总计** | 增量 ≈1.8ms ≪ 100ms 预算 | +1.5MB | 10Hz 预算充裕 |

## 6. 正确性论证（命题级，含假设与论证边界）

**命题 1（融合有界性）**：Def 35 权重在单纯形上（w_j ≥ 0 且 Σw_j = 1，含 clamp 等比缩放），各源 s_j ∈ [0,1]，凸组合保持区间，故 verify_fused ∈ [0,1]。证毕（一行）。注：修复 SC2M-14 Def 26 的权重重叠缺陷（β·raw + (1−β)·ux + γ·ext 之和可 > 1）。

**命题 2（外观/场景分离性，论证性命题）**：假设 (A1) 外观扰动 T_app（光照、纹理、色调）对对齐深度图影响有界：‖D∘T_app − D‖∞ ≤ ε_D（几何不变性，F55 对齐深度满足）；(A2) g_ψ 关于输入 L-Lipschitz；(A3) 深度噪声与特征噪声 sub-Gaussian。则 appearance 类下 d_depth ≤ L·ε_D/‖φ̄_depth,ref‖ + 3σ_depth，取 τ_d = μ_depth + 3σ_depth 时假阳性率受 Chebyshev/sub-Gaussian 尾界控制；scene 类必伴 d_depth 上升（真实几何变化 ⇒ P_sub 与法线统计变化 ⇒ φ_depth 变化）。故三分类在 (A1)–(A3) 下以高概率正确归因，τ_d 由 PEER 在线标定。**局限**：透明/反光物体违反 (A1)——此即 R-T51，由 QM_depth 门控显式承认并回退，不做超出假设的断言。

**命题 3（投影 RLS 有界性）**：每次更新后执行 Π_TR 投影，故恒有 ‖k − k₀‖₂ ≤ ρ（投影不动点性质）；能耗估计误差 |P_est − P_true| ≤ 模型类结构误差 + L_P·ρ，与迭代次数无关——上轮复合乘性更新误差随步数累积（无界）被结构性排除。发散冻结保证参数路径在有限时间内停止移动（冻结即常数轨），保守下界使规划器在冻结期至少不低估能耗。

**命题 4（chunk 安全性）**：F56 契约要求 chunk 间与 chunk 内逐步经全身 CBF-QP 投影；由继承的 LAX+CBF 前向不变性，安全集不变性在 chunk 化后仍成立，且与 chunk 来源（VFA 生成或 GOPS 专家）无关——VFA 不引入新的安全论证义务，只引入分布正确性义务（由 dev 残差门 + 命题 5 与 C32 承担）。

**命题 5（差分验证灵敏度）**：设被抓物体在 ROI 内深度覆盖占比 ρ_obj、高度 h_obj，成功抓取（物体离面）⇒ mean_ROI(‖ΔD‖) ≥ ρ_obj·h_obj − 2ε_D；取 θ_geo = ρ_obj·h_obj/2，由 σ 单调性得检测概率下界。假阳路径（滑动、遮挡、桌面反光）由 hole_growth 反向惩罚 + 触觉仲裁 + F57 离线校准三重抑制；基座运动伪影由静止 ≥2 帧约束 + 里程计补偿 T_odom 排除。**残余风险**：QM_depth 无法感知的系统性深度偏差（R-T51），显式列为本轮最大风险。

**论证边界声明**：命题 1/3/4 为代数级；命题 2/5 依赖传感器假设（A1–A3、ρ_obj/h_obj 可辨识），属「论证性正确」而非定理级，其经验检验器即 PEER C31/C33/C36。

## 7. 实验设计（MDE E61–E66 + 消融）

**消融组**（全部在 C35 全链路子集上运行）：
- A1 −DGM（去深度）：预期 OOD 误熔断回升至统一熔断基线、抓取成功率下降——验证归因价值；
- A2 −VFA（GOPS-only）：预期长尾任务成功率下降 ≥8%——验证生成补全价值；
- A3 归因式 vs 统一熔断：C31 直接对照（光照扰动 ×2、几何不变）；
- A4 −GVM（TOC-only）：预期 tool_calls 上升 ≥40% 且 E_score 下降——验证「能量-验证解耦」价值；
- A5 乘性 RLS vs 投影 RLS：阶跃功率扰动（+50% 持续 5min）下对比估计偏差轨迹与 ‖k−k₀‖ 路径——验证 C34。

**主实验**：E65 全链路五重扰动（长尾物体 + 域漂移 + 长任务 + OOD + 深度失效），总分 +≥12% vs UniBot-V9-OOD；30min 长任务两场（继承 C30 口径，任务完成率 ≥ 90%、电量耗尽 ≤ 1 次）。

**校准实验**：F57 真值回放离线标定 θ_geo、w1、w2（网格搜索 AUC 最大化），标定集与评测集按任务类分层切分防泄漏。

## 8. 风险表与回退链

R-T1–R-T50 全部继承（缓解与回退同 SC2M-14）；新增 R-T51–R-T56 见想法区第 6 节。回退链增量（挂在 SC2M-14 链末级之前）：DGM 失效（QM_depth 持续 < 0.6）→ RGB-only + 归因退化统一熔断；VFA 失效（残差超限 / ω_flow < 0.5）→ GOPS+IL 原语检索；GVM 失效（深度差分不可用）→ TOC-only 验证；投影 RLS 冻结 → 保守下界 → 每 5 分钟重试解冻 → 固定 k₀；任何末级失效 → 退回 UniBot-V9-OOD 等价行为。所有回退均为**零等价回退**（行为退化为上一版本本，不引入新故障模式）。

## 9. 本轮最大风险

**一句话**：深度相机在「透明/反光物体 + RGB-D 外参漂移」双重失效叠加时，若 QM_depth 漏检（有效率高但几何系统性偏差），DGM 归因把 scene-OOD 误判为 appearance-OOD，verify_geo 输出虚假高分而熔断被「深度看似稳定」抑制，系统带错误几何继续抓取；唯一兜底是触觉确认门 + TOC 配额保留的双保险，但这依赖触觉通道本身未漂移。

## 10. 版本一致性

| 元件 | 版本 Hash | 变更 |
|---|---|---|
| 参数集 | UniBot-V9-OOD 基础 + DGM/VFA/GVM 新增 hash + BAM/OOD/Flow 修订 hash | 零增长（离线模型），推理期零梯度 |
| DGM 深度几何模块 | 新建 | F55 接入；QM_depth 门控一切深度下游 |
| VFA 流匹配动作头 | 新建（吸收 P-32 流网络参数） | F56 chunk 契约；dev 残差门；链式 warm-start |
| GVM 抓取验证模块 | 新建 | F57 离线校准通道；触觉仲裁 |
| BAM 电池管理 | 修订 | 投影 RLS 替换乘性更新；发散冻结；保守下界 |
| OOD 检测协同层 | 修订 | 三分类归因；趋势预测收窄至场景通道；参考库防污染 |
| 流匹配桥接层 | 修订 | ω_flow 时间门 → 重构误差质量门 |
| TOC 工具调用预言机 | 继承 | 配额策略微调（verify_geo 分流） |
| TAM/VE/IL/MMP/HDP-M/VEX-T/SBM-E/UX-Feedback | 继承 | 仅特征输入扩项（d_depth/QM/gq/δ_geo/ood_class），hash 增量 |
| 全身 CBF-QP | 继承 | 主动集来源改为 P_sub 缓存 |
| PEER Ledger | 扩展 | C31–C36 / E61–E66 |

---

**结论**：本轮以「深度相机」实现几何接地与 OOD 归因分流、「VLA」实现语言-视觉-动作流匹配动作头（上轮旁路流的正式转正）、「机械臂抓取」实现自监督几何验证，并完成 RLS 发散检测与流鲁棒性两项上轮承诺、修复 verify_fused 权重重叠与 BAM 无界乘性更新两处形式缺陷；关节环延迟纪律保持（深度禁入 1kHz），最大风险为深度系统性失真下的虚假几何自信，下一轮可聚焦「触觉-深度-力矩多传感器互证的可信度推理（贝叶斯融合仲裁）」深化。

**本轮最大风险一句话**：深度相机在透明/反光物体与 RGB-D 外参漂移双重失效叠加时，若 QM_depth 漏检，DGM 归因会把 scene-OOD 误判为 appearance-OOD，verify_geo 输出虚假高分而熔断被「深度看似稳定」抑制，系统带错误几何继续抓取；唯一兜底是触觉确认门 + TOC 配额保留的双保险，但这依赖触觉通道本身未漂移。
<!-- ARTIFACT:END -->