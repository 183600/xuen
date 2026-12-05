<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感循环 · 多视角视觉 / 无刷电机 / 动作分块）· session r1 · 第 4 轮

**本轮随机灵感词**：多视角视觉、无刷电机、动作分块
**上一轮基础**：SC2M-3（P-01 自标定 / P-02 BEV 语义地图 / P-03 地图条件化 VLA / P-04 3D 一致增广 / P-05 数据飞轮 / P-07 服务工程 / P-08 VCR 验证-重试 / P-09 OCG 对象中心接地 / P-10 权重合并 / P-11 竞赛运营学 / P-12 SIG 意图子目标图 / P-13 AGC 连续孔径 / P-14 CAS 双臂动作屏蔽）全部保留；P-06 已并入 P-09，P-10 本轮归档。
**本轮性质**：证据密集型增量轮。不是再换一个更大的底座，而是把官方 WLA 训练/服务配置与赛题 API 逐字段对齐，寻找「官方没用、赛题却给」的免费信号。三个灵感词对应三个执行治理层：**P-15 MVS（多视角）→ P-16 PCS（无刷电机/本体感受）→ P-17 CEG（动作分块）**，并深化 P-01/02/03/04/07/08/09/13/14。

## 0. 赛事核实 v4（检索日期：2026-12-05；★ = 本轮新增或更新）

| # | 已核实事实 | 来源 |
|---|---|---|
| F1 | 32 项真实桌面操作任务（抓取/放置/双手协作），32,000 episodes / 169 小时官方数据；每任务「得分点（满分 100）」分步计分；五类泛化场景（位置/干扰物/背景/未见物品/人为干扰）；参赛七步流程复核无误 | unibot.unitree.com（challenges.html，2026-12-05） |
| F2 | 排行榜与运行记录页（Runs，含每条评测视频）今日仍「Coming Soon」；外部检索无公开成绩；「榜首成功率 <30%」仍按用户情报处理并持续跟踪 | leaderboard.html / runs.html（2026-12-05） |
| F3 | 32 任务精确清单复核；集合内 32 个数据集全部为 `G1_Dex1_*` 命名——评测本体 = G1 + Dex1 末端；同族另有 Dex3/Brainco 等非本赛集合 | huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset |
| F4 | ★ 数据集数据卡复核：4 路视频 `head_stereo_left/right`（校正立体对）+ `wrist_left/right`；480×640、30fps、AV1；状态/动作含双臂 7 维、lower_body 15、EE pose（base/torso 两套）、`state_torso`、`state_d435`、`waist_state_joint`、`recomputed_ee_valid`；动作含 `pivot[7]`、`base_command[4]`、`action_d435[6]`、teleop 遗留 `gripper_controls[4]`（非动作）；夹爪 left/right 各 1 通道连续孔径 5.5–0.0（开→闭），数据卡明示功能仅 Open/close；每任务 970–1.53k episodes，数据更新停留在 2026-10-14 | HF `unitreerobotics/G1_Dex1_HangCup` 数据卡 + 集合页时间戳 |
| F5 | ★ 提交接口 v2（2026-08-21，commit `edd0a1c9`，无新 commit）：obs = 4 路 `cam_left_high / cam_right_high / cam_left_wrist / cam_right_wrist` + 左右臂各 7 关节 + 左右 EE pose `[6]`（xyz+rpy，base 系）+ 左右夹爪 `[1]` + lower_body `[15]` + language；action = joint 或 ee 二选一 + 夹爪 + `pivot[7]`；metadata 增加 `action_chunk_size`、`obs_delta_indices`（按 key 的时序堆叠）、`image_resize`；**obs 不含力矩/电流/温度/关节速度** | github.com/unitreerobotics/unibot_submission（README + example_env.py，2026-12-05） |
| F6 | 规则手册 §1–§2.2 已核实（单模型 / 每任务 10 次运行·5 泛化各 2 次 / 180s / 提交日期 tie-break / 单任务不计分通道 / 全量数据）；★ 本轮中文与英文 Feishu 文档均只返回 JS 壳/空内容，§2.3–§6 仍未获取——P-05 合规闸门维持 | scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh（2026-12-05） |
| F7 | Dex1 在挑战赛中仅 1 通道开合指令（连续 5.5–0.0）；「灵巧手」可操作空间 = 孔径时机与几何，而非多关节协调 | F3/F4 |
| F8 | ★ UnifoLM-WLA-1.0-Base 开源（2026-09-28，6B，Apache-2.0）：~2,500h 真机、单模型 64 任务；**官方 Dex1 训练配置只用 3 路图**：`head_stereo_left`（校正）+ `wrist_left` + `wrist_right`；`image_size [336,448]`；`chunk_size 30`（1s@30fps）、`action_horizon 30`、EE 动作、54 维动作、4 步去噪；`config` 里 `max_delay: 10`、`rtc` 脚手架存在，但**发布的 `predict_action` 未暴露 prefix pinning，RTC 不是免费功能** | github.com/unitreerobotics/unifolm-wla（unitree.yaml / docs / 代码）+ HF `UnifoLM-WLA-1.0-Base/config.yaml` |
| F9 | WLA 动作/状态处理规范：54 维统一动作、60 维状态；夹爪切片 [6:7]/[19:20]「可选二值化」；`gripper_norm=minmax_q`；灵巧手槽位 [7:13]/[20:26]（Dex1 未用）；base pose [35:41]=相对 xyz+旋转向量、height [41:42] → pivot_3..5 首个可检验假设 | github unifolm-wla / docs/robot_action_state_processing_en.md |
| F10 | UNICALIB v0.2.1（2026-11-27 推送）：官方相机标定工作台（内参/外参/眼在手/眼在外、ChArUco/棋盘格、焦点检查、一键写回）；附带 G1 29-DoF 等 URDF（G1: head_link 固定）→ P-01 离线 GT 与 P-14 FK/胶囊模型直接来源；★ 本轮确认 URDF 关节限位/速度/力矩可读 | github.com/unitreerobotics/uni_calib；unitree_ros `g1_29dof.urdf` |
| F11 | ★ 官方 WLA 模型服务端只用 `cam_left_high` + 两个 wrist（3 路），按 BGR 读图；状态用 `left/right_ee_6d`（xyz+rot6d，9 维）而非赛题 API 的 xyz+rpy；动作输出为**相对 EE chunk**，服务端再 compose 到当前绝对 EE；`pivot` 由 base_command + waist 拼接 → 赛题 API 直接复用官方 server 时必须做 rpy↔rot6d、RGB↔BGR、相对↔绝对、pivot 语义四处合同转换 | github unifolm-wla / model_server/action_server_wbc_msgpack_unitree.py |
| F12 | ★ G1 硬件：关节为低惯量高速内转子 PMSM + FOC + QDD 行星减速 + 双编码器，底层控制 500Hz；手臂 25N·m / 37rad·s⁻¹，腕 5N·m / 22rad·s⁻¹，膝 90–120N·m；SDK `lowstate` 有 `tau_est`/温度，但**赛题 API 不暴露** | unitree.com G1 产品页；support.unitree.com G1 开发者文档；unitree_ros URDF；eefocus G1 teardown |
| F13 | ★ 公开参赛/基线工件（非官方榜单）：① LingBot-VLA 2.0 UniBot LoRA——全量 32k（33,276 episodes）、joint 控制、H=50、10k steps、单张 RTX 4090，~0.35s/50-step chunk，ArrangePlates 开环 MAE 0.176；② 官方 WLA-Base FT（`hjx1995/...-FT`）——60k steps、全参微调、8 GPU、EE、H=30 | HF `ezhoureal/lingbot-vla-v2-unibot-lora`、`hjx1995/UnifoLM-WLA-1.0-Base-FT`（2026-12-05） |
| F14 | ★ 关键信息不对称：数据集与赛题 API 都提供**右目 `head_stereo_right` / `cam_right_high`**，但官方 WLA 微调配置与模型服务端都不消费它；右目是「赛题给了、官方基线没用」的免费米制几何信号 | F4 + F8 + F11 |
| F15 | ★ 外部报道仍以 2026-07 启动稿为主（32 任务/32k/169h/五泛化轴）；无公开榜单、无头部方案技术报道；公开 HF 工件是唯一可观察的「头部画像」代理 | ifeng / Sina / ITBear（2026-07-10~11）；HF 检索（2026-12-05） |
| F16 | ★ 官方仓库/data 版本冻结：`unibot_submission` 最新 commit 2026-08-21；`unifolm-wla` 最新 2026-09-29；数据集 lastModified 2026-10-14；赛题页面无新规则 | GitHub API / HF API（2026-12-05） |

## 1. 由新事实导出的赛制洞察

