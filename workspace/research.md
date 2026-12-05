<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 视觉编码器 / 模型蒸馏 / 分层规划）· session r1 · 第 7 轮

**本轮随机灵感词**：视觉编码器、模型蒸馏、分层规划（任务模板标「第 1 轮」，按状态文件实际进度记为第 7 轮）
**上一轮基础**：SC2M-6 全量继承——SC2M-5 主链（前置意图-预算管线 / 后置动作中间件 CCM→LCM→AGC→CAS、GRC 参数分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$、SGP/BPM、DRG/PHM/DRT 三层、零等价回退定义 16）⊕ 三边界层：P-21 WBH 全身微位形（空间，前置门=pivot 语义探针 E18）、P-22 EIE 吞吐经济学（时间，**上轮押注**）、P-23 OAI 资产分级供给（数据，G5 门）。**灵感词复用规则**：三词均为新词，各立一项；无战略消费词。本轮落地：视觉编码器→**P-24 VEG 域对齐表征移植**（感知边界，V1 旁路档零 VLA 重训）；模型蒸馏→**P-25 DLT 蒸馏-吞吐闭环**（容量边界，**本轮押注**，与 EIE 在 $d_t$ 上闭环）；分层规划→**P-26 HRP 价值门控分层重规划**（粒度边界，P-17 归并于此）。**统一命题：SC2M-5 管「给定模型之内怎么调度」，SC2M-6 把外部空间/时间/数据边界变成决策变量，SC2M-7 把模型内部结构——表征、容量、决策粒度——变成决策变量。** 本轮新增运行时组件依旧零 arm/grip 通道写入（VEG-V1 为感知旁路、DLT 纯离线、HRP 在前置管线只写 ctx，公理 A3/A4）——命题 7 连续第三轮零重证。UB-G2 封存维持。

## 0. 赛事核实 v7（2026-12-05 第三遍复核；F1–F22 承前不重复列表）

| # | 本轮新增/复核事实 | 来源 |
|---|---|---|
| F23 | WMA-0-Base gated:**auto** 复核确认（模型详情 API：siblings 含 `unifolm_wma_base.ckpt`、`world_model_interaction.gif`；downloads=0、likes=68）——gated 状态与 F19 一致，列表 API 的 gated 字段缺省不可作依据；申请仍未见放行 | HF API api/models/unitreerobotics/UnifoLM-WMA-0-Base，检索 2026-12-05 |
| F24 | **WLA-1.0-Base 非 gated（gated:False）且全权重开放**：`checkpoints/model.safetensors` + `config.yaml` + tokenizer 全套，lastModified 2026-09-28——底座结构可从配置文件级透明审计 | HF API + resolve/config.yaml，检索 2026-12-05 |
| F25 | **config.yaml 全文读取**：架构 QwenMMDiT；VLM 基座=Qwen-VL 族（`base_vlm: ./tokenizer`）；动作头=**DiT-L 流匹配**（16 层×32 头、cross_attention_dim 2560、input_embedding_dim 1536、`num_inference_timesteps: 4` × `repeated_diffusion_steps: 4` ⟹ **每次 get_action 约 8 次去噪前向**）；action_horizon=30、action_dim=54（训练口径）；robot_state_projector input_dim=120 | UnifoLM-WLA-1.0-Base/resolve/main/config.yaml，检索 2026-12-05 |
| F26 | unifolm-world-model-action README：**WMA-0 双功能官方明码——(a) 仿真引擎生成合成数据；(b) Policy Enhancement（世界模型预测未来交互以优化决策）**；WMA-0-Dual 在 5 个 Unitree 公开数据集上以「决策+仿真」双模式微调；开源计划训练/推理/权重/部署全勾 | github.com/unitreerobotics/unifolm-world-model-action README，检索 2026-12-05 |
| F27 | 官方公开 **G1_Dex1_DiverseManip_{DualArm,SingleArm}_{256x256,128x128}** 世界模型训练数据集（~30s/episode，自述「适合训练视频生成模型、世界模型及下游应用」）——低分辨率变体与 EIE 的 image_resize 旋钮天然对齐 | 同上 README §Dataset，检索 2026-12-05 |
| F28 | org 公开数据集清点 v2：**45+ 个 G1_Dex1_\* 单任务数据集**（2026-11 批量发布，单件 2k–6k 下载）+ G1_WBT_SMPL_Brainco_\* 全身件（2026-11-08）+ unitree_sim_isaaclab_usds（2026-12-03，3647 下载），**全部 gated:False**——域内表征预训练的合规燃料在官方 org 内自持 | HF API api/datasets?author=unitreerobotics，检索 2026-12-05 |
| F29 | org 新 repo：**unitree_robotskills**（官方技能库：SKILL.md+代码工具、agent harness 范式、9 技能；平台 R1-D/R1-7a/G1-D 而非 G1 29DoF；2026-12-04）、unitree_rl_mjlab（2026-12-05）、unitree_rl_lab / unitree_sim_isaaclab（2026-12-03）——**官方把「分层 agent-over-skills」范式明码开源**（非本赛平台，理念参考） | GitHub API orgs/unitreerobotics/repos，检索 2026-12-05 |
| F30 | unibot_submission README 关键行复读：metadata 三旋钮（obs_delta_indices 键=传输选择+堆叠 / image_resize / action_chunk_size ≥1）+ `action.pivot[7]` shared 必返 + `observation.state.lower_body[15]` **逐条复核一致**；commit @edd0a1c9（2026-08-21）未变——F15/F16 维持 | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md，检索 2026-12-05 |
| F31 | 官网 unibot.unitree.com 持续 HTTP 567（WAF），检索无榜单更新信号；**排行榜状态承前（榜首 <30%，2026-12-05 同日早前核实）** | curl + 检索，2026-12-05 |
| F32 | 文献锚点核实（arXiv API）：Voltron 2302.12766（语言驱动机器人表征学习）、TinyVLA 2409.12514、Hi Robot 2502.19417（层级 VLA：VLM 规划器→VLA 执行）、Fast ECoT 2506.07639（思想复用降延迟）、SmolVLA 2506.01844、**2609.14146（2026-09-12：更快 VLA 部署会改变闭环行为——SmolVLA 跨 PyTorch/ONNX 变体的成功-延迟系统分析）**、**SmolVLA-MoE 2610.30732（2026-10-22：稀疏 MoE 动作专家）** | export.arxiv.org API，检索 2026-12-05 |

（规则手册 §2.3–§6 仍未获取：G5 合规闸门维持未决，P-05/P-23 共用；新增注意 F26/F29 表明官方自身在推世界模型前瞻与分层范式——合规面大概率友好但仍以 §5 原文为准。）

## 1. 赛制洞察 v7（洞察 1–15 承第 5–6 轮；新增）

