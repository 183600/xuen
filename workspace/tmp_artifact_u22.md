# 产物区 · PROGRESS-UNIBOT v22 · METRIC-CORPUS-CONSTRUCTION（深度相机锚定 + 数据集构建）

> 本轮主题：**深度相机（f₀ / 位姿流 / 可靠性） / 数据集构建（MGC + IRC + IGS）**
> 检索日期：2026-12-14　|　上轮：v21 · GEOM-CONTACT-VERIFICATION-STACK（I51–I56 / E62–E70）
> 性质标注：`[继承]` U21 已核验事实；`[推导]` 本轮命题；`[假设]` 待 E71–E75 验证；`[禁止]` 明确不采用的说法。

---

## 0. 总体方案与与 U21 的取舍

### 0.1 一句话方案

**不新增网络，先把已有 169.3h / 18.28M 帧成功演示，构建成两份可复用语料：MGC（用深度相机标称内参 f₀ + 自运动估出的有效基线 B̂ + 位姿外参链，把无标定 rectified stereo 变成米制几何语料，并用多视角融合残差同时产出「深度可靠度」与「物体被移动」两种标签）；IRC（从长轨迹挖自然重试 + 可控合成撤销，只监督验证算子）。再用单调次模信息增益做预算化选帧。U21 的 I51/I52/I53 保持不变，但教师标签、σ_geo 监督、V 的负样本全部改由 MGC/IRC 供给。**

### 0.2 系统架构（离线数据集构建 → 在线策略消费）

```
┌──────────────────────── 离线：数据集构建（本轮交付物）────────────────────────┐
│                                                                              │
│  rectified stereo ─┐                                                         │
│  state_d435(t) ────┼─▶ [I57 DAC] 自运动-视差一致性 ──▶ B̂ ; f₀ 先验 ──▶ C_d    │
│  state_torso/ee ───┘        外参链 base←torso←d435 , 残差 ε_cal               │
│                              │                                               │
│                              ▼                                               │
│  keyframes/contact-window ─▶ [I58 TMF] 准静态 TSDF 融合 ──▶ S,n,e            │
│        (gripper/EE 触发)          ├─▶ 点云 P_t / 法线 N_t / 轴向 U_t          │
│                                   ├─▶ 可靠度标签 y_p,r_p ──▶ σ_geo 监督        │
│                                   └─▶ 融合残差 ──▶ 「物体被移动」信号          │
│                              │                                               │
│  episodes (成功轨迹) ──────▶ [I59 IRC] 自然重试挖掘 / 可控合成撤销 ──▶ V 语料  │
│                              │                                               │
│  all candidate windows ────▶ [I60 IGS] 次模信息增益选帧 ──▶ 预算内子集        │
└──────────────────────────────┼───────────────────────────────────────────────┘
                               ▼
        ┌──────────── 在线：复用 U21 的策略闭环（不改接口）────────────┐
        │ 几何学生 fθ ← MGC 的学生标签 g_t,σ_geo 监督                    │
        │ 验证算子 V  ← IRC 正负样本 + MGC 融合残差                       │
        │ 恢复技能库 / 自适应块长 / N 端口服务 ← 同 U21 I54/I55          │
        └──────────────────────────────────────────────────────────────┘
```

### 0.3 与 U21 的继承 / 改写 / 修剪

| U21 资产 | 本轮处置 | 理由 |
|---|---|---|
| I51 Geo-Teacher→Geo-Student | **保留，换教师来源** | 教师标签不再默认「理想 stereo」，而由 I57 度量规范 + I58 融合残差给出，直接吸收 U21 最大风险 R104 |
| I52 接触相与对准残差 | **保留，补监督源** | IRC 提供接触相/撤销相的时间锚点，降低相标注噪声 |
| I53 信用感知重入 | **保留，补负样本与检测器** | 命题 2 的融合残差给出无监督 `undone` 信号；IRC 提供 `V` 的正负样本 |
| I54 恢复技能库 | 保留（不新增） | 本轮不碰算力大头 |
| I55 时延合规 | 保留（不新增） | 数据集构建离线，不影响在线 L |
| I56 竞品矩阵 | 保留（不新增抓取） | 本轮不追新 |
| 「教师几何在反光/细长物体上失效」 | **从风险升级为数据设计对象** | 不再修物理不可测像素，改为「可靠性数据集 + 主动拒绝/扫视」 |
| 「立体基线需自行标定」 | **由 I57 具体化并给出可辨识性边界** | 命题 1 明确：B 可辨识，f 需 f₀ |