1. **基座同质化被公开工件坐实**：官方 WLA-Base 全参 FT（F13②）与第三方 LingBot-VLA 2.0 LoRA（F13①）都在同一份 32k 上微调；差异主要是底座、动作空间（EE vs joint）与 chunk 长度（30 vs 50），而不是闭环机制。**「榜首 <30%」的天花板更像执行-验证层的共性缺口，而不是底座容量不足**。SC2M 的「单基座 + 脚手架」总路线继续成立。
2. **右目是最大的免费信息套利（本轮最重要洞察）**：官方训练/服务只用 3 路（F8/F11），赛题 API 给 4 路（F5），数据集有 4 路（F4）。头部基线大概率也不会主动加右目 → 右目可提供：头立体米制深度、遮挡可见性、跨视角重识别、view-consensus 候选。它直接命中「位置变化 / 背景差异 / 人为干扰」三条泛化轴，且 v0 不需要重训 6B 底座。
3. **动作块长度是接口级杠杆，不是小超参**：WLA H=30（1s）、LingBot H=50（1.67s）、示例 H=8；块越长开环误差越大，块越短推理/边界开销越大。官方 flow-matching 只采样一次，**随机性与候选选择完全未利用**。在 180s / 10 次运行 / 2 次每泛化轴的预算下，块边界抖动和一次坏采样都可能整段报废。
4. **无刷电机给了「不花钱的力觉」**：G1 是 500Hz PD 位置控制 + QDD 无刷电机（F12）；赛题 API 虽不给 tau/current，但**指令位置与实测位置之差** e_t 是免费本体感受信号。自由空间 e_t 小且平滑，接触/负载时方向性增大——可做接触检测、抓取负载确认、碰撞后验；同时关节速度/力矩限位可用于动作块可行性裁剪。
5. **接口合同是隐形失败源**：官方 server 的 3 路/BGR/rot6d/相对 EE/pivot 拼接（F11）与赛题 API 的 4 路/RGB/rpy/绝对 EE/pivot[7]（F5）存在四处语义差。直接复用官方 server 的选手可能在颜色相关任务（ColorArrangement/FruitSorting）和放置精度上系统性掉分，却不知道原因。P-07 必须升级为「逐字段合同审计」。
6. **世界模型不是本轮主菜**：WLA/ER-Flow 已有未来动态区域建模（F8），但把它变成可靠的 chunk critic 需要额外推理改造与验证；在榜单不可见、真机预算有限的情况下，先用几何/控制/采样的确定性治理层更划算。世界模型放 P-17 v2 孵化。

## 2. 头部方案画像与瓶颈假设 v4（榜单未公开；F13 提供公开工件锚点）

**画像 A（官方路线）**：UnifoLM-WLA-1.0-Base 全参微调或 LoRA；EE 相对动作；3 路图（左头+双腕）；H=30；8 GPU / 60k steps 级；输出经官方 server 的 compose 逻辑转绝对 EE。优势：与数据/接口同源、先验强；缺口：无右目、无闭环验证、无接触感、无块治理。

**画像 B（第三方强底座路线）**：LingBot-VLA 2.0（6B，Qwen3-VL-4B + MoE action expert）在 32k 上 LoRA；joint 控制；H=50；单张 4090 可训/可推；开环 MAE 0.176（ArrangePlates）。优势：预训练更强、推理快；缺口：joint 动作与赛题 EE 接口需转换、无标定几何、无闭环验证、无块治理。

**共同瓶颈（B11–B16）**：
- **B11 右目/立体未用** → 无米制深度、无遮挡可见性；位置/背景/干扰轴下地图与验证易错。
- **B12 块边界无治理** → 30Hz 位置目标在块边界跳变，QDD 无刷电机跟踪误差/振动/接触冲击；接触丰富任务（插拔、倒水、折叠）最先坏。
- **B13 单次采样** → flow-matching 方差直接进入执行；没有 best-of-K/一致性选择。
- **B14 无力觉后验** → 抓空/滑移/碰撞只能靠视觉事后发现；恢复窗口被延迟吃掉。
- **B15 遮挡下身份断裂** → 单视角 VCR 把「被手臂挡住」误判为「物体消失/移动」，m4 重绑定失败。
- **B16 接口合同错误** → 相对/绝对、rot6d/rpy、RGB/BGR、pivot 语义；静默掉分。

## 3. 灵感词交叉分析 → 统一命题（SC2M-4）

- **多视角视觉（词 1）→ P-15 MVS**：不把右目硬塞进 VLA 重训，而是做「几何+验证+候选」三层消费：头立体 → 米制深度/点云；4 视角 → 每实例可见性；跨视角特征 → 重识别；可选 view-consensus → 用左/右目两套输入各出候选，按几何/任务一致性选。它把 B11/B15 变成可测的 m8 事件，并为 P-02/P-14 提供 3D OBB。
- **无刷电机（词 2）→ P-16 PCS**：把 `e_t = q_obs − q_cmd` 变成接触/负载代理；用 URDF 雅可比给方向；用提升阶段误差增量确认抓取负载；用关节限位/速度/加速度约束做动作可行性裁剪。它把 B12/B14 变成 m9 事件，并与 P-13（夹爪孔径）组成「夹持-负载」双证据。
- **动作分块（词 3）→ P-17 CEG**：v0 块边界 minimum-jerk 过渡 + 可行性/碰撞裁剪；v1 best-of-K 候选选择（不同噪声/不同视角/不同历史）；v2 世界模型 critic 孵化。它把 B12/B13 变成可测的延迟-成功率曲线，且完全在服务层，单模型合规。
- **统一命题（SC2M-4）**：**单基座（WLA-Base 为主、LingBot 为备）+ 执行治理层（MVS/PCS/CEG）+ 既有五层（地图/意图/验证/屏蔽/孔径）**。三层新增都不改底座权重即可 v0 上线；它们共享同一份观测、同一份 3D 地图、同一个动作 governor，接口是「字段/事件」级，不重复工程。与命题 3（重试增益）互补：MVS 降低误判（提高有效 p），PCS 提高检出（提高 d），CEG 降低坏采样（提高 q）。

**架构维度评估（本轮明确取舍）**

| 维度 | 现状/机会 | 本轮决策 |
|---|---|---|
| VLA | WLA-Base / LingBot / π0.5 / GR00T 均可微调；基座商品化 | 不换底座；WLA-Base 主，LingBot 备；把预算放在执行层 |
| World Model | WLA/ER-Flow 已有未来动态区域；可做 chunk critic | 孵化（P-17 v2）；不单独训大 WM |
| 混合 | VLA + 几何 + 控制 + 验证 | **主路线**：SC2M-4 执行治理层 |
| 数据 | 32k 冻结 + DiverseManip；4 视角未充分利用 | P-04 继续；P-15 v2 3DGS/新视角增广 |
| 接口 | chunk size / obs stacking / 4 views / image resize | P-07 合同审计 + P-17 块治理；优先做零训练杠杆 |

## 4. 创新点清单（持续迭代 · 第 4 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。P-01–P-14 只写本轮增量；P-15–P-17 全量展开。

### P-01 在线自标定与观测典范化【第 1 轮立项 · 本轮深化：立体基线 + 手眼】
- 增量：① 头立体对基线/内参自标定，用 UNICALIB（F10）的 G1 标定作离线 GT；② 腕相机手眼标定用 FK + UNICALIB 流程；③ 为 P-15 提供 4 视角统一坐标，为 P-14 提供 3D OBB 坐标系。
- 状态：深化中；E12 先测立体深度误差，E1 无板自标定残差与 UNICALIB 对齐。

### P-02 桌面 3D 语义地图【第 1 轮立项 · 本轮深化：点云 + 可见性】
- 增量：实例字段新增 `pointcloud`（头立体 + 腕单目尺度对齐）、`obb`、`visibility{v}`（每视角可见性）、`view_confidence`；`attributes` 保留 color/category；`grasp_affordance` 保留多假设方位/宽度。P-15 的 z-buffer 可见性直接写入地图。
- 状态：深化中；字段接口随 P-15/P-16/P-17 冻结。

### P-03 地图条件化 VLA【第 1 轮立项 · 本轮重定位：3 路默认 + 右目可选】
- 增量：底座锚定 WLA-Base（Apache-2.0；3 路、H=30、EE）；v0 不改输入，只把 P-15 的 3D 地图/可见性作为 VCR/SIG 的条件；v1 可选 LoRA 加右目 token（需重训，收益待 E12）；备选 LingBot-VLA 2.0（joint，需动作合同转换）。
- 状态：维持；阶段① WLA-Base + 32k LoRA 基线复现。

