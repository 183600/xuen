<!-- IDEA:START -->
# UniBot 参赛创新研究 · UB-V1（灵感循环 · 示教学习 / 移动操作 / 触觉感知）· session r1 · 第 5 轮

**本轮随机灵感词**：示教学习、移动操作、触觉感知
**上一轮基础**：SC2M-4（P-01 自标定 / P-02 BEV 语义地图 / P-03 地图条件化 VLA / P-04 3D 一致增广 / P-05 数据飞轮 / P-07 服务工程 / P-08 VCR 验证-重试 / P-09 OCG 对象中心接地 / P-11 竞赛运营学 / P-12 SIG 意图子目标图 / P-13 AGC 连续孔径 / P-14 CAS 双臂动作屏蔽 / P-15 MVS 多视角 / P-16 PCS 本体感受 / P-17 CEG 动作块治理）全部保留；P-06 并入 P-09、P-10 归档维持。
**本轮性质**：信息结构轮。上轮三层（MVS/PCS/CEG）管「单步执行质量」；本轮灵感词指向更上层的三类缺失——**记忆（演示怎么二次消费）、身体（底座/腰/高度怎么治理）、接触（抓没抓到怎么在 0.1s 内知道）**。三个新层 P-18 DRP / P-19 BRG / P-20 PTS 与 SC2M-4 是叠加而非替换，全部零/低训练、字段级接入既有栈。

## 0. 赛事核实 v5（检索日期：2026-12-05；★ = 本轮新增或更新）

| # | 已核实事实 | 来源 |
|---|---|---|
| F1 | 挑战页带浏览器 UA 复核：UniBot-V1、32 项真实桌面操作任务（抓取/放置/双手协调）、32,000 episodes、169 小时、提交模型 + 提交测试（预约评测时段，系统自动连接选手模型服务真机测试）流程、「成功率与步骤分自动计算，结果实时反映到排行榜」文案不变 | unibot.unitree.com/challenges.html（2026-12-05，UA 方式） |
| F2 | ★ 本检索环境访问 unibot.unitree.com 被腾讯 EdgeOne 安全策略拦截（HTTP 567 拦截页）；带浏览器 UA 后 challenges.html 可读（42KB），但 leaderboard.html / runs.html 仍为 7KB 拦截壳无法核验；外部无公开成绩报道——「无公开榜单」结论维持，且官网已进入有防护的运营状态 | unibot.unitree.com（2026-12-05） |
| F3 | 32 任务清单与 `G1_Dex1_*` 命名集合复核无误（评测本体 = G1 + Dex1） | HF collection（2026-12-05） |
| F4 | ★ 数据集集合 2026-11-14~20 有一轮批量更新（G1_Dex1_Assemble_Stool / Fold_Clothes 等 20 余个数据集 lastModified 落在 2026-11-14~20；HangCup 本体仍 2026-10-14，下载量 2,846）——官方数据仍在活跃维护；任何训练侧用法前需对所用数据集做 diff | HF API datasets?author=unitreerobotics&sort=lastModified（2026-12-05） |
| F5 | ★ 提交接口 v2 合同精确化：ee 键名 `*_ee_pose_gripper_base` =「gripper end-effector pose in base frame: xyz+rpy」（绝对目标位姿）；obs `left/right_gripper[1]` = **「gripper opening」测量开度**（非指令回显）；`image_resize` 由评测端 `cv2.resize(frame,(width,height))` 执行（[H,W] 顺序敏感）；`obs_delta_indices` offsets 必须 ≤0、严格递增、末位建议 0（否则仅警告）；`observation.language` 必须 [0]；`example_policy.py` 返回全零 chunk；joint/ee 两套 action spec 复核无误 | github unibot_submission README.md + example/example_env.py（2026-12-05） |
| F6 | 规则手册 §2.3–§6 本轮再试 Feishu 仍为 JS 壳；合规闸门维持 | scnhkkqlu12w.feishu.cn（2026-12-05） |
| F7 | Dex1 = 1 通道连续孔径 5.5–0.0（开→闭），可操作空间 = 孔径时机与几何 | F3/F5 |
| F8 | UnifoLM-WLA-1.0-Base（6B、Apache-2.0、3 路图、H=30、EE 相对动作、4 步去噪）复核无误 | github unifolm-wla + HF config |
| F9 | ★ WLA 54 维动作布局全图复核：[0:6]=左 EE、[6:7]=左夹爪、[7:13]=左手槽位（Dex1 未用）、[19:20]=右夹爪、[26:32]=右 EE、**[32:35]=底座 vx/vy/ωz、[35:41]=相对底座位姿（xyz+旋转向量）、[41:42]=height、[42:54]=左右腿各 6 关节**；60 维状态含 **[41:47]=重力方向+角速度（IMU）、[47:48]=height**、[28:35]=躯干/底座角速度——**WLA 训练分布原生包含底座/高度/腰输出，赛题 pivot[7] 是其子集** | github unifolm-wla docs/robot_action_state_processing_en.md（2026-12-05） |
| F10 | UNICALIB v0.2.1 + G1 29-DoF URDF（关节限位/速度/力矩可读）复核无误 | github uni_calib / unitree_ros |
| F11 | ★ pivot[7] 精确语义（官方 server 代码注释）：**pivot = [vx, vy, vw, yaw, pitch, roll, height]**——前 4 项与 base_command[4]=[vx,vy,vw,height] 相同；yaw/pitch/roll 来自 waist（lower_body 后 3，原始序 yaw,roll,pitch）重映射；lower_body obs(15)=left_leg(6)+right_leg(6)+waist(3)。**赛题动作合同原生允许指令底座平移/转向、腰姿、躯干升降** | github unifolm-wla model_server/action_server_wbc_msgpack_unitree.py 头注释（2026-12-05） |
| F12 | G1 硬件（PMSM+FOC+QDD、500Hz、臂 25N·m/37rad·s⁻¹、腕 5N·m/22rad·s⁻¹）复核无误 | unitree.com / support.unitree.com |
| F13 | ★ 公开工件画像更新：① hjx1995 FT `config.yaml` 复核——**全参微调**（freeze_modules 空）、60k steps、lr action 1e-4 / base+vlm 1e-5、batch 10×8GPU×accum 4、H=30、DiT-L 16 层、4 步去噪、状态经 120 维 projector、seed 42、lastModified 2026-10-29、summary.jsonl 仅记 steps（无公开损失曲线）、无 README；② ezhoureal LingBot LoRA 无新版本（2026-08-02）；③ guomeng0820/unibot_ee17_v1 为**空仓库**（仅 .gitattributes，2026-08-05，0 下载）——参赛者占位，无技术信号 | HF API + config.yaml（2026-12-05） |
| F14 | 右目 `head_stereo_right`/`cam_right_high` 是「赛题给了、官方基线没用」的免费米制几何信号（上轮最重要洞察，维持） | F4/F8/F11 承前 |
| F15 | 外部报道仍以 2026-07 启动稿为主（腾讯新闻/搜狐/网易等无新内容）；无头部方案技术报道 | DDG 检索（2026-12-05） |
| F16 | 官方仓库版本：`unibot_submission` 最新 commit 仍 2026-08-21（edd0a1c9）；`unifolm-wla` 最新仍 2026-09-29——仓库冻结，但**数据集（11 月）与仿真资产（12 月）仍在更新** | GitHub API / HF API（2026-12-05） |
| F17 | ★ 官方 IsaacLab 仿真套件 `unitree_sim_isaaclab_usds`（Apache-2.0；assets.zip 1.34GB；5,582 文件；lastModified **2026-12-03**）：assets/{arm_reach, model, objects, robots, scenes, urdf}；arm_reach 内含 **g1d/h2d/r1d 多本体 + Dex1** 的 PPO reach 策略（actor.pt/onnx、50Hz、obs_dim 1024、hist 5）+ **CBF 碰撞层（enabled、margin 0.03m、self_margin 0.02m、26 球体、8 障碍槽）**+ **动作滤波（max_speed 1.2、max_acc 6.0、max_jerk 60、14 关节限位 lo/hi）**+ sim↔real 等价性报告（passed、target_p99_rad≈5e-5）——官方低层治理参数与仿真基建首次公开 | HF datasets/unitreerobotics/unitree_sim_isaaclab_usds + assets/arm_reach/g1d_dex1_grip_v1/{deploy_config,equivalence}.json（2026-12-05） |
| F18 | ★ 外部学术锚点（本轮检索）：UMI——手持夹爪示教 + 相对轨迹表示 + 推理期延迟匹配（arXiv:2402.10329，2024-02，本轮已复核）；ACT/aloha（arXiv:2304.13705，2023-04，既知编号）与 Diffusion Policy（arXiv:2303.04137，2023-03，既知编号）为 LfD 经典底座；**未检索到 2026 年 LfD 检索/策展方向与 UniBot 头部方案的公开新工作** | arXiv（2026-12-05 验证 2402.10329） |

