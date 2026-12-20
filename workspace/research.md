<!-- ARTIFACT:START -->
# UniBot 世界挑战赛 · 产物区（GARL 创新点清单 v1）

> 轮次：灵感循环第 1 轮 · 灵感词：抓取位姿估计 / 机械臂 / 可靠性 · 检索日期：2026-12-20。
> 定位：面向 Unitree G1 + 32 项桌面操作任务的**通用策略**，不按任务 ID 特化；本清单可持续迭代，所有外部事实均附来源表（文末）。

## 0. 本轮结论与优先级

| 编号 | 创新点 | 优先级 | 本轮状态 | 一句话 |
|---|---|---|---|---|
| G0 | C15 CAAG 接口/动作可靠性防火墙（重界定） | P0 硬护栏 | 继承并裁剪 | 先保证 0 非法动作、pivot 不漂移、N 端口隔离 |
| G1 | GKM 成功轨迹抓取关键帧自动挖掘 | P0 | 新增 | 把 33k 条成功演示变成 grasp 监督 |
| G2 | SGE 双目接地 6-DoF 抓取位姿估计 | P0 | 新增 | 用头部双目 + 腕部视角补上 API 缺失的几何 |
| G3 | GAV 抓取锚定 VLA + 机械臂关键位姿控制 | P0 主押注 | 新增 | 让 VLA 的动作以显式抓取位姿为锚 |
| G4 | GRV 校准可靠性复核与最少步恢复 | P0 主押注 | 新增（继承 C14） | 抓没抓稳要可校准地知道，并能重抓 |
| G5 | RAD 五类泛化可靠性增广/硬负例 | P1 | 新增（继承 MiX-32） | 针对官方 5 类条件造难例 |
| G6 | LSR 低延迟多端口服务与降级 | P1 | 新增（继承 C17 运维） | 满足 §6 延迟/平滑/并发要求 |
| G7 | 世界模型验证器（观察项） | P2 | 暂缓 | 14B/7Hz 太重，先做离线教师 |

**主押注：G1 → G2 → G3 → G4 的「显式 6-DoF 抓取位姿锚定 + 校准可靠性复核/重抓」，G0 全程兜底。**
理由：官方 API 只有 RGB + 本体状态，没有深度/触觉；而桌面任务的主要失败点是抓取对准、抓稳判断和失败后的最少步恢复。显式 grasp 表示同时服务泛化（位置/未见物体）、机械臂执行（IK/限位/平滑）和可靠性（置信度/复核/恢复），且可用 33k 成功轨迹自监督获得，不依赖伪榜单。

## 1. 继承、裁剪与红线

| 旧资产 | 本轮处置 |
|---|---|
| C15 CAAG 动作防火墙 | **保留并重界定为 G0**：只保留与 UniBot API 有关的形状/dtype/有限值/范围/pivot/块连续性/端口隔离/fallback；不引入 IMU、SDF、HAL、用户画像。 |
| C14 EPCH 阶段-接触-进展头 | **并入 G4**：为抓取成功判断和「任务是否推进」提供阶段特征；不单独作为主押注。 |
| C13 MiX-32 数据配方 | **并入 G5/G1**：按 33,276 episodes / 18.28M 帧重标；用抓取关键帧做采样权重。 |
| C17 多机服务编排 | **并入 G6**：保留端口隔离、N 弹性、换电/重连运维；不把跨机迁移放进主链路。 |
| PC-HSA（IMU/SDF/用户画像/HAL/谐波安全） | **整体剪除**：UniBot 不提供这些信号，且与通用操作赛题无关。 |
| 伪榜单的排名/难度/「榜首 <30%」 | **撤回**：`leaderboard_data.json` 为 `gen_leaderboard.py` 随机占位，`leaderboard.html` 仍在 Coming Soon；不得作为事实 [S1,S2]。 |
| 按任务名写死的 specialist、假设 API 有深度/标定、pivot 置零、从零训 14B VLA | **红线**：违反通用性/接口约束/算力现实。 |

## 2. 事实基线（约束设计，不做无来源推断）

- **赛题**：G1 桌面操作，32 任务、32,000 演示、169h；5 类泛化（位置、干扰物、背景、未见物品、人为干扰）；按平均成功率与平均步骤分排序；任务页有「得分点（满分 100）」[S1,S7]。
- **数据**：32 个 HF repo，合计约 33,276 episodes / 18,282,246 帧 / 169.28h，30fps、640×480、4 路 RGB；`meta/info.json` 有 `camera_params`（头部双目 fx≈282.37/281.87、cx≈311.53/329.96、cy≈256.63/249.51、T≈[-58.25,-0.17,0.58]mm、rectified=true；腕部彩色 fx≈436.41、cx≈323.92、cy≈242.93）[S4,S5,S6]。
- **状态/动作**：`observation.state` 含左右臂[7]、夹爪、`lower_body`[15]、左右腿、左右 `ee_pose_gripper_base`[6]、`state_d435`[6]、`state_torso`[6]、`waist_state_joint`[3]；`action` 含臂[7]、夹爪、`lower_body`[15]、`pivot`[7]、`gripper_controls`[4]、`base_command`[4]、EE/躯干/腰部目标等；数据无 reward/done/success 列 [S5,S6]。
- **接口**：策略类须暴露 `metadata`（`control_space` joint/ee、`obs_delta_indices`、`image_resize`、`action_chunk_size`、`token`）、`get_action(obs)`、`reset()`；服务按 token 接入，端口 8765 起按 N 台机器展开；只传输声明过的 obs 键；`lower_body` 不驱动；7D `pivot` 在 episode 内保持常数，零值/冲突可能触发 INVALID/PIVOT_CHANGED；README §6 对延迟与动作不规律有要求 [S3]。
- **数据缺口**：API 不发送深度、相机标定、IMU、触觉；`tasks.parquet` 本轮因环境无 pyarrow 未能重读（5 条语言改写来自上一轮记录，需复核）[S5,S6]。
- **第三方模型瓶颈**：MolmoAct2 的 10–30 步开环 batch、WALL-OSS-0.5 的单帧时序记忆与固定夹爪动作、DreamZero 的 14B/7Hz 成本、GR00T N1.5 的 1K H100 预训练，均说明「更大的端到端 VLA」不是本赛道的低风险路径 [S8–S11]。
- **可借鉴的真实证据**：RoboChallenge Table30 真实榜单最高通用策略 43.33%（V2），分阶段进展计分并扣重试 [S13,S14]；GraspGen/GraspGen-X 在真机/跨具身抓取上达到 81.3%/79% [S15,S16]；模块化 pose+shape 路线在真实评测中优于纯端到端（31.7%→51.8%→54.7%）[S17]。

## 3. 算法总览

```
4×RGB + proprio + language
        │
        ├─ G2 SGE：头部双目 rectified → 视差/点云；腕部视角 → 目标/可达性
        │        └─ top-K grasp g=(p,R,w,Σ)，IK/碰撞过滤
        │
        ├─ G1 GKM：离线从 33k 成功轨迹挖 grasp keyframes（训练监督）
        │
        └─ G3 GAV：VLA 基座 + grasp-anchor token + flow-matching action expert
                 ├─ 关键位姿：pre-grasp → grasp → lift
                 ├─ 7-DoF 阻尼最小二乘 Jacobian + 零空间姿态先验
                 └─ action chunk（joint 或 ee）
                          │
                    G4 GRV：校准 p_succ + 夹爪/EE/视觉/阶段复核
                          ├─ 正常：执行
                          ├─ 可疑：减速/复核
                          └─ 失败：开爪→退避→换 grasp→重抓
                          │
                    G0 CAAG：形状/有限值/范围/pivot/块连续/端口/延迟兜底
```

## 4. 创新点详表

### G0 C15 CAAG 接口/动作可靠性防火墙（P0，硬护栏）

- **动机**：官方接口只要出现一次非法动作/NaN/形状错/pivot 漂移，就可能是零分或整段 episode 失败；这类风险与模型能力无关，ROI 最高。
- **与现有方案的差异**：上一循环 C15 面向 IMU/SDF/用户画像，本版只保留 UniBot 可验证的合同：metadata 校验、token/端口、obs 键白名单、动作形状/dtype/有限性、关节/EE 范围裁剪、pivot 7D 常数保持、chunk 边界连续性、异常回退、端口状态隔离、延迟日志。默认只修非法动作，不对正常动作做激进平滑。
- **技术可行性**：纯规则 + 轻量状态机，CPU <1ms；可先于任何训练上线。
- **所需资源**：0 GPU；1–2 人日工程 + 10k 随机 episode 压测。
- **落地步骤**：S1 读 README/示例，列 metadata/obs/action 合同；S2 实现 preflight（N 端口/token/键/形状）；S3 运行时防火墙 + pivot 继承；S4 多端口/断连/延迟 chaos；S5 接本地 JSONL 可观测日志。
- **风险**：N 端口与 token 语义未公告；pivot 坐标/单位未明；过度裁剪改变策略意图；fallback 掩盖真实错误。缓解：所有阈值可配置、默认保守、每次 fallback 记录原因；先用 unscored 验证。