### P-04 3D 一致数据增广 ×32k【第 1 轮立项 · 本轮深化：多视角/3DGS 增广】
- 增量：五算子不变；新增 v2 可选 **4 视角 3DGS/NeRF 新视角 + 背景替换**（用 `state_torso`/`state_d435` 位姿），专攻背景/位置/遮挡轴；先在小任务子集验证，不默认全量。外部数据 DiverseManip 继续 stage-0 混入。
- 状态：立项维持；A_int 原型进行中；3DGS 为 P-15 v2。

### P-05 评测数据飞轮【第 2 轮重划 · 维持：条件启用】
- F6 本轮 Feishu 仍为 JS 壳，§5 条款未核实；闸门维持：仅单任务不计分通道启用，计分数据只落盘。状态：不变。

### P-06 腕相机近距微策略【已并入 P-09 · 记录维持】

### P-07 推理服务与接口工程【第 1 轮立项 · 本轮升级：逐字段合同审计】
- 增量：新增 **E15 合同审计**：① 相对 EE chunk → 绝对 EE（SE3 compose，F11）；② rot6d ↔ rpy（F11 vs F5）；③ RGB ↔ BGR（F11 的 cv2 约定 vs 赛题 RGB）；④ pivot[7] 与 base_command/waist 的映射（F9/F11）；⑤ `action_chunk_size` 与模型训练 horizon 对齐；⑥ `obs_delta_indices` 堆叠/`image_resize` 延迟；⑦ 180s 预算与 p99 延迟。E-pivot 继续。
- 状态：随 P-03 落地；E15 在第一次单任务通道前完成。

### P-08 VCR 闭环验证-重试【第 2 轮立项 · 本轮扩容：m8/m9 + 可见性】
- 增量：失败库扩至 m1–m9：新增 **m8 跨视角不一致/遮挡误判**（P-15 的 visibility/consistency 事件；m1 只在所有视角都不可见且最后已知格为空时触发）；新增 **m9 跟踪误差接触/负载异常**（P-16 的 e_t 残差事件；抓空/滑移/碰撞后验）；m4 重绑定用 P-15 跨视角 re-ID；m6 碰撞继续用 P-14；恢复宏增加「沿接触反方向后退再接近」。
- 状态：深化中；E5 replay 增补 m8/m9 统计；E13 标定 m9。

### P-09 OCG 对象中心接地【第 2 轮立项 · 本轮深化：立体宽度 + 跨视角重识别】
- 增量：关键点/宽度估计改用头立体点云 + 腕近距；跨视角 DINO/CLIP 特征做实例重识别；给 P-13 宽度、P-15 绑定、P-14 多假设方位。
- 状态：深化中；E6 维持。

### P-10 单模型合规的权重特化【第 2 轮重划 · 本轮归档】
- 理由：基座同质化 + LoRA 已足够；task-arithmetic 合并的边际收益低。**移出主清单，保留记录**；若 P-03 基线复现后发现任务间负迁移，再解冻。

### P-11 竞赛运营学【第 2 轮立项 · 维持】
- E7 dry-run、提交节奏、ROI 表不变；新增 E11–E15 纳入单任务通道迭代日历（F6e）。状态：随 E3 生效。

### P-12 意图子目标图 SIG【第 3 轮立项 · 本轮优先级微降】
- 理由：P-15/P-16/P-17 的零训练杠杆更早见效；SIG 仍保留，作为 CEG 的 progress 评分器与 VCR 的子目标锚点。状态：立项维持，排在 E12–E14 之后。

### P-13 连续孔径抓取控制 AGC【第 3 轮立项 · 本轮深化：跨视角抓取确认】
- 增量：孔径轨迹不变；抓取成功判定增加 P-15 腕/头跨视角证据（物体在两指间 + 提升后仍可见）与 P-16 负载证据（提升阶段 e_t 增量），三证据投票；m7 滑移继续。状态：v0 统计挖掘 + E10。

### P-14 双臂动作屏蔽壳 CAS【第 3 轮立项 · 本轮深化：立体 OBB + 执行可行性】
- 增量：障碍集改用 P-15 头立体点云/OBB（比单目检测框准）；加入 P-16 的关节限位/速度/加速度约束（执行可行性），与碰撞约束一起做 chunk 投影；仍零训练、<1ms/chunk。状态：E8 几何 replay；与 P-16 合并为统一 governor 的几何子层。

### P-15 多视角立体与可见性 MVS：Multi-View Stereo & Visibility（多视角视觉）【本轮新增 · 本轮押注】
- **动机**：官方 WLA 训练/服务只用 3 路（F8/F11），赛题 API 与数据集都给 4 路（F4/F5/F14）；右目是免费米制几何。单目 head 无可靠深度，腕相机单目且随臂动；位置/背景/人为干扰轴的遮挡会让单视角 VCR 误判 m1/m4（B11/B15）。F15 显示无公开榜单，头部方案大概率沿用官方 3 路配置——这是信息差。
- **差异**：不是把右目塞进 VLA 重训，而是三层消费：① **几何层**：头立体（SGBM/RAFT-Stereo）→ 米制深度/点云，左目+右目互检；② **验证层**：4 视角实例投影 + z-buffer 可见性 + 跨视角 re-ID，给 VCR 提供 `visibility`/`consistency` 字段；③ **决策层（可选）**：view-consensus——左/右目两套输入各跑一次策略，按 CAS/PCS/SIG/跨视角一致性选 chunk。与 P-02/P-08/P-09/P-14 都是字段级接口，不引入第二模型。
- **可行性**：高。数据集的头立体对已校正；UNICALIB 提供标定/URDF；SGBM 10–30ms、RAFT-Stereo GPU 20–40ms；SAM2/YOLO-World 已在栈中。v0 零重训；v1 只加推理/几何代码。
- **资源**：0.5 人周工程 + 1–2 A100 天离线评测；数据用 32k 的 4 路视频 + `state_torso`/`state_d435`；推理可复用现有 GPU。
- **步骤**：① 在 32k 上验证立体校正/基线，测深度误差 vs D435/已知物体尺寸；② 实现 4 视角实例投影与可见性，在 held-out episodes 上量化遮挡事件与 m1 误报下降；③ 实现跨视角 re-ID（DINO/CLIP + 3D 门控），测 m4 重绑定；④ 可选 view-consensus（K=2），离线测动作误差、实机单任务 A/B；⑤ v2 3DGS 新视角增广，喂 P-04。
- **风险**：评测端右目未校正/与训练分布不一致 → 右目只做验证、左目单目兜底，P-01 在线标定；透明/反光/细物体双目失败（TestTube/Syringe/Glass）→ 置信门控 + 检测框/单目回退；view-consensus 增加延迟 → 只在 T_a≥15 或低置信时启用；右目可能在预训练 VLM 中见过（HIW-500 等），但官方微调/服务未消费——赚的是推理期信息，不是“新数据”。
- **状态**：本轮立项 · **本轮最值得押注**；E12 一周内可出深度/可见性第一版数据。

### P-16 本体感受接触与执行可行性 PCS：Proprioceptive Contact Sensing（无刷电机）【本轮新增】
- **动机**：G1 是 PMSM + FOC + QDD + 双编码器、500Hz PD 位置控制（F12）；赛题 API 不给 tau/current/temperature（F5），但指令位置与实测位置之差 e_t 是免费力觉代理。B12/B14：块边界跳变与接触冲击造成跟踪误差/振动；抓空/滑移/碰撞只能靠视觉事后发现。
- **差异**：① **接触检测**：`e_t = q_obs − q_cmd` 相对自由空间预测的残差 `r_t`，按任务阶段条件化；超阈值发 m9；② **方向估计**：URDF 雅可比 `J^{-T} K r_t` 给笛卡尔接触方向，供恢复宏「沿反方向后退再接近」；③ **抓取负载**：提升阶段 e_t 增量 vs 自由空间基线，确认“抓到了/抓空了”；④ **执行可行性**：关节限位（URDF）、速度（臂 37、腕 22 rad/s）、加速度/ jerk 由 32k 统计，裁剪 chunk；⑤ 平滑性间接降低无刷电机铜损/温升。
- **可行性**：高。32k 数据含 action/state 关节序列，可离线算 e_t 并自动标注（抓取/提升事件 + 夹爪状态）；URDF 已有；检测器可为阈值或 <1M MLP。需要验证评测端 PD 增益/重力补偿与采集端不同 → 用任务内相对基线而非固定阈值。
- **资源**：0–0.5 GPU 天离线标定 + 1 人周工程；URDF/FK 复用 P-14。
- **步骤**：① `e_t = q_{t+1} − a_t`（关节空间）与 EE 误差，按接近/抓取/提升/搬运/放置分阶段统计；② 用抓取/提升事件自动标注负载/接触样本，标定 m9；③ 雅可比方向估计 replay 验证；④ 服务层实现跟踪误差监测、抓取负载确认、速度/加速度限位过滤；⑤ 单任务通道 A/B：m9 开/关，测检出延迟、误报、恢复成功率。
- **风险**：e_t 受重力/摩擦/增益影响 → 相对基线 + 阶段条件 + 置信门控；评测端若用速度/力矩前馈，e_t 变弱 → 以夹爪/视觉为主、PCS 为辅；快速运动 e_t 本身大 → 用自由空间回归预测残差；误报导致不必要重试 → 滞回 + 每阶段重试上限。
- **状态**：本轮立项；E13 离线标定先行，再决定实机权重。