---

## 1. I57 Depth-Camera-Anchored Calibration（DAC）★ 新增（「深度相机」落点）

### 1.1 动机（直觉 + 事实）

U21 已确认：数据集**无深度图像、无标定文件**，但每帧有 `state_d435(6)` 位姿 `[继承 S11]`。直觉是：相机在场景里「走」过的距离是以米计的，把这段运动和同一静止点的双目视差对齐，就能反推有效基线。D435 作为量产深度相机，其**标称内参/基线**给出焦距的量级先验 f₀ `[假设 H-nom]`。于是「度量规范」可拆为：**可辨识的 B̂（自运动）+ 需先验的 f₀（传感器）+ 外参链（位姿流）**。

**必须诚实**：自运动**不能**单独解出绝对深度（命题 1）。所以 I57 的成立依赖两个可证伪假设：H-rig（同一刚性相机组）与 H-nom（标称内参可作 f₀）。E71 就是为证伪它们而设。

### 1.2 形式化（与想法区定义 1/2 对齐）

对数据集 d，构建标定数据集
$$\mathcal C_d=\{(d_k,\Delta u_k,t_k)\}_{k=1}^{N_c},\qquad B_k=t_k\,d_k/\Delta u_k,$$
其中 `t_k=||t_rel,k||`（米，来自 `state_d435`），`Δu_k` 为去旋转后极线方向平移流。稳健估计
$$\hat B_d=\operatorname{HuberMedian}_k(B_k),\qquad f_d=f_0\ (\text{生成先验}),\qquad Z=f_d\hat B_d/d.$$
外参链 `T_{base←d435}` 与 `T_{base←torso}`、`T_{base←ee}` 联合最小化重投影残差 `ε_cal`，并输出每数据集的标定置信区间。

### 1.3 与现有方案的差异

- MolmoAct2 用 depth-token `[继承 S12]`，但未涉及「无标定数据集的度量规范估计」；本点是**数据侧标定**，不是模型侧推理。
- 公开 fork 未见利用 `state_d435` 做标定（U21 S17–S20）。
- 差异核心：**把「缺标定文件」从阻塞项转成「用位姿流 + 传感器先验显式估计」的可证伪程序**，并明确其可辨识边界。

### 1.4 落地步骤

1. 选 `plug_in_ethernet`、`unlock`、`stack_cups`、`sort_fruit` 各抽 50 episodes；解 AV1 + parquet。
2. 校验 H-rig：比较 `state_d435` 增量平移与 stereo 独立估计的运动方向是否一致（方向一致性 > 阈值则 H-rig 成立）。
3. 拟合 `B̂_d`：按纹理/动态掩膜过滤，Huber 中位数，报告 bootstrap 置信区间。
4. 用已知尺寸物（杯径、网口宽）做**独立尺度复核**：`f_d` 若偏差 >5%，则改用已知尺寸物锚定 f，而非标称 f₀。
5. 输出 `calib.parquet`。

### 1.5 风险

H-rig/H-nom 不成立 → 退化为尺度未知的相对几何（见 §11 R201/R202）；同步错位 → `Δu` 污染（R203）。

---

## 2. I58 Temporal Multi-View Fusion + Reliability（TMF-R）★ 新增（「数据集构建」落点 A）

### 2.1 动机（直觉）

单帧 stereo 在反光/细长/透明表面必然失效（U21 R104，最低分任务恰是这些 `[继承 S4]`）。硬修无解。但把**相机移动带来的多视角**用起来：同一表面从多个视角被看到，能补洞、降噪；而**始终不能融合**的区域，就是物理不可测区——这正是我们要教学生「闭嘴」的地方。更进一步，同一套残差还能区分「表面不可测」与「物体被移走了」（命题 2）。