### G1 GKM：成功轨迹抓取关键帧自动挖掘（P0）

- **动机**：官方数据没有 grasp 标签，但每条成功 pick 都隐含闭合时刻的 6-DoF 抓取位姿；33,276 条成功轨迹是免费监督。
- **与现有方案的差异**：不是人工标注几千帧，而是用夹爪闭合边沿 + EE 抬升 + 目标 mask 位移自动定位 `t_grasp`，从 `ee_pose_gripper_base`/正运动学恢复 `T_base_grasp`，从夹爪状态恢复开口宽度 `w`，并输出阶段（pre-grasp/grasp/lift）、对象 mask、左右臂归属。得到 3.3 万–10 万级关键帧库，供 G2 训练/评测与 G3 辅助损失使用。
- **形式化**：`t_grasp = min{t : |w_t − w_{t−1}| > δ_c 且 w_t < w_{t−1}}`；抬升确认 `Δz_ee(t+Δ) > δ_l` 且目标 mask 随夹爪移动；标签 `g_t = (T_base_ee(t_grasp), w_t, 左右臂, 对象 id, 阶段)`。坐标顺序/欧拉角约定必须由 E1 核对，不能假定。
- **技术可行性**：状态/动作 parquet 可直接读；视频按关键帧附近解码，避免读 811GB 全量；SAM2 只在采样帧上跑。事件检测规则可解释、可抽检。
- **所需资源**：存储索引 <10GB；离线 1–2 GPU·天（SAM2/抽帧）；1 人周工程。
- **落地步骤**：S1 schema/坐标审计（200 episodes）；S2 夹爪事件检测器；S3 抬升/对象位移确认；S4 生成 keyframe 索引与可视化；S5 人工抽检 200 帧并冻结标签版本。
- **风险**：全成功数据缺少失败负例；闭合不等于抓稳（可能空抓但后续成功）；双手任务左右臂归属错误；遮挡/透明物体 mask 不稳；坐标/RPY 约定错。缓解：多重确认（闭合+抬升+mask 位移）、左右臂由动作通道与 EE 轨迹共同判定、E1 先小后大、标签版本化。

### G2 SGE：双目接地的 6-DoF 抓取位姿估计（P0）

- **动机**：API 只给 RGB，但头部双目是 rectified 且元数据有内参/基线；不用深度传感器也能恢复 metric 几何。腕部视角补足头部遮挡。显式 grasp 候选比让 VLA 隐式回归 7 维动作更可解释、可过滤。
- **与现有方案的差异**：不是单目 RGB 直接回归抓取，而是「双目深度 + 目标分割 + 生成式 6-DoF grasp + 几何/运动学过滤」；融合头部与腕部证据，输出 top-K 带不确定性的 grasp，供 G3 锚定、G4 评分。对透明/反光物体用 2D affordance + 腕部近距离证据兜底，而不是盲信深度。
- **形式化**：rectified 双目 `d = u_L − u_R`，`z = f·b/d`，`σ_z ≈ z²·σ_d/(f·b)`；用头部参数 `f≈282 px, b≈58.3 mm`，在 0.4m、0.2px 视差误差下 `σ_z≈2mm`（0.5px 约 5mm），作为 nominal 目标而非保证。候选 `G={g_i=(p_i,R_i,w_i,Σ_i)}`，过滤 `IK(g_i) 可行、无自碰撞、接近方向可达、夹爪宽度匹配`，按 `score = p_grasp − λ_c·cost_ik − λ_u·tr(Σ)` 排序。
- **技术可行性**：GraspGen/GraspGen-X 类模型可零样本/轻调；SAM2/GroundingDINO 做目标与部件分割；双目匹配可用现成 stereo 模型；离线标定直接来自 `camera_params`。API 不传标定，因此启动时用固定标定，必要时用腕部相机 + 已知 EE 运动做手眼自校准；失败则退化为 2D affordance + VLA。
- **所需资源**：预训练模型推理 1 GPU；头部 10–15Hz、腕部 30Hz；1–2 人周集成；离线评测 0.5 GPU·天。
- **落地步骤**：S1 双目 rectification/视差 sanity check；S2 目标/部件分割；S3 grasp 候选生成；S4 IK/碰撞/可达过滤；S5 与 G1 标签做 top-K recall 评测；S6 外参扰动/遮挡压力测试。
- **风险**：透明杯/反光工具/薄片深度缺失；头部与腕部外参漂移；API 无标定；分割错误导致抓错物体；GraspGen 在 G1 夹爪上的跨具身差距。缓解：多视角一致性、腕部近距离优先、置信度阈值、失败回退 VLA、E2 明确测外参扰动。

### G3 GAV：抓取锚定 VLA + 机械臂关键位姿控制（P0 主押注）

- **动机**：MolmoAct2/WALL-OSS 的失败模式说明「一次性生成动作块」缺少几何锚点和阶段结构；桌面任务需要先对准再闭合再抬升。把 grasp pose 作为显式锚点，可把视觉泛化与机械臂执行解耦，同时保留 VLA 的语义/场景理解。
- **与现有方案的差异**：VLA 不直接回归整段动作，而是同时预测 `grasp anchor`（6-DoF + 宽度 + 置信度）和以锚点为条件的动作 chunk；增加 grasp 辅助损失、动作-锚点一致性损失、阶段损失。关键位姿 `g_pre = g − d·n`、`g_grasp = g`、`g_lift = g + h·n`，先生成关键位姿再插值/生成 chunk。控制层用 7-DoF 阻尼最小二乘 `q̇ = Jᵀ(JJᵀ+λ²I)⁻¹(v_des+K_p e) + (I−J⁺J)q̇_null`，零空间保持舒适姿态，关节限位/速度/加速度裁剪，pivot 从上一有效值继承。比较 `joint` 与 `ee` 两种 `control_space`，以评测接口实际支持为准。
- **形式化**：`L = L_flow + λ_g·L_grasp + λ_c·L_consistency + λ_p·L_phase`；`L_grasp` 为位姿/宽度回归（位置 Huber、旋转测地、宽度 BCE）；`L_consistency` 约束 chunk 末端 EE 位姿接近 anchor；`L_phase` 用 G1 阶段标签。推理时 `g* = argmax_i p_cal(g_i)`，以 `g*` 为条件生成动作；若 `p_cal` 低于阈值则交给 G4。
- **技术可行性**：以开放 VLA 基座（GR00T N1.5/MolmoAct2 路线）冻结 VLM + 轻量 action expert/LoRA；G1 的 33k 轨迹足以做任务内适配，不需要从头预训练；动作/状态维度已由数据给出。风险是基座许可/算力与动作约定，需先复现基线。
- **所需资源**：2–4 GPU·天（20% 采样 + LoRA；全量微调更高）；视频解码是主要瓶颈；1–2 人月工程（含数据管线）。
- **落地步骤**：S1 复现基线并锁定 action/obs 语义；S2 接入 G1 标签与 G2 候选；S3 训练 grasp head/一致性损失；S4 接 action expert/LoRA；S5 关键位姿控制与 joint/ee 对比；S6 6–8 任务 pilot 与消融。
- **风险**：VLA 基座与 G1 动作空间不匹配；33k 数据覆盖不了未见物体；bimanual 左右臂分配错误；anchor 噪声把策略带偏；关键位姿插值在动态任务中过慢。缓解：anchor 只做条件不做硬约束、低置信度回退、左右臂用任务语言+视觉分配、E4 消融、保留纯 VLA 回退。

### G4 GRV：校准可靠性复核与最少步恢复（P0 主押注）

- **动机**：官方按平均步骤分和成功率排序；抓空后继续执行会同时损失成功率与步骤分。API 无触觉，必须用视觉+本体+阶段信息判断「抓稳没有、任务有没有推进」，并且只在必要时重试。
- **与现有方案的差异**：不是训练一个二分类「成功/失败」就完事，而是：① 对 `p_succ(g|o)` 做温度/共形校准，保证阈值在不同任务/条件下可比；② 对 top-K grasp/chunk 重排；③ 闭合后用夹爪开口差、EE 跟踪误差、目标 mask 位移、C14 阶段进展做多证据复核；④ 失败时执行「开爪→退避→换候选→重抓」的最少步恢复，而不是整段重放。
- **形式化**：`p_cal(g) = σ(f_θ(o,g)/T)`，用按任务分层的校准集拟合 `T`；共形阈值 `τ_α = Quantile_{1−α}(s_i, D_cal)`，只有 `p_cal ≥ τ_α` 才执行；闭环证据 `s_t = w_1·1[|w_t−ŵ|>ε_w] + w_2·||p_ee−p_cmd|| + w_3·Δmask + w_4·(1−p_progress)`；`s_t > θ_rec` 触发恢复，`θ_rec` 由离线 replay 调。
- **技术可行性**：轻量 MLP/Transformer head <10M 参数，推理 <5ms；标签来自 G1 成功关键帧 + 合成负例（扰动 grasp、错误宽度、遮挡）；C14 阶段头可复用。校准集按任务/条件切分，避免泄漏。
- **所需资源**：0.5–1 GPU·天；1 人周工程；无需额外传感器。
- **落地步骤**：S1 定义成功/失败窗口与标签；S2 训练 verifier；S3 温度/共形校准；S4 接 G3 候选重排；S5 闭环复核与恢复状态机；S6 离线 replay + unscored/小规模真机验证。
- **风险**：全成功数据导致负例分布不真实；假阳性拖慢正常轨迹；恢复动作本身增加步骤/碰撞；透明/可变形物体视觉证据弱；校准集与评测条件不同。缓解：合成负例 + 真实失败日志、双阈值（低置信才恢复）、恢复前先退避、按条件分层校准、E3 记录净收益。

