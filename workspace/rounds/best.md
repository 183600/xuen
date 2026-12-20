<!-- ARTIFACT:START -->
# 产物区 · R4 UniBot-V1 方案 v4 · 新循环第 3 轮（2026-12-20）· 灵感词：**位姿估计 / 真实世界泛化 / 双臂协调**

> 继承：R3 方案 v3 的 C0–C13、PV-A/B/C、A1–A13 与 GRACE 推理/训练框架全部继承；本轮**新增 C14 AnchorPose、C15 BiCoord、C16 StereoGeoGuard**，修正 C13 的任务配比并关闭 A13，纠正 R2 的竞品识别。检索日期 **2026-12-20**；官网动态页直连仍 HTTP 567/WAF，榜单/任务级数字来自官网静态索引快照，均带「待动态页复核」标签。

## 0. 结论先行

1. **榜首仍不到 30%**：官网索引快照 TOP8 为 MolmoAct2 29.7%（步骤分 39.0）> WALL-OSS-0.5 28.5%（38.9）> DreamZero 27.9%（37.9）> Spirit-v1.5 25.9%（34.4）> DM0 23.5%（31.7）> PI-0.5 22.8%（30.6）> GigaBrain-0 22.6%（29.5）> GR00T N1.5 20.5%（28.1）。`runs` 页显示任务间跨度至少 14pp；共同缺口是**接触位姿精度与双臂协调**，不是某个专用任务的技巧。
2. **A13 关闭、C13 修正**：32 个 HF 数据集合计 **33,276 episodes / 18,282,246 帧 / 169.28h @30fps**，与官方 169h 一致。任务帧长 186.5→1,127.0 帧/ep（6.04×）、帧占比 1.06%→6.56%（6.16×）；C13 改为**每任务固定 1/M 采样质量**（τ=0），并在任务内归一化运动权重与相位 boost；旧版按 episode 数推断“任务级差距仅 1.26×”的论证作废。
3. **协议 v2 放大可用信号**：`obs_delta_indices` 支持按 key 的非连续历史（如 `[-10,-5,-2,0]`）、`image_resize` 可降采样；只发送声明键、`observation.language` 必须 `[0]`、`meta.token` 每次必带。无需改接口即可获取 EE/夹爪历史（速度、事件相位）与双臂状态。
4. **数据侧硬事实**：四路 640×480 AV1 @30fps（头双目 rectified + 双腕），EE 位姿 6D+夹爪+`recomputed_ee_valid`；`meta/info.json` 有相机 K/畸变/R/T（头双目 `T≈[-58.25,-0.17,0.58]`，若 mm 则基线约 58mm）。`action.pivot` 是任务条件量：29/32 首行约为 `[0,0,0,0,0.15,0,0.74]`，高度 0.689–0.740；FoldTowel/StorePaddle 第 4 维为 0，OrganizeTools 特例。**禁止全零 pivot。**
5. **新增机制**：
   - **C14 AnchorPose（P0，主押注）**：锚定 SE(3) 相对动作参数化 + 测地旋转损失 + 夹爪 close/open 事件位姿辅助 + 每 chunk 边界重锚；只改训练目标/动作头，不改协议；默认可作为 joint 输出的辅助损失，A8 实测后再决定是否启用 ee 输出。
   - **C15 BiCoord（P0/P1，并列主押注）**：从夹爪事件与相对位姿自动构造角色-相位图（idle/pre-grasp/grasp/transport/release/support + 领先/跟随），辅助头预测下一事件/角色/相对位姿，并把相位图接入 C13 与 C7。
   - **C16 StereoGeoGuard（P2，条件性）**：利用已标定双目几何做近距离几何锚定/一致性门；先验极线映射与延迟/数据门，按 1px 视差误差估算 0.5m 处约 1.5cm 深度误差、1m 处约 6cm，只宜作低权重信号，不阻塞 C14/C15。
6. **优先级**：P0 = C0、C1、C2、C3、C13、C14、PV 栈；P1 = C15、C4、C6/C7/C8、C16 试点；P2 = C9/C10/C12；C5 并入 C14；剪除路由/专攻、跨块 temporal ensembling、14B 在线视频世界模型。
7. **一句话押注**：C14 AnchorPose + C15 BiCoord，C13 任务均匀配比作地基，C16 仅作条件性对冲（见 §11）。

## 1. 最新事实与竞品分析（灵感词输出）

### 1.1 信息可得性与可信度

- 直连 `https://unibot.unitree.com/leaderboard_data.json`、首页、`https://unibot.unitree.com/tasks_v2/hang_the_cup/info.json` 仍返回 **HTTP 567 + 人机验证页**；`webfetch` 只能拿到动态页骨架/“Coming Soon”。
- 本轮通过官网静态索引快照读取到：首页任务数/时长（32 tasks / 32,000 demos / 169h）、`leaderboard.html` TOP8 模型与数值、`runs.html` 任务级 runs、以及 details 页的模型全名；检索日期 2026-12-20。因动态页未直连复核，所有数值标注为**官网索引快照 · 待复核**，不用于精确显著性结论。
- 与 R2 的差异：R2 把部分展示名误识别；本轮 details 页给出全名，纠错如下：`PI/RoboReasoner→PI-0.5`、`gr00t/Humanoid Dynamics→GR00T N1.5`、`MolmoAct/DexHacker→MolmoAct2`、`WALLOSS/Generalist Robotics→WALL-OSS-0.5`、`spirit/VLAGO→Spirit-v1.5`、`DM/Embodied AI Institute→DM0`、`GigaBrain/xembody→GigaBrain-0`、`DreamZero/World Model Lab→DreamZero`。

### 1.2 榜单与任务级 runs

| 排名 | 模型（details 全名） | 成功率 | 步骤分 |
|---|---|---|---|
| 1 | MolmoAct2 | 29.7% | 39.0 |
| 2 | WALL-OSS-0.5 | 28.5% | 38.9 |
| 3 | DreamZero | 27.9% | 37.9 |
| 4 | Spirit-v1.5 | 25.9% | 34.4 |
| 5 | DM0 | 23.5% | 31.7 |
| 6 | PI-0.5 | 22.8% | 30.6 |
| 7 | GigaBrain-0 | 22.6% | 29.5 |
| 8 | GR00T N1.5 | 20.5% | 28.1 |

`runs` 页的 8 条可见记录（成功率/步骤分）：

| 模型 | 任务 | 成功率/步骤分 |
|---|---|---|
| DreamZero | Paper Cup Stacking | 25.9 / 35.2 |
| DreamZero | Fold Towel | 23.3 / 31.6 |
| Spirit-v1.5 | Organize Pencil Case | 21.2 / 28.1 |
| Spirit-v1.5 | Color Arrangement | 25.7 / 34.2 |
| Spirit-v1.5 | Disconnect Ethernet | 33.4 / 44.4 |
| DM0 | Organize Tools | 19.1 / 25.8 |
| PI-0.5 | Pick Out Battery | 23.4 / 31.5 |
| PI-0.5 | Unlock | 28.2 / 37.8 |

观测：步骤分与成功率高度同向（R2 快照任务内 r≈0.996）；最低可见 19.1%（Organize Tools），最高 33.4%（Disconnect Ethernet），跨度 14.3pp；同系统 Spirit-v1.5 在三个任务上 21.2–33.4（12.2pp）。这不是同一模型全任务矩阵，只是弱先验，但足以否定“单点专攻/路由”是主战场，并支持任务平衡配比。

### 1.3 竞品画像与设计教训

| 系统 | 架构/数据公开事实（来源见 §10） | 对本方案的启示 |
|---|---|---|
| MolmoAct2（#1） | MolmoER VLM（3.3M samples）+ OpenFAST 离散动作 tokenizer + flow-matching 连续动作 expert；per-layer KV conditioning；MolmoThink 自适应深度/几何 token（只对变化区域推理）；720h `MolmoAct2-BimanualYAM` 双臂数据 | 几何/深度与双臂先验有效；位姿/事件辅助和双臂图可作为轻量替代；不复制其训练规模 |
| WALL-OSS-0.5（#2） | 4B MoT：Qwen2.5-VL-3B + action expert；gradient-bridged 共训离散动作/多模态/连续 flow matching；20+ embodiments、1M+ trajectories；公开限制单帧图像、固定 26D 动作空间 | **单帧输入是明确缺口**；协议 v2 的 `obs_delta_indices` 历史堆叠是低成本差异化；不依赖外源数据也能用状态历史 |
| DreamZero（#3） | 14B video-diffusion 世界-动作模型；联合预测视频+动作；7Hz 闭环、48 步 chunk；500h 遥操；跨本体视频迁移 | 世界模型做 critic/PV-B 方向可信，但 14B+视频扩散不适合在线低抖动提交；不照搬 |
| Spirit-v1.5（#4） | 泛化 VLA；runs 显示跨任务 12.2pp 差异 | 需跨任务平衡采样与相位适配，避免长任务/简单任务主导 |
| DM0（#5） | 2B 级：Qwen3-1.7B + 感知编码器 + flow-matching expert；Embodied Spatial Scaffolding CoT；arXiv:2602.14974 | 小模型+空间脚手架可竞争；说明轻量几何/空间先验比单纯堆大模型更现实 |
| PI-0.5（#6） | VLM + flow matching；异构数据共训是核心卖点 | 外源数据受限（A6 未决）时，先榨干官方 169h 数据：C13/C7/C14/C15 |
| GigaBrain-0（#7） | 公开信息指向世界模型/规划路线 | 与 PV-B/C3/C4 的角色互证；占了「位姿-事件前向模型/predictor」的差异化位置 |
| GR00T N1.5（#8） | 快慢双系统：慢 VLM + 快 DiT 动作头；跨本体预训练 | 快慢分离支持「VLM 编码一次+轻量头+verifier」；预览垫底提示通用预训练未必直接适配本基准（占位 caveat） |