16. **官方底座开源到了「配置文件级」**（F24/F25）：视觉塔家族、动作头结构、去噪步数、chunk 长度全部可审计——头部方案与我们的底座**完全同构**（F8/F9 同质化的铁证级确认）。同构底座下，榜单差异只能来自「配置之外」的三个内部自由度：**表征**（用什么视觉特征）、**容量**（花多少算力换延迟）、**粒度**（chunk 之上有没有决策层）——本轮三词恰好一一对应。
17. **t_inf 主导从假设升级为有据推断**：F25 的 `4×4=8` 次去噪前向 + 4 路图像 VLM 前向 ⟹ 每次 get_action 的推理开销结构清晰；且 obs 子集/resize（P-22 服务器侧）与蒸馏/步数削减（P-25 模型侧）作用于**同一条前向路径**——上轮的 d_t 乘积链在本轮闭合为「服务器侧×模型侧」双杠杆闭环（命题 20）。
18. **「分层」与「世界模型前瞻」是官方背书的方向，不是我们的异端风险**：WMA-0 的 Policy Enhancement（F26）与 RobotSkills 的 agent-over-skills（F29）表明官方生态已两次开源分层范式——单模型赛道内的合规做法是**模型内小头**（规划头+价值头在同一权重内）而非外挂 LLM；WMA-0 gated（F23，downloads=0）意味着头部方案大概率同样拿不到，前瞻打分的差异化窗口仍在。

## 2. 头部方案画像与瓶颈假设 v7

**画像 v7 = v6 + 「三层全裸」**：在 v6（裸 chunk 执行 + 被动恢复 + 32k 演示原样微调 + metadata 默认化）之上新增：底座 fp16 原样（8 次去噪 × 4 图全量前向）、Qwen-VL 通用表征原样（未做域内适配）、chunk 级盲执行（无子目标价值验证，WMA-0 前瞻与 RobotSkills 式分层均未接入）。

瓶颈新增：
- **B19 表征域差墙**：通用 web 预训练表征对 Dex1 夹爪特写、桌面小物体、反光/透明物欠适配；EIE 若启用 resize（320/240）细节进一步丢失——表征鲁棒性缺失会放大 resize 旋钮的感知风险（E19 门卡死旋钮收益）。
- **B20 推理延迟墙**：8 次去噪 + 4 图 VLM 前向的 t_inf 份额无人认领；d_t 里「等推理」的时间全额承担，180s×10 次的吞吐复利被 6B 锁死。
- **B21 子目标盲执行墙**：chunk 内无前瞻、边界处无价值排序——失败滞后一整个 chunk 才被发现（被动恢复），子目标选择仍靠启发式得分（若头部方案连 SIG/SGP 式脚手架都没有则更裸）。
（B1–B18 承第 1–6 轮。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-7）

- **视觉编码器（词 1）→ P-24 VEG 域对齐表征移植（感知边界）**：把「视觉特征从哪来」当作决策变量。两档设计：**V1 旁路档（零 VLA 重训）**——用 org 公开域内件（F27/F28，0 合规动作）训练域内小编码器/微调检测栈，仅供 BEV/OCG 感知栈（P-02/P-09）消费，经 frontier token/ctx 间接喂 VLA，回归门内改善感知；**V2 主塔档**——Qwen-VL 视觉塔域内继续预训练 + adapter 渐进移植 + stage-1 短重对齐（Voltron 式语言驱动表征为方法锚点）。与 EIE 联动：resize 鲁棒训练（320/240 档）直接解开 E19 的感知回归死结。零等价点=保留原塔。
- **模型蒸馏（词 2）→ P-25 DLT 蒸馏-吞吐闭环（容量边界，本轮押注）**：把「花多少算力」当作决策变量。教师=6B 基线（F25 前向结构）；学生两步走：**步 1 去噪步数蒸馏**（8→2，渐进/一致性蒸馏，只动动作头推理、参数不动，t_inf 削减立竿见影）→ **步 2 VLM 容量蒸馏**（6B→~2B，层剪枝+蒸馏恢复，TinyVLA/SmolVLA 路线，需 stage-1）；蒸馏数据用 **on-policy 状态**（golden replay 轨迹上采样，DAgger 式）防分布漂移；蒸馏后 $d_t$ 下降 ⟹ 命题 16 的 $u^*$ 重解下降 ⟹ EIE 跨评测轮重声明 $T_a^*$——**P-22 的收益被 P-25 复利放大**。2609.14146 的核心教训直接写进门：**更快部署会改变闭环行为，离线指标不算数，必须 golden replay 闭环+F5 实测**。零等价点=学生=教师。
- **分层规划（词 3）→ P-26 HRP 价值门控分层重规划（粒度边界）**：把「决策粒度」当作决策变量。SIG/SGP 的启发式子目标层升级为「**生成+价值门控**」：32k 演示自动分段（P-12 切分脚本复用）训练模型内规划头 $\Pi_\theta$（候选子目标）+ 价值头 $V_\psi$（标签=分段内成功率/耗时）；边界处 $V_\psi$ 给 SGP 候选打分排序、低于 $\theta_V$ 提前进 BPM 止损、失败接 DRT 重试集；前瞻打分双轨——WMA-0 gated 申请（F23/F26 官方明码 Policy Enhancement）可得则加世界模型 rollout 分支，不可得则 PHM 统计价值头兜底。**P-17 归并于本项**（启发式得分=无学习退化版，ID 保留）。合规：不外挂 LLM（单模型歧义），全部在模型内；只写 ctx/frontier token（A3/A4）。
- **统一命题（SC2M-7）**：SC2M-6 打开**外部三边界**（空间 WBH/时间 EIE/数据 OAI），SC2M-7 打开**内部三边界**——感知表征（VEG）、容量-延迟（DLT）、决策粒度（HRP）。三词各占一界：视觉编码器=表征、模型蒸馏=容量、分层规划=粒度。全部带零等价回退（原塔/学生=教师/价值门禁用，命题 22）；新增组件零 arm/grip 写者（命题 7 连续第三轮零重证）。

## 4. 创新点清单（持续迭代 · 第 7 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-24 VEG 域对齐表征移植 VEG：Visual Encoder Grafting（视觉编码器）【本轮立项】
- **动机**：洞察 16；B19；F24/F25（底座可审计）+ F27/F28（域内数据官方自持）；E19 resize 旋钮的感知死结。
- **差异**：头部方案用通用 Qwen-VL 表征原样；Voltron/DINOv2 类表征工作只到「域内预训练有用」，未在「评测端可 resize 压缩」约束下设计鲁棒表征——**表征对传输旋钮的鲁棒性**是本赛特有维度。
- **可行性**：V1 高（感知栈旁路，不碰 VLA）；V2 中（主塔移植需重对齐）。
- **资源**：V1 ≤0.5 GPU 天 + 0.5 人周；V2 4×A100×1–2 天 + 1.5 人周。
- **步骤**：① 域内数据汇编（45+ Dex1 件 + DiverseManip + sim usds，全部公开 0 合规动作）；② 表征探针（BEV/OCG 线性探针 + 检测 mAP 基线）；③ V1 旁路编码器 + resize 鲁棒训练 {480,320,240}；④ V2 主塔域内继续预训练 + adapter 移植 + stage-1 短重对齐（条件于 V1 探针显著为正）；⑤ E19 感知回归门联测。
- **风险**：V2 对齐不足伤 VLA（表征探针前置门 + 渐进 adapter + 原塔回退）；域内数据与 32 任务仍有分布差（DiverseManip 是通用操作非赛题任务——探针先行验证）。
- **状态**：本轮立项 · V1 先行。

