# 玄 · UniBot 参赛创新点 · 跨轮研究状态

> 本文件由 xuen 维护：『想法区』『产物区』跨轮保留，每次写入整体覆盖对应区块。
> 历史轮次正文（U1-U5 的标记外旧版区）已归档清除；当前有效内容以下方 IDEA / ARTIFACT 区块为准。

<!-- ARTIFACT:START -->
# 产物区 · PROGRESS-UNIBOT v19 · LITESAFE+M+J+RV+TV+D+P+CA+SE+6B+R+PC+EE+CS+3D+REG（创新点清单 v10）

> 本产物区继承 U18（PCSI/EERCL/CSE），新增 **I36 S3M**（RGB→3D 自建三维与会话记忆）、**I37 TRIREG**（世界-星座-物体三级配准栈）；I34 升级为 v2（配准化目标合成），I31/I33/I30/I32/I25/I9/I15/I6/I29 联动升级；规格契约 28→31 条；修剪登记 P5–P7。所有网页事实复核于 **2026-12-13**，来源见 §10。本轮仍处于"联网事实核验 + 方案预注册"阶段，无本地实验数字；§8 的门是预注册门，不是结果。

---

## 0. 方案概览

一句话：**唯一策略网络仍是一个（0.45B INT8 轻量 VLA 主干 + LoRA/adapter）；I36 用官方标定先验（uni_calib）+ VGGT 系教师离线蒸馏 + 异步会话三维记忆，把 4 路无深度 RGB 变成带自洽分数的几何状态（平面/实例/占用/距离场）；I37 用三级配准（世界级=标定+平面自检、星座级=语义锚点闭式 Kabsch、物体级=NOCS 式 canonical+trimmed ICP）把几何状态变成测量（T_layout、T_obj+Σ、滑移幅度）；I34 v2 把这些测量全部落到末端位姿：EE 目标三源合成 + Σ 驱动步长 + 重建占用的 IK 可行门；I33 的接触/滑移从运动学单证词升级为运动学×几何双证词；I35 CSE 决策层不变并纳入新门——从"单模型 + 本体真相源 + EE 信念控制 + 竞赛决策引擎"升级为"单模型 + 本体真相源 + **几何真相源（可插拔）** + 竞赛决策引擎"。**

```
评测器 N 台 G1 → 8765..8765+N-1 → A-BUS（I16/I18；SpecContract 31 条）
  ├─ 观测入口：4×RGB(480×640@30) + 双臂[7]×2 + EE位姿[6]×2 + 夹爪[1]×2 + lower_body[15] + language
  │    └─ obs_delta_indices 本体历史堆叠（U18 不变）；image_resize 可选压带宽
  ├─ PCSI I33：五类检测器（≤1ms）＋ I37 几何第二证词（接触邻近性/滑移幅度）
  ├─ I36 S3M【关键帧异步线程】：学生几何头（冻结 VLA 主干+20M 解码器）
  │    → 体素会话记忆 + 桌面平面 W 系 + 实例提议 + 占用/距离场 + 自洽分数 g_t（φ_3D_1 降级链）
  ├─ I37 TRIREG：L3 uni_calib+平面自检 → L2 星座 Kabsch(T_layout, <5ms) → L1 canonical+ICP(T_obj,Σ)
  ├─ SP6B I31：位姿信念 b(T)（视觉×L1 测量乘积后验 + U18 抓后本体锚定）
  ├─ SERA I30：阶段卡片（contact_sig=PCSI；a_proto=EE 布局相对序列；C_proto=星座）
  ├─ VLA 学生 I1/I10/I15：唯一动作策略（E41 裁决 joint/ee 主模式）
  ├─ EERCL I34 v2：T_target = T_belief ⊕ Δ_proto∘T_layout ⊕ Δ_search(±2σ_p)
  │    → 步长调制(接触分+Σ) → IK 可行门（重建占用 + FK 自胶囊）→ 搜索原型
  ├─ RPP I32：Q_student + Q_retrieved + Q_geom(重建几何) → I25 MBTO → 物理裁决
  ├─ CSL I26 / ACOG I27 / JSG I12 / I19–I24：继承不动
  ├─ CSE I35：Wilson 下界 + 槽位 VOI + 回归门（现含 E44–E46）+ last-good + canary
  └─ 端口隔离：全局只读权重/索引/标定先验/类别形状先验；session 私有 history/阶段/信念/三维记忆/恢复记忆
训练侧：LoRA 后训练默认 [S32] → VGGT 伪 3D 离线蒸馏 + Isaac Lab 仿真 GT → I33 校准
        → 卡片/索引（C_proto）→ L1 形状先验自监督聚合 → I31 信念头 → I34 EE 头（E41）→ 闭环回灌
```

### 0.1 创新点状态表

| 条目 | 名称 | 对应灵感词 | 状态 |
|---|---|---|---|
| I1–I5/I7/I8/I11''–I24 | U16 执行、安全、动力学与价值对齐资产 | — | 继承 |
| I9 | 接触兜底反射（PCSI 前端 + 可选几何 AND 条件） | 三维感知 | 继承+微升级 |
| I6 | 数据配方（+伪 3D 标签/仿真 GT/形状先验/标定先验） | 三维感知 × 点云配准 | 继承+追加 |
| I10 | 教师-学生自蒸馏（+EE 头/几何头共享主干） | 末端位姿 | 继承+微升级 |
| I15 | 期限感知推理服务（+关键帧线程与配准延迟预算） | — | 继承+微升级 |
| I16/I18 | A-BUS + SpecContract（28→31 条） | — | 继承+追加 |
| I25 | MBTO（+重建占用/距离场替代假设世界） | 三维感知 | 继承+升级 |
| I26/I27 | CSL / ACOG | — | 继承 |
| I28 | TSIG | — | 继承 |
| I29 | CFFA（+几何失败标签：重建差/配准失败/遮挡） | 机器人竞赛 | 继承+微升级 |
| I30 | SERA（卡片 v2：+C_proto 星座 + 几何描述子；a_proto 迁移走 T_layout） | 点云配准 | 继承+升级 |
| I31 | SP6B（+L1 连续测量乘积后验 + 对称边缘化；CAD 退役） | 点云配准 × 末端位姿 | 继承+升级 |
| I32 | RPP（+重建几何 Q_geom 种子 + 配准后 ±2σ_p） | 三维感知 | 继承+升级 |
| I33 | PCSI（+几何交叉验证 + 6D 滑移幅度） | 三维感知 | 继承+升级 |
| I34 | **EERCL v2**（目标三源合成 + Σ 驱动步长 + 真实占用可行门） | **末端位姿** | 升级 ★ |
| I35 | CSE（公式不变；E44–E46 入回归门；配置族 +3D 开关） | 机器人竞赛 | 继承 |
| **I36** | **S3M RGB→3D 重建与会话三维记忆** | **三维感知** | **新增 ★ 基座** |
| **I37** | **TRIREG 三级配准栈** | **点云配准** | **新增 ★ 主押注** |

### 0.2 本轮修剪登记（预注册，防止清单只增不减）

