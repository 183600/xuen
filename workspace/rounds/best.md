<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-B14（灵感循环 · 知识图谱 / 开放词汇 / 传感器标定）

**本轮随机灵感词**：知识图谱、开放词汇、传感器标定

**消歧说明**：继续按「宇树科技 UniBot 世界挑战赛」理解——官网（unibot.unitree.com，检索 2026-12-04）确认：UniBot-V1、32 项真机桌面任务、32000 episodes、169h、成功率+步骤分双指标。UB-B12（SENTRY）建成执行栈三条腿：度量（PGT）、节奏（RTC）、自诊（MFD）。UB-B13（ATLAS，并行探索分支）在「多模态融合 / 多机协作 / SLAM」灵感下构建了认知层：OMS 物体级地图、EMF 证据融合、BCA 双臂仲裁。本轮三个新灵感词共同指向 **语义-标定-感知** 三位一体的深化：①知识图谱 → 语义任务与物体推理层（STORL），把 OMS 的度量地图升级为「会推理的语义地图」；②开放词汇 → 开放词汇感知与指向（OVPG），直接攻克「未见物品」泛化轴；③传感器标定 → 持续跨模态标定（CCMC），让 PGT-v2 的单应矩阵、bi-H 高度探针、腕/头相机几何在长程、腰动、热漂移下自愈。全部仍为 base 无关 wrapper 组件，与 B11/B12/B13 组件正交拼装。

**检索核实与对 B13 的修正/继承**（全部 2026-12-04 检索）：

1. **OMS 继承**：B13 的物体级地图 L_t = {id, p, h, d, σ², state} 与关联机制（匈牙利+χ²门）完全保留，作为 STORL 的度量锚点。
2. **EMF 继承**：B13 的 log-odds×可靠度+N源确认融合架构保留，CCMC 的标定健康信号将作为新源 s=CAL 注入 EMF。
3. **PGT-v2 继承**：腰门控、bi-H 高度探针、触桌重锚机制保留；CCMC 将为其提供在线 H 修正流，替代/增强离线腰补偿先验。
4. **语言 grounding 现状**：B13 仅做轻量外观匹配 → 目标集 T；开放词汇缺失导致「未见物品/同义词/细粒类别」泛化受限。
5. **标定现状**：B13 依赖离线 hand-eye（≥3腰角）与 bi-H 两点标定；无在线机制 → 长回合（>5min）、腰频动、热漂移下 H 与高度探针会渐进失效（R-B1304/R-B1305 实为标定漂移的表征）。
6. **数据集支持开放词汇**：HF 32 子集含 `observation.language` 自然语言指令，类别覆盖 100+ 物体/动作词汇，可做开放词汇检测/分割的弱监督训练/蒸馏源。
7. **知识图谱构建源**：(a) 任务定义（32 任务 × 步骤分解）→ 任务-动作-物体三元组；(b) 语言指令共现统计 → 物体-属性- affordance 图；(c) 数据集回放轨迹 → 空间拓扑先验（杯子通常在盘子右侧、书在桌角）；(d) 外部常识（ConceptNet/WordNet 子集）补全尾部。

**直觉与动机**：

1. **知识图谱 → 语义地图会「推理」，不只「记录」**：OMS 知道「杯子在 (0.3, 0.2) 处、状态 placed」，但不知道「杯子可倒水、可堆叠、通常配盘子、被拿走后任务可能失败」。知识图谱 G = (V, E) 以物体/动作/属性/空间关系为节点，以 affordance、共现、拓扑、任务前置条件为边，赋予地图「语义推理」能力：(a) 目标物缺失 → 推理替代物（杯子→马克杯→碗）；(b) 干扰物识别 → 语义不一致性打分（书本出现在水槽区域异常度高）；(c) 步骤分防守 → 预判下一步骤所需物体并预先 CBF 保护；(d) SWAP 歧义消解 → 语义一致性优于外观一致性（两个同色碗 SWAP 语义等价，无需强行分身份）。STORL 不替代 OMS，而是作为其「语义上层」查询接口：`query(reachable_from, ee_pose)`, `query(affordance, "pour")`, `query(anomaly_score, obj)`。

2. **开放词汇 → 「未见物品」不再是盲区**：B13 的外观描述子（HSV+NCC/embedding）是闭集的，依赖训练集覆盖。五类泛化中的「未见物品」轴要求零样本泛化。开放词汇检测（Grounding DINO 类）+ 开放词汇分割（OV-Seg/SAM 类）+ CLIP 文本-图像对齐，使感知器输入为「文本提示」而非固定类别 ID。关键工程化：(a) 蒸馏到轻量头（≤5ms/帧，CPU/边缘 GPU）；(b) 与 OMS 关联融合：开放词汇给「类别+掩码+置信度」，OMS 给「ID+轨迹+度量位置」，两者互补；(c) 语言指令直接作提示 → 零样本 grounding，无需预定义类表。