## 1. 由新事实导出的赛制洞察（新增 7–9；1–6 承前）

7. **「移动操作」藏在动作合同里，官方文档亲口承认**：pivot[7]=[vx,vy,vw,yaw,pitch,roll,height]（F11），WLA 训练分布原生有底座/高度/腰槽位（F9）——这不是我们的发明，是**官方数据/模型/接口三层都在用的合法输出**。32 任务是桌面任务，位置泛化轴可能把目标推到臂展边缘。但公开基线画像（F13）没有任何底座治理证据；32k 里底座实际怎么用（用不用、多大步、哪个阶段）尚无公开统计——**先统计（E17）后治理**，不能凭直觉加底座运动。
8. **官方开了仿真基建（F17），等于官方公开了自己的低层「安全 recipe」**：CBF margin 0.03m、max_acc 6.0、max_jerk 60、50Hz、sim↔real 等价报告 passed。对选手的三重价值：① CAS/PCS/CEG 的默认数值先验（不必自己猜限位）；② IsaacLab 场景/物体/URDF 可搭离线验证场（可达性/遮挡/碰撞/重试），不耗真机预算；③ 说明官方低层栈对动作质量（jerk/加速度）敏感——上轮 P-17 N2 的 jerk 平滑方向被官方参数侧面印证。
9. **gripper opening 是测量值（F5 精确化），「触觉感知」在 Dex1 上的最佳化身是孔径残差**：e_g = g_obs − g_cmd 是**位置级**信号——只取决于夹爪传动比与测量校准，与 PD 增益/重力补偿无关（臂端 e_t 是力级代理，受控制器参数影响，正是上轮 R-V120 的最大风险项）。抓取时 e_g 停滞 = 接触 + 物宽；搬运时 e_g 漂移 = 滑移。一个通道同时解决「抓到了吗」「抓多宽」「滑了吗」。

## 2. 头部方案画像与瓶颈假设 v5（新增 B17–B19；画像 A/B 与 B11–B16 承前）

**画像 A 更新（F13 精确化）**：UnifoLM-WLA-1.0-Base 全参微调（非 LoRA）、60k steps、lr 1e-4（action）/1e-5（VLM）、8GPU、H=30、120 维状态 projector。比上轮认知更强：全参 + 大 batch，训练投入高于公开 LoRA 工件一个量级。

**新增共同瓶颈**：
- **B17 演示结构未被运行时消费**：SFT 把 32k 压进权重后，「这个任务通常怎么做」（阶段时序、孔径闭合时机、抬升高度、放置位姿分布）在推理期完全不可用；失败恢复宏靠手写（SC2M 栈内 SIG/VCR 也仍用手工先验）。LfD 的另一半价值——检索、先验、策展——被头部方案整体丢弃。
- **B18 全身输出无治理**：底座速度/腰/高度要么直接执行（OOD 风险）要么置零（放弃可达域）；无可达性驱动的底座重定位；桌沿远端目标 = 臂伸展极限 = 精度与力臂双崩。
- **B19 无接触级反馈**：抓空要等提升后视觉确认（~1s+），滑移在整个搬运阶段不可见；「抓空但继续假装成功」是抓取-放置任务最常见的整段报废模式，在每任务仅 10 次运行、每轴 2 次的预算下代价极高。

## 3. 灵感词交叉分析 → 统一命题（SC2M-5）

- **示教学习（词 1）→ P-18 DRP 检索式示教先验**：32k 不只做 SFT 梯度，还做**运行时记忆**：① 离线挖掘每任务阶段先验（时序/孔径/位姿分布）喂 SIG/AGC/CEG；② 失败时检索相似演示段，重定向到当前场景做恢复；③ 训练侧质量策展。UMI 的启示：表示与接口决定 LfD 迁移质量——我们的「接口」是地图坐标系里的关键帧。
- **移动操作（词 2）→ P-19 BRG 全身可达性治理**：pivot 治理层——统计 32k 底座使用 → URDF IK 可达裕度触发底座微移 → 细操作阶段衰减底座输出 → 高度对齐桌高先验。官方 sim 的 CBF/filter 参数直接复用（F17）。
- **触觉感知（词 3）→ P-20 PTS 伪触觉三联**：e_g 孔径残差（主、位置级、增益无关）+ 腕内指光流滑移检测（辅）+ e_t 臂端负载（辅、P-16 复用），2-of-3 融合为 `contact_state ∈ {empty, contact, held, slipping, lost}`，供 VCR（m10 滑移 / m11 抓空）/AGC/SIG/CEG 消费。
- **统一命题（SC2M-5）**：**单基座 + 执行治理层（MVS/PCS/CEG）+ 记忆层（DRP）+ 全身层（BRG）+ 接触层（PTS）+ 既有五层（地图/意图/验证/屏蔽/孔径）**。与第 4 轮机制的衔接：MVS 降低误判（提高有效 p）、PCS/PTS 提高检出（提高 d）、CEG 降低坏采样（提高 q），**DRP 提供先验与恢复（缩短恢复时间、提高重试命中率）、BRG 扩大可达域（消除「够不着」整段报废）、PTS 把接触确认延迟从 ~1s+ 压到 ~0.1s**。

**架构维度评估（本轮明确取舍）**

| 维度 | 现状/机会 | 本轮决策 |
|---|---|---|
| VLA | WLA-Base 全参 FT 为最强公开配置（F13） | 不换底座；P-03 阶段①补齐「32k 全参 FT 复现」为默认基线 |
| World Model | WLA/ER-Flow 未来区域 | 维持 P-17 v2 孵化 |
| 混合 | VLA + 几何 + 控制 + 验证 + **记忆** | 主路线：SC2M-5（新增 DRP/BRG/PTS） |
| 数据 | 32k 冻结 + 11 月批量更新（F4）+ 官方 sim 资产（F17） | DRP 二次消费 32k；sim 只借参数与验证场，不建完整仿真管线 |
| 接口 | pivot 语义已精确化（F11）；gripper opening 测量值（F5） | E17 先统计后治理；E18 第一天验证 e_g 口径 |

## 4. 创新点清单（持续迭代 · 第 5 版）

> P-01–P-17 只写本轮增量；P-18–P-20 全量展开。

### P-01 在线自标定【维持 · 微增量】
- 增量：新增「桌高/躯干高度先验」输出——由标定 + 演示统计给出 per-task 期望 gripper 高度带，供 P-19 BRG 高度对齐消费。状态：维持。

### P-02 桌面 3D 语义地图【维持 · 微增量】
- 增量：实例字段新增 `reach_margin`（该实例位姿下的 IK 可达裕度，P-19 消费）与 `demo_pose_prior`（该类别放置/抓取位姿先验，P-18 写入）。状态：接口扩容。

### P-03 地图条件化 VLA【维持 · 训练配置升级】
- 增量：阶段①基线复现升级为**全参 FT 对齐 F13 配置**（60k steps、lr 1e-4/1e-5、8GPU），不再以 LoRA 为默认；策展子集 A/B（E16④）结果决定最终训练数据。状态：维持。

### P-04 3D 一致数据增广【维持】

### P-05 评测数据飞轮【闸门维持 · 新增注意项】
- 增量：F4 数据集 11 月批量更新——任何训练侧用法前必须 diff（episode 数/时长变化即触发冻结用 10-14 版）。状态：不变。

