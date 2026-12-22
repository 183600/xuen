# 灵感循环 · 跨轮保留文件（想法区、产物区整体覆盖写入）

> 本文件由 xuen 维护：『想法区」「产物区』跨轮保留，每次写入会整体覆盖对应区块。编辑时请保留标记行。

<!-- IDEA:START -->

# 灵感循环 · 第 2 轮（灵感词：轻量化设计 / 视觉-语言-动作模型）

> 检索日期：2026-12-22。目标赛事：Unitree **UniBot World Challenge（UniBot-V1，G1 桌面泛化操作）**。本轮定位：**在 v3 的 12 项冻结清单上“换血 + 深化”，不净增条目**。核心转向：从「技能 + 服务脚手架」升级为「**技能介导的轻量 VLA**」——用轻量化设计约束把 VLA 从黑盒慢策略变成可预算、可门控、可共享的一等部件；把语言理解移出热路径，让动作专家高频且便宜。

## 一、本轮新增或复验的关键事实（相对 v3 的增量）

> v3 已核事实（官方 32 任务/抓取-放置-双手协调、action.pivot[7]、token 三重校验、N 随机、§6 可信度、G1 约 2h 续航/快拆电池/单臂 5 DOF 等）继续有效，不重复抄录。

### 1.1 评测节奏与数据规模（本轮复验）

- TabTabTab 2026-12-18 复盘（本轮经搜索索引复得正文要点；直接抓取仍受 SPA 限制）：**每任务 10 次 × 180 秒**，覆盖五类泛化（位置、干扰物、背景、未见物体、人为干扰）；**8 台真实 G1 并行约 4 小时**，全部调用同一套外部推理服务；团队自报 31.6% 成功率 / 52.1 步骤分（继续作为强队自报证据，非官方榜单）。https://tabtabtab.ai/blog/unibot-challenge
- 官方挑战页复验：32 项桌面任务、32,000 演示、169 小时；数据集 collection 约 33,276 episodes、LeRobot v3、Apache-2.0（https://unibot.unitree.com/challenges.html；https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset）。
- 数据规格（第三方对 32 个 repo 的汇总，检索 2026-12-22）：4 路 640×480、30fps 视频（头部双目 + 双腕相机）、动作/本体状态；约 811GB。这直接给出了轻量化的像素底座：**4 相机 × 640×480 × 30fps，而服务按 chunk 调用**。

### 1.2 轻量化 VLA 的公开证据（本轮新增文献线）

- **Efficient VLA 系统综述**（arXiv:2510.17111，2025-10）：把效率手段归为四类——模型架构、感知特征、动作生成、训练/推理策略；指出核心矛盾是 VLA 的巨大计算/显存需求与边缘实时约束的冲突（https://arxiv.org/abs/2510.17111，检索 2026-12-22）。
- **SmolVLA**（arXiv:2506.01844，2025-06）：**450M** 参数，可在消费级 GPU 甚至 CPU 部署；异步推理使响应快约 30%、固定时间内任务吞吐约 2×；性能可比 10× 更大的 VLA（检索 2026-12-22）。
- **TinyVLA**（arXiv:2409.12514）：422M / 740M / 1.3B 三档，配扩散动作头；论文报告单次动作预测 14ms（A6000）vs OpenVLA-7B 292ms；且动作头选择对成功率影响巨大（同文消融：换成 ACT 头后真机均值大幅下降）。说明“轻量 VLA 成败一半在动作头与训练策略，不全在参数量”。
- **Evo-1**（CVPR 2026）：0.77B 轻量 VLA，强调在压缩时**保留 VLM 的语义对齐**（检索 2026-12-22；https://openaccess.thecvf.com/content/CVPR2026/papers/Lin_Evo-1_Lightweight_Vision-Language-Action_Model_with_Preserved_Semantic_Alignment_CVPR_2026_paper.pdf）。
- 归纳：轻量 VLA 已从“能不能做到”进入“**如何按技能/预算分配计算并保住泛化与接触精度**”的阶段；但上述证据全部来自不同本体/仿真（LIBERO、Meta-World、SO100 等），**迁移到 G1 桌面变形体/接触任务尚未被证明**，这是本轮设计的诚实边界。

### 1.3 隐含算力对照

- v3 引用 TabTabTab 自报：8 台 × 3 张 H20（约 24 GPU）支撑 8 端口。若 v4 的轻量化目标为「每机器人 ≤1 GPU」，则需要在 4 相机、双向动作、4h 马拉松下把单端口边际计算压到原来的约 1/3 以下；这也是把“轻量化设计”列为本轮主轴的现实理由。

## 二、先给直觉，再给严谨定义

### 2.1 轻量化设计

- **直觉**：轻量化不是把每个模块等比例缩小，而是把“昂贵计算”从热路径移走——**只在必须想的时刻调用大模型，只处理必须看的像素，只维护必须留的状态**。轻的是每步的边际成本与最坏尾部延迟，不是能力上限。
- **严谨定义**：对策略系统 $\pi$，定义资源向量
  $$R(\pi)=\bigl(|\theta|,\ \text{FLOPs/tick},\ \text{vision tokens/tick},\ M_{\text{peak}},\ L_{p95},\ T_{\text{cold}},\ \text{GPU}\cdot\text{h/ep}\bigr).$$
  轻量化设计是在任务得分约束下最小化边际资源消耗的受约束优化：
  $$\min_{\pi\in\Pi}\ \mathbb E[C(\pi)]\quad \text{s.t.}\quad \mathbb E[S(\pi)]\ge \mathbb E[S(\pi_{\text{ref}})]-\delta,\ \Pr[L_{p95}>L_{\max}]\le\epsilon,\ \text{每机器人算力}\le 1\text{ GPU}.$$
  关键推论：应优化**期望摊销成本** $\mathbb E[C_{\text{tick}}]=\sum_m \Pr[g_t=m]\,C_m$，其中门控 $g_t$ 决定走轻路径/重路径；而不是只看参数量或峰值算力。

### 2.2 视觉-语言-动作模型（VLA）

- **直觉**：VLA 把“看、听、做”放进一个策略：视觉和语言决定目标与对象，模型直接输出动作。但**语言是任务说明书，不是每帧都要重读的提示词**；把大 VLM 放进 0.5s 级的热循环，等于每次拿整本说明书重新理解一遍再动手。
- **严谨定义**：VLA 是条件策略 $\pi_\theta(a_{t:t+H}\mid o_{\le t}, l)$，其中 $o$ 为多视角图像+本体状态，$l$ 为自然语言指令，$a$ 为动作块。我们采用**技能介导的分解**：
  $$p(s_{1:K},\theta\mid l)\;\prod_k p(a_{\tau_{k-1}+1:\tau_k}\mid o_{\le\tau_k}, s_k,\theta_k),$$
  $s_k=(\text{skill},\text{args},\text{bimanual role},\text{anchor},\text{budget})$ 是类型化技能 token。语言侧 $p(s_{1:K}\mid l)$ 只在指令变化/重规划时运行并缓存；热循环只跑技能条件动作专家。这把“System 2 语义规划”与“System 1 动作控制”解耦，同时保留语言到动作的可追溯接口。

### 2.3 轻量 VLA 与主动视觉

- **直觉**：一个共享的小脑（0.6–1.2B）+ 一个很小的技能条件动作头，绝大多数时刻走“反射”；只有技能边界、不确定、停滞、语义冲突时才请大模型。视觉上也只刷新“在变的东西 + 与当前技能相关的 ROI”，但保留一条低成本全局通道防人为干扰。
- **严谨定义**：LVLA 学生参数 $\theta=(E_v, B_{\text{vlm}}, A_{\text{skill}}, H_{\text{spt}})$，其中 $E_v$ 冻结/量化，$B_{\text{vlm}}$ 为 0.3–0.5B 级 VLM+LoRA，$A_{\text{skill}}$ 为 ~100M 流匹配动作头，按技能 embedding 条件化；目标
  $$\mathcal L=\mathcal L_{\text{BC}}+\lambda_d\mathcal L_{\text{KD}}+\lambda_s\mathcal L_{\text{SPT}}+\lambda_q\mathcal L_{\text{QAT}}.$$
  主动视觉在 token 预算 $B_t$ 下选 patch 子集 $Q_t$：$\max_{Q_t\subseteq P,|Q_t|\le B_t}\ \alpha\,\text{change}+\beta\,\text{skill-ROI}+\gamma\,\text{SPT-U}$（贪心/子模近似），并保留低分辨率全局通道。

## 三、瓶颈再分析（v3 四瓶颈 + v4 三个新推断）

v3 的四个瓶颈（终止检测、1s 级延迟/每机器人多 GPU、纯真机数据、感知/接口一票否决）继续有效。本轮新增以下三条**架构推断**（标注：我们自己的分析，非 TabTabTab 报告或官方结论）：