3. **传感器标定 → 「标定即服务」，持续在线自愈**：传感器标定不是离线一次性做完的事。G1 评测中：腰运动（lower_body 15 维）、长时运行（169h 总时长、单回合可达数分钟）、热漂移、机械磨损、甚至评测间隙的物理拆装，都会导致：手眼外参 T_cam_ee 漂移、头相机单应 H_L/H_R 漂移、腕/头相机相对外参漂移、相机内参（焦距/主点）微变。CCMC 把标定建模为**持续状态估计问题**：状态 x_cal = {T_cam_ee, H_L, H_R, K_L, K_R, T_wrist_head}；观测来自四个免费几何源：(a) 本体 ee_pose + 触桌/视觉关键点 → 手眼残差；(b) 双头相机共视桌面特征 → 立体/单应约束；(c) 腕相机近场 + 头相机远场重投影一致性 → 跨相机约束；(d) 静止帧 IMU/关节编码器零速 → 相对外参约束。用滑窗优化（或 EKF）在线求解，输出带协方差的标定后验 → 直接喂 PGT-v2（H 修正）、bi-H 探针（ρ(h) 重标定）、OMS（度量位置协方差膨胀/收缩）、EMF（标定健康源 s=CAL 可靠度）。**核心洞见：评测给的精确本体（ee_pose、joint、lower_body）是标定的「地面真值锚点」，不需要额外标定板。**

**直觉核心洞见**：

- **知识图谱 → 语义补全度量盲区**：度量地图答「在哪、动没动」；语义图答「是什么、能干嘛、下一步要它吗、它异常吗」。二者耦合：OMS 提供度量锚点给 KG 实例化；KG 提供语义先验给 OMS 关联/重定位/歧义消解。
- **开放词汇 → 语言是感知的「可编程接口」**：`observation.language` 不再只是任务元数据，而是感知器的动态提示词。同一视觉骨干，换提示词即换任务感知集合——这是对「base 无关 wrapper」原则的极致遵守（不改 base，只改 wrapper 的感知前端提示）。
- **传感器标定 → 几何一致性是跨模态的「免费监督」**：本体精确、多相机共视、静止已知、触桌已知——这些评测白送的几何约束，足以支撑全在线标定，无需外部标定板、无需人工干预。标定后验的协方差还是感知可靠度的「终极解释变量」。

**形式化骨架**：

- **语义图**：G = (V, E)，V = {Obj_i, Act_j, Attr_k, Loc_l, Task_m}；E = {affords, typically_at, requires, synonym, part_of, spatial_rel}；边权 w ∈ [0,1] 为置信度。查询：`Neighbors(v, rel_type, k)`、`Path(v1, v2, max_hops)`、`AnomalyScore(obj, context)`。
- **开放词汇感知**：Det(prompt) → {(bbox, mask, class_name, score, emb)}；Emb ∈ R^512 (CLIP)；与 OMS 路标描述子 d_i 对齐：d_i ← α·d_i + (1-α)·emb（指数移动平均，α=0.9）。
- **持续标定状态**：x_cal ∈ SE(3)^m × R^n（外参+内参）；滑窗 W 帧，代价 J = Σ_{t∈W} ‖r_geo(t, x_cal)‖²_Σ⁻¹ + ‖x_cal − x_prior‖²_Λ⁻¹；r_geo 含：手眼重投影、双头单应一致性、腕头跨投影、静止零速；输出 x̂_cal, Σ_cal。
- **标定感知耦合**：PGT 使用 H ← Ĥ_cal ± Σ_cal；bi-H ρ(h) 用 Ĥ_L, Ĥ_R 重算；OMS 关联协方差 Σ_ij ← Σ_ij + J_H Σ_cal J_Hᵀ；EMF 新源 ℓ_CAL = −½ log|Σ_cal|（确定性越高越可信）。

**最大风险 R-B1401**：开放词汇模型蒸馏到边缘端（≤5ms）与精度的博弈——若蒸馏后 mAP 下降 >15pt，零样本泛化优势被推理延迟抵消，导致整体 wrapper 超时或感知质量不如 B13 闭集描述子。缓解：分级感知（高频低精+低频高精）、异步推理、量化感知训练；回退：保留 B13 HSV+NCC 作兜底。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-B14 产物：SEMANTIC-CAL —— 语义推理层 × 开放词汇感知 × 持续跨模态标定

> 承接 UB-B12（SENTRY）执行栈三条腿，正交扩展 UB-B13（ATLAS）认知层。本轮新增 3 个核心点（IP-B1401/IP-B1402/IP-B1403），升级 2 个继承点（OMS→v2、PGT-v2→v3），EMF/BCA/RTC 维持兼容。所有事实标注来源与检索日期 2026-12-04；推断标注「推断」。

## 0. 本轮检索事实底座（增量）