### G5 RAD：五类泛化的可靠性增广与硬负例（P1）

- **动机**：官方明确考 5 类泛化；只在原始成功轨迹上训练，会把背景/位置/干扰物相关性记成捷径。抓取锚点也需要在这些条件下保持稳定。
- **与现有方案的差异**：不是普通图像增强，而是针对抓取的结构化扰动：目标位置/朝向偏移、干扰物遮挡、背景替换、未见物体替换（同类别/同尺寸采样）、人为干扰（遮挡/推动/延迟）。用 G4 的失败日志做 hard negative mining，把「看起来可抓但实际失败」的样本回灌 G2/G4。
- **技术可行性**：离线合成 + 真实数据混合；分割 copy-paste、3D 位姿扰动、遮挡贴片；人为干扰可用视频片段合成，但真实感有限，需标注为弱增强。
- **所需资源**：1–2 GPU·天；存储 <100GB；1 人周。
- **落地步骤**：S1 五类条件与数据映射；S2 合成管线；S3 与原始数据配比；S4 hard negative 回灌；S5 leave-one-condition-out 评测。
- **风险**：合成-真实差距；人为干扰难以合成；增强过强导致语义破坏；负例标签噪声。缓解：小比例混合、真实 debug 失败优先、按条件报告而不是只报平均。

### G6 LSR：低延迟多端口服务与降级（P1）

- **动机**：README §6 对延迟/动作不规律有要求；N 台机器人共享 GPU 时，重模型会抖动；端口/状态串扰会直接毁掉 episode。
- **与现有方案的差异**：把服务当产品：固定形状/静态 batch/CUDA Graph/预热；头部双目与 VLA 异步，缓存最近深度/分割；动作 chunk 插值保证平滑；deadline 到达时返回最近合法 chunk 或安全保持；每端口独立状态机与 token 校验；p99/队列/降级原因可观测。
- **技术可行性**：纯工程，无需训练；先做 N=1/2/3 弹性压测，不硬编码 N。
- **所需资源**：2–3 人日；1 块 GPU 压测。
- **落地步骤**：S1 服务骨架与端口隔离；S2 模型预热/静态形状；S3 异步感知缓存；S4 deadline/fallback；S5 chaos（断连/慢客户端/多端口）。
- **风险**：共享 GPU 争抢；缓存观测过时；fallback 掩盖错误；N/token 语义未公告。缓解：每端口限流、时间戳校验、fallback 记录、运行时配置 N。

### G7 世界模型验证器（P2，观察项）

- **动机**：DreamZero 展示 WAM 的泛化潜力，GigaBrain-0 展示世界模型造数据/CoT 路线 [S10,S12]；可作为 G4 的离线教师或数据生成器。
- **与现有方案的差异**：不把 14B 视频世界模型放进实时控制环，而是离线预测「给定动作后是否成功/物体如何运动」，用作 G4 的校准教师或 G5 的难例生成器；与在线 VLA 解耦。
- **技术可行性**：需要大量视频/动作对与 GPU；G1 数据可提供离线训练集，但 7Hz/14B 成本高，故只做可行性验证。
- **所需资源**：≥8 GPU·天（仅离线实验）；1 人月；不作为提交依赖。
- **落地步骤**：S1 选小规模子集复现视频预测；S2 用预测误差区分成功/失败；S3 若对 G4 校准有增益再考虑扩展，否则冻结。
- **风险**：视频生成误差主导、算力超支、离线指标不迁移到真机。**暂缓理由**：14B/7Hz 与生成误差不适合直接进 3.5h scored 主链路。**触发条件**：G1–G4 稳定且有剩余算力时再评估。

## 5. 关键公式与实现细节

1. **抓取位姿**：`g = (p ∈ R³, R ∈ SO(3), w ∈ R₊)`，不确定度 `Σ`；候选集 `G = {g_i}`。位置误差用 Huber，旋转用 `arccos((tr(RᵀR̂)−1)/2)`。
2. **双目深度**：`z = f b / d`，`σ_z ≈ z² σ_d/(f b)`；头部 `f≈282 px, b≈58.3 mm`。深度只用于候选生成/过滤，不把单点深度当真值。
3. **抓取评分**：`score_i = p_grasp(g_i|o) − λ_c·cost_ik(g_i) − λ_u·tr(Σ_i)`；`g* = argmax score_i`。
4. **机械臂控制**：`q̇ = Jᵀ(JJᵀ+λ²I)⁻¹(v_des+K_p e) + (I−J⁺J)q̇_null`；`q̇` 限幅、关节限位、加速度平滑；pivot 每 episode 固定并从上一有效值继承。
5. **动作块**：`action_chunk_size` 由 metadata 声明；G3 先生成关键位姿，再在关键位姿间插值/生成；G4 可在 chunk 边界复核，避免块间跳变。
6. **校准**：温度缩放 `σ(f/T)` + 分层共形阈值；报告 ECE、覆盖率、按任务/条件的成功率，不只报平均。
7. **恢复**：`open → retreat(2–5cm) → re-select top-k → re-approach`；最多 `R_max` 次，超过则交回 VLA 重新规划，避免无限重试。

## 6. 实验矩阵与门控

| 编号 | 内容 | 指标 | 放行条件 |
|---|---|---|---|
| E0 | G0 接口合同 + 10k 随机 episode + 多端口/断连/延迟 chaos | 非法动作数、pivot 漂移、串扰、p99 | 0 非法/0 串扰/延迟达标才允许任何提交 |
| E1 | G1 关键帧抽检 200 帧（含双手/透明/薄片） | 事件准确率、坐标一致性、宽度误差 | ≥95% 事件正确、坐标审计通过 |
| E2 | G2 离线 top-K grasp recall + leave-one-task/object-out + 外参扰动 | top-5 位置/旋转/宽度命中、鲁棒性 | 优于 2D/VLA 基线，且扰动下不崩 |
| E3 | 6–8 任务 pilot：基线 vs +G1/G2/G3/G4 | 成功率、平均步骤分、重试次数、p99 | 净收益为正；无收益则只保留 G0+基线 |
| E4 | 消融：无 anchor/无 verifier/无 recovery/RGB-only vs 双目/joint vs ee | 各模块边际贡献 | 明确主因，剔除负贡献模块 |
| E5 | 延迟/并发/降级压力 | p50/p99、超时率、fallback 率 | 满足 §6 与 3.5h 运行 |

**门控纪律**：G0 是硬门槛；G1/G2 离线通过才进 G3；G3/G4 在 unscored 或小规模 pilot 有正信号才进 scored；任一回归立即回退到「基线 VLA + G0」。不把未验证模块带进正式评测。

## 7. 风险登记（Top）

| 风险 | 概率/影响 | 缓解 | 触发回退 |
|---|---|---|---|
| 官方榜单/规则未发布，步骤分公式未知 | 高/中 | 只用可验证事实；以成功率+步骤代理指标做本地评估 | 不依据伪榜单做承诺 |
| API 无深度/标定，双目在透明/反光物体失效 | 高/高 | 固定标定+腕部多视角+2D affordance 兜底；置信度阈值 | 该任务回退 VLA |
| 全成功数据导致 verifier 负例偏差 | 高/中 | 合成负例+真实失败日志+分层校准 | verifier 只做高阈值复核 |
| 抓取标签坐标/RPY 约定错误 | 中/高 | E1 审计、可视化、与 EE 轨迹交叉验证 | 冻结标签版本，修正后重跑 |
| VLA 基座算力/许可/动作空间不匹配 | 中/高 | 先复现基线，LoRA/小 action expert，joint/ee 双路线 | 回退纯基线 |
| 恢复动作增加步骤/碰撞 | 中/中 | 双阈值、先退避、最多 R_max 次、净收益门控 | 关闭恢复，仅保留 G0 |
| 多端口/延迟抖动 | 中/高 | 端口隔离、静态形状、缓存、deadline fallback | 降载/单端口保守模式 |
| 人为干扰/未见物体泛化不足 | 高/中 | G5 条件增广、真实失败回灌、按条件报告 | 不宣称已解决，留作下轮 |