### P-25 DLT 蒸馏-吞吐闭环 DLT：Distillation-Latency Thesis（模型蒸馏）【本轮立项 · 本轮押注】
- **动机**：洞察 17；B20；F25 的 8 次去噪×4 图前向结构；F5 使 d_t 可测；P-22 的 EIE 归因直接给出 t_inf 占比——**蒸馏是 d_t 乘积链上最大的单一模型侧杠杆**。
- **差异**：头部方案 6B fp16 原样；VLA 蒸馏文献（TinyVLA/SmolVLA/MoE）均为「通用效率」视角，无人做「蒸馏后 $T_a^*$ 重标定」的闭环——本方案把蒸馏当**吞吐工程**而非单纯压缩，与 EIE 在命题 16 上咬合；2609.14146 首次系统警示「更快部署改变闭环行为」，本方案把该警示转成可证伪的评测门。
- **可行性**：步 1（步数蒸馏）高——只动推理步数、参数不动；步 2（容量蒸馏）中——4×A100×2 天在 LoRA/层剪枝口径下可行。
- **资源**：步 1 ≤1 GPU 天；步 2 4×A100×2 天 + 1.5 人周；与 DRG/OAI 训练轨合批。
- **步骤**：① E19 归因确认 t_inf 占比（前置门：t_inf<30% 则押注降级）；② 步数蒸馏 8→2→4 对照（教师 logits/流场蒸馏 + on-policy 状态）；③ 容量蒸馏学生 ~2B（层剪枝+蒸馏恢复）；④ 5 任务 × clean+扰动闭环对照（**golden replay 闭环而非离线损失**）；⑤ 蒸馏后重算 $T_a^*$ + 重跑 E19 + F5 实测 d_t 复核。
- **风险**：闭环行为退化（2609.14146 警示）——on-policy 蒸馏 + 闭环门 + 学生=教师回退；步数蒸馏在接触相位的精度损失（分相位 λ 标定复用，$T_{\rm contact}^{\max}$ 硬上限兜底）。
- **状态**：本轮立项 · **本轮最值得押注**（前置门：归因数据到手）。

### P-26 HRP 价值门控分层重规划 HRP：Hierarchical Re-Planning（分层规划）【本轮立项 · 含 P-17 归并】
- **动机**：洞察 18；B21；F26（WMA-0 Policy Enhancement 官方明码）+ F29（RobotSkills 分层范式背书）；SIG/SGP 启发式层的升级空间。
- **差异**：头部方案 flat chunk 盲执行；Hi Robot 式层级用外挂 VLM 规划器（单模型歧义+延迟），本方案用**模型内小头**（规划头+价值头同权重，合规干净）；价值打分双轨（WMA-0 前瞻 ∥ PHM 统计兜底）——不把增益押在 gated 资产可得性上。
- **可行性**：中高。分段监督与两个小头均轻量；风险在价值标签质量（分段内成功率从演示+PHM 统计来，样本量有限）。
- **资源**：≤0.5 GPU 天 + 1 人周；WMA-0 分支 0 边际成本（申请已排队）。
- **步骤**：① 演示自动分段（P-12 脚本）+ 价值标签构建；② 规划头/价值头训练（VLA 隐层上 LoRA 小头）；③ SGP 得分替换为 $V_\psi$ 排序（滞回+θ_V 门，BPM/DRT 接线）；④ WMA-0 可得则加前瞻分支对照；⑤ golden replay + 扰动集验证。
- **风险**：价值失准致误止损/误排序（校准门 + θ_V 保守初始化 + 关闭点=禁用价值门退回 SGP）；多价值源冲突（HRP 只产出候选+先验，**仲裁权仍在 VCR 滞回**——单一写者原则）。
- **状态**：本轮立项 · P-17 归并（ID 保留）。

### P-01…P-23 承接（关键增量摘录；完整规格见 R6 产物区）
- **P-22（深化）**：EIE 归因升级为 DLT 前置门（t_inf 占比 <30% 则押注降级）；蒸馏后 $T_a^*$ 重声明进跨评测轮迭代闭环。
- **P-19（深化）**：PHM hazard 统计兼作 HRP 价值头兜底标签源（第 6 消费点）。
- **P-17（归并）**：SGP 启发式得分 = HRP 价值头的无学习退化版；触发条件统一到 HRP 价值门（ID 保留，承 R4/R5/R6 归并先例）。
- **P-12（深化）**：切分脚本复用为 HRP 分段监督管线。
- **P-23（深化）**：WMA-0 gated 申请升级为 HRP 前瞻分支的候选资产（F26 双功能确认后用途从「想象力增广」明确为「候选打分」）。
- **P-21/P-18/P-08/P-16/P-01–P-04/P-07/P-09/P-11/P-13–P-15/P-20**：维持 R6 状态。
- 其余 P-05（G5 门）/P-06/P-10 维持并入状态。

**修剪记录（第 7 轮）**：无删除；P-17 归并入 P-26（启发式→价值门控升级，ID 保留）。本轮为「内部边界打开」增量轮：表征、容量、粒度三个正交内部自由度；VEG-V1/DLT/HRP 全部零 arm/grip 通道写入。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 20–22、命题 19–22；定义 1–19 与命题 1–18 承第 1–6 轮）

### 定义 20（域对齐表征与移植误差）
编码器 $E_0$（原塔）与域内表征 $E_S$（VEG 产物），移植算子 $G$（adapter/重对齐）作用于 VLA 主干 $f$；表征误差 $\epsilon_{\rm rep}=\sup_{x\in\mathcal{D}_{\rm eval}}\|f(E_S(x))-f(E_0(x))\|$；下游不变量由感知回归门（BEV/OCG 指标 + golden replay 成功率）显式测量。resize 鲁棒性 $\epsilon_{\rm rep}(r)$ 定义在分辨率档 $r\in\{480,320,240\}$ 上（VEG 特有维度：对 $r$ 的一致性）。

### 定义 21（容量-延迟-成功三元组与蒸馏前沿）
学生配置 $s$（步数 $n_{\rm denoise}(s)$、参数量 $|s|$）⟹ 延迟 $d_t(s)=t_{\rm net}+t_{\rm queue}+t_{\rm inf}(s)$、吞吐 $\Theta(s)$（定义 18 以 $d_t(s)$ 代入，$T_a$ 按命题 16 重解）、成功率 $\pi(s)$。评测分 $J(s)=w_1\pi(s)+w_2\bar{k}(s)$（F13 双通道：成功率 × 步骤分）；蒸馏前沿 $\mathcal{F}=\{(\pi(s),\Theta(s))\}_s$，选型=前沿上 $J$ 最大化点。