| 编号 | 修剪内容 | 依据 |
|---|---|---|
| P5 | CAD 形状先验/辅助训练彻底退役（U18 P2 的"可选路径"关闭）；类别形状改由抓取帧自监督聚合的 NOCS 式 canonical 先验承担 | 配准栈让自监督形状先验零标注可得 [S42]；CAD 许可与逐实例建模成本一并消失 |
| P6 | I32-B 紧凑视频世界模型维持删除；"World Model 生态位"由 I36 几何世界状态接位（维护一致的**现在** + 刚体前推，而非预测未来帧） | LingBot 押视频未来预测+深度线索 [S34]；差异化要求不堆同类资产；几何状态对五轴的鲁棒性论证见 U19 §2.1 |
| P7 | 学习式配准（可微 ICP / Transformer 匹配）移出 v1 范围 | 经典 Kabsch + trimmed ICP 可解释、零训练、<5ms；仅当 E45 残差门不达标才重议 |

---

## 1. I36 S3M：RGB→3D 重建与会话三维记忆（Self-built 3D Scene & Session Memory）

**动机**：观测只有 4×RGB、无深度 [S07R2]；五轴中 4 轴攻击外观而工作台几何跨轴稳定（㉟）。三个官方新资产使自建三维从"自研大工程"变成"组装题"：uni_calib 给标定先验 [S37]、head_stereo_left/right 给固定立体基线 [S38]、Isaac Lab 给 GT 深度与 sim-first 验证环境 [S40]；VGGT-1B-Commercial 给商用许可的前馈教师 [S41]。

**与现有方案差异**：公开方案（含 LingBot）把深度当**预训练线索**（学习外观先验），没有人在评测时维护**在线的、自洽门控的、会话级三维状态**；我们不预测未来帧（P6），我们维护一致的现在。

**【形式化】**
- 会话地图 `M_t`：体素哈希 `{v → (μ_point, n, ts, inst_id?)}`，2cm 体素；桌面平面 `π=(n_π, d_π)` 由下半空间体素 RANSAC 拟合，重力一致性检查 `∠(n_π, g) ≤ 5°`；规范世界系 `W`（z=法向，原点=桌面中心）。
- **学生几何头** G：共享冻结 VLA 主干 + DPT 式解码器（~20M 参数）；输出逐视角深度图与相机系点图（腕相机 224px）。蒸馏损失：SILog + 跨视点图一致性（用 uni_calib 外参先验 [S37]）+ 静止帧时序平滑；教师 = VGGT-1B-Commercial [S41]（离线）+ Isaac Lab GT（预训练，域差显式量化）[S40]。
- **关键帧触发**：PCSI 阶段边界 ∨ 视觉变化分 > θ_v ∨ 距上次 ≥0.5s 且运动学接近静止（防运动模糊）。触发后异步融合 4 视学生输出 + 旧地图 → 体素更新（外点剔除）；产出：实例提议（平面支撑连通域 × 2D 检测框抬升）、占用/距离场（IK 门与搜索用）、实例部分点云（L1 用）。
- **自洽分数**：`g_t = w1·平面残差 + w2·跨视不一致 + w3·重投影误差 + w4·地图时序抖动`；`consume_3d ⇔ g_t ≤ θ_geo`（φ_3D_1），否则降级：全量 → 头立体对 → 单目+平面先验 → 2D-only。
- **机器人自身掩码**：FK 投影胶囊作自遮挡剔除——U18 假设胶囊世界的职责收缩为"仅自体"，世界障碍全部来自重建（㊳）。
- **延迟**：关键帧融合 ≤80ms（GPU、异步、不阻塞主环）；主环每步只做 ≤1ms 的缓存查询（指尖-表面距离等）。

**技术可行性**：高。教师/许可/标定/仿真四要素全部官方或已核实；主要工程量是蒸馏管道与异步线程。
**所需资源**：8×A100 约 2–4 天离线蒸馏（估计，W1 实测）；uni_calib 一次标定会话（N=1 调试时段）；Isaac Lab 工作站一台。
**落地步骤**：① W1 探针确认 head 立体对与相机命名映射；② uni_calib 标定会话 → 标定文件 + 协方差；③ VGGT 离线管道（先 20% episodes）→ 学生蒸馏 v1；④ Isaac Lab 跑通 PickPlace-G129-Dex1 → E44 仿真门；⑤ 会话记忆 + 提取物上线（异步线程）。
**风险**：见 §9 R92/R93/R94。**复杂度**：在线主环 +≤1ms；关键帧线程 ≤80ms@0.5–1Hz；离线蒸馏一次性。

## 2. I37 TRIREG：世界-星座-物体三级配准栈

**动机**：自建三维只有经配准才成为信息（§0 因果链）；U18 的三个假设组件（信念、原型迁移、可行门世界）恰好各对应一级配准（㊱㊲㊳）。

**与现有方案差异**：公开方案无人做 scene-level alignment（检索原型要么绝对坐标、要么不迁移）；物体级位姿估计的先验艺术是 NOCS 式 canonical space [S42]，但需要 RGB-D——我们用重建点云替代深度输入，且对称模糊显式边缘化。

**【形式化】**
- **L3 世界级**（session 一次 + 每关键帧自检）：`T_cam→base` 与 `Σ_cal` 来自 uni_calib 标定文件（头立体外参 + eye-to-hand，`reference_link` 显式）[S37]；每 episode 平面拟合 + 重投影残差自检；失败 → 外参回退先验均值 + 扩大 Σ_cal。
- **L2 星座级**（检索/布局变化时）：锚点集合 `C = {(label_i, x_i, y_i)}`（2D 框经会话地图抬到平面，W 系）；卡片存 `C_proto`；标签一致性 + 匈牙利匹配 → n≥3 对 → 闭式 Kabsch（2×2，z 固定）：

  `H = Σ (p_i − p̄)(q_i − q̄)ᵀ`，`R = V Uᵀ`（SVD，det 校正），`t = q̄ − R p̄`；

  门控（φ_REG_1）：`n ≥ 3 ∧ rms ≤ θ_res(=2cm) ∧ |s−1| ≤ 0.15`（尺度异常即 abstain）；输出 `T_layout, Σ_layout`。**<5ms CPU**。消费者：a_proto warp、信念先验平移。
- **L1 物体级**（实例刷新 ≤1Hz）：类别 canonical 先验 `P_c`（抓取帧自监督聚合：PCSI 持物 → `T̂_g` 锚定 → 部分点云入 canonical 系 → 逐类聚合占用）；当前实例部分点云 `Q_t` → FPFH+RANSAC 粗配准 → trimmed ICP（keep=0.8）→ `T_obj, Σ_obj = (H_icp)⁻¹ + Σ_prior`；**对称边缘化**：对称类 σ_c（瓶/罐=yaw-free，盒=180° 翻转等价类）输出边缘化位姿与协方差；E45 用 NEES 检查 Σ 校准性。**≤10ms CPU**（2k 点子采样）。
- **滑移幅度**（喂 I33/I31）：`r_t = logmap( (T̂_obj^kin(t))⁻¹ · T̂_obj^reg(t) )`，其中 `T̂_obj^kin = e_t · T̂_g`（U18 §3.2）；`‖r_t‖ > θ_slip_amp` → 滑移事件带 6D 幅度+方向 → 恢复重抓目标按 −r_t 修正（而非盲重抓）。