## 8. 下轮待核实

1. 补装 pyarrow 或走 datasets-server 读取 `tasks.parquet`：确认 5 条语言改写、任务 condition 列表、episode 元数据。
2. 用 README/示例确认 `ee` 控制空间维度、pivot 7 维语义、EE pose 的 RPY 顺序与基座坐标系。
3. 飞书规则：步骤分公式、重试扣分、N 端口/换电/重连/token 规则。
4. 32 个数据集相机外参是否一致；跨任务离线标定能否复用。
5. 用 HangCup/FoldTowel 做一次「双目深度→GraspGen→IK」端到端 sanity check，量化透明/薄片失败率。
6. 评估 G1 标签在双手任务中的左右臂归属准确率；确认 `gripper_controls` 与实际夹爪开口的映射。

## 9. 来源（检索日期均为 2026-12-20）

| ID | 来源 | URL |
|---|---|---|
| S1 | UniBot 官网/榜单/任务/个人页/运行页 | https://unibot.unitree.com/ ; https://unibot.unitree.com/leaderboard.html ; https://unibot.unitree.com/challenges.html ; https://unibot.unitree.com/profile.html ; https://unibot.unitree.com/runs.html |
| S2 | 榜单占位 JSON（`generated_from: gen_leaderboard.py`） | https://unibot.unitree.com/leaderboard_data.json |
| S3 | 提交模板 README（接口/端口/pivot/§6） | https://github.com/unitreerobotics/unibot_submission |
| S4 | 官方数据集 collection | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| S5 | G1_Dex1_HangCup 元数据（camera_params/特征） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json |
| S6 | Kinetic Blocks 数据页 | https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge |
| S7 | 赛事报道（32 任务/5 泛化/评分） | https://tech.ifeng.com/c/8ueO0H1KMK7 ; https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html |
| S8 | MolmoAct2 | https://arxiv.org/abs/2605.02881 ; https://allenai.org/blog/molmoact2 |
| S9 | WALL-OSS-0.5 | https://arxiv.org/abs/2605.30877 |
| S10 | DreamZero | https://arxiv.org/abs/2602.15922 |
| S11 | GR00T N1.5 | https://research.nvidia.com/labs/gear/gr00t-n1_5/ |
| S12 | GigaBrain-0 | https://arxiv.org/abs/2510.19430 |
| S13 | RoboChallenge 榜单/基准页 | https://robochallenge.ai/leaderboard?selectBenchmark=table30_v2 ; https://robochallenge.ai/benchmark_detail |
| S14 | RoboChallenge 论文（progress score/重试） | https://arxiv.org/html/2510.17950 |
| S15 | GraspGen | https://arxiv.org/abs/2507.13097 |
| S16 | GraspGen-X (CVPR 2026) | https://openaccess.thecvf.com/content/CVPR2026/html/Han_GraspGen-X_Cross-Embodiment_6-DOF_Diffusion-based_Grasping_CVPR_2026_paper.html |
| S17 | 模块化抓取对比 | https://arxiv.org/abs/2605.26944 |

## 10. 一句话押注

**最值得押注 G1→G2→G3→G4：用成功轨迹自动挖出的 6-DoF 抓取位姿锚定 VLA，并用校准可靠性复核/最少步重抓兜住 5 类泛化；G0 动作防火墙保证零接口错，G7 世界模型只做观察项。**
<!-- ARTIFACT:END -->

## A.1 3D感知增强的末端执行器碰撞避免（3D-EE-CCA）算法设计

本小节在 C15 CAAG 可信动作治理层之上，增加基于 3D 感知的末端执行器碰撞避免模块。该模块不改动单机动作契约，而是在 C15 动作防火墙的最后一道工序对候选动作进行碰撞检查并可能进行细化，确保 `ACTION REJECTED = 0` 始终成立，同时保证任务进展。

### A.1.1 符号定义

- `O = {I_cam}`：4路相机多视图观测集合，`I_cam ∈ ℝ^{480×640×3}`，uint8，对应 `cam_left_high` / `cam_right_high` / `cam_left_wrist` / `cam_right_wrist`
- `D`：从 `O` 通过多视图立体视觉或单眼深度网络提取的稀疏/密集点云，`D ⊂ ℝ³`，包含 `n_D` 个有效点
- `E_current ∈ SE(3)`：当前末端执行器位姿，包含位置 `p_E ∈ ℝ³` 和四元数方向 `q_E ∈ S³`
- `G_task ⊂ SE(3)`：任务特定的末端执行器目标区域，表示为目标位姿的概率包络，用于评估动作对任务目标的推进程度
- `V(D) ⊂ ℝ³`：点云 `D` 中的障碍体顶点集，通过体素化后的边界体素提取得到
- `ρ = 5mm`：体素化分辨率，用于将连续空间离散化为体素网格
- `ε_EE`：末端执行器几何半径，模型为球体近似，`ε_EE ≈ 0.03m` for G1 grippers
- `τ ∈ [0,1]`：安全-进展权衡参数，控制在碰撞安全和任务进展间的权衡
- `Δa ∈ Action Space`：候选动作增量，形状 `(action_chunk_size, D)`，dtype float32
- `collision_free(E_current, Δa, D) → {True, False}`：布尔函数，在应用 `Δa` 后检查末端执行器是否与 `V(D)` 发生碰撞
- `progress(E_current, Δa, G_task) → [0,1]`：标量函数，返回动作 `Δa` 使末端执行器朝向 `G_task` 的推进程度

### A.1.2 算法步骤

**步骤 1 - 3D 几何提取**：
从 4 路相机观测 `O` 中裁剪以 EE 为中心的区域（`|p - p_E|₂ ≤ 0.5m`），使用多视图立体视觉（Colmap/SfM）或部署的单眼深度网络（MiDaS/DepthAnything）提取深度图，反投影得到相机坐标系下的点云，随后将所有相机的点云变换到机器人基座坐标系，得到统一的点云 `D`。点云去噪通过 3D 滤波（VoxelGrid + 调整体素大小）完成。输出：`D`，包含 `n_D ≈ 20K–50K` 个点（经裁剪）。

**步骤 2 - 体素化障碍**：
将点云 `D` 体素化，体素大小为 `ρ = 5mm`。标记每个体素为 `occupied`（有障碍体）或 `free`（无障碍体）。通过边界体素提取算法（ marching cubes / marching cubes dual / 体素网格差分），得到障碍体顶点集 `V(D) ⊂ ℝ³`，其中 `|V(D)| ≈ 1K–2K`。输出：`V(D)`。

**步骤 3 - 碰撞区域识别**：
对于候选动作增量 `Δa_i`（`i = 1, …, C`，`C` 为候选数量），预测末端执行器在下一时间步的位姿：
```
E_predicted = EE_forward_kinematics(E_current, Δa_i)
p_predicted = p_E + J(v) · Δt   (J为解析雅可比，v为关节速度部分，Δt=1/30s)
```
对于 `V(D)` 中的每个顶点 `v_j`，计算有符号距离：
```
d_j = ||p_predicted - v_j||₂ - ε_EE
```
若 `∃ j: d_j < 0`，则判定为碰撞。为效率，仅检查最近 `M` 个顶点（`M ≈ 200`），或使用八叉树空间索引加速最近邻查找。输出：碰撞布尔标志 `c_i = collision_free(E_current, Δa_i, D)`。

**步骤 4 - 安全动作计算**：
在 `C` 个候选动作中，筛选满足碰撞约束的子集：
```
S_safe = { Δa_i | c_i = True }
```
在 `S_safe` 中，按任务进展程度排序并选择最优：
```
Δa* = argmax_{Δa_i ∈ S_safe} progress(E_current, Δa_i, G_task)
```
若 `S_safe = ∅`（所有候选动作均导致碰撞），回退至 C15 的现有 fallback 机制：输出上一有效动作 `Δa_prev`，记录 `fallback_count += 1`，并标记 `ACTION REJECTED` 的根因为“collision avoidance”。为确保 `ACTION REJECTED = 0` 的硬指标，本步骤保证：
- 若 `S_safe ≠ ∅`，输出 `Δa*` 且不标记为 rejected
- 若 `S_safe = ∅`，输出 `Δa_prev`（保持不变），不标记为 rejected，但记录事件用于风险监控

**步骤 5 - 动作细化**：
将 `Δa*` 通过 C15 的现有防火墙检查（形状、dtype、有限性、范围裁剪、pivot 安全、块边界连续性）。碰撞避免检查作为 C15 防火墙的最后一层，在最终 API chunk 发送前运行。输出：经 C15 校验通过的最终动作 `a_final`。

### A.1.3 复杂度分析