### 1.4 差异化策略

1. **协议零错+接口低抖动**：C0/PV-A 覆盖 v2 新语义；固定 N/T_a、低抖动（C2）保留隐性分。
2. **位姿精度**：C14 让动作头显式在相对 SE(3) 空间预测、用测地旋转损失与夹爪事件监督，针对旋转/接触对准；不改接口。
3. **双臂协调**：C15 用自动角色/相位图改善跨臂依赖与 C7/C13 采样；不依赖任务专攻。
4. **真实世界泛化**：C14 锚定相对位姿 + 历史速度/事件 + C12 温和视觉增广 + C16 条件性双目几何；不引入 14B 在线模型。
5. **训练分布**：C13 修正为任务均匀（1/M），防止 6.16× 帧长差把宏平均目标带偏。

## 2. 数据、协议与 C13 修正

### 2.1 32 数据集精确审计（A13 关闭）

数据源：HF collection API `https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset`（32 项，`lerobot.totalEpisodes` + `datasetsServerInfo.numRows`），以及 `meta/info.json`，检索 2026-12-20。

| 指标 | 数值 |
|---|---|
| 任务/数据集数 | 32 |
| episodes 合计 | 33,276 |
| 帧合计 | 18,282,246 |
| 总时长 @30fps | 169.28 h |
| 最长平均帧/ep | ToolboxStorage：1,064 ep / 1,199,136 帧 / 1,127.01 帧/ep / 666.19 min |
| 最短平均帧/ep | HangCup：1,043 ep / 194,564 帧 / 186.54 帧/ep / 108.09 min |
| 帧/ep 极值比 | 6.04× |
| 帧占比极值 | 1.06%（HangCup）–6.56%（ToolboxStorage），6.16× |
| episodes 最多/最少 | ColorArrangement 1,533 / PaperCupStacking 969 |
| 其他高帧任务 | StorePaddle 1,072,466；SpellRobot 951,972；PackPhone 888,914；FoldTowel 814,363；OrganizeTools 774,261 |
| 数据卡/许可 | LeRobot v3.0；Apache-2.0；集合更新 2026-09-11，各数据集最后修改 2026-10-14 |

结论：**A13 关闭**。此前“按 HangCup 外推约 55h”错误；33k episodes 的平均长度远大于 186.5 帧，169h 正确。任务级 episode 数差（1.58×）还小于帧长差（6.04×），因此 C13 不能只看 episode 数。

### 2.2 观测/动作与标定

- 相机：`observation.images.head_stereo_left/right`（rectified 双目）+ `wrist_left/right`；分辨率 640×480，30fps，AV1；API 对应 `cam_left_high/cam_right_high/cam_left_wrist/cam_right_wrist`（API 名称与数据集名称的精确映射见 A2/A4）。
- 状态：左右臂各 7、夹爪各 1、`ee_pose_gripper_base [6]`（xyz+rpy）各一、`state_torso [6]`、`left/right_ee_pose_gripper_torso [6]`、`lower_body [15]`、左右腿各 6、`waist_state_joint [3]`、`recomputed_ee_valid [1]`；动作有 `action.left_arm/right_arm [7]`、`action.left/right_ee_pose_gripper_base [6]`、`action.left/right_gripper [1]`、`action.pivot [7]`，另有 `action.gripper_controls [4]`、`action_torso/action_d435/lower_body` 等原始字段。
- 相机标定：`meta/info.json` 的 `camera_params.head_stereo` 给出左右 `camera_matrix`（fx≈282.37/281.87, cx≈311.53/329.96, cy≈256.63/249.51）、`dist_coeffs_left/right`、`R`（近单位阵）、`T≈[-58.25,-0.17,0.58]`、`rectified=True`；`wrist_left/right` 有彩色相机内参/畸变（`inverse_brown_conrady`）及 IR/深度子相机外参。若 `T` 单位为 mm，则头双目基线 ≈58.25mm（需结合 URDF 确认单位）。
- 标定误差直觉：若 $f\approx282$ px、$b\approx0.058$ m，则 $Z=f b/d$，1 px 视差误差在 $Z=0.5$ m 时
  $\Delta Z\approx Z^2/(fb)\approx0.25/16.4\approx1.5$ cm，在 $Z=1$ m 时约 6.1 cm。⇒ C16 双目深度在远距离/低纹理/AV1 压缩下不可靠，只能做近距离低权重几何信号。
- `action.pivot [7]` 字段名为 `[vx,vy,angle_z,pivot_3,pivot_4,pivot_5,height]`；官方未给语义解释。首行审计：
  - 多数任务 `[0,0,0,0,0.15,0,0.74]`；
  - 高度随任务变化：OrganizeTools `[0,0,0,0.015,0.188,0,0.74]`，ArrangeTestTubes 0.689，PaperCupStacking 0.694，Unlock 0.717，PickOutBatteries 0.736，FruitSorting 0.737，PackPhone 0.739；
  - FoldTowel、StorePaddle 的第 4 维为 0（`[0,0,0,0,0,0,0.74]`）。
  - 规则：禁止全零 pivot；在 A1 未实测前，用“官方任务名↔HF 名”映射表初始化，并把 pivot 预测作为输出头之一；PV-C 首提交验证。
- 任务名映射风险（A1/A4）：6 组已知歧义：
  `Open Pill Bottle↔PourOutMedicine`、`Clear Plates↔ArrangePlates`、`Stack Cups↔StoreCups`、`Fruit Basket Collection↔FruitCollection`、`Store Racket↔StorePaddle`、`Conveyor Food Sorting↔ConveyorSorting`。此外 `Fruit Sorting↔FruitSorting`、`Organize Pencil Case↔OrganizePencilCase`、`Store Earphones↔StoreEarphones`、`Place Photo Frames↔PlacePhotoFrame`、`Pack Doll↔PackDoll`、`Hang the Cup↔HangCup` 等是直接大小写/单复数/缩写规则，仍需用实际 `observation.language` 字符串核验。

### 2.3 协议 v2 检查清单

| 项 | 语义 | 工程动作 |
|---|---|---|
| `control_space` | `"joint"` 或 `"ee"` 二选一；动作键互斥 | C0 默认走已验证的 `"joint"`；A8 前不把主输出切到 ee；C14 内部用 EE 位姿辅助 |
| `obs_delta_indices` | 键决定发送哪些 obs；值为 ≤0 且严格递增的旧→新帧偏移；缺历史首帧 pad | 只声明消费键；状态历史 `[-4,-2,0]`（可选 `[-10,-5,-2,0]`）；图像先 `[0]`，再 A/B `[-4,-2,0]`；language 必须 `[0]` |
| `image_resize` | `[h,w]`；键必须已声明；`cv2.resize(frame,(w,h))`；`{}` 保持原尺寸 | 先测原图 vs 240×320 对精度/延迟的影响；不把 resize 当免费午餐 |
| `action_chunk_size` | 固定 T_a；每个 action 数组前导时间维为 T_a | 默认候选 8/16（E1 曲线决定）；所有键一致 |
| token | `metadata.token` 握手一次 + 每次 `meta.token` | PV-A 检查两处一致、缺失拒绝 |
| N 端口 | 暴露正好 N 个连续端口 8765..；并发与 reset 隔离 | PV-A N=3 并发/交错 reset 零串扰；共享后端时批处理但不串历史 |

### 2.4 C13 v4：任务均匀配比修正

**旧版问题**：旧 C13 用 `q_i=(1−ε)n_i^τ/Σ n_j^τ+ε/M` 并按 episode 数 970–1,533 论证“任务级质量比至多 1.26（τ=0.5），是伪问题”。这只覆盖 episode 数，不覆盖帧长 6.04× / 帧占比 6.16×；如果训练按帧/自然分布，ToolboxStorage 的梯度曝光约是 HangCup 的 6.16 倍，宏平均目标会被长任务拉偏。

**新规则**：
- 任务分布固定为 $q_i=1/M$（即 τ=0；若保留 ε-floor 公式，则 `(1−ε)/M+ε/M=1/M`，ε 不再影响任务权重）。
- 任务 i 内：先算每帧运动强度 $u_t$ 与相位 boost $b_{\phi_t}$，再在任务 i 内归一化，使 $\frac{1}{|D_i|}\sum_t \tilde m_t b_{\phi_t}=1$；每个任务总采样质量严格 1/M。
- 相位 boost 仅改变任务内相位分布，不再跨任务放大帧数；C15 的角色/交接相位也可作为相位定义的一部分。
- 来源混合保持 $r_{rec}\in[0,0.08]$、主任务训练 80% 后爬升、守门 G 单调回退；恢复对也按 C15 角色/相位匹配加入，不单独改变任务权重边际。
- 默认不再扫 τ；调参只扫 α（运动权重下限）、γ/b_max（相位 boost）、r_rec（来源）。C13 索引对 18.28M 帧做 O(F) 统计，单机 CPU 分钟级；holdout 每任务 2%、≥5 episodes、按相位分层。