- **推断 3｜VLA 的“重复编码税”**。数据是 4 路 640×480、30fps；按 14px patch 估算，单路约 $45\times34\approx1568$ 个 visual token，4 路约 6272；$T_a=16$ 在 30fps 下约 0.53s，即重调用频率可达约 2Hz → 单机器人仅视觉 prefill 就可能约 1.2 万 token/s，8 端口约 10 万 token/s，且其中大量像素在相邻 chunk 间几乎不变、指令在整集内固定。LSS 的“缓存切片”减少了慢调用次数，但**每次真正重调用仍为全部像素与完整指令付费**。→ 需要 AVS（主动视觉 token 预算）与固定前缀 KV 缓存。
- **推断 4｜共享后端的“隔离-吞吐矛盾”**。轻量化要共享权重/批处理以服务 N 端口；但共享可变 KV、SPT 窗口、缓存字典、随机数状态会跨端口污染；批处理又使一个慢/离群端口拖高同批其他端口的 p95，而官方 §6 恰好可能公示延迟及波动。→ 权重与只读前缀可共享，**可变状态必须按端口严格隔离**，调度需按 deadline 与公平性而非纯吞吐。
- **推断 5｜轻量化的“接触精度悬崖”**。折叠毛巾、拉拉链、插入等接触丰富/变形体任务对动作精度和视觉细节最敏感；量化、token 裁剪、冻结视觉编码器或蒸馏都可能优先损伤这些任务，而每任务官方仅 10 次评测、噪声大，早期难以发现，失败可能是静默的（SPT 也不确定）。→ 必须按技能分配计算预算：接触技能保留高分辨率 ROI/FP16 动作头/更高重调用率；并设明确回退（cascade 到未压缩/更大模型或禁用 AVS）。

## 四、灵感词映射

### 4.1 「轻量化设计」→ 三层展开

1. **模型轻量化 → I13 LVLA（换血 I4 JSP）**：共享 0.6–1.2B 级“小 VLM + 技能条件动作头”，从大教师（pi0/pi0.5/GR00T/FLUX 3 Action 等强 VLA）做技能感知蒸馏 + DAgger + 量化感知微调；动作头混合精度（W8A8 主干、FP16 动作头），保留语义对齐（冻结/低秩适配，避免灾难性遗忘）。JSP 的“共享骨干 + 蒸馏”目标被吸收并具体化为“轻量 VLA”。
2. **感知轻量化 → I14 AVS（换血 I9 ASA）**：主动视觉与 token 调度；按变化、技能 ROI、SPT 不确定度选择相机/裁剪窗口；未变化 token 复用 temporal KV；保留每 tick 低分辨率全局安全通道防人为干扰。ASA 的动作平滑并入 LVLA 动作头 + LSS 的 RTC/REMAC 式 chunk 拼接，不再单列。
3. **系统轻量化 → 深化 I3 LSS / I11 SUS**：共享权重、只读系统前缀 KV 共享、可变 KV/状态按端口隔离；动态批处理 + deadline 调度 + p95 公平；每端口状态 <~50MB 量级（估算）；量化显存预算与 8h soak 验证。**不新增条目**，把 v3 的“服务架构”真正做成轻量多租户服务。

### 4.2 「视觉-语言-动作模型」→ 三个层次

1. **语言侧：Language-Skill Compiler（深化 I1 SKT）**：把自然语言指令编译为类型化技能程序（技能名、参数、双臂角色、coarse horizon、计算预算），优先用小型 VLM/LLM 解析并缓存，失败回退 rubric 关键词/原始指令端到端。无 task id 约束下，语言是任务规格来源，必须在 episode 起始完成 grounding；未见物体失败时回退 VLA 原语言条件。
2. **执行侧：技能条件轻量 VLA（I13）+ SPT 作为计算门控（深化 I2）**：高频动作由小动作专家生成，重 VLM 只在技能边界/高不确定/停滞/语义冲突/恢复时触发；SPT 的 $u_t$、停滞、进度同时是“何时该重算”的控制器，也是“何时终止”的估计器。
3. **服务与验证侧（深化 I3/I11/RFR/PCG/EVA）**：VLA 推理作为共享服务按 chunk 返回；逐端口断言、延迟与动作统计可审计；PCG 提供 ROI/grounding，RFR 利用 VLA 与 SPT 的分歧触发恢复，EVA 把 token/FLOPs/调用比例/显存/GPU·h 纳入一等报表。

### 4.3 映射回赛事硬约束

- **单一模型 32 任务** → 共享骨干 + 技能 embedding/LoRA 专家，不做 32 个独立策略；技能是条件而非分叉模型。
- **无 task id、仅语言** → LSC 把语言映射为技能程序；grounding 参数（对象/部件/目标）在 episode 开头完成。
- **五类泛化** → 语言/语义保留（不因压缩丢失未见物体/干扰物能力）；AVS 全局安全通道覆盖人为干扰；PCG 覆盖背景/位置变化。
- **N 随机、预约时段、4h、2h 电池** → 共享轻量服务 + 每端口隔离 + 滚动重启 + BRS；轻量化直接降低换电/重启后的冷启动成本。
- **§6 延迟可信度** → p95/波动/动作规律性同报；共享批处理下按端口公平性验收。

## 五、对 v3 清单的换血与冻结

| v3 条目 | v4 处理 | 理由 |
|---|---|---|
| I1 SKT（P0） | **深化**：加 Language-Skill Compiler 与类型化技能程序 | 语言是唯一任务规格；解析应离线/缓存，不占热路径 |
| I2 SPT（P0） | **深化**：兼作计算门控 + 语义验证器 + $p_{\text{hold}}$ | 轻量 VLA 的关键是“何时调用重模型”；SPT 最便宜的信号 |
| I3 LSS（P0） | **深化**：共享多租户轻量服务、前缀 KV、公平 p95；吸收 ASA 拼接 | 轻量化必须落到服务层；ASA 与 chunk 拼接合并 |
| I4 JSP（P1） | **退役并入 I13 LVLA（新槽位）** | JSP 的共享骨干/蒸馏被“轻量 VLA”具体化 |
| I5 RFR（P1） | **深化**：VLA/SPT 分歧诊断，优先廉价恢复 | 轻量模型失误模式需由 SPT 与语义分歧兜底 |
| I6 SBD（P1） | **深化**：蒸馏采样按技能均衡 + 双臂下限 + 难任务加权 | 轻量学生更容易被简单抓放主导 |
| I7 PCG（P2） | **深化**：输出 ROI/grounding，供 AVS 与 BRS 复用 | 主动视觉需要稳定的 ROI 与相机基准 |
| I8 EVA（P2） | **深化**：新增 FLOPs/token/调用比例/显存/GPU·h 报表 | 轻量化收益必须可测、可消融、可证伪 |
| I9 ASA（P2） | **退役并入 LVLA/LSS**；槽位让给 **I14 AVS** | 动作平滑由动作头/拼接吸收；感知 token 预算更缺位 |
| I10 EPC（P1） | **深化**：时间 + VLA 调用/计算预算双配速 | 轻量化的收益是“省下的调用/时间”，需一等预算 |
| I11 SUS（P1） | **深化**：多租户隔离/批处理公平/量化漂移；soak 升至 8–16 端口 | 推断 4：共享服务是新污染源 |
| I12 BIC（P1） | **深化**：support 臂走廉价保持路径；角色条件化 LVLA | 双臂任务天然可省一半重计算，且更稳 |
| **I13 LVLA（P1，新，占 I4 槽）** | 技能条件轻量 VLA：0.6–1.2B + 蒸馏 + 混合精度 + 语义对齐 | 本轮「轻量化设计 × VLA」主产物 |
| **I14 AVS（P2，新，占 I9 槽）** | 主动视觉 token 调度 + 全局安全通道 | 推断 3 的直接对策；4 相机 640×480 的重复编码税 |

**冻结线**：总数仍 12 项，P0=3（I1/I2/I3），P1=6（I13/I10/I11/I12/I5/I6），P2=3（I7/I8/I14）。下一轮只允许换血/深化，不净增。

## 六、本轮一句话下注

**押注：以 0.6–1.2B 的「技能条件化轻量 VLA」+ SPT 门控的双系统 + 主动视觉 token 预算，把单机器人推理从“3×H20 级”压到 ≤1 GPU（目标重调用占比 ≤0.2、视觉 token −50% 以上、p95 不漂移），同时用 Language-Skill Compiler 保住五类泛化的语言 grounding；只换血 I4/I9 两个槽位，不突破 12 项冻结线。**

**当前方案的最大风险**：轻量化（蒸馏/量化/token 裁剪/事件触发感知）可能在接触丰富与人为干扰的长尾任务上造成难以校准的成功率损失，而官方每任务仅 10 次评测、噪声大，容易“省了算力、丢了分数”。

<!-- IDEA:END -->

<!-- ARTIFACT:START -->

# RAPID-SKILL v4: 时空算子 · 组合泛化 · 关键路径配速的 UniBot-V1 通用操作方案