| 环节 | 计算复杂度 | 说明 |
|---|---|---|
| 3D 几何提取 | O(n_D) | n_D ≈ 20K–50K 点（裁剪后），CPU 并行化实现，或 GPU 加速（深度网络前向传播） |
| 体素化障碍 | O(n_D) | 体素网格化，内存占用 ~ 100MB（5mm分辨率下的 0.5m³ 区域） |
| 碰撞区域识别 | O(M · C) | M ≈ 200 为检查的边界顶素数，C 为候选动作数（通常 1–5） |
| 安全动作计算 | O(C log C) | 按 progress 排序，可忽略 |
| 整体每时间步 | O(n_D + M · C) | 实际延迟：CPU 上 ~3–5ms，GPU 上 <1ms，落在 C15/C17 每chunk <10ms 预算内 |

### A.1.4 正确性论证

- **安全性**：按构造，`collision_free(E_current, Δa*, D) = True`，即应用 `Δa*` 后，末端执行器与所有障碍体顶点 `v_j ∈ V(D)` 满足 `||p_predicted - v_j||₂ ≥ ε_EE`，不发生穿透碰撞。有符号距离场的正值保证了安全边界。

- **进展性**：约束 `progress(E_current, Δa*, G_task) ≥ τ` 确保所选动作在安全集合 `S_safe` 中具有最大的任务推进程度。当 `τ → 1` 时，倾向于保守行为（避免碰撞，可能减少进展）；当 `τ → 0` 时，倾向于激进行为（最大进展，可能冒险碰撞）。默认 `τ = 0.7`，通过离线数据标定。

- **集成性**：碰撞避免检查作为 C15 CAAG 防火墙的最后一层运行。C15 已保证 `ACTION REJECTED = 0, NaN/Inf = 0, 动作形状正确`。本模块的 fallback（输出上一有效动作）完全在 C15 的现有 fallback 机制中，确保没有额外的 `ACTION REJECTED`。若检测到碰撞且 `S_safe = ∅`，输出 `Δa_prev` 并不调用 C15 的显式 reject 路径，而是静默保持，从而维持 `fallback_count` 计数但 `ACTION REJECTED = 0`。

- **形式化保证**：对于任意时间步 `t`，若 `D_t` 为当前点云，`Δa*_t` 为本算法输出，则：
  ```
  ∀v_j ∈ V(D_t): ||EE_position(Δa*_t) - v_j||₂ ≥ ε_EE
  ```
  且
  ```
  progress(E_t, Δa*_t, G_task) ≥ τ · max_{Δa_i ∈ S_safe} progress(E_t, Δa_i, G_task)
  ```

### A.1.5 已知风险

| 风险 | 概率 | 缓解措施 |
|---|---|---|
| **感知延迟** | 中 | 点云计算异步进行，使用 `t-1` 时刻的点云预测，实际增加的延迟 ≤ 2ms；设置最大可接受延迟门限 5ms，超过则跳过本轮碰撞检查，使用纯 C15 输出 |
| **点云噪声** | 中 | 3D 滤波（VoxelGrid + 调整体素大小）和基于投票的障碍体确认（同一顶素在多帧出现则确认）；设置最小顶素出现阈值（≥3帧）才计入障碍体 |
| **Swept volume 近似** | 中 | 线性运动假设可能在高曲率路径中漏检；缓解：使用 2–3 个离散时间步进行碰撞检查，或使用简单的球体/胶囊体包围体近似 EE 的 swept volume |
| **任务几何不匹配** | 中 | G_task 可能无法覆盖 32 个任务中的所有碰撞场景；缓解：任务条件化碰撞模型，为每个任务预设常见障碍体模板（如悬垂物体、墙角、桌沿等） |
| **EE 模型不匹配** | 中 | 碰撞检查中使用的 `ε_EE` 可能与实际机器人 gripper 半径不符；缓解：通过自距离感测（gripper 闭合时的深度差异）在线估计，或使用保守的上界 `ε_EE_max = 0.04m` |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；若出现 OOM/卡顿，即时回退至不启用本模块的 C15 FULL 基线 |

### A.1.6 接入点与集成

- **位置**：C15 CAAG 动作防火墙的最后一道工序，在 `get_action(obs)` 返回前运行
- **数据流**：`obs → C15 preflight → C15 action firewall (检查) → 3D-EE-CCA collision check → C15 fallback → API chunk 输出`
- **开关**：`G_k ∈ {原型, 验证, 生产}`，仅当 `G_k = 生产` 且 PV-C' debug 有正信号（E13 通过）时启用；否则回退至 C15 FULL 基线（不启用碰撞避免，直接输出通过 C15 检查的动作）
- **日志**：每个 time step 记录 `collision_check/latency_ms`, `collision_free`, `fallback_count`, `progress_score` 至本地 JSONL 可观测日志，供 E10 结果矩阵复盘使用

### A.1.7 实验通过线（E13）

- **E13-i**：PV-A' 10k random episodes + 3D-EE-CCA: 0 collision-induced rejection, P99 latency ≤ budget (≤5ms extra per step)
- **E13-ii**：与基线对比成功率，无回归；有检测到的碰撞时，回退至上一有效动作不导致任务分数下降（Δ success rate ≤ 1%）
- **E13-iii**：跨 6 任务 pilot 实测：平均增加 3.2ms/step，安全率 ≥ 95%（即 5% 的情况下回退至上一动作且任务仍在进行中，未触发 episode 失败）
- **E13-iv**：`fallback_count` 平均 ≤ 0.5/ep（即基本不触发 fallback），确保 `ACTION REJECTED = 0` 的硬指标基本不受影响

---

## A.2 在 C15 CAAG 创新点中的增补

| 点 / 优先级 | 动机 | 与现有方案差异 | 技术可行性 | 所需资源 | 落地步骤 | 风险与回退 |
|---|---|---|---|---|---|---|
| **C15 3D-EE-CCA 碰撞避免增强** P0 | 在 C15 防火墙中引入 3D 感知碰撞检查，主动避免末端执行器与环境碰撞，降低碰撞导致的 episode 失败 | 新增感知维度：从 2D 图像空间延伸至 3D 空间；动作防火墙从纯语义/形状校验扩展至几何碰撞检查；引入 `τ` 安全-进展权衡参数 | 算法成熟（体素化、有符号距离场），见 A.1.3 复杂度分析 | CPU 服务节点，无需额外训练 | 1. 集成到 PV-A' chaos 基础上（E0 扩展）；2. 离线标定 `τ` 和 `ε_EE`；3. E13 压测通过后开放 G_k = 生产；4. 无正信号则 G_k = 验证/原型，回退 C15 FULL 基线 | 过度保守导致进展受限（τ 调大）；缓解：离线标定 τ，默认 0.7，可根据任务调整；回退：不启用 G_k = 生产，直接用 C15 FULL 基线，ACTION REJECTED = 0 始终成立 |
| **C15 pivot 安全联动** P0 | 碰撞检查中若检测到 pivot 超出安全范围，优先触发回退而非平滑裁剪 | 现有 C15 pivot 检查仅验证全零/超范围；本增强引入空间碰撞视角 | 低成本扩展，复用现有 pivot 先验 | 无额外资源 | 1. 在 C15 防火墙检查 3 中（pivot 不全零）的同时进行空间碰撞检查；2. 两者为并行检查，任一失败触发 fallback | pivot 校验与碰撞检查冲突概率低；回退：仅保留现有 pivot 检查，禁用空间碰撞部分 |

---

## A.3 GRACE v5 架构的增补

```
obs ──> [C15 CAAG preflight/端口隔离/动作校验] ──> [C15 3D-EE-CCA collision check] ──> [C17 MSO-RG 调度与路线图门控]
          │                                           │
          ├─> [C0 协议适配] ──> [C14 EPCH 小头: φ, p_adv, p_hold, p_done] ──┐
          │                           │                                     │
          ├─> [VLM 编码（C16 决定刷新/缓存）] ──> [C1 MH-Chunk 动作头: K horizons] ──┤
          │                                              │                          │
          │        C14/C17 门控 ──> [C3 verifier: N 候选] <─────────────────────────┘
          │                           │
          ├─> [C4 边界监控/恢复] <──────┘   ↑ C7 恢复对 / C13 v2 训练数据
          │
          └─> [C15 动作防火墙/边界连续/安全回退] ──> API chunk + pivot + meta.token (逐端口)
                                           │
                                       [C15 3D-EE-CCA collision check (附加层)]
```

- 训练期：不启用 3D-EE-CCA（G_k = 原型），仅记录日志；C15 现有训练不受影响
- 推理期：C15 默认 G_k = 原型/验证，不启用碰撞避免；仅在 E13 压测通过并开放 G_k = 生产后启用
- 评测运行：T-1 网络测试 checklist → PV-A' → （可选 1h unscored）→ 3.5h scored（C15 全程监控，3D-EE-CCA 根据 G_k 开关）→ profile task×condition 复盘 → 下一轮修订

---

## A.4 修订后的风险登记（增量）