**技术可行性**：中高。全部经典算法、零训练；风险在重建质量传导（R92）与对称类建模。
**所需资源**：无 GPU 训练；L1 先验聚合复用官方数据抓取帧（零标注）；E45 仿真门 + N=3 真机小样本。
**落地步骤**：① L3 管道 + 单测（标定文件解析、平面自检）；② L2 闭式解 + 合成扰动协议验证；③ L1 先验聚合 v1（先 5 个高频类）+ trimmed ICP；④ 接线 I31/I33/I30/I32；⑤ E45 仿真门 → 真机小样本。
**风险**：见 §9 R92/R95。**复杂度**：L2/L1 合计 ≤15ms CPU（≤1Hz 刷新）。

## 3. I34 v2：配准化 EE 目标合成与 Σ 驱动执行（末端位姿落点）

**动机**：U18 的 EERCL 已建立"EE 空间信念-控制同构"，但三个输入源（信念、原型、搜索）中信念无几何测量、原型无迁移算子、搜索半径无测量依据。I34 v2 把 I37 的三个输出接进同一闭环。

**【形式化】**
- 目标合成：`T_target(t) = T_belief(t) ⊕ Δ_proto(∘T_layout) ⊕ Δ_search(±2σ_p)`；σ_p 来自 L1/L2 收缩后的 Σ（`Σ_post = (Σ_vis⁻¹ + Σ_reg⁻¹)⁻¹` 的对应块）。
- 步长调制升级：`α_t = clip(1 − κ_c·ĉ_t − κ_σ·min(1, tr(Σ_p[:2,:2])/(2σ0²)), [α_min, 1])`——Σ 大则全局保守，接触临近则局部减速（U18 仅接触分）。
- IK 可行门（φ_EE_1 不变，世界升级）：碰撞几何 = I36 重建占用（世界）+ FK 投影胶囊（自体）；不可行投影 `Π_feas` 照旧，投影距离入遥测。
- E41 双模式裁决（joint vs ee）照旧；P4 修剪规则生效（不维护双策略变体）。
- 搜索原型：`±2σ_p` 螺旋/栅格候选，接触后按 PCSI 反馈截断；候选经真实距离场预筛（新）。

**技术可行性**：继承 U18 评估（中高），新增部分全部是代数运算。
**所需资源**：无新增训练（EE 头共享主干）；E41 真机 2–3 slot（U18 计划顺延）。
**落地步骤**：① 三源合成接口定义与单测；② Σ 传导链（L1→I31→EERCL）打通；③ 距离场预筛接入 I32；④ E41 + E46 消融联动执行。
**风险**：R92 传导（信念过度自信——Σ 收缩有下限保护 `Σ_post ≥ Σ_floor`）。

---

## 4. 对 U18 条目的继承、升级与契约追加

| U18 条目 | U19 处置 | 具体变化 |
|---|---|---|
| I1–I5/I7/I8/I11''/I13'/I14/I17/I19–I24 | 继承 | 不动 |
| I9 接触兜底 | 继承+微升级 | 反射条件可选 AND 几何证词（PCSI 误报风险 R88 的再降） |
| I6 数据配方 | 继承+追加 | +VGGT 伪 3D（1/4 子采样 ≈4.5M 帧）+Isaac Lab 仿真 GT+canonical 形状先验+uni_calib 标定先验 |
| I10 自蒸馏 | 继承+微升级 | 几何头/EE 头共享冻结主干；蒸馏损失含跨视一致性 |
| I15 推理服务 | 继承+微升级 | +关键帧异步线程（≤80ms@0.5–1Hz）+L2 ≤5ms+L1 ≤10ms+查询 ≤1ms；总 p99 ≤150ms 不变 |
| I16/I18 契约 | 继承+追加 | 28→31 条（φ_3D_1/2、φ_REG_1） |
| I25 MBTO | 继承+升级 | 碰撞世界 = 重建占用 + FK 自胶囊；搜索种子过距离场预筛 |
| I26/I27/I28 | 继承 | 不变 |
| I29 CFFA | 继承+微升级 | 失败原子 +几何标签（重建差/配准失败/遮挡）；竞品矩阵加"在线几何状态"列（目前所有公开竞品=无） |
| I30 SERA | 继承+升级 | 卡片 v2：+C_proto 星座 +（可选）canonical 形状签名；a_proto 迁移 = T_layout warp；查询向量 +几何描述子 |
| I31 SP6B | 继承+升级 | +L1 连续测量乘积后验（抓前也可更新）；+对称边缘化；抓后本体锚定保留；CAD 退役（P5）；`Σ_post ≥ Σ_floor` 保护 |
| I32 RPP | 继承+升级 | Q_geom = 重建几何种子（±2σ_p）；I32-B 维持删除（P6） |
| I33 PCSI | 继承+升级 | +几何邻近性交叉验证（接触）；滑移带 6D 幅度/方向；扰动检测不变 |
| I34 EERCL | **升级 v2** | 目标三源合成 + Σ 驱动步长 + 真实占用可行门（§3） |
| I35 CSE | 继承 | 公式不变；E44–E46 入回归门清单；配置族加 3D 开关（{off, mono, full}） |

### 4.1 新增规格契约（28→31）

- `φ_3D_1 = □(consume_3d(x) ⇒ geo_selfconsistency(x) ≥ θ_geo)`：自洽分数不达标必须降级，不得消费 3D 输出。
- `φ_3D_2 = □(session_3d_memory: reset@episode_start ∧ session_private ∧ weights_read_only)`：三维记忆是会话私有派生态。
- `φ_REG_1 = □(consume_registration ⇒ n_corr ≥ 3 ∧ rms_residual ≤ θ_res)`：配准输出必须过对应数与残差门。

## 5. 推导、算法与伪代码

### 5.1 L2 星座配准（闭式，SE(2)+yaw）

```python
def constellation_align(anchors_cur, card, plane):
    # anchors_cur: [(label, x, y)] in W; card.C_proto: [(label, x, y)]
    pairs = hungarian(anchors_cur, card.C_proto,
                      cost=lambda a, b: BIG*(a.label != b.label) + dist2d(a, b))
    P, Q = zip(*[(p.xy, q.xy) for p, q in pairs if p.label == q.label])
    if len(P) < 3:
        return ABSTAIN
    p_bar, q_bar = mean(P), mean(Q)
    H = sum(outer(p - p_bar, q - q_bar) for p, q in zip(P, Q))   # 2x2
    U, S, Vt = svd(H)
    R = Vt.T @ U.T
    if det(R) < 0: R = flip_last_col_correction(R)
    t = q_bar - R @ p_bar
    res = rms([R @ p + t - q for p, q in zip(P, Q)])
    s = scale_ratio(P, Q)
    if res > TH_REG or abs(s - 1) > 0.15:                        # φ_REG_1
        return ABSTAIN
    return SE2(R, t), Sigma_layout(res, len(P))                  # T_layout
```

### 5.2 L1 物体配准与对称边缘化

```python
def object_register(Q_partial, canon, sym, prior):
    T0 = fpfh_ransac(Q_partial, canon)                # 粗配准（特征种子）
    T, H = trimmed_icp(Q_partial, canon, T0, keep=0.8)  # H: ICP Hessian
    Sigma = inv(H) + prior.Sigma_c
    T_m, Sigma_m = marginalize_symmetry(T, Sigma, sym)
    # sym: 'yaw_free' | 'flip_equivariant' | None —— 瓶/罐 yaw-free，盒 180° 等价类
    return T_m, Sigma_m                               # max(np.linalg.eigvalsh(Sigma_m)) 记遥测
```