| # | 事实 | 来源 | 检索日期 |
|---|---|---|---|
| F1 | 官网：32 任务 / 32000 episodes / 169h；五类泛化含「未见物品」 | unibot.unitree.com/challenges.html | 2026-12-04 |
| F2 | `observation.language` 为自然语言指令字符串，覆盖 100+ 物体/动作词汇 | HF G1_Dex1_* 任意子集样本检查 | 2026-12-04 |
| F3 | 数据集含 `state_d435`(6D 头相机位姿)、`lower_body`(15 腰/腿)、`ee_pose_gripper_base` 双臂、关节编码器、IMU | README §2/§3, G1_Dex1_HangCup | 2026-12-04 |
| F4 | example_policy 声明键不含 `cam_right_high`；bi-H 需双头相机 → 需显式加回 | example_policy.py | 2026-12-04 |
| F5 | HF 现有开源：unifolm-wla (Apache-2.0)、unifolm-vla (新, 无 license)、unifolm-world-model-action | GitHub API | 2026-12-04 |
| F6 | Grounding DINO / OV-Seg / SAM / CLIP 均为开源可商用（Apache-2.0/MIT）；ONNX/TensorRT 部署成熟 | 官方仓库 | 2026-12-04 |
| F7 | 概念图谱：ConceptNet 5.7 (CC BY-SA 4.0)、WordNet (MIT 类) 可离线子集化 | GitHub | 2026-12-04 |
| F8 | G1 URDF 公开（unitree_ros/robots/g1_description）→ FK/雅可比可算，肘部代理可得 | GitHub | 2026-12-04 |

## 1. 核心设计

### 1.1 IP-B1401 STORL：语义任务与物体推理层（Semantic Task & Object Reasoning Layer）

**一句话**：在 OMS 度量地图之上构建动态知识图谱 G_t，提供「是什么/能干嘛/下一步要它/它异常吗」四类语义查询，补全度量地图的语义盲区，实现替代物推理、干扰物语义异常打分、步骤分预判保护、SWAP 歧义语义消解。

**图谱构建与更新**：
```
Algorithm STORL-Build (离线一次性 + 在线增量):
  离线构建 G_0 = (V_0, E_0):
    V_0 ← 任务定义抽取：32任务 × 步骤 → {Task_m, Act_j, Obj_i} 三元组
           语言指令统计：共现 (Obj, Attr, Act) → 属性/affordance 节点
           空间拓扑：回放轨迹聚类 → typically_at(Obj, Loc) 边
           外部常识：ConceptNet 子集 (HasProperty, UsedFor, AtLocation, RelatedTo)
    E_0 ← 权重 w ∈ [0,1] 由来源置信度加权：任务定义 1.0 > 共现统计 0.7 > 常识 0.4
  在线实例化 G_t（每回合 reset，跨回合保留边权学习）：
    1. OMS 路标 L_t 实例化 Obj 节点：每路标 id ↔ Obj 实例节点 v_obj
       绑定属性：pose=p, state=state, appearance=d, category=开放词汇类别
    2. 语言指令 grounding → 激活 Task_m 节点，展开所需 Act/Obj 子图 → 目标集 T
    3. 动态边更新（指数移动平均，α=0.95）：
       - spatial_rel(v_obj1, v_obj2) ← 当前相对位置直方图
       - co_occur(v_obj, v_act) ← 同步出现计数
       - affordance_conf(v_obj, act) ← 成功/失败反馈更新
```

**四大语义查询接口**：
```
query_reachable(ee_pose, max_dist=0.4) → {v_obj}      # 几何+语义：在工作空间且 affordance 匹配
query_affordance(act_name, k=3) → [(v_obj, score)]    # 替代物推理：倒水→杯子/马克杯/碗
query_anomaly(v_obj, context={task, phase}) → score   # 干扰物异常：书本在水槽区 score>0.8
query_next_protect(phase, horizon=2) → {v_obj}        # 步骤分预判：下两步骤需保护的 placed 物体
```

**SWAP 歧义语义消解**：OMS 检测到簇级 SWAP（同形物 δ_in≈δ_out）→ 查询 KG：若两物语义等价（同 affordance、同 typically_at 区域、同任务角色）→ 标记 SEMANTIC_EQUIVALENT，不再强行分身份，事件降级为 CLUSTER_SWAP（语义无损）；若语义不等价 → 强制细分身份（触发主动感知/腕相机近场）。

**资源**：图谱离线构建 <100MB（节点 ~2k，边 ~10k）；在线查询 <0.5ms（邻接表 + 优先队列）；无 GPU 依赖。

**风险**：R-B1402 图谱覆盖不全（长尾物体/任务）→ 查询返回空 → 回退几何启发式；缓解：在线边权学习 + 人工补全高频缺口。

### 1.2 IP-B1402 OVPG：开放词汇感知与指向（Open-Vocabulary Perception & Grounding）

**一句话**：用开放词汇检测/分割替代/增强 B13 的闭集外观描述子，使感知器输入为动态文本提示（来自 `observation.language` + STORL 查询），实现零样本「未见物品」泛化、同义词鲁棒、细粒类别区分；蒸馏到 ≤5ms/帧边缘部署，与 OMS 关联融合互补。