> 检索日期：2026-12-22。基于 v3 迭代：P0 三件套（SKT/SPT/LSS）冻结并深化；I9 ASA 并入 LSS 后退役，腾出名额给 **I13 SCE 技能组合引擎**；I1 SKT 升级为 **ST-SkillGraph（时空技能图）**，I2 SPT 升级为 **相位-谓词进度头**，I7 PCG 升级为 **STG 时空场景图**，I10 EPC 升级为 **组合 DAG 关键路径配速**；清单仍为 12 项（P0=3，P1=6，P2=3），净增 0。灵感词：时空推理 / 技能组合。赛事事实沿用 v3 的 2026-12-22 复验，新增文献仅作方法学参照（见 §18）。

## 0. 本轮更新摘要（v3 → v4）

| 维度 | v3 | v4（本轮） | 依据 |
|---|---|---|---|
| 技能表示 | rubric 派生的 skill token + 参数 + 双臂模式 | **时空技能算子**：类型化参数 + 时空 pre/post 谓词 + 相位骨架 + 时长分布 | “技能组合”需要可检验的前置/后置条件；TAMP/神经符号技能文献 |
| 进度/终止 | 视觉进度 + p_done + 双臂差分特征 | **单调相位 HSMM 后验 + 后置谓词成立 + 剩余时长估计** | 解决推断 3 的“伪完成”；为 EPC 提供时间估计 |
| 感知 | PCG：FOV/色彩规范化 + grounding | **STG 时空场景图**：4 相机融合、跨帧跟踪、3D 关系谓词、遮挡/人为干扰处理 | 时空推理需要关系语义与时间持续性 |
| 组合规划 | 指令→技能序列靠 LLM/关键词 + SPT 闭环 | **I13 SCE**：目标谓词解析 + 反向链/A* + 可行性校验 + 组合代数（`;`、`∥`、条件、重试） | 推断 4 的组合失配；Decompose & Recompose、STACK、Scene Graph Atomic Skills |
| 时间预算 | 线性配速曲线 $V_i(t)$ | **组合 DAG 关键路径 + 松弛感知配额 + 在线重配速** | 双臂并行使线性步骤相加失真；T18 的 stabilize–manipulate 重叠 |
| 双臂 | lead/support 角色 + 同步切片 | 写成 `lead ∥ support` 并行算子 + 时间区间包含约束 + 相位对齐 | 统一到组合代数，可被 SCE 规划与验证 |
| 服务缓存 | 技能+参数+状态桶+指令哈希 | 键加入**时空谓词状态哈希 + 相位桶 + 计划版本**；吸收 ASA 动作拼接/平滑 | 关系状态变化必须使缓存失效；I9 与 LSS/RTC 拼接重叠 |
| 清单 | 12 项（P0=3/P1=6/P2=3） | **仍 12 项**；I9 退役并入 I3；新增 I13 SCE | 遵守冻结线：只换血/深化，不净增 |

**一句话**：v3 让技能“可计分、可配速、可双臂协调”；v4 让技能“**可检验、可组合、可排程**”——用时空谓词把“做完”变成可验证的关系与相位，用组合代数把 32 个任务重组成可规划的长程计划。

## 1. 赛事、接口与预算（沿用 v3 复验，只列与 v4 直接相关的约束）

### 1.1 任务与排名

- 官方定义：**32 项真实世界桌面操作任务，涵盖抓取、放置与双手协调**；32,000 演示 / 169 小时；5 类泛化（位置变化、干扰物、背景差异、未见物体、人为干扰）；通才赛道单模型；按平均成功率（首要）与步骤分（次要）排名（https://unibot.unitree.com/challenges.html，检索 2026-12-22）。
- 每任务 180s、10 次评测；排名目标 $\max\mathbb E[S_{\text{succ}}]$，$\mathbb E[S_{\text{step}}]$ 作 tiebreaker。官方排行榜仍 Coming Soon；TabTabTab 自报 31.6% / 52.1 仅作强队证据（2026-12-18）。
- 对 v4 的含义：5 类泛化 + 32 任务共享技能 → **组合泛化**是自然切口；180s × 10 次 → 需要**可验证的完成**与**关键路径配速**。

### 1.2 接口要点（https://github.com/unitreerobotics/unibot_submission，检索 2026-12-22）

- policy 类：`metadata`（control_space / obs_delta_indices / image_resize / action_chunk_size / token）+ `get_action(obs)` + `reset()`。
- 观测 4 相机 480×640 RGB + 双臂 7+7 + 双 EE 位姿 6+6 + 双夹爪 1+1 + 下肢 15 + language；动作含 `action.pivot[7]`（shared，joint/ee 都必须返回）+ 双臂 joint 或 ee + 双夹爪 + `meta.token`（握手 + 每步校验）。
- `action_chunk_size` $T_a$ 在 metadata 固定；`get_action` 一次返回双臂同步的 $T_a$ 步。
- **N 台机器人由主办方另行公布、随机顺序评测**；端口 8765 起且数量精确等于 N；两种部署：每端口独立进程 / 共享模型 + 并发与状态隔离调度。
- **§6 可信度**：逐步响应延迟及波动、动作统计规律可能随成绩公示。

### 1.3 双臂 rubric 实证（v3 复验，v4 用作组合示例）

| 任务 | rubric | 时空/组合解读 |
|---|---|---|
| T16 叠毛巾 (Hard) | 挥正 20→上下对折 20→抓左对折 20→抓右对折 20→放旁边 20 | `symmetric` 双臂；对折的 post 谓词是左右角点对齐/间距收敛；human 注记“将叠完的毛巾翻开”= 关系回滚 |
| T19 拉上拉链 (Medium) | 摆正收纳包 50→拉上拉链 50 | `leader-follower`：support 固定拉链座/布料，lead 拉头；post 谓词 `zipper_closed` + 时间区间包含 |
| T18 收拾书包 (Medium) | 抓文具盒 25→抓书包拉过来 25→放入 25→拉上拉链 25 | 步骤 2+3 是 `pull_bag ∥ place_into` 的并行组合；SCE 应自动产出并行 DAG 而非线性四步 |

### 1.4 G1 本体约束（https://www.unitree.com/cn/g1，检索 2026-12-22）

- 续航约 2h、9000mAh 快拆电池；单臂 5 DOF（标准版无腕部）、负载 2–3kg、臂展 0.45m、腰部 1 DOF；下肢通过 `action.pivot[7]` 补偿。含义：双臂协调与工作空间补偿优先用 pivot/腰部；换电自检见 SUS/BRS。

## 2. 头部证据、瓶颈与可攻击缺口

### 2.1 TabTabTab 公开证据（自报，非官方榜单）

沿用 v3：31.6% 成功率 / 52.1 步骤分；FLUX 3 Action 主模型 + Qwen3.5-9B LoRA orchestrator（每 0.5s 看相机）；整任务 prompt 0.19 progress/0% 成功 → 子任务 prompt 0.76/31%；orchestrator 选步 93.7%、终止检测 17%→90%；32 步计划按 16 步服务、隔次真跑其余缓存；8 台 × 3 张 H20；纯真机数据；相机 FOV 不匹配一票否决；夹爪故障靠 live monitor；同 checkpoint 同场景 17% 翻转、100 episodes 约 12pp 分辨率。

### 2.2 v3 两个架构推断（保留）

- **推断 1｜双臂计划代际撕裂**：16/32 缓存切片下单臂思维会导致左右臂拿到不同代际计划；fold/zip 的亚秒级相位配合下一次撕裂 ≈ 一次失败。
- **推断 2｜长会话性能漂移**：N 端口 × 4h+ × 数千 episodes 的 Python 服务存在泄漏/状态污染/GPU 漂移，后段 p95 与成功率悄悄劣化，而官方 §6 会把延迟波动计入可信度。

### 2.3 v4 新增两个架构推断（来源：我们的分析，非 TabTabTab 报告）

- **推断 3｜“伪完成”缺口**：SPT 的视觉进度与终止无法验证物体间空间关系是否满足 rubric 语义；在 5 类泛化下，“视觉像完成但关系错误”（文具盒在书包旁边、毛巾未对齐、拉链未咬合）会造成假阳性。TabTabTab 的 17%→90% 解决“何时停”，未解决“停得对不对”。
- **推断 4｜“组合失配”缺口**：指令→技能序列缺少形式化 pre/post 与时间约束，泛化到未见物体/位置或长程任务时会出现前置条件不成立、并行/串行错排、线性时间预算失真（T18 的重叠步骤）。

### 2.4 可攻击缺口（v4 视图）

G1 技能终止/进度（SPT+）；G2 延迟/成本（LSS）；G3 技能共享（SKT+）；G4 真机失败恢复（RFR）；G5 感知/接口鲁棒（PCG/STG）；G6 时间预算治理（EPC+）；G7 长会话稳定性（SUS）；G8 双臂协调（BIC）；**G9 时空关系语义校验（STG/SPT+）；G10 技能组合合法性与组合泛化（SCE）**。

## 3. 系统总览（v4）