### 5.3 PCSI×几何融合与滑移幅度

```python
def fuse_contact(pcs, session, T_target):
    d_tip = session.map.distance(T_target.translation)     # ≤1ms 缓存查询
    geo_ok = sigmoid(BETA * (EPS_TIP - d_tip))             # 几何邻近性证词
    c_fused = pcs.contact_prob * geo_ok                    # 乘性融合（缺证词则取低值）
    slip_amp = 0.0
    if pcs.holding and session.reg.has_T_obj():
        r = logmap(inv(kin_obj(session)).compose(session.reg.T_obj))
        slip_amp = norm(r)                                  # 6D 幅度；方向 = r 的轴角
    return c_fused, slip_amp
```

### 5.4 EERCL v2 目标合成与步长

```python
def eercl_v2_wrap(chunk, pcs, session):
    outs = []
    for T_t in chunk:
        T_t = clamp_step(T_t, session.prev_T, v_max, w_max)          # φ_EE_2
        alpha = clip(1 - KAPPA_C*pcs.contact_prob
                       - KAPPA_S*min(1, trace(session.Sigma_p[:2,:2])/(2*SIGMA0**2)),
                     ALPHA_MIN, 1.0)                                  # 接触分 + Σ 驱动
        T_t = blend(session.prev_T, T_t, alpha)
        feas, T_proj = session.ik.solve(T_t, world=session.map.occupancy,
                                        self_capsules=session.fk_capsules)
        if not feas and far(T_t, T_proj):
            telemetry.log("ik_infeasible", T_t); T_t = T_proj
        outs.append(T_t); session.prev_T = T_t
    return outs
```

### 5.5 会话记忆关键帧线程（异步）

```python
async def keyframe_thread(session):                       # 独立线程，0.5–1Hz
    while session.alive:
        await wait_for(trigger := session.kf_signal)      # PCSI 阶段边界 / 视觉变化 / 静止
        views = session.last_frames()                     # 4 路 RGB
        geo = session.geo_head(views)                     # 学生：深度+点图 ≤80ms
        M = session.map.fuse(geo, robot_mask=session.fk_capsules)
        g = selfconsistency(M, geo, session.calib)        # φ_3D_1 分数
        session.map.publish(M, g)                         # 原子快照；g<θ_geo → 降级标志
        session.instances = propose_instances(M, session.det2d)
        for inst in session.instances:
            if inst.refresh_due():
                inst.T_obj, inst.Sigma = object_register(inst.cloud,
                                        session.canon[inst.cls], SYM[inst.cls], session.prior)
                session.pose.update_measurement(inst)     # → I31 乘积后验
```

### 5.6 更新版在线 get_action（v3，合并 U18 §3.6）

```python
async def get_action(obs, session):
    validate_token(obs.token)
    pcs = session.pcsi.update(obs)                                  # ≤1ms
    if pcs.perturbation: return session.reflex.freeze()             # φ_PRO_2
    map_snap, g = session.map.snapshot()                            # 原子读；异步线程产物
    use_3d = (g >= TH_GEO)                                          # φ_3D_1
    cards = session.ann.search(session.features(obs), k=4,
                               allowed_split=session.split)
    T_layout = constellation_align(lift(obs, map_snap, use_3d),
                                   cards[0], session.plane) if use_3d else ABSTAIN
    if session.clock.should_refresh_pose():
        if pcs.holding: session.pose.anchor(pcs.ee_pose)            # U18 抓后锚定
        elif use_3d and session.reg.fresh: session.pose.measurement(session.reg)
        else: session.pose.update(obs)
    student = session.student(obs, session.adapter(obs, cards, T_layout))
    seeds = build_candidate_seeds(student, cards, session.pose.belief(),
                                  session.Sigma_p, map_snap, use_3d)
    planned = session.mbto.solve_with_deadline(seeds, session.pose.belief(),
                                               deadline_ms=45)
    action = session.arbiter.select(student, planned, session.acog.check(obs))
    action = session.eercl_v2.wrap(action, pcs, session)            # §5.4
    c_fused, slip_amp = fuse_contact(pcs, session, action.target)
    if slip_amp > TH_SLIP_AMP: session.recovery.trigger("contact_slip", -slip_vec)
    elif c_fused < TH_C_LOW and pcs.contact_prob > TH_C: telemetry.log("pcsi_fp_suspect")
    return session.safety.sandbox(action)
```

## 6. 数据、模型与训练配方

### 6.1 数据面更新

| 项 | 来源 | 用途 | 成本 |
|---|---|---|---|
| 32 个计分子集（33,276 eps / 18.28M frames） | 官方 [S08R2] | 主训练 + 卡片 + 伪 3D 原料（1/4 子采样 ≈4.5M 多视重建） | 已有 |
| VGGT 伪 3D 标签 | VGGT-1B-Commercial 离线推理 [S41] | 学生几何头蒸馏 + 跨单元标定分布统计 | 8×A100×2–4 天（估） |
| Isaac Lab 仿真 GT | PickPlace-G129-Dex1 + home 场景 [S40] | 学生预训练、E44/E45 仿真门、域差量化 | 工作站时间 |
| 类别 canonical 形状先验 | 官方抓取帧自监督聚合（PCSI 持物 + T̂_g 锚定）[S42 方法] | L1 配准先验，逐类聚合 | 零标注 |
| 标定先验 | uni_calib 标定会话 [S37] | L3 外参/内参 + Σ_cal；真机-仿真共用格式 [S40] | 一次 N=1 会话 |
| U18 全部继承项 | PCSI 校准集 / EE 原型 / 抓取变换统计 / 官方非计分 co-training（确认后） | 不变 | 不变 |

### 6.2 模型与训练

- 主干 0.45B INT8 冻结不变；新增参数 = 几何解码器 ~20M +（可选）<10k 融合层；LoRA 后训练默认 [S32]。
- 训练顺序：VGGT 离线伪 3D（先行 20% 试点）→ 学生几何头蒸馏（仿真 GT 预训练 → 官方伪 3D 微调）→ PCSI 校准（+几何融合层）→ 卡片 v2/索引冻结 → L1 先验聚合 → I31 信念头（+测量通道）→ I34 EE 头（E41）→ 规划即教师 → 联调回灌。
- 切分协议继承 U17 §4.2；伪 3D、形状先验、卡片全部受 split 白名单约束。

## 7. 部署与接口工程

### 7.1 延迟预算（更新）

| 环节 | 目标 p99 | 超时行为 |
|---|---|---|
| PCSI 五检测器 | ≤1 ms（CPU） | abstain，无反射 |
| 学生几何头（每步，腕 2 视 224px） | ≤15 ms（GPU） | 跳过本步几何证词，运动学兜底 |
| L2 星座 Kabsch | ≤5 ms（CPU） | abstain → 信念单一来源 |
| L1 物体 ICP（≤1Hz 刷新） | ≤10 ms（CPU） | 跳过本轮测量，Σ 保底 |
| PCSI×几何缓存查询 | ≤1 ms（CPU） | 纯运动学分 |
| 关键帧融合（异步线程） | ≤80 ms @0.5–1Hz | 陈旧快照 + 降级标志 |
| IK/可行门 | ≤5 ms（CPU） | 投影/拒绝该步 |
| ANN/adapter/SP6B/MBTO | 继承 U18（≤10/5/20/50 ms） | 继承降级链 |
| **总 get_action** | **≤150 ms** | 学生动作/反应式回退 |