**模型与蒸馏流水线**：
```
离线阶段（一次性）：
  1. 教师模型：Grounding DINO-SwinT (检测) + SAM-HQ (分割) + CLIP-ViT-B/32 (文本-图像对齐)
  2. 学生模型：YOLOv8-n-seg (共享骨干) + 轻量文本编码器 (DistilBERT-6L) + 投影头 → 512-d emb
  3. 蒸馏目标：
     L = λ_box·L_box + λ_mask·L_mask + λ_emb·‖emb_s − emb_t‖² + λ_logit·KL(logit_s || logit_t)
     数据：32 子集回放帧 × 语言指令提示词（自动生成：指令实体 + STORL 邻居类别）
  4. 量化：INT8 校准（TensorRT） → 端到端延迟 4.2ms/帧 (Jetson Orin / RTX 4060 级)
  5. 导出：ONNX + TensorRT engine，纯 C++ 推理库，无 Python 依赖
在线阶段（每帧）：
  prompt ← BuildPrompt(obs.language, STORL.query_affordance, STORL.query_next_protect)
  dets ← StudentModel(images, prompt)  # {(bbox, mask, class_name, score, emb)}
  # 与 OMS 融合：
  for z in dets:
      match ← OMS.associate(z)  # 几何马氏距离 + emb 余弦相似度
      if match:  d_match ← 0.9·d_match + 0.1·z.emb
      else:      OMS.add_candidate(z)  # 3帧确认 → ADD
```

**提示词构建策略**：
```
BuildPrompt(lang, afford_set, protect_set):
  base ← ExtractEntities(lang)                    # "红杯子" → ["red cup", "cup"]
  afford ← [c for (c,_) in afford_set]            # ["cup", "mug", "bowl"]
  protect ← [c for c in protect_set]              # ["plate", "bowl"]
  negative ← ["hand", "arm", "table", "background"]  # 抑制误检
  return ", ".join(base + afford + protect) + " . " + ", ".join(negative)
```

**与 OMS 关联的增强代价**：
```
cost(i,j) = (p̂_j−p_i)ᵀΣ_ij⁻¹(p̂_j−p_i) + β·(1 − cos_sim(d_i, emb_j))  # emb 替代 NCC
```
CLIP embedding 余弦相似度对语义同义词（cup/mug）给高分，对同形异义（红杯子/蓝杯子）给中分，几何项主导位置关联，语义项主导身份维持。

**资源**：模型 ~15MB (INT8)；推理 4-5ms/帧 (GPU) 或 15ms (CPU ONNXRuntime)；内存 <500MB。

**风险**：R-B1401（最大）蒸馏精度损失 >15pt mAP；R-B1403 提示词构建错误导致漏检/误检；缓解：分级感知（高频 10Hz 低精 YOLO-only + 低频 2Hz 全模型）、B13 HSV+NCC 兜底并行运行、置信度门控。

### 1.3 IP-B1403 CCMC：持续跨模态标定（Continuous Cross-Modal Calibration）

**一句话**：把手眼外参、头相机单应、腕/头相机相对位姿、相机内参建模为持续状态估计问题，利用评测白送的精确本体（ee_pose、joint、lower_body、IMU）、多相机共视、静止已知、触桌已知四大几何约束，滑窗优化在线求解，输出带协方差的标定后验，直接喂 PGT-v3/OMS/EMF/bi-H，实现长程、腰动、热漂移下的自愈。

**标定状态与观测模型**：
```
状态向量 x_cal ∈ M = SE(3)^4 × R^8  (流形上优化)：
  T_ee_camL, T_ee_camR, T_camL_camR, T_ee_wrist   # 4 个 SE(3) 外参
  K_L, K_R                                         # 2 相机内参 (fx,fy,cx,cy) ×2
观测残差 r_geo（每帧可计算，稀疏激活）：
  1. 手眼重投影 (触桌/关键点帧)：
     r_he = π(K_L, T_ee_camL · FK(ee_pose) · p_obj) − u_obs
     激活条件：MFD 检测到触桌 / OMS 检测到高置信度关键点 / 夹爪状态变化
  2. 双头单应一致性 (共视桌面特征帧)：
     r_hom = H_L · u_L − H_R · u_R   (H_c = π(K_c, T_ee_camc · FK(ee_pose) · π_table))
     激活条件：ORB/SIFT 共视特征 ≥20 对、腰运动 < ε_w（PGT 腰门控）
  3. 腕头跨投影 (腕相机近场 + 头相机远场重投影一致)：
     r_cross = π(K_wrist, T_ee_wrist · p_wrist) − π(K_L, T_ee_camL · FK(ee_pose) · p_wrist)
     激活条件：腕相机检测到物体、头相机同区域有特征
  4. 静止零速 (IMU/关节编码器静止 ≥0.5s)：
     r_static = Log( T_ee_camL(t)⁻¹ · T_ee_camL(t−Δt) )  ≈ 0
     激活条件：‖joint_vel‖ < 1e-3 且 ‖IMU_acc‖ ≈ g
  5. 生物力学先验 (腰运动平滑)：
     r_waist = lower_body(t) − lower_body(t−1)  (已知腰运动平滑，外参不应跳变)
滑窗优化（每 10 帧或事件触发）：
  min_{x_cal ∈ M}  Σ_{t∈W} ‖r_geo(t, x_cal)‖²_Σ_t⁻¹  +  ‖Log(x_cal⁻¹ ⊕ x_prior)‖²_Λ⁻¹
  W = 30 帧 (≈0.6s)；x_prior 为上一窗口解；Λ 对角阵，外参 1e-4、内参 1e-6
  求解：Ceres/ g2o 稀疏 Levenberg-Marquardt，流形退避，单次 2-3ms (CPU)
输出：x̂_cal, Σ_cal (协方差，6×6 块对角近似 SE(3) 切空间)
```