## 3. C14 · AnchorPose：锚定 SE(3) 位姿估计与事件辅助

### 3.1 动机、与现有方案的差异

- **动机**：当前榜首仍 <30%；接触任务失败多集中于对准/插入/折叠/码放中的旋转误差与终点漂移。原始 rpy 6D 直接回归会受欧拉角周期/耦合影响，绝对基座系动作在初态、相机/任务布局变化时泛化差；夹爪 close/open 前后需要高精度位姿而非平均帧。
- **与 C5 差异**：C5 仅以腕部为中心组织动作；C14 定义锚定相对 SE(3) $\Delta T=(T_{t_0})^{-1}T_{t_0+h}$、测地旋转损失、夹爪事件位姿辅助、chunk 边界重锚与 `recomputed_ee_valid` 掩码。C14 可保留 C5 的腕部偏置分支，但作为同一头的一部分，不再单独调参。
- **与 C1 差异**：C1 是多 horizon 的 chunk 预测框架；C14 是其动作参数化/损失升级，可直接插在 C1 的流匹配/回归头外，为每个 horizon 提供旋转几何监督与事件辅助。
- **与 C16 差异**：C14 只用本体 EE/夹爪状态与图像特征，不依赖双目深度/标定；C16 是可选视觉几何门。

### 3.2 形式化与算法

符号：$T=(R,p)$；用旋转矩阵/6D 旋转表示内部回归，输出转换回 rpy 或关节；$g_t$ 为夹爪开合，$v_t$ 为 `recomputed_ee_valid`；$\Delta g_t=g_{t-1}-g_t$；事件阈值用训练集分位数或绝对阈值 $\theta_c,\theta_o$（如 90th percentile of |Δg|，需 pilot 标定）。

```
# 离线：从轨迹构造帧对 + 事件伪标签（不改原始数据）
for each arm a in {L,R}, episode e:
  T_t ← pose_from_xyz_rpy(ee_pose_gripper_base_t)
  R_t ← orthonormalize(R_t);  g_t ← normalize(gripper_t)
  valid_t ← recomputed_ee_valid_t
  close_t = 1[g_{t-1}-g_t > θ_c]   # 合拢
  open_t  = 1[g_t-g_{t-1} > θ_o]   # 张开
  for chunk start t0 (与评测同步切块):
    anchor T_{t0};  for h=1..T_a:
      ΔT_h = inv(T_{t0}) * T_{t0+h}
      # 若 valid_t=0 掩码 pose loss；事件 loss 独立保留
      # 同时缓存 close/open 在 h 内的 first-event label 与事件时刻相对位姿

# 训练前向（C1 多 horizon 共享表示上进行）
z_t = backbone(obs_history, language)
for arm a:
  (Δp̂_h, R̂_h) = AnchorHead_a(z_t, h, anchor_pose=T_t^a)
  T̂ = T_t^a * (R̂_h, Δp̂_h)
  L_pose += w_h * mask_t * (Huber(p̂_h,p_h) + λ_R * d_geo(R̂_h,R_h))
  L_event += BCE(ê_close_h, e_close_h) + BCE(ê_open_h, e_open_h)
  L_event_pose += mask_event * (Huber + λ_R d_geo)  # 事件时刻位姿
```

- 输出重建：若 `control_space=="ee"`（A8 实测通过后），直接把 $T̂$ 转为 base 系 rpy 输出；否则把内部 $T̂$ 送入已有的关节解码头（或作为辅助监督只约束表示），最终仍输出符合协议的 joint chunk。
- 锚点：默认每个 chunk 起点用当前观测的 $T_{t_0}$ 重锚；训练切块与评测同步 `T_a`，避免训练见到的相对尺度与评测不一致。对于缺历史的前几步，使用当前帧 pad。
- 稳定性：rpy→R 时先归一化角度到 $[-\pi,\pi)$、检查万向锁附近的数值条件；对 $R$ 做 SVD 正交化；`recomputed_ee_valid=0` 的帧不参与 pose 损失（数据里已提供该字段）。

### 3.3 复杂度与资源

- 数据标注：遍历 18.28M 帧、双臂 → O(F)，单机 CPU 分钟级，可在 C13 索引阶段顺便产出；不需要新的网络 API 或外部数据。
- 模型开销：新增两个轻量 AnchorHead（每臂每 horizon 的平移/旋转/事件输出）与对应损失；相对主 VLA/flow head 参数量估计 <2–5%；推理可在一次 backbone 前向后并行算所有 horizon，目标增量 <2–5ms GPU（C2 压测实测，超标则把 horizon 子采样或只保留事件头）。若不启用独立头，仅加损失与输出重参数化，则在线零额外网络参数。
- 资源：1 张训练 GPU 即可做 pilot 消融；无需仿真器/外源数据。风险回退成本低：去掉 pose/event 损失回到 C1 基线。

### 3.4 正确性/可行性论证

- **旋转度量正确性**：测地损失只依赖 $R^\top R$ 的迹，对旋转矩阵的表示（rpy 奇点、四元数双覆盖、6D 回归）不敏感；避免直接在角度空间回归造成的周期误差。
- **相对锚定泛化**：若初始/基座参考之间存在刚体偏移 $G$，则 $T_{t_0}$ 与 $T_{t_0+h}$ 同乘 $G$，相对量 $(GT_{t_0})^{-1}(GT_{t_0+h})=T_{t_0}^{-1}T_{t_0+h}$ 不变；因此相对动作头对这些全局偏移不变（局部误差仍由图像/状态噪声决定）。
- **事件辅助的有效性**：夹爪 close/open 是真实任务成功的关键接触事件，事件时刻 EE 位姿给出天然的“位姿估计”监督；即使没有物体 3D 框，也能迫使表示在抓取/放置临界点准确。`recomputed_ee_valid` 排除不可信 EE 标签，降低噪声。
- **不要过度宣称**：pose loss 不会自动消除物体遮挡/语义歧义；若事件伪标签 F1 低或旋转误差不降，C14 回退为只用测地损失（无事件头）或回退 C1。

### 3.5 风险与回退

| 风险 | 概率/影响 | 监测 | 回退 |
|---|---|---|---|
| rpy 万向锁/角度跳变污染标签 | 中/中 | 离线检查相邻帧旋转 geodesic 分布与 outlier | 只对 R 建模、丢弃奇异区域权重；SVD 正交化；valid mask |
| `recomputed_ee_valid` 大量为 0 | 低中/高 | 逐数据集统计有效帧率 | 仅在有标签帧监督，其余用图像/事件；报告有效率 |
| 夹爪事件阈值随单位/任务漂移 | 中/中 | 各数据集 Δg 分位数与人工抽检 | 任务自适应分位数 + 回退到二值状态段 |
| 新增头拖慢在线延迟 | 低/中 | C2 P99 压测 | 只保留损失重参数化/共享头；或 horizon 稀疏化 |
| A8 的 ee 语义不成立 | 中/高 | PV-C 首提交/邮件 | 主输出永远保留 joint 模式；C14 只做辅助损失 |
| 过拟合到动作均值 | 中/中 | held-out 旋转误差 vs 基线、按相位分层 | 增加事件损失权重但设上限；回退 C1 |

### 3.6 实验与通过线

- **E8a（离线）**：pilot 6 任务（HangCup、FoldTowel、OrganizeTools、StorePaddle、PickOutBattery、DisconnectEthernet 或按任务名映射重选）上测 held-out 平移/旋转误差、事件 F1、抓取/放置相位误差；通过线：旋转误差相对 C1 基线下降 ≥10%，事件 F1 ≥0.80（离线），整体主任务误差不退化（≤+0.5pp）。
- **E8b（在线）**：PV-C 最小提交后做 A/B（C1 vs C1+C14），通过线成功率提升 ≥1.0pp 且无接口拒绝/延迟回归；否则回滚。
- 备选观测：对单臂/双臂分别报告；检查是否主要改善旋转敏感任务（插入/折叠/码放）。

## 4. C15 · BiCoord：双臂角色-相位图与协调辅助

### 4.1 动机与差异

- **动机**：大约一半桌面任务需要双臂（折叠、收纳、码放、拔插、传递），两臂存在“支撑-操作-交接”角色和先后依赖；单臂动作头/单帧模型容易把两臂当独立通道，或无法区分谁先动、谁保持。runs 中任务间/系统间差异提示接触时序是关键。
- **与现有**：C1 是多时域预测；C14 是单臂位姿参数化；C7 恢复对按状态匹配；C13 只按任务/帧/相位权重。C15 新增**双臂联合图**：节点为两臂阶段/角色，边为相对 SE(3) 与领先-跟随关系；用于辅助监督、相位采样和恢复对匹配。

### 4.2 自动伪标签与图构造