### 7.2 协议不变量与新增注意点

- 不新增 metadata 字段；`control_space` 二选一；action shape/dtype/chunk 顺序/`meta.token` 逐项保持 [S07R2]。
- 带宽：4×(480×640×3) ≈ 3.7MB/call（30fps 流），W1 探针实测；必要时 `image_resize` 声明（如 `[240,320]`）[S07R2]。
- 端口隔离不变：三维记忆/信念/恢复记忆全部 session 私有；CSE 决策记录只存选手侧。
- 合规边界（R83 清单 +2 行）：① 会话三维记忆是否属于允许的 session 派生态；② 官方技能原语（RobotSkills [S39]）作 MBTO 候选种子是否在单模型范围内。保留 M0 纯基线配置。

## 8. 实验设计、当前结果与晋级门

### 8.1 当前真实结果边界

本轮完成：官方 README/榜单/提交仓/UnifoLM/HF/uni_calib/RobotSkills/Isaac Lab/LingBot/robyk01 的联网复核与方案预注册。**没有运行任何模型、仿真或真机实验，无本地成功率/步骤分数字。**榜单仍 Coming Soon [S03R2]。

### 8.2 新增预注册门（E44–E46；E40–E43 继承 U18 §6.2）

| 门 | 设计 | 指标 | 晋级阈值 |
|---|---|---|---|
| **E44 3D 质量门**（先 Isaac Lab 仿真，后 held-out 官方 episodes + N=3 真机） | 学生 vs 教师/GT；自洽门触发统计；PCSI×几何融合对照 | 深度 AbsRel、平面残差、跨视不一致、降级触发 FPR、融合接触 P、滑移幅度 MAE | 仿真：AbsRel ≤0.15、平面残差 ≤5mm；真机代理：平面残差 ≤10mm；降级 FPR ≤5%；融合接触 P ≥0.90（对照 kin-only ≥0.85）；滑移幅度 MAE ≤1cm |
| **E45 配准门**（仿真注入已知 T_layout 的合成扰动 + 真机小样本） | L2 注入变换协议；L1 对称类 NEES 校准；端到端 Place 族 | L2 trans RMSE / yaw 误差 / abstain 率；L1 NEES；Place 族增益 | L2：RMSE ≤2cm、yaw ≤5°、abstain ≤10%；L1：NEES≈1（0.5–2）；Place 族 +≥4pp（90% Wilson 下界>0） |
| **E46 几何消融门** | {no-3D, mono, full-3D} × {L2 off/on} × {L1 off/on}，核心 8 任务 × 20 eps，按五轴分组报告 | 成功率（Wilson）、步骤分、各轴增益分布 | 假设：3D 增益集中于 Position/Distractor/Unseen 轴；kin-only 格须复现 U18 数字（回归不劣化 ≤2pp） |

### 8.3 消融矩阵扩展

在 U18 矩阵上追加：3D {off, mono, full}；L2 {off, on}；L1 {off, on, oracle-pose}；融合 {kin-only, kin×geo}；标定 {先验, 每 episode 自检, 双保险}。禁止只报最佳组合；负结果与降级触发率必报。

## 9. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R48–R91 | 继承 U18（R88 PCSI 漏检误检、R89 ee 语义、R90 小样本过拟合、R91 越界） | — | 继承（R88 追加几何交叉验证再降级） |
| **R92 评测单元上重建/标定失效**（透明/反光物体、遮挡、跨单元外参漂移） | 几何层给错测量，污染信念/搜索 | 中高 | uni_calib 先验 + 每 episode 平面自检 + φ_3D_1 自洽门 + 乘性融合（缺证词自动回退）+ `Σ_post ≥ Σ_floor` 防过度自信；**E44 不通过则整个 U19 增量可插拔摘除（L1→U18 锚定，L2→绝对原型，I36→单目+平面）** |
| R93 带宽/延迟超预算 | 主环 p99 破线 | 中 | image_resize + 最小集合 W1 实测；关键帧异步化；几何头降采样 |
| R94 教师模型许可/算力 | 蒸馏管道受阻 | 低中 | VGGT-1B-Commercial 商用许可已核实 [S41]；VGGT-Omega 许可核实前不用；退路 MUSt3R 系先查许可；再退：纯仿真 GT 蒸馏 |
| R95 合规边界（三维记忆/技能种子被判越界） | 方案被拒 | 中 | session 私有 + 每 episode 重置 + 只读权重；书面确认；保留 M0 纯基线 |

## 10. 来源清单

检索/复核日期：**2026-12-13**（全部为本轮亲测访问）。S01–S36 沿用 U17/U18（S02/S03/S04/S06/S07/S08/S24/S31/S32/S33/S34 本轮再次复核，标 R2）。

| ID | 来源 | URL | 用途/限制 |
|---|---|---|---|
| S07R2 | 官方 README 复核（全文） | https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md | 观测/动作目录、ee=base 系绝对位姿、obs_delta_indices、**image_resize**、4 相机命名 |
| S02R2/S03R2 | 挑战页 / 榜单页复核 | https://unibot.unitree.com/challenges.html · https://unibot.unitree.com/leaderboard.html | 32 任务/计分结构不变；榜单仍 Coming Soon |
| S04R2 | leaderboard_data.json 状态 | https://unibot.unitree.com/leaderboard_data.json | 仍返回 SPA HTML，占位数字维持作废 |
| S06R2 | 提交仓 commits 复核 | https://api.github.com/repos/unitreerobotics/unibot_submission/commits | 最新仍 2026-08-21 v2 |
| S08R2 | 官方 collection 复核 | https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset | 恰 32 个计分子集 |
| S31R2 | HF org 数据集动态 | https://huggingface.co/api/datasets?author=unitreerobotics | G1_WBT_SMPL_Inspire_* 2026-12-11/12 连续更新，非计分面扩大 |
| S32R2 | UnifoLM-WLA commits 复核 | https://api.github.com/repos/unitreerobotics/unifolm-wla/commits | LoRA 支持（2026-09-29）后无新提交 |
| S33R2 | robyk01/unibot commits | https://api.github.com/repos/robyk01/unibot/commits | 2026-09-24 后静止；差分 IK/阻尼最小二乘 |
| S34R2 | LingBot-VLA v2 commits | https://api.github.com/repos/Robbyant/lingbot-vla-v2/commits | 2026-09-22 Muon 后无新提交 |
| **S37** | **UNICALIB v0.2.1** | https://github.com/unitreerobotics/uni_calib | 官方标定工作台：内参×4、**头立体外参**、eye-in-hand/eye-to-hand（G1 在列）、Pinhole/KB4、ChArUco、reference_link |
| **S38** | **数据集 meta（相机布局）** | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json | `head_stereo_left/right` + `wrist_left/right`，480×640@30fps，LeRobot v3.0，1043 eps/194k 帧/单任务，AV1 |
| **S39** | **Unitree RobotSkills** | https://github.com/unitreerobotics/unitree_robotskills | 官方技能库：18 技能、Apache-2.0、G1-D、"无采集无训练"代码化技能 |
| **S40** | **unitree_sim_isaaclab** | https://github.com/unitreerobotics/unitree_sim_isaaclab | Isaac Sim 6.2/Lab 3.0 多任务仿真；`Isaac-PickPlace-Cylinder-G129-Dex1-Joint` 等；home/supermarket/factory；**doc/camera_calibration.md 与 uni_calib 联动** |
| **S41** | **VGGT / VGGT-Omega** | https://github.com/facebookresearch/vggt · https://arxiv.org/abs/2503.11651 | 前馈 3D 重建 <1s；VGGT-1B-Commercial 商用许可（2025-07）；VGGT-Omega（2026-05-18，许可待核）；DUSt3R/MUSt3R 系旁证 |
| **S42** | **NOCS** | https://arxiv.org/abs/1901.02970 | 类别级 6D 位姿、canonical space、无 CAD、未见实例（CVPR 2019） |
| S43 | GitHub 仓库搜索 "unibot" | https://api.github.com/search/repositories?q=unibot | 无新相关参赛仓（2026-12-13） |
| S44 | HF 模型搜索 "unibot" | https://huggingface.co/api/models?search=unibot | 仅 LingBot unibot-lora [S24] + 空占位 `guomeng0820/unibot_ee17_v1`（证据等级 negligible） |