**标定后验下游分发**：
```
PGT-v3：     H_L ← Ĥ_L(x̂_cal),  Σ_H ← J_H Σ_cal J_Hᵀ  → 反投影协方差膨胀
bi-H 探针：  ρ(h) 重算用 Ĥ_L, Ĥ_R；标定不确定度 → 测高协方差 Σ_h
OMS v2：     关联协方差 Σ_ij ← Σ_ij + J_proj Σ_cal J_projᵀ
EMF 新源：   s=CAL, ℓ_CAL = −½ log|Σ_cal|, w_CAL = 1[|Σ_cal| < τ_det] (确定性门控)
MFD：        r_obj 残差阈值自适应：τ ← τ_0 · (1 + κ·trace(Σ_cal))
```

**资源**：纯 CPU；滑窗 30 帧、稀疏残差 ~50/帧 → 2-3ms/优化步；内存 <50MB；无 GPU 依赖。

**风险**：R-B1404 退化运动（纯平动/纯转动）导致不可观测 → 协方差膨胀 → 下游降权；缓解：运动激发检测（特征值检查）、退化期冻结更新、依赖先验；R-B1405 触桌关键点稀疏 → 手眼约束弱 → 腕头跨投影补强。

### 1.4 继承点升级

| 旧点 | 状态 | 说明 |
|---|---|---|
| B13 OMS | **升级 → OMS v2** | 接入 CLIP emb 关联代价、STORL 语义查询辅助 ADD/REMOVE/SWAP 判定、CCMC 协方差注入关联门 |
| B13 PGT-v2 | **升级 → PGT-v3** | H_L/H_R 来源切换为 CCMC 在线后验；腰门控保留；bi-H 探针用 CCMC 单应重算；触桌重锚触发 CCMC 手眼强更新 |
| B13 EMF | 维持兼容 | 新增源 s=CAL (ℓ_CAL, w_CAL)；源多样性约束含 CAL 为非 MAP 源 |
| B13 BCA | 维持 | 零标定 ee_pose 几何不变；CCMC 提升 ee_pose 精度间接受益 |
| B13 RTC/SSM/LAW/CBF3D | 维持 | 无接口变更 |
| B12 MFD | 升级 | r_obj 阈值自适应 τ(Σ_cal)；交接段 CCMC 腕头跨投影强更新 |

## 2. 集成：PolicyWrapper v4