### 2.2 形式化（与定义 3/4/5 对齐）

准静态窗 `W_t=[t−w,t+w]`（`w` 由末端速度/Gripper 事件切分，非固定）内按已知位姿融 TSDF。对体素 `v`：`S(v)` 截断符号距离、`n(v)` 融合视角数、`e(v)` 跨视角方差。
- `stable(v)=1[n≥n_min ∧ e≤e_max]`。
- 可靠度标签 `y_p=1[|Z_p−Z_p^{ref}|>τ_d]`（`Z^{ref}` 为融合后验），回归目标 `r_p = σ(−(α e_p + β/d_p + γ))`（单调，可校准）。
- 学生监督改为：`L = L_pose + L_normal + λ_r·BCE(σ_geo, r_p)`，其中 `L_pose/L_normal` 只在 `stable` 点计算（避免用坏标签教坏学生）。

### 2.3 命题 2 的落地：融合残差作为「撤销检测器」

对同一 base 系区域，若 `t` 之前 `stable` 且 `n` 足够，之后 `S` 发生**空间连通、低频、与夹爪开合/人进入画面相关**的突变，则标记 `move-event`。区分反光失效（物体系稳定、随视角重现）与真实移动（世界系持续偏移）用两步：
1. 世界系残差 `ΔS_world` 持续 → 移动；
2. 物体系残差 `ΔS_obj` 持续、世界系不持续 → 反光/不可测。

该检测器的输出直接作为 U21 I53 验证算子 `V` 的 `undone` 候选（高精度优先，`unknown` 兜底，符合 U21 的「未决不判 undone」原则）。

### 2.4 资源与预算

- 全量 18.28M 帧不现实：关键帧 2Hz + 接触窗 30Hz；按 U21 episode 6.2–37.6s `[继承]`，接触窗占比经验估计 10–25%。
- **只存标签、不存稠密深度**：`g_t`（低维）+ 关键帧点云；避免 11TB 级像素库。
- 融合在离线 GPU 批量做，在线零开销。

### 2.5 风险

动态场景误判（R204）；准静态窗切分错误（R205）；标签噪声进入 `L_pose`（用 `stable` 掩膜缓解）。

---

## 3. I59 Intervention-Replay Corpus（IRC）★ 新增（「数据集构建」落点 B）

### 3.1 动机

U21 I53 依赖验证算子 `V`，但 `V` 的训练数据不存在：演示几乎全成功。而 U21 I53 自己统计「30/32 任务有人为干扰」`[继承]`。与其等评测，不如从长轨迹里**挖**：失败抓取后重新接近、松手后重新对准，都是天然的「撤销→重做」。若不足，再**可控合成**——但严格限定用途。

### 3.2 形式化（与定义 6 对齐）

事件 `e=(episode, s_i, t_done, t_undo, type, source)`。
- **自然重试挖掘**：检测「gripper 开 → 无进展 → 再次接近」的三元组；用 MGC 物体位姿回到 `s_i` 前状态判定 `t_undo`。
- **可控合成**：在 `t_done` 后，用 MGC 点云把目标物体按 `ΔT` 重投影到 `s_i` 前位姿（图像级 warp + 遮挡修复），生成 `source=synthetic-splice` 负样本。
- **用途约束（命题 4）**：`V` 与变化检测器训练用；**策略模仿禁用**（合成分布 `Q` 与真实 `P` 的 `TV≥δ`）。

### 3.3 与现有方案的差异

公开 fork 的鲁棒性止于图像增广（U21 S18 `[继承]`）；IRC 是**任务状态级**的撤销语料，且明确区分自然/合成、明确禁止策略模仿——这是方法学上的差异化。

### 3.4 落地步骤

1. 在 6 个状态反转任务 + 4 个位移扰动任务上跑自然重试挖掘；统计可用事件数（若 < 阈值则扩大 episode 池）。
2. 人工抽检 200 个事件，估计标签精度。
3. 合成管线：点云重投影 + 遮挡修复；只保留「状态语义明确」的样本。
4. 训练 `V`（二/三分类 held/undone/unknown），报告 `π_v`、误触发率、AUROC。