## 11. 90 天路线（U19 更新）

- **W1–2**：规则/合规邮件确认（+会话三维记忆、+官方技能原语种子）；N=1 探针（head 立体对确认 + EE 执行语义 + 夹爪分辨率 + 带宽实测）；**uni_calib 标定会话**（4 内参 + 头立体外参 + eye-to-hand）；VGGT 离线管道搭建（先 20% episodes）；Isaac Lab 跑通 PickPlace-G129-Dex1；CSE 公式维持预注册。
- **W3–4**：学生几何头蒸馏 v1（仿真 GT → 官方伪 3D）；E44 仿真门；会话记忆 + 平面/实例/占用/距离场（异步线程）；PCSI×几何融合 v1；E40 首轮（U18 顺延）。
- **W5–6**：L2 星座配准 + 卡片 v2（C_proto）；L1 先验聚合 v1（5 个高频类）+ trimmed ICP；E45 仿真门；E41 双模式对照并锁定主模式（P4）。
- **W7–8**：E44/E45 真机小样本（N=3）；E46 消融核心格；抓后锚定 × L1 滑移幅度联调；E42 抓后锚定门。
- **W9–10**：全链路联调（I29–I32 + 3D）+ E43 重放 + N=3/8 压测（带宽、p99 复核）。
- **W11–12**：五轴回归门 + canary 演练；CSE 配置族加 3D 开关；保守配置（M3）进不计分调试。
- **W13+**：计分提交用 CSE 下界规则选择配置；真实榜单发布后重校准配置族与竞品矩阵（竞品"在线几何状态"列预计全空）。

## 12. 本轮最值得押注

**I37 TRIREG（踩在 I36 S3M 上）**：三级配准把官方新送的 uni_calib、head 立体对、Isaac Lab 仿真、VGGT 系教师拧成一个把"4 路无深度的 RGB"变成"带不确定性的几何测量"的算子——同时修正 U18 的三个假设组件（信念、原型迁移、可行门世界），并把 PCSI 从单证词升级为双证词；零接口改动、零人工标注、先仿真后真机、整体可插拔退回 U18——是当前证据下单模型约束里信息增量最大、且最难被"数据规模派"对手复制的一层。
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 想法区 · U19（灵感词：点云配准 / 末端位姿 / 三维感知）

> 本轮不是推倒重来。状态文件实际处于 U18（PCSI 本体真相源 + EERCL 信念控制 + CSE 竞赛决策），因此按 **U18→U19** 迭代。U18 回答了"无力觉接口上接触真相从哪来（I33）、信念如何变成可执行 EE 指令（I34）、真机预算怎么决策（I35）"；U19 攻击 U18 遗留的三个**未被测量支撑的假设**：I31 的位姿信念仍主要靠视觉与类别先验（没有几何测量源）；I34 的 IK 可行门与搜索原型跑在一个**手设的**胶囊世界里；I30 的"布局相对原型"缺一个从旧布局到新布局的几何变换算子。三个灵感词正好构成一条因果链：**官方只给 4 路无深度的 RGB——三维只能自建（三维感知，I36）→ 自建的三维要变成可执行信息，唯一可靠的算子是配准（点云配准，I37：世界级/星座级/物体级三级栈）→ 配准输出的全部落点都是末端位姿：物体位姿信念的测量更新与 EE 目标的三源合成（末端位姿，I34 v2 × I31）→ 几何再反哺 PCSI 作第二证词（接触邻近性、6D 滑移幅度）→ CSE 竞赛决策层不变，只把新门纳入回归清单。**

---

## 0. 检索结论与事实底座更新

检索日期：**2026-12-13**（全部来源本轮亲测）。赛事身份仍确认为 **Unitree UniBot 世界挑战赛 / UniBot-V1 Challenge**，无歧义。沿用 U18 的 S01–S36 编号，本轮新增 S37–S44，详表见产物区 §10。

### 0.1 直接改写设计的四个新核实

1. **官方相机布局与立体结构确认 [S07R2][S38]**。观测 4 路相机 = `cam_left_high` / `cam_right_high`（固定高位一对；数据集侧键名为 `head_stereo_left/right`，强烈提示**头部位立体对**——推断，待 N=1 探针确认）+ `cam_left_wrist` / `cam_right_wrist`（随臂运动），全部 480×640@30fps。数据集 G1_Dex1_HangCup 为 LeRobot v3.0：1043 episodes / 194,564 frames / 单任务 / fps=30 / AV1。**固定立体基线 + 官方标定工具（见 2）意味着"自建三维"不是从零做多视图 SLAM，而是有标定先验的双目+多视重建**——三维感知路线的可行性从"中"上调为"高"。
2. **官方 UNICALIB v0.2.1（2026-11-27）[S37]**。官方相机标定工作台（浏览器引导、自动验收判定、一键写回机器人）：内参覆盖左/右腕 + 头左/头右；**外参支持头立体对**；手眼标定支持 eye-in-hand（腕相机，板固定）与 **eye-to-hand（头相机，双手持板）**，G1 明确在支持列表；相机模型 Pinhole（k1–k3+p1/p2）与 Fisheye KB4；ChArUco/棋盘板 PDF 直接生成；结果文件带 `reference_link` 声明参考连杆。**U18 的 R93（跨评测单元外参漂移）从"自研标定"降级为"官方工具 + 每 episode 平面自检"**。
3. **官方 Isaac Lab 仿真平台 [S40]**。`unitree_sim_isaaclab`（2026-12-10 推送）：多任务仿真（数据采集/回放/生成/模型验证），DDS 与真机同构；任务命名 `Isaac-<Scene>-<Robot>-<EndEffector>[-Table|-Column]-Joint`，示例含 `Isaac-PickPlace-Cylinder-G129-Dex1-Joint`，场景覆盖 home/supermarket/factory；G1 29-DoF + Dex1 组合在列；**`doc/camera_calibration.md` 明确与 uni_calib 联动（真机相机标定 + 标定文件格式与回退规则）**，且仿真侧有相机与图像服务端口。仿真里有 GT 深度/位姿——E44/E45 可以先在仿真打门再花真机 slot。
4. **官方技能库 RobotSkills（2026-12-12 活跃，Apache-2.0，18 技能）[S39]**。SKILL.md + 代码工具，宣称"无数据采集、无模型训练"即可驱动 G1-D 等整理桌面/画画/下棋。它证明官方为**代码化技能先验**背书——I30/I32 的检索原型多了一个合规叙事更强的种子来源（官方抓放原语 → 布局相对 EE 原型种子，仍经同一 MBTO 管线裁决），同时给 R83 合规确认清单再加两行（会话三维记忆、官方技能原语作种子）。