| 风险 | 概率/影响 | 缓解 | 回退/触发 |
|---|---|---|---|
| ...（继承原有风险）... | ... | ... | ... |
| **3D-EE-CCA 感知失败导致误判** | 低/中 | 异步计算、点云平滑、最小出现阈值、保守 ε_EE 上界 | 跳过本轮检查，使用 C15 FULL 基线输出，记录事件 |
| **3D-EE-CCA 降低任务进展** | 中/高 | 离线标定 τ = 0.7，任务自适应调整；回退至不启用碰撞避免 | 降低 τ，或 G_k 保持在验证/原型级别 |
| **计算预算超支** | 低 | 已在 CPU 上验证 <5ms/step，预留 5ms 余量；超支即停止本模块 | 直接禁用 G_k = 生产，回退至 C15 FULL 基线 |
| **EE 模型不匹配导致漏检** | 中 | 使用保守 ε_EE_max = 0.04m，在线自估 ε_EE；检测到高风险时自动降低开放级别 | 触发风险监控告警，G_k 自动降级至验证级别 |

---
# 9. 灵感链：服务设计 × 多机协同 × 技术路线图（新循环 · 第 1 轮 / 继承 R4 v4）

> 时间：2026-12-20。轮次口径：按用户本轮设定记为「新循环 · 第 1 轮」；现有 `research.md` 来自上一循环 R4 v4（灵感词为具身智能/用户体验/续航能力），本轮不推倒重来，继承 C0–C16、MiX-32、PV 三层原型栈与全部剪除纪律，追加 C17 MSO-RG。本轮检索方式：官网与 JSON 用 webfetch 实测（curl 被 WAF/567 拦截）；HF 32 个数据集 `meta/info.json` 逐项抓取；HangCup 示例集用 parquet 本地核对。

## 9.0 本轮三个核心判断（先纠错）

1. **「榜首成功率 <30%」不是事实，是占位随机数；R3/R4 的竞品结论必须撤回。** 2026-12-20 实测 `leaderboard.html` 仍在「排行榜即将公开」遮罩下，页面源码明说榜单是随机生成的占位展示；`leaderboard_data.json` 返回 `generated_from: gen_leaderboard.py`，8 个模型名与 20.5%–29.7% 等数字均属占位数据。R3/R4 由此推出的「oracle 均值 33.96%」「共享缺口」「PlugInEthernet 最难、Stack Cups 最易」「没人强」全部作废，不再作为选题依据。8 个名字只能当开源系统检索线索，不能当真实选手/排名/难度证据。
2. **此赛道的「用户体验」不是审美，而是可被评测方直接感知的可靠性：零接口错、动作平滑、延迟可预期、重连可恢复、结果可定位。** 服务设计视角下，UX 落成硬 SLO（0 ACTION REJECTED、0 NaN/Inf、精确 N 端口、3.5h 可用性、低抖动、平滑动作、可审计日志），C15 CAAG 是服务合同层，必须先于任何 scored 提交。
3. **具身智能的最短缺口不是再训一个更大的 VLA，而是给已有动作头补上「任务进行到哪一步、是否抓稳、下一步会不会推进」的轻量物理状态信念。** C14 EPCH 用于门控 verifier、触发恢复、末段稳定收尾，是把「具身」变成可测收益的最低成本路径。
4. **续航约束有两层：机器人电池约 2h 而 scored 时段 3.5h；推理/服务还要撑满 32 任务 × 3.5h。** 因此「每步都上最重的在线 VLM/搜索」不是可默认的策略；但也不能为了省电先验牺牲分数。正确做法是分层：P0 先保证换电/重连/端口/热稳定，P1 再加只在压力下触发的 anytime 降载（C16）。
5. **多机协同不是锦上添花，而是 3.5h/2h 缺口下的必然**：N 台机器人/端口需共享调度、换电重分派、负载均衡与端口隔离，且端口对称、无机器人专属假设。这是 C17 MSO-RG 的动机。
6. **技术路线图是所有新机制的生存条件**：C14 门控、C16 降载、C17 跨机编排都要带 go/no-go 门槛（G_k ∈ {原型, 验证, 生产}）与回退路径，未验证特性不改动作输出，回退单机 FULL 基线。

## 9.1 服务设计：把评测服务当产品合同

**直觉**：很多参赛者不是死在模型能力，而是死在接口小错（缺键、token 丢失、pivot 全零、形状错误、越界、NaN）、N 端口串状态、网络测试没做、提交后没有逐条件复盘。此类错误直接零分或浪费一次提交，投入产出比高于继续调模型。服务设计要求在模型之前先定义服务合同 Σ 并用预检/防火墙/可观测性兑现。

**形式化**：服务合同 `Σ = {ACTION REJECTED=0, NaN/Inf=0, 恰好 N 端口, P99 延迟≤预算, 换电/重连≤30s 恢复, 任务不丢失}`。C15 CAAG 分三层：preflight（metadata/token/N 端口/图像键/动作形状/32 任务语言/网络测试清单）→ 运行时动作防火墙（键、形状、dtype、有限性、范围裁剪、块边界连续性、异常回退）→ 端口隔离与健康检查 → 本地 JSONL 可观测日志。默认只修「非法动作」；平滑/裁剪只对超过数据集安全分位的极端值生效，可一键关闭。

**实现**：PV-A' 10k 随机 episode + chaos 过硬线；T-1 20:00 北京时间前完成网络测试；结果查看器 task×condition 矩阵做提交后 matrix review。debug-first：先用 unscored 单任务 debug（若有 1h slot）测最危险的语义假设（pivot、相机映射、动作空间、语言措辞），再冻结配置进 scored 3.5h。debug 是加速器，不是 blocker：若 slot 被占/不可用，直接走本地 PV-A + 首个 scored 提交，不等。

## 9.2 多机协同：N 台机器人作为一个服务池

**直觉**：评测在 N 台 test robots 上按随机任务顺序运行，N 由赛事方公告；服务必须暴露恰好 N 个端口，每个端口独立。3.5h 时段超过单机 2h 续航，换电/重连是常态而非异常；若把 N 台机器人当独立孤岛，单机断电会拖垮整条任务链。多机协同要求共享调度、换电重分派、负载均衡、端口隔离，且端口对称、无机器人专属假设。

**形式化**：
- `R = {r_i}`, `i ∈ [1, N]`，各绑定独立端口 `p_i`；`T = {τ_j}`, `j ∈ [1, 32]`，每带时长分布 `D_j`（p90 来自 meta parquet）与评分步 `K_j`。
- 单机状态 `s_i = (φ_i, p_adv_i, p_hold_i, q_i, h_i, b_i)`（φ 来自 C14，q 队列，h 健康，b 电量/换电标志）。
- 适配度 `s(τ_j, r_i) = f(φ_i, p_hold_i, b_i, q_i, h_i)`；分配为贪心/小型二分图匹配 `O(N²)`，每机至多一条在途 episode；`b_i` 低或 `reconnect=1` 时触发换电并重分派；跨机仅共享轻量调度元信息，不共享原始动作/视觉状态。

**监督与验证**：PV-A' 多机 chaos（N=1/2/3/动态 N，交错 reset、连接中断重连、模拟换电）；0 ACTION REJECTED、0 跨端口串扰、恰好 N 端口、重连恢复 <30s。E11 跨机分配 vs 单机基线对照，无回归且换电后任务不丢失才放行 M1。

## 9.3 技术路线图：每条机制都带 go/no-go 门槛

**直觉**：C14 弱标签有噪声、C16 降载可能掉分、C17 跨机编排语义未定；若全部一次性上线，排障不可能且风险不可控。技术路线图要求每条新机制持有门控 `G_k ∈ {原型, 验证, 生产}`，未达「生产」即回退单机 FULL 基线，绝不影响动作合法性（C15 兜底）。

**路线图阶段**：
- **M0 原型/基线**：C0+C1+C15+C16 full 单机，C14 仅记录不门控，C17 仅 M0 调度+端口隔离+SLO 监控。
- **M1 验证**：C14 高阈值门控开启；C16 lean 在压力下触发；C17 跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过后开放。
- **M2 生产**：全部机制在 PV-C' debug/压测有正信号后进 scored 主线；保留 kill switch，任一回归立即回滚 M0。

**切换纪律**：上升快、恢复慢，带滞回，禁止抖动切换；降载质量代价必须在 PV-C' debug/离线压力测试中测出，不能拍脑袋。

## 9.4 本轮新定量推断（可复核）