### 3.5 风险

自然事件稀少（R206）；合成违和导致 `V` 过拟合 `Q`（用自然样本校准 + 只在 high-confidence 用合成）；标签精度依赖人工抽检。

---

## 4. I60 Information-Gain Subsampling（IGS）★ 新增（「数据集构建」落点 C）

### 4.1 动机

18.28M 帧、169.3h 的 AV1 全解码成本会先于研究本身压垮工期。不是「数据越多越好」，而是「单位算力信息增益最大」。

### 4.2 形式化（与定义 7 对齐）

对候选窗 `w`：
$$U(w)=\text{parallax}(w)\cdot\text{texture}(w)\cdot\text{cov}(w)/\text{cost}(w).$$
`cov(S)` 为对单元集 `C = {困难任务}×{反光/细长/透明材质}×{接触相}` 的覆盖，单调次模 ⇒ 贪心 `1−1/e`（命题 3）。按任务分层设配额，保证 6 个最低分任务与 6 类撤销任务的最低覆盖。

### 4.3 落地步骤

1. 预扫（低分辨率/低帧率）估计 parallax、texture、cost。
2. 材质分类：用融合残差 `e` 的分布 + 语义标签，聚出「困难材质」单元。
3. 逐单元贪心选帧至预算 B。
4. 与随机采样在 E78 上对比下游 E63/E67。

### 4.4 风险

效用函数选偏 → 覆盖不均（用分层配额约束）；预扫本身有成本（用 1/10 分辨率）。

---

## 5. 数据集 Schema 与规模预算

### 5.1 目录 / 表结构

```
mgc-v1/
  calib.parquet        # dataset, f_d, B_hat, B_ci, extrinsics(7), eps_cal, n_corr, h_rig_ok
  frames.parquet       # ep_id, frame_id, t, T_base_cam(7), contact_phase, keyframe
  targets_{task}.parquet  # ep_id, t, g_t(9: dT 6 + n 3? ), sigma_geo, rho_align  [低维学生标签]
  points_keyframe/{task}/{ep}/{t}.npz  # P_t, N_t, U_t, r_t (仅关键帧)
  reliability/{task}.parquet           # 超像素级 r_p, y_p, material_class
  move_events.parquet  # ep_id, t, region_id, delta_s, kind{specular,moved}
irc-v1/
  events.parquet       # ep_id, s_i, t_done, t_undo, type, source, confidence
  verifier_splits.json # 按 episode + 物体实例双重分组
splits.json            # train/val/test by episode AND object instance
meta.json              # hf revision, seeds, versions, license
```

### 5.2 规模预算（估算，E 阶段校准）

| 项 | 估算 | 说明 |
|---|---|---|
| 关键帧数（2Hz 全局 + 接触窗 30Hz） | ~0.6–1.2M | 169h×2Hz≈1.22M，接触窗另计；截断后约此量级 |
| 学生标签 `targets` | 18.28M × ~100B ≈ 2GB | 低维，可全量存 |
| 关键帧点云 | 1M × ~50–200KB ≈ 50–200GB | 可按任务分层再降 |
| 可靠度表 | 超像素级，约 10–30GB | 只存统计 |
| 存储目标 | **≤ 300GB** | 远小于像素库 11TB 量级 |
| 解码预算 | 全量 AV1 169h；实际只解关键帧+窗口 | 关键帧解码量 ≈ 全量的 5–15% |

---

## 6. 伪代码

### 6.1 I57 标定

```python
def calibrate(episodes, f0, b0):
    samples = []
    for ep in sample(episodes, N_ep):
        for t in range(1, len(ep)-1):
            R, tr = relative_pose(ep.state_d435[t-1], ep.state_d435[t])   # metres
            L = ep.stereo_left[t-1]; Rimg = ep.stereo_right[t-1]
            D = rectified_disparity(L, Rimg)                              # pixels
            flow = derotated_flow(ep.stereo_left, t-1, t, R)              # epipolar component
            for (u, du, d, valid) in valid_points(D, flow):
                if abs(du) < tau_du or d < tau_d:        # 视差/流太小的点信息量低
                    continue
                samples.append(norm(tr) * d / abs(du))    # B_k
    B_hat = huber_median(samples)
    B_ci  = bootstrap_ci(samples)
    h_rig = direction_consistency(episodes)               # 自运动方向 vs stereo 运动方向
    f_d   = f0
    # 独立尺度复核：已知尺寸物
    if scale_check(episodes, f_d, B_hat) > 0.05:
        f_d = solve_scale_from_known_objects(episodes, B_hat)
    return Calib(f=f_d, B=B_hat, B_ci=B_ci, h_rig=h_rig)
```