```
4 相机 + 双臂/夹爪/下肢状态 + 指令 l（无 task id）
        │
        ▼
[PCG/STG 感知规范化：FOV/裁剪/色彩/背景 → 4 相机 3D 跟踪 → 时空场景图 G_t]
        │  （物体/部件/手节点 + 空间关系概率 + 关系时间区间 + 不确定性）
        ├───────────────► [I2 SPT+ 相位-谓词头]
        │                    ├─ 相位后验 α_t(k)（单调 HSMM）
        │                    ├─ 后置谓词概率 p(post_s | G_t)
        │                    ├─ 剩余时长 T_rem 与 stall/rollback
        │                    └─ 输出 ρ_t → EPC；谓词违反 → RFR
        ▼
[I13 SCE 技能组合引擎：指令/目标谓词 Φ_g → 反向链/A* → 组合 DAG]
        │  （技能算子库 I1：pre/post + 相位骨架 + 参数绑定；可行性模型；LLM 回退）
        ▼
[I10 EPC 关键路径配速：DAG 关键路径/松弛 → 配额 c_s → 在线重配速 / SECURE]
        │
        ▼
[技能条件策略：WAM/VLA，技能边界/谓词违反/停滞时调用]
        │
        ▼
[I3 LSS：技能级缓存 + 时空状态哈希键 + 投机执行 + 级联 + deadline + 双臂同步切片]
        │  （吸收 I9 ASA：chunk 拼接/平滑；plan_generation_gap==0）
        ▼
[快技能控制器 30–50Hz] → [I12 BIC 并行算子 lead ∥ support / pivot 补偿]
        │
        ▼
[I5 RFR 谓词违反恢复] → [I11 SUS 状态卫生/泄漏审计/soak]
        ▲
        └── I1 ST-SkillGraph / I6 SBD 组合均衡采样 / 真机失败飞轮 / 离线组合语料
```

## 4. 形式化框架（v4 核心）

### 4.1 时空场景图与软谓词

$$G_t=(V_t,E_t,A_t),\quad x_v\in SE(3),\quad p_t(r\mid u,v)\in[0,1]$$
节点 $v$：物体/部件/手/容器；边 $r\in\mathcal R=\{\text{on, in, inside, held, near, aligned, touching, occluded, supports, open, closed, zipped}\}$；$A_t$ 记录关系区间、速度、接触相位与可见性历史。软谓词 $\phi(G_t)\in[0,1]$ 由几何与关系分类器给出，例如：
- `inside(pencil_case, backpack)`：包含/深度关系 + 可见性；
- `grasped(R, obj)`：夹爪闭合 + 手-物相对位姿稳定 + 接触；
- `aligned(towel_L, towel_R)`：两角点/边缘距离与朝向误差在阈值内；
- `zipper_closed(zipper)`：拉头位置 + 齿合关系 + 时间持续。

谓词带**不确定性**：遮挡/人为干扰时输出 $[0,1]$ 的置信度与 `unknown` 标志，触发主动感知或保守保持，而非硬判。

### 4.2 时间关系与相位骨架

事件 $e$ 的区间 $I_e=[t_s,t_e]$；区间关系用 Allen 代数（`before, meets, overlaps, during, starts, finishes, equals`）或轻量约束：`phase_order(P_i,P_j)`、`max_gap(P_i,P_j)`、`min_hold(P_i)`。技能相位骨架 $\pi_s=(P_1,\ldots,P_K)$ 定义允许的相位顺序与时长分布（HSMM）：$P_1$=approach、$P_2$=contact、$P_3$=manipulate、$P_4$=release、$P_5$=verify（按技能实例化）。相位只能停留或前进，禁止跳跃/回退（回退检测为失败信号）。

### 4.3 时空技能算子

$$s=\langle \mathrm{id},\ \theta,\ \mathrm{pre}_s(\theta),\ \mathrm{post}_s(\theta),\ \pi_s,\ \bar t_s\rangle$$

- $\theta$：类型化参数，如 `held: Object`, `target: Container`, `part: ZipperTab`, `arm: {L,R}`, `anchor_pose: Pose`；
- $\mathrm{pre}_s,\mathrm{post}_s$：时空谓词集合（可含 `min_hold` 等时间约束）；
- $\pi_s$：相位骨架与时长分布；
- $\bar t_s$：演示统计耗时（均值/方差/分位数）。

示例（T18 的 `place_into`）：

```python
skill = {
  "name": "place_into",
  "args": {"held": "pencil_case", "target": "backpack"},
  "pre":  {"grasped(lead, pencil_case)", "open(backpack)", "near(lead, backpack)"},
  "post": {"inside(pencil_case, backpack)", "released(lead, pencil_case)"},
  "phases": ["approach", "align", "insert", "release", "verify"],
  "bimanual": {"mode": "leader-follower", "lead": "R", "support": "L",
               "support_anchor": "pulled_close(backpack)",
               "interval": "support ⊇ lead.manipulate"},
  "time": {"mean": 8.4, "p90": 13.0}
}
```

### 4.4 组合代数与合法计划

- 顺序 $s_1;s_2$：存在绑定使 $\mathrm{post}_{s_1}\models\mathrm{pre}_{s_2}$，或存在桥接谓词 $\beta$ 使 $\mathrm{post}_{s_1}\models\beta$、$\beta\models\mathrm{pre}_{s_2}$；
- 并行 $s_1\|s_2$：前置条件兼容；空间不冲突（工作空间不相交，或满足 `supports`/`stabilizes` 关系）；时间约束满足（同步相位或区间包含）；
- 条件 `if φ then s1 else s2`；重试/恢复 `retry(s, φ_fail)`；
- 组合计划是 DAG $D=(V,E,\ell)$，节点为带绑定 $\theta$ 的技能，$E$ 为先后边，$\ell$ 为时间区间约束。**合法** = 存在参数绑定与调度满足所有 pre/post/时间约束；规划目标：

$$\max_{D,\theta}\ \sum_{s\in D} w_s\,\hat P_s(\theta)\quad \text{s.t. } \mathrm{Valid}(D,\theta,G_0),\ \ L_{\text{cp}}(D,\theta)\le 180-t_{\text{reserve}}$$

其中 $w_s$ 来自 rubric 权重，$\hat P_s$ 为技能/组合成功率预测，$L_{\text{cp}}$ 为 DAG 关键路径期望时长。

### 4.5 相位-谓词进度与剩余时长

设 $z_t\in\{1,\ldots,K\}$ 为隐藏相位，转移矩阵 $T_{ij}=0$ 对 $j<i$（单调），发射 $e_t(k)=p(o_t\mid z_t=k)$ 由视觉特征、本体状态与关系嵌入给出。前向-后向：

$$\alpha_t(k)=\frac{\alpha_{t-1}T_{\cdot k}\,e_t(k)}{\sum_j \alpha_{t-1}T_{\cdot j}\,e_t(j)},\qquad \rho_t=\sum_k w_k\alpha_t(k)$$
$$\hat T_{\text{rem}}=\sum_k \alpha_t(k)\,\mathbb E[T_{\text{rem}}\mid z_t=k],\qquad \text{phase\_reversal}=P(z_t<z_{t-1})$$

终止判据：$\alpha_t(K)\ge\tau_{\text{phase}}$、$p(\mathrm{post}_s\mid G_t)\ge\tau_{\text{post}}$、连续 $N_{\text{on}}$ 帧成立，且无相位回退。$\tau$ 用共形校准设定。

### 4.6 关键路径配速

节点期望时长 $\tilde t_s=\bar t_s\gamma_s$（$\gamma_s$ 难度系数）。DAG 上计算最早开始 $ES_s$、最早完成 $EF_s$、最晚开始 $LS_s$、最晚完成 $LF_s$、松弛 $\mathrm{slack}_s=LS_s-ES_s$，关键路径 $L_{\text{cp}}=\max_{\text{path}}\sum_{s\in\text{path}}\tilde t_s$。配额：

$$c_s=\tilde t_s+\beta\cdot\mathrm{slack}_s,\qquad \sum_{s\in\text{path}}c_s\le 180-t_{\text{reserve}}$$
$$V_i(t)=\sum_{s\ \text{已完成/应完成}} w_s \cdot \mathbb 1[t\ge EF_s^{\text{expected}}]$$

在线：用 $\alpha_t,\hat T_{\text{rem}}$ 更新实际/剩余时长，重算关键路径与 slack，再做 PACE-UP/DOWN/SECURE。并行双臂节点在 DAG 中共享时间轴，不再线性相加。

## 5. I1 SKT+：ST-SkillGraph（P0，冻结，深化）