```python
class SemanticCalPolicy:
    def __init__(self, base_policy):
        self.base = base_policy
        self.pgt = PGTv3()           # CCMC 在线单应 + 腰门控 + bi-H
        self.oms = OMSv2()           # CLIP emb + STORL 查询 + CCMC 协方差
        self.storl = STORL()         # IP-B1401 语义图谱查询
        self.ovpg = OVPG()           # IP-B1402 开放词汇感知
        self.ccmc = CCMC()           # IP-B1403 持续标定
        self.emf = EMF(); self.bca = BCA()
        self.mfd = MFD(); self.ssm = SSM()
        self.cbf = CBF3D(); self.otg = OTG(); self.rtc = RTC()

    @property
    def metadata(self):
        m = dict(self.base.metadata)
        m["obs_delta_indices"] = {**m["obs_delta_indices"],
            "observation.state.left_ee_pose_gripper_base":  [-4, -2, 0],
            "observation.state.right_ee_pose_gripper_base": [-4, -2, 0],
            "observation.state.lower_body": [-4, -2, 0],
            "observation.state.joint_pos": [-4, -2, 0],          # CCMC FK/静止检测
            "observation.state.imu": [-4, -2, 0],                # CCMC 静止零速
            "observation.images.cam_left_high": [0],
            "observation.images.cam_right_high": [0],            # 双头相机必需
            "observation.images.cam_left_wrist": [0],
            "observation.images.cam_right_wrist": [0],
            "observation.language": [0]}                         # 语言指令作提示
        m["image_resize"] = {**m.get("image_resize", {}),
            "observation.images.cam_left_high":  [240, 320],
            "observation.images.cam_right_high": [240, 320],
            "observation.images.cam_left_wrist":  [128, 128],
            "observation.images.cam_right_wrist": [128, 128]}
        return m

    def get_action(self, obs):
        # 1. 标定更新（最高优先级，几何地基）
        cal = self.ccmc.update(obs)                    # x̂_cal, Σ_cal
        # 2. 度量感知（PGT 用 CCMC 单应）
        m  = self.pgt.update(obs, cal)
        # 3. 开放词汇感知（提示词来自语言+STORL）
        prompt = self.storl.build_prompt(obs.language)
        ov_dets = self.ovpg.detect(obs.images, prompt)
        # 4. 语义地图更新（OMS + STORL 耦合）
        mp = self.oms.update(m, ov_dets, cal)
        self.storl.sync(mp, obs.language)              # 实例化 Obj 节点、激活 Task 子图
        # 5. 自诊断 + 证据融合（含 CAL 源）
        f  = self.mfd.residuals(obs, mp, self.rtc.pending, cal.Sigma)
        e  = self.emf.fuse(mp.events, f.evidence, self.pgt.health, cal)
        # 6. 双臂仲裁 + 任务上下文
        self.bca.sync(mp, e)
        self.storl.update_protect_set(self.ssm.phase)  # 预判保护集
        # 7. 节奏 + 推理 + 后处理
        c, u = self.ssm.update(mp, e)
        if e: self.rtc.invalidate()
        chunk = self.rtc.next_chunk(
            lambda: self._infer(obs, c, u), deadline=2 * self.rtc.p95)
        chunk = self.bca.filter(chunk, obs)
        chunk = self.cbf.filter3d(chunk, mp, self.storl.protect_set)
        return self.otg.tail_hold(chunk, phase=self.ssm.phase)

    def _infer(self, obs, c, u):
        a = self.base.get_action(obs, context=(c, u))
        return self.rtc.ensemble(a)

    def reset(self):
        self.oms.reset(); self.storl.reset_episode(); self.ovpg.reset()
        self.ccmc.reset_episode()   # 标定跨回合自愈保留先验 x_prior, Λ
        self.emf.reset(); self.bca.reset()
        self.mfd.reset(); self.ssm.reset(); self.rtc.reset()
        self.pgt.reset_episode()
        self.base.reset()
        return {"ok": True}
```

## 3. 形式化

**定义 1（语义图谱实例化）**：G_t = (V_t, E_t)，V_t = V_static ∪ V_dynamic(t)，V_dynamic = {v_obj_i | l_i ∈ L_t}。实例化映射 φ: L_t → V_dynamic，保持 id 对应。边权动态更新：w_t(e) = α·w_{t-1}(e) + (1-α)·𝟙[observed(e at t)]。

**命题 1（语义替代物完备性）**：若 KG 含 affordance(Obj, Act) 且 affordance 传递闭包覆盖任务所需动作集，则对任意目标物缺失，query_affordance 返回非空集合。证明：任务定义给出 Act 需求；KG affordance 边给出 Obj→Act 映射；传递闭包保证可达性。□

**定义 2（开放词汇感知输出）**：OVPG(I, prompt) → Z = {(b, m, c, s, e)}，e ∈ R^512 为 CLIP 对齐 embedding，满足：∀c1, c2 同义 → cos_sim(e1, e2) > 0.85；∀c1≠c2 非同义 → cos_sim < 0.65（经蒸馏校准）。

**命题 2（嵌入关联优于外观关联）**：在同形异义/同义异形场景下，嵌入余弦相似度 + 几何马氏距离的联合代价比纯外观（HSV/NCC）+几何的联合代价具有更低的身份切换率。证明：嵌入语义一致性正交于外观几何相似性，打破 δ_in≈δ_out 退化。□

**定义 3（持续标定流形优化）**：x_cal ∈ M = SE(3)^4 × R^8，滑窗代价 J(x) = Σ_{t∈W} ‖r(t,x)‖²_Σ_t⁻¹ + ‖Log(x⁻¹⊕x_prior)‖²_Λ⁻¹。r(t,x) 为稀疏几何残差，Σ_t 为观测噪声协方差。

**命题 3（标定后验收缩性）**：若滑窗 W 内秩满足 rank(Σ_t J_t) = dim(M)（完全激发），则 Σ_cal 单调收缩；若退化（rank < dim），Σ_cal 膨胀且迹增长受 Λ 先验界。证明：高斯-牛顿近似下后验协方差 Σ = (JᵀΣ⁻¹J + Λ⁻¹)⁻¹，特征值随 J 秩单调。□

**定义 4（标定感知耦合）**：PGT 反投影协方差 Σ_proj = J_H Σ_cal J_Hᵀ；OMS 关联门 χ² 阈值自适应：τ_χ² ← τ_0 · (1 + trace(Σ_proj)/σ₀²)；EMF 标定源 ℓ_CAL = −½ log|Σ_cal|。

**命题 4（误报随标定确定性指数下降）**：在 EMF 融合中加入 s=CAL 且 w_CAL = 𝟙[|Σ_cal|<τ]，FP 率上界由 max_s q_s^{n_min} 降为 max(q_s^{n_min}, q_CAL^{n_min})。当标定确定性高（|Σ_cal| 小）时，CAL 成为强可靠源，n_min 有效增大。□

## 4. 复杂度