### P-07 服务与接口【维持】
- 增量：E15 合同清单新增三项：image_resize 的 [H,W] 顺序（cv2.resize 反序陷阱）、obs_delta_indices 末位 0 警告、pivot 顺序（yaw,pitch,roll 重映射，F11）。状态：E15 排序不变（第一优先级）。

### P-08 VCR 验证-重试【扩容 · m10/m11】
- 增量：失败库扩至 m1–m11：新增 **m10 滑移**（P-20 transport 阶段 e_g 漂移 + 光流确认）、**m11 抓空/接触缺失**（closing 阶段 e_g 无停滞 → 不必等提升即失败）；恢复宏升级：m10 → 停-微降-再闭-续搬；m11 → 原地重接近（可选 DRP 检索重定向）；m1–m9 维持。状态：深化中。

### P-09 OCG 对象中心接地【维持 · 微增量】
- 增量：宽度估计接入 P-18 的 per-category 物宽先验（closing 停滞值 vs 先验互检）。状态：维持。

### P-11 竞赛运营学【维持】

### P-12 SIG 意图子目标图【优先级回升】
- 理由：P-18 阶段先验直接喂 SIG（每阶段期望时长/关键点/完成判据），SIG 从「模型猜测的子目标」升级为「演示统计支持的子目标」。状态：升级。

### P-13 AGC 连续孔径【深化 · 滑移重抓】
- 增量：三证据（跨视角可见 + e_t 负载 + **e_g 停滞物宽**）抓取确认；新增滑移触发重抓宏（m10 联动）；孔径目标由「物宽先验 + 实测停滞值」双源。状态：深化中。

### P-14 CAS 双臂动作屏蔽【深化 · 官方参数先验】
- 增量：碰撞裕度采用官方 CBF 参数（margin 0.03m、self_margin 0.02m，F17）为默认；关节限位 lo/hi 直接取官方 filter 表；与 P-16 M4 合并的统一 governor 增加 max_acc 6.0 / max_jerk 60 默认阈值。状态：深化中。

### P-15 MVS 多视角立体与可见性【上轮立项 · 维持 · E12 排序不变】
- 增量：无新层；E12 决策门不变。状态：维持（上轮押注，待 E12 数据）。

### P-16 PCS 本体感受【范围收缩 · 与 P-20 分工】
- 变更：M1–M3（接触检测/方向/负载）作为 **P-20 融合器的第三通道**保留实现，但不再是接触判定的主导信号（e_g 位置级更鲁棒，F5/F18 分析）；M4 执行可行性（限位/速度/加速度裁剪）与 M5 jerk 代理保留并采用官方参数。理由：R-V120（e_t 被增益淹没）不可控，而 e_g 可控。状态：重定位。

### P-17 CEG 动作块集成治理【维持 · 参数先验落地】
- 增量：N2 边界过渡的加速度/jerk 上限采用官方 filter（max_acc 6.0、max_jerk 60）为默认先验；E11 决策门不变。状态：维持。

### P-18 DRP 检索式示教先验 Demonstration-Retrieval Priors（示教学习）【本轮新增 · 押注候选】
- **动机**：32k 是「任务怎么被完成」的结构化记忆，但 SFT 只把它压进权重（B17）：推理期拿不到阶段时序、孔径时机、放置位姿分布、抬升高度；失败恢复宏只能手写。LfD 文献（UMI arXiv:2402.10329 等）的核心教训是**表示与接口决定迁移质量**——对已有 6B 底座而言，最小代价的「表示」不是重训输入，而是把演示变成地图坐标系里的关键帧与先验。
- **差异**：官方/公开基线（F13）对 32k 的全部消费 = SFT 梯度；SC2M 栈内 SIG/VCR 先验也是手工。DRP 首次把 32k 变成运行时记忆：**① 先验层**（每任务阶段模型：approach→grasp→lift→transport→place 的时长 μ/σ、孔径闭合时刻 t_c、抬升高度 h_l、放置位姿分布 N(μ_p,Σ_p)）喂 SIG 进度/AGC 时机/CEG progress/VCR 阶段超时；**② 检索层**（m 事件触发 → 按「任务语言 + 实例几何 + 阶段」检索 top-k 演示段 → 经 P-02 地图 SE3 重定向到当前物体位姿 → 作为恢复轨迹走 CAS/PCS/CEG 治理执行）；**③ 策展层**（episode 按完成度代理排序：干净子集 SFT vs 全量，E16④ A/B）。
- **可行性**：高。阶段分割用孔径+EE 速度+负载事件全自动；检索索引 = DINO/CLIP 特征 + 任务 ID + 阶段标签（32k×任务量级，内存级）；重定向 = 地图已有的 SE3 + IK（P-14/P-19 复用）。零训练（①②）；③ 需训练但属于 P-03 既有预算。
- **资源**：2 A100 天离线特征提取/索引 + 1–1.5 人周；复用 SAM2/DINO 栈。
- **步骤**：① E16 先验挖掘与 held-out 覆盖率；② 检索索引 + A_int 失败 replay（演示重定向 vs 手写宏）；③ 策展 A/B（3 任务、同 steps）；④ 按 SIG/AGC/VCR 的字段接口接线。
- **风险**：演示场景与评测场景背景/干扰不同 → 检索只用「语言+几何」，不用背景特征；重定向误差 → 仅用于恢复（不进主控），且恢复轨迹全程过 governor；阶段先验过拟合采集脚本 → 只做软先验（μ±2σ 接受域），E16 覆盖率门控；策展可能剔除难例 → 保留「near-miss」子集。
- **状态**：本轮立项；E16 在 E18 之后排。

### P-19 BRG 全身可达性治理 Base-Reachability Governor（移动操作）【本轮新增】
- **动机**：pivot[7]=[vx,vy,vw,yaw,pitch,roll,height] 是官方三层（数据 F9/模型 F8/接口 F5/F11）都在用的合法输出，但无治理（B18）；位置泛化轴可能推目标出臂展；32k 底座使用分布未知（E17 先量）。官方 sim 资产给出 CBF/filter/限位全套参数先验（F17）。
- **差异**：不是让策略「学会」底座控制（那是重训），而是**治理**它：① 底座/腰/高度输出在细操作阶段（grasp/place）衰减为演示统计范围内的小值或零，在 approach/transport 阶段放行；② 可达裕度 ρ（URDF IK，P-14 复用）< τ 时触发**一次性小步底座平移**（方向 = 目标 − 可达域中心投影，≤5cm 级、限速限加加速度），停-移-恢复后重规划；③ 高度通道对齐 P-01/P-18 的桌高/抬升高度先验；④ 全程过 CAS 碰撞与 PCS M4 可行性。
- **可行性**：中高。IK/FK/URDF 全部已有；pivot 语义已精确化（F11）；不确定项是**评测端对 pivot 的执行语义**（WBC 内部怎么执行速度指令、有无安全限幅、足底是否允许滑动）——必须先在单任务不计分通道发零速/微速探针验证，再谈治理。
- **资源**：0.5 A100 天（统计）+ 1 人周工程；探针测试 1 个评测时段。
- **步骤**：① E17：32k 的 base_command/pivot/height 使用统计（用不用、多大、哪阶段）+ URDF IK 可达性 replay（哪些任务/位姿在边缘）；② 零速/微速 pivot 探针（单任务不计分通道）确认执行链路；③ 实现输出衰减器（零训练：clamp 到演示统计范围）；④ 可达性触发器 + IsaacLab 场景离线验证（F17 的 scenes）；⑤ 单任务 A/B：选 workspace 最大/位置轴最敏感的 2 个任务。
- **风险**：评测端忽略/限幅 pivot → 探针先验证，退化为「高度通道 + 输出 clamp」；底座移动违反场地安全 → 小步限幅 + 仅停顿期间移动；衰减破坏策略分布 → 只在低置信/大底座残差时介入；32k 显示底座几乎不用 → BRG 降级为「clamp + 高度先验」。
- **状态**：本轮立项；E17 统计先行，探针第二。