### 6.2 I58 融合 + 可靠度 + 移动检测

```python
def fuse_and_label(ep, calib):
    for W in quasi_static_windows(ep):        # 由 EE 速度 / gripper 事件切分
        tsdf = TSDF(voxel=3e-3)
        stats = {}                            # v -> (S_k, e_k, n)
        for t in W:
            Z = calib.f * calib.B / disparity(ep, t)
            P = unproject(Z, ep.T_base_cam[t])
            tsdf.integrate(P)
            update_cross_view_residual(stats, tsdf, t)
        for v in tsdf:
            n, e = stats[v]
            stable = (n >= n_min) and (e <= e_max)
            r = sigmoid(-(alpha*e + beta/max(Z[v], eps) + gamma))
            yield Label(v, S=tsdf[v], n=n, e=e, stable=stable, r=r, y=(e > tau_err))
        yield MoveEvents(detect_world_vs_object(tsdf, prev_tsdf=state.prev))
```

### 6.3 I59 IRC 挖掘

```python
def mine_interventions(episodes, V_thresh):
    events = []
    for ep in episodes:
        steps = scoring_steps(ep)             # 官方 scoring_points 语义
        for s_i in steps:
            for seg in retry_segments(ep, s_i):    # gripper open->no-progress->re-approach
                t_done = detect_completion(ep, s_i)
                t_undo = detect_state_revert(ep, s_i)     # MGC 物体位姿回到前状态
                if t_done and t_undo and t_undo > t_done:
                    events.append(Event(ep, s_i, t_done, t_undo,
                                        type=classify(ep, s_i), source="natural-retry"))
    # 若自然事件不足：可控合成，仅作 V 负样本
    if len(events) < MIN_EVENTS:
        events += synthesize_undo(episodes)   # point-cloud reprojection, source="synthetic-splice"
    return events
```

### 6.4 I60 选择

```python
def greedy_select(windows, units, budget):
    S, covered, cost = [], set(), 0
    while cost < budget:
        best, best_gain = None, -1
        for w in windows:
            if w in S: continue
            gain = utility(w) * len(new_units(w, units, covered)) / cost(w)
            if gain > best_gain: best, best_gain = w, gain
        if best is None: break
        S.append(best); covered |= units(best); cost += cost(best)
    return S
```

---

## 7. 正确性论证

**命题 1（可辨识性，复述并证明要点）**：由定义 2，`d=fB/Z`、`Δu=f||t||/Z`。两式相除消去 `f` 与 `Z`：`Δu/d=||t||/B`，故 `B=||t||d/Δu`，与 `f` 无关。而 `Z=fB/d` 中 `f` 不可由 `d,Δu,t` 消去——存在变换 `(f,B,Z)→(λf, B/λ, Z)` 保持所有观测量不变（因为 `fB` 仅在 `d=fB/Z` 中出现时……注意 `Δu=f||t||/Z` 也同时缩放），故绝对深度存在 1 参数规范自由度，需 `f₀` 固定。∎

**命题 2（残差二分）**：设表面在准静态窗内静止。若 `e(v)` 高，则要么深度观测与视角相关（镜面/折射/细线，`Z` 无一致值），要么世界系位置改变（`Z` 随视角一致变化）。前者在物体系坐标中残差稳定，后者在世界系中持续偏移；用坐标变换 `T_obj` 判别即可二分。∎（工程上仍需 E72 验证判别准确率。）

**命题 3（次模近似）**：`cov(S)=|∪_{w∈S} units(w)|` 为覆盖函数，单调次模；加权后仍次模；贪心满足 `1−1/e`。∎