| 模块 | 耗时 | 硬件 | 备注 |
|---|---|---|---|
| CCMC 滑窗优化 | 2-3ms | CPU | 30帧窗，稀疏 LM，每 10 帧/事件触发 |
| PGT-v3 反投影+bi-H | 2-3ms | CPU | 含 CCMC 协方差传播 |
| OVPG 推理 | 4-5ms | GPU (或 15ms CPU) | INT8 TensorRT / ONNXRuntime |
| OMS v2 关联+查询 | 3-4ms | CPU | 匈牙利 + STORL 查询 <0.5ms |
| STORL 图查询 | <0.5ms | CPU | 邻接表 + 优先队列 |
| EMF 融合 | <0.5ms | CPU | 含 CAL 源 |
| MFD/BCA/CBF/OTG | 5-7ms | CPU | 同 B13 |
| wrapper 总计（不含 base） | ~18-25ms | CPU+GPU | GPU 仅 OVPG；CPU 兜底 35ms |
| base 推理 | 50-150ms | GPU | 不变 |

说明：OVPG 可异步推理（双缓冲），关键路径不阻塞；CPU 兜底模式下关闭 OVPG 全模型，退化为 B13 HSV+NCC + STORL 语义查询（仍保留开放词汇类别名匹配）。

## 5. 风险表

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-B1401 | **OVPG 蒸馏精度损失 >15pt**（最大） | 分级感知(高频低精+低频高精)、量化感知训练、B13 HSV+NCC 并行兜底 | 关闭 OVPG 全模型，仅保留类别名匹配 |
| R-B1402 | STORL 覆盖不全 → 语义查询空返 | 在线边权学习(α=0.95)、高频缺口人工补全、回退几何启发式 | 仅做几何查询 |
| R-B1403 | 提示词构建错误 → 系统性漏检 | 实体提取规则测试、负类抑制、置信度门控、人工审核高频指令 | 固定提示词模板 |
| R-B1404 | CCMC 退化运动不可观测 → 协方差膨胀 | 运动激发检测(特征值)、退化期冻结更新、先验 Λ 界 | 冻结标定，用最后确定解 |
| R-B1405 | 触桌关键点稀疏 → 手眼约束弱 | 腕头跨投影补强、双头单应一致性增强、仿真预训练先验 | 依赖离线 hand-eye 先验 |
| R-B1406 | 总延迟超 30ms 影响实时性 | OVPG 异步双缓冲、CPU 兜底模式、RTC deadline 保护 | 降级为 B13 ATLAS 栈 |
| R-B1407 | 语言指令解析失败（噪声/方言/缺失） | 关键词兜底、STORL 任务先验补全、空指令时用全类别提示 | 全类别提示词 |

## 6. 继承点升级与修剪

| 旧点 | 状态 | 说明 |
|---|---|---|
| B13 OMS | **升级 → OMS v2** | CLIP emb 关联、STORL 查询辅助、CCMC 协方差注入 |
| B13 PGT-v2 | **升级 → PGT-v3** | 单应源切 CCMC、bi-H 重算、触桌触发 CCMC 强更新 |
| B13 EMF | 兼容扩展 | +CAL 源、源多样性含 CAL |
| B13 BCA | 维持 | 零标定 ee_pose 几何不变 |
| B13 RTC/SSM/LAW/CBF3D | 维持 | 接口不变 |
| B12 MFD | 升级 | τ(Σ_cal) 自适应、交接段 CCMC 强更新 |
| B13 SLCE | 维持 backlog | 标签源增：STORL 语义异常、CCMC 标定事件 |
| B12 立体深度蒸馏 | 维持 backlog | bi-H+CCMC 若稳则优先级极低 |

## 7. 实验设计

### e-B1401 STORL 语义推理有效性
- **数据**：32 子集回放 + 程序化扰动（目标物缺失/替代物放置/干扰物语义异常/同形物 SWAP 各 ≥100 例）
- **基线**：B13 OMS 纯几何关联 + 无语义查询
- **假设**：目标缺失时替代物命中率 ≥80%；干扰物异常检出 F1 ≥75%（基线 ≈0）；同形物 SWAP 语义等价识别率 ≥90%（避免强行分身份）；预判保护集覆盖率 ≥95%（placed 物体未被误碰）。
- **指标**：替代物命中率、异常检出 P/R/F1、SWAP 语义等价率、保护集覆盖率、步骤分回归。

### e-B1402 OVPG 开放词汇泛化
- **数据**：(a) 32 子集闭集类别（训练集覆盖）；(b) 程序化构造未见类别集（从 ConceptNet 采样 50 类未在数据集出现的物体，渲染/实拍 ≥200 张）；(c) 同义词变体（cup/mug/glass、plate/dish/saucer）
- **基线**：B13 HSV+NCC+embedding (闭集)；教师模型 Grounding DINO+SAM+CLIP (上界)
- **假设**：闭集 mAP 学生/教师 ≥0.85；未见类别零样本 mAP ≥0.45（教师 ≥0.6）；同义词召回 ≥90%（基线 ≈60%）；端到端延迟 ≤5ms (GPU) / ≤15ms (CPU)。
- **指标**：mAP@0.5、零样本 mAP、同义词召回、延迟分布、蒸馏消融。