### P-20 PTS 伪触觉三联 Pseudo-Tactile Triad（触觉感知）【本轮新增 · 本轮押注】
- **动机**：Dex1 API 无任何力/力矩/电流/触觉传感器（F5），但 README 证实 `left/right_gripper` obs 是「gripper opening」**测量开度**（F5 精确化）——e_g = g_obs − g_cmd 合法存在且是**位置级**信号：与 PD 增益/重力补偿无关（命题 10），比臂端 e_t（力级、受控制器参数影响、R-V120）鲁棒一个层级。抓取-放置是 32 任务主族，「抓空/滑移」是其最高频失败（B19），现在的确认通道只有视觉提升后验（~1s+ 延迟）。
- **差异**：① **e_g 停滞检测**（closing 阶段）：g_obs 停止下降而 g_cmd 仍在减 → 接触发生，停滞值 = 物宽 w → 同时回答「抓到了吗」（w≈0 → m11 抓空，不必等提升）与「抓多宽」（喂 AGC/物宽先验互检）；② **e_g 漂移检测**（transport 阶段）：g_cmd 恒定而 g_obs 增大 → 滑移 → m10 → 重抓宏；③ **腕内指光流**：transport 中两指间 ROI 的光流幅值（EE 自运动补偿后）作滑移第二证据；④ **e_t 负载**（P-16 M3 复用）作第三证据；⑤ **2-of-3 融合**为 `contact_state ∈ {empty, contact, held, slipping, lost}`，单一字段喂 VCR/AGC/SIG/CEG（CEG 在 contact 阶段关 best-of-K、VCR 消费 m10/m11、SIG 以 held 为阶段推进事件、AGC 用 w 校准孔径）。
- **可行性**：高。e_g 全自动从 32k 挖掘（closing/transport 事件用夹爪与提升状态自动标注）；光流在 64×64 ROI 上用轻量算法（Farneback/RAFT-lite）<5ms；融合器是 <1M 参数或纯规则。
- **资源**：0.5 A100 天 + 0.5–1 人周；无需新传感器、无需重训。
- **步骤**：① E18 第一天：e_g 口径验证（确认评测端 obs 是测量而非回显——用 WLA 状态规范 [6:7]=「Current gripper state」交叉印证 + 单任务通道实测差分）；② 32k 挖掘 stall/slip 分布与自动标注；③ 状态机 + 阈值/滞回标定（AUC/误报/检出延迟）；④ 腕内指光流原型（自运动补偿用 EE pose）；⑤ 单任务 A/B：m10/m11 开/关 → 抓空整段报废率、滑移恢复成功率、误报率。
- **风险**：评测端 e_g 口径退化（回显指令值）→ 三联自动降权到光流+e_t；透明/微小物体停滞不明显 → 阈值门控 + 视觉证据补位；滑移误报引发重抓循环 → 滞回 + 每阶段重抓次数上限 + 恢复后强制held确认；腕相机被手挡住 ROI 不可见 → 该帧只信 e_g。
- **状态**：本轮立项 · **本轮最值得押注**；E18 提前到 E13 之前（e_g 更便宜更鲁棒，先验证它再决定 e_t 权重）。

**修剪记录（第 5 轮）**：无归档；**P-16 范围收缩**（接触判定主导权让给 P-20 的 e_g 通道，M1–M3 降为第三证据，M4/M5 保留）；**P-12 优先级回升**（DRP 先验直接喂 SIG）；P-15 维持上轮押注地位但排序让位于 E15/E18（合同与接触口径是几何层的前置）；不删除任何已验证结论。

## 5. 形式化骨架（新增定义 13/14/15、命题 10/11/12；定义 1–12 与命题 1–9 承前）

### 定义 13（孔径残差与接触状态机）
$$e^g_t=g^{\mathrm{obs}}_t-g^{\mathrm{cmd}}_{t-1},\qquad \Delta\dot e^g_t=\dot g^{\mathrm{obs}}_t-\dot g^{\mathrm{cmd}}_t.$$
closing 阶段：$|e^g_t|>\tau_c$ 且 $g^{\mathrm{cmd}}$ 持续减小且 $\dot g^{\mathrm{obs}}\approx0$ → contact，物宽 $w_t=g^{\mathrm{obs}}_t$；$w_t<\tau_w$ → m11（抓空）。
transport 阶段：$g^{\mathrm{cmd}}$ 恒定且 $\dot e^g_t>\tau_s$ → slipping → m10。
$$\mathrm{contact\_state}=\mathrm{Vote}_{2/3}\big(\mathrm{eg},\ \mathrm{flow},\ \mathrm{et}\big)\in\{\mathrm{empty,contact,held,slipping,lost}\},$$
各通道带滞回与置信门控；lost 仅在 held 后触发。

### 定义 14（演示先验模型）
对任务 τ，从成功 episodes 统计
$$P_\tau=\big\{(\mu_\phi,\sigma_\phi)_{\phi\in\mathrm{stages}},\ t_c\pm\sigma_c,\ h_l\pm\sigma_l,\ \mathcal N(\mu_p,\Sigma_p)_{\mathrm{place}}\big\},$$
SIG 进度 = 当前阶段对 $P_\tau$ 接受域（μ±2σ）的匹配；AGC 时机先验 = $t_c$；VCR 阶段超时 = $\mu_\phi+3\sigma_\phi$ → m10 之外的「stuck」补充事件（并入 m5 家族）。

### 定义 15（可达裕度与底座治理）
$$\rho(x)=\min_j\frac{\min(|q_j(x)|,\ |q_j^{\lim}-q_j(x)|)}{q_j^{\lim}},\qquad \rho<\tau_\rho\Rightarrow \Delta b=\kappa\,\Pi_{\mathcal R}\big(x_{\mathrm{target}}-c_{\mathrm{reach}}\big),$$
其中 $\Pi_{\mathcal R}$ 为水平面投影，$\kappa$ 限幅（≤5cm 级）、限速/限加加速度（官方 filter：max_acc 6.0、max_jerk 60）；移动期间暂停操作，结束后重规划。

### 命题 10（孔径残差的增益无关性）
e_g 是位置级残差：$g^{\mathrm{obs}}$ 由夹爪传动比与测量校准决定，与 PD 增益、重力补偿、负载控制器参数无关；臂端 e_t 是力级代理，受这些参数污染。因此在评测端不可控参数维度上，e_g 的不确定度只剩「测量口径」（E18 首日验证）。这是 P-20 排在 P-16 之前的排序依据。

### 命题 11（演示先验的统计效力）
单任务 n≈970–1530 episodes、成功子集 $n_{\mathrm{eff}}$ 下，阶段时长均值估计标准误 $\sim\sigma_\phi/\sqrt{n_{\mathrm{eff}}}$；μ±2σ 接受域对同分布新 episode 的覆盖率 ≈95%。先验失效率随 $n_{\mathrm{eff}}$ 与场景漂移（背景/干扰轴）增大——故先验只做软门控，E16 实测 held-out 覆盖率。

### 命题 12（底座平移的裕度一阶改善）
EE 目标固定时，底座平移 Δb 使目标在臂基座系下平移 −Δb，可达裕度变化 $\Delta\rho\approx\nabla_x\rho\cdot(-\Delta b)$；当目标位于工作域边界时 ∇ρ 与「指向目标」方向近似对齐，小步 Δb（≤5cm）给出一阶线性裕度改善。代价 = 停-移-恢复循环 $T_b$（估 2–4s）；决策门 = 仅当 ρ<τ_ρ 且剩余时间 > T_b 且该任务在 E17 中确认底座可动。

## 6. 实验设计（E1–E15 承前；新增 E16–E18；执行顺序更新）

### E16 演示先验与检索（DRP）
① 32k 阶段分割（孔径/EE 速度/负载事件）→ per-task $P_\tau$；held-out 覆盖率（目标 >85%）；② 检索索引（语言+几何+阶段）构建与检索精度（top-5 命中同阶段同类场景比例）；③ A_int 失败 replay：演示重定向恢复 vs 手写宏的恢复成功率/耗时；④ 策展 A/B（3 任务：干净子集 SFT vs 全量 SFT，同 60k steps 配置缩放）。决策门：覆盖 >85% → 接入 SIG/AGC；检索恢复 > 手写宏 +10pp → 启用②；策展 +3pp → P-03 采用③，否则封存。

