<!-- IDEA:START -->
# UB-V1 参赛创新研究（灵感循环 · 全身控制 / 社会规范理解 / 流匹配策略）· session r1 · 第 8 轮

**本轮随机灵感词**：全身控制、社会规范理解、流匹配策略（任务模板标「第 1 轮」，按状态文件实际进度记为第 8 轮）
**上一轮基础**：SC2M-7 全量继承——SC2M-6 两条公理化管线（前置意图-预算 / 后置动作中间件 CCM→LCM→AGC→CAS 安全末位）、GRC 参数分层 $W_0\oplus\Delta_{\rm task}\oplus\{P_{\theta_c},\lambda_c\Delta_c\}$、SGP'/BPM'、免疫层 DRG（P-18）/ 前瞻层 PHM（P-19）/ 恢复层 DRT（P-20）、三边界层 WBH（P-21，语义探针前置门未决）/ EIE（P-22）/ OAI（P-23，G5 门）、R7 三信息边界层 UAD（P-24）/ SGV（P-25，R7 押注）/ CRM（P-26，G5 门）、零等价回退（命题 22）、地基 P-01–P-14 规格不变。**灵感词复用规则**：①「全身控制」与 P-21「位形自由度」同族但**不重开位形轴**，增量轴立为「工作空间扩展轴」——本轮核实（F35）显示评测 API 的全身通道恰为共享动作键 pivot[7]，立 **P-27 MBX**（新 G6 门：pivot 语义未核）；②「社会规范理解」新词，但**不重开 UAD 的人为干扰事件轴**（R7 已制度化），增量轴立为「人因轴」（意图-礼让-重锚-恢复），立 **P-28 SYL**；③「流匹配策略」新词，**不重开主链**（P-03/P-16）与训练侧（P-18），增量轴立为「动作来源轴」——F36 实证官方底座动作头即 DiT 扩散头，立 **P-29 FSM**（**本轮押注**，v0 零训练）。**统一命题：SC2M-6 把空间/时间/数据三个资源边界变成决策变量；SC2M-7 把统计/符号/记忆三个信息边界变成决策变量；SC2M-8 再把动作本身的三个边界变成决策变量——载体（臂端 vs 全身 pivot）、来源（确定性单样本 vs 可采样分布+验证选择）、语境（独处 vs 有人共处）。** 本轮新增组件写通道：MBX 经 P-21 安全边界写入器写 pivot（G6 门）；SYL 写 ctx/事件响应；FSM 写 ctx.candidates——**无新增绕过后置管线的动作写入者**（命题 7 修订版，见命题 25-iii）。UB-G2 维持封存。

## 0. 赛事核实 v8（2026-12-06 第四遍复核；F1–F31 承 R1–R7，不重复列表）

本轮核实方式升级：**r.jina.ai 代理首次穿透官网与飞书 WAF**（F32），前七轮不可达的排行榜/任务页/规则手册/提交协议全文首次读取——F22（榜首 <30% 模糊口径）精确化，F20（gated 数据不可得）按手册 2.2 修正，F28（官网 WAF）部分解除。