### P-17 动作块集成治理 CEG：Chunk Ensemble Governor（动作分块）【本轮新增】
- **动机**：WLA H=30（1s）、LingBot H=50（1.67s）、示例 H=8；块越长开环误差越大，块越短推理/边界开销越大；官方 flow-matching 只采样一次，随机性未利用（B12/B13）。赛题 metadata 把 `action_chunk_size` 与 `obs_delta_indices` 暴露给选手（F5），这是接口级杠杆。
- **差异**：v0 **块边界治理**——新块首 k 步用 minimum-jerk 从上一块最后指令过渡到新块，再做 CAS/PCS 裁剪；v1 **best-of-K**——同一观测采样 K 个 chunk（不同噪声/不同视角/不同历史），用确定性评分器选：碰撞-free、执行可行、jerk 小、SIG 子目标进度大、夹爪孔径与物体宽度一致、跨视角一致；v2 **世界模型 critic**——用 WLA/ER-Flow 未来动态区域预测给候选打分（同一主干上的头，不引入第二模型）。与 P-14/P-16 的关系：CEG 选候选，CAS/PCS 过滤/修正。
- **可行性**：高。v0 纯后处理；v1 只需多次前向（6B 模型 4 步去噪，K=2–4 需实测延迟）；评分器全是几何/规则，无训练。v2 需改推理代码与验证，风险较高，孵化。
- **资源**：v0 0 GPU、0.5 人周；v1 1–2 A100 天 + 1 人周；v2 2–3 GPU 周（如启用）。
- **步骤**：① E11 离线回放 H∈{8,15,30,50} 的动作误差增长/边界跳变/推理延迟，确定每个底座的 H（优先用训练 horizon，不为短块牺牲分布）；② 实现 minimum-jerk 边界过渡 + 速度/加速度限制，replay 测 jerk/跟踪误差下降；③ 实现 K 候选与评分器，离线用 ground-truth 动作误差校准权重；④ 单任务通道 A/B（single vs best-of-K）；⑤ 若 v1 有效再评估 v2 WMC，否则封存。
- **风险**：best-of-K 放大模型偏见（选“看起来好但实际错”）→ 离线校准 + 实机小样本 + 保守回退；延迟/显存 → K 上限、缓存视觉特征、只在低置信/接触阶段启用；块边界平滑引入滞后 → k≤5、只平滑首段、接触段可关闭；H 与训练 horizon 不匹配 → 优先训练 H。
- **状态**：本轮立项；v0 + E11 先做，v1 视延迟而定。

**修剪记录（第 4 轮）**：P-10 归档（基座同质化 + LoRA 足够，task-arithmetic 合并收益低）；P-06 并入 P-09 记录维持；P-12 优先级微降（让位于零训练杠杆）；P-13/P-14 保留并与 P-16 合并为统一 governor 的子层；不删除 P-01–P-14 的任何已验证结论。

## 5. 形式化骨架（新增定义 10/11/12、命题 7/8/9；定义 1–9 与命题 1–6 承前）