### 定义 22（子目标候选与价值门控）
规划头 $\Pi_\theta(b_t,\ell)\to\{v_1,\dots,v_K\}$（候选子目标），价值头 $V_\psi(v\mid M_t,\mathrm{ctx})$（标签=分段内成功率/耗时，源=演示分段 + PHM hazard 统计；可选 WMA-0 前瞻分支）。承诺规则：执行 $v$ 当且仅当 $\max_k V_\psi(v_k)\ge\theta_V$（滞回）；低于阈进 BPM 止损、失败接 DRT 重试集（方位∪位形承 R6）。HRP 输出仅为 ctx/frontier 先验，**仲裁权在 VCR 滞回（单一写者）**。

### 命题 19（表征移植稳定性界）
若 VLA 决策对嵌入 $L$-Lipschitz 且 $E_S$ 经门后 $\epsilon_{\rm rep}\le\epsilon$，则逐点成功概率变化 $\le L\epsilon$（一阶稳定性类，承 SGP 误剪上界的论证风格）；$E_S=E_0$ ⟹ 变化为 0（关闭点）。$\epsilon_{\rm rep}$ 由定义 20 的门显式测量而非假设。∎

### 命题 20（蒸馏-节拍闭环与盈亏平衡）
(i) 吞吐单调：$\partial\Theta/\partial \hat d_t<0$（命题 16 直接推论）⟹ 蒸馏降 $t_{\rm inf}$ 必增 duty。(ii) 闭环二阶收益：$\partial u^*/\partial\hat d_t>0$ ⟹ 蒸馏后 $u^*$ 下降、chunk 变短、反应性提升——DLT 与 EIE 的杠杆相乘而非相加。(iii) 启用条件（盈亏平衡）：$w_2\,\Delta\bar{k}(s)\ \ge\ w_1\,\Delta\pi_{\rm loss}(s)$，两侧均由 E21 闭环对照测量（承 2609.14146：离线指标不计入）。(iv) 零等价：$s=$ 教师（步数与参数不动）⟹ $d_t,\pi,\Theta$ 逐点相等。∎

### 命题 21（价值门控止损的时间界）
设校准误差 $\sup_v|V_\psi(v)-P({\rm success}\mid v)|\le\delta_{\rm cal}$（E23 测量）。误止损的期望损失 $\le\delta_{\rm cal}\cdot c_{\rm restart}$，漏止损的期望节省 $\ge(\hat P_{\rm fail}-\theta_V)c_{\rm stuck}$；净收益为正当且仅当 $\delta_{\rm cal}$ 低于门（承 P-19/BPM 预测止损盈亏平衡结构）；候选排序的悔界 $\le$ 排序误差 × 单次错误子目标的恢复成本（承 P-17 误剪上界结构，P-17 归并后由本命题接力）。关闭点：价值门禁用 ⟹ 退回 SGP 启发式排序（R6 行为）。∎

### 命题 22（零等价元命题 v7）
在关闭点组合 $u^0_7=\{E_S=E_0;\ s={\rm teacher};\ {\rm 价值门禁用}\}$ 下，SC2M-7 运行时决策函数与 SC2M-6 逐点相等；golden replay 在 $u^0_7$ 配置下输出 hash 与 R6 版本逐位相等（抽查门）。∎

### 命题 1–18（承第 1–6 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益（P-08）、对象中心不变性（P-09）、CAS/AGC/安全末位与零门控等价（P-13–P-16）、SGP 误剪上界（P-17，归并后由命题 21 接力其决策规则）、模糊测试统计界（P-18）、hazard 折减与预测止损（P-19）、多样化重试（P-20）、WBH 安全与增益（命题 15）、EIE 最优 chunk（命题 16）、OAI 供给门（命题 17）、零等价元命题 R6 版（由命题 22 接力）。全部维持；**命题 7 连续第三轮零重证**（本轮无新 arm/grip 写者——VEG 感知旁路/离线、DLT 离线、HRP 前置管线只写 ctx）。

## 6. 本轮最大风险

**一句话**：DLT 的全部收益押在「t_inf 占比高」与「蒸馏不伤闭环」两个经验前提上——前者由 E19/EIE 归因可测（<30% 则押注降级，风险可控），后者正是 2609.14146 系统证明的「离线好≠闭环好」陷阱，因此 E21 必须以 golden replay 闭环 + F5 实测 d_t 为唯一裁决门、以「学生=教师」为零等价回退；VEG-V2 与 HRP 分别以表征探针、价值校准门为前置门，全部默认关闭点运行——三个新轴没有一个把「必须成功」押注在未证实机制上。

## 7. 外部信息来源

1. **本轮新增**（检索日期均为 2026-12-05）：
   - HF API api/models/unitreerobotics/UnifoLM-WMA-0-Base（gated:auto 复核、siblings、downloads=0）
   - HF api/models/unitreerobotics/UnifoLM-WLA-1.0-Base（gated:False）+ resolve/main/config.yaml 全文（QwenMMDiT/DiT-L/4×4 去噪/action_horizon 30/projector 120）
   - github.com/unitreerobotics/unifolm-world-model-action README（WMA-0 双功能：仿真引擎 + Policy Enhancement；DiverseManip 256/128 公开件）
   - HF API api/datasets?author=unitreerobotics（45+ G1_Dex1_* 单任务件、G1_WBT_SMPL_Brainco_*、usds 2026-12-03，全公开）
   - GitHub API orgs/unitreerobotics/repos（unitree_robotskills 2026-12-04、unitree_rl_mjlab 2026-12-05 等）
   - raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（关键行复读，@edd0a1c9 未变）
   - export.arxiv.org API：2302.12766 / 2409.12514 / 2502.19417 / 2506.07639 / 2506.01844 / 2609.14146 / 2610.30732
   - unibot.unitree.com（HTTP 567 WAF 持续）
2. **承前**：F1–F22 及全部前轮来源（规则手册 §1–§2.2 feishu、HF collections、uni_calib、unifolm-wla README @0a1aa87b），检索日期 2026-12-05 同日早前。
3. **理论锚点**（公开文献，仅作方法定位）：Voltron（2302.12766）语言驱动表征；TinyVLA（2409.12514）/SmolVLA（2506.01844）/SmolVLA-MoE（2610.30732）VLA 效率化；2609.14146 成功-延迟闭环分析；Hi Robot（2502.19417）/Fast ECoT（2506.07639）层级化与延迟；ZMP/一致性蒸馏/DAgger 为标准结果。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R7 产物：SC2M-7 = SC2M-6 ⊕ VEG ⊕ DLT ⊕ HRP（表征边界 + 容量边界 + 粒度边界）