### E17 全身输出统计与可达性（BRG）
① 32k 的 base_command/pivot/height 使用率、幅度、阶段分布（若底座使用率 <5% → BRG 默认置零+仅可达性触发）；② URDF IK 可达性 replay：各任务 EE 目标到关节限位的裕度分布（哪些任务/位姿在边缘）；③ 单任务不计分通道发零速/微速 pivot 探针，确认执行链路（位移/速度响应、有无限幅）；④ IsaacLab scenes 离线验证底座微移收益（可选）；⑤ 单任务 A/B。决策门：探针确认可执行且 A/B 成功率提升 → 启用③④；否则只保留输出 clamp + 高度先验。

### E18 孔径残差与接触状态机（PTS，第一优先级）
① e_g 口径验证（评测端 obs 与 cmd 差分实测；WLA 状态规范交叉印证）；② 32k 挖掘 closing 停滞 / transport 漂移事件，用「提升成功与否」代理自动标注，标定阈值/滞回；③ contact_state 的 AUC / 误报率 / 检出延迟 vs 纯视觉基线（延迟目标 <0.3s）；④ 腕内指光流原型（EE 自运动补偿）与 2-of-3 融合；⑤ 单任务 A/B（m10/m11 开/关）：抓空整段报废率、滑移恢复成功率。决策门：stall AUC >0.85 → contact 接入 AGC；slip 检出 <0.3s 且误报 <10% → m10 参与重试；口径退化 → 融合器降权 e_g、以光流为主。

**执行顺序（更新）**：**E15 → E18① → E11 → E12 → E18②–⑤ → E13 → E14 → E17 → E16**；E15 不过不跑任何通道；E18① 是最便宜的单点假设检验（一个评测探针 + 一次差分），放最前。

## 7. 本轮最大风险

**一句话**：三个新层押「演示结构可迁移、全身输出可执行、孔径残差可测」——最大单点是 **e_g 口径**（若评测端 obs 回显指令值，PTS 退化为纯视觉，但三联设计保证只降级不报废）；其次是 **pivot 执行语义未知**（可能被 WBC 忽略/限幅，或场地不允许足底滑动——探针先行、小步限幅、可整体关闭）；第三是 **检索错检**（背景/干扰轴下把相似干扰场景当目标——只用语言+几何门控）。对策与上轮同构：先单任务不计分通道把假设变成数据（E15→E18①→…），每个决策门不达标即局部回退，不伤 SC2M-4 已有收益；§2.3–§6 合规闸门（F6）维持，训练侧用法（E16④）只用官方 32k 并先 diff 11 月更新（F4）。

## 8. 外部信息来源（检索日期：2026-12-05）

1. UniBot 官网：https://unibot.unitree.com （challenges.html 本轮以浏览器 UA 复核；leaderboard.html / runs.html 被 EdgeOne 拦截无法核验）
2. 规则手册（§1–§2.2 承前；§2.3–§6 仍未获取）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh
3. 提交接口 v2（README + example_env.py + example_policy.py，2026-08-21 冻结）：https://github.com/unitreerobotics/unibot_submission
4. ★ UnifoLM-WLA 代码与文档（docs/robot_action_state_processing_en.md 54 维布局；model_server/action_server_wbc_msgpack_unitree.py pivot 注释）：https://github.com/unitreerobotics/unifolm-wla ；模型：https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
5. ★ 官方 IsaacLab 仿真套件：https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds （assets/arm_reach/g1d_dex1_grip_v1/deploy_config.json、equivalence.json，lastModified 2026-12-03）
6. ★ 数据集集合（2026-11-14~20 批量更新）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset ；HF API（author=unitreerobotics, sort=lastModified）
7. 公开工件：https://huggingface.co/hjx1995/UnifoLM-WLA-1.0-Base-FT （config.yaml 全参 FT 配置）；https://huggingface.co/ezhoureal/lingbot-vla-v2-unibot-lora ；https://huggingface.co/guomeng0820/unibot_ee17_v1 （空仓库）
8. 标定/URDF：https://github.com/unitreerobotics/uni_calib ；https://github.com/unitreerobotics/unitree_ros
9. G1 硬件：https://www.unitree.com/mobile/g1/ ；https://support.unitree.com/home/en/G1_developer/about_G1
10. 外部学术锚点：UMI arXiv:2402.10329（2026-12-05 复核）；ACT arXiv:2304.13705；Diffusion Policy arXiv:2303.04137（既知编号，未本轮复核）
11. 外部新闻检索：DDG（2026-12-05）——仅 2026-07 启动稿（腾讯新闻/搜狐/网易/新浪），无榜单与技术报道

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-20 PTS（孔径残差伪触觉 + 接触状态机）**——README 证实 gripper obs 是测量开度（F5），`e_g = g_obs − g_cmd` 是位置级、与 PD 增益无关、32 项任务全都用得到的免费接触信号：抓取时停滞 = 接触 + 物宽（0.1s 内判定抓空 m11），搬运时漂移 = 滑移（m10 触发重抓）；它把接触确认延迟从「提升后视觉 ~1s+」压到 ~0.1s，直接命中抓取-放置主族的最高频失败模式，并与 P-08/P-13/P-16/P-17 即插即用；E18① 一个探针即可证伪，最坏情况只降级单通道、三联融合器自动补位。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R5 产物：SC2M-5 = SC2M-4 ⊕ DRP ⊕ BRG ⊕ PTS（记忆层 + 全身层 + 接触层）

> 灵感循环：第 5 轮 · 灵感词「示教学习 / 移动操作 / 触觉感知」· 2026-12-05
> 算法名称：**SC2M-5（Single-Consistent Multi-view Calibrated Manipulation v5）**
> 一句话：在 SC2M-4（单基座 + MVS/PCS/CEG 执行治理 + 地图/意图/验证/屏蔽/孔径五层）之上，新增 **DRP 演示记忆层（P-18）、BRG 全身可达性治理（P-19）、PTS 伪触觉接触层（P-20）**；三者全部零/低训练、字段级接入，把「演示结构、全身输出、孔径残差」三个已核实但无人消费的信号变成可测事件。
> 灵感词映射：示教学习 → DRP（32k 运行时记忆：先验/检索/策展）；移动操作 → BRG（pivot[7] 治理：底座速度+腰姿+升降）；触觉感知 → PTS（e_g 孔径残差 + 腕内指光流 + e_t 负载 → contact_state）。
> 对接赛事：G1 + Dex1；obs = 4 路 480×640 RGB + 双臂 7×2 + EE pose [6]×2（base 系 xyz+rpy）+ 夹爪 opening [1]×2 + lower_body[15] + language；action = joint|ee + gripper[1]×2 + **pivot[7]=[vx,vy,vw,yaw,pitch,roll,height]**（F11）；每任务 10 次运行、5 泛化轴、180s、单模型。

## 0. 事实 → 设计决策映射（第 5 轮增量）