- **技能库**：32 个 `info.json` 的 `score_steps`（约 100 个子目标）→ 约 12 个共享技能算子 + 参数 schema + 时空 pre/post + 相位骨架 + 双臂模式；保留 v3 的 `symmetric / leader-follower / sequenced` 模式谱。
- **从 32k 演示自动抽取**：
  1. 用 rubric 顺序 + VLM/变化点 + DTW 对齐子目标帧区间（v3 管线）；
  2. 在每个子目标起点/终点抓取 STG 快照，抽取关系谓词真值（`inside/on/held/aligned/zipped` 等），统计 pre/post 候选；
  3. 对左右臂 EE 速度同时超阈区间做时间重叠统计，得到双臂模式与并行区间；
  4. 统计相位时长分布（均值/方差/p90）与失败/回滚模式（如“翻开毛巾”“拉开拉链”= 关系回滚）；
  5. VLM 抽检 10% 谓词与相位标签；置信度低的谓词标为 `unknown`，不进入硬约束。
- **资产产出**：`ST-SkillGraph`（任务 × 子目标 × 技能算子 × rubric 权重 × 演示帧区间 × pre/post 谓词 × 相位分布 × 双臂模式谱）；作为 I13 SCE 的算子库与 I2 SPT+ 的训练标签源。
- **风险**：rubric 歧义、关系谓词噪声、接触/遮挡导致标签缺失 → 软谓词 + 抽检 + `unknown` 传播 + 第一周谓词质量 kill gate（见 §17）。

## 6. I13 SCE：Skill Composition Engine（P2，新，占退役 I9 名额）

### 6.1 动机

- 32 任务共享约 12 技能、5 类泛化 → 组合泛化是低成本高杠杆的泛化轴（推断 4）。
- 现有指令→序列靠 LLM/关键词，无 pre/post 检查、无并行/串行合法性、无时间 DAG；长程任务容易“选错技能顺序”或“把可并行步骤串行化”。
- 方法学参照：Decompose & Recompose、STACK、Scene Graph Atomic Skills、GSR、神经符号技能/TAMP 的 pre/post + 规划器组合。

### 6.2 架构与流程

1. **目标谓词解析**：指令 + rubric 文本 → 目标谓词集合 $\Phi_g$（如 `inside(pencil_case, backpack) ∧ zipped(backpack)`）与对象绑定；LLM 只做语义解析，不直接决定低层动作。
2. **状态估计**：STG 给出初始状态 $G_0$ 与谓词真值（含置信度）。
3. **组合规划**：在技能算子上做反向链/A* 搜索，从 $\Phi_g$ 反向找 $\mathrm{post}_s\models\phi$ 的技能，检查 $\mathrm{pre}_s$，生成 DAG；对并行候选检查空间/时间兼容性；对双臂用 `lead ∥ support` 模板。
4. **可行性校验**：符号检查（pre/post/时间）+ 学习式可行性模型 $\hat f_\phi(s,\theta,G_t)$（从演示/失败日志训练的小模型，输出成功率/风险）；低置信度组合进入保守分支或回退。
5. **回退**：无合法计划 / 可行性低于阈值 → 回退 v3 的 LLM/关键词序列 + SPT 闭环（不阻塞参赛）；记录失败组合进入组合语料。
6. **执行中重规划**：SPT+ 检测谓词违反/相位回退/停滞 → RFR 修复技能（本身也是算子）→ 失败则 SCE 局部重规划剩余 DAG；EPC 提供剩余时间预算。

### 6.3 规划伪代码

```python
def compose(instruction, G0, skill_lib, budget_s, t_rem):
    goal = parse_goal_predicates(instruction)          # Φ_g, bindings
    if goal is None:
        return fallback_llm_sequence(instruction)      # v3 fallback
    # backward chaining / A* over (predicate_state, partial_plan)
    frontier = [(G0, empty_plan, cost=0.0)]
    best = None
    while frontier:
        state, plan, cost = pop_min(frontier)
        if entails(state, goal):
            best = plan; break
        for s, theta in ground_skills(skill_lib, state, goal):
            if not soft_holds(s.pre, state): continue   # precheck
            new_state = apply_symbolic(state, s, theta)
            if not temporal_feasible(plan + s, t_rem): continue
            if predicted_success(s, theta, state) < tau_feas: continue
            push(frontier, (new_state, plan + s, cost + skill_cost(s, theta)))
    if best is None:
        return fallback_llm_sequence(instruction)
    dag = lower_to_dag(best)                           # parallelize compatible nodes
    dag = add_bimanual_templates(dag, skill_lib)       # lead ∥ support, interval constraints
    if not verify_dag(dag, G0, budget_s):
        return fallback_llm_sequence(instruction)
    return dag

def verify_dag(dag, G0, budget_s):
    # symbolic pre/post + temporal interval + critical path budget + workspace conflict
    return (pre_post_chain_ok(dag) and temporal_intervals_ok(dag)
            and critical_path(dag) <= budget_s and no_workspace_conflict(dag))
```

### 6.4 组合语料与 held-out 组合划分

- 从 32k 演示抽取每条 episode 的技能序列（约 12 技能词表）与子目标帧区间，构造**组合语料**：技能对/三元组、先后顺序、并行重叠、pre/post 状态快照、恢复片段。
- **held-out 组合划分**（用于 EVA）：按“未见技能对/三元组/顺序”留出，不从训练任务直接复制；分别评测 SCE 零样本组合与策略执行。
- **组合增强**：在谓词兼容检查下重组演示片段（例如从 T18 抽 `pull_bag` 与从另一任务抽 `place_into` 组合），生成合成技能序列；仅用于训练/评测，不改变官方任务定义。

### 6.5 风险与 kill criteria

- 符号谓词噪声 → 软谓词 + 置信度门控 + 学习式可行性模型；SCE 只产出候选，最终动作仍由策略与 RFR/EPC 把关。
- 组合搜索爆炸 → 限制技能库/搜索深度，用 rubric/指令先验剪枝；A* 启发式用 rubric 权重与剩余预算。
- **Kill**：SCE 在 held-out 组合上计划合法率 <80%，或零样本组合成功率不优于 v3 的 LLM 序列 + SPT 闭环（配对 100 episodes）→ 降级为“离线组合语料 + 评测指标”，执行仍用 v3 回退，不阻塞主线。

## 7. I2 SPT+：Phase-Predicate Progress Head（P0，冻结，深化）

- **结构**：冻结 DINOv2/SigLIP + 轻量时序 Transformer/GRU（10–50M，<20ms，每 8–16 tick 一次）；输入 $o_{t-L:t}$、本体状态、技能 token/参数、STG 关系嵌入、双臂差分特征。
- **头**：
  1. 相位后验 $\alpha_t(k)$（单调 HSMM，输出转移约束后的后验）；
  2. 后置谓词概率 $p(\mathrm{post}_s\mid G_t)$（可复用 STG 软谓词并做时序平滑）；
  3. 剩余时长分位数 $\hat T_{\text{rem}}$（用于 EPC 与 RFR 预算）；
  4. stall / rollback / 相位回退 / 支撑保持 $p_{\text{hold}}$。
- **损失**：相位 CE + 单调/顺序正则 + 谓词 focal BCE + 剩余时长分位数/分位回归损失 + 边界/停滞检测 + 校准正则；标签来自 rubric 顺序、STG 谓词、VLM 伪标注、变化点/DTW、人工抽检 10%。
- **终止**：$\alpha_t(K)\ge\tau_{\text{phase}} \land p(\mathrm{post}_s)\ge\tau_{\text{post}}$ 持续 $N_{\text{on}}$ 帧且无相位回退；共形校准 + 滞回（$\tau_{\text{post}}\approx0.85$–0.9，$N_{\text{on}}=2$–3）。
- **与 EPC/RFR 耦合**：$\rho_t,\hat T_{\text{rem}}$ 喂 EPC 重配速；谓词违反/相位回退触发 RFR；$p_{\text{hold}}$ 供 BIC support 臂 drift 检测。
- **Kill**：相位边界 F1 <0.8，或谓词头不优于纯视觉终止（配对 100 episodes）→ 保留相位/剩余时长作辅助，终止回退 v3 SPT + VLM 监控；谓词头降级为监控/离线标签。

## 8. I3 LSS：Latency- & Cost-Aware Skill Serving（P0，冻结，含 ASA 并入）

- **缓存键**：$k=(\text{skill id},\theta,\mathrm{hash}(\text{predicate state}),\text{phase bucket},\text{instruction hash})$；谓词状态哈希变化、相位跃迁、技能切换、停滞/回滚/OOD/故障均使缓存失效；缓存条目带计划版本号。
- **投机执行/级联/deadline**：保持 v3：$T_a$ 固定，内部 $H_{\text{plan}}=kT_a$，慢模型每 $k$ 次请求跑一次；不确定性 $u_t$ 门控慢调用；deadline 调度；共享后端批处理；p95/动作规律性监控。目标慢调用 -50%、GPU/机器人 ≤1。
- **双臂同步切片硬约束**（保留）：同源同代、版本号同步推进、成对失效、`plan_generation_gap==0`；BIC 的 support 低频重规划单独走低频通道。
- **吸收 I9 ASA**：动作反向/抖动惩罚 + 时序集成 + RTC/REMAC 式 chunk 拼接与平滑，按技能/相位调平滑强度；避免技能边界与 chunk 边界的动作跳变。ASA 不再单列。
- **成本模型**：$C_{\text{ep}}=N_{\text{slow}}T_{\text{slow}}+N_{\text{fast}}T_{\text{fast}}+N_{\text{orc}}T_{\text{orc}}$（GPU·s）；success per GPU·h 与 $/100 episodes 为一等指标。
- **风险**：缓存陈旧 → 时空状态哈希/短有效期/动作异常回退每 chunk 慢模型；同步开销 → 仅在计划生成时同步，不引入额外慢调用。