> **灵感循环**：视觉编码器 / 模型蒸馏 / 分层规划（session r1 · 第 7 轮）
> **算法名称**：SC2M-7（SC2M-6 的内部边界打开增量：主链与三外部边界层规格不变，叠加三个内部层——**表征边界 VEG**（域对齐视觉编码器移植：V1 感知旁路档 + V2 主塔档）、**容量边界 DLT**（蒸馏-吞吐闭环：去噪步数蒸馏→VLM 容量蒸馏→$T_a^*$ 重声明）、**粒度边界 HRP**（价值门控分层重规划：规划头+价值头模型内小头，P-17 归并））
> **核心思想**：SC2M-6 把外部空间/时间/数据边界变成决策变量，SC2M-7 把**模型内部结构**变成决策变量——F24/F25 证明底座开源到配置文件级（同构铁证），榜单差异只能来自表征（用什么视觉特征）、容量（花多少算力换延迟）、粒度（chunk 之上有没有决策层）三个配置之外的自由度。DLT 与 EIE 在 $d_t$ 上闭环（命题 20：杠杆相乘）。全部新组件带零等价回退（命题 22）；零 arm/grip 写者（命题 7 连续第三轮零重证）。
> **对接赛事**：Unitree UniBot-V1。F1–F22 承前；F23–F32 本轮新增（2026-12-05 第三遍复核）：F23 WMA-0 gated:auto 复核、F24 WLA-1.0-Base 全权重非 gated、F25 config.yaml（8 次去噪×4 图前向）、F26 WMA-0 双功能（Policy Enhancement）、F27 DiverseManip 256/128 公开件、F28 45+ Dex1 公开件、F29 RobotSkills 分层范式、F30 提交模板逐条复读一致、F31 官网 WAF 无新信号、F32 文献锚点（含 2609.14146 成功-延迟闭环警示）。

---

## 0. 赛事事实 → 设计决策映射（第 7 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F24/F25 config.yaml：QwenMMDiT、DiT-L 流匹配 16×32、`4×4=8` 次去噪前向、4 图 VLM、action_horizon 30 | DLT 的蒸馏对象与前向成本模型；t_inf 主导从假设升级为有据推断；$T_a$ 域上限 30（EIE 的 $T_a^*$ 搜索域修正） |
| F26 WMA-0 双功能（仿真引擎 + Policy Enhancement） | HRP 前瞻分支的官方依据：世界模型候选打分不是我们的发明，是官方开源件的明码功能 |
| F23 WMA-0 gated:auto + downloads=0 | 前瞻分支只能双轨：PHM 统计价值头兜底，WMA-0 可得性不押注 |
| F27/F28 域内公开数据自持（45+ Dex1 件 + DiverseManip 256/128 + sim） | VEG 的合规燃料 0 成本可得；DiverseManip 低分辨率变体与 EIE resize 档天然对齐 |
| F29 RobotSkills（agent-over-skills，非本赛平台） | 分层范式官方背书（理念参考）；合规路线选模型内小头而非外挂 LLM |
| F30 提交模板复读一致（commit @edd0a1c9 未变） | P-22 旋钮面/WBH pivot 通道前提全部维持；跨轮迭代计划不变 |
| F32 2609.14146（更快部署改变闭环行为） | E21 裁决门设计：golden replay 闭环 + F5 实测为唯一标准，离线损失不入门 |
| F5 延迟计入展示 + F13 双通道计分 | DLT 盈亏平衡（命题 20-iii）两侧均可测量；$J(s)$ 可计价 |

## 1. 系统总览（SC2M-7）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 × 180s）
   │  obs（按 metadata 声明传输）：4×RGB(原生 480×640，可 resize) + 双臂 7-DOF
   │     + EE pose + 夹爪(1ch) + lower_body[15] + language；串行 get_action（chunk 末才再次调用）
   ▼
┌──────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 + 三外部边界层 + 三内部边界层 · 单模型合规）────────────┐
│  ws worker ×N（per-port 隔离 + 180s 预算计时器，模块 F）                                                      │
│  [A] 自标定与典范化 〔R5〕  [B] 感知闭环 10Hz → M_t  ← ★VEG-V1：域内旁路编码器喂检测栈〔R7〕                    │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                                        │
│  │ [M] PHM 监视 → m10（+d̂_t→EIE、hazard 统计→HRP 价值兜底）〔R5/R7〕  │                                        │
│  │ [P-h] HRP：Π_θ 候选 + V_ψ 价值门控（θ_V 滞回）→ SGP'/BPM' 先验〔R7〕│  ★P-17 启发式得分被 V_ψ 排序替换       │
│  │ [P-f] SGP'(V_ψ 排序) → BPM'(θ_V 止损接线)            〔R5 骨架不变〕│                                        │
│  └────────────────────────┬──────────────────────────────────────┘                                        │
│                           ▼                                                                                  │
│  [C] VLA：WLA-Base ⊕ Δ_task ⊕ GRC 条件路径                    〔R4，不变〕                                 │
│      ★DLT：VLM 塔域内(VEG-V2)/蒸馏学生、去噪步数 n_den↓8→2、T_a* 重声明〔R7〕                                │
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                                        │
│  │ [P-a] CCM → LCM → AGC → CAS(安全末位)                〔R4，零变更〕│                                        │
│  └────────────────────────┬──────────────────────────────────────┘                                        │
│                           ▼                                                                                  │
│  [H''] VCR：m1–m11 → 滞回仲裁（HRP 只供先验，仲裁权在此）→ ρ1–ρ9 + DRT〔R5/R6〕                               │
│  [W] WBH 位形规划器：pivot 写入（语义探针前置门）〔R6〕                                                        │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper + pivot[7]（WBH 激活时非零）