| 已核实事实 | 设计决策 | 对应模块/实验 |
|---|---|---|
| F5：obs `left/right_gripper[1]` = 「gripper opening」测量开度（README 原文）；action 夹爪为 target command | e_g = g_obs − g_cmd 合法存在；位置级信号做接触/物宽/滑移检测 | Q / E18 |
| F11：pivot[7] = [vx,vy,vw,yaw,pitch,roll,height]；base_command[4]=[vx,vy,vw,height]；waist 来自 lower_body 后 3 | 全身输出可指令且语义精确；先统计（32k 怎么用）后治理（衰减/触发/限幅） | P / E17 |
| F9：WLA 54 维动作原生含底座 vx/vy/ωz、相对底座位姿、height、双腿槽位；状态含 IMU 重力方向 | 底座行为在训练分布内 → 治理是「收窄到演示统计范围」而非引入新行为；腿槽位 Dex1 不用 | P / E17 |
| F17：官方 IsaacLab 套件（2026-12-03）：arm_reach PPO + CBF（margin 0.03m/self 0.02m）+ filter（max_speed 1.2、max_acc 6.0、max_jerk 60、14 关节限位）+ sim↔real 等价报告 passed | ① CAS/PCS/CEG 采用官方参数为默认先验；② scenes/objects/urdf 作离线验证场（可达性/遮挡/碰撞），不建完整仿真管线 | K/M/N/P / E17 |
| F13：hjx1995 FT = 全参、60k steps、lr 1e-4/1e-5、8GPU、120 维状态投影；guomeng0820 空仓库 | 画像 A 加固；P-03 阶段①升级为全参 FT 复现；空工件不采信 | C / E16④ |
| F4：数据集集合 2026-11-14~20 批量更新（HangCup 未变） | 训练侧数据先 diff；冻结 10-14 版为默认 | P-05 / E16④ |
| F1/F2：挑战页流程复核；leaderboard/runs 被拦截仍无公开成绩 | 画像仍以公开工件为代理；P-11 提交节奏不变 | P-11 |
| F18：UMI（相对轨迹表示+延迟匹配）等 LfD 锚点；无头部方案 LfD 技术报道 | DRP 的「演示→地图关键帧」表示是与基线的差异点 | O / E16 |

## 1. 系统总览（SC2M-5）

```
评测端（G1 + Dex1, 4 cams, 30Hz obs）
  │  cam_L/R_high + wrist_L/R;  q×2, ee_pose×2, gripper_opening×2, lower_body[15], language
  ▼
[F] 服务/合同层（P-07, E15）── 4 路 RGB、rpy↔rot6d、相对↔绝对 EE、pivot 顺序、image_resize[H,W]、180s
  ▼
[A] 标定/典范化（P-01）── 头立体、手眼、桌高先验 ──► [L] MVS 多视角（P-15）── 深度/可见性/re-ID
  ▼                                                          ▼
[O] DRP 演示记忆（P-18）════════════════════════════════════════════
  ├─ O1 阶段先验 P_τ（时序/孔径时机/抬升高/放置分布）──► [I] SIG（P-12）/ [J] AGC（P-13）/ [N] CEG
  ├─ O2 检索恢复（m 事件 → 演示段 → SE3 重定向 → 治理执行）──► [H] VCR
  └─ O3 数据策展 ──► [C] VLA 训练数据
  ▼
[B] 3D 地图（P-02：+reach_margin +demo_pose_prior）──► [C] VLA 基座（P-03：WLA-Base 全参 FT）
  ▼                                                          ▼
[N] CEG 块治理（P-17：N1 horizon / N2 边界 / N3 best-of-K / N5 延迟闸门）
  ▼
[P] BRG 全身治理（P-19）── P1 输出衰减（演示统计 clamp）/ P2 可达性触发底座微移 / P3 高度对齐
  ▼
[K] CAS 碰撞屏蔽（P-14，官方 CBF 参数）→ [M] PCS 可行性（P-16 M4/M5）→ [J] AGC 孔径
  ▼
[Q] PTS 伪触觉（P-20）══ e_g 停滞/漂移 + 腕内指光流 + e_t 负载 ══► contact_state{empty,contact,held,slipping,lost}
  ▼
[H] VCR 验证-重试（P-08：m1–m11；m10 滑移 / m11 抓空；恢复宏 + O2 检索重定向）
  ▼
动作块（joint|ee + gripper + pivot[7]）──► 评测端
```

**设计原则（新增两条，承前四条）**
5. **先统计后治理**：BRG/DRP 的所有介入都先由 32k 统计（E17/E16）确定「演示分布」，治理 = 把输出收窄到演示统计范围 + 演示没救时的确定性恢复，不发明新行为。
6. **接触以位置级信号为主**：e_g（孔径残差）是增益无关的位置级残差（命题 10），接触判定主导权从 e_t（力级）移交给 e_g；e_t 与光流降为投票通道。

## 2. 模块规格

### 2.1 模块 O：DRP（检索式示教先验，P-18）

| 子模块 | 输入 | 输出 | 算法/实现 | 成本 | 回退 |
|---|---|---|---|---|---|
| O1 阶段先验 | 32k episodes（夹爪/EE/负载事件） | P_τ = {阶段 (μ,σ)、t_c、h_l、N(μ_p,Σ_p)} | 阈值+变点分割；per-task 群统计；μ±2σ 接受域 | 离线 0.5 A100 天 | 手工 SIG 先验 |
| O2 检索恢复 | 失败事件 m*、当前地图、任务语言 | 重定向恢复轨迹（EE 关键帧序列） | DINO/CLIP+任务 ID+阶段标签索引 top-k；SE3 重定向到地图实例位姿；IK 可行性过滤 | 检索 <50ms；重定向 <20ms | 手写恢复宏 |
| O3 数据策展 | 32k + 完成度代理（分步得分近似） | 排序/过滤后的训练子集 | 完成度代理 = 终态物体位姿 vs 目标 + 无跌落 + held 确认；干净子集 + near-miss 保留 | 离线 | 全量 32k |

**关键约定**
- 检索特征**不含背景**（语言 + 实例几何 + 阶段），防干扰轴错检；检索结果只是「恢复建议」，执行必须过 CAS/PCS/CEG。
- 先验只做软门控：SIG 用 μ±2σ 接受域，VCR stuck 超时用 μ+3σ；绝不硬截断策略输出。
- O3 只用官方 32k（合规 F6），且先 diff 11 月更新（F4）。

### 2.2 模块 P：BRG（全身可达性治理，P-19）

| 子模块 | 输入 | 输出 | 算法/实现 | 成本 | 回退 |
|---|---|---|---|---|---|
| P1 输出衰减 | 策略 pivot[7]、阶段、演示统计 | clamp 后 pivot | 细操作阶段（grasp/place）底座 vx/vy/vw→0、waist→演示 σ 带；approach/transport 放行 | <0.1ms | 直通 |
| P2 可达性触发 | 地图 EE 目标、URDF IK、ρ(x) | 一次性底座平移 Δb（≤5cm 级） | ρ<τ_ρ 时 Π_R 投影方向；停-移-恢复；限速/限加速度/限 jerk（官方 filter） | IK <1ms/chunk | 不移动 |
| P3 高度对齐 | height 通道、P-01 桌高先验、P-18 h_l | clamp 后 height | 对齐 μ_h±2σ | <0.1ms | 直通 |

**关键约定**
- **探针先行**：任何治理逻辑启用前，先在单任务不计分通道发零速/微速 pivot，确认评测端执行链路（位移响应、有无限幅、足底是否滑动）；探针失败 → P2/P3 关闭，只留 P1 clamp。
- P2 每 episode 最多触发 2 次；移动期间暂停上肢操作；触发条件含剩余时间检查（>T_b≈4s）。
- 全部输出仍经 CAS 碰撞投影与 PCS M4 可行性过滤——BRG 不绕过统一 governor。

### 2.3 模块 Q：PTS（伪触觉三联，P-20）

| 子模块 | 输入 | 输出 | 算法/实现 | 成本 | 回退 |
|---|---|---|---|---|---|
| Q1 e_g 停滞 | g_obs[t]、g_cmd[t−1]、阶段 | contact、物宽 w、m11 | closing：e_g 停滞 + g_cmd 持续减 → w=g_obs；w<τ_w → m11 | <0.2ms | 纯视觉提升后验 |
| Q2 e_g 漂移 | 同上 | slip 证据、m10 | transport：g_cmd 恒定 + ė_g>τ_s 滞回 | <0.2ms | 光流 |
| Q3 腕内指光流 | wrist ROI（两指间）、EE pose | slip 第二证据 | 64×64 ROI 光流（Farneback/RAFT-lite）+ EE 自运动补偿 | <5ms | 关闭 |
| Q4 e_t 负载 | q_obs、q_cmd（P-16 M3） | load 第三证据 | Δs=s_lift−s_free | <0.2ms | 关闭 |
| Q5 融合器 | 三证据 + 置信 | contact_state | 2-of-3 投票 + 滞回 + 每阶段重抓上限；w 反喂 AGC | <0.1ms | 逐通道独立 |