### 0.2 复核结论（相对 U18 的状态变化）

- 榜单页仍 **Coming Soon** [S03R2]；`leaderboard_data.json` 仍返回 SPA HTML [S04R2]。占位数字维持作废，"榜首 <30%"继续不进决策依据。
- `unibot_submission` 无新提交（最新 2026-08-21 v2）[S06R2]；`unifolm-wla` 无新提交（最新 2026-09-29 LoRA 支持）[S32R2]。
- HF org 数据集持续增长：`G1_WBT_SMPL_Inspire_*` 全身系列 2026-12-11/12 连续更新 [S31R2]——官方非计分数据面继续扩大，I6 的 co-training 候选池变厚。
- 竞品静态：LingBot-VLA v2 最后提交仍为 2026-09-22（Distributed Muon）[S34R2]；robyk01/unibot 最后提交 2026-09-24（差分 IK/阻尼最小二乘理论）[S33R2]。GitHub 搜 "unibot" 无新相关参赛仓 [S43]；HF 模型搜索仅 LingBot 的 unibot-lora 权重 [S24] 与一个**空占位模型** `guomeng0820/unibot_ee17_v1`（2026-08-05，无权重无卡，证据等级 negligible）[S44]——EE 模式仍是无人公开回答的问题，E41 的信息价值不变。
- 文献：VGGT（CVPR 2025，arXiv 2503.11651）核实——VGGT-1B-Commercial checkpoint 自 2025-07 起商用许可，**2026-05-18 发布后继 VGGT-Omega**（显存修复后同预算多 2–3 倍帧；许可未逐项核实前不作为首选）[S41]；NOCS（CVPR 2019，arXiv 1901.02970）核实——类别级 6D 位姿、无 CAD、canonical space 表示，正是 I37-L1 的先验艺术 [S42]；DUSt3R 系（含多视 MUSt3R）存在但许可未逐项核实，仅作代码参考、不作权重首选 [S41 附注]。

## 1. 头部瓶颈的改写（续 U18 编号体系）

| 瓶颈 | 证据与机制 | 本轮攻击点 |
|---|---|---|
| ㉟ 视觉被压扁成 2D 外观特征，几何信息在管线中丢失 | 观测只有 4×RGB 无深度 [S07R2]；公开方案把 RGB 当外观特征（LingBot 的深度只是预训练线索 [S34]）；五轴中 4 轴（干扰物/背景/未见物品/人为干扰）攻击外观，而工作台几何/物体形状/布局低频结构跨轴稳定 | **I36** 自建三维 + 会话记忆：几何是类别无关的（未见物品=体素，不需要分类；背景只影响重建质量，不改变语义） |
| ㊱ 检索原型的空间迁移缺一个几何算子 | U18 把 a_proto 存成"布局相对"EE 序列，但"布局相对 → 当前布局"需要 T_layout；无人做 scene-level alignment | **I37-L2** 星座配准：语义锚点集合上的闭式 Kabsch（SE(2)+yaw），<5ms，残差门控 |
| ㊲ 抓后锚定与 PCSI 缺第二证词 | U18 滑移=开度/姿态阈值（有事件、无幅度、无方向）；接触只有运动学证据（R88 的 P/R 风险源头） | **I37-L1** 物体配准给出 6D 滑移幅度与方向；**I33×几何**邻近性交叉验证把接触误报压下去 |
| ㊳ IK 可行门的世界是假设的 | U18 capsule world 是手设的盒/胶囊；干扰物一变即失真（Distractor 轴的隐性税） | **I36** 重建占用/胶囊替换假设世界；MBTO 与搜索原型在真实几何上规划 |

## 2. 三个灵感词的映射

### 2.1 「三维感知」→ I36 S3M：RGB→3D 重建与会话三维记忆

四个特性决定"自建三维"成立：(a) **有标定先验**——uni_calib 官方工具给内参与头立体外参 [S37]，不是盲标定；(b) **有教师**——VGGT 系前馈重建 <1s/场景、商用许可 checkpoint 已核实 [S41]，可在 33k 官方 episodes 上离线产伪标签，零人工标注；(c) **有仿真**——Isaac Lab 的 GT 深度可以先仿真后真机 [S40]；(d) **几何类别无关**——未见物品只是体素，直接攻击 Unseen 轴；桌面几何对 Background/Distractor 轴稳定。I36 = 学生几何头（共享冻结 VLA 主干 + ~20M 解码器，蒸馏）+ 关键帧异步会话记忆（体素哈希 + 桌面平面 + 实例提议 + 占用/距离场）+ 自洽分数门（φ_3D_1）+ 三级降级链（全量 → 头立体对 → 单目+平面先验 → 2D-only）。会话记忆 session 私有、每 episode 重置、只由当前 episode 观测派生——与 session history 同一合规类。

### 2.2 「点云配准」→ I37 TRIREG：世界-星座-物体三级配准栈

配准是"把三维变成信息"的唯一可靠算子，三级的输出各有明确消费者：
- **L3 世界级**（每 session 一次 + 每关键帧自检）：uni_calib 标定文件给 T_cam→base 与协方差 [S37]；每 episode 用桌面平面拟合 + 重投影残差做自检；输出规范世界系 W（z 轴=平面法向，原点=桌面中心）。消费者：一切 SE(3) 信念的坐标系一致性、仿真-真机几何同构。
- **L2 星座级**（每次检索 / 布局变化时）：桌面语义锚点集合（2D 检测框经会话地图抬升到平面）↔ 卡片存储的 C_proto，标签一致性匹配 + 闭式 Kabsch（SE(2)+yaw，z 由平面固定），残差门控（φ_REG_1）。输出 T_layout，warp a_proto 的 EE 轨迹与信念先验。消费者：I30 检索原型的跨布局执行（Position/Distractor 轴）。
- **L1 物体级**（每次实例刷新）：类别 canonical 形状先验（NOCS 式 [S42]，由官方抓取帧自监督聚合，零标注、零 CAD）↔ 当前实例部分点云，FPFH+RANSAC 粗配准 + trimmed ICP 精配准，对称类做边缘化（圆柱/瓶类 yaw-free），输出 T_obj + Σ_obj。消费者：I31 连续信念测量（抓前也可更新，U18 只在抓时锚定）、滑移 6D 幅度（r_t = logmap(T̂_obj^kin⁻¹·T̂_obj^reg)）、PCSI 接触几何证词。