离线（不占运行时）：
┌──── DLT 蒸馏面（P-25，本轮押注） ────┐  ┌──── VEG 表征面（P-24） ────┐  ┌──── HRP 训练面（P-26） ────┐
│ 教师=6B 基线；学生两步：              │  │ 域内数据汇编（45+ Dex1 件） │  │ 演示自动分段（P-12 脚本）   │
│ ①步数蒸馏 8→2（流场蒸馏+on-policy）  │  │ 表征探针（BEV/OCG/mAP）    │  │ Π_θ/V_ψ 小头训练（LoRA）   │
│ ②容量蒸馏 6B→~2B（剪枝+蒸馏恢复）    │  │ V1 旁路编码器+resize 鲁棒  │  │ 价值标签=分段成功率/耗时    │
│ golden replay 闭环门 + T_a* 重声明   │  │ V2 主塔移植（探针门后）     │  │ WMA-0 前瞻分支（gated 双轨）│
└──────────────────────────────────────┘  └────────────────────────────┘  └────────────────────────────┘
（EIE 工程面 P-22、OAI 供给面 P-23、WBH 离线面 P-21 承 R6 不变）
```

## 2. 模块规格

### 模块 P-v（新增）：VEG 域对齐表征移植器
| 项 | 规格 |
|---|---|
| V1 旁路档 | 域内小编码器/微调检测栈，仅供 BEV/OCG（P-02/P-09）消费，经 frontier token/ctx 间接喂 VLA——**零 VLA 重训、零通道写入**；resize 鲁棒训练在 {480,320,240} 档（与 EIE 旋钮联动） |
| V2 主塔档 | Qwen-VL 视觉塔域内继续预训练（Voltron 式语言驱动目标 + 域内 SSL）→ adapter 渐进移植 → stage-1 短重对齐；**前置门=V1 探针显著为正** |
| 数据 | org 公开件自持：45+ G1_Dex1_\* 单任务件 + DiverseManip_{Dual,Single}_{256,128} + unitree_sim_isaaclab_usds（F27/F28，全部 gated:False，0 合规动作） |
| 门 | 表征探针（BEV/OCG 线性探针 + 检测 mAP ≥ 基线）+ golden replay 成功率 ≥ 基线−0.5pp + resize 档位矩阵联测（E19） |
| 关闭点 | $E_S=E_0$（保留原塔）⟹ SC2M-6 逐点相等 |
| 成本 | V1 ≤0.5 GPU 天 + 0.5 人周；V2 4×A100×1–2 天 + 1.5 人周 |

### 模块 P-d（新增）：DLT 蒸馏-吞吐闭环治理器
| 项 | 规格 |
|---|---|
| 前置门 | E19/EIE 的 d_t 三段归因：t_inf 占比 <30% ⟹ 押注降级（只做步数蒸馏小步试探） |
| 步 1 步数蒸馏 | 去噪步数 8→2（渐进/一致性蒸馏，教师流场/ logits 监督；参数不动）——t_inf 削减立竿见影，风险最低 |
| 步 2 容量蒸馏 | VLM 6B→~2B（层剪枝 + 蒸馏恢复，TinyVLA/SmolVLA 路线；DiT-L 动作头保留）；需 stage-1 |
| 蒸馏数据 | 32k 演示 + **on-policy 状态**（golden replay 轨迹上采样，DAgger 式防分布漂移） |
| 闭环 | 蒸馏后 $d_t\downarrow$ ⟹ 命题 16 重解 $u^*$（chunk 变短、反应性提升）⟹ EIE 跨评测轮重声明 $T_a^*$；F5 实测复核 |
| 裁决门 | **golden replay 闭环 + F5 实测为唯一标准**（2609.14146：离线损失不入门）；clean ≤1pp 且 duty 净增 >0 才启用 |
| 关闭点 | $s=$ 教师（步数与参数不动）⟹ 逐点相等 |
| 成本 | 步 1 ≤1 GPU 天；步 2 4×A100×2 天 + 1.5 人周（与 DRG/OAI 合批） |

### 模块 P-h（新增）：HRP 价值门控分层重规划器
| 项 | 规格 |
|---|---|
| 结构 | VLA 隐层上 LoRA 小头：规划头 $\Pi_\theta$（候选子目标 k 个）+ 价值头 $V_\psi$；**模型内，单模型合规**（不外挂 LLM） |
| 标签 | 演示自动分段（P-12 脚本）→ 分段内成功率/耗时；PHM hazard 统计补充（兜底源）；WMA-0 前瞻分支（gated，可得则加） |
| 推理 | 子目标边界：$\Pi_\theta$ 提候选 → $V_\psi$ 排序（替换 SGP 启发式得分，P-17 归并）→ 低于 $\theta_V$ 进 BPM 止损、失败接 DRT 重试集 |
| 仲裁 | HRP 只产出候选+先验（写 ctx/frontier token，A3/A4），**仲裁权在 VCR 滞回（单一写者原则）** |
| 关闭点 | 价值门禁用 ⟹ 退回 SGP 启发式排序（R6 行为） |
| 成本 | ≤0.5 GPU 天 + 1 人周 |

### 承接模块
A/B/C/F/I'/L/P-a：R5/R6 规格零变更；SGP'/BPM'/PHM/VCR 承 R6（PHM 消费点 +1：hazard 统计→HRP 兜底；VCR 仲裁语义显式化）；EIE/OAI/WBH 离线面承 R6；E-pivot 维持 E18 收编。

## 3. 伪代码（VEG / DLT / HRP / 主策略）

```python
# ===== 表征边界：VEG 移植器（模块 P-v）=====
class VegGraft:
    def probe(self, enc):                    # 表征探针（前置门）
        return {"bev_iou": ..., "ocg_ap": ..., "map": ...}
    def train_v1_bypass(self, domain_data):  # V1：感知栈旁路（零 VLA 重训）
        enc = ssl_pretrain(domain_data, resize_robust=[480, 320, 240])
        return enc if self.probe(enc) >= BASELINE else None
    def graft_v2(self, vla, domain_data):    # V2：主塔渐进移植（探针门后）
        if self.probe(self.v1) - BASELINE < EPS_POSITIVE:
            return vla                       # 门不过 ⟹ 原塔（关闭点）
        tower = domain_continue_pretrain(vla.vision_tower, domain_data)
        vla = adapter_progressive_graft(vla, tower)   # adapter 渐进
        return stage1_short_realign(vla, alpha_ext=0)  # OAI 关闭点下短重对齐

# ===== 容量边界：DLT 治理器（模块 P-d）=====
class DltGovernor:
    def gate(self, dt_stats):                # 前置门：t_inf 占比
        return dt_stats.inf_share >= 0.30
    def distill_steps(self, teacher, replay_states, n_target=2):
        # 渐进/一致性蒸馏：8→2 去噪步，教师流场监督，on-policy 状态
        return progressive_distill(teacher, replay_states, n_target)
    def distill_capacity(self, teacher, replay_states, target=2e9):
        return prune_and_recover(teacher, target, dagger=replay_states)  # 步 2
    def decide(self, student, teacher, gate_meta):
        J_s = closed_loop_score(student, golden_replay, f5_latency=True)  # 唯一裁决
        J_t = closed_loop_score(teacher, golden_replay, f5_latency=True)
        if J_s.clean_drop > 1.0 or J_s.duty_gain <= 0:
            return teacher                   # 门不过 ⟹ 学生=教师（零等价）
        gate_meta["T_a*"] = resolve_u_star(dt_after(student))  # 命题 16 重解
        return student

# ===== 粒度边界：HRP 重规划器（模块 P-h）=====
class HrpReplanner:
    def propose(self, ctx, M, lang):
        return self.pi_head(ctx.belief, lang)            # k 个候选子目标
    def value(self, cand, ctx):
        v = self.v_head(cand, ctx.M, ctx)                # 模型内价值头
        if self.wma_available():                          # 双轨：gated 可得才加
            v += self.wma_lookahead(cand, ctx)            # F26 Policy Enhancement
        return v
    def on_boundary(self, ctx, sgp_candidates):
        if not self.enabled:                              # 关闭点：退回 SGP
            return sgp_candidates.best_by_heuristic()
        ranked = sorted(sgp_candidates, key=lambda v: -self.value(v, ctx))
        if self.value(ranked[0], ctx) < self.theta_V:     # 价值门
            return ctx.bpm.stop_loss(ranked[0])           # → BPM 止损/DRT
        ctx.frontier_token = ranked[0].token              # 只写 ctx（A3/A4）
        return ranked[0]