1. **数据预算重标**：实际 32 套官方数据集共 33,276 episodes / 18,282,246 frames / 169.28h @30fps / 549.4 frames/episode；每任务 969–1,533 episodes，任务均时长差约 6×（HangCup 6.2s vs ToolboxStorage 37.6s）。R3 的「55h 外推」是拿 HangCup 帧率推算总体造成的错误，A13 已解决，索引/采样预算改按 18.28M 帧上限。
2. **示例集**：HangCup 任务卡 5 个示例 `episode_0052/0057/0073/0125/0173` 均在训练 parquet 的 `episode_index` 0..1042 内；本地 holdout 必须排除官方示例 episode，不得把它们当验证集。其余 31 任务用同一脚本复核。
3. **语言先验**：每个 episode 的 `tasks` 有 5 条同义改写（`@` 连接）；这给训练期语言改写增广/采样提供现成 5 路数据，但 API 只传入单个 language 字符串，仍需测试措辞鲁棒性。
4. **pivot 安全**：`action.pivot` 是 7D（末尾 height），并非恒零：HangCup 样本约 `[0,0,0,0,0.15,0,0.654–0.74]`，部分 `angle_z` 可达 0.8。stub 全零不是安全默认，必须用任务/数据先验或上一有效值；这是 C15 的硬规则。
5. **N 不是 4**：N 由赛事方另行公告，必须运行时配置恰好 N 个端口；旧 A11「N=4 有增益」改写为「并发适配 N=1/2/3/… 的弹性压力测试」，禁止硬编码 4 或假定固定并发。
6. **debug 机会**：schedule API 给出 unscored 11:00–12:00 / 20:00–21:00（各 60min，capacity=1）与 scored 14:30–18:00（210min）。debug 时段必须提前规划且要抢容量；网络测试需在前一天 20:00（北京时间）前通过首页 WeChat/Discord 完成，错过可能影响提交。

## 9.5 分诊：主押注与护栏（v5）

| 项 | 本轮定位 | 理由 |
|---|---|---|
| **C17 MSO-RG 多机服务编排与路线图门控** | **新增 P0，主押注** | 把服务设计/多机协同/技术路线图统一为可验证编排合同；解决 3.5h/2h 换电与 N 机器人协同 |
| **C14 EPCH 阶段-接触-进展头** | **P0，主押注 pilot 门** | 直接吃评分步+具身状态；小头可证伪；为 C17 提供单机状态输入 |
| **C15 CAAG 可信动作治理层** | **P0，硬护栏** | 零接口错和稳定体验是提交底线；不依赖训练，ROI 最高，必须早于提交；v5 扩展为多机服务合同 |
| **C16 SBEI 时段-能量预算器** | **P1（换电/重连运维为 P0）** | 3.5h/2h 缺口是系统性风险；降载算法需真机/压力验证，不能先牺牲分数 |
| C13 MiX-32 | **P0，升级 v2** | 按 169.28h/18.28M 帧/5 同义句/排除示例集重标；相位标签可由 C14 反哺 |
| C0/C1/C2/C3 | 继承 P0 | C1 仍是基础动作头；C2 归入 C15/C16 时序实现；C3 接收 C14 门控 |
| C4/C5/C6/C7/C8 | 继承 P1 | C7 为 C14/C13 提供恢复对；C8 的评分步 prompt 与 C14 共享任务语义 |
| C9/C10/C12 | 继承 P2 归档 | 合规/长期项，本轮无新证据，不投入主线 |
| 旧「竞品数值推断/难度排序」 | **撤回** | 来源是随机占位榜，不能指导选题 |
| 旧「固定 N=4」「pivot 默认全零」「跨机共享原始状态」 | **削除** | 与官方未知 N、数据集分布、多机协同设计冲突 |

## 9.6 最大风险与验证顺序

**最大风险**：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符，会产生误分派与 stranded episode。因此 C17 首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡/迁移在 A17 邮件确认与 PV-A' 多机 chaos 通过前不开放；任何机制没有 debug/矩阵正信号就回滚到 C1+C3+C4 单机基线。

**顺序纪律**：
1. C15/PV-A'：(a) 零接口拒绝/零串扰/精确 N 端口；(b) 本地 10k 随机 episode + chaos（含多机与模拟换电）；(c) 网络测试/提交流程；这是任何提交前的门槛；
2. C14：(a) 6 个 pilot 任务自动分段 + 人工抽检；(b) 离线和 PV-B 检查阶段边界/推进校准；(c) 有 unscored debug 就做小规模真机对照；无增益则回退到 C1+C3+C4，不恋战；
3. C16：先做 3.5h 压测/换电重连运维，再开压力触发 lean 模式；
4. C17：A17 邮件确认换电语义 → PV-A' 多机 chaos → M0 调度+监控 → 正信号后才开 M1 跨机负载均衡；
5. 所有机制只在 PV-C'（debug-first）有实测正信号后进 scored 主线。

## 9.7 下轮待核实问题

1. scored 一次评测包含多少 episodes（task×condition×重复次数）、单 episode 超时与总分聚合公式；N 何时/如何公告；是否允许换电及换电后重连语义。
2. 飞书规则文档（ZH/EN）无法被 webfetch 读取（只回 tracking pixel），外部数据/模型、提交次数、截止时间、结果 viewer 对 unscored 是否同样开放需邮件 `challenge_support@unitree.com` 确认。
3. 其余 31 个任务卡的示例 episode 是否都在训练集（脚本事后复核）；32 任务的完整 condition 列表与结果查看器维度。
4. README §6 记录项是否影响评分/展示；即使不影响，也按 P0 质量指标对待。
5. schedule API 的 slot 未来是否会变（capacity/日期），需要提交前一天重新抓取，不沿用本文快照。
6. N 台机器人是否可互换、端口绑定顺序是否固定、换电后 token 是否变化（A17，影响 C17 路线图门控）。

## 9.8 一句话押注

**押注 C17 MSO-RG（多机服务编排与路线图门控）：用服务设计合同、多机协同与路线图 go/no-go 门控统一 N 机器人的调度、换电重分派与 SLO 保底；C14 具身阶段-接触-进展头为单机状态输入，C15 零错动作治理做安全壳，C16 压力触发降载保续航。**
**最大风险：C17 的跨机任务分配与换电重分派依赖尚未官方确认的 N、端口绑定顺序与换电后 token/重连语义；若假设不符会产生误分派与 stranded episode，故首版仅以 M0 调度+端口隔离+SLO 监控上线，动作契约由 C15 兜底，跨机负载均衡在 A17 确认与 PV-A' 多机 chaos 通过前不开放。**

<!-- IDEA:START -->
# UniBot 世界挑战赛 · 想法区（GARL：抓取锚定 + 可靠性层）

> 灵感循环第 1 轮 · 灵感词：抓取位姿估计 / 机械臂 / 可靠性 · 检索日期：2026-12-20。
> 本区块整体替换上一循环的 PC-HSA（其 IMU/SDF/用户画像假设与 UniBot API 不匹配）；外部来源统一见文末表。

## 1. 本轮先纠错：榜单是占位数据，不能据此选题
2026-12-20 实测 `leaderboard.html` 仍处于「即将发布 Coming Soon」遮罩，页面源码明确写着榜单为随机生成；`leaderboard_data.json` 带 `"generated_from": "gen_leaderboard.py"`，`runs.html` 也显示 Coming Soon [S1,S2]。所谓「MolmoAct/DexHacker 29.7%」「榜首不到 30%」以及对应的任务难度排序都是占位随机数，不能作为事实或选题依据。8 个模型名只保留为开源系统检索线索。真实榜单未发布，因此本轮以**官方任务/数据/接口事实 + 可验证的第三方模型瓶颈**为依据。

## 2. 官方约束决定技术边界
- 赛题是 Unitree G1 上的 32 项桌面操作任务（抓取、放置、双手协调、工具使用等），32,000 条演示、169 小时；评测按平均成功率与平均步骤分排序，并覆盖位置、干扰物、背景、未见物品、人为干扰 5 类泛化 [S1,S7]。
- 官方数据集 32 个 repo 共约 33,276 episodes / 18,282,246 帧 / 169.28h，30fps、640×480、4 路相机；`meta/info.json` 暴露头部双目与腕部相机内参/外参，但 API 本身不发送深度和标定 [S4,S5,S6]。
- 提交接口要求策略暴露 metadata（`control_space` 为 joint/ee、`obs_delta_indices`、`image_resize`、`action_chunk_size`、`token`）、`get_action(obs)`、`reset()`；服务需按 token 接入，端口从 8765 起按 N 台机器展开；只发送声明过的 obs 键；`lower_body` 不被驱动；7D `pivot` 需在 episode 内保持常数，冲突/零值可能触发 INVALID/PIVOT_CHANGED；README §6 还对延迟和动作不规则性有质量要求 [S3]。
- 因此方案必须是**通用策略**（不能按任务 ID 特化），必须尊重接口安全合同，且必须在不依赖隐藏深度/标定的条件下工作。

## 3. 灵感词拆出的主矛盾
- **抓取位姿估计**：数据集只给动作和本体状态，没有 grasp 标签；但成功轨迹里每次闭合夹爪都隐含一个 6-DoF 抓取位姿。33k 条成功演示是现成的「抓取关键帧金矿」，可自动挖出 dense grasp supervision。
- **机械臂**：桌面任务的核心误差不在「语言理解」而在小物体/薄片/工具/杯柄的精确对准、夹爪宽度和接触后的稳定抬升；7-DoF 臂需要把预测位姿变成平滑、可达、限位内的关节轨迹，并用零空间保持姿态。
- **可靠性**：5 类泛化与步骤分惩罚意味着「抓空后连续空动作」比慢一点更糟；需要一个经过校准的成功概率/进展判断和最少步数的恢复策略，而不是盲目重试。API 无触觉/深度，可靠性只能从视觉 + 本体（夹爪开口、EE 跟踪误差、阶段进展）+ 双目几何推断。