```
for each task i, episode e:
  for arm a:
    从 g_t 的差分/分位数阈值切出 close/open 事件，得到接触段
    r_{a,t} ∈ {idle, pre-grasp, grasp, transport, release, support}
      # 由事件前后固定窗口 + 是否闭合 + 位移/高度启发式标注，无人工标签
  for frame t:
    T_rel,t = inv(T_{L,t}) * T_{R,t}
    d_t = ||p_L - p_R||; θ_t = d_geo(R_L,R_R)
    lead_t = sign(cross-correlation(event_L, event_R))  # 领先臂/滞后
    G_t = (r_{L,t}, r_{R,t}, T_rel,t, d_t, θ_t, lead_t)
  # 统计相位模板：按任务/任务族将事件序列对齐到归一化时间 [0,1]，
  # 用 DTW/分位区间得到无监督相位 φ_t（与夹爪事件对齐）
```

辅助任务（轻量双 token 注意力或状态 MLP，不新增输入键）：

1. 下一事件预测：`close/open` 左右臂，horizon 1..T_a；
2. 角色预测：$r_{L,t}, r_{R,t}$ 分类；
3. 相对位姿预测：未来 $h$ 步的 $T_{L,t}^{-1}T_{R,t}$ 平移/测地旋转；
4. 可选交接/领先预测：哪一臂先进入 grasp/transport。

**接入训练**：
- 总损失加 $\lambda_{bi} L_{bi}$（事件 BCE + 角色 CE + 相对位姿 Huber/geodesic），与 C14 共享位姿表示；λ 用 pilot 选，不压过主动作损失。
- C13 的任务内相位 boost 可使用 C15 的 phase/role/交接段定义，仍是任务内归一化；C7 恢复对优先匹配同任务、同相位、同角色/领先关系的片段，避免把不同双臂阶段的片段拼成不真实恢复对。
- 在线只用观测到的双臂状态/事件与已训练辅助头，不改变动作 API；图计算每帧 O(1)（仅 2 个臂 token + 若干向量）。

### 4.3 复杂度/资源

- 事件/相位伪标签：O(F) CPU 分钟级；存储每帧少量离散/连续统计（约几十 MB 级），可与 C13 索引共用。
- 模型：双 token cross-attention 或门控融合，参数量相对主模型 <1–3%；在线额外计算目标 <1–3ms，不新增服务调用。
- 资源：与 C14 共享 pilot GPU；无需额外数据。需人工抽检 6–10 段事件/角色标签，成本低。

### 4.4 正确性与风险

- **正确性依据**：夹爪开合是可由物理状态直接观测的事件，不依赖语言/物体标签；相对变换 $T_L^{-1}T_R$ 是刚体不变量，对基座系全局偏移不变；角色/相位是从事件序列派生的弱监督，不声称是唯一真实分工。
- **风险**：
  - 单臂阶段两臂都打开/静止，事件稀疏 → 角色伪标签类别不平衡与误标；回退：只用事件预测 + 相对位姿，不用角色 CE；按类别加权。
  - 相位/事件阈值对夹爪单位敏感 → 用每数据集分位数并在 PV-A 检查 API 状态单位一致。
  - 辅助损失过强伤害主动作 → λ 上限 + held-out 动作误差守门；不通过则只保留 C14。
  - 双臂任务覆盖不足 → 按任务名/首帧人工审阅筛出双臂子集做专项评估（不按任务路由上线，只做验证分层）。

### 4.5 实验与通过线

- **E9a（离线）**：在双臂 pilot 子集上测事件 F1、角色 macro-F1、相对位姿误差、角色/相位图对片段匹配的可分性；通过线：事件 F1 ≥0.80、角色 macro-F1 ≥0.60（弱监督上限不高，重在看增益），C7 恢复对 top-1 相位一致率提升 ≥10pp。
- **E9b（在线 A/B）**：C1+C14 vs +C15 的成对提升 ≥0.8pp（双臂任务分层），非双臂任务不退化；通过才保留。与 C14 一起只作为内部辅助，不改变输出接口。

## 5. C16 · StereoGeoGuard：已标定双目的条件性几何锚定

### 5.1 设计