## 9. I10 EPC：Critical-Path Endurance-Pacing Controller（P1，深化）

### 9.1 动机

排名是 32 任务 × 10 次 × 5 类泛化的平均成功率/步骤分——耐力赛。v3 的线性配速把步骤时长直接相加，忽略 T18 式并行重叠与恢复松弛；v4 用组合 DAG 关键路径配速。

### 9.2 离线：DAG 关键路径与配额

对组合 DAG $D$：$\tilde t_s=\bar t_s\gamma_s$（接触丰富/变形体技能 $\gamma\in[1.3,1.6]$；简单抓放 $\gamma\in[0.8,1.0]$）；计算 $ES,EF,LS,LF,\mathrm{slack}$ 与关键路径 $L_{\text{cp}}$；配额 $c_s=\tilde t_s+\beta\cdot\mathrm{slack}_s$，路径约束 $\sum_{\text{path}}c_s\le 180-t_{\text{reserve}}$（$t_{\text{reserve}}\approx20$–30s）。配速曲线 $V_i(t)$ 按关键路径节点的期望完成时刻累计 rubric 权重；非关键路径节点用松弛吸收延迟。

### 9.3 在线：重配速与 SECURE

每 SPT 周期用相位后验/剩余时长更新 $\hat T_{\text{rem}}$ 与关键路径，得到进度偏差 $e_t=\rho_t-V_i(t)$：
- $e_t>0$：PACE-DOWN，降低接触技能速度/提高确认帧数；
- $e_t<-\theta_{\text{slow}}$：PACE-UP，提高慢调用频率、启用更激进重定时（接触技能除外）、对“低权重且无后续依赖”的步骤降级执行；
- $e_t<-\theta_{\text{skip}}$：SECURE，在剩余 DAG 中选“期望 rubric 分 / 剩余时间”最大的可达子集（近似背包/按关键路径剪枝），或直接 SECURE 已完成部分。
元动作：CONTINUE / SWITCH / RECOVER / REPLAN / PACE-DOWN / PACE-UP / SECURE / YIELD。决策规则 $\max_a \mathbb E[\hat P_{\text{succ}}(t+\Delta)\mid a]$ s.t. 时间/慢调用预算；$\lambda_{\text{time}}(e_t)$ 随落后自适应。

### 9.4 ATR 与耦合

$$\mathrm{ATR}=1-\frac{t_{\text{stall}}+t_{\text{wait}}+t_{\text{redundant}}}{180}\quad (\text{目标}\ge0.85)$$
SPT+ 提供 $\rho_t$、stall、相位/剩余时长；LSS 为 PACE-UP 提供慢调用预算；RFR 重试上限由节点剩余配额与 DAG slack 决定；SCE 提供 DAG 与依赖关系（降级前查后续依赖）。

### 9.5 风险与 kill

- 配速过拟合演示时长 → 在线校准 + 温和阈值；EPC 只建议，最终过元控制器安全门。
- 降级破坏后续前提 → 仅对无后续依赖且谓词可放弃的节点降级；SCE/STG 检查。
- **Kill**：EPC on 使成功率下降 >2pp（配对 100 episodes）→ 关闭 PACE-UP 降级，仅保留 ATR 监控与 SECURE；若关键路径不优于线性配速，回退 v3 线性曲线。

## 10. I11 SUS：System Endurance & State Hygiene（P1，保留 + v4 扩展）

- **威胁模型**：沿用 v3 的内存泄漏、状态污染、计划代差、GPU 漂移、吞吐漂移、服务崩溃、本体漂移；v4 新增：STG 跟踪缓冲/关系历史泄漏、相位后验与剩余时长状态残留、SCE 计划/组合缓存跨 episode 污染、组合语料检索缓存无淘汰。
- **对策**：每 episode 边界断言 RSS/缓存条目/队列深度/STG 节点数/计划版本；`reset()` 全量自检清单加入 STG 历史、相位状态、EPC 配额、SCE 计划、RFR 计数；episode 唯一 id 校验；滚动重启 worker（episode 边界、互斥）；p95 滑窗漂移告警；启动预分配/温度采样/恒定批窗口。
- **验收**：soak ≥8h，N 端口全并发 + 32 任务观测回放（含组合边界、遮挡、人为干扰注入）；零 OOM/未处理异常、p95 漂移 <10%、每集断言零违约、动作有效性 100%；连续 1000 集状态卫生单测；kill -9 后 <5s 恢复且后续集无残留。
- **BRS 换电 SOP**：沿用 v3：快拆电池 → 上电 60s 自检（零位/夹爪/4 相机 FOV/曝光/基准帧 + dry-run）；自检复用 PCG 的 canonical check；电池后勤 8 台 × 4h 约 8–12 块循环（估算）。
- **Kill**：soak 不达标且修复成本高 → 回退官方方案①每端口独立进程，牺牲成本保可信度。

## 11. I12 BIC：Bimanual Coordination（P1，保留 + 统一到组合算子）

- **并行组合算子**：双臂动作写成 $s_L\|s_R$，角色 `lead` / `support`，时间约束 `interval`（如 `support ⊇ lead.manipulate`、`phase_sync(lead.P2, support.P2)`）；三种模式：`symmetric`（对折/抖毛巾）、`leader-follower`（拉书包/放文具盒、扶布料/拉拉链）、`sequenced`（交接）。
- **执行**：support 臂低频保持（每 2–4s 或 $p_{\text{hold}}$ 触发），lead 臂走常规 LSS；双臂同步切片（同源同代、版本号、成对失效、`plan_generation_gap==0`）；相位对齐；工作空间不足优先 `action.pivot[7]`/腰部；轻量 EE 轨迹干涉检查；终止由 SPT+ 双臂差分 + 关系谓词 + 交接点验证。
- **数据/训练**：32k 演示统计双臂并动率与模式谱（v3），v4 进一步抽取并行区间与 support 锚点谓词；消融显式角色 vs 端到端、support 低频 vs 同频、同步切片 vs 独立切片。
- **目标/风险/kill**：双臂分项 +5–15pp；`plan_generation_gap` 恒 0；标注噪声/过度结构化 → 端到端 fallback；显式角色不优于端到端 → 降级为同步切片 + support 保持。

## 12. 其余模块（v4 深化摘要）

- **I4 JSP（P1）**：共享骨干 + selector/SPT/action 三头联合训练；教师（Qwen3.5-9B 级）蒸馏到 1–3B；DAgger 闭环；v4 加组合 token/技能算子 embedding 与组合语料联合训练；分阶段防不稳。
- **I5 RFR（P1）**：v3 命令-观测夹爪一致性、跟踪误差、反向率、SPT 停滞/回滚、人手检测；v4 新增**时空谓词违反**（pre/post 失败、关系回滚如毛巾翻开/拉链拉开、相位回退、支撑漂移）作为一等失败签名；恢复动作是带 pre/post 的技能算子（re_grasp/re_align/re_insert/re_fold/yield），重试预算由 EPC DAG slack/剩余配额决定；真机失败飞轮，仿真只做压力测试。
- **I6 SBD（P1）**：技能级采样 $p(s)\propto N_s^\alpha$（$\alpha\in[0.3,0.5]$）+ rubric 权重 + 课程；v4 加**组合均衡**：按技能对/三元组/顺序覆盖采样，合成兼容重组片段，bimanual 模式设下限。
- **I7 PCG→STG（P2）**：保留 FOV/裁剪/色彩/背景规范化 + 参数 grounding + 缺失对象检测；v4 新增 4 相机融合、跨帧物体跟踪与存在性（遮挡/人为干扰）、3D 相对位姿、关系分类与时间平滑/滞回、不确定性输出；canonical check 供 BRS 复用；输出 $G_t$ 给 SPT+/SCE/RFR。
- **I8 EVA（P2）**：冻结基准 + 配对种子 + 3 seeds 95% CI + 失败分类 + 功效分析；v4 新增组合泛化指标（held-out 组合成功率、计划合法率、前置条件违反率、重规划率）、时空谓词 F1、相位边界 F1、剩余时间校准、关键路径配速偏差、ATR、`plan_generation_gap`、soak 指标。

## 13. 训练与服务流程（v4）