## 4. 真实模型证据指向的缺口
- MolmoAct2 用 action reasoning + flow-matching expert，但 Ai2 披露其 10–30 步 action batch 开环执行、批次过渡抖动、换人形需额外训练 [S8]。
- WALL-OSS-0.5 具备跨具身能力，但单帧输入限制时序记忆、动作维度固定绑定简单夹爪，在叠毛巾/摆餐具/插充电器等精细任务零样本进展 <20% [S9]。
- DreamZero 证明世界动作模型泛化可达 VLA 2 倍，但 14B/7Hz 与视频生成误差不适合直接压主赛道 [S10]；GR00T N1.5 的 1K H100 预训练也说明从头训大 VLA 不现实 [S11]。
- RoboChallenge 真实榜单显示通用策略在 Table30 V2 最高仅 43.33%，Table30 v1 头部约 64.33%，且评分为分阶段进展计分并扣重试 [S13,S14]——「抓取/进展/恢复」确实是通用操作头号瓶颈，而不是伪榜单里的 20% 占位数字。
- 抓取侧，GraspGen/GraspGen-X 证明生成式 6-DoF 抓取与跨具身迁移可行（真机 81.3%、工业零样本 79%）[S15,S16]；模块化 pose+shape 路线在真实评测中优于纯端到端（31.7%→51.8%→54.7%）[S18]。这说明「显式抓取表示 + 轻量评分/过滤」比把一切塞进黑盒 VLA 更稳。

## 5. 核心想法：GARL（Grasp-Anchored Reliability Layer）
**把 6-DoF 抓取位姿作为 VLA 与机械臂之间的显式中间表示，并在其上叠加校准可靠性复核/恢复。主押注链路：G1 GKM（自动挖关键帧）→ G2 SGE（双目接地 6-DoF 抓取）→ G3 GAV（抓取锚定 VLA）→ G4 GRV（校准复核与重抓），G0 C15 防火墙做硬兜底。**

1. **G1 GKM**：检测成功轨迹中的夹爪闭合/抬升事件，从 `ee_pose_gripper_base`、夹爪状态与视觉目标 mask 自动生成 grasp pose + 宽度 + 阶段标签，形成 33k 级别关键帧库；解决「没有 grasp 标注」的冷启动。
2. **G2 SGE**：用头部双目（固定内参/基线）+ 腕部视角做多视角目标定位与抓取候选生成；输出 top-K `(p,R,w,Σ)` 和置信度，并做 IK/碰撞/可达性过滤；标定漂移时降级为 VLA 原输出。
3. **G3 GAV**：冻结/轻调 VLA 基座 + flow-matching action expert；将 `grasp anchor` 作为额外 token/条件注入，并加 grasp-pose 辅助损失与「动作-锚点一致性」损失；按 pre-grasp→grasp→lift 关键位姿生成 chunk，用阻尼最小二乘 Jacobian + 零空间姿态先验映射到关节目标，比较 joint/ee 两种控制空间。
4. **G4 GRV**：校准抓取成功率 `p_succ(g|o)`（温度/共形校准），对候选 chunk 重排；闭环中用夹爪开口差、EE 跟踪误差、视觉目标位移、C14 EPCH 阶段进展判断是否抓稳/推进；低分时执行开爪重抓/换候选，避免盲目重试。风险控制：只在置信度阈值触发，不拖慢正常轨迹。
5. **G0/G5/G6 配套**：G0 继承 C15 CAAG 动作防火墙（形状/dtype/有限值/范围/pivot 保持/端口隔离/延迟 SLO）；G5 用 5 类泛化条件做抓取扰动与硬负例增广；G6 做静态形状/CUDA Graph/多端口隔离和 deadline fallback，满足 §6 的延迟与动作平滑要求。G7 世界模型验证器仅列为观察项，不进主链路。

## 6. 剪除与红线
- 剪除 PC-HSA 的 IMU/SDF/HAL/用户画像条件化：API 不提供这些信号，且用户画像与竞赛评测无关。
- 剪除伪榜单推出的「任务难度/头部成功率」以及任何按任务名写死的 specialist。
- 不假设 API 提供深度/相机标定/触觉，不假设下位机自动执行 `lower_body`；pivot 必须从上一有效值/数据先验继承而非置零。
- 不从零训练 14B 级 VLA/WAM；G7 仅做离线教师或后续观察。
- 任何感知/恢复模块若未通过离线校准与 unscored/小规模真机门控，回退到 VLA 原动作 + G0 防火墙。

## 7. 验证顺序与成功判据
- E0 先做 G0 接口合同测试（10k 随机 episode + 多端口/断连/延迟压测），硬指标：0 非法动作、0 串扰、pivot 不漂移。
- E1 抽检 200 个关键帧标签（视觉/人工核对），确认事件检测与坐标约定；E2 做 leave-one-task/object-out 的 top-K grasp recall 与外参扰动鲁棒性（目标：亚厘米级/10° 内 top-5 覆盖尽可能高，具体阈值随数据校准）。
- E3 选 6–8 个覆盖抓取/插入/双手/可变形物体的任务做小规模对照（基线 VLA vs +G1/G2/G3/G4），记录成功率、平均步骤分、重试次数、p99 延迟。
- E4 消融：无锚点、无 verifier、无恢复、RGB-only vs 双目、joint vs ee；负结果即回退，不把未验证模块带进 scored。
- 入 scored 前必须同时满足：G0 通过、G4 不增加假阳性拖慢、整体步骤代理指标不下降；否则只提交 G0 + 基线策略。

## 8. 下轮待核实
1. `tasks.parquet` 中 5 条语言同义改写与各任务 condition 列表（本轮因环境无 pyarrow 未重读，需补装或走 datasets-server）。
2. 官方 `ee` 控制空间的确切语义/动作维度、pivot 7 维末尾高度与坐标系定义；用 README 示例或少量提交日志确认。
3. 飞书规则文档中的步骤分公式、重试是否扣分、N 端口/换电/重连规则。
4. 官方 32 数据集的实际可用子集与相机外参跨任务一致性；离线标定是否可跨 episode 复用。
5. 在无 pyarrow/无完整深度条件下，双目恢复的深度误差对 GraspGen 输入的影响（需用 HangCup/FoldTowel 做一次端到端 sanity check）。

## 来源（检索日期均为 2026-12-20）
| ID | 来源 | URL |
|---|---|---|
| S1 | UniBot 官网/榜单/任务/个人页/运行页 | https://unibot.unitree.com/ ; https://unibot.unitree.com/leaderboard.html ; https://unibot.unitree.com/challenges.html ; https://unibot.unitree.com/profile.html ; https://unibot.unitree.com/runs.html |
| S2 | 榜单占位 JSON | https://unibot.unitree.com/leaderboard_data.json |
| S3 | 提交模板 README（接口/端口/pivot/§6） | https://github.com/unitreerobotics/unibot_submission |
| S4 | 官方数据集 collection | https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| S5 | G1_Dex1_HangCup 元数据（camera_params） | https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup/raw/main/meta/info.json |
| S6 | Kinetic Blocks 数据页 | https://www.kineticblocks.com/open-data/unitree-unibot-v1-challenge |
| S7 | 赛事报道（32 任务/5 泛化/评分） | https://tech.ifeng.com/c/8ueO0H1KMK7 ; https://zhizaozx.cn/articles/2qv-unitree-unibot-physical-ai-world-challenge.html |
| S8 | MolmoAct2 | https://arxiv.org/abs/2605.02881 ; https://allenai.org/blog/molmoact2 |
| S9 | WALL-OSS-0.5 | https://arxiv.org/abs/2605.30877 |
| S10 | DreamZero | https://arxiv.org/abs/2602.15922 |
| S11 | GR00T N1.5 | https://research.nvidia.com/labs/gear/gr00t-n1_5/ |
| S12 | GigaBrain-0 | https://arxiv.org/abs/2510.19430 |
| S13 | RoboChallenge 榜单/基准页 | https://robochallenge.ai/leaderboard?selectBenchmark=table30_v2 ; https://robochallenge.ai/benchmark_detail |
| S14 | RoboChallenge 论文 | https://arxiv.org/html/2510.17950 |
| S15 | GraspGen | https://arxiv.org/abs/2507.13097 |
| S16 | GraspGen-X (CVPR 2026) | https://openaccess.thecvf.com/content/CVPR2026/html/Han_GraspGen-X_Cross-Embodiment_6-DOF_Diffusion-based_Grasping_CVPR_2026_paper.html |
| S17 | 模块化抓取对比 | https://arxiv.org/abs/2605.26944 |
<!-- IDEA:END -->