### 定义 10（多视角可见性与一致性）
实例 $i$ 在视角 $v\in\{L,R,WL,WR\}$ 的可见性
$$\mathrm{vis}_{i,v}=\mathrm{IoU}\big(\pi_v(\mathrm{OBB}_i),M_{i,v}\big)\cdot(1-\mathrm{occ}_{i,v}),\qquad \mathrm{Vis}_i=1-\prod_v(1-\mathrm{vis}_{i,v}),$$
其中 $\mathrm{occ}_{i,v}$ 由 z-buffer 与手臂/其他实例遮挡计算；跨视角一致性 $C_i=\cos(f^v_i,f^{v'}_i)$（DINO/CLIP 特征 + 3D 位置门控）。VCR 的 m1 仅在 $\mathrm{Vis}_i<\tau$ 且最后已知格在 head 视角为空时触发；否则更新地图/重绑定，避免遮挡误判。

### 定义 11（本体感受接触残差）
$$e_t=q^{\mathrm{obs}}_t-q^{\mathrm{cmd}}_{t-1},\qquad r_t=e_t-\hat e_t(\text{free-space}),\qquad s_t=\|r_t\|_{\Sigma^{-1}},$$
$s_t>\theta$ 且阶段 $\in\{\text{reach,lift,transport}\}$ → m9；接触方向 $\hat f_t\propto J^{-T}K r_t$；抓取负载 $\Delta s=s_{\text{lift}}-s_{\text{free}}>\theta_g$ 作为“抓到了”的物理证据。

### 定义 12（块集成治理算子）
候选集 $\mathcal A=\{a^{(k)}\}_{k=1}^K$，评分
$$S(a)=-\lambda_c\mathrm{Col}(a)-\lambda_f\mathrm{Feas}(a)-\lambda_j\mathrm{Jerk}(a)+\lambda_g\mathrm{Progress}(a)+\lambda_v\mathrm{ViewCons}(a)+\lambda_a\mathrm{Aperture}(a),$$
选 $a^*=\arg\max S$；块边界用 minimum-jerk 混合
$$a'_s=(1-\alpha_s)a^{\mathrm{prev}}_{\mathrm{last}}+\alpha_s a_s,\qquad \alpha_s=6s^5-15s^4+10s^3,\ s=0,\dots,k.$$
$k\le5$；若 $K=1$ 则退化为 v0。

### 命题 7（多视角覆盖）
若各视角独立地“看不到目标”的概率为 $p_v$，则至少一个视角看到的概率为 $1-\prod_v p_v$。取 4 视角、单视角 $p=0.3$：$1-0.3^4=0.9919$。相关性会削弱该界，但方向明确：右目把遮挡导致的 m1 误报从 $p$ 量级压到 $\prod p_v$ 量级。E12 直接实测。

### 命题 8（块边界 jerk 抑制）
单位控制步长 $dt$ 内位置跳变 $\Delta$ 的峰值 jerk 约 $\Delta/dt^3$；用 $k$ 步 minimum-jerk 过渡，同样总位移下峰值 jerk 降为 $O(\Delta/(k^3dt^3))$，峰值速度降为 $O(\Delta/(k\,dt))$。$k=5$ 时 jerk 约降 125 倍。代价是首段滞后 $k\,dt$；接触段可关闭或 $k\le3$。E11 测 jerk/跟踪误差下降。

### 命题 9（best-of-K 的决策门）
设单样本成功率 $p$，K 个独立样本至少一个成功概率 $1-(1-p)^K$；评分器在“至少一个成功”时选中成功样本的条件概率为 $q$，则 best-of-K 成功率 $=q\,[1-(1-p)^K]$。$q=1$ 为 oracle；$q=p$ 时反而低于 $p$。**决策门**：仅在离线 top-1 动作误差/成功率显著优于单样本（$q$ 足够高）且延迟 < 1.3× 块时长时启用，否则回退单样本。E14 直接测 $q$。

## 6. 实验设计（E1–E10 承前；新增 E11–E15）

### E11 动作块 horizon 回放（本轮第一优先级之一）
对 WLA/LingBot 在 held-out episodes 上测 $H\in\{8,15,30,50\}$：逐 step 动作误差（MSE/MAE）随 $H$ 的增长、块边界跳变、推理延迟；用 ground-truth 轨迹做开环 rollout。输出：每个底座的推荐 $H$、边界 jerk 分布、$k$ 的选择。决策门：若 $H=30$ 在 1s 处的误差 <1.5× $H=15$，保持训练 horizon；否则考虑短块 + 更频繁重规划。

### E12 多视角立体/可见性（本轮第一优先级）
① 头立体深度 vs D435/已知尺寸：0.5–1m 范围内深度误差、透明/反光子集失败率；② held-out episodes 的 4 视角投影 + z-buffer，量化“head 被遮挡但 wrist 可见”的事件比例；③ VCR m1 误报率：单视角 vs 可见性感知；④ 跨视角 re-ID 在 A_int replay 上的 m4 重绑定准确率；⑤ 可选 view-consensus 的离线动作误差与延迟。决策门：深度误差 <1cm 且覆盖 >80% 帧 → 用于 OBB；遮挡事件 >10% 且 m1 误报下降 >5pp → 启用可见性感知；否则右目仅做验证。

### E13 本体感受接触/负载标定
在 32k 上计算 e_t/r_t 的阶段分布；用抓取/提升事件自动标注；测 m9 的 AUC/误报/检出延迟；测 grasp load 对 AGC 的增益；测速度/加速度限位裁剪对动作误差的影响。决策门：AUC>0.8 且误报<10% → 启用 m9；否则只做 log-only。

### E14 best-of-K 离线评测
用模型采样 K=2/4 个 chunk；评分器（CAS+PCS+SIG+view）选 top-1；与单样本、随机选择、oracle 比较动作误差/成功率代理；测延迟。决策门：top-1 误差显著低于单样本且延迟 <1.3× 块时长 → 启用；否则回退。

### E15 接口合同审计（必须在首次单任务通道前完成）
单元测试：相对 EE→绝对 EE、rot6d↔rpy、RGB↔BGR、pivot/base_command/waist 映射、action_chunk_size 形状、obs_delta_indices 堆叠、image_resize；用 `example/run_client.py` 全流程跑通；记录 p50/p99 延迟。决策门：零 ACTION REJECTED、颜色任务 sanity check 通过。

### E8/E9/E10/E-pivot/E5/E7（承前）
E8 CAS 几何 replay（增补立体 OBB + 执行可行性）；E9 SIG 多物体；E10 AGC 小物体消融；E-pivot 辨识；E5 VCR replay（增补 m8/m9）；E7 dry-run。

## 7. 本轮最大风险

**一句话**：三个新层都押在「免费信号真的免费」上——右目在评测端可能未校正/不是立体对；e_t 可能被控制器增益/重力补偿淹没；best-of-K 可能被延迟与评分器偏见反噬；而官方 WLA/LingBot 基线可能已经隐式利用了这些信号（预训练见过右目、PD 控制本身有负载适应）。因此 **E15 → E11 → E12 → E13 → E14** 必须按此顺序尽早走单任务不计分通道，用数据决定启用/回退，而不是先做工程封装；§2.3–§6 合规闸门（F6）维持，任何训练侧用法前必须拿到 §5 原文或官方书面确认。

## 8. 外部信息来源（检索日期：2026-12-05）

1. UniBot 官网：https://unibot.unitree.com （首页 / challenges.html——32 任务、得分点、七步流程；leaderboard.html、runs.html——均「Coming Soon」）
2. 规则手册（§1–§2.2 承第 3 轮；★本轮中英文 Feishu 均为 JS 壳，§2.3–§6 仍未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh ；英文：https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh
3. ★ UnifoLM-WLA-1.0：https://github.com/unitreerobotics/unifolm-wla （README、docs/robot_action_state_processing_en.md、docs/train_action_expert_en.md、unifolm_wla/dataloader/multi_source_dataset/configs/unitree.yaml、model_server/action_server_wbc_msgpack_unitree.py）；模型与 config：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
4. ★ UNICALIB v0.2.1：https://github.com/unitreerobotics/uni_calib ；G1 URDF：https://github.com/unitreerobotics/unitree_ros/tree/master/robots/g1_description
5. ★ 数据集与 4 路视频：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；数据卡：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup ；DiverseManip：https://huggingface.co/collections/unitreerobotics/unifolm-g1-dex1-diversemanip-dataset ；VLA-0（CC BY-NC-SA）：https://huggingface.co/collections/unitreerobotics/unifolm-vla-0
6. ★ 公开参赛/基线工件：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora ；https://huggingface.co/hjx1995/UnifoLM-WLA-1.0-Base-FT ；LingBot-VLA 2.0：https://github.com/robbyant/lingbot-vla-v2
7. ★ G1 硬件：https://www.unitree.com/mobile/g1/ ；https://support.unitree.com/home/en/G1_developer/about_G1 ；https://support.unitree.com/home/en/G1_developer/basic_services_interface ；URDF 关节限位：https://github.com/unitreerobotics/unitree_ros ；teardown：https://global.eefocus.com/article/unitree-g1-teardown-bom-cost-specs-and-benchmark-analysis-of-the-affordable-humanoid-robot.html
8. 提交仓库（v2 @2026-08-21，无新 commit）：https://github.com/unitreerobotics/unibot_submission ；GitHub API（commits）
9. 外部报道：https://tech.ifeng.com/c/8ueO0H1KMK7 ；https://finance.sina.com.cn/tech/it/2026-07-10/doc-inihinfx8458209.shtml ；https://www.itbear.com.cn/html/2026-07/1439432.html （2026-07-10~11）
10. 外部检索：排行榜/运行记录仍 Coming Soon；无第三方技术报道；公开 HF 工件仅作画像代理（2026-12-05）

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-15 MVS（右目立体 + 4 视角可见性 + 可选 view-consensus）**——官方 WLA 训练/服务只消费 3 路，而赛题 API 与 32k 数据都提供第 4 路右目；把它变成米制深度、遮挡可见性与跨视角候选选择，是零/低训练、直接命中位置/背景/人为干扰三条泛化轴的信息套利，也是 P-08/P-14/P-17 的共同几何底座；E12 一周内即可把“右目有没有用”从假设变成实测。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R4 产物：SC2M-4 = SC2M-3 ⊕ MVS ⊕ PCS ⊕ CEG（把「免费信号」变成执行治理层）

> 灵感循环：第 4 轮 · 灵感词「多视角视觉 / 无刷电机 / 动作分块」· 2026-12-05
> 算法名称：**SC2M-4（Single-Consistent Multi-view Calibrated Manipulation v4）**
> 一句话：单基座 WLA-Base（LingBot 备）+ 既有多视角标定/地图/意图/验证/屏蔽/孔径 + 新增 **MVS 几何、PCS 本体感受、CEG 块治理** 三层执行治理；不换底座、不训第二模型，先用零/低训练杠杆把「右目、跟踪误差、块边界」三个免费信号变成可测事件。
> 灵感词映射：多视角视觉 → MVS；无刷电机 → PCS（跟踪误差/接触/执行可行性）；动作分块 → CEG（horizon/边界/best-of-K）。
> 对接赛事：G1 + Dex1；4 路相机 + 双臂 7×2 + EE 6×2 + 夹爪 1×2 + lower_body 15 + language；joint 或 ee 动作 + gripper + pivot[7]；每任务 10 次运行、5 泛化轴、180s、单模型 F6a。

## 0. 事实 → 设计决策映射（第 4 轮增量）

| 已核实事实 | 设计决策 | 对应模块/实验 |
|---|---|---|
| F8/F11：官方 WLA 训练/服务只用 3 路（左头+双腕），image 336×448，H=30，EE 相对动作，BGR/rot6d | 基座默认走官方 3 路合同；右目不硬塞进底座；先做推理期几何/验证 | C / L / E15 |
| F4/F5/F14：赛题 API 与 32k 数据都有右目 `cam_right_high` / `head_stereo_right` | 头立体 → 米制深度/点云；4 视角 → 可见性；跨视角 → re-ID；可选 view-consensus | L / E12 |
| F12：G1 是 PMSM+FOC+QDD、500Hz PD；API 不给 tau/current，但给 q_obs 与 q_cmd | e_t = q_obs − q_cmd 作接触/负载代理；URDF 雅可比给方向；限位/速度/加速度裁剪 | M / E13 |
| F8/F13：WLA H=30、LingBot H=50、示例 H=8；flow-matching 单次采样 | 块边界 minimum-jerk 过渡；best-of-K 候选；H 优先训练 horizon | N / E11/E14 |
| F5：metadata 暴露 action_chunk_size / obs_delta_indices / image_resize | 块长度、历史堆叠、分辨率都作为接口级实验变量；E15 合同审计 | N / F / E15 |
| F11 vs F5：官方 server 的 rot6d/BGR/相对 EE/3-view 与赛题 rpy/RGB/绝对 EE/4-view 不同 | 逐字段转换；颜色任务 sanity check；pivot 语义单独辨识 | C / F / E15/E-pivot |
| F6：§2.3–§6 仍未核实 | P-05 只走单任务不计分通道；训练侧外部数据/飞轮不启用 | P-05 闸门 |
| F13：公开工件以「官方 WLA FT」与「LingBot LoRA」为主，均无闭环执行治理 | 不换底座；把预算押在执行层；公开工件只作画像，不当作排名 | 全局 |

## 1. 系统总览（SC2M-4）

```
评测端（G1 + Dex1, 4 cams, 30Hz obs）
  │  cam_left_high / cam_right_high / wrist_L / wrist_R
  │  q_L/q_R, ee_pose_L/R (xyz+rpy), gripper_L/R, lower_body, language
  ▼
[F] 服务/合同层（E15）
  ├─ 4 路 RGB、rpy→rot6d、相对→绝对、pivot 语义、chunk/obs 堆叠、180s
  ▼
[A] 标定/典范化（P-01）
  ├─ 头立体基线/内参（UNICALIB GT）; 腕手眼; 4 视角统一坐标
  ▼
[L] MVS 多视角（P-15）
  ├─ L1 头立体深度/点云; L2 4 视角投影+z-buffer 可见性
  ├─ L3 跨视角 re-ID; L4 view-consensus（可选）; L5 3DGS 增广（v2）
  ▼
[B] 3D 场景图（P-02）──► [I] SIG 意图子目标图（P-12）
  │  OBB/点云/visibility/attributes/grasp_affordance      │
  ▼                                                        ▼
[C] VLA 基座（P-03）──────────────────────────────► [N] CEG 块治理（P-17）
  ├─ WLA-Base 3 路默认；可选右目；H=30                 ├─ N1 horizon; N2 边界; N3 best-of-K
  ├─ LingBot 备选（joint→EE 合同）                     ├─ N4 WMC（孵化）; N5 延迟预算
  ▼                                                        ▼
[H] VCR 验证-重试（P-08）◄── m1–m9 ──► [M] PCS 本体感受（P-16）
  ├─ m1 消失/未动; m4 重绑定; m8 跨视角; m9 接触/负载    ├─ M1 e_t 残差; M2 方向; M3 负载
  ▼                                                        ├─ M4 限位/速度/加速度; M5 jerk/热代理
[J] AGC 孔径（P-13）──► [K] CAS 动作屏蔽（P-14）──► 动作块（EE/joint + gripper + pivot）
  └─ 跨视角抓取确认 + 负载证据           └─ 立体 OBB + 执行可行性
```

**设计原则**
1. **单模型合规**：MVS/PCS/CEG 都是确定性几何/控制/采样后处理，不引入第二个策略网络；view-consensus 若启用，仍是同一权重、两套输入，按 F6a 的事前声明执行。
2. **零训练优先**：v0 全部在推理/服务层；只有 P-03 的底座微调与 P-15 v1 的可选右目 token 需要训练，且后者必须先过 E12。
3. **合同先于算法**：E15 不通过，不跑单任务通道；否则颜色/放置类失败无法归因。
4. **事件化**：MVS/PCS 输出不是「黑盒分数」，而是 `visibility`、`consistency`、`contact_residual`、`load_delta` 等可记录字段，VCR/SIG/CEG 共享。

## 2. 模块规格

### 2.1 模块 L：MVS（多视角立体与可见性）

| 子模块 | 输入 | 输出 | 算法/实现 | 成本 | 回退 |
|---|---|---|---|---|---|
| L1 头立体深度 | 校正后的 `head_stereo_left/right` + K/D/R/T | 米制深度图、置信图、base 系点云 | SGBM（CPU，10–30ms）或 RAFT-Stereo（GPU，20–40ms）；左右一致性 + 置信阈值 | 10–40ms @10Hz | 单目深度/检测框；腕近距 |
| L2 4 视角投影 | 点云/OBB + 检测/SAM2 mask + 标定 | 每实例每视角 `vis_{i,v}`、遮挡掩码 | 8 角点投影 + z-buffer；`vis=可见像素/投影像素×(1−occ)` | 5–10ms | 仅 head 左目 |
| L3 跨视角 re-ID | 每实例每视角 DINO/CLIP 特征 + 3D 位置 | 统一 instance_id、`consistency` | 余弦相似度 + 3D 距离门控 + Hungarian | 5–15ms | 位置/颜色门控 |
| L4 view-consensus（可选） | 左头 3 路 vs 左+右头 4 路两套观测 | 两套 chunk 候选 + 一致性分 | 同一策略两次前向；CEG 评分器选 | 2× VLA | 只用左头 |
| L5 3DGS 增广（v2） | 4 视角 + `state_torso`/`state_d435` 位姿 | 新视角/新背景图 | 3DGS/NeRF 离线渲染；只进 P-04 | 离线 GPU | 不启用 |

**关键约定**
- `vis` 是「该视角能看到该实例的概率/比例」，不是检测置信度；被手臂挡住时 `occ=1`，`vis` 下降，但**不触发 m1**，只触发「换视角/等待/用最后已知位姿」。
- 跨视角 re-ID 只在 3D 距离 <10cm 且特征相似 >τ 时合并；否则保留新 ID，避免把两个相似物体绑错。
- 透明/反光/细物体：L1 置信低 → L2 用检测框 + 单目/腕近距；不强行用错误深度。

### 2.2 模块 M：PCS（本体感受接触与执行可行性）

| 子模块 | 输入 | 输出 | 算法/实现 | 成本 | 回退 |
|---|---|---|---|---|---|
| M1 跟踪残差 | q_obs[t], q_cmd[t−1], 阶段 | `s_t`、`contact_flag` | `e_t=q_obs−q_cmd`；用阶段内自由空间回归/EMA 预测 `ê_t`；`r_t=e_t−ê_t`；`s=||r||_{Σ^{-1}}` | <0.5ms | 只用原始 e_t |
| M2 接触方向 | e_t、URDF J、关节刚度 K | 笛卡尔方向 `f_t` | `f∝J^{-T}K e`；归一化；只取方向不取绝对力 | <0.5ms | 不输出方向 |
| M3 抓取负载 | 提升阶段 s_t vs 自由空间基线 | `load_delta`、`grasp_ok` | `Δs=s_lift−s_free`；结合 AGC 孔径 + MVS 跨视角 | <0.2ms | 只用 AGC |
| M4 执行可行性 | chunk、URDF 限位/速度、统计加速度 | 裁剪后 chunk、`feasible` | 关节限位；臂 37/wrist 22 rad/s；加速度/jerk 阈值；逐 step clamp | <1ms/chunk | 只做限位 |
| M5 平滑/热代理 | chunk 二阶差分 | `jerk` 惩罚 | 无温度直读；用 jerk/速度做铜损/温升代理 | <0.1ms | 无 |

**关键约定**
- 评测端 PD 增益/重力补偿可能与采集端不同：**不用固定牛米阈值**，用任务内相对基线 + 阶段条件 + 滞回；m9 默认只记录，E13 通过后再参与重试。
- `e_t` 是「指令与实测的差」，不是力矩；方向只用于恢复宏（后退/侧移），不用于力控。
- M4 与 P-14 CAS 合并为统一 governor：先几何碰撞投影，再执行可行性裁剪；两者都零训练、<2ms。

### 2.3 模块 N：CEG（动作块集成治理）

| 子模块 | 输入 | 输出 | 算法/实现 | 成本 | 回退 |
|---|---|---|---|---|---|
| N1 horizon | 底座训练 H、E11 曲线 | 选定 H、执行步数 | 优先 H=30（WLA）/50（LingBot）；短块只在 E11 证明收益后启用 | 0 | 训练 H |
| N2 边界治理 | 上一块末指令、新块前 k 步 | 平滑后前 k 步 | minimum-jerk `α_s=6s^5−15s^4+10s^3`；k=3–5；接触段 k≤2 | <0.1ms | 直接切换 |
| N3 best-of-K | K 个 chunk、CAS/PCS/SIG/一致性 | 选中 chunk | `S=−λ_c Col−λ_f Feas−λ_j Jerk+λ_g Progress+λ_v ViewCons+λ_a Aperture`；K=2–4 | K×VLA | K=1 |
| N4 WMC（孵化） | 候选 chunk、未来动态区域预测 | 未来可行性分 | WLA/ER-Flow 未来区域 + 几何一致性；同一主干头 | 离线/额外前向 | 不启用 |
| N5 延迟闸门 | p50/p99 推理时延、块时长 | 是否降 K/降分辨率 | 总延迟 ≤1.3× 块时长；否则 K=1/缓存特征 | 监控 | 单样本 |

**关键约定**
- **不改变底座动作分布**：N2 只在块首做小幅混合，N3 只从模型自己的样本中选，不引入外部策略；F6a 风险最低。
- **评分器不是学习模型**：CAS/PCS/SIG/MVS 都是确定性规则/几何；避免「第二个模型」与评分器偏见。
- **H 不轻易改**：WLA 在 H=30 上训练，改成 8/15 可能掉分布；E11 只决定「执行多少步/多久重规划」，不先改训练 horizon。

### 2.4 既有模块的增量

| 模块 | 本轮增量 | 接口 |
|---|---|---|
| A 标定 P-01 | 头立体基线/内参自标定；腕手眼；4 视角统一坐标；UNICALIB GT | `calib.json`：K/D/R/T、T_base_cam、T_base_wrist |
| B 地图 P-02 | 实例加 `pointcloud`、`obb`、`visibility{v}`、`view_confidence`；z-buffer | `SceneGraph` |
| C VLA P-03 | WLA-Base 3 路默认；右目可选；EE 相对 chunk + 官方 compose；LingBot 备选 | `ActionChunk` |
| H VCR P-08 | m8 跨视角/遮挡；m9 接触/负载；m1 需全视角不可见；m4 用跨视角 re-ID；恢复宏加「反方向后退」 | `FailureEvent` |
| J AGC P-13 | 孔径 + 跨视角（物体在两指间）+ 负载三证据投票 | `GripperCommand` |
| K CAS P-14 | 立体 OBB/点云障碍；并入 M4 执行可行性；统一 governor | `SafeChunk` |
| F 服务 P-07 | E15 逐字段合同；p99；180s；`run_client` | `obs/action` 合同 |

## 3. 伪代码（SC2M-4 推理骨架）

```python
class SC2M4Policy:
    def __init__(self, vla, calib, urdf, cfg):
        self.vla = vla                      # WLA-Base 主；LingBot 备
        self.calib = calib                  # P-01: K/D/R/T, T_base_cam, T_base_wrist
        self.mvs = MVS(calib, cfg)          # P-15
        self.map = SceneMap(calib)          # P-02
        self.sig = SIG(cfg)                 # P-12
        self.vcr = VCR(cfg)                 # P-08: m1-m9
        self.pcs = PCS(urdf, cfg)           # P-16
        self.ceg = CEG(cfg)                 # P-17
        self.cas = CAS(urdf, cfg)           # P-14
        self.agc = AGC(cfg)                 # P-13
        self.prev_chunk = None
        self.phase = "reach"

    def reset(self):
        self.mvs.reset(); self.map.reset(); self.sig.reset(); self.vcr.reset()
        self.pcs.reset(); self.ceg.reset(); self.cas.reset(); self.agc.reset()
        self.prev_chunk = None; self.phase = "reach"

    def get_action(self, obs):
        # 1) 合同解析：4 路 RGB、rpy→rot6d、相对→绝对、pivot 语义（E15）
        frame = parse_contract(obs)
        # 2) MVS：立体深度、4 视角可见性、跨视角 re-ID
        geo = self.mvs.update(frame.images, frame.states, self.calib)
        # 3) 3D 地图 + 意图子目标
        scene = self.map.update(geo, frame.images)
        sig = self.sig.update(scene, frame.language, frame.states)
        # 4) 候选动作：默认左头 3 路；可选右目/多噪声；K 由延迟闸门决定
        candidates = []
        for mode in self.ceg.view_modes():          # ["left"] 或 ["left","right"]
            for k in range(self.ceg.k_for(mode)):
                candidates.append(self.vla.sample(frame, view_mode=mode, noise_k=k))
        # 5) CEG：评分、选块、边界混合
        chunk = self.ceg.select(candidates, scene, sig, self.pcs)
        # 6) 统一 governor：几何碰撞 -> 执行可行性 -> 孔径/抓取
        chunk = self.cas.filter(chunk, scene, frame.states)
        chunk = self.pcs.filter(chunk, frame.states, self.phase)
        chunk = self.agc.shape(chunk, scene, frame.states)
        chunk = self.ceg.blend(self.prev_chunk, chunk)
        # 7) 事件与重试（VCR 在服务层异步消费）
        self.vcr.observe(frame, chunk, scene, self.pcs.last_event)
        self.prev_chunk = chunk
        return pack_action(chunk)                   # EE/joint + gripper + pivot[7]
```

```python
# 离线标定/评测（只跑一次，产物进 cfg）
def mine_pcs(dataset, urdf):
    # e_t = q_obs[t] - q_cmd[t-1]; 按 reach/grasp/lift/transport/place 分阶段
    # 自由空间 ê_t: 阶段内 EMA/线性回归；r_t = e_t - ê_t
    # 自动标注：夹爪闭合 + 提升事件 -> load; 碰撞/堵转 -> contact
    return thresholds, phase_model, contact_auc

def calibrate_stereo(dataset, unicalib):
    # 用 UNICALIB 的 G1 标定作 GT；检查基线/校正误差
    # 输出 K/D/R/T + 左右一致性阈值
    return stereo_calib, depth_err

def eval_chunk_horizon(vla, heldout, H_list=(8, 15, 30, 50)):
    # 开环 rollout: action error vs step, boundary jerk, latency
    # 选 H：优先训练 horizon；短块需证明 >10% 误差收益
    return curve, recommended_H
```

## 4. 形式化要点与预算

### 定义 10（多视角可见性）
$$\mathrm{vis}_{i,v}=\mathrm{IoU}(\pi_v(\mathrm{OBB}_i),M_{i,v})\cdot(1-\mathrm{occ}_{i,v}),\qquad \mathrm{Vis}_i=1-\prod_v(1-\mathrm{vis}_{i,v}).$$
m1 仅在 $\mathrm{Vis}_i<\tau$ 且最后已知格在 head 视角为空时触发；否则更新地图/重绑定。

### 定义 11（本体感受接触残差）
$$e_t=q^{\mathrm{obs}}_t-q^{\mathrm{cmd}}_{t-1},\qquad r_t=e_t-\hat e_t(\text{free}),\qquad s_t=\|r_t\|_{\Sigma^{-1}}.$$
$s_t>\theta$ 且阶段 $\in\{\text{reach,lift,transport}\}$ → m9；$\hat f_t\propto J^{-T}K r_t$；$\Delta s=s_{\text{lift}}-s_{\text{free}}>\theta_g$ → 抓取负载确认。

### 定义 12（块集成治理）
$$S(a)=-\lambda_c\mathrm{Col}(a)-\lambda_f\mathrm{Feas}(a)-\lambda_j\mathrm{Jerk}(a)+\lambda_g\mathrm{Progress}(a)+\lambda_v\mathrm{ViewCons}(a)+\lambda_a\mathrm{Aperture}(a),$$
$$a'_s=(1-\alpha_s)a^{\mathrm{prev}}_{\mathrm{last}}+\alpha_s a_s,\quad \alpha_s=6s^5-15s^4+10s^3,\ s=0,\dots,k.$$

### 命题 7–9（决策用，不追求强理论）
- **P7 多视角覆盖**：独立失效下 $1-\prod_v p_v$；4 视角、单视角 $p=0.3$ → 0.9919。相关性会削弱，E12 实测。
- **P8 边界 jerk**：$k$ 步 minimum-jerk 把峰值 jerk 降到 $O(1/k^3)$、峰值速度降到 $O(1/k)$；$k=5$ 约 125× jerk 抑制，代价是首段滞后 $k\,dt$。
- **P9 best-of-K**：成功率 $q[1-(1-p)^K]$；$q=p$ 时反而低于单样本。仅在离线 top-1 显著优于单样本且延迟 <1.3× 块时长时启用。

### 延迟预算（目标；以实测为准）

| 环节 | p50 目标 | p99 目标 | 备注 |
|---|---|---|---|
| MVS L1 深度 | 15ms | 40ms | 10Hz；GPU/CPU 二选一 |
| MVS L2/L3 | 10ms | 20ms | 4 视角投影/re-ID |
| VLA 1 chunk | 80–150ms | 250ms | 6B、4 步；待实测 |
| CEG K=2 | 1.6–2× VLA | 2× | 缓存视觉特征 |
| CAS/PCS/AGC | <2ms | 4ms | CPU |
| 总（K=1） | <250ms | <500ms | 1s 块，≤50% 预算 |
| 总（K=2） | <450ms | <800ms | 仍 ≤1.3× 块时长 |

## 5. 实验矩阵（承前 E1–E10；新增 E11–E15）

| 实验 | 问题 | 设置 | 指标 | 决策门 |
|---|---|---|---|---|
| E1 | 无板自标定残差 | 32k 随机场景 + UNICALIB GT | 重投影/位姿误差 | 承前 |
| E2 | 2D 检测/分割 | 32k 闭集 + OOD | mAP/IoU/延迟 | 承前 |
| E3 | 3D 一致性增广 | 5 算子 × 3 任务 | 成功率/鲁棒性 | 承前 |
| E4 | 地图条件化 VLA | WLA-Base 3 路 vs +地图 | 成功率/进度 | 承前 |
| E5 | VCR 增益 | replay + A_int | 失败检出/重试增益 | 承前；增 m8/m9 |
| E6 | OCG | 多物体/部分遮挡 | 绑定准确率 | 承前 |
| E7 | 运营 dry-run | 1 任务 × 10 次 | 预算/p99/得分 | 承前 |
| E8 | CAS | 几何 replay | 碰撞率/误屏蔽/耗时 | <1ms/chunk；不伤成功率 |
| E9 | SIG | 多物体长程 | 子目标准确率 | 承前 |
| E10 | AGC | 小物体/薄物体 | 抓取成功/滑移 | 承前 |
| E-pivot | base/waist→pivot | 32k 对齐 | 残差/单任务 dry-run | 映射正确 |
| **E11** | H 与块边界 | WLA/LingBot, H∈{8,15,30,50} | 动作误差-步长、边界 jerk、延迟 | H=30 误差 <1.5× H=15 则保持；k=5 jerk 降 >30% 则启用 N2 |
| **E12** | 右目/立体是否值得 | 32k 4 路 + held-out | 深度误差、遮挡事件、m1 误报、m4 重绑定、view-consensus | 深度 <1cm 且覆盖 >80% → 用于 OBB；m1 误报降 >5pp → 启用可见性感知 |
| **E13** | e_t 能否做接触/负载 | 32k + 抓取/提升事件 | AUC、误报、检出延迟、AGC 增益 | AUC>0.8 且误报<10% → m9 参与重试；否则 log-only |
| **E14** | best-of-K 是否值得 | K=2/4, 离线 top-1 | 动作误差/成功率代理、q、延迟 | top-1 显著优于单样本且延迟 <1.3× → 启用 N3；否则 K=1 |
| **E15** | 合同是否全对 | 单元测试 + run_client | 零 ACTION REJECTED、颜色 sanity、p99 | 必过；否则不跑计分通道 |

**执行顺序（硬约束）**：E15 → E11 → E12 → E13 → E14；E15 不过不跑单任务通道；每个实验先单任务不计分通道，再 A/B。

## 6. 资源预算与两周排期（不含底座全量训练）

| 项 | GPU | 工程 | 说明 |
|---|---|---|---|
| E15 合同审计 | 0 | 0.5 周 | 4 处转换 + run_client |
| E11 horizon 回放 | 0.5 A100 天 | 0.5 周 | 离线 rollout |
| E12 MVS | 1–2 A100 天 | 0.5–1 周 | 深度/可见性/re-ID；含标注 |
| E13 PCS | 0.5 A100 天 | 0.5 周 | 统计 + 阈值；<1M 头可选 |
| E14 CEG | 1–2 A100 天 | 1 周 | K 候选 + 评分器 + 延迟 |
| 实机 A/B | 1 张 4090/A100 | 1 周 | 单任务 × 10 次 × 2 条件 |
| **合计** | ~4–6 A100 天 | ~3–4 人周 | 不含 WLA 32k 全参训练 |

**两周节奏**
- 第 1 周：E15（周一）→ E11（周二–周三）→ E12 深度/可见性（周四–周五）；周五出「右目是否值得」第一版结论。
- 第 2 周：E12 跨视角/re-ID（周一）→ E13（周二）→ E14（周三–周四）→ 单任务通道 A/B（周五）；按决策门启用/回退。

## 7. 创新点状态表（第 4 轮）

| 编号 | 名称 | 状态 | 本轮动作 |
|---|---|---|---|
| P-01 | 在线自标定/典范化 | 深化 | 立体基线 + 手眼；E12 |
| P-02 | 3D 语义地图 | 深化 | 点云/OBB/visibility；接口冻结 |
| P-03 | 地图条件化 VLA | 维持 | WLA-Base 3 路默认；右目可选；LingBot 备 |
| P-04 | 3D 一致增广 | 立项 | 5 算子；3DGS 为 v2 |
| P-05 | 数据飞轮 | 条件 | §2.3–§6 未核实，闸门维持 |
| P-07 | 服务/接口 | 升级 | E15 逐字段合同 |
| P-08 | VCR | 扩容 | m8/m9；可见性感知 m1 |
| P-09 | OCG | 深化 | 立体宽度 + 跨视角 re-ID |
| P-10 | 权重合并 | **归档** | 收益低；保留记录 |
| P-11 | 竞赛运营 | 维持 | E7 + 迭代日历 |
| P-12 | SIG | 微降 | 作为 CEG progress/ VCR 锚点 |
| P-13 | AGC | 深化 | 三证据抓取确认 |
| P-14 | CAS | 深化 | 立体 OBB + 执行可行性；统一 governor |
| **P-15** | **MVS** | **本轮立项 · 押注** | E12；零重训几何/验证 |
| **P-16** | **PCS** | **本轮立项** | E13；e_t 接触/负载 |
| **P-17** | **CEG** | **本轮立项** | E11/E14；v0 边界，v1 best-of-K |

## 8. 风险与回退（R-V118–R-V126）

| 风险 | 触发信号 | 缓解 | 回退 |
|---|---|---|---|
| R-V118 右目评测端未校正/非立体 | E12 深度误差大、左右一致性差 | P-01 在线自标定；只用左目+腕 | 右目只做验证，不做几何 |
| R-V119 透明/反光/细物体双目失败 | TestTube/Syringe/Glass 置信低 | 置信门控；检测框/腕近距 | 单目/检测框 |
| R-V120 e_t 被增益/重力淹没 | E13 AUC<0.7 | 相对基线、阶段条件、残差模型 | m9 只记录 |
| R-V121 best-of-K 评分器偏见 | E14 q 低/离线不如单样本 | 权重校准、保守回退 | K=1 |
| R-V122 view-consensus 过拟合 | 右目版本 A/B 更差 | 只在低置信时启用 | 只用左头 |
| R-V123 边界平滑引入滞后 | 接触任务成功率下降 | k≤3、接触段关闭 | 直接切换 |
| R-V124 公开工件误导画像 | F13 非榜单，可能非头部 | 只当架构代理，不追排名 | 以自己 A/B 为准 |
| R-V125 延迟/显存超预算 | p99 >1.3× 块时长 | K 上限、缓存特征、降分辨率 | K=1/短块 |
| R-V126 合规误判 | §2.3–§6 未核实 | P-05 闸门；训练侧外部数据不启用 | 仅单任务不计分通道 |

**总风险一句话**：三层都押「免费信号真的免费」；先用 E15/E11/E12/E13/E14 把假设变成数据，再决定是否工程化；任何一层不达标就局部回退，不影响 SC2M-3 已有收益。

## 9. 本轮最值得押注

**一句话**：押注 **P-15 MVS**——官方 WLA 训练/服务只消费 3 路，而赛题 API 与 32k 数据都提供第 4 路右目；用头立体米制深度 + 4 视角可见性 + 跨视角 re-ID（可选 view-consensus）把「遮挡误判/深度缺失/身份断裂」变成可测事件，零/低训练、直接命中位置/背景/人为干扰三条泛化轴，并同时为 P-02/P-08/P-14/P-17 提供几何底座。

**决策树**
1. E15 合同全过 → 进单任务通道；否则先修合同。
2. E12 深度误差 <1cm 且 m1 误报降 >5pp → P-15 主路径（MVS 接入地图/VCR）；否则 P-15 只做验证层。
3. E11 jerk 降 >30% → P-17 v0 默认启用；E14 的 q 足够高且延迟 <1.3× → 再启用 best-of-K。
4. E13 AUC>0.8 → P-16 m9 参与重试；否则 log-only。
5. 任何一步不达标：保留 SC2M-3，P-15/16/17 局部回退；不为了「故事完整」牺牲已验证收益。

## 10. 关键来源（完整列表见想法区）

1. UniBot 官网/规则：https://unibot.unitree.com ；https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （§2.3–§6 仍未获取，2026-12-05）
2. 提交接口 v2：https://github.com/unitreerobotics/unibot_submission （commit `edd0a1c9`，2026-08-21）
3. 官方 WLA：https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base （config：H=30、4 步、max_delay=10）
4. 标定/URDF：https://github.com/unitreerobotics/uni_calib ；https://github.com/unitreerobotics/unitree_ros
5. 数据集 4 路视频：https://huggingface.co/datasets/unitreerobotics/G1_Dex1_HangCup （lastModified 2026-10-14）
6. 公开工件：https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora ；https://huggingface.co/hjx1995/UnifoLM-WLA-1.0-Base-FT
7. G1 硬件：https://www.unitree.com/mobile/g1/ ；https://support.unitree.com/home/en/G1_developer/about_G1
8. 榜单/Runs：https://unibot.unitree.com/leaderboard.html ；https://unibot.unitree.com/runs.html （均 Coming Soon，2026-12-05）
<!-- ARTIFACT:END -->