# ===== 主策略（SC2M-7）=====
class SC2M7Policy(SC2M6Policy):
    def get_action(self, obs):
        ctx = self.ctx()
        M = self.maps[ctx.pid].latest()                   # VEG-V1 域内编码器供检测栈
        g = self.sig.update(obs.language, M)
        ctx = self.phm.tick(ctx, self.verifier.drain_events())
        ctx = plan_front(ctx, g, self.scores[ctx.pid],
                         hrp=self.hrp)                    # ★V_ψ 排序/θ_V 门进 SGP'/BPM'
        stage, mode, conf = self.verifier(M, obs, ctx)
        if ctx.at_safe_boundary() and self.wbh.pending(ctx):
            chunk = self._posture_chunk(self.wbh.on_safe_boundary(ctx, ...))
        elif mode != "ok" and self._hyst_ok(stage, mode) \
           and ctx.retries[stage] < 2 and ctx.t_rem > 40:
            chunk = self._recovery_chunk(...)
        else:
            chunk = self.vla.act(obs, M, ctx.frontier_token,
                                 n_denoise=self.dlt.n_denoise,   # ★蒸馏学生/步数
                                 speed=ctx.speed)
        chunk, events = self.pipeline.run(chunk, ctx)     # 后置管线（R4 零变更）
        self.verifier.register(events)
        return self._pack(chunk)                          # metadata 由 EIE 声明（含 T_a*）