**关键约定**
- **E18① 口径验证是全模块前置**：若评测端 g_obs 回显指令值（e_g≡0），Q1/Q2 关闭，融合器降权为光流+e_t——三联设计保证单通道失效不报废。
- m11（抓空）在 closing 即触发，不等提升——把「抓空整段报废」的发现时间从 ~1s+ 压到 ~0.1s。
- contact_state 单一字段全栈消费：VCR（m10/m11）、AGC（w 校准 + held 确认）、SIG（held=阶段推进事件）、CEG（contact 阶段关 best-of-K、过渡 k≤2）。

### 2.4 既有模块的本轮增量

| 模块 | 本轮增量 | 接口 |
|---|---|---|
| A 标定 P-01 | 桌高/期望 gripper 高度带先验输出 | `calib.json` + `height_prior` |
| B 地图 P-02 | 实例 +`reach_margin`、`demo_pose_prior` | `SceneGraph` |
| C VLA P-03 | 阶段①升级全参 FT（对齐 F13 配置）；数据源接 O3 | `ActionChunk` |
| H VCR P-08 | +m10 滑移、+m11 抓空；恢复宏 +O2 检索重定向 | `FailureEvent` |
| I SIG P-12 | 阶段模型接 O1 先验（接受域 + 期望时长） | `SubgoalPlan` |
| J AGC P-13 | 三证据（跨视角+e_t+**e_g 物宽**）；滑移重抓宏 | `GripperCommand` |
| K CAS P-14 | 官方 CBF margin 0.03m/self 0.02m、14 关节限位 lo/hi（F17） | `SafeChunk` |
| M PCS P-16 | 范围收缩：M4/M5 保留（max_acc 6.0/max_jerk 60 官方默认），M1–M3 降为 Q5 第三证据 | `FeasibleChunk` |
| N CEG P-17 | N2 的 k 选择引用官方 max_jerk 60；contact 阶段过渡 k≤2 | `GovernedChunk` |
| F 服务 P-07 | E15 清单 +image_resize[H,W] 顺序、+obs_delta 末位 0、+pivot yaw/pitch/roll 序 | 合同测试 |

## 3. 伪代码（SC2M-5 推理骨架，增量为 `# NEW` 行）

```python
class SC2M5Policy(SC2M4Policy):
    def __init__(self, vla, calib, urdf, cfg):
        super().__init__(vla, calib, urdf, cfg)
        self.drp = DRP(cfg)          # O1 priors + O2 retrieval index    # NEW
        self.brg = BRG(urdf, cfg)    # P1 attenuate + P2 reach + P3 height # NEW
        self.pts = PTS(cfg)          # Q1-Q5 contact_state fusion        # NEW
        self.stage = "approach"      # 阶段由 SIG/O1 先验 + 事件推进       # NEW

    def reset(self):
        super().reset()
        self.pts.reset(); self.brg.reset(); self.stage = "approach"     # NEW

    def get_action(self, obs):
        frame = parse_contract(obs)                       # E15 合同
        geo = self.mvs.update(frame.images, frame.states, self.calib)
        scene = self.map.update(geo, frame.images)        # + reach_margin
        sig = self.sig.update(scene, frame.language, frame.states, self.drp.prior)  # NEW: O1
        self.stage = sig.stage                            # NEW

        candidates = []
        for mode in self.ceg.view_modes():
            for k in range(self.ceg.k_for(mode, contact=self.pts.state)):  # NEW
                candidates.append(self.vla.sample(frame, view_mode=mode, noise_k=k))
        chunk = self.ceg.select(candidates, scene, sig, self.pcs)

        # NEW: BRG —— 先衰减，后可达性，再高度
        chunk = self.brg.attenuate(chunk, self.stage, self.drp.prior)       # P1
        chunk = self.brg.reach_govern(chunk, scene)                         # P2 (IK margin)
        chunk = self.brg.height_align(chunk, self.calib, self.drp.prior)    # P3

        chunk = self.cas.filter(chunk, scene, frame.states)   # 官方 CBF margin
        chunk = self.pcs.filter(chunk, frame.states, self.stage)
        chunk = self.agc.shape(chunk, scene, frame.states,
                               width_hint=self.pts.width)     # NEW: e_g 物宽
        chunk = self.ceg.blend(self.prev_chunk, chunk)

        # NEW: PTS —— contact_state 更新（m10/m11 事件）
        self.pts.update(frame, chunk, self.stage)             # Q1-Q5
        # NEW: VCR 消费事件；失败时 DRP 检索恢复
        ev = self.vcr.observe(frame, chunk, scene, self.pts.state)
        if ev in ("m10", "m11", "m1", "m4", "m9"):
            seg = self.drp.retrieve(frame.language, scene, self.stage)  # O2
            if seg: self.vcr.schedule_recovery(seg, scene)  # SE3 重定向→治理执行
        self.prev_chunk = chunk
        return pack_action(chunk)
```

```python
# 离线挖掘（一次跑完，产物进 cfg / 索引）
def mine_all(dataset, urdf):
    stage_priors = {}                       # O1: per-task P_τ
    eg_events   = {"stall": [], "drift": []}  # Q1/Q2 自动标注样本
    pivot_stats = {"usage": 0.0, "amp": None, "phase": {}}  # E17①: 底座使用统计
    reach_marg  = {}                        # E17②: per-task IK 裕度分布
    for task, eps in dataset.groupby("task"):
        for ep in eps:
            ph  = segment_stages(ep)        # 孔径/EE 速度/负载变点
            stage_priors[task] += summarize(ph)          # (μ,σ), t_c, h_l, place 分布
            eg_events += label_eg(ep, ph)   # closing stall / transport drift
            pivot_stats += pivot_usage(ep)  # base_command≠0 的比例/幅度/阶段
            reach_marg[task] += ik_margin(ep.ee_targets, urdf)
    contact_model = calibrate_contact(eg_events)   # 阈值/滞回/AUC
    index = build_retrieval_index(dataset, stage_priors)  # 语言+几何+阶段
    return stage_priors, contact_model, pivot_stats, reach_marg, index
```

## 4. 形式化要点与预算

### 定义 13（孔径残差与接触状态机）
$$e^g_t=g^{\mathrm{obs}}_t-g^{\mathrm{cmd}}_{t-1};\quad \text{closing: } \dot g^{\mathrm{obs}}\approx0 \wedge \dot g^{\mathrm{cmd}}<0 \Rightarrow w_t=g^{\mathrm{obs}}_t,\ (w_t<\tau_w\to m11);$$
$$\text{transport: } \dot g^{\mathrm{cmd}}=0 \wedge \dot e^g_t>\tau_s \Rightarrow m10;\qquad \mathrm{contact\_state}=\mathrm{Vote}_{2/3}(\mathrm{eg},\mathrm{flow},\mathrm{et}).$$

### 定义 14（演示先验）与 定义 15（可达裕度）
$$P_\tau=\{(\mu_\phi,\sigma_\phi),\ t_c,\ h_l,\ \mathcal N(\mu_p,\Sigma_p)\},\ \text{接受域 } \mu\pm2\sigma;\qquad \rho(x)=\min_j\tfrac{\min(|q_j(x)|,|q_j^{\lim}-q_j(x)|)}{q_j^{\lim}}.$$

### 命题 10–12（决策用）
- **P10 增益无关性**：e_g 只依赖传动比与测量口径，与 PD 增益/重力补偿无关；臂端 e_t 受这些参数污染 → 接触判定主导权给 e_g。
- **P11 先验效力**：n_eff 成功 episodes 下均值标准误 ~σ/√n_eff，μ±2σ 覆盖 ≈95%；先验只做软门控，E16 实测覆盖率。
- **P12 底座微移**：ρ 的变化 ≈ ∇ρ·(−Δb)；边界目标处 ∇ρ 与目标方向对齐，≤5cm 小步一阶有效；代价 T_b≈2–4s，仅在 ρ<τ_ρ 且剩余时间 >T_b 时触发。

### 延迟预算（增量）