| 阶段 | 内容 | v4 新增 |
|---|---|---|
| S0 | 基线复现（UnifoLM-WLA-1.0 / Pi0.5 / FLUX 3 Action / OpenWAM）+ 工程坑 + p95 画像 | + SUS 断言/soak 骨架；+ STG 谓词标注规范 |
| S1 | SkillGraph + SPT 离线训练 + 共形校准 | + ST-SkillGraph pre/post/相位抽取；+ 组合语料与 held-out 划分；+ 相位-谓词 SPT 训练 |
| S2 | 技能条件策略 SFT（SBD） | + 组合 token/算子条件；+ 组合均衡采样与合成重组 |
| S3 | JSP 联合训练/蒸馏 | + 组合语料联合训练 |
| S4 | 闭环 DAgger + RFR 真机恢复 | + 谓词违反恢复技能与恢复算子库 |
| S5 | LSS 全量（缓存/级联/deadline）+ EPC + SUS + BIC 上线 | + 时空状态哈希缓存；+ SCE 上线/回退；+ 关键路径 EPC；+ 双臂并行算子；+ BRS 自检 |
| S6 | 全 32 任务评测 + 消融 + 报告 | + 组合泛化/谓词/相位/时间校准/关键路径报表 |

算力预算沿用 v3（参考 TabTabTab：32 任务 FLUX 128k steps / 8 卡 / 21 天；LoRA 先验证）；SCE/STG 以 CPU/轻量 GPU 推理为主，不显著增加训练预算。

## 14. 实验设计（v4）

### 14.1 新指标

| 指标 | 定义 | 目标（假设） |
|---|---|---|
| 时空谓词 F1 | 关系谓词在人工抽检集上的 F1 | ≥0.85（kill gate 见 §17） |
| 相位边界 F1 | 相位切换点 vs 演示/标注边界 | ≥0.80 |
| 剩余时间校准 | 分位覆盖/ECE（$\hat T_{\text{rem}}$ vs 实际） | 90% 分位覆盖 ≥85% |
| 计划合法率 | SCE 输出 DAG 通过符号+时间+预算校验的比例 | ≥0.90（held-out） |
| 组合泛化成功率 | held-out 技能对/三元组任务成功率 | 相对 v3 +5–15pp（假设） |
| 前置条件违反率 | 执行中 pre 谓词不成立仍调用技能的比例 | <5% |
| 关键路径配速偏差 | 终值 $\rho_t-V_i(t)$ 与关键路径预测误差 | 终值 > -10 分；路径误差 <15% |
| ATR | 有效操作时间占比 | ≥0.85 |
| plan_generation_gap | 双臂计划版本差 | 恒 0 |
| 支撑保持失败率 | $p_{\text{hold}}$ 漏检导致 support 漂移 | <5% |

### 14.2 消融

- SCE：符号组合 vs 纯 LLM 序列；带 pre/post 检查 vs 无检查；并行 DAG vs 线性序列；可行性模型 on/off。
- SPT+：相位 HSMM vs 标量 p_done；谓词头 on/off；剩余时长头 on/off；双臂差分特征 on/off。
- STG：场景图关系 vs 纯视觉特征；遮挡/人为干扰鲁棒性；跟踪 on/off。
- EPC：关键路径 vs 线性配速；PACE-UP 降级路径单开/单关。
- BIC：显式角色 vs 端到端；同步切片 vs 独立切片；support 低频 vs 同频。
- LSS：时空状态哈希键 vs v3 键（缓存命中/陈旧率/成功率）。
- SUS：断言/滚动重启的注入测试（泄漏/慢客户端/断连）。

### 14.3 基线与功效

基线沿用 v3（UnifoLM-WLA-1.0 / Pi0.5 / GR00T N1.7 / FLUX 3 Action / TabTabTab-style 复现 / BC 整任务）；配对 100 episodes 起步、3 seeds、Wilcoxon p<0.05；双臂小节允许 4 个双臂任务 200 episodes 高功效对比；组合泛化用 held-out 组合划分，报告零样本成功率与计划合法率。官方每任务 10 次噪声大，不能单次解读。

## 15. 创新点清单（v4，共 12 项：P0=3，P1=6，P2=3）

> I9 ASA 已退役并入 I3 LSS；I13 SCE 占用退役名额，净增 0。

### I1. SKT+：ST-SkillGraph（P0，冻结）
- **动机**：rubric 子目标需要可检验的时空语义；技能组合需要 pre/post 与相位骨架。
- **差异**：技能从“token+参数”升级为“类型化参数+时空 pre/post+相位骨架+时长分布”；SkillGraph 增加关系/时间/双臂模式层。
- **可行性**：高——复用 32k 演示与 v3 标注管线；谓词抽取可用 3D/关系分类 + VLM 抽检。
- **资源**：演示统计 + VLM 抽检；无新采集。
- **步骤**：定义关系词表/相位模板 → 演示抽取 pre/post/相位 → 人工抽检 → 生成 ST-SkillGraph → 接入 SPT+/SCE。
- **风险/kill**：谓词噪声/遮挡 → 软谓词 + `unknown` + 抽检；谓词 F1 <0.85 或相位 F1 <0.8 → 降级为离线标签/监控（见 §17）。

### I2. SPT+：Phase-Predicate Progress Head（P0，冻结）
- **动机**：消除“伪完成”；为 EPC 提供剩余时长；为 RFR 提供关系/相位失败信号。
- **差异**：单调相位 HSMM + 后置谓词头 + 剩余时长分位头 + 回退检测；终止=相位终态+谓词成立+滞回/共形校准。
- **可行性**：高——轻量时序头复用 v3 SPT；STG 谓词提供监督与输入。
- **资源**：沿用 v3 训练预算；STG 推理 5–10Hz。
- **步骤**：相位标签/谓词标签 → 多任务训练 → 共形校准 → 接入 EPC/RFR/BIC → 消融。
- **风险/kill**：标注噪声、相位漂移 → 软标签/单调约束/校准；不优于视觉终止 → 降级辅助头。

### I3. LSS：Latency- & Cost-Aware Skill Serving（P0，冻结）
- **动机**：1s 级延迟/3 GPU/机器人是头部瓶颈；时空状态变化使 v3 缓存键不够。
- **差异**：缓存键加入时空谓词哈希+相位桶+计划版本；吸收 ASA 拼接/平滑；保留双臂同步切片。
- **可行性**：高——纯工程；不新增模型。
- **资源**：共享后端批处理；GPU/机器人 ≤1 目标。
- **步骤**：哈希键/失效规则 → 同步切片断言 → ASA 拼接并入 → 缓存陈旧/命中消融 → p95 监控。
- **风险/kill**：缓存陈旧/同步开销 → 状态哈希校验、短有效期、动作异常回退慢模型；无独立 kill（P0 冻结，回退 v3 缓存）。

### I13. SCE：Skill Composition Engine（P2，新）
- **动机**：32 任务共享技能 + 5 类泛化；指令→序列缺 pre/post 与时间约束（推断 4）。
- **差异**：算子库 + 反向链/A* 组合规划 + 符号/学习可行性校验 + 并行 DAG + LLM 回退 + 组合语料/held-out 划分。
- **可行性**：中高——离线组合语料来自 32k 演示；执行仍由策略/SPT/LSS 闭环；SCE 不直接输出低层动作。
- **资源**：CPU/轻量 GPU 推理；搜索深度受限；无新真机采集。
- **步骤**：ST-SkillGraph 算子库 → 组合语料/held-out → 规划器/校验器 → 与 EPC/RFR 接口 → 消融/回退。
- **风险/kill**：谓词噪声、搜索爆炸、过结构化 → 软谓词/可行性模型/深度限制/回退；合法率 <80% 或不优于 LLM 序列 → 降级为离线语料+评测。

### I10. EPC：Critical-Path Endurance-Pacing Controller（P1）
- **动机**：耐力赛排名；线性配速忽略双臂并行/恢复松弛；TabTabTab 停留 >1 分钟是续航浪费。
- **差异**：组合 DAG 关键路径 + 松弛配额 + 在线重配速 + ATR；SECURE 在 DAG 上做可达子集选择。
- **可行性**：高——纯软件；输入来自 SPT+/SCE/SkillGraph。
- **资源**：<1ms/周期；演示耗时统计已有。
- **步骤**：DAG 时长统计 → 关键路径/配额 → 在线重配速 → 消融。
- **风险/kill**：过拟合/降级破坏依赖 → 在线校准、依赖检查、重试预算挂钩；成功率降 >2pp 或关键路径不优于线性 → 回退/关闭降级。

### I11. SUS：System Endurance & State Hygiene（P1）
- **动机**：预约时段制 + N 随机 + §6 可信度 + 2h 电池；长会话漂移无人设防。
- **差异**：威胁模型扩展至 STG/相位/SCE 状态；soak 回放加入组合边界/遮挡/人为干扰；BRS 换电自检。
- **可行性**：高——纯工程；基于 example_env 扩展。
- **资源**：soaker 机器 + 电池后勤（8–12 块，估算）。
- **步骤**：断言/审计 → soak ≥8h → 注入测试 → 滚动重启 → BRS → 提交门槛。
- **风险/kill**：soak 分布偏差/重启撞调用 → 全任务回放+互斥窗口；不达标 → 回退每端口独立进程。