**命题 4（IRC 用途边界）**：由 `TV(P,Q)≥δ` 与标准重要性加权界，策略在 `Q` 上训练无法保证在 `P` 上的风险；但判别式 `V` 的标签是状态语义 `held/undone/unknown`，在合成样本上若标签正确（由构造保证），其风险只依赖标签正确性与覆盖，不依赖 `Q` 匹配动作分布。故 IRC 可用于 `V`，不可用于策略。∎

**局限**：(a) 命题 1 的 `f₀` 误差线性进入深度；(b) 命题 2 的二分在「物体移动 + 同时反光」时可能混淆；(c) IRC 自然事件数量未知；(d) 全部为离线构建，在线收益需 E70 风格的端到端自建评测确认。

---

## 8. 复杂度

| 环节 | 复杂度 | 预算（目标） |
|---|---|---|
| I57 标定（每数据集） | `O(N_corr)` 稳健统计 | 50 eps × 4 任务，CPU 小时级 |
| I58 融合 | `O(Σ_W |W|·N_px)` + 体素哈希 | GPU，关键帧+接触窗，≤ 1–2 天 |
| I58 可靠度头训练 | 复用 U21 学生 backbone，多任务 | 单卡 A100/H100 1–2 天 |
| I59 挖掘 | `O(Σ_ep T_ep)` 几何谓词 | CPU 扫描 18.28M 帧索引，小时级 |
| I59 合成 | `O(N_events·HW)` warp | 仅在自然不足时启用 |
| I60 预扫+贪心 | `O(|windows|·|units|)` 近似 | 预扫 1/10 分辨率，小时级 |
| 在线增量 | **0**（纯离线语料） | 不改 U21 在线链路 |

---

## 9. 实验设计 E-U22

| 门 | 指标 | 阈值 / 判据 |
|---|---|---|
| E71 | H-rig：`state_d435` 增量方向 vs stereo 运动方向一致性；H-nom：已知尺寸物尺度复核 | 方向余弦 > 0.95；尺度偏差 < 5%，否则切「已知物锚定 f」分支 |
| E72 | I57 标定：`B̂` 的 bootstrap 置信区间宽度 + 重投影残差 `ε_cal` | 相对宽度 < 3%；`ε_cal` < 2 像素 |
| E73 | I58 深度完整度/可靠度：反光/细长/透明子集上的有效像素率与 AUROC | 有效像素率 ≥ 60%；`r_p` 预测深度误差 AUROC ≥ 0.85，ECE < 0.1 |
| E74 | 命题 2 二分：反光失效 vs 物体移动的判别准确率 | 准确率 ≥ 85%，误报移动 ≤ 10% |
| E75 | I59 IRC：自然事件可用数、人工抽检精度、`V` 的 `π_v` / 误触发 | 自然事件每任务 ≥ 20；精度 ≥ 90%；`π_v` ≥ 90%，误触发 ≤ 5% |
| E76 | 学生收益：MGC 标签 vs 单帧 stereo 标签，E63 相对位姿误差 | 中位 < 15mm，轴向夹角 < 6°（对齐 U21 E63） |
| E77 | 端到端：MGC+IRC 版 vs U21 版，自建评测 32 任务 avg_step_score | 提升 ≥ 5 个百分点（对齐 U21 E70）；同时报时延 |
| E78 | I60 选择 vs 随机采样（同预算）的 E76/E75 指标 | 选择版在同等预算下不劣 3 分，且困难材质覆盖更全 |
| E79 | 防泄漏：按 episode / 物体实例双重分组下指标不掉 | 掉幅 < 2 分（否则视为泄漏） |

**方法学要求（继承 U21）**：自建评测复现官方协议（观测/动作/token/N 端口/分步计分），同时报时延与动作统计；teaser 只作方向线索。

---

## 10. 规格契约（新增 4 条，继承 U21 其余）