- **输入**：API 的 `cam_left_high/cam_right_high`（可能与数据集 `head_stereo_left/right` 对应，A2 未确认）；标定来自 `meta/info.json camera_params.head_stereo`（K_l/K_r、畸变、R、T、rectified=True），以及 [uni_calib](https://github.com/unitreerobotics/uni_calib) 与 G1 标定文档。
- **第 0 步（必须先做，零训练）**：离线取若干演示帧，用 K/R/T 做极线校正检查：特征匹配/稠密光流后的竖向视差残差、水平视差符号与 baseline 方向；若 `cam_left_high/right_high` 与 `head_stereo_left/right` 映射不符，尝试左右交换或声明 A2 未通过。**A2 不过则直接剪除 C16，不阻塞 C14/C15。**
- **第 1 步（几何编码）**：在官方头双目视频上用 photometric warp + 平滑/遮挡置信度做自监督视差/深度编码（不引入外源数据；若 A6 允许外源预训练，可用轻量立体模型但必须做域适配）；用标定尺度得到相对深度/点云统计，送入 C14/C15 的共享表示，作为低权重几何 token。
- **第 2 步（一致性门）**：运行时输出 $s_t^{geo}$（双侧重投影/视差置信度/深度异常分）并与 C14 的位姿残差/夹爪事件联合判定：若几何置信度低或残差超阈，C4 进入恢复/保持模式（回退到上一有效 chunk 或保守锚定）；不直接输出动作。
- **为什么是 P2**：没有深度 GT/物体位姿标注；AV1 压缩、低纹理桌面、反光/透明物体（杯、瓶、袋）会让立体匹配失效；在线双路图像增加编码/带宽；估算 1px 视差在 0.5m 约 1.5cm、1m 约 6cm 深度误差，远距离不可用作精确动作目标。

### 5.2 复杂度/资源/风险

- 离线自监督立体训练：额外 1 张 GPU 数天级（pilot 可先用传统 SGBM/RAFT-Stereo 离线评估）；在线推理若用轻量网络估计 +10–25ms（实测为准），可能触及 C2 延迟预算 → 仅在 E5/PV-A 通过后启用，否则只做离线特征或剪除。
- 资源/带宽：可用 `image_resize` 将双目降到 240×320 减负，但必须 A/B 验证几何/精度；优先不影响主策略输入分辨率。
- 风险：A2 映射错（高/高，先离线验证）、A6 不允许外源权重（改用纯官方自监督或放弃）、双目标定与实机安装偏移（用在线重投影残差监控）、低纹理/反光失效（置信度门+回退）、延迟超标（剪除或离线化）。
- 实验 E10：A2 极线残差通过 → 离线深度/几何一致性 AUC；通过线：对 C14 位姿误差/恢复检测 AUC 有正增益（>0.75）且在线延迟 <预算 10%；否则剪除。

## 6. 创新点清单（含动机、与现有差异、可行性、资源、步骤、风险）

| ID | 动机 | 与现有方案差异 | 可行性 | 所需资源 | 步骤 | 风险/回退 |
|---|---|---|---|---|---|---|
| C0 协议适配 | 接口/键/token/pivot 错直接零分；v2 新增偏移/缩放 | 在 R3 C0 上加 `obs_delta_indices`/`image_resize`/双 token 检查 | 官方 README+本地 mock 可完全复刻 | CPU、PV-A | 实现 metadata 校验、只发声明键、history pad、N 端口隔离；chaos 10k | 键/语义变化→邮件+保守默认；回退 joint/pivot 查表 |
| C1 MH-Chunk 多时域 | 同步整块执行需一次做对、远端误差需覆盖 | 保留 R3 主框架；C14/C15 作为头/损失插入 | 已有训练代码与 E1 曲线方法 | 1 GPU、官方数据 | 固定 N/T_a；多 horizon flow/回归；E1 误差曲线 | 延迟/远端饱和→稀疏 horizon；回退单 horizon |
| C2 固定 N/T_a 低抖动服务 | 交互质量/统计稳定性隐性分 | 继承 R3；加入 N=3 并发共享后端压测 | 参考实现支持多端口 | CPU/GPU 服务 | 固定配置、P99 监测、共享模型批处理 | 并发串扰/超时→独立进程回退 |
| C3 verifier + 固定 N BoN | 候选质量排序提升成功率 | 继承；C14/C15 表征可供 verifier | PV-B 可离线排序 | 轻量 verifier、GPU | 训练 verifier、AUC 门、N=1 回退 | 代理失配→N=1；AUC<0.85 剪 |
| C4 边界监控+恢复 | 真机分布偏移/错误累积 | 接入 C14 位姿残差与 C16 几何置信度 | 无需新数据，规则+前向代理 | CPU/轻量模型 | 设边界残差门、恢复模式、FPR<5% | 误恢复→保守返回上一有效块 |
| C5 腕部中心动作 | 腕部视角/相对动作有利 | **并入 C14**（不再单独调参） | 已有 | — | 作为 C14 的局部偏置/锚定特例 | 无增益即关 |
| C6 演示检索增强 | 相似状态检索历史动作可低成本提效 | 继承；用 C15 相位/角色做检索键 | 官方演示检索实时可行 | 向量库/CPU | 建索引、top-1 误差<10ms、pilot A/B | 检索噪声→降权/关闭 |
| C7 恢复对构造 | 合成失败恢复训练提升鲁棒性 | 恢复对按 C15 相位/角色匹配、受 C13 来源守门 | 仅需官方轨迹拼接+可行性过滤 | CPU 索引/GPU 微调 | 构造 R、加 recovery token、守门 G | 不真实恢复对→r_rec 回零 |
| C8 评分步 prompt/语言锚 | 语言/评分线索引导任务进度 | 基于任务名映射修正与数据语言核验 | 低算力 | prompt 模板/CPU | 构造任务对照表、训练语言增广 | 映射错→使用真实 `observation.language` |
| C9 外部数据共训 | 扩充数据可提升泛化 | 继承 P2；受 A6 合规限制 | 依赖许可/资源 | 外部数据/GPU | 先问合规，再小规模验证 | A6 不允许→关闭；分布漂移→回退 |
| C10 离散 token/检测式动作 | 混合离散/连续可能提高可解释性 | 继承 P2；不阻塞 C14/C15 | 需额外训练 | GPU | 对比 tokenizer 与连续头 | 不优于基线→剪除 |
| C12 测试时视觉增广 | 真实世界光照/压缩/位姿变化 | 继承；与 C14 旋转不变性互补 | 低成本离线/在线 | CPU/GPU | 轻度颜色/JPEG/resize 增广，验证不伤精度 | 过度增广→关闭 |
| C13 MiX-32 v4 | 32 任务宏平均与帧长差 6×；需任务内相位/运动平衡 | **改为每任务固定 1/M**、任务内归一化、恢复对相位匹配 | 18.28M 帧可索引 | CPU、无 GPU | 审计→建索引→任务均匀采样→守门 | 相位误标/守门误判→b≡1、r_rec=0 |
| C14 AnchorPose | 接触位姿/旋转误差与基座偏移是核心缺口 | 新增锚定 SE(3)+测地损失+事件位姿辅助+重锚；可辅助 joint 输出 | 数据已有 EE/gripper/valid，无需新接口 | GPU pilot + CPU 预处理 | 伪标签审计→加损失/头→E8a 离线→PV-C A/B | 旋转/事件噪声→仅测地或回退 C1；A8 不符→只做辅助 |
| C15 BiCoord | 双臂角色/交接/相位时序缺失 | 新增双臂角色-相位图、相对位姿/事件辅助，接 C13/C7 | 夹爪事件可自动标注，无新 API | 与 C14 共用 GPU/CPU | 事件/角色抽检→图特征→E9a/E9b | 伪标签差/过拟合→λ 上限或关闭角色头 |
| C16 StereoGeoGuard | 真实世界视角/尺度变化需几何锚定 | 用标定双目做条件性几何 token/一致性门 | 标定在 info.json；但依赖 A2/A6/低纹理 | 额外 GPU（可选）、带宽 | A2 极线验证→自监督深度→AUC/延迟门→启用或剪除 | 映射错/低纹理/超预算→剪除，绝不影响 C14/C15 |

> 所有创新点都不改变推理 API 的必需输出；新增训练目标/辅助头/内部索引均可在现有协议内实现。C9/C10/C16 的任何上线都必须先过 PV-A 与预算门。

## 7. GRACE v4 接入与 PV 更新

```
obs (v2: 只声明需要的键 + 可选历史堆叠 + image_resize)
  → C0 协议适配（token/pivot/形状检查）
  → 视觉/状态编码（4 路相机特征 + EE/夹爪历史 + C16 可选双目几何 token）
  → 共享时空骨干（C1 多 horizon）
      ├─ 动作头（flow/回归）+ C14 AnchorPose 相对 SE(3) 头 + 事件位姿辅助
      ├─ C15 BiCoord 双臂角色-相位/相对位姿辅助
      └─ C13 v4 采样分布（任务 1/M、任务内归一化）
  → C3 verifier（固定 N）+ C4 边界监控（位姿残差/几何置信）→ chunk + pivot
  → 执行（同步整块）
```

- **PV-A 增量**：在旧 chaos 套件增加：v2 offset 非递增/正向/超长历史、缺历史 pad、`language` 非 `[0]`、resize 键不在 obs、`meta.token` 缺失/错配、`control_space` 与动作键不匹配、N=3 并发 reset；通过线仍是零 `ACTION REJECTED`、零 NaN、零串扰、P99 预算。
- **PV-B 增量**：离线前向代理加入 EE 位姿/夹爪事件预测头，报告 C14/C15 变体排序；仍只信**排序**与保真门（EE 滚出误差阈值），不声称绝对成功率。C16 若要上线，必须先在 PV-B/E10 显示对恢复检测 AUC 的正增益。
- **PV-C 增量**：首提交继续最小系统（C0 + 轻量基座 + 默认 C13 v4）。**优先证伪顺序**：A1 pivot 映射、A2 相机映射、A8 是否可做 ee、A4 语言/任务映射、A3 是否预取/延迟。首提交成功后再依次 A/B：C14 → C15 → C13 修正 → C16（仅过门）。

## 8. 实验计划与资源时间表

### 8.1 实验清单

| ID | 内容 | 通过线 | 依赖/门 |
|---|---|---|---|
| E0′ = PV-A | v2 chaos + 10k 随机 episode + N=3 并发 | 零拒绝/零 NaN/零串扰/P99 | 任何提交前 |
| E1 | T_a/多 horizon 误差曲线、C1 基线 | 多 horizon ≤ 最佳单 horizon | A13/A9 审计后 |
| E1.5 = PV-B | 保真门 + C14/C15/C16 变体排序 | EE 滚出误差 <ε_f；只作排序 | E1 |
| E2 | verifier AUC / N 增益 | AUC>0.85；N=4>N=1 | E1.5 |
| E3 | 边界监控 FPR/AUC | FPR<5%；AUC>0.8 | E1.5 |
| E8a/E8b | C14 位姿/事件离线 + PV-C A/B | 旋转误差↓≥10%，事件 F1≥0.8；在线 +≥1pp 且延迟达标 | E0′+E1.5+PV-C |
| E9a/E9b | C15 双臂伪标签/相位匹配 + 在线 A/B | 事件 F1≥0.8；双臂分层 +≥0.8pp | E0′+E1.5+PV-C |
| E10 | C16 A2 极线检查 + 深度/恢复 AUC + 延迟 | A2 通过；AUC>0.75；延迟增量<预算 10% | A2/A6；不通过直接剪除 |
| E6 = PV-C | 最小提交（N=1/T_a=16 或 E1 最优点） | 零接口错；A1/A2/A4/A8 有实测 | E0′+C13 审计 |
| E7 | 机制 A/B | 可复现正增益 | E6 |

### 8.2 资源与排期（基线方案；可按实际算力压缩）

- Week 1：v2 协议适配/PV-A；32 数据集元数据与语言/pivot 三列映射审计；C13 索引（18.28M 帧，CPU 分钟级）；C14/C15 事件伪标签审计与人工抽检。
- Week 2：C14 离线 E8a（pilot 6 任务）；C15 离线 E9a（双臂子集）；PV-B 保真门；同时跑 E1（T_a/多 horizon）。
- Week 3：C14/C15 小规模在线候选；PV-C 最小提交（先 A1/A2/A4/A8）；根据实测修正 pivot/相机映射/语言。
- Week 4：C14/C15 的 PV-C A/B；C3/C4 合并位姿残差；C13 α/γ/r_rec pilot 扫参（不扫 τ）。
- Week 5–6：全量训练 + 最终提交；C16 仅在 A2/A6/延迟门通过且有剩余算力时作为低权重补充；否则归档为负结果。
- 计算预算分配合计建议：70% C14+C15+C1 主训练/消融，20% verifier/PV-B/恢复，10% C16 评估与保险；C16 超支即停。

## 9. 风险登记（R4 增量；继承 R3 §7 全表）

| 风险 | 概率/影响 | 缓解/监测 | 回退 |
|---|---|---|---|
| A2 相机映射错（cam_*_high ↔ head_stereo_*） | 中/高 | 离线极线残差检查；PV-C 少量提交观察 | 交换映射或关 C16；主策略用已验证相机 |
| 官方任务名/HF 名/语言不一致 | 高/中 | 三列对照表 + 样本 `observation.language` 核对；6 组歧义人工核查 | 若不确定，用语言字符串而非硬编码任务名；pivot 输出头+保守查表 |
| C14 旋转标签噪声/万向锁 | 中/中 | valid mask、旋转 geodesic 分布审计、SVD 正交化 | 只用测地损失/回退 C1 |
| C15 事件/角色伪标签漂移 | 中/中 | 每数据集分位数阈值、人工抽检、类别加权 | 关闭角色 CE，保留事件/相对位姿；再差关闭 C15 |
| 任务均匀采样牺牲简单任务/相位样本 | 中/低 | 任务宏平均 + 分层 holdout + 守门 G | 恢复 ε 下限/微调任务权重，但保持总任务质量可追踪 |
| 4 路相机/历史堆叠导致延迟或编码超预算 | 中/高 | 只声明必要键；原图 vs resize A/B；C2 P99 | 图像只 `[0]`、降维 resize、必要时只保留头/腕关键视角 |
| 官网 WAF 持续导致榜单/规则不可复核 | 中/中 | 邮件索取规则/任务卡/明细；索引快照标注弱先验 | 以 PV-C/E7 实测为唯一依据 |
| C16 双目在低纹理/远距失效 | 高/中 | 视差置信度门、A2/A6 前置、只作低权重 | 直接剪除 C16 |
| 14B 世界模型/外源数据诱惑导致时间/合规风险 | 中/高 | 明确不上线 14B；A6 未批不碰外源数据 | 只用 PV-B 轻量代理与官方数据 |

## 10. 来源清单（检索日期均为 2026-12-20，另有标注除外）

- 官网榜单：<https://unibot.unitree.com/leaderboard.html>（静态索引快照；直连动态页/WAF HTTP 567）
- 官网 runs：<https://unibot.unitree.com/runs.html>（同上）
- 官网任务/规则：<https://unibot.unitree.com/challenges.html>、<https://unibot.unitree.com/>（动态页直连 HTTP 567；任务数 32 / 30,000+ demos / 169h 来自公开页面快照）
- 提交协议 v2 README：<https://github.com/unitreerobotics/unibot_submission>（commit `edd0a1c`，2026-08-21；初版 `caa0f38`，2026-06-26；README 对 `metadata`/obs/action/token/§6 的说明）
- 提交仓库 diff：`https://api.github.com/repos/unitreerobotics/unibot_submission/compare/caa0f38...edd0a1c`（v2 新增 frame-skipping stacking、image scaling、传输序列化改动）
- HF 数据集集合：<https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset>；API：`https://huggingface.co/api/collections/unitreerobotics/unibot-v1-challenge-dataset`（32 项、`totalEpisodes`、`numRows`、lastModified）
- 数据集元数据/标定示例：<https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/info.json>（`camera_params.head_stereo`、features、fps=30、total_frames）
- 数据集页面/数据卡版本与许可：各 `unitreerobotics/G1_Dex1_*` 数据集卡（LeRobot v3.0，Apache-2.0；lastModified 2026-10-14）
- G1 标定资料：<https://github.com/unitreerobotics/uni_calib>；<https://github.com/unitreerobotics/unitree_sim_isaaclab/blob/main/doc/camera_calibration.md>
- MolmoAct2：<https://arxiv.org/abs/2605.02881>（2026-05；MolmoER、OpenFAST、flow-matching action expert、MolmoThink、BimanualYAM 720h）
- WALL-OSS-0.5：<https://arxiv.org/abs/2605.30877>；<https://huggingface.co/x-square-robot/wall-oss-0.5>（4B MoT、gradient-bridged co-training、20+ embodiments、单帧限制）
- DreamZero：<https://arxiv.org/abs/2602.15922>（NVIDIA GEAR，14B video diffusion WAM、7Hz、48-step、500h）
- DM0：<https://arxiv.org/abs/2602.14974>（2B、Qwen3-1.7B、flow-matching expert、embodied spatial scaffolding CoT）
- 其他竞品：PI-0.5、Spirit-v1.5、GigaBrain-0、GR00T N1.5 的架构/数据描述来自其公开项目页/论文页与官网 details 索引；本轮不把未核实的参数当硬事实。
- 本地状态文件与既有研究：`/home/runner/work/xuen/xuen/workspace/research.md`、`workspace/rounds/best.md`、`workspace/rounds/cand-20261219-212440-r1.md`（R3/R2 继承依据，检索/读取 2026-12-20）。

> 备注：`leaderboard.html`/`runs.html`/`challenges.html` 与任务详情页由 JS 动态渲染；本轮用 `webfetch` 只得到静态骨架，直连 `curl` 得 HTTP 567 人机验证页，故榜单/runs 数值均以「官网静态索引快照」引用，未被独立复核。数据集/README/标定/论文页面可直读，置信度较高。

## 11. 下轮迭代计划与一句话押注

1. 完成 v2 协议 mock 与 C13 索引；人工核对 32 个任务的三列映射、`observation.language` 与 pivot 首行值（先关 A1/A2/A4 的高风险）。
2. 跑 C14/C15 的最便宜证伪实验：C14 先做离线旋转/事件误差消融，C15 先做事件 F1 与双臂子集可分性；过门才进 PV-B、PV-C。
3. PV-C 首提交先证伪 pivot/相机/语言/动作语义，再按 C14 → C15 → C13 修正的顺序做在线 A/B；C16 仅在第 5–6 周有剩余预算且 A2/A6/延迟过门时试点。
4. 若 C14/C15 任一在线 A/B 无正增益，立即回滚到 C1+C13 v4，保留 N=1/T_a=16 的安全基线；所有负结果写回本文件避免重复踩坑。

**一句话押注：在官方数据 <170h、榜首 <30%、协议 v2 提供免费历史堆叠且不换大模型的约束下，押注 C14 AnchorPose（SE(3) 锚定+测地旋转+夹爪事件位姿）与 C15 BiCoord（双臂角色-相位图），以 C13 任务均匀配比作地基，C16 双目几何只作条件性对冲。**
<!-- ARTIFACT:END -->

<!-- IDEA:START -->
# 9. 灵感链：位姿估计 × 真实世界泛化 × 双臂协调（新循环 · 第 3 轮）

> 继承声明：本文件已有内容为 R3 方案 v3（新循环第 2 轮，C0–C13、PV-A/B/C、A1–A13 与竞品弱先验）；本轮按序为**新循环第 3 轮（方案 v4）**，不推倒重来。继承 C0–C12、PV 栈与协议/工程结论；**修正 C13、关闭 A13、更新竞品识别**，并新增 **C14 AnchorPose、C15 BiCoord、C16 StereoGeoGuard**。
>
> 检索日期：**2026-12-20**。官网动态页与 `leaderboard_data.json` 直连仍返回 HTTP 567/WAF；本轮榜单、runs 与任务页数值来自官网静态索引快照，已标为「官网索引快照 · 待动态页复核」。数据集元数据经 Hugging Face API 与 `meta/info.json` 直接读取；提交协议经 GitHub `unibot_submission` README 与版本 diff 直接读取；论文来自 arXiv/公开页面。

## 9.0 本轮直接思考过程（证据 → 约束 → 机制 → 押注）

1. **先看“最强的人有多强”**：官网索引快照的 TOP8 成功率为 29.7%→20.5%，榜首 MolmoAct2 也只有 29.7%（步骤分 39.0）；runs 页显示同一批系统在不同任务上从 19.1% 到 33.4% 大幅波动。结论不是“抄某个模型”，而是**所有队伍都卡在接触操作的精度、时序与双臂协同**，且没有任何系统强到可以靠跟随策略取胜。([leaderboard.html](https://unibot.unitree.com/leaderboard.html)、[runs.html](https://unibot.unitree.com/runs.html)，检索 2026-12-20，静态索引快照)
2. **再看公开系统给了什么提示**：MolmoAct2 把 VLM、OpenFAST 离散动作 tokenizer、flow-matching 动作专家与自适应深度/几何 token 组合起来；WALL-OSS-0.5 用 4B 级 MoT、20+ 本体共训但明确受单帧输入与固定 26D 动作空间限制；DreamZero 用 14B 视频扩散做世界-动作联合模型、7Hz、48 步 chunk，强但重；DM0 只有 2B、Qwen3-1.7B 加 flow-matching 专家与空间脚手架 CoT。可偷的设计教训是**几何/位姿信息、时序历史、双臂结构先验**；不可直接搬的是 14B 在线视频模型与未经验证的外源数据。([MolmoAct2](https://arxiv.org/abs/2605.02881)、[WALL-OSS-0.5](https://arxiv.org/abs/2605.30877)、[DreamZero](https://arxiv.org/abs/2602.15922)、[DM0](https://arxiv.org/abs/2602.14974)，检索 2026-12-20)
3. **把约束钉死**：官方数据只有 32 个任务、33,276 episodes、18,282,246 帧 = 169.28h @30fps；任务帧长从 186.5 帧/ep 到 1,127.0 帧/ep，帧占比 1.06%–6.56%（相差 6.16×）。此前 A13 的“55h vs 169h”张力已解决；也正因为帧长差这么大，**按自然帧或按 episode 数配比都不等于宏平均最优**，C13 必须把每个任务的总采样质量固定为 1/M，并在任务内归一化。([HF collection](https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset)、各数据集 `meta/info.json`，检索 2026-12-20)
4. **找接口上免费的结构信号**：协议 v2 允许 `obs_delta_indices` 按 key 指定任意非负偏移/历史堆叠（如 `[-10,-5,-2,0]`，要求严格递增、偏移 ≤0），并允许 `image_resize`；但只发送声明键、`language` 必须为 `[0]`，且 token 要在 `metadata` 与每次 `meta.token` 两处一致。因此我们不必改接口就能拿到**多帧 EE/夹爪历史、速度与事件时序**——这恰好是位姿估计和双臂相位识别最需要、且单帧大模型缺少的输入。([unibot_submission README](https://github.com/unitreerobotics/unibot_submission)，commit `edd0a1c`，检索 2026-12-20)
5. **从数据里确认“位姿是核心”**：数据提供双臂 `ee_pose_gripper_base [6]`、夹爪开合、`recomputed_ee_valid`、torso 系 ee、四路相机与 `camera_params`（头双目 `head_stereo` 已 rectified，`T≈[-58.25, -0.17, 0.58]`，K/畸变/R/T 全给出；另有腕部相机内参）。同时 `action.pivot` 并非全零：32 个数据集首行中约 29 个为 `[0,0,0,0,0.15,0,0.74]`，高度随任务取 0.689–0.740，FoldTowel/StorePaddle 的第 4 维为 0、OrganizeTools 为特殊值；说明 pivot 是任务条件量，错误默认会直接毁掉姿态。([meta/info.json](https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/blob/main/meta/info.json)、[uni_calib](https://github.com/unitreerobotics/uni_calib)，检索 2026-12-20)
6. **形成本轮机制**：不换大模型、不改协议，做三件可验证的小改动——(a) 把双臂动作显式写进锚定 SE(3) 空间并用测地旋转损失、夹爪事件位姿辅助头训练，得到 **C14 AnchorPose**；(b) 用夹爪事件和两臂相对位姿自动构造角色-相位图，得到 **C15 BiCoord**；(c) 用已标定的头双目几何做**条件性**的真实场景几何锚定与一致性门 **C16 StereoGeoGuard**，但把 A2 映射、A6 外源依赖与在线延迟作为硬门槛，不过门则剪除。
7. **砍掉什么**：不把 14B 视频世界模型搬到在线端（DreamZero 表明路线可行，但 7Hz/重模型与同步协议低抖动目标冲突，只保留离线 PV-B 的轻量前向代理）；不押“按任务路由/专攻”（仍遵 R2 定义 1 的“没人强”结论）；C5 的腕部中心动作并入 C14 的锚定参数化，不再单独调参；C4 保留边界监控并接入 C14 的位姿残差信号，不再另起炉灶。

## 9.1 本轮新增/修正的硬事实

### 9.1.1 榜单与任务级信号（官网索引快照，检索 2026-12-20，待动态页复核）

| 排名 | 展示名（details 页全名） | 成功率 | 步骤分 |
|---|---|---|---|
| 1 | MolmoAct / DexHacker（**MolmoAct2**） | 29.7% | 39.0 |
| 2 | WALLOSS / Generalist Robotics（**WALL-OSS-0.5**） | 28.5% | 38.9 |
| 3 | DreamZero / World Model Lab（**DreamZero**） | 27.9% | 37.9 |
| 4 | spirit / VLAGO（**Spirit-v1.5**） | 25.9% | 34.4 |
| 5 | DM / Embodied AI Institute（**DM0**） | 23.5% | 31.7 |
| 6 | PI / RoboReasoner（**PI-0.5**） | 22.8% | 30.6 |
| 7 | GigaBrain / xembody（**GigaBrain-0**） | 22.6% | 29.5 |
| 8 | gr00t / Humanoid Dynamics（**GR00T N1.5**） | 20.5% | 28.1 |

- runs 页可见任务级样本：DreamZero Paper Cup Stacking 25.9/35.2、Fold Towel 23.3/31.6；Spirit-v1.5 Organize Pencil Case 21.2/28.1、Color Arrangement 25.7/34.2、Disconnect Ethernet 33.4/44.4；DM0 Organize Tools 19.1/25.8；PI-0.5 Pick Out Battery 23.4/31.5、Unlock 28.2/37.8。虽有跨模型不可比 caveat，但**任务/系统跨度 ≥14pp** 说明“一个通用策略全任务同优”远未成立，错误主要在长程接触/对准任务。
- 本轮纠正 R2 的模型识别混淆：之前的“PI-0.5=GR00T/MolmoAct2 待查”更新为上面的真实全名；R2 的弱先验数值与“共享能力缺口”判断保留。

### 9.1.2 冻结的数据审计（A13 关闭）

- 32 个数据集合计：`totalEpisodes=33,276`、`totalFrames=18,282,246`、总时长 169.28h（30fps），与官方 169h 一致 ⇒ **A13 已解决**。
- 极值：最短 HangCup（1043 ep，194,564 帧，186.54 帧/ep，1.06% 帧占比）；最长 ToolboxStorage（1064 ep，1,199,136 帧，1127.01 帧/ep，6.56% 帧占比）。任务帧长差 **6.04×**、帧占比差 **6.16×**。
- 其他关键值：ColorArrangement 最多 episodes（1533，625,771 帧）；PaperCupStacking 最少 episodes（969，402,646 帧）；StorePaddle 1,072,466 帧；SpellRobot 951,972 帧；FoldTowel 814,363 帧；ArrangePlates 683,859 帧。可见 episode 数与帧数排序并不一致，**不能再用 episode 数代替帧预算做配比/采样推断**。
- 32 个数据集均为机器人 `Unitree G1`、Dex1、四路 640×480 AV1 相机（`head_stereo_left/right` + `wrist_left/right`）、30fps；`meta/info.json` 内有相机标定 `camera_params`。数据卡 v3.0、Apache-2.0；集合元数据最后更新 2026-09-11，各数据集最后修改 2026-10-14。
- 任务名与 HF 数据集名存在 6 组需要显式映射的歧义：`Open Pill Bottle↔PourOutMedicine`、`Clear Plates↔ArrangePlates`、`Stack Cups↔StoreCups`、`Fruit Basket Collection↔FruitCollection`、`Store Racket↔StorePaddle`、`Conveyor Food Sorting↔ConveyorSorting`。在映射确认前，C13 的任务级统计、C8 的任务 prompt 与 pivot 查表都必须使用“官方任务名 ↔ HF 名 ↔ 语言指令”三列对照，不能用模糊字符串匹配（A1/A4 仍需实测）。

### 9.1.3 协议 v2 的可用性与边界

- `metadata` 字段：`control_space`（`"joint"` / `"ee"` 二选一）、`obs_delta_indices`（键选择要发送的 obs；值为严格执行递增的 ≤0 帧偏移，按旧→新排列，缺历史用首帧 pad；`observation.language` 必须 `[0]`）、`image_resize`（`[h,w]`，评测端 `cv2.resize(frame,(w,h))`，键必须已在 obs 中声明）、`action_chunk_size=T_a`、`token`。
- 动作接口：`"joint"` 模式返回 `action.left_arm/right_arm [7]`；`"ee"` 模式返回 `action.left_ee_pose_gripper_base/right_... [6]`；两种模式都返回 `action.left_gripper/right_gripper [1]` 与 `action.pivot [7]`（每帧形状 `(T_a, ...)`），另有 `meta.token`。每步同步 `get_action → 整块执行`。`T_a` 是固定元数据，`meta.token` 每次必带且与握手 token 相同。
- 约束推论：只声明模型真正消费的键可省带宽；用状态历史（如 `[-4,-2,0]`）几乎零成本获得速度/事件信息；图像历史放大编码与传输成本，应先做 A/B 再决定是否使用 `[0]` 还是 `[-4,-2,0]`；同步整块执行下不能假设跨块时间集成。C0/PV-A 必须覆盖这些语义（特别是非法/非递增偏移、缺历史 pad、language `[0]`、resize 键顺序、双 token、N=3 端口隔离）。

### 9.1.4 竞品设计教训（公开资料，检索 2026-12-20）

| 系统（排名） | 公开事实 | 可借鉴 | 不照搬 |
|---|---|---|---|
| MolmoAct2（#1，29.7%） | MolmoER VLM（3.3M samples）+ OpenFAST 离散动作 tokenizer + flow-matching 动作专家（per-layer KV conditioning）+ MolmoThink 自适应深度/几何推理；720h `MolmoAct2-BimanualYAM` 双臂数据 | 几何/深度 token 与双臂数据确实有信号；离散 token 与连续动作 expert 可混合 | 不在本地复刻其训练规模；只借位姿/事件辅助表征 |
| WALL-OSS-0.5（#2，28.5%） | 4B MoT（Qwen2.5-VL-3B + action expert），gradient-bridged 共训离散动作/多模态/flow matching；20+ embodiments；限制为单帧图像输入、固定 26D 动作空间 | 单帧是公开缺口，协议 v2 允许的 `obs_delta_indices` 历史是我们可用的差异化输入 | 不追求 20+ 本体共训（A6/资源未知） |
| DreamZero（#3，27.9%） | 14B video-diffusion 世界-动作模型，7Hz、48-step chunk、500h 遥操数据；跨本体视频迁移 | “世界模型做 critic/恢复”方向成立；用离线 PV-B 即可验证，不必上线大模型 | 14B 在线视频扩散与 7Hz 低抖动目标冲突 |
| Spirit-v1.5（#4，25.9%） | 泛化 VLA；runs 显示 Disconnect Ethernet 33.4%、Organize Pencil Case 21.2% | 任务间差异大 ⇒ 需要任务平衡采样与双臂相位适配 | 不按任务路由/专攻 |
| DM0（#5，23.5%） | 2B 级 Qwen3-1.7B+感知编码器+flow-matching expert，Embodied Spatial Scaffolding CoT | 小模型+空间脚手架可竞争；2B 级容易低延迟部署 | 不依赖未公开的专有数据 |
| PI-0.5（#6，22.8%） | π0.5，VLM+flow matching，异构数据共训 | 配方广度是强项；外源数据不可用时优先官方数据内配方 | 不把“堆数据广度”作为唯一假设 |
| GigaBrain-0 / GR00T N1.5（#7/#8） | 分别为世界模型/规划路线与快慢双系统、跨本体预训练 | 快慢分离与 latent 规划可映射到 PV-B/C3/C4 | 预览分差在占位噪声带内，不做定量推断 |

> 情报纪律：官网动态数据本轮仍不能独立复核；TOP8 数值只作方向性弱先验，不用于证明任一机制优于另一机制。所有机制结论必须由 E1–E7 与 PV 栈产出。

## 9.2 形式化定义与三个机制

### 定义 1（C14：锚定 SE(3) 位姿与事件）

设臂 $a\in\{L,R\}$ 在时刻 $t$ 的基座系末端位姿为 $T_t^a=(R_t^a,p_t^a)\in SE(3)$（由 `ee_pose_gripper_base` 的 xyz+rpy 转来），夹爪开合为 $g_t^a\in[0,1]$，有效掩码为 $v_t^a$（来自 `recomputed_ee_valid`）。在 chunk 起点 $t_0$ 取锚 $T_{t_0}^a$，对 horizon $h=1..T_a$ 定义相对目标
$$\Delta T_h^a=(T_{t_0}^a)^{-1}T_{t_0+h}^a,\qquad \hat T_{t_0+h}^a=T_{t_0}^a\Delta\hat T_h^a.$$
模型在锚定系输出 $(\Delta\hat p_h^a,\Delta\hat R_h^a)$，再还原成基座系目标（输出层仍按协议转换回 rpy/关节，**不改变接口**）。旋转不直接用欧拉角 MSE，而用测地损失
$$d_{\mathrm{geo}}(\hat R,R)=\arccos\!\Big(\frac{\operatorname{tr}(\hat R^\top R)-1}{2}\Big),$$
平移用 Huber/Smooth-L1；事件辅助头预测未来 $h$ 步的夹爪 close/open 事件 $e_h^{close},e_h^{open}$ 及事件时刻的 EE 位姿，仅在 $v_t=1$ 时回传 pose 损失，事件损失在所有有效帧回传。

**与 C5 的差异**：C5 是“以腕部为中心的动作表示”；C14 是**完整的 SE(3) 相对变换 + 测地旋转度量 + 夹爪事件位姿监督 + 每 chunk 边界重锚**，并把 `recomputed_ee_valid` 作为数据质量门；它同时解决世界系/初态偏移下的泛化与旋转误差，且可在 `joint` 模式下仅作为辅助损失，或在 A8 验证后启用 `ee` 输出。

### 定义 2（C15：双臂角色-相位图）

对每臂 $a$ 从夹爪状态差分得到事件序列（关闭→夹紧→打开→松开），并用分位数阈值避免量纲依赖；由事件切出接触段。每帧构造图
$$\mathcal G_t=\big(\{L,R\},\ \underbrace{T_{L,t}^{-1}T_{R,t}}_{\text{相对位姿}},\ \underbrace{r_{L,t},r_{R,t}}_{\text{角色/阶段}},\ \underbrace{\ell_t}_{\text{领先-跟随}}\big),$$
其中角色 $r_{a,t}\in\{\text{idle, pre-grasp, grasp, transport, release, support}\}$ 由事件段自动伪标注，$\ell_t$ 由两臂事件/位移的互相关峰值与符号给出；节点特征还包含相对平移、测地旋转、双臂间距/速度。辅助头预测下一事件、角色与未来相对位姿；不新增任何 API 输入键，只复用双臂状态历史、腕部图像 token 与 C14 的位姿表示。

**与 C1/C5/C7/C13 的差异**：C1 只是多时域预测，C5/C14 是单臂位姿表示；C15 显式建模**两臂之间的角色分工和时序依赖**，并把相位图用于 C13 的“任务内相位归一化”与 C7 的恢复对匹配（优先同任务、同相位、同角色图的片段）。

### 定义 3（C16：双目几何锚定与一致性门，条件性）

使用 `head_stereo_left/right` 的已标定参数（`camera_matrix_left/right`、畸变、`R`、`T≈[-58.25,0,0]`、`rectified=True`）做两件事：(1) 在官方演示上用 photometric warp + 校准尺度做自监督立体深度/几何编码器（不依赖外源数据；若 A6 不允许外源预训练则只用官方数据）；(2) 计算几何一致性分数 $s_t^{geo}$ 与视差置信度，用 C14 位姿残差联合做恢复门。**先决条件**：离线用官方帧检验 `cam_left_high/right_high` 与 `head_stereo_left/right` 的极线/竖向视差残差，确认映射（A2）；映射不成立则尝试交换或直接剪除，不阻塞 C14/C15。

### 定义 4（C13 v4：任务宏对齐配比修正）

C13 的采样测度改为
$$q_i=\frac1M\quad(\tau=0,\ \text{固定，不扫}),\qquad P(i,e,t)=\frac1M\cdot\frac{1}{n_i}\cdot\frac{\tilde m_t b_{\phi_t}}{Z_i},$$
其中 $\tilde m_t$、$b_{\phi_t}$ 都在任务 $i$ 内归一化使每任务平均权重为 1；$Z_i$ 为任务内归一化常数。这样任务总采样质量恒为 $1/M$，不再受 1,127/186.5=6.04× 帧长差或 episode 数差影响；恢复对来源仍按 $r_{\mathrm{rec}}$ 注入并过守门 G，且恢复对按 C15 的角色/相位匹配。旧版“$\tau=0.5$、仅用 episode 数 1.26× 论证任务级问题很小”的判断作废：帧预算真正差 6.16×，需修。

## 9.3 想法分诊与优先级

| 项 | 变更 | 理由 |
|---|---|---|
| **C14 AnchorPose** | **新增，P0（主押注）** | 直接命中位姿误差/旋转漂移/真实世界基准系偏移；只改训练目标与动作头，不改接口、可低延迟 |
| **C15 BiCoord** | **新增，P0/P1（并列主押注）** | 直接命中双臂分工/交接/相位；自动伪标签，可在现有数据上验证 |
| **C16 StereoGeoGuard** | **新增，P2（条件性）** | 利用已标定双目与真实场景几何；先过 A2 映射、A6 数据与延迟门，否则剪除 |
| C13 MiX-32 | **修正，P0** | 任务采样改为 1/M、任务内归一化相位/运动权重；A13 关闭 |
| C0/C1/C2/C3/PV | 继承 P0 | C0 增加 v2 偏移/缩放验证；C1 为位姿/双臂提供共享时序骨干；C2 为在线低抖动；C3/PV 仍负责候选排序/恢复 |
| C4 | 继承 P1，接入位姿残差 | 用观测 EE 位姿与预测/指令的残差触发恢复；不再单独加新机制 |
| C5 | **并入 C14** | 腕部中心动作作为 C14 的锚定特例，避免重复调参 |
| C6/C7/C8/C9/C10/C12 | 继承 P1/P2 | C7 恢复对匹配接入 C15 相位/角色图；C8/C9 不新增假设 |
| C11、路由/专攻、跨块 temporal ensembling | 剪除不变 | 仍与“普适机制”和同步协议冲突 |

## 9.4 下轮待验证问题（继承并更新）

1. 以 2026-12-20 的官网索引快照为基线，动态页恢复后复核 TOP8 全名、逐任务矩阵与 runs 明细；确认榜单是否按任务宏平均。
2. **A13 已关闭**：169.28h、33,276 ep、18.28M 帧已对账；后续用“帧/ep 与帧占比”重算 C13 采样表。
3. 任务三列映射：官方任务名 ↔ HF 数据集名 ↔ `observation.language` 实际字符串；重点核对 6 组歧义映射与 `action.pivot` 任务表（A1/A4）。
4. C14：`recomputed_ee_valid` 失效率、rpy→旋转矩阵→rpy 的数值稳定性、测地损失权重、事件阈值；在 pilot 任务上测旋转误差与抓取成功是否提升。
5. C15：夹爪事件 F1、角色/交接伪标签一致性、双臂相位图在 FoldTowel/OrganizeTools/StorePaddle 等双臂任务上的可分辨性；角色图是否真的改善恢复对匹配。
6. C16：`cam_left_high/right_high` ↔ `head_stereo_left/right` 的极线残差与标定可用性；自监督深度在 AV1 压缩/纹理缺失下的置信度；在线延迟是否在 C2 预算内。
7. 协议 v2：非连续 `obs_delta_indices`、缺历史首帧 pad、`image_resize` 键存在性、`meta.token` 每步校验、N=3 端口并发与 reset 隔离的本地 chaos 全通过；同时验证 `image_resize` 是否改变预训练视觉尺度并影响精度。
8. pivot 任务查找表：在 A1/A2/A8 实测前，绝不全零 pivot；用首行审计值加任务映射做安全默认，PV-C 首提交验证。

## 9.5 本轮最大风险

**C14/C15 的收益只有在位姿标签噪声、双臂伪标签和真实世界相机/任务映射都受控时才会转化为宏平均成功率提升；而 A2/A1/A4 未确认、任务级评测明细不可直接复核、C16 双目几何在无深度监督下可能高方差。** 因此顺序必须是：先补数据/任务映射与协议验证（PV-A）→ 用 C14/C15 的小规模消融与 PV-B 排序验证 → PV-C 最小提交验证 pivot/相机/语言 → 再决定是否扩大训练与启用 C16。

## 9.6 一句话押注

**押注 C14 AnchorPose（锚定 SE(3) + 测地旋转 + 夹爪事件位姿辅助）与 C15 BiCoord（双臂角色-相位图），C13 修正为任务均匀配比；在官方数据不满 170h、榜首不到 30% 且协议 v2 提供免费历史堆叠的约束下，这是把“位姿精度 + 双臂协同 + 真实世界泛化”落到现有远程接口、无需换大模型和重协议的最高 ROI 路径；C16 双目几何只作条件性对冲。**
<!-- IDEA:END -->