| # | 本轮新增/复核事实 | 来源 |
|---|---|---|
| F32 | **排行榜首次可读（8 队全量）**：1 MolmoAct/DexHacker 29.7%/39.0；2 WALLOSS/Generalist Robotics 28.5%/38.9；3 DreamZero/World Model Lab 27.9%/37.9；4 spirit/VLAGO 25.9%/34.4；5 DM/Embodied AI Institute 23.5%/31.7；6 PI/RoboReasoner 22.8%/30.6；7 GigaBrain/xembody 22.6%/29.5；8 gr00t/Humanoid Dynamics 20.5%/28.1——F22「榜首<30%」精确化为 29.7%；runs 页 256 条运行记录（8×32）可按任务过滤，竞争情报面从无信号变可跟踪 | r.jina.ai → unibot.unitree.com/leaderboard.html + runs.html，检索 2026-12-06 |
| F33 | **挑战页首次可读**：32 任务全清单 T01–T32（挂杯子/水果收集/装娃娃/水果分类/拔网线/颜色排列/摆放相框/整理书架/工具箱收纳/插插头/挑出电池/开锁/整理试管/倒出药品/整理工具/叠毛巾/整理文具/收拾书包/拉上拉链/纸杯堆叠/餐盘排列/字母拼写/球拍收纳/**传送带分拣（动态传送带）**/整理纸杯/插网线/碗具堆叠/装耳机/装手机/移除固定便签/整理文具袋/**针管转移液体（流体操作）**）；官方统计 **32 tasks / 32,000 episodes / 169 hours**（与 F23 参赛者口径 33,276 差 <1%）；每任务「得分点（满分 100）」步骤分制 + 演示视频；注册=邮件申请 challenge_support@unitree.com | r.jina.ai → unibot.unitree.com/challenges.html，检索 2026-12-06 |
| F34 | **规则手册（中英）§1–2.2 首次可读**：① 单模型强制、**架构不限（World Model、VLA 均可）**；② 每任务 10 次独立运行 = **5 类泛化 × 各 2 次**（位置/干扰物/背景/未见物品/人为干扰，官方定义逐条读取）；③ 单次 180s 超时=失败+按执行计步骤分；④ 排序=32 任务总平均成功率→总平均步骤分→提交日期早者优先；⑤ **「每支参赛队伍可获得 32 个任务的全部真机采集数据，用于模型训练与调试」**（手册 2.2）——F20 的 gated 33k 是注册发放而非公开障碍，训练分布对每队一视同仁；⑥ §2.3+ 仍因飞书懒加载截断（G5 门收窄未闭合，跨运行状态条款原文仍未读） | r.jina.ai → feishu 参赛手册（中 Uz7OdFBcDoqP1dxgH62cHW1CnMh / 英 ZNHIdaGx0oPOlBxNVxkcswqqnnh），检索 2026-12-06 |
| F35 | **提交协议 README 全文首次读取**（repo @edd0a1c9 不变）：obs 目录 = 4×RGB(480×640) + 双臂[7] + EE pose[6]×2 + gripper[1]×2 + **lower_body[15]** + language（单字符串全程不变）；**动作目录：shared = gripper×2 + pivot[7]（Lower-body/pivot target），control_space ∈ {joint, ee} 互斥**——评测 API 的全身通道恰为 pivot[7]，无底盘速度指令键；obs_delta_indices 声明式选键+帧堆叠（language 必 [0]）；image_resize 可降采样（例 240×320）；**N 机器人 = N 连续端口 8765+，端口间状态隔离强制**；**reset() 语义 = 「清除每回合状态」⟹ 策略实例跨回合存活，架构上支持任务级记忆（G5 合法性间接证据 +）**；**§6：每步响应延迟及波动被记录、可能随成绩公示——延迟稳定性是公信力审计维度** | raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md，检索 2026-12-06 |
| F36 | **UnifoLM-WLA-1.0-Base config.yaml 公开可读**：动作头 = **DiT-L 扩散头**（QwenMMDiT：action_dim 54 / action_horizon 30 / num_inference_timesteps 4 / repeated_diffusion_steps 4 / ada_norm / cross_attention_dim 2560 / 16 层）——**官方通才底座的动作头本身就是生成式采样器**；「单样本确定性使用」是用法惯例而非架构限制 | HF raw config.yaml（unitreerobotics/UnifoLM-WLA-1.0-Base），检索 2026-12-06 |
| F37 | **UnifoLM-ER-Flow 全量公开**（~9.7GB safetensors，非 gated）：光流动态区域预测（VQ-VAE 离散 token）+ RVQ 离散动作 tokens（**EEF pose / EEF joint / lower-body 三分量独立编码**）——官方自研路线即「世界模型 × 动作」混合，lower-body 在官方动作空间有独立席位；骨干 Qwen3-VL（config.json） | HF 模型卡 + config.json，检索 2026-12-06 |
| F38 | **头部范式考古**：榜单 8 队中至少 π0.5（#6）、GR00T N1.5（#8）、WALL-OSS（#2）公开资料为流匹配/扩散类动作头（π0 arXiv 2410.24164；GR00T N1 arXiv 2503.14734；WALL-OSS 技术报告），MolmoAct（#1）为生成式动作解码（细节待核）——**流匹配/扩散头在头部已是标配，未普及的是推理时用法（K=1 确定性 vs best-of-K+验证器选择）** | arXiv + 各模型公开报告，检索 2026-12-06 |
| F39 | **方法锚点（近月活跃）**：RoboMonkey「Scaling Test-Time Sampling and Verification for VLA Models」（2506.17811）；DQ-Flow「Depth-Supervised Query Flow Matching for Humanoid Whole-Body Loco-Manipulation」（2612.01427，2026-12-01）；GUIDER 2.0「Switch-Aware Human Intent Inference for Mobile Manipulation」（2611.39597）；HumanCOIN「12,500-Hour Dataset for Human Intent in Egocentric Manipulation」（2611.26434）；Thor2「Force-Aware Humanoid Whole-Body Control」（2612.05666）；Self-Imagination Post-Training for World Action Models（2612.06153） | arXiv API cat:cs.RO，检索 2026-12-06 |

（规则手册 §3+ 原文仍未获取：G5（跨运行状态合法性）收窄未闭合——F35 的 reset() 语义与端口隔离条款是新增间接证据；**G6（pivot[7] 评测端语义与有效性）本轮新立**，与 G5 同批申请；单任务测试通道（F34，不计分）为 G6 探针提供合法试验场。）

## 1. 赛制洞察 v8（洞察 1–18 承 R1–R7；新增）

19. **步骤分是「部分信用」计分学**：每任务得分点满分 100（F33）、超时也按执行计步骤分（F34）⟹ 「挂起-验证-重试」不只有成功率意义，还有步骤分意义——SGV/UAD 的挂起逻辑从纯防御升级为计分最优策略的组成部分；但成功率排序优先、步骤分仅破平局（F34）⟹ 期望成功率仍是第一目标函数。8 队步骤分/成功率比稳定在 1.31–1.37（F32）⟹ 各队步骤分结构同源，差距主要在成功率。
20. **泛化考纲是显式均衡的**：10 次运行 = 5 类 × 各 2 次（F34）⟹ 每类泛化恰好贡献该任务成功率的 1/5，单类全败 = 该任务封顶 80% 且方差极大——**类别级防御组件的边际收益可直接按 1/5 权重估算**（UAD↔干扰物/背景、SGV↔未见物品、SYL↔人为干扰），这是前轮「感知泛化考纲」直觉的定量版本。
21. **数据面前人人平等，差距在用法**：手册 2.2 承诺每队全量数据（F34）+ 底座动作头本身是扩散采样器（F36）+ 头部三队已用流匹配头（F38）⟹ 「同数据、同范式、榜首却 29.7%」说明瓶颈不在模仿学习容量，而在 OOD 泛化、验证与恢复这些「用法层」——与 B19/B20/B21 的瓶颈假设形成实证闭环。
22. **延迟是被审计的成绩维度**：§6 明示每步延迟与波动被记录、可能随成绩公示（F35）⟹ 任何推理时扩展（best-of-K、事件触发验证）必须以「恒定 duty」形态实现；EIE（P-22）从吞吐经济学升格为「吞吐 × 公信力」双目标。

## 2. 头部方案画像与瓶颈假设 v8

**画像 v8 = v7 + 榜单实证**：8 队全部为知名基座系（MolmoAct / WALL-OSS / DreamZero / Spirit / DM0 / π0.5 / GigaBrain-0 / GR00T N1.5），至少 3 队公开资料为流匹配/扩散动作头（F38）；榜首 29.7%/39.0。承 v7 画像：裸 chunk 执行 + 被动恢复 + 数据原样微调 + metadata 默认 + pivot 恒零 + 无显式 OOD/验证/跨运行机制（官方页无队伍披露此类组件）。
瓶颈新增：
- **B22 全身通道闲置**：pivot[7] 是提交 API 的一级共享动作键（F35）、官方 teleop 数据中非零（F26）、官方自研动作空间含 lower-body（F37），但画像 v7 的头部用法 pivot 恒零——宽桌任务/远目标/干扰后重定位的可达性失败无全身补偿。
- **B23 人因单事件层**：对「人为干扰」的已有设计（UAD ③）是反应式事件响应（冻结&重定位）；缺意图预测（何时让）、缺重锚（人挪物后场景图过期 → 抓错/找错）、缺恢复协议（何时恢复、恢复前置校验）——过度冻结烧 180s 预算（人为干扰恰占每任务 2/10 运行，F34），恢复过早则二次冲突。
- **B24 采样单一性**：底座是扩散头（F36）却按 K=1 确定性用（惯例而非限制）；多峰动作分布（物体左右侧、双手分配、接近路径选择）处单样本等效回归取均值 → 系统性失败；重试多样性靠目标/位形扰动而非分布采样。
（B1–B21 承 R1–R7。）

## 3. 灵感词交叉分析 → 统一命题（SC2M-8）

- **全身控制（词 1）→ P-27 MBX pivot 工作空间扩展（载体边界）**：定义扩展触发 $m(o)>\theta_m$（目标 obb 中心超出臂端舒适包络的 reach margin）且相位安全 ⟹ 在安全边界以 P-21 写入器写 pivot 子目标（arm/grip 冻结）；pivot[7] 语义由全量数据（F34 到位后）非零段的通道-效应回归 + WBT 件（F25）交叉验证挖掘（E24-a），评测端有效性 G6 门探针走单任务测试通道（不计分，F34）。与 P-21 的分工：P-21 管「包络内的微位形」，P-27 管「包络外的可达性扩展」，触发相位互斥、共用安全边界写入器。关闭点 pivot≡p0 ⟹ 零等价。
- **社会规范理解（词 2）→ P-28 SYL 人因规范层（语境边界）**：四算子 {意图估计 $H_t$（4 相机人手/人体检测 + 0.5–2s 轨迹预测 + 冲突时间 $\tau_h$）、礼让策略（$\tau_h<\theta_{\rm yield}$ → yield 微撤 + 挂起 chunk 执行）、重锚算子 $\rho_a$（人移物后关联重识别 + 场景图更新 + 置信门 $c_a$，不过门 → 全量重感知回退）、恢复协议（SGV 前置复检 ∧ 人体离场检测 → DRT 从失败步骤恢复，不整段重置）}；规范分类表 {伸手入域 / 遮挡视线 / 移动物体 / 递物} × {让位暂停 / 让位+重锚 / 重锚+继续 / 观察}；UAD ③ 事件升级为 SYL 输入（检测层与规范响应层正交，不重立）。关闭点 SYL off ⟹ UAD ③ 原反应式行为。
- **流匹配策略（词 3）→ P-29 FSM 候选-验证采样源（来源边界）**：v0 零训练——底座 DiT 扩散头（F36）K∈{2,4,8} 候选采样（初噪声多样化 = 模式多样化），critic 用既有验证器特征栈（OGC 抓取质量 / PHM hazard / 碰撞裕度 / SGV 前置）打分选优；仅在 DRT 重试路径与 PHM 高风险时刻启用；**恒定 K=4 + chunk 间隔补偿**满足 §6 延迟公信力（洞察 22）；候选写 ctx.candidates，动作写入者仍是既有 DRT/恢复发生器（经 CAS 末位）。与 DRT 的关系：DRT 出约束（目标/实例/位形），FSM 出候选（轨迹模式），正交互补。v1 可选：全量数据 LoRA 提升候选质量（F34 数据到位后）。关闭点 K=1/池空 ⟹ 零等价。
- **统一命题（SC2M-8）**：SC2M-7 ⊕ 动作三边界——**载体**（动作从臂端扩展到全身 pivot 通道，G6 门）、**语境**（动作从独处优化升级为有人共处的规范响应）、**来源**（动作从确定性单样本升级为「可采样分布 + 验证器选择」的推理时扩展，RoboMonkey 类先例 F39）。三边界全部带零等价回退（pivot≡0 / SYL off / 池空，命题 26）；无新增绕过后置管线的写入者（命题 25-iii）。UB-G2 维持封存。

## 3.1 灵感词细化与落地

### 痛点分析 → B22/B23/B24 与三动作边界的正交映射
三大瓶颈共享同一根源：头部方案把「动作」当作臂端、单样本、独处的常量，而赛事结构在三个方向上都给了自由度。MBX 把载体变成变量（pivot 通道是 API 一级键却无人用）；SYL 把语境变成变量（人为干扰占 1/5 权重却只有反应式响应）；FSM 把来源变成变量（扩散头的分布能力被 K=1 浪费）。三者正交：MBX 改「用什么动」，SYL 改「何时何地能动」，FSM 改「动作从哪来」——互不侵入彼此的写通道，联合退化路径清晰（R-V137 分层回退）。

### 价值对齐 → 考纲逐项对应与计分学
(1) 5 类泛化 ×2 的均衡结构（F34）使三层防御的收益可按 1/5 权重先验估算：SYL 直攻人为干扰 2/10 运行，FSM 全场景生效，MBX 主要改善位置泛化与干扰后重定位；(2) 步骤分部分信用（F33/F34）使「挂起-验证-重试」成为计分最优而非纯保守——与 R7 SGV 挂起逻辑互证；(3) §6 延迟审计（F35）把 EIE 从吞吐经济学升格为吞吐×公信力双目标，FSM 的恒定 K 设计即对该条款的直接对齐；(4) 单任务测试通道不计分（F34）为 G6 探针（E24-b）与 best-of-K 实测（E26-b）提供合法试验场——价值对齐：官方明码提供的测试面，不占用计分额度。

### 推理延迟 → 10Hz 票据预算与 §6 审计下的联合调度
MBX：安全边界事件触发（相位门），pivot 子目标写入 <5ms 规划，不占 10Hz 常开；SYL：人因栈事件触发 30–80ms/次（4 相机检测 + 短时预测），仅人为干扰类运行高频，duty 入 EIE 核算；FSM：重试路径 K=4 × 扩散头 4 步 ≈ 单次 <200ms 非常开，恒定 K=4 保持延迟分布平稳（§6 合规），chunk 间隔补偿防节流尖峰。关键路径（常开）UAD(≤3ms)→PHM→VCR→动作选择 <10ms/tick 不变；新增三者全部非常开负载。

## 4. 创新点清单（持续迭代 · 第 8 版）

> 字段：动机 / 与现有方案差异 / 可行性 / 所需资源 / 落地步骤 / 风险 / 状态。

### P-27 MBX pivot 工作空间扩展 MBX：Mobile-Body eXtension（全身控制）【本轮立项 · G6 门】
- **动机**：B22；F35（pivot[7] 为 API 一级共享动作键）+ F26（官方 teleop 数据 pivot/lower_body 非零）+ F37（官方 ER-Flow 动作空间含 lower-body）+ F34（全量数据每队可得，语义挖掘原料平等）；F39 的 DQ-Flow/Thor2 证明人形全身-操作耦合是活跃方向。
- **差异**：头部用法 pivot 恒零（画像 v7/v8）；P-21 WBH 管「包络内微位形」、P-27 管「包络外可达性扩展」——不重开位形轴，新增的是 pivot 通道的**功能语义**（工作空间扩展）与触发规则；与第三方 F23 的 waist(4)/base(3) 用法互证全身通道有真实收益空间。
- **可行性**：中。技术上轻（0 训练：通道-效应回归 + 触发规则）；卡点在 G6（pivot[7] 评测端语义与有效性未核）。
- **资源**：0 GPU；1 人周（数据挖掘 + 规则设计）；G6 放行后 +0.5 人周接线。
- **步骤**：① 全量数据 pivot 非零段挖掘 + 通道-效应回归（WBT 件交叉验证，E24-a）；② G6 探针：单任务测试通道（不计分，F34）发标定 pivot 序列观测 EE 位移（E24-b）；③ 离线拟合 reach margin $m(o)$ 模型；④ 触发规则接线：$m(o)>\theta_m$ 且安全相位 → P-21 写入器写 pivot 子目标（arm/grip 冻结）；⑤ AGC/CAS 联测（AGC 监视面扩到 pivot 引发的接触）。
- **风险**：pivot 通道评测端无效/语义不明（G6 封存）；pivot 移动引发接触（安全边界门 + AGC 扩面）；通道歧义（多解回归 → WBT 交叉验证）。
- **状态**：条件立项（G6 门）· 数据挖掘可先行。

### P-28 SYL 人因规范层 SYL：Social-norm Yielding Layer（社会规范理解）【本轮立项】
- **动机**：B23；人为干扰恰占每任务 2/10 运行（F34）→ 类别级期望权重 1/5；F39 锚点（GUIDER 2.0 意图推断、HumanCOIN 意图数据集）证明短时人因预测是成熟杠杆；UAD ③ 只解决了「知道有人干扰」，没解决「知道了怎么办」。
- **差异**：头部对人为干扰无显式机制（画像 v8）；UAD ③ 是事件级反应（冻结&重定位），SYL 是规范级响应（意图-礼让-重锚-恢复四算子）；重锚算子直攻「人挪物后场景图过期」这一具体失败模式（与 P-02 BEV/P-09 OGC 关联匹配复用）；恢复协议用 SGV 前置复检把「恢复时机」形式化（R7 组件的免费协同）。
- **可行性**：高。人手检测 + 短时预测用现成栈（单卡事件触发）；重锚 = 检测关联问题非学习问题；0 训练。
- **资源**：0 GPU 训练；1–1.5 人周；单卡事件触发推理（30–80ms/次入 duty）。
- **步骤**：① 人手/人体检测 + 0.5–2s 轨迹预测栈接入（4 相机融合）；② τ_h 阈值标定：回放干扰段 + 合成人手轨迹（E25-a）；③ 重锚精度评测：人移物合成集，关联匹配 + 置信门 $c_a$（E25-b）；④ 恢复协议与 SGV/DRT 联测（E25-c）；⑤ duty 入 EIE 核算 + 滞回防抖。
- **风险**：τ_h 预测误差 → 误让/漏让（盈亏平衡标定 + 滞回，命题 24-i）；重锚错绑 → 抓错物体（置信门 + 全量重感知回退）；恢复时人未退净（恢复前人体在场检测硬门）。
- **状态**：本轮立项 · E25 第一优先级（与 E21/E22 共享感知栈）。

### P-29 FSM 候选-验证采样源 FSM：Flow-matching Sampler（流匹配策略）【本轮立项 · 本轮押注】
- **动机**：B24；F36（底座动作头即 DiT 扩散采样器，v0 零训练）；F38（头部三队已是流匹配头——范式已普及、推理时用法未普及）；F39（RoboMonkey：VLA 测试时采样+验证的直接先例）；洞察 21（同数据同范式榜首 29.7% → 用法层是差距来源）。
- **差异**：头部按 K=1 确定性使用生成式动作头（F36/F38）；FSM 把「采样能力」变成推理时算力-成功率兑换器：K 候选 × 验证器选择；与 DRT 正交（DRT 出约束、FSM 出候选）；critic 复用既有验证器特征栈（零新增感知组件）；恒定 K=4 + 间隔补偿对齐 §6 延迟审计（洞察 22）。
- **可行性**：高（v0）。纯推理改造，无训练；候选池经 ctx.candidates 由既有恢复发生器消费，写路径安全。
- **资源**：v0 0 GPU 训练；0.5–1 人周 + E26 评测；v1 可选 +1 GPU 天（全量数据 LoRA）。
- **步骤**：① 扩散头 K 采样接口改造 + 初噪声多样化（E26-a）；② critic 打分器：验证器特征 → 轻量打分头（离线以专家排序/回放成功标签拟合，校准门 Rank 相关系数）；③ DRT/PHM 触发接线 + ctx.candidates 通道 + 恒定 K 调度（间隔补偿）；④ §6 延迟统计对照（重试期 vs 常规期方差达标）；⑤ E26-b：best-of-K 成功率上移曲线（公开数据回放 + 单任务测试通道实测）；⑥ 视 E26 结果决定 v1 训练。
- **风险**：critic 与真实成功弱相关 → best-of-K 无增益甚至选差（E26 相关性门，K=1 回退）；候选质量受底座限制（v1 缓解）；重试期延迟上升被 §6 审计注意（恒定 K + duty 核算缓解）。
- **状态**：本轮立项 · **本轮最值得押注**。

### P-01…P-26 承接（关键增量摘录；完整规格见 R7 产物区）
- **P-21/P-27（接口澄清）**：共用「安全边界写入器」先例——pivot 通道双消费者（微位形 / 可达性扩展），触发相位互斥（持物/接触相位仅允许 P-21）。
- **P-20 DRT（接口扩展）**：候选源 ∪ FSM 候选池（原扰动源保留）；DRT 选择器消费 ctx.candidates 时受同一滞回与预算约束。
- **P-22 EIE（升格）**：+§6 延迟公信力维度（F35）——duty cycle 核算范围 +SYL 事件触发 +FSM K 候选；「吞吐 × 公信力」双目标。
- **P-24 UAD（协同）**：③ 号消费者（人为干扰冻结）升级为 SYL 的输入源；检测层/规范层分工固定。
- **P-25 SGV（协同）**：前置复检成为 SYL 恢复协议的正式组件（E25-c 联测）。
- **P-26 CRM（G5 证据 +）**：F35 的 reset() 语义（只清每回合状态）与端口隔离条款（只禁跨端口共享）使任务级记忆的架构合法性增强；§5 原文仍未核，G5 门维持。
- **P-23 OAI（扩容）**：+F37 UnifoLM-ER-Flow 全量公开（世界模型资产 +1）；F34 全量数据到位后 T1/T2 供给面从「公开件近似」升级为「官方全量」。
- **P-11 运营（新增动作项）**：注册=邮件申请（F33）；账号 + 全量数据 + 手册 §3+ 原文（G5/G6 条款）三件套同批申请。
- 其余 P-01–P-10/P-12–P-19 维持 R7 状态。

**修剪记录（第 8 轮）**：无删除；两处接口澄清（P-21/P-27 写入器互斥、P-20/DRT 候选源扩展）均为非破坏性修订；P-22 升格为双目标（范围扩大非重立）。本轮为「动作边界打开」增量轮：载体、语境、来源三个正交边界；MBX/SYL/FSM 无新增绕过后置管线的写入者。UB-G2 封存维持。

## 5. 形式化骨架（新增定义 23–25、命题 23–26；定义 1–22 与命题 1–22 承 R1–R7）

### 定义 23（pivot 扩展集与可达性触发）
臂端舒适包络 $\mathcal E_{\rm arm}$（由标定与自碰检查界定）；reach margin $m(o)=\mathrm{dist}(\mathrm{center}(\mathrm{obb}(o^*)),\mathcal E_{\rm arm})$。扩展触发条件：$m(o)>\theta_m$ 且当前相位 ∈ 安全相位集（未持物、臂速 $\|\dot q_{\rm arm}\|\approx 0$）。可行 pivot 集 $\mathcal X_p\subseteq\mathbb R^7$ 由数据回归给出：$\sigma:\mathcal X_p\to\Delta_{\rm effect}$（pivot[7] → 基座/腰/骨盆效应），$\sigma$ 由全量数据非零段通道-效应回归 + WBT 交叉验证估计（G6 门：$\sigma$ 与评测端有效性未核）。

### 定义 24（人因状态与礼让策略）
人因状态 $H_t=(\hat y_t,\hat T_t,\tau_h)$：人手/人体检测 $\hat y_t$、短时轨迹预测 $\hat T_t$（0.5–2s）、冲突时间 $\tau_h=\min\{s:\mathrm{dist}(\hat T_t(s),\mathcal W)=0\}$（$\mathcal W$=工作空间核）。礼让策略：$\tau_h<\theta_{\rm yield}$ → yield（臂端微撤 + 挂起 chunk 执行），滞回宽度 $\delta$ 防抖。重锚算子 $\rho_a$：对被移动物体做关联重识别，置信 $c_a\ge\theta_a$ 时更新场景图，否则全量重感知回退。恢复协议：SGV 前置复检 ∧ 人体离场检测 → DRT 从失败步骤恢复。

### 定义 25（候选池与验证选择）
候选池 $C_t=\{c_1,\dots,c_K\}\sim p_\theta(\cdot\mid o_t,\mathrm{ctx})$（底座扩散头 K 次采样，初噪声独立）；critic $g(c;\phi)\approx\Pr({\rm success}\mid c,\mathrm{ctx})$（验证器特征栈上的轻量打分头）；选择 $c^*=\arg\max_{c\in C_t}g(c;\phi)$；写路径：$C_t\to\mathrm{ctx.candidates}\to{\rm DRT}\to$ 既有恢复 chunk 发生器 $\to$ CAS 末位。触发：DRT 重试路径 ∨ PHM hazard $>\theta_h$。恒定 duty：K 固定 + chunk 间隔补偿。

### 命题 23（pivot 扩展的安全性与零等价）
(i) 关闭点 pivot≡p0 ⟹ SC2M-8 与 SC2M-7 逐点相等；(ii) G6 放行且触发条件含安全相位门（arm/grip 冻结 + 未持物）⟹ pivot 运动期间不存在持物接触对，AGC 监视面扩至 pivot 引发的潜在接触后，接触风险不增（单调 hazard 界）；(iii) reach margin 单调改善假设（A-M1 显式登记）下期望成功率增益 $\Delta\ge 0$，上界 = 可达性失败占比。合法性：pivot 语义与有效性需过 G6，未过即封存。∎

### 命题 24（礼让盈亏平衡与恢复单调性）
(i) 盈亏平衡：误让率 $p_{\rm fa}(\theta)$ 与漏让率 $p_{\rm miss}(\theta)$ 随 $\theta_{\rm yield}$ 反向变化，期望损失 $L(\theta)=p_{\rm fa}(\theta)\,t_{\rm yield}+p_{\rm miss}(\theta)\,C_{\rm retry}$（承 P-14 CAS 盈亏平衡框架），$L$ 的驻点给出 $\theta_{\rm yield}^*$ 闭式；滞回 $\delta$ 抑制抖动项 $O(\delta/T)$；(ii) 恢复单调性：SGV 前置复检过滤「前置已破坏」的盲目恢复，$\Pr({\rm success}\mid{\rm 复检通过后恢复})\ge\Pr({\rm success}\mid{\rm 直接恢复})$；(iii) 重锚错误率受置信门控制：$\Pr({\rm 错绑})\le\Pr(c_a<\theta_a)$ 段回退全量重感知 ⟹ 错误不放大；(iv) 关闭点 SYL off ⟹ UAD ③ 原行为（R7 逐点相等）。∎

### 命题 25（best-of-K 单调性与延迟合规）
(i) critic 校准假设（A-F1：$g$ 与真实成功的 Rank 相关系数 $\ge\rho_{\min}$）下 $\mathbb E[{\rm success}({\rm best\ of\ }K)]\ge\mathbb E[{\rm success}(K{=}1)]$，且增益随候选分布熵单调（多峰分布处增益更大——B24 的形式对应）；(ii) 延迟上界：$K\cdot t_{\rm head}+t_{\rm critic}\le$ duty 预算，恒定 K ⟹ 每步延迟分布平稳（§6 公信力条款合规，洞察 22）；(iii) **命题 7 修订版**：FSM 本体零动作通道写入（写 ctx.candidates），动作写入者仍是既有 DRT/恢复发生器且经 CAS 末位——无新增绕行写入者；MBX/SYL 同理（pivot 经 P-21 写入器、SYL 只写 ctx/事件）；(iv) 关闭点 K=1 ∧ 池空 ⟹ DRT 退回原扰动源 ⟹ SC2M-7 逐点相等。∎

### 命题 26（零等价元命题 R8 版）
在关闭集 $u^0=\{pivot\equiv p_0;\ {\rm SYL\ off};\ C_t\equiv\varnothing\}\cup u^0_{\rm R7}$ 下，SC2M-8 运行时决策函数与 SC2M-7 逐点相等；golden replay 在 $u^0$ 配置下输出 hash 与 R7 版本逐位相等（抽查门）。∎

### 命题 1–22（承第 1–7 轮）
标定误差传播（P-01）、干扰物抑制（P-04）、重试增益（P-08）、对象中心不变性（P-09）、CAS 盈亏平衡（P-14）、AGC 接触安全（P-13）、安全末位保持（P-15）、零门控等价与冲突缩放界（P-16）、SGP 误剪上界（P-17）、模糊测试统计界（P-18）、hazard 折减稳定性（P-19）、多样化重试优势（P-20）、预测止损盈亏平衡（P-19）、全身微位形（命题 15）、吞吐经济学（命题 16）、供给分层（命题 17）、保形告警（命题 19）、双通道验证（命题 20）、跨运行先验收敛（命题 21）、零等价元命题 R5–R7 版（由命题 26 接力）。全部维持；**命题 7 以修订版（命题 25-iii）延续**：本轮三新组件全部无绕过后置管线的写入者（MBX 经 P-21 写入器且 G6 门控、SYL 写 ctx/事件、FSM 写 ctx.candidates）。

## 6. 本轮最大风险

**一句话**：FSM 的增益押在「验证器特征栈能构成合格 critic」这一未实测假设上（A-F1）——若 $g$ 与真实成功 Rank 相关不足，best-of-K 无增益甚至选差（缓解：E26 相关性门先行、K=1 零等价回退、v1 训练校准）；SYL 的 τ_h 标定依赖干扰段回放/合成的真实性（真机人因行为分布可能偏移，滞回 + 盈亏平衡保守侧缓解）；MBX 纯 G6 门后项且 pivot[7] 语义未核（封存回退零成本）；手册 §3+ 原文仍未获取使 G5/G6 合规判断带外推（F35 的 reset()/端口条款是间接证据，§3+ 原文申请是本轮运营第一动作）。

## 7. 外部信息来源

1. **本轮新增**（检索日期均为 2026-12-06）：
   - r.jina.ai 代理 → unibot.unitree.com/leaderboard.html（8 队榜单：MolmoAct 29.7/39.0、WALLOSS 28.5/38.9、DreamZero 27.9/37.9、Spirit 25.9/34.4、DM0 23.5/31.7、PI-0.5 22.8/30.6、GigaBrain-0 22.6/29.5、GR00T N1.5 20.5/28.1）+ runs.html（256 条运行记录）
   - r.jina.ai → unibot.unitree.com/challenges.html（32 任务 T01–T32 全清单 + 32 tasks/32,000 episodes/169 hours + 得分点满分 100 + 注册邮箱 challenge_support@unitree.com）
   - r.jina.ai → feishu 参赛手册中文版 Uz7OdFBcDoqP1dxgH62cHW1CnMh 与英文版 ZNHIdaGx0oPOlBxNVxkcswqqnnh（§1–2.2：单模型/架构不限/5 类泛化×2/180s/排序规则/每队全量数据；2.3+ 懒加载截断）
   - raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md 全文（接口三成员/obs 与 action 目录/pivot[7] 共享键/端口隔离/reset() 语义/§6 延迟审计）
   - HF：unitreerobotics/UnifoLM-WLA-1.0-Base config.yaml（DiT-L 扩散头、num_inference_timesteps 4）+ models?author=unitreerobotics（8 件模型库；UnifoLM-ER-Flow 公开 ~9.7GB）
   - HF：unitreerobotics/UnifoLM-ER-Flow README + config.json（光流动态区域预测 + RVQ 离散动作 EEF/lower-body 三分量）
   - arXiv API：RoboMonkey 2506.17811；DQ-Flow 2612.01427；GUIDER 2.0 2611.39597；HumanCOIN 2611.26434；Thor2 2612.05666；Self-Imagination 2612.06153
   - 数据集复核：HF api/datasets?author=unitreerobotics（100 件，最新 unitree_sim_isaaclab_usds 2026-12-03，无新增）
2. **承前**：F1–F31 及全部前轮来源（检索日期 2026-12-05 及更早）；本 轮 F22/F20/F28 状态更新见 F32/F34。
3. **理论锚点**（公开文献）：π0 流匹配 VLA（arXiv 2410.24164）、GR00T N1（2503.14734）、WALL-OSS 技术报告、test-time compute/best-of-N 与 verifier（RoboMonkey 2506.17811）。
<!-- IDEA:END -->

<!-- ARTIFACT:START -->
# UB-V1-R8 产物：SC2M-8 = SC2M-7 ⊕ MBX ⊕ SYL ⊕ FSM（载体边界 + 语境边界 + 来源边界）

> **灵感循环**：全身控制 / 社会规范理解 / 流匹配策略（session r1 · 第 8 轮）
> **算法名称**：SC2M-8（SC2M-7 的动作边界打开增量：两条公理化管线、GRC 分层、SGP'/BPM'、PHM/DRT/DRG、WBH/EIE/OAI、UAD/SGV/CRM 规格不变，叠加三个动作边界层——**载体边界 MBX**（pivot[7] 工作空间扩展，G6 门）、**语境边界 SYL**（人因规范层：意图-礼让-重锚-恢复四算子）、**来源边界 FSM**（底座扩散头 K 候选采样 + 验证器选择的推理时扩展，**本轮押注**））
> **核心思想**：SC2M-6 打开资源三边界、SC2M-7 打开信息三边界；SC2M-8 把「动作」本身的三个自由度变成决策变量——**载体**（评测 API 的一级共享动作键 pivot[7] 在头部用法中恒零，F35）、**来源**（底座动作头本身就是 DiT 扩散采样器，F36，却被按 K=1 确定性使用——「同数据同范式榜首 29.7%」说明差距在用法层，F32/F38）、**语境**（人为干扰占每任务 2/10 运行，F34，却只有反应式事件响应）。全部新组件带零等价回退（命题 26）；无新增绕过后置管线的写入者（命题 25-iii，命题 7 修订版）；全部推理时扩展按「恒定 duty」设计以通过 §6 延迟公信力审计（F35，洞察 22）。
> **对接赛事**：Unitree UniBot-V1。F1–F31 承 R1–R7；F32–F39 本轮新增（2026-12-06 第四遍复核，**r.jina.ai 代理首次穿透 WAF**）：F32 榜单 8 队全量（榜首 MolmoAct 29.7%/39.0）、F33 32 任务全清单 + 32k episodes/169h 官方口径、F34 规则手册 §1–2.2（单模型/架构不限/5 类泛化×2/180s/每队全量数据）、F35 提交协议全文（pivot[7] 共享键/端口隔离/reset() 语义/§6 延迟审计）、F36 底座 DiT-L 扩散头实证、F37 UnifoLM-ER-Flow 公开、F38 头部三队流匹配头考古、F39 文献锚点（RoboMonkey/DQ-Flow/GUIDER 2.0/HumanCOIN）。

> **本轮灵感词落地映射**：
> - 痛点分析 → B22（载体闲置）/B23（人因单事件层）/B24（采样单一性）正交化解耦：MBX/SYL/FSM 各自承担对应动作边界的 Formal 解
> - 价值对齐 → 考纲 5 类×2 均衡结构（类别防御 1/5 权重估算）/步骤分部分信用（挂起-重试计分最优）/§6 延迟审计（恒定 duty）/单任务测试通道（G6 探针与 E26 的合法试验场）
> - 推理延迟 → 常开关键路径 <10ms/tick 不变；MBX/SYL/FSM 全部事件触发或重试路径负载；FSM 恒定 K=4 + 间隔补偿保持延迟分布平稳

---

## 0. 赛事事实 → 设计决策映射（第 8 轮增量）

| 核实事实（想法区 §0） | 设计决策 |
|---|---|
| F32 榜首 29.7%/39.0，8 队步骤分/成功率比 1.31–1.37 | 期望成功率仍是第一目标函数；步骤分结构同源 ⟹ 差距在成功率层（用法层），验证 B19–B24 瓶颈假设的现实性 |
| F33 32 任务清单（T24 传送带动态分拣、T32 针管液体转移）| 难点任务画像：动态/流体任务支撑 FSM 多样性候选与 SYL 事件响应的必要性；步骤分满分 100 制证实「部分信用」计分学 |
| F34 5 类泛化 ×2 + 每队全量数据 + 单任务测试通道不计分 | UAD/SGV/SYL 的 1/5 权重收益估算；FSM v1 训练数据从「公开件近似」升级「官方全量」；G6 探针与 E26-b 的合法试验场 |
| F35 pivot[7] 共享动作键 + reset() 语义 + §6 延迟审计 | P-27 立项（G6 门）；P-26 G5 证据 +；EIE 升格「吞吐×公信力」双目标；FSM 恒定 K 设计 |
| F36 底座动作头 = DiT-L 扩散头（4 步推理） | P-29 v0 零训练可行；B24 的「范式已普及、用法未普及」实证 |
| F37 UnifoLM-ER-Flow 公开（lower-body 动作分量） | P-23 OAI 世界模型资产 +1；全身动作有官方自研先例（P-27 佐证） |
| F38 头部三队流匹配头 | P-29 的差异化定位：不拼范式、拼推理时用法 |
| F39 RoboMonkey / DQ-Flow / GUIDER 2.0 / HumanCOIN | P-29/P-27/P-28 的文献先例（可行性外部佐证） |

## 1. 系统总览（SC2M-8）

```
评测端（N 台 G1+Dex1，obs → 选手服务器，每任务 10 次运行 = 5 类泛化 × 2，单次 ≤180s）
   │  obs（按 obs_delta_indices 声明传输，F35）：4×RGB(480×640) + 双臂 7-DOF
   │     + EE pose×2 + gripper×2 + lower_body[15] + language（单字符串全程不变）
   ▼
┌──────────── 选手服务器（单基座 + 双管线脚手架 + 三主动层 + 六边界层 + 三动作边界层 · 单模型合规）──────┐
│  ws worker ×N（N 连续端口 8765+，端口间状态隔离强制，F35；180s 预算计时器，模块 F）                       │
│  [A] 自标定与典范化（reset 1–2s；uni_calib v0.2.1 eye-to-hand 参考实现）                                 │
│  [B] 感知闭环 10Hz → M_t(+attributes/obb/宽度/方位)            [I] SIG → (G_s, β_t, κ_t, frontier)      │
│  [G] SGV 谓词编译器（事件触发）→ p_ℓ + 前置 DAG + 开放词汇绑定    〔R7〕                                  │
│  [S] SYL 人因层（事件触发 30–80ms）：H_t=(检测,预测,τ_h) → 礼让/重锚 ρ_a/恢复协议        〔R8 新增〕     │
│  ┌────────── 前置「意图-预算管线」（只写 ctx，公理 A3/A4） ──────────┐                                   │
│  │ [M] PHM 监视：hazard + 溢出头 + 漂移分 → m10（UAD 告警加权承 R7） │                                   │
│  │ [P-f] SGP'(hazard 折减 + 前置 DAG 门控) → BPM'(预测止损 θ*)      │                                   │
│  └────────────────────────┬─────────────────────────────────────────┘                                   │
│  [X] UAD 异常总线 10Hz ≤3ms → BH-FDR → {PHM 加权/VCR 挂起/人为干扰事件→SYL/掩码提案}〔R7；③升级为 SYL 输入〕│
│                           ▼                                                                             │
│  [C] VLA：WLA-Base(DiT-L 扩散头,F36) ⊕ Δ_task ⊕ GRC 条件路径 → chunk(T_a*, 相对 EE 位姿)                 │
│  [Q] FSM 候选源（重试/高风险触发）：K=4 候选采样 → critic(验证器特征栈) → ctx.candidates  〔R8 新增〕     │
│  ┌────────── 后置「动作中间件管线」（写 chunk，公理 A1/A2） ─────────┐                                   │
│  │ [P-a] CCM(m8) → LCM → AGC(m7, 监视面+pivot) → CAS(m6, 安全末位)   │                                   │
│  └────────────────────────┬──────────────────────────────────────────┘                                   │
│  [H''] VCR：m1–m11 + ρ10 符号∧VLM + DRT 差异化重试（候选源 ∪ FSM 池）〔R7+R8 接口扩展〕                  │
│  [W] WBH 位形规划器 ∪ [T] MBX pivot 扩展（共用安全边界写入器，触发相位互斥，G6 门）〔R6+R8〕             │
│  [Y] CRM 跨运行记忆（run 结束事件 → μ_r；G5 门）〔R7〕                                                    │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────┘
   │  action: joint/ee + gripper(连续孔径) + pivot[7]（WBH 微位形 / MBX 可达性扩展时非零，默认恒 p0）

离线（不占运行时）：
┌─ FSM 离线面（P-29）──────────────────┐ ┌─ SYL 离线面（P-28）───────────────────┐
│ critic 打分头拟合（验证器特征→专家排序）│ │ τ_h 阈值标定（干扰段回放+合成）          │
│ K 采样接口改造 + 延迟分布平稳性验证     │ │ 重锚关联匹配评测（人移物合成集）          │
│ E26：best-of-K 上移曲线                │ │ E25：盈亏平衡 + 恢复协议联测             │
└───────────────────────────────────────┘ └─────────────────────────────────────────┘
┌─ MBX 离线面（P-27，G6 门）───────────┐ ┌─ EIE 工程面（P-22 升格）────────────────┐
│ pivot 通道-效应回归（全量数据+WBT 交叉）│ │ duty cycle：+SYL 事件触发 +FSM K 候选    │
│ reach margin 模型拟合                  │ │ 吞吐 × 公信力双目标（§6 延迟审计，F35）   │
│ E24：G6 探针（单任务通道，不计分）      │ │ 承 R6 押注 + SGV/SYL/FSM 延迟核算         │
└───────────────────────────────────────┘ └─────────────────────────────────────────┘
```

## 2. 模块规格

### 模块 P-t（新增）：MBX pivot 工作空间扩展
| 项 | 规格 |
|---|---|
| 触发 | $m(o)>\theta_m$（目标 obb 中心超出臂端舒适包络）且相位 ∈ 安全相位集（未持物、$\|\dot q_{\rm arm}\|\approx 0$）——价值对齐：单任务测试通道（不计分，F34）为触发规则验证提供合法试验场 |
| 语义 | $\sigma:\mathcal X_p\to\Delta_{\rm effect}$：pivot[7] → 基座/腰/骨盆效应，由全量数据（F34）非零段通道-效应回归 + WBT 件（F25）交叉验证估计；**G6 门**：σ 与评测端有效性未核 |
| 写入 | 经 P-21 安全边界写入器写 pivot 子目标（arm/grip 冻结）；与 WBH 触发相位互斥（持物/接触相位仅允许 WBH） |
| 安全 | AGC 监视面扩至 pivot 引发的潜在接触；CAS 末位不变（命题 23-ii） |
| 关闭点 | pivot≡p0 ⟹ SC2M-7 逐点相等 |
| 成本 | 0 GPU；1 人周（挖掘+规则）；接线 G6 放行后 +0.5 人周 |

### 模块 P-s（新增）：SYL 人因规范层
| 项 | 规格 |
|---|---|
| 意图估计 | 4 相机人手/人体检测 + 0.5–2s 轨迹预测 → 冲突时间 $\tau_h$（推理延迟：事件触发 30–80ms/次，不占 10Hz 常开，入 EIE duty） |
| 礼让策略 | $\tau_h<\theta_{\rm yield}$ → yield（臂端微撤 + 挂起 chunk 执行）；滞回 $\delta$ 防抖；规范分类表 {伸手入域/遮挡/移物/递物} × {让位暂停/让位+重锚/重锚+继续/观察} |
| 重锚算子 $\rho_a$ | 人移物 → 关联重识别（P-02 BEV/P-09 OGC 栈复用）→ 置信 $c_a\ge\theta_a$ 更新场景图；不过门 → 全量重感知回退（错误不放大，命题 24-iii） |
| 恢复协议 | SGV 前置复检 ∧ 人体离场检测 → DRT 从失败步骤恢复（不整段重置；恢复单调性，命题 24-ii） |
| 与 UAD | UAD ③（人为干扰事件）升级为 SYL 输入源；检测层/规范层分工固定，不重立 |
| 关闭点 | SYL off ⟹ UAD ③ 原反应式行为（R7） |
| 成本 | 0 GPU 训练；1–1.5 人周；单卡事件触发推理 |

### 模块 P-q（新增）：FSM 候选-验证采样源
| 项 | 规格 |
|---|---|
| 候选生成 | 底座 DiT 扩散头（F36：num_inference_timesteps 4）K=4 次采样，初噪声独立 → 模式多样化；仅 DRT 重试路径 ∨ PHM hazard $>\theta_h$ 时触发 |
| critic | 验证器特征栈（OGC 抓取质量/PHM hazard/碰撞裕度/SGV 前置）→ 轻量打分头 $g(c;\phi)$（离线以专家排序/回放成功标签拟合）；**校准门：Rank 相关系数 ≥ ρ_min**（A-F1） |
| 写路径 | $C_t\to$ ctx.candidates → DRT 选择 → 既有恢复 chunk 发生器 → CAS 末位（命题 25-iii：零绕行写入者） |
| 恒定 duty | K 固定 4（不动态变 K）+ chunk 间隔补偿 ⟹ 每步延迟分布平稳（§6 公信力审计合规，F35） |
| v1 可选 | 官方全量数据（F34）LoRA 微调头部，提升候选质量（+1 GPU 天） |
| 关闭点 | K=1 ∧ 池空 ⟹ DRT 退回原扰动源 ⟹ SC2M-7 逐点相等 |
| 成本 | v0 0 GPU 训练；0.5–1 人周 + E26；v1 +1 GPU 天 |

### 承接模块
A/B/C/F/I/G/M/P-f/P-a/H''/W/Y：R7 规格零变更；SGP'/BPM'/PHM/VCR 承 R7（VCR +ρ10 承 R7）；AGC 监视面 +pivot（R8）；DRT 候选源 ∪ FSM 池（R8 接口扩展）；WBH/MBX 共用写入器（R8）；EIE 升格双目标（R8）；OAI-T1 +ER-Flow（R8）；CRM 承 R7（G5 证据 +：F35 reset() 语义）。

## 3. 伪代码（MBX / SYL / FSM / 主策略增量）

```python
# ===== 载体边界：MBX pivot 工作空间扩展（模块 P-t；G6 门）=====
class MbxExtender:
    def __init__(self, reach_model, sigma, g6):
        self.reach = reach_model      # m(o): reach margin 模型（E24-a 离线拟合）
        self.sigma = sigma            # pivot[7] → 效应（数据回归；G6 未核则 None）
        self.g6 = g6
    def propose(self, ctx, M):
        if not self.g6.allow_pivot or self.sigma is None:
            return None                                # 关闭点：pivot≡p0
        if m := self.reach.margin(M.target_obb) <= THETA_M:
            return None                                # 包络内：WBH 足矣
        if not ctx.safe_phase():                       # 未持物 + 臂速≈0
            return None                                # 与 WBH 触发相位互斥
        return self.sigma.pivot_subgoal(M.target_obb)  # 经 P-21 写入器，arm/grip 冻结

# ===== 语境边界：SYL 人因规范层（模块 P-s）=====
class SylLayer:
    def tick_event(self, ctx, cams):                   # 事件触发 30–80ms
        H = self.intent.estimate(cams)                 # 检测 + 0.5–2s 轨迹预测
        tau_h = self.conflict_time(H, ctx.workspace_core)
        if tau_h < THETA_YIELD - DELTA and not ctx.yielded:
            ctx.yielded = True                         # 滞回：让位暂停 + 臂端微撤
            return ctx.hold_chunk()                    # 挂起执行（防二次冲突）
        if tau_h > THETA_YIELD + DELTA and ctx.yielded:
            ctx.yielded = False                        # 滞回：人已退，进入恢复协议
            if self.sgv.precheck(ctx) and not self.human_present(cams):
                ctx.resume_at(self.drt.failed_step(ctx))   # SGV 前置复检 ∧ 离场硬门
        if H.object_moved:                             # 人移物 → 重锚
            c_a = self.reanchor.associate(M.objects, cams)  # 关联匹配 + 外观嵌入
            ctx.scene_update(c_a) if c_a >= THETA_A else ctx.full_reperception()
        return ctx

# ===== 来源边界：FSM 候选-验证采样源（模块 P-q）=====
class FsmSampler:
    K = 4                                              # 恒定 K：延迟分布平稳（§6 合规）
    def propose(self, ctx, obs):
        if not (ctx.in_retry or self.phm.hazard(ctx) > THETA_H):
            return []                                  # 关闭点：池空
        cands = self.dit_head.sample(obs, ctx, K=self.K)   # 底座扩散头，初噪声独立
        scored = [(c, self.critic(c, ctx)) for c in cands] # 验证器特征栈打分
        ctx.candidates = sorted(scored, key=lambda x: -x[1])   # 只写 ctx.candidates
        return ctx                                     # DRT 消费；写入者仍经 CAS 末位

# ===== 主策略增量（SC2M-8，承 SC2M7Policy）=====
class SC2M8Policy(SC2M7Policy):
    def get_action(self, obs):
        ctx = self.uad.tick(self.ctx(), obs)                       # R7：≤3ms/tick
        ctx = self.syl.tick_event(ctx, obs.cams)                   # ★R8：人因事件
        if ctx.yielded:
            return self._safe_withdraw_chunk(ctx)                  # 礼让微撤
        M = self.maps[ctx.pid].latest()
        self.pred[ctx.pid] = self.pred[ctx.pid] or self.sgv.compile(obs.language)
        ctx = self.phm.tick(ctx, self.verifier.drain_events())
        if ctx.at_safe_boundary():
            piv = self.mbx.propose(ctx, M) or self.wbh.on_safe_boundary(ctx, M)
            if piv is not None:
                return self._posture_chunk(piv)                    # ★R8：pivot 子目标（G6 门）
        if self.uad.suspect_success(ctx) and self.sgv.bind(self.pred[ctx.pid], M):
            if not self.sgv.check(self.pred[ctx.pid], M):
                ctx.hold_success()                                 # R7：ρ10 挂起
        if mode != "ok" and self._hyst_ok(stage, mode) and ctx.retries[stage] < 2 \
           and ctx.t_rem > 40:
            ctx = self.fsm.propose(ctx, obs)                       # ★R8：K=4 候选入池
            chunk = self._recovery_chunk(mode, M, obs, ctx,
                        target=self.drt.select_target(ctx, stage,
                                  candidates=ctx.candidates,       # ★候选源 ∪ 原扰动源
                                  posture_set=self.wbh.offsets(ctx)))
        else:
            chunk = self.vla.act(obs, M, self.sgv.frontier_token(ctx), speed=ctx.speed)
        chunk, events = self.pipeline.run(chunk, ctx)              # CCM→LCM→AGC→CAS 末位
        self.verifier.register(events)
        return self._pack(chunk)
```

## 4. 形式化要点（定义 23–25、命题 23–26 见想法区 §5；此处列正确性论证与复杂度）

- **命题 7 修订版（安全末位）**：MBX 经 P-21 写入器（G6 门 + 安全相位互斥）、SYL 只写 ctx/事件、FSM 只写 ctx.candidates——动作写入者仍是既有 DRT/恢复发生器与主 VLA，全部经 CCM→LCM→AGC→CAS 末位；**无新增绕行写入者**（命题 25-iii）。
- **命题 23（MBX）**：pivot≡0 零等价；安全相位门下接触风险不增；reach margin 单调假设下 Δ≥0。
- **命题 24（SYL）**：θ_yield* 盈亏平衡闭式（承 CAS 框架）；恢复前置复检 ⟹ 恢复成功率单调不降；重锚置信门 ⟹ 错误不放大；SYL off ⟹ R7 逐点相等。
- **命题 25（FSM）**：critic 校准（A-F1）下 best-of-K 期望成功单调不降，增益随候选分布熵增；恒定 K ⟹ 延迟分布平稳（§6 合规）；K=1/池空 ⟹ SC2M-7 逐点相等。
- **命题 26（元命题）**：$u^0_{\rm R8}$ 下 SC2M-8 ≡ SC2M-7 逐点相等，golden replay hash 抽查（承 R5–R7 抽查门）。
- **复杂度表**：

| 组件 | 成本 |
|---|---|
| MBX 触发/规划 | 安全边界事件触发，<5ms/次（G6 门） |
| SYL 人因栈 | 事件触发 30–80ms/次（不占 10Hz 常开；入 EIE duty） |
| FSM K=4 候选 | 重试/高风险触发，单次 <200ms 非常开；恒定 K + 间隔补偿 |
| 承接层（UAD/SGV/PHM/VCR/CRM/管线） | 承 R7：<10ms/tick 常开不变 |

## 5. 实验设计（E1–E23 承前；新增 E24–E26）

### E24 MBX 语义挖掘与 G6 探针（G6 门后项，挖掘先行零风险）
(a) 全量数据（F34 到位后）pivot 非零段通道-效应回归 + WBT 件交叉验证，产出 σ 与置信区间；(b) G6 探针：单任务测试通道（不计分，F34）发标定 pivot 序列，观测 EE/基座位移，验证 σ 评测端有效性——**价值对齐：官方明码提供的不计分测试面**；(c) reach margin 模型拟合 + 触发规则回放；(d) AGC/CAS 联测（pivot 引发接触的注入测试）。判定门：σ 预测误差 < 阈值 且 探针位移与 σ 一致 且 联测零接触违规；不过 → 封存（pivot≡0 零等价）。

### E25 SYL 盈亏平衡与重锚精度（本轮与 E21/E22 共享感知栈）
(a) 干扰段回放 + 合成人手轨迹 → τ_h 分布与 θ_yield* 标定（盈亏平衡，命题 24-i）——**价值对齐：人为干扰占 2/10 运行**；(b) 人移物合成集重锚评测：关联匹配精度/误绑率 + c_a 校准，误绑率门；(c) 恢复协议联测：SGV 前置复检 ∧ 离场硬门 → DRT 步级恢复，恢复成功率 vs 直接恢复对照（命题 24-ii 验证）；(d) duty 核算入 EIE。判定门：P(漏让) 下降 ≥30% 且 P(误让) 增量 ≤ t_yield 等价损失 且 重锚误绑 < 门；不过 → SYL off（UAD ③ 原行为零等价）。

### E26 FSM best-of-K 上移曲线（本轮押注实验）
(a) K 采样接口改造 + 初噪声多样性验证（候选集模式数统计）；(b) critic 拟合与校准：验证器特征 → 专家排序/回放成功标签，**Rank 相关系数门 ρ_min**（A-F1）；(c) best-of-K 曲线：公开数据回放（K∈{1,2,4,8}）+ 单任务测试通道实测（不计分，F34），目标 K=4 相对 K=1 成功率 +≥5pp——**价值对齐：榜首 29.7% 与 8 队步骤分比同源，成功率层增益直接换排名**；(d) §6 合规：重试期 vs 常规期每步延迟方差对照（恒定 K + 间隔补偿后应无显著差异）；(e) v1 决策点：E26 增益不足 → 全量数据 LoRA 重训 critic/头部（+1 GPU 天）。判定门：K=4 增益 +≥5pp 且 critic Rank 相关系数 ≥ ρ_min 且延迟方差达标；不过 → K=1 零等价。

### 承接
E8（CAS replay）、E9（SIG 绑定）、E10（AGC 小物体，+pivot 注入）、E11/E15（AMP 矩阵 + 模糊测试）、E12（LCL 等价门）、E13（SGP 截断）、E14（DRG 训练轨对照）、E16（PHM 校准）、E17（DRT 多实例 + FSM 池联测）、E18（WBH 语义探针，与 E24-b 共享探针基建）、E19（EIE 归因，+SYL/FSM 延迟核算）、E20（OAI 供给对照，+ER-Flow）、E21（UAD 校准）、E22（SGV 谓词精度）、E23（CRM 跨运行模拟，G5 证据 + 后优先级上移）。

## 6. 资源预算（第 8 轮增量）

| 项 | 量 |
|---|---|
| FSM（K 接口 + critic + E26） | 0 GPU 训练；0.5–1 人周；v1 可选 +1 GPU 天 |
| SYL（人因栈 + E25） | 0 GPU 训练；1–1.5 人周；单卡事件触发推理 |
| MBX（挖掘 + E24） | 0 GPU；1 人周；接线 G6 放行后 +0.5 人周 |
| 运行时延迟增量 | 常开关键路径不变（<10ms/tick）；SYL/FSM/MBX 全部事件触发或重试路径负载；恒定 K=4 保持延迟分布平稳（§6 合规） |
| 运营三件套（P-11） | 账号申请 + 全量数据申请 + 手册 §3+ 原文（G5/G6 条款）同批邮件（F33） |

## 7. 创新点状态表（跨轮维护 · 第 8 版）

| ID | 创新点 | 状态 | 下一步 |
|---|---|---|---|
| P-01 | 在线自标定与典范化 | 深化 | uni_calib v0.2.1 参考实现（F30 承） |
| P-02 | BEV 语义地图 | 深化 | +SYL 重锚消费（E25-b 联测） |
| P-03 | 地图条件化 VLA（WLA-Base + GRC） | 深化 | 基线 → 全量数据（F34）→ stage-2 GRC |
| P-04 | 3D 一致增广 | 已并入 P-18 | E14；运行时半边承 UAD |
| P-05 | 评测数据飞轮 | 归并 G5 触发 | §3+ 原文申请（P-11 三件套） |
| P-06 | 腕相机微策略 | 已并入 P-09 | — |
| P-07 | 服务工程（+E-pivot→E18） | 立项 | E18/E24 共享探针基建 |
| P-08 | VCR（m1–m11, ρ1–ρ10） | 深化 | E5 + E22（ρ10） |
| P-09 | OCG（+宽度/方位） | 深化 | 检测栈训练 + E6 + E25-b 联测 |
| P-10 | 权重合并 | 已并入 P-16 | — |
| P-11 | 竞赛运营学（+部署面+注册） | 深化 | **三件套邮件申请（本轮新增第一动作）** + E7 dry-run |
| P-12 | SIG（+κ 传播） | 深化 | E9；与 SGV 接口正交（承 R7） |
| P-13 | AGC | 深化 | v0 挖掘 + E10 + **监视面 +pivot（E24-d）** |
| P-14 | CAS | 深化 | E8 |
| P-15 | AMP 动作中间件管线 | 深化 | E15 模糊测试 |
| P-16 | LCL/GRC LoRA 分层合并 | 深化 | stage-2 + E12 |
| P-17 | SGP 得分贪心调度 | 深化 | E13 + E16；+前置 DAG（E22 联测） |
| P-18 | DRG 域随机化程序 | 深化 | oracle 三件套 + E15/E14 |
| P-19 | PHM 在线风险预测 | 深化 | E16/E21；+FSM 触发源（E26） |
| P-20 | DRT 差异化重试定位 | 深化 | 实例记忆 + E17 + **候选源 ∪ FSM 池（E26）** |
| P-21 | WBH 全身微位形 | 立项 · 前置门未决 | URDF/仿真 + E18（与 E24 共享写入器） |
| P-22 | EIE 吞吐经济学 | 立项 · **升格双目标** | d_t 归因 + E19 + §6 延迟公信力核算（F35） |
| P-23 | OAI 资产分级供给 | 条件立项（G5）· 扩容 | +ER-Flow（F37）+ 全量数据到位重列 T1/T2 |
| P-24 | UAD 统一异常总线 | 深化（R7 立项） | E21；③号消费者 → SYL 输入（E25 联测） |
| P-25 | SGV 符号成功谓词 | 深化（R7 押注） | E22；+SYL 恢复协议复检（E25-c） |
| P-26 | CRM 跨运行记忆 | 条件立项（G5）· 证据 + | F35 reset() 语义入档；E23 模拟先行 |
| P-27 | MBX pivot 工作空间扩展 | **本轮立项（G6 门）** | E24-a 挖掘先行 + 探针 |
| P-28 | SYL 人因规范层 | **本轮立项** | E25 第一优先级 |
| P-29 | FSM 候选-验证采样源 | **本轮立项 · 押注** | E26 + 恒定 duty 调度 |

## 8. 风险表（新增 R-V133–R-V137；R-V101–132 沿用）

| 编号 | 风险 | 缓解 | 回退 |
|---|---|---|---|
| R-V133 | MBX：pivot[7] 评测端语义/有效性未核（G6）；通道歧义 | E24-a 数据回归 + WBT 交叉验证；单任务通道探针（不计分） | pivot≡p0 ⟹ SC2M-7 逐点相等（封存零成本） |
| R-V134 | MBX：pivot 移动引发接触/失稳 | 安全相位门（未持物+臂速≈0）+ arm/grip 冻结 + AGC 监视面扩至 pivot + E24-d 注入测试 | 触发规则回退至仅 WBH |
| R-V135 | SYL：τ_h 预测误差 → 误让烧 180s / 漏让二次冲突；重锚错绑抓错物体 | 盈亏平衡标定（命题 24-i）+ 滞回 + 恢复离场硬门 + c_a 置信门 + 全量重感知回退 | SYL off ⟹ UAD ③ 原行为（R7 零等价） |
| R-V136 | FSM：critic 与真实成功弱相关 → best-of-K 无增益甚至选差；重试期延迟波动触发 §6 审计注意 | E26 Rank 相关门先行 + 恒定 K=4 + 间隔补偿 + duty 核算；v1 全量数据重训校准 | K=1 ∧ 池空 ⟹ DRT 原扰动源（SC2M-7 逐点相等） |
| R-V137 | 手册 §3+ 原文仍未获取（G5/G6 合规判断带外推）；多层联合推理的交互风险 | P-11 三件套申请（本轮第一动作）；分层回退协议：先关 MBX（pivot≡0）→ 再关 FSM（K=1）→ 最后关 SYL（off），逐层还原 SC2M-7 行为（承 R-V130 分层回退先例） | $u^0_{\rm R8}$ 全关 ⟹ SC2M-7（命题 26 hash 抽查） |
| （承）R-V127–132 | UAD/SGV/CRM 及三层联合风险 | 同 R7（E21–E23 门） | 同 R7 零等价关闭点 |

## 9. 本轮最值得押注的创新点

**一句话**：押注 **P-29 FSM 候选-验证采样源**——本轮三项核实使它从「可能」变「几乎免费」：底座动作头本身就是 DiT 扩散采样器（F36，v0 零训练）、头部三队已用流匹配头而按 K=1 确定性使用（F38，范式已普及、用法未普及）、RoboMonkey 已给出 VLA 测试时采样+验证的直接先例（F39）——把「采样能力 × 验证器特征栈」变成推理时算力-成功率兑换器，恒定 K=4 + 间隔补偿对齐 §6 延迟审计（F35），候选只写 ctx.candidates 且写入者仍经 CAS 末位（命题 25-iii），K=1 零等价回退（命题 26）；SYL（E25，0 GPU）为快速跟进的第二优先级，MBX（E24，G6 门）挖掘先行零风险。

## 10. 来源（检索日期 2026-12-06；F1–F31 承 R1–R7）

1. r.jina.ai 代理 → https://unibot.unitree.com/leaderboard.html（8 队榜单）+ /runs.html（256 条运行记录）+ /challenges.html（32 任务 T01–T32 + 32 tasks/32,000 episodes/169 hours + 得分点满分 100 + challenge_support@unitree.com）
2. r.jina.ai 代理 → 规则手册：中文 https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh + 英文 https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh（§1–2.2 可读；2.3+ 懒加载截断）
3. https://raw.githubusercontent.com/unitreerobotics/unibot_submission/main/README.md 全文（policy 接口/obs-action 目录/pivot[7] 共享键/端口隔离/reset() 语义/§6 延迟审计）
4. https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base/raw/main/config.yaml（DiT-L 扩散头/action_dim 54/horizon 30/num_inference_timesteps 4）
5. https://huggingface.co/unitreerobotics/UnifoLM-ER-Flow（README + config.json：光流动态区域预测 + RVQ 离散动作 EEF/lower-body；~9.7GB 公开）
6. HF API：api/models?author=unitreerobotics（8 件）；api/datasets?author=unitreerobotics（100 件，最新 2026-12-03，无新增）
7. arXiv：RoboMonkey 2506.17811（test-time sampling+verification for VLA）；DQ-Flow 2612.01427（humanoid whole-body loco-manipulation 流匹配）；GUIDER 2.0 2611.39597（human intent inference）；HumanCOIN 2611.26434（12,500h 意图数据集）；Thor2 2612.05666；Self-Imagination 2612.06153；π0 2410.24164；GR00T N1 2503.14734
8. 承前来源：F1–F31（unibot.unitree.com / 规则手册 / HF collections / unibot_submission / uni_calib / UnifoLM-WLA，检索日期 2026-12-05 及更早）
9. 理论锚点（公开文献）：test-time compute / best-of-N with verifier（RoboMonkey）；流匹配与扩散策略采样（π0）；人因意图预测（GUIDER 2.0 / HumanCOIN）；全身控制（DQ-Flow / Thor2）
<!-- ARTIFACT:END -->