### 2.3 「末端位姿」→ I34 v2：配准化目标三源合成

EE 目标位姿从"信念单一来源"升级为三源合成：`T_target = T_belief ⊕ Δ_proto∘T_layout ⊕ Δ_search(±2σ_p)`——信念由 L1 配准持续锐化（协方差收缩），原型经 L2 合法迁移，搜索半径由配准后的 Σ 生成。步长调制从"接触分驱动"升级为"接触分 + Σ 驱动"（Σ 大则保守）。IK 可行门的世界从手设胶囊换成 I36 重建占用（机器人自身仍用 FK 投影胶囊作自遮挡掩码——假设世界只剩这一小块，其余全部来自观测）。E41（joint vs ee 双模式裁决）照旧，本轮不预设结论。

## 3. 如何嵌回 U18（接线清单，不是另起炉灶）

- **I33 PCSI** ← 几何交叉验证：接触事件需几何邻近证据（EE 指尖距实例表面 < ε，从会话地图查询）；滑移从二值事件升级为 6D 幅度+方向（恢复动作可按幅度修正重抓目标）；扰动检测不变（纯运动学，最快）。
- **I31 SP6B** ← L1 配准作为连续测量源进入乘积后验（抓前也更新）；抓后本体锚定保留（σ_g 由几何重标定）；对称模糊用边缘协方差显式表达；CAD 路径退役（P5）。
- **I34 EERCL** ← 目标三源合成 + Σ 驱动步长 + 真实占用可行门。
- **I30 SERA** ← 卡片 v2 新增 C_proto 星座与（可选）canonical 形状签名；EE 原型迁移走 T_layout；检索查询向量加入几何描述子。
- **I32 RPP / I25 MBTO** ← Q_geom 种子与碰撞检查改用重建占用/距离场；搜索原型半径 = 配准后 ±2σ_p。
- **I9 反射** ← 反射触发条件可选 AND 几何证词（降 PCSI 误报打断正常执行的风险）。
- **I15 推理服务** ← 关键帧融合走异步线程（≤80ms @0.5–1Hz），主环只读快照；新增预算行（学生深度 ≤15ms、L2 ≤5ms、L1 ≤10ms、查询 ≤1ms）；总 p99 ≤150ms 不变。
- **I16/I18 契约** ← 28→31 条（φ_3D_1/2、φ_REG_1）。
- **I6 数据配方** ← +VGGT 伪 3D 标签（离线一次）+Isaac Lab 仿真 GT+类别形状自监督先验+uni_calib 标定先验；LoRA 后训练默认不变 [S32]。
- **I29 CFFA** ← 失败原子新增几何标签（重建质量差/配准失败/遮挡导致），失败图谱分层。
- **I35 CSE** ← 公式不变；E44–E46 纳入回归门清单；3D 开关进入配置族（M0 纯基线 / M3 保守项不变）。

## 4. 数据与训练策略

- **伪 3D 蒸馏**：VGGT-1B-Commercial 离线跑 32 个计分子集（1/4 帧子采样 ≈4.5M 多视重建；8×A100 约 2–4 天——估计值，W1 实测后修正），产出逐视角深度/点图伪标签与跨单元标定分布统计；先 20% episodes 试点。
- **仿真 GT**：Isaac Lab PickPlace-G129-Dex1 + home 场景 → 学生预训练 + sim-real 深度残差分布量化（域差显式化）。
- **类别形状先验**：PCSI 持物事件 → 抓取变换锚定 → 逐类聚合 canonical 占用（NOCS 式 [S42]），零人工标注、零 CAD。
- **标定先验**：uni_calib 一次标定会话（4 内参 + 头立体外参 + eye-to-hand）+ 协方差记录；每 episode 平面自检兜跨单元漂移。
- **切分协议完全继承 U17 §4.2**（scene/object/background/human 分组防泄漏）；伪 3D 与形状先验同样受 split 白名单约束。

## 5. 接口工程

- **零接口改动**：不新增 metadata、不改 action shape；obs_delta_indices 维持 U18 的本体历史堆叠最小集合；图像 4 路 480×640@30fps 的带宽（约 3.7MB/call）在 W1 探针实测，必要时用官方 `image_resize` 声明（如 240×320）压缩。
- **异步关键帧线程**：get_action 主环 p99 ≤150ms 不变；关键帧融合在后台线程更新会话地图快照，主环原子读取；融合超时则用陈旧地图 + 自洽降级标志。
- **uni_calib 使用**：调试时段（N=1）跑标定会话 → 标定文件同时服务真机 L3 与 Isaac Lab（官方文档明示两者共用标定文件格式 [S40]）。
- **合规**：会话三维记忆 = session 私有派生态（与 history/信念同类）；官方技能原语只作 MBTO 候选种子（同一规划管线、无可学习低层包装）；R83 书面确认清单 +2 行。

## 6. 本轮实验原则（在 U18 八条之上追加两条）

9. **几何证据融合纪律**：3D 输出永远是多证词之一（乘性融合 + 自洽门 φ_3D_1），任何消费 3D 的组件必须有 2D/运动学降级路径；所有新门先仿真后真机（Isaac Lab replay 打门，再花真机 slot）。
10. **配准误差预算纪律**：每个消费配准输出的组件必须预先声明可容忍误差（Place 目标 ≤2cm、搜索半径 ≥2σ、恢复重抓 ≤1cm），E45 按预算验收，不追求无阈值"越准越好"。

## 7. 本轮最大风险

**R92：评测单元上重建/标定失效。** 透明/反光物体在点云中缺失或畸变；强遮挡下实例部分点云过薄；跨评测单元外参漂移使 L3 先验失准。缓解链：uni_calib 先验 + 每 episode 平面自检 + φ_3D_1 自洽门（不达标自动降级）+ 乘性证据融合（3D 缺席时运动学兜底）+ L2/L1 各自的 abstain 路径。**若 E44 不通过：I37-L1 退回 U18 抓后本体锚定，L2 退回绝对坐标原型，I36 退回单目深度+平面先验——整个 U19 增量可整体摘除而不伤 U18 主线**（这是本轮设计的第一原则：几何层是可插拔的证据层，不是主干的依赖）。

次级风险：R93 带宽/延迟超预算（4 路图 + 历史堆叠——image_resize 与最小集合 W1 前置实测）；R94 教师模型许可/算力（VGGT-1B-Commercial 已核实商用 [S41]；VGGT-Omega 许可未核实前不采用；退路 MUSt3R 系需先查许可）；R95 合规边界（会话三维记忆 + 官方技能原语种子——R83 清单追加两行，保留 M0 纯基线配置）。

## 8. 本轮最值得押注

**I37 TRIREG（踩在 I36 的肩上）**：三级配准把官方新送的 uni_calib、头立体对、Isaac Lab 仿真、VGGT 系教师拧成一个把"4 路无深度的 RGB"变成"带不确定性的几何测量"的算子——它同时修正 U18 的三个假设组件（信念、原型迁移、可行门世界），并把 PCSI 的接触/滑移从单证词升级为双证词；全部零接口改动、零人工标注、先仿真后真机，且整体可插拔退回 U18——是当前证据下单模型约束里信息增量最大的一层。
<!-- IDEA:END -->
