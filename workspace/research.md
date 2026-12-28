<!-- IDEA:START -->
# 灵感循环 · UniBot 参赛创新研究 · 第 4 轮（灵感词：关节驱动 / VLA / UniBot）

> 检索日期：2026-12-28。循环标称「第 1 轮」，但状态文件已含第 3 轮（v0.3）内容；按「持续迭代、不推倒重来」原则本轮顺延为第 4 轮（v0.4）。本轮是**结构性更新**：榜单公开（W1 解除）+ 官方新基座 UnifoLM-WLA-1.0-Base 发布——C1 换基座、新增 C15、C4 降级、C6 修剪。所指 UniBot 确认仍为宇树 UniBot 世界挑战赛（unibot.unitree.com；同名 Steam 游戏无关）。

## 0. 本轮检索核实（新增 F27-F34，均 2026-12-28 检索）

F1-F26 继续有效（摘要：32 任务真机评测；PolicyService websocket+msgpack joint/ee 互斥；HF 32 仓库 ≈32k episodes；得分点 Σ=100、ckpt1 均分 35.5、严格抓取首段 530 分；残差接口 F23；感知组件全 Apache-2.0 F24）。

| # | 事实 | 来源 |
|---|---|---|
| F27 | **榜单已公开（W1 解除）**：8 队全部 <30%。① MolmoAct/DexHacker 29.7%/39.0；② WALL-OSS-0.5/Generalist Robotics 28.5%/38.9；③ **DreamZero/World Model Lab 27.9%/37.9（世界模型进前 3）**；④ spirit-v1.5/VLAGO 25.9%；⑤ DM0 23.5%；⑥ **PI-0.5** 22.8%；⑦ GigaBrain-0 22.6%；⑧ **GR00T N1.5** 20.5%。模型名指向已知开源 VLA 系（MolmoAct/π0.5/GR00T/WALL-OSS/GigaBrain），**榜单未见 UnifoLM 系模型名**。详情页仅占位视频，runs 页 Coming Soon | [leaderboard](https://unibot.unitree.com/leaderboard.html)、[details 示例](https://unibot.unitree.com/details.html?model=MolmoAct2&user=DexHacker)、[runs](https://unibot.unitree.com/runs.html)（2026-12-28） |
| F28 | **UnifoLM-WLA-1.0-Base 发布（2026-09-28）**：6B；starVLA/Qwen-Image 系（config 实证：QwenMMDiT 主干 + DiT-L 扩散动作头，action_dim 54、horizon 30、num_inference_timesteps 4、robot_state_projector input_dim 120）；~2500h 真机数据训练 64 任务（桌面+全身）；支持两指夹爪与多款五指灵巧手；apache-2.0；官方提供冻结 VLM 微调与 LoRA 微调代码（**单张 24GB GPU** 配置） | [unifolm-wla](https://github.com/unitreerobotics/unifolm-wla)、[HF](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base)、[config.yaml](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/resolve/main/config.yaml) |
| F29 | **WLA 统一动作/状态规范**：action 54 维 = 左/右 EE **相对 SE(3)**（T_t⁻¹T_{t+k}，xyz+旋转向量）[0:6]/[13:19] + 夹爪 [6]/[19] + 灵巧手 [7:13]/[20:26] + 腰 [26:29] + 躯干 [29:32] + 底盘 vx/vy/ωz [32:35] + 底盘相对位姿 [35:41] + 高度 [41] + 双腿 [42:54]；state 60 维（EE 绝对位姿 xyz+rotation-6D、重力方向+角速度等）+ 60 维有效掩码 = 120 维投影输入；30Hz、chunk 30；相对位姿全局 Z-score、其余 q01/q99 归一化；夹爪反向扫描二值化；线性/B-spline（§15.2 给出预计算矩阵 W）重采样；同具身跨任务等权统计合并、左右 EE 统计可合并 | [robot_action_state_processing_en](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/robot_action_state_processing_en.md) |
| F30 | **官方 WLA 模型服务与微调链**：`model_server/action_server_wbc_msgpack_unitree.py`（websocket/msgpack，Dex1 两指夹爪槽位 `_ACTIVE_SLOT_SPECS`）与挑战 API 同构；微调文档：冻结 VLM（qwen_vl_interface）只训 DiT 头+状态投影器（单卡 24GB）；LoRA 可分别注入 VLM 与 DiT；`eval_local_episode.py` 支持本地回放评测 | [train_action_expert_en](https://github.com/unitreerobotics/unifolm-wla/blob/main/docs/train_action_expert_en.md) |
| F31 | **WLA 训练数据包含 UniBot-V1 Challenge Dataset**（README datasets 区明列）；checkpoint 的 dataset_statistics.json 实证含 `UnifoLM_G1_Dex1` 键；HF 全站 52 个 G1_Dex1_* 仓库（32 个挑战集 + 约 20 个训练集，后者与挑战任务语义重叠：Fold_Towel≈T16、Pour_Medicine≈T14、Organize_Tools≈T15、Pack_PencilBox≈T17）+ 18 个 G1_WBT_* 全身数据 + Dex3/Brainco 五指手数据 | [unifolm-wla README](https://github.com/unitreerobotics/unifolm-wla)、[HF datasets](https://huggingface.co/datasets/unitreerobotics)、[dataset_statistics.json](https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/resolve/main/dataset_statistics.json) |
| F32 | **UnifoLM-ER-1 具身推理模型**（2026-09-11）：Qwen3-VL-4B、5M+ 具身样本、16 个多模态基准 7 项开源第一；**interaction-centric world modeling**：光流提取动态区域 → VQ-VAE 离散 token → VLM 预测未来动态区域 mask tokens；离散动作学习：EEF 位姿/EEF 关节/下肢三路 RVQ | [项目页](https://unigen-x.github.io/unifolm-wla.github.io/)、[HF](https://huggingface.co/unitreerobotics/UnifoLM-ER-1) |
| F33 | **参赛手册关键规则**：每任务在 **10 个不同泛化场景**下评测，按任务平均成功率与平均步骤分入榜；单模型完成全部 32 任务、**架构不限**（World Models/VLA 均可）；模型自部署、平台仅远程 API 调用、不提供算力；组委会保留规则修订与最终解释权。32 任务英文名全核实：Conveyor Food Sorting（**动态传送带**）、Syringe Water Transfer（液体）、Disconnect/Plug In Ethernet（成对拆/插） | [参赛手册](https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh)、[challenges](https://unibot.unitree.com/challenges.html) |
| F34 | **G1 29dof URDF 关节限位（C3 解析层数值回填）**：肩三轴 effort 25 N·m / velocity 37 rad/s；腕 roll 25/37；**腕 pitch/yaw effort 5 N·m / velocity 22 rad/s**（规格上限口径，伺服实际带宽待 C9 标定） | [unitree_ros g1_description](https://github.com/unitreerobotics/unitree_ros/tree/master/robots/g1_description)（2026-12-28） |

## 1. 灵感词 → 本轮主线（诚实映射）

- **VLA → C1 换基座（本轮最大更新）**：v0.3 的 C1 是「UnifoLM-VLA-Base 微调」；F27-F31 三重证据支持升级为 **UnifoLM-WLA-1.0-Base 微调**：(a) 官方已在包含 32 任务挑战数据的 2500h 上预训练——榜单 8 队（无 UnifoLM 系名字）都没有的先验；(b) 官方微调链（冻结 VLM/LoRA、单卡 24GB）与 msgpack server 同构于挑战 API，工程风险骤降；(c) 54 维动作原生覆盖 Dex1 双臂+夹爪，相对 SE(3) 表示与 C10 级联的「旋转/接近轴修正」天然兼容。
- **关节驱动 → 双落点**：(a) **C3 数值回填**——F34 关节限位使解析可行性层从框架变成可执行代码（v0.3 遗留的「待回填界限数值」本轮闭环）；(b) **C15 执行器感知动作整形**（新增）——WLA 输出 30 步相对 EE chunk，扩散头输出不保证关节限速/平滑性；B-spline 重采样（官方 §15.2 现成矩阵）+ 按 F34 限速裁剪 + 重叠 chunk 时序集成（ACT 式），零训练纯后处理。「关节驱动」在此的诚实含义是：**尊重执行器带宽的动作生成后处理**，而非低层控制权（F23 已实证挑战接口不给力矩/速度通道）。
- **UniBot → 榜单校准**：W1 解除；头部格局分析进产物区 §2。要点：榜首 29.7% 与 F20「ckpt1 均分 35.5」互相印证——头部大约稳定拿下首段、偶发后续段；抓取面（530 分）仍是最大公约数，C10 主押地位不变。

## 2. 瓶颈更新（v0.4）

- B1 长时程漂移 / B2 抓取+未见物（维持最高权重）/ B3 接触密集 / B4 干扰二分 / B6 得分点盲区 / B7 参照系漂移：不变。
- **B5 更名「推理延迟」**：从 v0.3 的「感知级联挤占主环」扩展为「6B DiT 4 步扩散 × 旁路感知 × 30Hz 目标」的联合预算——WLA 主干比 VLA-Base 更重，C15/C5 的「把主环 GPU 让给主模型」原则权重上调；官方 server 实测延迟是 E13 决策门。

## 3. 创新点清单（v0.4；【升级】/【新增】/【修剪】标记本轮变化）

### C1【升级：换基座，主押】WLA-1.0-Base 微调（覆盖原 VLA-Base 路线）
- 动机：F28/F31 官方预训练含挑战数据；F30 微调链单卡可跑、server 同构。
- 步骤：E0 zero-shot 冒烟（eval_local_episode 回放挑战数据 + C9 仿真）→ 核对 U27 state 映射（尤其 lower_body[15]→腰/腿槽位、4 路相机→`unitree_img_with_stereo` 映射）→ 冻结 VLM 全量微调 DiT 头（32 任务数据）→ 视结果决定 VLM LoRA。
- 风险：WLA zero-shot 行为未知（E0 决策门）；相机布局适配未验证；推理延迟未知（E13 决策门）。

### C15【新增★】执行器感知动作整形 + 时序集成（关节驱动×VLA 交叉）
- 内容：(a) B-spline 平滑（官方 §15.2 预计算矩阵，零运行成本）；(b) 关节限速/限加速度裁剪（F34 数值，IK 后关节轨迹前向差分检查，越界段最小二乘投影回可行域）；(c) 重叠 chunk 时序集成：WLA 每步出 30 步 chunk，相邻 chunk 重叠区按指数权重融合，权重再乘 C14 残差置信度（跟踪差的 chunk 降权）；(d) 夹爪磁滞二值化（官方 §14 思路用于执行侧，防抖）。
- 差异：现有提交（含官方 server）直接执行 chunk；整形层是模型无关的近零成本收益，纯 CPU 计算不占主环 GPU。
- 风险：过度平滑损伤快速抓取——只对速度/加速度越界段做最小干预（投影到可行域，而非全局低通）；E15 消融验证。

### C2【不变】checkpoint 进度估计（检测∧残差，分类器兜底）
### C3【回填】解析层吃 F34 数值：关节速度/力矩界限 + EE 速度→关节速度雅可比前向检查
### C5/C7/C9/C10/C11/C12/C13/C14【维持，标注 WLA 适配】
- C14 残差层挂在官方 server 的 `_encode_action`/`_build_state_unnorm` 侧（F30 给出现成挂点，比 v0.3 的 EpisodeWorker 自建更贴近）。
- C10 级联的修正目标改为 WLA 相对 SE(3) 动作：候选抓取位姿→对 chunk 末段旋转向量/接近轴修正（U19 规则不变）。
- C12 获得**第三证据源**：ER 分支动态区域预测（F32）——干扰者入画引起的「未来动态区域」激活可先于人手框出现，作预警旁证（U29）。

### C4【降级为观察项：官方基座已内建 world model】
- F32：WLA 的 VLM 自带「未来动态区域 mask token」预测。自建独立 world model（v0.2 视频生成/收敛预演）边际价值趋零；改为**利用内建分支**：微调时保留该分支权重，推理时其 mask tokens 作为 C12 的预警证据。原「离线预演」仅保留在 C9 回归场内。

### C6【正式修剪】视频生成增广
- 2500h 官方数据 + 32 任务挑战数据使增广边际价值进一步下降；冻结不复活。
### C8【修剪维持】双系统规划（已并入 C2/C11）。

## 4. 优先级与押注顺序（v0.4）

| 排序 | 条目 | 变化与理由 |
|---|---|---|
| P0 | **C1（WLA 基座）** + C9 + C5 | C1 换基座带动全局 |
| P1 | C10 级联 + C14 + **C15** + C2 + C11 | C15 新进 P1（近零成本、B5/B1 双轴） |
| P2 | C7 + C12 + C13 | 共享感知旁路线程，边际成本低 |
| P3 | C4（观察：内建动态区域利用）、C6（修剪） | 降级/修剪 |

## 5. 已知风险（清单级，v0.4 增量）

- **WLA 推理延迟未知**：6B + DiT 4 步扩散在评测机 GPU 上 get_action 的 P99 是 P0 决策门（E13）；>300ms 则 LoRA/主干裁剪或退回 ER-1 4B 自训方案。
- **WLA zero-shot 行为未知**：官方 server 默认单条 instruction；多任务指令拼接（U6 语言注入）在 Qwen3-VL 主干上的指令跟随需 E0/E1 验证；4 路相机到 `unitree_img_with_stereo` 的映射未验证。
- 榜单仅 8 队且 per-task 详情未公开（runs Coming Soon）——W1 只做粗校准；步骤分/成功率比 1.31-1.37 暗示步骤分与成功率强耦合，优化主轴仍是 checkpoint 通过率。
- 感知级联/整形层的 GPU/CPU 预算（沿 v0.3 §5，权重上调）。
- U27 state 映射的 lower_body[15] 槽位（腿 12+腰 3 假设）需 E0 实证。

## 6. 本轮最大风险（一句话）

**WLA-1.0-Base 的推理延迟与 zero-shot 行为双双未知——若 6B DiT 头在评测 GPU 上无法稳定供给 30Hz chunk、或 zero-shot 在挑战相机布局上失效，C1 换基座的红利会打折；E0/E13 必须先于一切微调投入。**

## 7. 下轮迭代入口

1. E0：WLA-1.0-Base 在挑战数据回放/C9 仿真上 zero-shot 冒烟（EE 轨迹 vs 真值）→ 定 U27 映射与 C1 微调配置。
2. E13：官方 server 延迟基准（VLM 前向/DiT 4 步/端到端）→ 定主环预算与主干裁剪决策。
3. E15：整形层三因子消融（平滑/限速/集成）。
4. E11/E12 沿用（检测基准、残差基准）。
5. runs 页公开 → 校准头部 per-task 弱点；U29 动态区域预警原型（直接用 ER-1 测）。

【一句话押注】当前最值得押注的创新点：**C1 换基座到 UnifoLM-WLA-1.0-Base**——官方已在含 32 任务挑战数据的 2500h 真机数据上预训练、微调链（冻结 VLM/LoRA、单卡 24GB）与挑战 API 同构的 msgpack server 现成，而榜单 8 队（MolmoAct/π0.5/GR00T/世界模型系）无一吃到这份先验；C15（执行器感知动作整形+时序集成）作为近零成本放大器同步押注。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UniBot 产物 v0.4：MemDyn-WLA⁴ —— WLA 新基座 + 感知级联锚定 + 执行器感知动作整形

> 检索日期 2026-12-28。在 v0.3（感知级联 + 干扰交互保护 + 残差信号层）之上迭代：**主环基座由 UnifoLM-VLA-Base 升级为 UnifoLM-WLA-1.0-Base（C1 升级）、新增 C15 执行器感知动作整形+时序集成、C4 降级为「内建动态区域利用」观察项、C6 正式修剪**；榜单公开完成 W1 粗校准。灵感词对应：VLA→C1 换基座；关节驱动→C15+C3 数值回填；UniBot→榜单校准。

## 1. 事实基座增量（F27-F34，详见想法区 §0）

- **榜单（F27）**：8 队全 <30%，MolmoAct/DexHacker 29.7%/39.0 居首，DreamZero（世界模型）第 3；模型家族 MolmoAct/π0.5/GR00T N1.5/WALL-OSS/GigaBrain-0；**未见 UnifoLM 系**；详情页占位、runs 未实装。
- **WLA-1.0-Base（F28-F30）**：6B = Qwen3-VL 主干（QwenMMDiT）+ DiT-L 扩散头（4 步扩散、chunk 30@30Hz）；action 54 维（EE 相对 SE(3) [0:6]/[13:19] + 夹爪 [6]/[19] + 灵巧手/腰/躯干/底盘/腿）、state 60 维+60 掩码=120 维投影输入；2500h 真机数据**含 UniBot-V1 挑战集**（F31）；官方冻结 VLM 微调（单卡 24GB）/LoRA/eval_local_episode/msgpack server（Dex1 槽位）。
- **关节限位（F34）**：肩 25 N·m/37 rad/s；腕 roll 25/37；**腕 pitch/yaw 5 N·m/22 rad/s**。
- **手册（F33）**：每任务 10 泛化场景；单模型；架构不限；自部署 API。

## 2. 头部方案分析与机会窗口（榜单校准，F27）

| 观察 | 证据 | 对策 |
|---|---|---|
| 头部成功率天花板 ~30%，前 4 名差 4 分内 | F27 | 排名由「抓取面执行力」决定，而非长尾任务技巧——C10 主押与 B2 最高权重得到榜单背书 |
| 世界模型系进前 3（DreamZero 27.9%） | F27 | world model 路线可行，但官方基座已内建动态区域预测（F32）→ 自建不再押注（C4 降级），改为利用内建分支（U29） |
| 榜单无 UnifoLM 系模型名 | F27+F28 | **机会窗口：官方 2500h 预训练先验（含 32 任务挑战数据）未被任何在榜队使用**——C1 换基座的核心依据 |
| 步骤分/成功率比 1.31-1.37 | F27 | 步骤分与成功率强耦合，非独立战场；优化主轴仍是 checkpoint 通过率 |
| 竞品是「通用 VLA 直接上挑战」 | F27 | 没有一队做 32 任务专精微调——C1 微调的相对优势明确 |

**期望分粗算**（与 F20 对齐）：榜首 29.7% ≈ 平均每任务 29.7 分（ckpt 结构 Σ=100、ckpt1 均分 35.5 → 头部≈稳定拿下首段+偶发后续段）。若 C1 基座带来 +5~8 分（预训练红利），C10+C14+C15 合计 +4~6 分（抓取/受阻/执行质量），38-43 分区间即可冲击榜首。

## 3. 系统总体架构（v0.4：骨架换成官方 WLA server + MemDyn 增强包）

```
【离线侧】
 WLA-1.0-Base + 32×G1_Dex1 挑战数据 ──► C1 冻结 VLM 微调（DiT 头+投影器，24GB GPU）
                                          └ 视 E0/E1 决定 VLM LoRA
 32×info.json ──► checkpoint 总表 + 检测 prompt 库（GroundingDINO prompt）
 数据集 state+action ──► E12 残差基准 ──► C14 阈值族（r_g/r_q/CUSUM）
 挑战数据回放 ──► C9 仿真回归场（+E15 整形消融 +E13 延迟注入）

【在线侧 · MemDyn 增强包套在官方 action_server_wbc_msgpack_unitree.py 外】
 评测器(真机×N) ── websocket/msgpack ──► MemDynServer（改造自官方 server）
   ├ 主环：WLA 推理（C1）→ U28 动作整形（C15）→ U27 动作映射（54 维→挑战 joint/ee API）
   │        → U20 双层投影（C3，吃 F34 限位）
   ├ 感知旁路线程（5-10Hz）：C13 场景卡 / C12 干扰监视（+U29 动态区域预警）
   │                          / C10 级联（检测→SAM2→掩码深度→候选缓存）
   ├ 信号层：C14 残差（挂 _encode_action/_build_state_unnorm 侧）
   └ 决策层：U18 checkpoint 融合估计 → C11 调度（U21/U22）→ C7 位移/撤销两分支
```

**关键工程决策：不重写服务协议，改造官方 server**——F30 的 `_ACTIVE_SLOT_SPECS`/`_DATA_KEYS`/`_encode_action` 与挑战 API 同构，MemDyn 以钩子/装饰器注入，降低协议踩坑风险。

## 4. 形式化（本轮新增 U27-U29；U1-U26 沿用 v0.1-v0.3）

- **U27 WLA 适配**：obs→统一 state：s[0:9]=左 EE 绝对位姿（xyz+rot6D）、[9:10]=左夹爪、[16:25]=右 EE、[25:26]=右夹爪、[32:35]=腰、[35:38]=躯干（lower_body[15] 前后段映射，E0 核对）、[41:47]=重力+角速度（挑战无 IMU → 置 0+mask 0）；m_s 按可用性置位；r_t=s_t‖m_s（120 维）。action 侧：WLA chunk A∈R^{30×54}，取 EE 相对位姿 [0:6]/[13:19] 与夹爪 [6]/[19]，相对位姿逐点串联成绝对轨迹（T_t⁻¹T_{t+k} 累积），经 IK（C3）映射为挑战 API joint/ee 互斥空间。
- **U28 动作整形（C15）**：(a) B-spline 重采样矩阵 W（官方 §15.2，λ=1e-9）作用于 chunk；(b) 可行性裁剪：q̇_lim=diag(37, 22, 22) rad/s（F34），对 IK 后关节轨迹前向差分检查，越界段最小二乘投影回可行域；(c) 时序集成：重叠区 Â(τ)=Σ_i w_i·A_i(τ)/Σ_i w_i，w_i=exp(−λ·Δt_i)·conf_i，conf_i 由 C14 残差在线评分（跟踪差的 chunk 降权）；(d) 夹爪磁滞二值化（官方 §14 执行侧复用）。
- **U29 动态区域预警（C4 降级后的落点）**：微调保留 ER 分支；每步解码 mask token 的动态区域热度 H_t；p_dyn=𝟙[H_t∩bbox(已抓物)>θ]；与 C12 的视觉/残差双证据组成三证据门（F32）。

## 5. 伪代码（v0.4 变化部分；协议侧严格贴合官方 server）

```python
class MemDynServer(WLAActionServer):   # 改造自官方 action_server_wbc_msgpack_unitree.py
    def on_obs(self, obs):
        st, sh = self._ep, self._shared.snapshot()
        r = residual(obs, self._prev_cmd)                        # C14/U26
        st.update_ckpt(p_vis=detector_evidence(sh, st), p_prop=grasp_held(r), ...)
        if sh.disturbance and st.cooldown == 0:                  # C7/C12 两分支（沿 v0.3）
            A = self._respond_to_disturbance(sh, st)
        else:
            lang = stitch(st.ckpt_table, st.ckpt_state, sh.scene_card)   # U6+U25
            raw = self._wla.infer(obs, lang, state120(obs, self._masks)) # U27: 6B+DiT×4
            A = self._shape(raw, self._recent_chunks, r)         # U28: 平滑+裁剪+集成
            if in_pregrasp_window(st):
                A = self._grasp_anchor(A, sh.candidates)         # U19+U23: 旋转/接近轴
            if sh.dyn_warning and sh.hand_seen:                  # U29 三证据
                self._freeze_next_chunk = True
        A, _ = self._proj(A)                                     # U20: IK+限位(F34)
        self._prev_cmd, _ = A, self._recent_chunks.append(A)
        return self._pack(A)
```

## 6. 实验设计（新增 E0/E13/E15；E1-E12/E14 沿用）

| 编号 | 实验 | 设置 | 指标 | 决策门 |
|---|---|---|---|---|
| E0 | WLA zero-shot 冒烟 | eval_local_episode.py 挑战数据回放 + C9 仿真 | EE 轨迹误差、夹爪时刻对齐、指令跟随 | 轨迹可用→C1 微调；失效→先修 U27 映射 |
| E13 | WLA 延迟基准 | 目标 GPU：VLM 前向 / DiT 4 步 / 端到端 get_action | P50/P99 ms、30Hz 达成率 | 端到端 >300ms → LoRA 剪枝或 ER-1 4B 备选 |
| E15 | 整形层消融 | C9 回放：{B-spline 平滑, 限速裁剪, 时序集成} 三因子 | 关节速度越界次数、EE 抖动、抓取成功率 | 任一因子无收益即删 |

**更新排期**（周）：W1-2 E0/E13（**P0 决策门**）+ 数据链；W3 C9+E12+E15；W4-6 C1 微调（冻结 VLM）+E1；W7 提交 v0（C1+C5+C3+C15+C14）；W8-10 C10 级联+C2/C11（E8b/E9/E11）→ 提交 v1；W11+ C12/C13（E13b/E14）。

## 7. 创新点清单表（v0.4 跨轮迭代表）

| 编号 | 名称 | 一句话 | 增益轴 | 成本 | 主要风险 | 状态 |
|---|---|---|---|---|---|---|
| C1 | **WLA-1.0-Base 微调** | 官方 2500h（含挑战数据）预训练基座，榜单无人用 | 全部 | 1×24GB×周级 | 延迟/zero-shot 未知 | **升级，主押** |
| C2 | checkpoint 进度估计 | 检测∧残差，分类器兜底 | B1/B6 | 低 | 细粒度判据 | 不变 |
| C3 | 双层可行性投影 | IK 层吃 F34 限位数值 | B3/B5 | 低 | 版本差异 | **回填** |
| C4 | 内建动态区域利用 | 官方 world model 分支→干扰预警先验 | B4 | 低 | 分支不开放 | **降级观察** |
| C5 | 自适应 chunk+延迟工程 | 开环度调度 | B5 | 低 | 调度抖动 | 不变 |
| C6 | 视频生成增广 | （2500h 数据使边际价值趋零） | B2 | 高 | — | **修剪冻结** |
| C7 | 干扰回退重试 | 位移/撤销两分支 | B4 | 中 | 误触发 | 不变 |
| C8 | 双系统规划 | （并入 C2/C11） | — | — | — | 修剪维持 |
| C9 | 仿真回归场 | 回放+IK 门+延迟注入 | 全部（工程） | 1 人周 | 仿真-真机差 | P0 不变 |
| C10 | 感知级联锚定 | 检测→掩码→深度→候选→旋转修正 | **B2（530分+23任务unseen）** | 中 | 腕部检测召回 | 主押不变 |
| C11 | 得分点调度 | 期望分-回吐风险决策 | B6+B4 | 低 | 达成误判 | 不变 |
| C12 | 干扰者建模 | 人手检测+位移/撤销分类+保护 | B4 | 中 | 误报 | 不变 |
| C13 | 场景卡（回合个性化） | reset 建回合参照系 | B7 | 低 | 卡错误污染 | 不变 |
| C14 | 关节残差信号层 | 指令-实测残差=免费接触/成功传感 | B2/B3/B4 | 近零 | 阈值标定 | 不变 |
| C15 | **动作整形+时序集成** | B-spline+限速裁剪+重叠 chunk 融合 | B5/B1 | 近零 | 过度平滑 | **新增★** |

## 8. 下轮迭代入口

1. E0/E13 结果 → C1 配置定稿（全量微调 vs LoRA；主干裁剪与否；相机映射修正）。
2. E15 → C15 三因子去留。
3. E11/E12 沿用（检测/残差基准），结果回填 C10 第一级与 C14 阈值族。
4. runs 页公开 → 校准头部 per-task 弱点与 B1-B7 权重。
5. U29 动态区域预警原型（直接用 UnifoLM-ER-1 测预警提前量）。

【一句话押注】当前最值得押注的创新点：**C1 换基座到 UnifoLM-WLA-1.0-Base**——榜单 8 队无一使用官方 2500h（含 32 任务挑战数据）预训练基座，且官方微调链（冻结 VLM/LoRA、单卡 24GB）与挑战 API 同构的 msgpack server 现成，是当前证据下期望分最大的单一杠杆；C15 动作整形作为近零成本放大器同步押注。
<!-- ARTIFACT:END -->