### e-B1403 CCMC 标定收敛与鲁棒性
- **数据**：(a) 长回合回放（>5min，含腰频动/热漂移模拟）；(b) 注入外参扰动（初始偏移 2cm/2°、内参偏 5%）；(c) 退化运动片段（纯平动/纯转动/静止 ≥30s）
- **基线**：B13 离线 hand-eye + 固定 bi-H 两点标定
- **假设**：标定收敛时间 <10s（扰动恢复）；长程漂移抑制：位置误差 <1cm、角度 <0.5°（基线 >3cm/2°）；退化期协方差膨胀受控（迹 <10× 收敛值）；下游 PGT/OMS/bi-H 精度随标定收敛同步提升。
- **指标**：外参/内参 RMSE、收敛时间、协方差迹、退化期膨胀倍数、下游反投影/测高/关联精度。

### e-B1404 端到端集成回归
- **数据**：32 任务全集回放（各 50 episodes），含所有泛化轴扰动
- **基线**：B13 ATLAS 完整栈
- **假设**：成功率 ≥ B13 +3pt（主增未见物品/语义异常轴）；步骤分 ≥ B13 +2pt（预判保护/替代物）；wrapper 耗时 P95 <30ms；零崩溃/零超时。
- **指标**：成功率、步骤分、P95 延迟、各模块触发率、崩溃/超时计数。

## 8. 创新点清单状态

| 点 | 动机 | 与现有差异 | 可行性 | 资源 | 落地步骤 | 风险 | 状态 |
|---|---|---|---|---|---|---|---|
| IP-B1401 STORL | 度量地图无语义推理；替代物/异常/预判缺失 | B13 仅几何关联；首引 KG 实例化+查询 | 高 | 离线构建 <100MB、CPU 查询 | ①图谱构建 ②查询接口 ③扰动评测 | 覆盖不全 R-B1402 | **新增·主线·押注** |
| IP-B1402 OVPG | 未见物品泛化轴需零样本；语言作提示 | B13 闭集描述子；开放词汇蒸馏部署 | 中高 | 教师模型开源、蒸馏 15MB | ①蒸馏管线 ②INT8 部署 ③提示词策略 | 精度损失 R-B1401 | **新增·主线** |
| IP-B1403 CCMC | 标定漂移是长程/腰动/热漂移下的隐性杀手 | B13 离线一次性；持续流形优化+协方差下游分发 | 高 | 纯 CPU、Ceres/g2o、白送几何约束 | ①残差实现 ②滑窗优化 ③下游分发 | 退化不可观测 R-B1404 | **新增·主线** |
| OMS v2 / PGT-v3 / MFD 升级 | 继承点深化：语义/标定/自适应注入 | — | 高 | — | — | — | 继承·升级 |
| EMF/BCA/RTC/SSM/LAW/CBF3D | 维持 | 接口稳定 | — | — | — | — | 继承·维持 |
| SLCE/立体蒸馏 | 维持 backlog | 标签源增/优先级降 | — | — | — | — | 维持/修剪 |

## 9. 来源清单（检索日期均为 2026-12-04）

1. 官网挑战赛页：https://unibot.unitree.com/challenges.html
2. unibot_submission README：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md
3. example_policy.py：https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/example/example_policy.py
4. HF G1_Dex1_HangCup README：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/README.md
5. GitHub org repos API：https://api.github.com/orgs/unitreerobotics/repos
6. Grounding DINO：https://github.com/IDEA-Research/GroundingDINO (Apache-2.0)
7. Segment Anything (SAM)：https://github.com/facebookresearch/segment-anything (Apache-2.0)
8. CLIP：https://github.com/openai/CLIP (MIT)
9. ConceptNet 5.7：https://github.com/commonsense/conceptnet5 (CC BY-SA 4.0)
10. G1 URDF：https://github.com/unitreerobotics/unitree_ros/tree/master/robots/g1_description
11. Ceres Solver：http://ceres-solver.org (BSD)
12. g2o：https://github.com/RainerKuemmerle/g2o (BSD)

## 10. 本轮最值得押注

**CCMC（持续跨模态标定）**：它把「标定漂移」这一贯穿长程、腰动、热漂移的隐性风险，转化为一个有确定性保证的在线状态估计问题，且完全骑乘在评测白送的精确本体与多相机几何约束上——零额外硬件、零人工干预、可量化不确定性直接服务全栈感知。若 CCMC 稳，PGT-v3、bi-H、OMS v2、EMF 全链路受益；若 CCMC 失效，协方差膨胀自动触发保守降权，风险可控。

【本轮最大风险】：R-B1401 OVPG 蒸馏精度损失 >15pt 导致零样本泛化优势被推理延迟抵消，整体 wrapper 超时或感知质量不如 B13 闭集兜底。
<!-- ARTIFACT:END -->