```

## 4. 形式化要点（定义 20–22、命题 19–22 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7（安全末位）连续第三轮零重证**：VEG-V1 为感知旁路（不改 VLA 输出路径）、VEG-V2/DLT 为离线训练面；HRP 在前置管线只写 ctx/frontier token（A3/A4）；后置管线与 CAS 安全末位零变更。
- **命题 19（移植稳定性）**：$\epsilon_{\rm rep}$ 由探针门显式测量；$L$-Lipschitz 假设下成功变化 ≤ $L\epsilon$；原塔=关闭点。
- **命题 20（蒸馏-节拍闭环）**：$\partial\Theta/\partial\hat d_t<0$（吞吐单调增）+ $\partial u^*/\partial\hat d_t>0$（chunk 重解下降）⟹ DLT×EIE 杠杆相乘；启用条件 $w_2\Delta\bar{k}\ge w_1\Delta\pi_{\rm loss}$ 两侧由 E21 闭环实测；学生=教师=零等价。
- **命题 21（价值门控时间界）**：净收益为正当 $\delta_{\rm cal}$ 低于校准门；误止损损失与漏止损节省显式对偶；关闭点=退回 SGP（R6 行为）。
- **命题 22（元命题 v7）**：$u^0_7=\{E_S=E_0;\ s={\rm teacher};\ {\rm 价值门禁用}\}$ 下 SC2M-7 ≡ SC2M-6 逐点相等，golden replay hash 抽查（承 R5/R6 抽查门）。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| VEG-V1 旁路 | 检测栈前向 ≤2ms/帧（与 P-09 同量级，计入既有 10Hz 感知闭环） |
| VEG-V2 / DLT | 0（离线训练面；学生推理更快，d_t 本身下降） |
| HRP 规划头/价值头 | O(k) 头前向 <1ms/边界（边界频度低，均摊 ≈0） |
| SGP'/BPM'/PHM/后置管线 | 承 R5/R6：<1.5ms/chunk 不变 |

## 5. 实验设计（E1–E20 承前；新增 E21–E23）

### E21 DLT 蒸馏-吞吐闭环（本轮第一优先级；前置门=E19 归因）
(a) t_inf 占比确认（E19/EIE 三段归因；<30% ⟹ 押注降级为步数小步试探）；(b) 步数蒸馏 8→2（教师流场监督 + golden replay on-policy 状态）；(c) 容量蒸馏学生 ~2B（剪枝+恢复）；(d) **闭环裁决**：5 任务 × clean+扰动，golden replay 成功率 + F5 实测 d_t（离线损失不入门，承 2609.14146）；(e) 蒸馏后 $T_a^*$ 重解 + E19 重跑 + $T_{\rm contact}^{\max}$ 硬上限复核。判定门：clean ≤1pp 且 duty 净增 >0；不过 ⟹ 逐级回退（容量蒸馏→仅步数→教师）。

### E22 VEG 域对齐表征（V1 先行）
(a) 域内数据汇编与许可自检（全公开件，0 合规动作，审计表入 G5 材料备用）；(b) 表征探针基线（BEV/OCG 线性探针 + 检测 mAP）；(c) V1 旁路编码器 + resize 鲁棒训练 {480,320,240}；(d) V1×E19 联测（resize 档位矩阵：VEG 表征是否解开 320/240 档的感知回归死结）；(e) V2 主塔移植（探针显著为正后）：adapter 渐进 + stage-1 短重对齐 + golden replay 成功率门。判定门：探针 ≥ 基线、golden replay ≥ 基线−0.5pp；不过 ⟹ 原塔。

### E23 HRP 价值门控分层
(a) 演示自动分段 + 价值标签构建（分段成功率/耗时 + PHM hazard 统计）；(b) Π_θ/V_ψ 小头训练（≤0.5 GPU 天）；(c) 校准测量 $\delta_{\rm cal}$（ECE 于 held-out 分段）；(d) golden replay + 扰动集：止损时间节省 − 误止损损失 > 0 且 clean ≤1pp；(e) WMA-0 可得性复查（gated:auto，申请中）⟹ 可得则加前瞻分支对照（F26 Policy Enhancement 复现）。判定门：$\delta_{\rm cal}$ 低于门且净收益为正；不过 ⟹ 价值门禁用（退回 SGP）。

### 承接
E8（CAS replay）、E9（SIG 绑定）、E10（AGC 小物体）、E11/E15（AMP 矩阵+模糊测试）、E12（LCL 等价门）、E14（DRG 训练轨）、E16（PHM 校准，+HRP 标签联动）、E17（DRT 多实例）、E18（WBH 语义探针）、E19（EIE 归因，+DLT 前置门）、E20（OAI 对照，+WMA-0 时效记录）。

## 6. 资源预算（第 7 轮增量）

| 项 | 量 |
|---|---|
| DLT（步 1 步数蒸馏 + 步 2 容量蒸馏 + 闭环对照） | 步 1 ≤1 GPU 天；步 2 4×A100×2 天 + 1.5 人周（与 DRG/OAI 合批） |
| VEG（V1 旁路 + V2 主塔档） | V1 ≤0.5 GPU 天 + 0.5 人周；V2 4×A100×1–2 天 + 1.5 人周（条件立项于探针门） |
| HRP（分段+小头+校准） | ≤0.5 GPU 天 + 1 人周 |
| 运行时延迟 | VEG-V1 ≤2ms/帧（既有感知闭环内）；HRP <1ms/边界；DLT 目标为降 t_inf 本身 |

## 7. 创新点状态表（跨轮维护 · 第 7 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | (ε_R,ε_t) 实测 + 维护窗口联调 |
| P-02 | BEV 语义地图 | 深化 | 字段接口冻结（VEG-V1 消费方联测） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → DRG/OAI 数据 → stage-2 GRC（+DLT 学生载体） |
| P-04 | 3D 一致增广 | 已并入 P-18 训练轨 | E14 |
| P-05 | 评测数据飞轮 | 归并 G5 触发 | §5 条款原文（与 P-23 同门） |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot→E18） | 立项 | E18 收编 |
| P-08 | VCR（m1–m11, ρ1–ρ9） | 深化 | E5 + m11 统计 |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6/E22 联测 |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学（+部署面） | 深化 | E7 dry-run + 部署区域 A/B |
| P-12 | SIG（+κ 传播） | 深化 | 切分脚本 → HRP 分段管线复用 |
| P-13 | AGC | 深化 | v0 挖掘 + E10 |
| P-14 | CAS | 深化 | E8 |
| P-15 | AMP 动作中间件管线 | 深化 | E15 模糊测试 |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12（+VEG-V2/DLT 权重合并口） |
| P-17 | SGP 得分贪心调度 | **归并 P-26** | 由 HRP 价值门接力（ID 保留） |
| P-18 | DRG 域随机化程序 | 深化 | oracle 三件套 + E15/E14 |
| P-19 | PHM 在线风险预测 | 深化（+HRP 兜底标签） | 特征管线 + E16 |
| P-20 | DRT 差异化重试定位 | 深化（方位∪位形） | 实例记忆 + E17 |
| P-21 | WBH 全身微位形 | 立项 · 前置门未决 | URDF/仿真 + 语义探针（E18） |
| P-22 | EIE 吞吐经济学 | 深化（上轮押注 → DLT 前置门） | d_t 归因 + E19（+T_a 域上限 30 修正） |
| P-23 | OAI 资产分级供给 | 条件立项（G5） | 审计表 + gated 申请 + E20 |
| P-24 | VEG 域对齐表征移植 | **本轮立项** | V1 旁路先行 + 探针（E22） |
| P-25 | DLT 蒸馏-吞吐闭环 | **本轮立项 · 押注** | 归因门 + 步数蒸馏 + E21 |
| P-26 | HRP 价值门控分层重规划 | **本轮立项（含 P-17 归并）** | 分段标签 + 校准门（E23） |

## 8. 风险表（新增 R-V127–R-V129；R-V101–126 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V127 | DLT 闭环行为退化（2609.14146：更快部署改变闭环行为；离线好≠闭环好） | on-policy 状态蒸馏（DAgger 式防漂移）+ golden replay 闭环+F5 实测为唯一裁决门 + 分相位 $T_{\rm contact}^{\max}$ 兜底 + t_inf<30% 押注降级 | 逐级回退：容量蒸馏→仅步数→教师（零等价） |
| R-V128 | VEG-V2 主塔对齐不足伤 VLA；域内数据与 32 任务分布差 | 表征探针前置门 + adapter 渐进移植 + resize 档位矩阵联测（E19 联动） | V1 旁路档独立成立；原塔关闭点 |
| R-V129 | HRP 价值失准致误止损/误排序；多价值源（PHM/SGP/WMA-0）冲突 | 校准门 $\delta_{\rm cal}$ + θ_V 保守初始化 + HRP 只产出先验、**仲裁权在 VCR 滞回（单一写者）** + WMA-0 分支双轨不押注 | 价值门禁用 ⟹ 退回 SGP 启发式（R6 行为） |
| （承）R-V124–126 | pivot 语义 / EIE 归因 / OAI gated | 同 R6（E18/E19/E20 门） | 同 R6 零等价关闭点 |
| （承）R-V112 | §5 条款未核实 | G5 统一门 | 双轨预备 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-25 DLT 蒸馏-吞吐闭环**——F25 config.yaml 给出 t_inf 主导的直接证据（8 次去噪×4 图前向），EIE 归因（F5 可测）使收益可预期可复核，命题 16 使蒸馏后 $T_a^*$ 自动重解（DLT×EIE 杠杆相乘），2609.14146 把最大风险（闭环退化）转化成可证伪的评测门，学生仍是单模型合规、回退只需一个 flag——在同构底座（F24/F25）下，「把 6B 的延迟花得更值」是头部方案最不可能已有、而我们证据链最完整的一步；次级押注 P-24-V1（零 VLA 重训的感知旁路，与 resize 旋钮联动的即期收益）。

## 10. 来源（检索日期 2026-12-05；F1–F22 承同日早前轮次）

1. HF API api/models/unitreerobotics/UnifoLM-WMA-0-Base（gated:auto、siblings、downloads=0）+ UnifoLM-WLA-1.0-Base（gated:False）
2. https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/resolve/main/config.yaml（QwenMMDiT / DiT-L / num_inference_timesteps 4 × repeated_diffusion_steps 4 / action_horizon 30 / projector input_dim 120）
3. https://github.com/unitreerobotics/unifolm-world-model-action README（WMA-0 双功能：Simulation Engine + Policy Enhancement；G1_Dex1_DiverseManip_{Dual,Single}_{256x256,128x128} 公开件）
4. HF API api/datasets?author=unitreerobotics（45+ G1_Dex1_\* 件 2026-11 批量、G1_WBT_SMPL_Brainco_\*、unitree_sim_isaaclab_usds 2026-12-03，全 gated:False）
5. GitHub API api/orgs/unitreerobotics/repos（unitree_robotskills 2026-12-04 / unitree_rl_mjlab 2026-12-05 / unibot_submission @edd0a1c9 未变）
6. https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md（metadata 三旋钮/pivot[7]/lower_body[15] 复读一致）
7. https://unibot.unitree.com（HTTP 567 WAF 持续，无榜单新信号）
8. export.arxiv.org API：2302.12766（Voltron）/ 2409.12514（TinyVLA）/ 2502.19417（Hi Robot）/ 2506.07639（Fast ECoT）/ 2506.01844（SmolVLA）/ **2609.14146（成功-延迟闭环分析，2026-09-12）** / 2610.30732（SmolVLA-MoE，2026-10-22）
9. 承前来源：规则手册 §1–§2.2（feishu）、HF collections、unifolm-wla README @0a1aa87b、uni_calib v0.2.1（承 R1–R6）
10. 理论锚点（公开文献）：一致性蒸馏/渐进蒸馏、DAgger、ECE 校准、Lipschitz 稳定性论证为标准结果
<!-- ARTIFACT:END -->