| 编号 | 条件 | 说明 |
|---|---|---|
| φ_CALIB | `□(Z 用作度量监督 ⇒ h_rig ∧ scale_check_pass)` | 标定未通过不得输出米制标签 |
| φ_TRUSTDATA | `□(train_on(p) ⇒ stable(p) ∨ p∈reliability_set)` | 深度标签只在稳定点或显式可靠度监督下使用 |
| φ_REPLAY | `□(source=synthetic-splice ⇒ used_for=V ∨ used_for=detector)` | 合成撤销禁入策略模仿 |
| φ_LEAK | `□(split ⇒ episode_disjoint ∧ object_instance_disjoint)` | 双重防泄漏 |
| φ_COMPOSE / φ_TRUST / φ_FORGET / φ_OOD / φ_GEO / φ_VERIFY / φ_REENTRY / φ_LAT / φ_ISOLATE | 继承 U21 | 不变 |

---

## 11. 风险登记

| 风险 | 影响 | 概率 | 缓解 |
|---|---|---|---|
| R201 H-rig 不成立（d435 与头部 stereo 非同源） | 度量规范失效，MGC 退化 | 中 | E71 方向一致性先验；失败则退「相对几何 + 尺度不变残差 + 已知物锚定 f」 |
| R202 H-nom 偏差（标称 f 与真实差数%） | 深度线性偏置 | 中 | 已知尺寸物尺度复核（E71）；必要时用标准件锚定 |
| R203 立体/位姿半帧级不同步 | `Δu` 污染，`B̂` 有偏 | 中 | 时间戳对齐检验；只用低速段；Huber 中位数 |
| R204 动态场景误判为反光或反之 | `V` 误触发、可靠度标签脏 | 中-高 | 命题 2 二分 + 世界系/物体系双坐标判定；`unknown` 兜底 |
| R205 准静态窗切分错误 | 融合张冠李戴 | 中 | 用 gripper/EE 事件而非固定窗；窗口长度自适应 |
| R206 自然重试事件稀少 | IRC 覆盖不足 | 中 | 扩大 episode 池；合成仅补 `V` 负样本（φ_REPLAY） |
| R207 合成剪辑物理违和 | `V` 过拟合合成分布 | 中 | 仅作负样本；自然样本校准；人工抽检 |
| R208 存储/解码工期 | 构建先于研究崩 | 中 | 关键帧+接触窗+IGS；只存标签不存像素 |
| R209 度量规范随时间漂移 | 长轨迹深度不一致 | 低-中 | 每 episode 独立估 `B̂`；跨 episode 一致性检查 |
| R210 把「有 f₀」当成「已解绝对深度」 | 论文式自欺 | 中 | 命题 1 明确写入验收（E71 必需） |

---

## 12. 来源与检索日期

- 本轮**不新增网络抓取**；所有数据集/任务/榜单事实均沿用 U21 的 2026-12-14 实抓与核验结果，见 U21 §13 来源表 S1–S21（尤以 S10 HF collection、S11 数据集卡 `[继承]`、S12–S16 竞品 README 为准）。
- 本轮新增的仅是**推导与假设**（命题 1–4、H-rig/H-nom/H-retry），不冒充外部证据。
- 规则正文仍以 S7/S8（提交模板 README）为准；飞书 S21 仍待补 `[继承]`。

---

## 13. 最值得押注与最大风险

**最值得押注**：**I57 + I58 组合**——用深度相机的标称焦距做尺度先验、用 `state_d435` 位姿流估有效基线，把「无标定 stereo」变米制语料；再用多视角融合残差**同时**产出「反光失效」与「物体被移动」两种标签。它把 U21 最大风险（教师几何在反光/细长物体上失效）从「要修好的缺陷」改造成「要被数据集显式编码、并教会学生拒绝的状态」，且完全离线、不改在线接口与延迟。

**最大风险（一句话）**：整条路线押在「`state_d435` 与头部 rectified stereo 同属一个刚性相机组、且 D435 标称焦距可作 f₀」这两个未验证假设上——若 E71 的方向一致性与尺度复核不通过，命题 1 的度量规范缺口无法补上，MGC 只能退化为尺度未知的相对几何，本轮主押注随之降级为 I58 的可靠度/移动检测与 I59 的 IRC（这两项不依赖绝对尺度）。