### I12. BIC：Bimanual Coordination（P1）
- **动机**：官方三大支柱 + T16/T18/T19 实证 + 时间对齐文献 + 推断 1。
- **差异**：双臂写成 `lead ∥ support` 并行算子 + 时间区间包含 + 相位对齐 + 低频支撑保持 + 同步切片；接入 SCE 统一规划。
- **可行性**：中高——标注复用 SKT；接口天然双臂同步。
- **资源**：32k 演示统计 + VLM 抽检；无新采集。
- **步骤**：并动率/模式谱/并行区间 → schema → support 低频/同步切片 → 消融。
- **风险/kill**：标注噪声/过结构化 → 端到端 fallback；显式角色不优于端到端 → 降级为同步切片+support 保持。

### I4 JSP / I5 RFR / I6 SBD（P1）/ I7 PCG-STG / I8 EVA（P2）
- 同 v3 字段，v4 增量见 §7/§8/§12：组合 token 联合训练；谓词违反恢复；组合均衡采样；STG 时空场景图；组合/时间评测指标。

**冻结线**：12 项封顶（P0=3，P1=6，P2=3）。下一轮只允许换血/深化，不允许净增。

## 16. 资源、成本与计划（v4 增量）

- 资源：32k 官方演示（Apache-2.0）+ ST-SkillGraph/组合语料/模式谱标注 + 少量真机失败日志；训练 8×A100/H100 量级参考；服务 ≤1 GPU/机器人目标。SCE/STG 推理轻量，不新增采集。
- 计划（MVP 6 周 / 完整 11 周）：W1 谓词/相位标注规范 + STG 原型（谓词质量 kill gate）；W2 ST-SkillGraph + 组合语料/held-out；W3–W4 SPT+ 训练 + 共形校准；W5 SCE 规划器/校验器 + EPC 关键路径；W6 MVP 集成 + SUS soak 首跑；W7–W8 双臂并行算子 + RFR 谓词恢复；W9 组合泛化/注入测试/BRS 演练；W10–W11 完整评测与报告。
- 单位经济：沿用 v3（8 台 × ≤1 GPU ≈ ≤32 GPU·h vs TabTabTab 式 ≈96 GPU·h；success per GPU·h ≥2× 目标）；新增人力值守时长/评测时段指标，BRS/自检自动化降低人为失误。

## 17. 风险、诚实边界与 kill criteria（v4）

- **规则边界**：官方手册（Feishu）截至检索日不可访问；“允许公开预训练权重 + 服务内多模块”为乐观假设（TabTabTab 实际通过评测），规则可访问后立即核验。
- **证据边界**：排行榜未上线；TabTabTab 数据为自报；v3 的推断 1/2 与 v4 的推断 3/4 均为我们的架构分析，非 TabTabTab 报告，不作为“头部已失败”的证据。新增文献为方法学参照，非 UniBot 官方规则。
- **v4 新增 kill criteria**：
  1. 时空谓词 F1 <0.85 或相位边界 F1 <0.80（人工抽检集）→ STG/谓词头降级为离线标签/监控，SPT 终止回退 v3 视觉+共形校准；SCE 回退 LLM 序列。
  2. SCE held-out 计划合法率 <80%，或零样本组合成功率不优于 v3 LLM+SPT 闭环（配对 100 episodes）→ 降级为离线组合语料+评测，执行回退 v3。
  3. 关键路径 EPC 不优于线性配速或成功率降 >2pp → 回退 v3 EPC（保留 ATR 监控）。
  4. SPT+ 相位/谓词不优于标量 p_done → 相位/剩余时长降级辅助，终止回退 v3。
- **最大风险**：时空谓词标注噪声与分布外误判会同时污染 SPT 终止、SCE 计划合法性与 RFR 恢复触发；若第一周谓词质量 gate 不过，整套“可验证组合”会退化成昂贵但不可靠的规则层。因此把谓词质量设为第一周硬门槛，并保留 v3 全链路回退。

## 18. 来源（检索日期 2026-12-22）

**赛事/接口/本体（沿用 v3 复验）**
1. 官方挑战页（32 任务、5 类泛化、参赛七步、预约时段制）：https://unibot.unitree.com/challenges.html
2. 排行榜（Coming Soon）：https://unibot.unitree.com/leaderboard.html
3. 提交模板（`action.pivot[7]`、token 每步校验、N 随机/端口精确匹配、双部署方案、§6 可信度）：https://github.com/unitreerobotics/unibot_submission
4. 双臂任务 rubric：https://unibot.unitree.com/tasks_v2/fold_towel/info.json ；https://unibot.unitree.com/tasks_v2/zip_up/info.json ；https://unibot.unitree.com/tasks_v2/pack_bag/info.json
5. G1 官方参数（续航约 2h、9000mAh 快拆、单臂 5 DOF、负载 2–3kg、臂展 0.45m、腰部 1 DOF）：https://www.unitree.com/cn/g1
6. TabTabTab 复盘（2026-12-18，团队自报；本轮沿用 2026-12-22 早前检索记录）：https://tabtabtab.ai/blog/unibot-challenge
7. 双臂时间对齐/护栏执行：Time-Aligned Sim-Real Co-Training and Guarded Execution for Dual-Arm Manipulation，arXiv:2612.27965
8. 数据集 collection（32 repo / ~33,276 episodes / LeRobot v3 / Apache-2.0）：https://huggingface.co/collections/unitreerobotics/unibot-v1-challenge-dataset
9. 同源基线：https://github.com/unitreerobotics/unifolm-wla ；https://huggingface.co/unitreerobotics/UnifoLM-WLA-1.0-Base
10. 低延迟/动作块（v2 已核）：RTC arXiv:2506.07339；REMAC/AAC/RACE/PTS/ChunkAct 见 v2 来源
11. 参赛手册（Feishu，当前不可访问，待核验）：https://scnhkkqlu12w.feishu.cn/docx/Uz7OdFBcDoqP1dxgH62cHW1CnMh （中）；https://scnhkkqlu12w.feishu.cn/docx/ZNHIdaGx0oPOlBxNVxkcswqqnnh （英）

**方法学参照（本轮检索；非赛事官方事实）**
12. STACK: Learning Composable Skills by Discovering Spatial and Temporal Structure with Foundation Models（ICRA 2026）：https://jiajunwu.com/papers/stack_icra.pdf
13. Decompose and Recompose: Reasoning New Skills from Existing Abilities for Cross-Task Robotic Manipulation（PMLR v306, 2026）：https://proceedings.mlr.press/v306/zhang26go.html
14. Compose by Focus / Scene Graph-based Atomic Skills（ICRA 2026）：https://arxiv.org/html/2509.16053v2 ；项目页 https://computationalrobotics.seas.harvard.edu/SkillComposition
15. GSR: Learning Structured Reasoning for Embodied Manipulation：https://arxiv.org/html/2602.01693v1
16. ManiSkillFormer: Demonstration-Free Compositional Manipulation via Geometric Contracts and Agentic Skill Graph：https://arxiv.org/html/2609.16331v2
17. Wang et al., Learning compositional models of robot skills for task and motion planning（IJRR 2021）：https://journals.sagepub.com/doi/full/10.1177/02783649211004615
18. LEAGUE: Guided Skill Learning and Abstraction for Long-Horizon Manipulation：https://arxiv.org/html/2210.12631v2
19. Silver et al., Learning Neuro-Symbolic Skills for Bilevel Planning（PMLR v205）：https://proceedings.mlr.press/v205/silver23a/silver23a.pdf
20. SkillWrapper: Generative Predicate Invention for Task-level Robot Planning：https://arxiv.org/html/2511.18203v7
21. SymSkill: Symbol and Skill Co-Invention for Data-Efficient and Reactive Long-Horizon Manipulation：https://arxiv.org/html/2510.01661v3
22. Allen interval algebra / task-and-motion planning / behavior trees：通用方法学概念（不依赖单一网页）。

## 19. 一句话下注与最大风险

**一句话下注：用“时空谓词 + 技能算子”把 v3 的 rubric 技能库升级为可组合、可验证的时空算子库——STG 提供关系语义，SPT+ 用相位与谓词消除伪完成，SCE 用 pre/post 与组合代数把 32 个任务重组成可规划的长程计划，EPC 在组合 DAG 上按关键路径配速；全部复用 v3 的演示/服务/评测资产，清单净增 0，先用 32k 演示离线验证谓词与组合语料，再真机消融。**

**最大风险：时空谓词标注噪声与分布外误判会同时污染 SPT 终止、SCE 计划合法性与 RFR 恢复触发；若第一周谓词质量 kill gate 不过，整套“可验证组合”会退化成昂贵但不可靠的规则层——因此必须把谓词 F1≥0.85 设为第一周硬门槛，并全程保留 v3 回退链路。**

<!-- ARTIFACT:END -->