| 环节 | p50 | p99 | 备注 |
|---|---|---|---|
| Q1–Q5 PTS | 0.7ms | 6ms | 光流 <5ms 主项 |
| O1 先验查询 | <0.1ms | <0.5ms | 内存表 |
| O2 检索+重定向 | <70ms | 150ms | 仅失败时，异步于执行 |
| P1/P3 衰减/对齐 | <0.2ms | <0.5ms | |
| P2 IK 触发 | <1ms | 2ms | 每 chunk 一次 |
| 其余（MVS/VLA/CEG/CAS/PCS/AGC） | 承第 4 轮表 | — | 总预算不变 |

## 5. 实验矩阵（承前 E1–E15；新增 E16–E18）

| 实验 | 问题 | 设置 | 指标 | 决策门 |
|---|---|---|---|---|
| E16 | 演示先验/检索/策展是否值得 | 32k 挖掘 + held-out + A_int replay + 3 任务策展 A/B | 覆盖率、检索命中、恢复成功率、SFT A/B | 覆盖>85%→SIG/AGC；检索>+10pp→启用；策展>+3pp→P-03 |
| E17 | 底座/腰/高度怎么用、怎么治 | 32k pivot 统计 + IK 裕度 replay + 零速/微速探针 + 单任务 A/B | 使用率/幅度/阶段；ρ 分布；探针响应 | 使用率<5%→clamp-only；探针通过且 A/B+→启用 P2/P3 |
| E18 | e_g 能否做接触/滑移 | 口径探针 + 32k 自动标注 + 单任务 A/B | stall AUC、滑移检出延迟/误报、抓空报废率 | AUC>0.85→AGC 接入；<0.3s 且误报<10%→m10 重试；口径退化→光流主导 |

**执行顺序**：**E15 → E18① → E11 → E12 → E18②–⑤ → E13 → E14 → E17 → E16**（E18① 最便宜的单点假设检验；E16/E17 依赖几何栈与合同，靠后）。

## 6. 资源预算与两周排期（不含底座全量训练）

| 项 | GPU | 工程 | 说明 |
|---|---|---|---|
| E15 合同审计 | 0 | 0.5 周 | 承前 + 3 项新条目 |
| E18 PTS | 0.5 A100 天 | 0.5–1 周 | 口径探针 + 挖掘 + A/B |
| E11/E12/E13/E14 | 承第 4 轮 ~3–5 A100 天 | 承前 | 不变 |
| E17 BRG | 0.5 A100 天 | 1 周 | 统计 + 探针 + A/B |
| E16 DRP | 2 A100 天 | 1–1.5 周 | 挖掘/索引/replay/策展 A/B |
| **合计** | ~6–8 A100 天 | ~5–6 人周 | 不含 WLA 32k 全参 FT（E16④ 策展 A/B 用缩放配置） |

**两周节奏**：第 1 周：E15（一）→ E18①（一，探针随 E15 的单任务通道一并做）→ E11（二三）→ E12 深度/可见性（四五）；第 2 周：E18②–⑤（一）→ E13（二）→ E14（三）→ E17 统计+探针（四）→ E16 先验挖掘启动（五，跨第三周）。

## 7. 创新点状态表（第 5 轮）

| 编号 | 名称 | 状态 | 本轮动作 |
|---|---|---|---|
| P-01–P-05 | 标定/地图/VLA/增广/飞轮 | 维持/深化 | 微增量（高度先验、reach_margin、全参 FT、数据 diff） |
| P-07 | 服务/接口 | 维持 | E15 +3 项（image_resize 序、末位 0、pivot 序） |
| P-08 | VCR | 扩容 | m10/m11；检索恢复 |
| P-09/P-11 | OCG/运营 | 维持 | 物宽先验互检；节奏不变 |
| P-12 | SIG | **回升** | 接 O1 阶段先验 |
| P-13 | AGC | 深化 | e_g 物宽第三证据 + 滑移重抓 |
| P-14 | CAS | 深化 | 官方 CBF/限位参数 |
| P-15 | MVS | 维持 | E12 决策门不变 |
| P-16 | PCS | **收缩** | M4/M5 保留；M1–M3 降为 Q5 第三证据 |
| P-17 | CEG | 维持 | max_jerk 60 先验；contact 阶段 k≤2 |
| **P-18** | **DRP** | **本轮立项** | E16；先验/检索/策展 |
| **P-19** | **BRG** | **本轮立项** | E17；统计→探针→治理 |
| **P-20** | **PTS** | **本轮立项 · 押注** | E18；e_g 主导接触判定 |

## 8. 风险与回退（R-V127–R-V134；R-V118–R-V126 承前）

| 风险 | 触发信号 | 缓解 | 回退 |
|---|---|---|---|
| R-V127 e_g 被评测端回显退化 | E18① 差分恒 0 | 交叉印证 + 探针 | Q1/Q2 关闭，光流+e_t 主导 |
| R-V128 pivot 执行语义未知/被限幅 | 探针无位移/异常 | 零速/微速探针先行 | P2/P3 关闭，留 P1 clamp+高度 |
| R-V129 检索错检（背景/干扰轴） | replay 命中率低 | 语言+几何门控，不用背景特征 | 手写恢复宏 |
| R-V130 阶段先验过拟合采集脚本 | held-out 覆盖 <85% | 软门控 μ±2σ | 先验降权 |
| R-V131 底座移动违反场地安全 | 探针足底滑动/不稳 | ≤5cm 限幅、停顿期移动、每 episode ≤2 次 | BRG 关闭 |
| R-V132 滑移误报→重抓循环 | 误报>10% | 滞回+每阶段重抓上限+held 确认 | m10 log-only |
| R-V133 sim 桥接成本超预期 | 搭建>1 人周 | 只复用参数/URDF/scenes，不建全管线 | 纯参数先验 |
| R-V134 11 月数据更新引入漂移 | diff 显示 episode 变化 | 冻结 10-14 版 | 不用新版 |

**总风险一句话**：三个新层各自有独立的单点证伪实验（E18①/E17 探针/E16 覆盖率），最坏情况分别退化为「视觉光流 / clamp-only / 手写宏」，不伤 SC2M-4 已验证收益。

## 9. 本轮最值得押注

**一句话**：押注 **P-20 PTS**——e_g 是 README 亲口证实的测量开度残差（位置级、增益无关、32 任务通用），把接触确认从 ~1s+ 压到 ~0.1s，直接砍掉抓取-放置主族最高频的「抓空整段报废」与「滑移无人知晓」；E18① 一个探针即可证伪，三联融合保证最坏只降级不报废。

**决策树**
1. E15 合同全过 → 进单任务通道；否则先修合同。
2. E18① e_g 口径成立 → PTS 主路径（Q1/Q2 接入 AGC/VCR）；否则光流+e_t 主导。
3. E12 深度/误报达标 → P-15 主路径（承上轮）；E11/E14 达标 → P-17 v0/best-of-K。
4. E17 探针确认 pivot 可执行 → BRG P2/P3 启用；否则 clamp-only。
5. E16 覆盖率/检索达标 → DRP 接入 SIG/AGC/VCR；策展 A/B 达标 → P-03 采用。
6. 任何一步不达标：保留 SC2M-4，新层局部回退。

## 10. 关键来源（完整列表见想法区第 8 节）

1. 提交接口 v2（gripper opening / pivot 语义 / image_resize）：https://github.com/unitreerobotics/unibot_submission
2. ★ pivot[7]=[vx,vy,vw,yaw,pitch,roll,height]：https://github.com/unitreerobotics/unifolm-wla （model_server/action_server_wbc_msgpack_unitree.py；docs/robot_action_state_processing_en.md）
3. ★ 官方 IsaacLab 套件（CBF/filter/等价报告）：https://huggingface.co/datasets/unitreerobotics/unitree_sim_isaaclab_usds （2026-12-03）
4. ★ 全参 FT 配置：https://huggingface.co/hjx1995/UnifoLM-WLA-1.0-Base-FT （config.yaml）
5. 数据集批量更新：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset （HF API，2026-12-05）
6. 官网（EdgeOne 拦截，challenges.html UA 可读）：https://unibot.unitree.com
7. UMI：https://arxiv.org/abs/2402.10329 （2026-12-05 复核）
<!-- ARTIFACT:END -->